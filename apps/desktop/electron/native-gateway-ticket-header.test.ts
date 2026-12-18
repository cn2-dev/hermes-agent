import { afterEach, expect, test, vi } from 'vitest'

import {
  createLocalGatewayDials,
  type GatewayEndpoint,
  NATIVE_GATEWAY_TICKET_HEADER,
  nativeGatewayHttpHeaders,
  registerRemoteGatewayTickets
} from './local-gateway'
import { sshGatewayConnectionDescriptor } from './ssh-gateway-attach'

// The private native grant travels in a header the RUNTIME reads
// (`hermes_cli/dashboard_auth/native_http.py`: `HEADER = 'x-hermes-gateway-ticket'`).
// The v2.0.0 rebrand renamed the header the Desktop sent to
// `X-OPEN-VERSE-Gateway-Ticket` while the runtime kept reading the original
// spelling: every native REST call came back `401 Unauthorized`, the gateway
// answered but the Desktop could not use it, and the workspace sat on
// "Still connecting to the local gateway" forever. The wire name is a
// protocol, not a brand surface.

const BASE_URL = 'http://127.0.0.1:47001'
const ENDPOINT = {
  profile_id: '/home/me/.hermes',
  instance_id: 'gw-1',
  authority_epoch: 1,
  runtime_protocol: 1,
  api_origin: BASE_URL,
  capabilities: ['session-authority-v1'],
  supervisor: 'none',
  transport: 'ssh'
} as unknown as GatewayEndpoint

const unregister: Array<() => void> = []

afterEach(() => {
  while (unregister.length) {
    unregister.pop()?.()
  }
})

test('the native REST grant travels in the header the runtime reads', async () => {
  unregister.push(registerRemoteGatewayTickets(BASE_URL, ENDPOINT, { mint: vi.fn(async () => 'grant-1') }))
  const descriptor = sshGatewayConnectionDescriptor({
    baseUrl: BASE_URL,
    endpoint: ENDPOINT,
    source: 'registry:x',
    hostLabel: 'me@box',
    ownershipId: 'o1'
  })

  const headers = await nativeGatewayHttpHeaders(descriptor, `${BASE_URL}/api/config`)

  expect(headers).toEqual({ 'x-hermes-gateway-ticket': 'grant-1' })
  expect(NATIVE_GATEWAY_TICKET_HEADER).toBe('x-hermes-gateway-ticket')
})

test('a renderer-presented grant never rides the dial; main attaches its own', () => {
  const dials = createLocalGatewayDials()
  const url = dials.preparePlugin(BASE_URL, '/api/plugins/kanban/events', 'grant-1', 7)

  const headers = dials.headers({
    url,
    webContentsId: 7,
    resourceType: 'webSocket',
    requestHeaders: {
      Origin: 'file://',
      'x-hermes-gateway-ticket': 'forged-canonical',
      'x-open-verse-gateway-ticket': 'forged-branded'
    }
  })

  expect(headers).toEqual({ 'x-hermes-gateway-ticket': 'grant-1' })
})
