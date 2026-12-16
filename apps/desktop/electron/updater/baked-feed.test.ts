import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'

import { describe, expect, it } from 'vitest'

import { bakedFeedUrl, movingFeedUrl } from './baked-feed'

const RELEASES = 'https://github.com/cn2-dev/open-verse-releases'

/** A resources directory holding the app-update.yml electron-builder baked. */
function resourcesWith(baked: string | null): string {
  const dir = mkdtempSync(path.join(tmpdir(), 'hermes-app-update-'))
  if (baked !== null) {
    writeFileSync(path.join(dir, 'app-update.yml'), `provider: generic\nurl: ${baked}\nchannel: stable\n`, 'utf8')
  }

  return dir
}

describe('the baked feed base', () => {
  it('reads the base electron-builder baked into app-update.yml', () => {
    const resources = resourcesWith(`${RELEASES}/releases/latest/download`)

    expect(bakedFeedUrl(resources)).toBe(`${RELEASES}/releases/latest/download`)
  })

  it('has no answer without an app-update.yml', () => {
    expect(bakedFeedUrl(resourcesWith(null))).toBeNull()
  })

  it('replaces a base that pinned one release with the moving base', () => {
    // The v2.0.1 shape: the client could only ever ask the v2.0.1 release
    // directory for stable.yml, so it stayed on v2.0.1 forever.
    const resources = resourcesWith(`${RELEASES}/releases/download/v2.0.1`)

    expect(movingFeedUrl(resources)).toBe(`${RELEASES}/releases/latest/download`)
  })

  it('leaves the moving base alone', () => {
    // Nothing to correct: electron-updater keeps reading app-update.yml.
    const resources = resourcesWith(`${RELEASES}/releases/latest/download`)

    expect(movingFeedUrl(resources)).toBeNull()
  })

  it('leaves another host alone', () => {
    const resources = resourcesWith('https://cdn.example.com/feeds')

    expect(movingFeedUrl(resources)).toBeNull()
  })

  it('leaves a base with a trailing slash alone', () => {
    // The trailing slash is not a version pin: the base already names the
    // moving directory and must be left to electron-updater.
    const resources = resourcesWith(`${RELEASES}/releases/latest/download/`)

    expect(movingFeedUrl(resources)).toBeNull()
  })
})
