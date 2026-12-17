import { useStore } from '@nanostores/react'
import { useCallback, useEffect, useState } from 'react'

import { GoogleSignInCard } from '@/components/google-sign-in-card'
import { OpenVerseBrandArtwork } from '@/components/openverse-brand-splash'
import { useI18n } from '@/i18n'
import {
  $googleAccount,
  $googleSignInError,
  $googleSignInPhase,
  applyGoogleAccountStatus
} from '@/store/google-account'

import './google-account-gate.css'

/**
 * The first-launch gate.
 *
 * An install that has never signed in is held HERE: the welcome artwork, the
 * real Google sign-in, and nothing else. The TASKS workspace stays out of
 * reach until a Google account has been chosen in the user's own browser.
 *
 * A returning install has an account, so this screen is not rendered at all —
 * it goes straight to the loading screen and then the workspace.
 */
export function GoogleAccountGate() {
  const status = useStore($googleAccount)
  const phase = useStore($googleSignInPhase)
  const error = useStore($googleSignInError)
  const { t } = useI18n()
  const [instruction, setInstruction] = useState('')

  // Main owns the account; the renderer mirrors it. The preload's snapshot
  // arrives before the first paint, and main broadcasts every change after.
  useEffect(() => {
    let cancelled = false

    void window.hermesDesktop?.googleAccount
      ?.status()
      .then(next => {
        if (!cancelled && next) {
          applyGoogleAccountStatus(next)
        }
      })
      .catch(() => undefined)

    const unsubscribe = window.hermesDesktop?.googleAccount?.onChanged?.(next => {
      applyGoogleAccountStatus(next)
    })

    return () => {
      cancelled = true
      unsubscribe?.()
    }
  }, [])

  // The operator-facing configuration line, straight from the main process
  // (it knows the exact key it looked for).
  useEffect(() => {
    let cancelled = false

    void window.hermesDesktop?.googleAccount
      ?.clientIdInstruction?.()
      .then(text => {
        if (!cancelled) {
          setInstruction(text || '')
        }
      })
      .catch(() => undefined)

    return () => {
      cancelled = true
    }
  }, [])

  const signIn = useCallback(async () => {
    const bridge = window.hermesDesktop?.googleAccount

    if (!bridge) {
      return
    }

    $googleSignInError.set(null)
    $googleSignInPhase.set('opening')

    try {
      const result = await bridge.signIn()

      if (result?.cancelled) {
        $googleSignInPhase.set('idle')

        return
      }

      if (result?.error) {
        $googleSignInError.set(result.error)
        $googleSignInPhase.set('error')

        return
      }

      $googleSignInPhase.set('waiting')
    } catch (err) {
      $googleSignInError.set(err instanceof Error ? err.message : String(err))
      $googleSignInPhase.set('error')
    }
  }, [])

  const reopenBrowser = useCallback(() => {
    void window.hermesDesktop?.googleAccount?.reopen().catch(() => undefined)
  }, [])

  const cancel = useCallback(() => {
    void window.hermesDesktop?.googleAccount?.cancel().catch(() => undefined)
    $googleSignInPhase.set('idle')
  }, [])

  // Signed in: the gate is open and must not paint over the workspace.
  if (status.signedIn) {
    return null
  }

  const busy = phase === 'opening' || phase === 'waiting' || status.pending

  return (
    <div className="ovg-gate" data-testid="google-account-gate">
      <div className="ovg-gate-inner">
        <OpenVerseBrandArtwork
          ctaDisabled={busy}
          ctaLabel={t.boot.googleSignInContinue}
          onGetStarted={() => void signIn()}
        />

        <div className="ovg-gate-panel">
          <p className="ovg-gate-eyebrow">{t.boot.loadingSubtitle}</p>
          <GoogleSignInCard
            clientIdConfigured={status.clientIdConfigured}
            clientIdInstruction={instruction}
            error={error}
            onCancel={cancel}
            onContinueWithGoogle={() => void signIn()}
            onReopenBrowser={reopenBrowser}
            opening={phase === 'opening'}
            waiting={phase === 'waiting'}
          />
        </div>
      </div>
    </div>
  )
}
