import { readFileSync } from 'node:fs'
import path from 'node:path'

import { load } from 'js-yaml'

import feedContract from '../../update-feed.cjs'

/**
 * The feed electron-builder baked into app-update.yml, which the updater uses
 * without an override.
 */
export function bakedFeedUrl(resourcesPath: string): string | null {
  try {
    const config: unknown = load(readFileSync(path.join(resourcesPath, 'app-update.yml'), 'utf8'))
    const url: unknown = config && typeof config === 'object' && 'url' in config ? config.url : null

    return typeof url === 'string' ? url : null
  } catch {
    return null
  }
}

/**
 * The MOVING base that replaces a version-pinned baked base, or null when
 * there is nothing to replace.
 *
 * A base that names a specific release (`.../releases/download/v2.0.1`) can
 * only ever read that release's feed file, so the install is frozen on that
 * release forever — the v2.0.1 client asked its own release directory for
 * `stable.yml`, read `version: 2.0.1` out of it and correctly reported
 * "You're running the latest version" while v2.0.2 was the latest release.
 * The moving `releases/latest/download` base always serves the newest feed,
 * and the feed files carry absolute asset URLs, so the download still lands
 * in the release that owns the bytes.
 *
 * The baked file stays the authority for WHERE: any other base (R2, a mirror,
 * a custom host) is left exactly as the build intended, so this returns null
 * for them and the runtime keeps reading app-update.yml unchanged.
 */
export function movingFeedUrl(resourcesPath: string): string | null {
  const baked = bakedFeedUrl(resourcesPath)
  if (!baked) {
    return null
  }

  return feedContract.movingReleaseBase(baked)
}
