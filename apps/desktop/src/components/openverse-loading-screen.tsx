import type { ConnectionState } from '@hermes/shared'

import { useI18n } from '@/i18n'
import { cn } from '@/lib/utils'

import './openverse-loading-screen.css'

const assetPath = (path: string) => `${import.meta.env.BASE_URL}${path.replace(/^\/+/, '')}`

/**
 * The infinity emblem, shipped as a static asset (the renderer bundle carries
 * it; nothing is read off disk at runtime). ONE emblem — the v2.0.2 splash
 * drew the same mark twice and boxed it.
 */
const INFINITY_EMBLEM = assetPath('openverse-infinity-icon.png')

export interface OpenVerseLoadingScreenProps {
  /** The lead status line (what the app is doing right now). */
  statusMessage: string
  /** The quiet line under the status. */
  detailMessage: string
  /** Boot progress, 0-100. */
  progress: number
  /** The gateway's state, for the bottom-left readout. */
  gatewayState: ConnectionState
  /** The app version for the bottom-right readout. */
  version?: string
  /** The splash is on its way out. */
  leaving?: boolean
  /** Whether to use reduced motion. */
  reduceMotion?: boolean
  /**
   * A way out of a first-run surface that outlasted its budget. The control
   * only exists when there IS a way out — an ordinary boot never carries one.
   */
  onContinue?: () => void
  /** The control's label. */
  continueLabel?: string
}

/**
 * The returning-user loading screen.
 *
 * This is what a signed-in person sees while OPEN-VERSE wakes up: the brand
 * emblem, the wordmark, one honest progress bar and two status lines. It is
 * NOT the welcome screen — a returning user never sees the welcome screen,
 * and a new user never sees this one.
 *
 * The screen never owns the decision to leave: the boot overlay dismisses it
 * as soon as the gateway answers (or when the hard deadline expires), so a
 * slow fetch can never hold it on screen.
 */
export function OpenVerseLoadingScreen({
  statusMessage,
  detailMessage,
  progress,
  gatewayState,
  version,
  leaving = false,
  reduceMotion = false,
  onContinue,
  continueLabel
}: OpenVerseLoadingScreenProps) {
  const { t } = useI18n()

  const clamped = Math.max(0, Math.min(100, Math.round(progress)))
  const ready = gatewayState === 'open'

  return (
    <div
      className={cn(
        'ovl-screen',
        leaving && 'ovl-screen--leaving',
        reduceMotion && 'ovl-screen--still'
      )}
      data-testid="openverse-loading-screen"
    >
      <div aria-hidden="true" className="ovl-grid" />
      <div aria-hidden="true" className="ovl-topline">
        <span className="ovl-topline-fill" style={{ width: `${clamped}%` }} />
      </div>

      <header className="ovl-topbar">
        <span className="ovl-brand-tag">CN2 INTELLIGENCE SYSTEM</span>
      </header>

      <main className="ovl-center">
        <img alt="" className="ovl-emblem" src={INFINITY_EMBLEM} />

        <h1 className="ovl-wordmark">OPEN-VERSE</h1>
        <p className="ovl-tagline">
          <span className="ovl-tagline-crimson">THINK</span>
          <span aria-hidden="true" className="ovl-tagline-dot">
            •
          </span>
          <span className="ovl-tagline-blue">SEARCH</span>
          <span aria-hidden="true" className="ovl-tagline-dot">
            •
          </span>
          <span className="ovl-tagline-crimson">EXECUTE</span>
        </p>

        <div
          aria-label={statusMessage}
          aria-valuemax={100}
          aria-valuemin={0}
          aria-valuenow={clamped}
          className="ovl-progress"
          role="progressbar"
        >
          <span className="ovl-progress-fill" style={{ width: `${clamped}%` }} />
        </div>

        <p className="ovl-status">{statusMessage}</p>
        <p className="ovl-detail">{detailMessage}</p>

        {onContinue && continueLabel ? (
          <button className="ovl-continue" onClick={onContinue} type="button">
            {continueLabel}
          </button>
        ) : null}
      </main>

      <footer className="ovl-footer">
        <span className={cn('ovl-footer-item', ready ? 'ovl-footer-ready' : 'ovl-footer-connecting')}>
          <span aria-hidden="true" className="ovl-footer-dot" />
          {ready ? t.boot.loadingGatewayReady : t.boot.loadingGatewayConnecting}
        </span>
        <span className="ovl-footer-item ovl-footer-right">
          {version ? `${version} • ` : ''}
          {t.boot.loadingSecureInstance}
        </span>
      </footer>
    </div>
  )
}
