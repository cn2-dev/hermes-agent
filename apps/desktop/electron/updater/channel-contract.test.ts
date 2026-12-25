import { createRequire } from 'node:module'
import path from 'node:path'

import { GenericProvider } from 'electron-updater/out/providers/GenericProvider'
import { afterEach, describe, expect, it, vi } from 'vitest'

import feedContract from '../../update-feed.cjs'
import { packagedReleaseChannel } from '../app-version'

const require = createRequire(import.meta.url)

/** The packaging config, read with the shipped variant so the feed is the one we ship. */
function loadBuilderConfig(): any {
  const file = path.resolve(import.meta.dirname, '..', '..', 'electron-builder.config.cjs')
  delete require.cache[require.resolve(file)]

  return require(file)
}

afterEach((): void => {
  vi.unstubAllEnvs()
  vi.resetModules()
})

describe('the auto-updater channel contract', () => {
  it('publishes every platform under the one channel the client asks for', () => {
    vi.stubEnv('OPENVERSE_DESKTOP_VARIANT', 'bundled')
    const config = loadBuilderConfig()
    // Version-INDEPENDENT base: an installed build bakes this into
    // app-update.yml for life, so a versioned URL would freeze the check on
    // the release that shipped it. The feed files carry absolute asset URLs.
    const expected = {
      provider: 'generic',
      url: 'https://github.com/cn2-dev/open-verse-releases/releases/latest/download',
      channel: feedContract.STABLE_CHANNEL
    }

    // The top-level publish config owns the Windows installer; mac and Linux
    // each carry their own. All three must name the SAME channel, or one
    // platform asks the release for a feed file it never published.
    expect(config.publish).toEqual([expected])
    expect(config.mac.publish).toEqual([expected])
    expect(config.linux.publish).toEqual([expected])
  })

  it('never bakes a feed base that pins one release', () => {
    // A base that names a specific release can only ever read that release's
    // feed file, so the install is frozen on it forever — that is what left
    // v2.0.1 reporting "You're running the latest version" after v2.0.2
    // shipped. The packaging base is corrected whatever the build asked for.
    vi.stubEnv('OPENVERSE_DESKTOP_VARIANT', 'bundled')
    vi.stubEnv('OPEN_VERSE_RELEASE_BASE_URL', 'https://github.com/cn2-dev/open-verse-releases/releases/download/v2.0.1')

    const config = loadBuilderConfig()

    expect(config.publish[0].url).toBe(feedContract.STABLE_GITHUB_RELEASE_BASE)
  })

  it('normalizes only a version-pinned base', () => {
    // The moving base and every other host are left exactly as they are.
    expect(feedContract.stableReleaseBase(feedContract.STABLE_GITHUB_RELEASE_BASE)).toBe(
      feedContract.STABLE_GITHUB_RELEASE_BASE
    )
    expect(feedContract.stableReleaseBase('https://cdn.example.com/feeds')).toBe('https://cdn.example.com/feeds')
    // An ASSET url is not a base and must survive untouched.
    expect(
      feedContract.stableReleaseBase('https://github.com/cn2-dev/open-verse-releases/releases/download/v2.0.1/app.exe')
    ).toBe('https://github.com/cn2-dev/open-verse-releases/releases/download/v2.0.1/app.exe')
  })

  it('resolves the stable runtime channel to the published channel', () => {
    // The install stamp names the release; the channel the client asks for
    // must be the one the release published its feed files under.
    const stamp = {
      schemaVersion: 1,
      commit: null,
      commitDate: null,
      branch: null,
      builtAt: null,
      dirty: false,
      source: 'build',
      distribution: 'desktop-app',
      updateMechanism: 'electron-updater',
      baseVersion: '2.0.0',
      displayVersion: '2.0.0',
      distance: null,
      payload: 'bundled',
      tag: 'v2.0.0'
    } as never

    expect(packagedReleaseChannel(stamp)).toBe(feedContract.STABLE_CHANNEL)
  })

  it.each([
    ['win32', '', 'stable.yml'],
    ['darwin', '-mac', 'stable-mac.yml'],
    ['linux', '-linux', 'stable-linux.yml']
  ])('asks the release for the %s feed file the publisher writes', async (platform, suffix, fileName) => {
    // The Linux feed file carries the architecture suffix for every arch but
    // x64, and the release ships the x64 AppImage.
    vi.stubEnv('TEST_UPDATER_ARCH', 'x64')
    const requested: string[] = []
    const executor = {
      request: async (options: { protocol: string; hostname: string; path: string }): Promise<string> => {
        requested.push(`${options.protocol}//${options.hostname}${options.path}`)

        return 'version: 2.0.0\nfiles:\n  - url: OPEN-VERSE-2.0.0.AppImage\n    sha512: x\npath: OPEN-VERSE-2.0.0.AppImage\nsha512: x\n'
      }
    }
    type Options = ConstructorParameters<typeof GenericProvider>

    const provider = new GenericProvider(
      { provider: 'generic', url: 'https://github.com/cn2-dev/open-verse-releases/releases/latest/download' },
      { channel: feedContract.STABLE_CHANNEL } as Options[1],
      {
        platform: platform as 'win32' | 'darwin' | 'linux',
        isUseMultipleRangeRequest: true,
        executor: executor as unknown as Options[2]['executor']
      }
    )

    await provider.getLatestVersion()

    expect(requested).toEqual([
      `https://github.com/cn2-dev/open-verse-releases/releases/latest/download/${fileName}`
    ])
    expect(suffix).toBe(fileName.replace('stable', '').replace('.yml', ''))
  })

  it('keeps absolute asset URLs in the feed pointing at the release that owns them', () => {
    // The published feeds carry absolute URLs so the download never depends
    // on which release directory served the feed (the version-independent
    // check base vs. the versioned asset release). electron-updater resolves
    // file URLs through newUrlFromBase, which must pass those through.
    const { newUrlFromBase } = require('electron-updater/out/util') as {
      newUrlFromBase: (pathname: string, baseUrl: URL) => URL
    }
    const base = new URL('https://github.com/cn2-dev/open-verse-releases/releases/latest/download/')
    const asset =
      'https://github.com/cn2-dev/open-verse-releases/releases/download/v2.0.1/OPEN-VERSE-2.0.1-win64-setup.exe'

    expect(newUrlFromBase(asset, base).href).toBe(asset)
    expect(newUrlFromBase('OPEN-VERSE-2.0.1-win64-setup.exe', base).href).toBe(
      'https://github.com/cn2-dev/open-verse-releases/releases/latest/download/OPEN-VERSE-2.0.1-win64-setup.exe'
    )
  })
})

