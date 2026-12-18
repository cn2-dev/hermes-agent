import { readFileSync } from 'node:fs'
import path from 'node:path'

import feedContract from '../update-feed.cjs'

import { isCanaryTag } from './feature-flags'
import type { InstallStamp } from './install-stamp'
import { COMMIT_BUILD_UPDATE_MESSAGE } from './updater/external'

export interface AppVersionInfo {
  appVersion: string
  baseVersion?: string
  channel?: string | null
  sequence?: number
  buildId?: string
  distance?: number
  commit?: string | null
  branch?: string | null
  source?: InstallStamp['source']
  distribution?: string
  updateMechanism?: InstallStamp['updateMechanism']
  /** The artifact kind of the app carrying this version info ('bootstrap' |
   *  'bundled' | 'light'). The Distribution label keys on it: a bootstrap
   *  artifact is the old-style installer shell over a managed checkout. */
  payload?: InstallStamp['payload']
  /** True when the runtime checkout carries the bootstrap installers'
   *  `.hermes-bootstrap-complete` receipt — install.sh / install.ps1 (or the
   *  desktop bootstrap) created it, as opposed to a manual git clone. */
  installedByScript?: boolean
  dirty?: boolean
}

/** A release channel is an artifact identity, not a user preference. */
export function packagedReleaseChannel(stamp: Readonly<InstallStamp> | null): string | null {
  if (stamp?.channelBuild) {
    return stamp.channelBuild.channel
  }

  if (!stamp?.tag || stamp.source === 'commit-build') {
    return null
  }

  // The stable channel is the name the release publishes its feed files
  // under (stable.yml / stable-mac.yml / stable-linux.yml), so the client and
  // the publisher can never drift apart.
  return isCanaryTag(stamp.tag) ? 'canary' : feedContract.STABLE_CHANNEL
}

/** Values that mean "no version known" rather than a real release: the empty
 *  backend reply, the backend's own unknown marker, and the 0.0.0 placeholder
 *  both package.json files carry on main (real releases are date-based, and
 *  channel builds override the version at pack time). Repeating any of these
 *  in About is how the panel ends up reporting Version 0.0.0 (#124581). */
const PLACEHOLDER_VERSIONS = new Set(['', '0.0.0', 'v0.0.0', 'unknown'])

function firstRealVersion(candidates: Array<string | null | undefined>): string {
  for (const candidate of candidates) {
    if (candidate && !PLACEHOLDER_VERSIONS.has(candidate)) {
      return candidate
    }
  }

  return ''
}

/**
 * The version in the app bundle's own package.json, or '' when it cannot be
 * read. Inside a packaged app the file lives in app.asar, which Electron's
 * patched fs reads like any other file.
 */
export function packageJsonVersion(appPath: string): string {
  try {
    const raw = readFileSync(path.join(appPath, 'package.json'), 'utf8')
    const parsed: unknown = JSON.parse(raw)

    if (parsed && typeof parsed === 'object' && 'version' in parsed && typeof parsed.version === 'string') {
      return parsed.version
    }
  } catch {
    // A bundle without a readable package.json: the runtime's answer stands.
  }

  return ''
}

/**
 * The app's OWN version — the one About & Updates must name.
 *
 * `app.getVersion()` is the ground truth (Electron reads it from the bundle's
 * package.json); the package.json itself is the fallback for a runtime that
 * reports a placeholder (the 0.0.0 both package.json files carry on main).
 * The remote backend's version is never this: that is the gateway's row.
 */
export function clientAppVersion(app: { getVersion(): string; getAppPath(): string }): string {
  return firstRealVersion([app.getVersion(), packageJsonVersion(app.getAppPath())])
}

/** The channel build's own label: source version, channel, sequence, commit. */
function channelBuildVersion(build: NonNullable<InstallStamp['channelBuild']>): string {
  return `${build.sourceVersion} (${build.channel} #${build.sequence}, ${build.commit.slice(0, 8)})`
}

/**
 * The version of the RUNTIME this artifact carries — the bundled agent, not
 * the desktop app around it.
 *
 * A bundled artifact's stamp records the payload it shipped (the source tree
 * it was built from); a source install has no stamp and answers with the app's
 * own version.
 */
export function bundledRuntimeVersion(stamp: Readonly<InstallStamp> | null, packageVersion: string): string {
  if (!stamp) {
    return packageVersion
  }

  const build = stamp.channelBuild

  return build
    ? channelBuildVersion(build)
    : firstRealVersion([stamp.displayVersion, stamp.baseVersion, packageVersion])
}

/** Map version info to the native About panel string. Unlike the renderer —
 *  which renders '' as its localized "unavailable" copy — an empty
 *  applicationVersion falls back to the bundle version (the 0.0.0 placeholder
 *  on local builds), so unknown must become an explicit label. Commit
 *  spelling matches the backend's untagged-checkout display_version
 *  (`git.<short>[.dirty]`).
 *  ponytail: English-only fallback; localize if the native panel ever needs it. */
export function nativeAboutVersion(info: AppVersionInfo): string {
  const version = firstRealVersion([info.appVersion, info.baseVersion])

  if (version) {
    return version
  }

  if (info.commit && !/^0+$/.test(info.commit)) {
    return `git.${info.commit.slice(0, 7)}${info.dirty ? '.dirty' : ''}`
  }

  return 'unknown'
}

/** The backend may live on another machine and run a different release. */
export function appVersionInfo(
  stamp: Readonly<InstallStamp> | null,
  runtimeVersion: string,
  packageVersion: string
): AppVersionInfo {
  if (!stamp) {
    return { appVersion: firstRealVersion([runtimeVersion, packageVersion]), baseVersion: packageVersion }
  }

  const build = stamp.channelBuild

  return {
    appVersion: build
      ? channelBuildVersion(build)
      : stamp.payload === 'bootstrap'
        ? // A source install: the checkout's runtime IS the app, so its version
          // is the app's version.
          firstRealVersion([runtimeVersion, stamp.displayVersion, stamp.baseVersion, packageVersion])
        : // A PACKAGED app: its own version (app.getVersion(), the package.json
          // fallback) is the app's version. The baked stamp fills in when the
          // bundle carries the 0.0.0 placeholder; the remote runtime's version
          // never does — that is the gateway's row, not this app's.
          firstRealVersion([packageVersion, stamp.displayVersion, stamp.baseVersion]),
    baseVersion: build?.sourceVersion ?? stamp.baseVersion ?? undefined,
    sequence: build?.sequence,
    buildId: build?.buildId,
    channel: packagedReleaseChannel(stamp),
    distance: stamp.distance ?? undefined,
    commit: stamp.commit,
    branch: stamp.branch,
    source: stamp.source ?? undefined,
    distribution: stamp.distribution ?? undefined,
    updateMechanism: stamp.updateMechanism,
    payload: stamp.payload,
    dirty: stamp.dirty
  }
}

export function assertSourceUpdateChannel(stamp: Readonly<InstallStamp> | null): void {
  if (stamp?.source === 'commit-build') {
    throw new Error(COMMIT_BUILD_UPDATE_MESSAGE)
  }

  if (stamp && stamp.payload !== 'bootstrap') {
    throw new Error('This package has a fixed update channel. Install the other package to change channels.')
  }
}
