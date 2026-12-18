import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { clearBootGatewayPending, markBootGatewayPending } from '@/store/boot'
import { $primaryGatewayState, reportPrimaryGatewayState } from '@/store/gateway'
import { setGatewayState } from '@/store/session'

import { GatewayStatusBanner } from './gateway-status-banner'

beforeEach(() => {
  clearBootGatewayPending()
  setGatewayState('connecting')
  $primaryGatewayState.set('idle')
})

afterEach(() => {
  cleanup()
  clearBootGatewayPending()
  $primaryGatewayState.set('idle')
})

describe('GatewayStatusBanner', () => {
  it('says the gateway is still coming once the splash let the app through', () => {
    markBootGatewayPending()

    render(<GatewayStatusBanner />)

    expect(screen.getByTestId('gateway-status-banner')).toBeTruthy()
    expect(screen.getByText('Still connecting to the local gateway')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Retry' })).toBeTruthy()
  })

  it('stays out of the way when the gateway is not the problem', () => {
    render(<GatewayStatusBanner />)

    expect(screen.queryByTestId('gateway-status-banner')).toBeNull()
  })

  it('goes away once the gateway answers', () => {
    markBootGatewayPending()

    const { rerender } = render(<GatewayStatusBanner />)

    expect(screen.queryByTestId('gateway-status-banner')).toBeTruthy()

    setGatewayState('open')
    rerender(<GatewayStatusBanner />)

    expect(screen.queryByTestId('gateway-status-banner')).toBeNull()
  })

  it('goes away when the local gateway answered, whatever the active route says', () => {
    // The active route is a foregrounded secondary: its mirror reads
    // 'connecting' while the LOCAL gateway (the primary) is open. The banner
    // is about the local gateway, so it must not outlive it.
    markBootGatewayPending()

    const { rerender } = render(<GatewayStatusBanner />)

    expect(screen.queryByTestId('gateway-status-banner')).toBeTruthy()

    setGatewayState('connecting')
    $primaryGatewayState.set('open')
    rerender(<GatewayStatusBanner />)

    expect(screen.queryByTestId('gateway-status-banner')).toBeNull()
  })

  it('publishes the primary socket state on every transition', () => {
    reportPrimaryGatewayState('closed')

    expect($primaryGatewayState.get()).toBe('closed')
  })
})
