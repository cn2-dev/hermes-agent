interface NativeFeed {
  /** Feed directory key under the public bucket, no trailing slash.
   *  e.g. "releases/darwin/stable" | "releases/linux/canary" */
  directory: string
  /** Validated slug; existence is resolved through R2. */
  channel: string
  /** electron-updater manifest filename. e.g. "stable-mac.yml" | "canary-linux-arm64.yml" */
  fileName: string
  /** Legacy nonstable feeds admit prereleases. */
  allowPrerelease: boolean
}

/**
 * Feed layout contract shared by the desktop runtime and the release
 * pipeline. `light` selects the Light-variant feed directory.
 * The generic-provider feed URL is PUBLIC_URL + '/' + directory + '/' + fileName.
 */
declare function darwinFeed(channel: string, light?: boolean): NativeFeed

/**
 * The AppImage feed: "releases/linux/<channel>", with electron-updater's
 * "<channel>-linux.yml" on x64 and "<channel>-linux-<arch>.yml" elsewhere.
 */
declare function linuxFeed(channel: string, arch: string): NativeFeed

/** Validate and canonicalize the public updater feed base URL. */
declare function feedBaseUrl(raw: string | undefined): string | undefined

/**
 * The one channel name OPEN-VERSE publishes under and every installed client
 * asks for. electron-builder writes the feed files under it: stable.yml
 * (Windows), stable-mac.yml (macOS), stable-linux.yml (Linux).
 */
declare const STABLE_CHANNEL: 'stable'

/**
 * The one feed base every installed OPEN-VERSE client resolves against: the
 * moving `releases/latest/download` directory, never a versioned one.
 */
declare const STABLE_GITHUB_RELEASE_BASE: string

/**
 * Canonicalize a feed base so it can never pin one release directory: a
 * trailing `releases/download/v<version>` becomes `releases/latest/download`.
 */
declare function stableReleaseBase(raw: string): string

/**
 * The moving base that replaces a version-pinned feed base, or null when the
 * base does not pin a release.
 */
declare function movingReleaseBase(raw: string): string | null

declare const contract: {
  STABLE_CHANNEL: typeof STABLE_CHANNEL
  STABLE_GITHUB_RELEASE_BASE: typeof STABLE_GITHUB_RELEASE_BASE
  stableReleaseBase: typeof stableReleaseBase
  movingReleaseBase: typeof movingReleaseBase
  darwinFeed: typeof darwinFeed
  linuxFeed: typeof linuxFeed
  feedBaseUrl: typeof feedBaseUrl
}
export = contract
