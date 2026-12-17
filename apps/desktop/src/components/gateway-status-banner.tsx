import { useStore } from '@nanostores/react'
import { useEffect } from 'react'

import { Button } from '@/components/ui/button'
import { useI18n } from '@/i18n'
import { $bootGatewayPending, clearBootGatewayPending, triggerInPlaceBootRetry } from '@/store/boot'
import { $gatewayState } from '@/store/session'

import './gateway-status-banner.css'

/**
 * The workspace's stand-in for the boot splash: the app got in before the
 * gateway answered, so this says so and offers the retry. It goes away the
 * moment the gateway opens — the wait is never left behind as a stale banner.
 */
export function GatewayStatusBanner() {
  const pending = useStore($bootGatewayPending)
  const gatewayState = useStore($gatewayState)
  const { t } = useI18n()

  useEffect(() => {
    if (gatewayState === 'open') {
      clearBootGatewayPending()
    }
  }, [gatewayState])

  if (!pending || gatewayState === 'open') {
    return null
  }

  const retry = () => {
    if (!triggerInPlaceBootRetry()) {
      window.location.reload()
    }
  }

  return (
    <div className="gateway-status-banner" data-testid="gateway-status-banner">
      <span aria-hidden="true" className="gateway-status-banner-dot" />
      <span className="gateway-status-banner-text" role="status">
        <strong>{t.boot.gatewayPendingTitle}</strong>
        <span>{t.boot.gatewayPendingMessage}</span>
      </span>
      <Button onClick={retry} size="xs" variant="secondary">
        {t.boot.failure.retry}
      </Button>
    </div>
  )
}
