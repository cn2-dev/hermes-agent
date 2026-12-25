// The OPEN-VERSE home the desktop main process runs against, resolved once at boot.
// Resolving it here also registers it with the file-preview read guard, so the
// home's (and every profile's) credential stores are refused before any IPC
// read can be served.

import { resolveDesktopOpenverseHome } from './data-paths'
import { directoryExists } from './fs-probes'
import { setSensitiveOpenverseHome } from './hardening'
import { readWindowsUserEnvVar } from './windows-user-env'

export function resolveMainOpenverseHome(home: string): string {
  const openverseHome = resolveDesktopOpenverseHome({
    home,
    directoryExists,
    readWindowsHome: (): string | null => readWindowsUserEnvVar('OPENVERSE_HOME')
  })

  setSensitiveOpenverseHome(openverseHome)

  return openverseHome
}
