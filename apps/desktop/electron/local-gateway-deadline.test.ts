import { EventEmitter } from 'node:events'

import { afterEach, expect, test, vi } from 'vitest'

afterEach(() => { vi.useRealTimers(); vi.doUnmock('node:child_process'); vi.resetModules() })

test('an ensure client that ignores termination is killed and its promise rejects within a second deadline', async () => {
  vi.useFakeTimers()

  const child = Object.assign(new EventEmitter(), {
    stdout: new EventEmitter(), stderr: new EventEmitter(), kill: vi.fn(() => true)
  })

  vi.doMock('node:child_process', () => ({ spawn: () => child }))
  const { runGatewayEnsure } = await import('./local-gateway')
  const result = runGatewayEnsure({ command: 'owned-client', args: [], env: {}, shell: false }, '.', 'profile', {}, { timeoutMs: 10 })
  const rejected = expect(result).rejects.toThrow('timed out')
  await vi.advanceTimersByTimeAsync(10)
  expect(child.kill.mock.calls).toEqual([[]])
  await vi.advanceTimersByTimeAsync(1000)
  await rejected
  expect(child.kill.mock.calls).toEqual([[], ['SIGKILL']])
})

// restartLocalGatewayOwner (main.ts) logs a non-zero restart exit and lets the re-ensure report
// what answers. A restart client that times out but exits on SIGTERM must keep that contract:
// resolve exit 7 naming the deadline, then re-ensure and attach — not throw past the restart.
test('a stale-owner restart client that times out but obeys SIGTERM is logged and the re-ensure attaches', async () => {
  vi.useFakeTimers()

  const child = Object.assign(new EventEmitter(), {
    stdout: new EventEmitter(), stderr: new EventEmitter(),
    kill: vi.fn((signal?: string) => {
      if (!signal) { queueMicrotask(() => child.emit('close', null)) }

      return true
    })
  })

  vi.doMock('node:child_process', () => ({ spawn: () => child }))
  const { createStaleGatewayRestarter, ensureLocalGateway, runGatewayEnsure } = await import('./local-gateway')
  const logs: string[] = []

  const restartOwner = async (owner: string) => {
    const result = await runGatewayEnsure({ command: 'owned-client', args: [], env: {}, shell: false }, '.', owner, {}, { timeoutMs: 10, label: 'hermes gateway restart' })
    const reason = `${result.stdout}\n${result.stderr}`.trim().split(/\r?\n/).filter(Boolean).pop()
    logs.push(`gateway restart exited ${result.code}${reason ? `: ${reason}` : ''}`)
  }

  const endpoint = { profile_id: '/h', instance_id: 'old', authority_epoch: 1, runtime_protocol: 1, api_origin: 'http://127.0.0.1:1234', capabilities: ['session-authority-v1'], supervisor: 'none' }
  const answers = [{ ...endpoint, code_sha: 'old' }, { ...endpoint, instance_id: 'new', code_sha: 'new' }]
  let ensures = 0

  const attached = ensureLocalGateway(async () => {
    ensures += 1

    return { code: 0, stdout: JSON.stringify({ state: 'ready', endpoint: answers.shift(), client_code_sha: 'new' }) }
  }, undefined, createStaleGatewayRestarter(restartOwner, () => undefined))

  await vi.advanceTimersByTimeAsync(10)
  await expect(attached).resolves.toMatchObject({ gatewayEndpoint: { instance_id: 'new' } })
  expect(child.kill.mock.calls).toEqual([[]])
  expect(ensures).toBe(2)
  expect(logs).toEqual(['gateway restart exited 7: hermes gateway restart timed out'])
})

