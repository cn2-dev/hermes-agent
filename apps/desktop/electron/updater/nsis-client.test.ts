import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

import { createNsisStrategy, type NsisClientDeps } from './nsis-client'

const RELEASES = 'https://github.com/cn2-dev/open-verse-releases'

const deps = {
  channel: 'stable',
  appVersion: '2.0.1',
  beforeInstall: vi.fn(),
  onInstallFailure: vi.fn(),
  emitProgress: vi.fn(),
  log: vi.fn()
} as NsisClientDeps

/** The updater surface the client touches, with setFeedURL recorded. */
function fakeUpdater() {
  const feedUrls: unknown[] = []

  return {
    feedUrls,
    autoDownload: true,
    autoInstallOnAppQuit: true,
    autoRunAppAfterInstall: true,
    channel: '',
    allowPrerelease: true,
    allowDowngrade: true,
    on: vi.fn(),
    setFeedURL: (options: unknown) => feedUrls.push(options)
  }
}

/** Point process.resourcesPath at a directory holding the given app-update.yml. */
function bake(baked: string | null): void {
  const dir = mkdtempSync(path.join(tmpdir(), 'hermes-nsis-'))
  if (baked !== null) {
    writeFileSync(path.join(dir, 'app-update.yml'), `provider: generic\nurl: ${baked}\nchannel: stable\n`, 'utf8')
  }
  Object.defineProperty(process, 'resourcesPath', { value: dir, configurable: true })
}

afterEach((): void => {
  vi.restoreAllMocks()
})

describe('the Windows feed base', () => {
  it('asks the moving release directory when the baked base pinned one release', () => {
    bake(`${RELEASES}/releases/download/v2.0.1`)
    const updater = fakeUpdater()

    createNsisStrategy(deps, updater as never)

    expect(updater.feedUrls).toEqual([
      { provider: 'generic', url: `${RELEASES}/releases/latest/download`, channel: 'stable' }
    ])
  })

  it('leaves a canonical baked base to electron-updater', () => {
    bake(`${RELEASES}/releases/latest/download`)
    const updater = fakeUpdater()

    createNsisStrategy(deps, updater as never)

    expect(updater.feedUrls).toEqual([])
  })

  it('leaves another host to electron-updater', () => {
    bake('https://cdn.example.com/feeds')
    const updater = fakeUpdater()

    createNsisStrategy(deps, updater as never)

    expect(updater.feedUrls).toEqual([])
  })

  it('never allows a downgrade', () => {
    bake(`${RELEASES}/releases/download/v2.0.1`)
    const updater = fakeUpdater()

    createNsisStrategy(deps, updater as never)

    expect(updater.allowDowngrade).toBe(false)
    expect(updater.allowPrerelease).toBe(false)
  })
})
