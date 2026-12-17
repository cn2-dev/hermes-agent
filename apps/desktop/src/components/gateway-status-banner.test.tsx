import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { $bootGatewayPending, clearBootGatewayPending, markBootGatewayPending } from '@/store/boot'
import { setGatewayState } from '@/store/session'

import { GatewayStatusBanner } from './gateway-status-banner'

beforeEach(() => {
  clearBootGatewayPending()
  setGatewayState('connecting')
})

afterEach(() => {
  cleanup()
  clearBootGatewayPending()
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
})
