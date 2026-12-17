import './gateway-connecting-overlay.css'
import './openverse-loading-screen.css'

import type { ConnectionState } from '@hermes/shared'
import { useStore } from '@nanostores/react'
import { useEffect, useRef, useState } from 'react'

import { useIsCloudPrimary } from '@/app/gateway/hooks/cloud-primary'
import { prefersReducedMotion } from '@/hooks/use-media-query'
import { useI18n } from '@/i18n'
import { APP_VERSION } from '@/lib/app-version'
import { wakingMessage } from '@/lib/cloud-waking'
import { OpenVerseLoadingScreen } from '@/components/openverse-loading-screen'
import { $desktopBoot, markBootGatewayPending, type DesktopBootState } from '@/store/boot'
import { $gatewaySwitching } from '@/store/gateway-switch'
import { $googleAccount } from '@/store/google-account'
import { $notifications } from '@/store/notifications'
import { $decideExit, $introStartExit, $introView } from '@/store/onboarding-intro'
import { $onboardingDecided, onboardingSurfaceOpen } from '@/store/onboarding-presence'
import { $desktopOnboarding, requestDesktopOnboarding } from '@/store/onboarding'
import { $gatewayState } from '@/store/session'
import { $decideExit as $guideDecideExit } from '@/store/setup-guide'
import { $setupGuideOnboarding } from '@/store/shell-policy'
import { isMainWindow } from '@/store/windows'

// The boot screen's hard deadline.
//
// The v2.0.2 freeze happened AFTER the gateway answered: the splash's own
// exit timer was cancelled by the re-render that started it, so the screen
// stayed up forever on a connected gateway. Two rules fix that class of bug
// for good:
//
//   1. the screen leaves the MOMENT the gateway opens — no fetch, no
//      post-connect init step, nothing is allowed to stand between "the
//      gateway is up" and "the workspace is visible";
//   2. if the gateway has NOT answered by this deadline, the workspace opens
//      anyway and says what is still missing (the status/retry banner).
//
// So the release is whichever comes first: the gateway connecting, or this
// deadline. Nothing else.
//
// ONE number for that guarantee: 12 seconds. An earlier draft carried a
// faster release for the returning-user loading screen (8s) alongside this
// backstop (12s), which described the same promise twice with two different
// deadlines. The guarantee is now stated once, and the screen waits out the
// full budget before the workspace takes over — after which the workspace
// itself owns the wait (the status/retry banner), not a splash.
const BOOT_SPLASH_TIMEOUT_MS = 12_000

// The fade before the splash is removed.
const OVERLAY_OUT_MS = 450
// Preview-only: how long to "connect" for, and the pause before replaying.
const PREVIEW_CONNECT_MS = 2600
const PREVIEW_REPLAY_MS = 1100

type SplashPhase = 'shown' | 'leaving' | 'gone'
/** Dev affordance: `?connecting=1` loops the exit; `?connecting=still` holds the wing for a look. */
type Preview = 'loop' | 'still'

// Dev affordance: a warm Cmd+R reconnects almost instantly, so the screen would only flash. Load with
// `?connecting=1` to force a looping preview, or `?connecting=still` to keep it up and inspect it.
function forcedPreview(): Preview | null {
  if (!import.meta.env.DEV || typeof window === 'undefined') {
    return null
  }

  try {
    const value = new URLSearchParams(window.location.search).get('connecting')

    if (value === '1') {return 'loop'}
    if (value === 'still') {return 'still'}

    return null
  } catch {
    return null
  }
}

// The full-screen connecting overlay is for initial boot only. After a
// healthy boot, flaky networks / sleep-wake can drop the socket and flip the
// gateway state back to closed/error while the app reconnects. Do not cover
// the chat then — users should still be able to type drafts, open settings,
// and recover instead of staring at a modal loading screen.
function isInitialConnect(
  boot: DesktopBootState,
  gatewaySwitching: boolean,
  gatewayState: ConnectionState,
  coldBootDone: boolean
): boolean {
  const initialBootActive = boot.visible || boot.running || boot.progress < 100

  return !coldBootDone && !gatewaySwitching && gatewayState !== 'open' && !boot.error && initialBootActive
}

/**
 * The first-run surfaces that hold the boot overlay: the first-run intro's
 * `starting` screen, and the due check that decides whether onboarding runs
 * at all. Each has its own way out when it outlasts its budget, offered as
 * the loading screen's Continue control.
 */
function useOnboardingHold(preview: Preview | null) {
  const setupGuide = useStore($setupGuideOnboarding)
  const onboardingDecided = useStore($onboardingDecided)
  const introView = useStore($introView)
  const introStartExit = useStore($introStartExit)
  const decideExit = useStore($decideExit)
  const guideDecideExit = useStore($guideDecideExit)

  const watching = !preview && isMainWindow()
  const introStarting = watching && !setupGuide && introView === 'starting'
  const deciding = watching && !onboardingDecided

  return {
    introStarting,
    onExit: introStarting ? introStartExit : deciding ? (setupGuide ? guideDecideExit : decideExit) : null
  }
}

