import { useI18n } from '@/i18n'
import { cn } from '@/lib/utils'

import './openverse-brand-splash.css'

const assetPath = (path: string) => `${import.meta.env.BASE_URL}${path.replace(/^\/+/, '')}`

/**
 * The brand artwork (576 x 973) is a Vite static asset, so it is part of the
 * renderer bundle in production and never read off disk at runtime.
 */
const BRAND_ARTWORK = assetPath('openverse-welcome-splash.png')

/**
 * The artwork bakes a "Get Started" button into its lower band. The real,
 * accessible button sits exactly on top of it: the artwork keeps the brand's
 * own pixels while the control is a button a keyboard can reach and a screen
 * reader can name. Measured off the 576 x 973 source — the frame spans
 * x 55..519 and y 862..921.
 */
const CTA_BOX = {
  left: '9.55%',
  top: '88.59%',
  width: '80.56%',
  height: '6.06%'
} as const

export interface OpenVerseBrandArtworkProps {
  /** The control over the artwork's baked Get Started button. */
  onGetStarted?: () => void
  /** The control's accessible name; defaults to the boot copy's Get Started. */
  ctaLabel?: string
  /** The control is disabled (a sign-in is already in flight). */
  ctaDisabled?: boolean
  /** Extra class on the artwork frame. */
  className?: string
}

/**
 * The OPEN-VERSE brand artwork: "WELCOME TO OPEN-VERSE / THINK • SEARCH •
 * EXECUTE" over the orbital infinity emblem.
 *
 * It is a FRAME, not a screen: the first-launch gate places it beside the
 * Google sign-in card on the deep midnight-navy field. The artwork bakes its
 * own Get Started button; the control on top of it is a real button.
 */
export function OpenVerseBrandArtwork({
  onGetStarted,
  ctaLabel,
  ctaDisabled = false,
  className
}: OpenVerseBrandArtworkProps) {
  const { t } = useI18n()

  return (
    <div className={cn('ovb-art', className)} data-testid="openverse-brand-artwork">
      <img alt="" className="ovb-art-image" src={BRAND_ARTWORK} />
      {onGetStarted ? (
        <button
          aria-label={ctaLabel ?? t.boot.getStarted}
          className="ovb-art-cta"
          disabled={ctaDisabled}
          onClick={onGetStarted}
          style={CTA_BOX}
          type="button"
        />
      ) : null}
    </div>
  )
}