// `hermes gateway ensure` owns a startup deadline the Desktop asks for explicitly
// (OPENVERSE_cli/gateway_runtime.py DEFAULT_ENSURE_TIMEOUT) and always answers with a protocol
// verdict by then. Killing the client earlier turned a slow-but-valid cold start into
// "produced no result … Update OPEN-VERSE".
test('the default ensure client outlives the protocol deadline and reads a late verdict', async () => {
  vi.useFakeTimers()

  const child = Object.assign(new EventEmitter(), {
    stdout: new EventEmitter(), stderr: new EventEmitter(), kill: vi.fn(() => true)
  })

  vi.doMock('node:child_process', () => ({ spawn: () => child }))
  const { GATEWAY_ENSURE_PROTOCOL_DEADLINE_MS, runGatewayEnsure } = await import('./local-gateway')
  const result = runGatewayEnsure({ command: 'owned-client', args: [], env: {}, shell: false }, '.', 'profile', {})
  await vi.advanceTimersByTimeAsync(GATEWAY_ENSURE_PROTOCOL_DEADLINE_MS)
  child.stdout.emit('data', Buffer.from('{"state":"starting","reason_code":"deadline"}'))
  child.emit('close', 5)
  await expect(result).resolves.toEqual({ code: 5, stdout: '{"state":"starting","reason_code":"deadline"}', stderr: '' })
  expect(child.kill).not.toHaveBeenCalled()
})

// The v2.0.2 Windows boot hang: the Desktop never passed `gateway ensure --timeout`, so the
// CLI's own default (60 s) decided the budget — and that default is HARD, while the renderer's
// boot wait is 300 s. A Windows cold start (platform plugin install, turn-machinery warmup, MCP
// reconcile) outlasted 60 s and came back "Gateway starting (deadline)": the boot failed and the
// splash had no way out.
test('the ensure call carries a cold-start budget bigger than the CLI default and inside the renderer wait', async () => {
  const { GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS, gatewayEnsureArgs } = await import('./local-gateway')

  expect(gatewayEnsureArgs()).toEqual(['gateway', 'ensure', '--json', '--timeout', '240'])
  expect(GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS).toBeGreaterThan(60)
})

// A PACKAGED install measured a ~170 s cold gateway start on Windows, so the 140 s ensure budget
// was short: main killed the client, answered "produced no result", and the desktop window flashed
// "Desktop boot failed" while the gateway was still coming up. The budget now covers the measured
// cold start, and the renderer's boot wait still out-waits it (plus the client's grace and the
// ticket mint + socket dial after it) so the renderer never flips to "not connected" first.
test('the ensure budget covers the measured cold start and still fits inside the renderer boot wait', async () => {
  const { GATEWAY_ENSURE_CLIENT_GRACE_MS, GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS } = await import('./local-gateway')
  const { BACKEND_BOOT_WAIT_TIMEOUT_MS } = await import('../../shared/src/desktop-wait-budgets')

  expect(GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS * 1000).toBeGreaterThanOrEqual(170_000)
  expect(
    GATEWAY_ENSURE_COLD_START_TIMEOUT_SECONDS * 1000 + GATEWAY_ENSURE_CLIENT_GRACE_MS
  ).toBeLessThan(BACKEND_BOOT_WAIT_TIMEOUT_MS)
})

// An older CLI whose `gateway ensure` has no `--timeout` refuses the flag by name. The budget
// is why the flag is passed at all, so one such refusal falls back to the CLI's own default
// instead of failing the boot on a perfectly healthy (if slower) gateway.
test('an older CLI that does not know --timeout gets the call again without it', async () => {
  const spawned: string[][] = []
  let call = 0

  vi.doMock('node:child_process', () => ({
    spawn: (_command: string, args: string[]) => {
      spawned.push(args)

      const attempt = call

      call += 1

      const child = Object.assign(new EventEmitter(), {
        stdout: new EventEmitter(), stderr: new EventEmitter(), kill: vi.fn(() => true)
      })

      queueMicrotask(() => {
        if (attempt === 0) {
          child.stderr.emit('data', Buffer.from('hermes gateway ensure: error: unrecognized arguments: --timeout 240\n'))
          child.emit('close', 2)
        } else {
          child.stdout.emit('data', Buffer.from('{"state":"ready"}'))
          child.emit('close', 0)
        }
      })

      return child
    }
  }))

  const { runGatewayEnsureWithBudget, withoutTimeoutFlag } = await import('./local-gateway')

  expect(withoutTimeoutFlag(['gateway', 'ensure', '--json', '--timeout', '240'])).toEqual(['gateway', 'ensure', '--json'])

  const result = await runGatewayEnsureWithBudget({ command: 'cli', args: ['gateway', 'ensure', '--json', '--timeout', '240'], env: {}, shell: false }, '.', 'profile', {})

  expect(result.code).toBe(0)
  expect(spawned).toEqual([
    ['gateway', 'ensure', '--json', '--timeout', '240'],
    ['gateway', 'ensure', '--json']
  ])
})