export function GatewayConnectingOverlay() {
  const gatewayState = useStore($gatewayState)
  const boot = useStore($desktopBoot)
  const gatewaySwitching = useStore($gatewaySwitching)
  const account = useStore($googleAccount)
  const notices = useStore($notifications)
  const [preview] = useState(forcedPreview)
  const { introStarting, onExit } = useOnboardingHold(preview)
  const reduce = prefersReducedMotion()
  const { t } = useI18n()

  // Once cold boot has completed once, never resurrect the fullscreen overlay
  // — soft gateway switches keep the shell and reskeleton the sidebar instead.
  const coldBootDoneRef = useRef(false)

  const bootDone = !boot.running && boot.progress >= 100 && !boot.error

  if (bootDone) {
    coldBootDoneRef.current = true
  }

  // A Cloud primary is available asleep or waking: the app start renders the shell at once.
  const cloudPrimary = useIsCloudPrimary()
  const connecting = !cloudPrimary && isInitialConnect(boot, gatewaySwitching, gatewayState, coldBootDoneRef.current)

  // A signed-out install is held at the FIRST-LAUNCH GATE (the welcome
  // artwork + the real Google sign-in). That screen owns the window until an
  // account exists; this overlay is the RETURNING user's loading screen.
  const signedIn = account.signedIn

  // The release is a ONE-WAY latch: once the screen has left, a later
  // boot-state change (or a dropped socket) must never bring it back.
  const [released, setReleased] = useState(false)

  const wanted = preview || (!released && (connecting || introStarting))

  // The screen's own exit: the phase is a ref-guarded state machine so the
  // fade-out timer is not cancelled by the re-render that starts it. (The
  // v2.0.2 splash put that timer in a plain effect keyed on an inline
  // callback, so every render cancelled it and the splash never left.)
  const [phase, setPhase] = useState<SplashPhase>(wanted ? 'shown' : 'gone')
  const phaseRef = useRef<SplashPhase>(phase)

  useEffect(() => {
    if (wanted) {
      phaseRef.current = 'shown'
      setPhase('shown')

      return
    }

    if (phaseRef.current !== 'shown') {
      return
    }

    if (reduce) {
      phaseRef.current = 'gone'
      setPhase('gone')

      return
    }

    phaseRef.current = 'leaving'
    setPhase('leaving')

    const timer = window.setTimeout(() => {
      phaseRef.current = 'gone'
      setPhase('gone')
    }, OVERLAY_OUT_MS)

    return () => window.clearTimeout(timer)
  }, [wanted, reduce])

  // RULE 1 — the gateway answering releases the screen immediately. Nothing
  // waits for memories, MCP tools, the chat list or any other post-connect
  // fetch: the workspace is the user's to use while those settle.
  useEffect(() => {
    if (!wanted) {
      return
    }

    if (gatewayState === 'open') {
      setReleased(true)

      return
    }
  }, [gatewayState, wanted])

  // RULE 2 — the deadline. When it fires and the gateway is still not up, the
  // workspace says so (the status/retry banner) instead of the app looking
  // frozen.
  //
  // The timer is armed ONCE per screen cycle: it is NOT re-armed when the
  // gateway state changes, because a gateway that flaps (connecting →
  // error → connecting) must not push the deadline out forever.
  const gatewayStateRef = useRef(gatewayState)

  gatewayStateRef.current = gatewayState

  useEffect(() => {
    if (!wanted) {
      return
    }

    const release = () => {
      setReleased(true)

      if (gatewayStateRef.current !== 'open') {
        markBootGatewayPending()
      }
    }

    const timer = window.setTimeout(release, BOOT_SPLASH_TIMEOUT_MS)

    return () => {
      window.clearTimeout(timer)
    }
  }, [wanted])

  // A first run signs in FIRST (the Google gate), then sets up the provider.
  // The sign-in unlocks the onboarding the app was waiting for.
  useEffect(() => {
    if (!signedIn) {
      return
    }

    const onboarding = $desktopOnboarding.get()
    const firstRun = onboarding.configured !== true && !onboarding.firstRunSkipped

    if (!firstRun || !$onboardingDecided.get()) {
      return
    }

    if (onboardingSurfaceOpen() || onboarding.requested || onboarding.flow.status !== 'idle') {
      return
    }

    requestDesktopOnboarding()
  }, [signedIn])

  // Boot failed — BootFailureOverlay owns the screen; don't linger behind it.
  if (boot.error && !preview) {
    return null
  }

  // A signed-out install belongs to the first-launch gate.
  if (!signedIn && !preview) {
    return null
  }

  if (phase === 'gone') {
    return null
  }

  const statusMessage = wakingMessage(notices) ?? t.boot.loadingInitializing

  return (
    <OpenVerseLoadingScreen
      continueLabel={onExit ? t.boot.continueAnyway : undefined}
      detailMessage={t.boot.loadingMemories}
      gatewayState={gatewayState}
      leaving={phase === 'leaving'}
      onContinue={onExit ?? undefined}
      progress={boot.progress}
      reduceMotion={reduce}
      statusMessage={statusMessage}
      version={`V${APP_VERSION}`}
    />
  )
}
