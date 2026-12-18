import desktopPackage from '../../package.json'

/**
 * The shipped OPEN-VERSE Desktop version.
 *
 * Read from the desktop package's own manifest — the same file electron-builder
 * packages into the app — so the welcome splash, the returning-user loading
 * screen and the workspace telemetry cannot name a build that is not the one
 * they are running. A hardcoded copy here drifted from the manifest once
 * already (the manifest said 2.0.4, this file said 2.0.3).
 */
export const APP_VERSION = desktopPackage.version

/**
 * The version a surface names when the main process has not answered yet (or
 * answered without one). The renderer bundle IS the running build, so its own
 * manifest version is the truth the About panel needs — never "unavailable".
 */
export function appVersionLabel(appVersion?: string | null): string {
  const value = appVersion?.trim()

  return value && value !== 'unknown' ? value : APP_VERSION
}
