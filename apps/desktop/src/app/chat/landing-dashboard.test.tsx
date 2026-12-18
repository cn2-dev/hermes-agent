import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { setGatewayState } from '@/store/session'

import { LandingDashboard } from './landing-dashboard'

// The HUD's link readouts used to be hardcoded ("● ONLINE", "● CONNECTED"),
// so the landing screen claimed a live local gateway while the workspace
// banner said "Still connecting to the local gateway". They report the
// gateway's own state now.

function renderDashboard() {
  return render(<LandingDashboard hasTasks={false} onCapabilityClick={() => {}} onNewTask={() => {}} />)
}

beforeEach(() => {
  setGatewayState('closed')
})

afterEach(() => {
  cleanup()
})

describe('LandingDashboard telemetry', () => {
  it('claims no link while the gateway is not answering', () => {
    renderDashboard()

    expect(screen.getByText('● OFFLINE')).toBeTruthy()
    expect(screen.getByText('● DEGRADED')).toBeTruthy()
  })

  it('reports the live link once the gateway answers', () => {
    setGatewayState('open')

    renderDashboard()

    expect(screen.getByText('● CONNECTED')).toBeTruthy()
    expect(screen.getByText('● ONLINE')).toBeTruthy()
  })

  it('reports a link that is still coming up', () => {
    setGatewayState('connecting')

    renderDashboard()

    expect(screen.getByText('● CONNECTING')).toBeTruthy()
    expect(screen.getByText('● STARTING')).toBeTruthy()
  })
})
