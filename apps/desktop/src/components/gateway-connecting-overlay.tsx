import './gateway-connecting-overlay.css'
import './cn2-infinity-splash.css'

import type { ConnectionState } from '@hermes/shared'
import { useStore } from '@nanostores/react'
import { useEffect, useMemo, useRef, useState } from 'react'

import { useIsCloudPrimary } from '@/app/gateway/hooks/cloud-primary'
import { Button } from '@/components/ui/button'
import { prefersReducedMotion } from '@/hooks/use-media-query'
import { useI18n } from '@/i18n'
import { bootLoadingHeadline, bootStatusDetail } from '@/lib/boot-copy'
import { wakingMessage } from '@/lib/cloud-waking'
import { cn } from '@/lib/utils'
import { CN2InfinitySplash } from '@/components/cn2-infinity-splash'
import { $desktopBoot, type DesktopBootState } from '@/store/boot'
import { $gatewaySwitching } from '@/store/gateway-switch'
import { $notifications } from '@/store/notifications'
import { $decideExit, $introStartExit, $introView } from '@/store/onboarding-intro'
import { $onboardingDecided } from '@/store/onboarding-presence'
import { $gatewayState } from '@/store/session'
import { $decideExit as $guideDecideExit } from '@/store/setup-guide'
import { $setupGuideOnboarding } from '@/store/shell-policy'
import { isMainWindow } from '@/store/windows'

// Exit choreography (ms): the wing dissolves to nothing while the copy fades, then the screen.
const DISSOLVE_OUT_MS = 1000
const DISSOLVE_DONE_MS = DISSOLVE_OUT_MS + 50
const OVERLAY_OUT_MS = 450
// Preview-only: how long to "connect" for, and the pause before replaying.
const PREVIEW_CONNECT_MS = 2600
const PREVIEW_REPLAY_MS = 1100

type Phase = 'live' | 'art-out' | 'overlay-out' | 'gone'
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
 * Held until the app knows whether onboarding runs, so the chat never flashes before it. The due check
 * has no deadline: past its budget (`decideOnboarding`) this overlay offers Continue, which releases the
 * app for this launch. Once onboarding runs, the first-run intro's `starting` screen is this overlay and
 * stays up until its chat is open, offering a way out when the start is slow. A rerun from Settings
 * brings that screen back after boot.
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
    holds: introStarting || deciding,
    introStarting,
    onExit: introStarting ? introStartExit : deciding ? (setupGuide ? guideDecideExit : decideExit) : null
  }
}

export function GatewayConnectingOverlay() {
  const gatewayState = useStore($gatewayState)
  const boot = useStore($desktopBoot)
  const gatewaySwitching = useStore($gatewaySwitching)
  const [preview] = useState(forcedPreview)
  const { holds: onboardingHolds, introStarting, onExit } = useOnboardingHold(preview)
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

  // Latches once we've actually shown the overlay, so the brief frame where
  // gatewayState flips to "open" (connecting -> false) before the exit phase
  // kicks in doesn't unmount us and cause a flash.
  const shownRef = useRef(false)

  // Run onboarding again (Settings) brings the starting screen back over an app that already booted.
  if (preview || connecting || introStarting) {
    shownRef.current = true
  }

  // Boot failed — BootFailureOverlay owns the screen; don't linger behind it.
  if (boot.error && !preview) {
    return null
  }

  // Never showed (e.g. gateway already up on a warm reload) — stay out.
  if (!preview && !connecting && !shownRef.current && !introStarting) {
    return null
  }

  // Use the new CN2 Infinity Splash for all loading/connecting/onboarding states
  return (
    <CN2InfinitySplash
      headline={bootLoadingHeadline(t)}
      subtitle={t.boot.loadingSubtitle}
      appVersion={'2.0.2'}
      onComplete={() => {}}
      reduceMotion={reduce}
      gatewayState={gatewayState}
      progress={boot.progress}
    />
  )
}
