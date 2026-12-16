'use strict'

// The ONE channel name OPEN-VERSE publishes under and every installed client
// asks for. The runtime resolves it from the install stamp ('stable' for a
// stable tag, 'canary' for a canary) and electron-builder writes the feed
// files under the publish channel: stable.yml (Windows), stable-mac.yml
// (macOS) and stable-linux.yml (Linux). Both sides must name the same
// channel, or the updater asks for a file the release never published.
const STABLE_CHANNEL = 'stable'

// The one base every installed OPEN-VERSE client resolves its feed against:
// the MOVING `releases/latest/download` directory, never a versioned one.
// The base is baked into app-update.yml for the life of the build, so a
// versioned base pins that install to the release directory it shipped with
// and it can never see a newer feed — that is exactly what froze v2.0.1 on
// "You're running the latest version" after v2.0.2 shipped. The feed files
// carry ABSOLUTE asset URLs, so the download still lands in the release that
// owns the bytes whichever release directory served the feed.
const STABLE_GITHUB_RELEASE_BASE = 'https://github.com/cn2-dev/open-verse-releases/releases/latest/download'

/**
 * The MOVING base that replaces a version-pinned base, or null when the base
 * does not pin a release.
 *
 * A base that names a specific release (`.../releases/download/v2.0.1`) can
 * only ever read that release's feed file, so the install is frozen on that
 * release forever. The moving `.../releases/latest/download` base always
 * serves the newest feed, and the feed files carry absolute asset URLs, so
 * the download still lands in the release that owns the bytes. Every other
 * base (R2, a mirror, a custom host) is left exactly as the build intended.
 * An ASSET url (`.../releases/download/v2.0.1/<file>`) is not a base and
 * must survive untouched — only a trailing version segment is rewritten.
 * @param {string} raw
 * @returns {string | null}
 */
function movingReleaseBase(raw) {
  const trimmed = raw.trim().replace(/\/+$/, '')
  const pinned = /\/releases\/download\/v[^/]+$/i

  return pinned.test(trimmed) ? trimmed.replace(pinned, '/releases/latest/download') : null
}

/**
 * The canonical form of a feed base: no trailing slash, and never a base
 * that pins one release directory.
 * @param {string} raw
 * @returns {string}
 */
function stableReleaseBase(raw) {
  const moving = movingReleaseBase(raw)

  return moving ?? raw.trim().replace(/\/+$/, '')
}

/** @param {string} channel */
function channelName(channel) {
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(channel) || channel.length > 32 ||
      /^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/.test(channel)) {
    throw new TypeError('Invalid channel name')
  }
  return channel
}

// Historical native URLs are a compatibility layout, not a channel registry.
/** @param {string} channel @param {boolean} light */
function darwinFeed(channel, light = false) {
  channelName(channel)
  return {
    directory: `releases/darwin/${light ? 'light/' : ''}${channel}`,
    channel,
    fileName: `${channel}-mac.yml`,
    allowPrerelease: channel !== 'stable'
  }
}

// electron-updater names Linux feeds <channel>-linux.yml on x64 and adds the arch elsewhere
// (Provider.getChannelFilePrefix); electron-builder writes the same names (getArchPrefixForUpdateFile).
/** @param {string} channel @param {string} arch */
function linuxFeed(channel, arch) {
  channelName(channel)
  return {
    directory: `releases/linux/${channel}`,
    channel,
    fileName: `${channel}-linux${arch === 'x64' ? '' : `-${arch}`}.yml`,
    allowPrerelease: channel !== 'stable'
  }
}

// The feed origin is baked into app-update.yml and trusted by every
// installed client for the life of the build, so the CI var must be a
// canonical https base: no credentials, query, or fragment, spelled exactly
// as the URL parser re-serializes it (a trailing slash is tolerated, as the
// Python release scripts do). Anything else is a misconfigured release
// environment and must fail the build, not ship.
/** @param {string | undefined} raw @returns {string | undefined} */
function feedBaseUrl(raw) {
  if (raw === undefined || raw === '') return undefined
  let url
  try {
    url = new URL(raw)
  } catch {
    throw new TypeError(`CLOUDFLARE_R2_PUBLIC_URL is not a URL: ${raw}`)
  }
  const canonical = url.origin + url.pathname.replace(/\/+$/, '')
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || canonical !== raw.replace(/\/+$/, '')) {
    throw new TypeError(`CLOUDFLARE_R2_PUBLIC_URL must be a canonical https base (got ${raw}, expected ${canonical})`)
  }
  return canonical
}

module.exports = { STABLE_CHANNEL, STABLE_GITHUB_RELEASE_BASE, stableReleaseBase, movingReleaseBase, darwinFeed, linuxFeed, feedBaseUrl }
