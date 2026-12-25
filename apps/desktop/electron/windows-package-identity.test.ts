// The Windows package's identity and artwork are what the user sees before
// the app ever opens: the installer name, the executable, the Start menu
// entry, the icon. A build that names itself "Electron" produces a Start
// menu entry under E with the stock Electron icon — the packaging config
// now refuses to build that, and these tests hold the contract.
import fs from 'node:fs'
import { createRequire } from 'node:module'
import path from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

const require = createRequire(import.meta.url)

const APP_ROOT = path.resolve(import.meta.dirname, '..')
const CONFIG_FILE = path.join(APP_ROOT, 'electron-builder.config.cjs')
const IDENTITY_FILE = path.join(APP_ROOT, 'product-identity.cjs')

/** The packaging config, read with the shipped variant. */
function loadBuilderConfig(): any {
  delete require.cache[require.resolve(CONFIG_FILE)]
  delete require.cache[require.resolve(IDENTITY_FILE)]
  return require(CONFIG_FILE)
}

afterEach((): void => {
  vi.unstubAllEnvs()
  // The mis-branded-identity case swaps the identity module in the cache;
  // drop it again so no other file reads the stand-in.
  delete require.cache[require.resolve(CONFIG_FILE)]
  delete require.cache[require.resolve(IDENTITY_FILE)]
})

describe('the shipped Windows package identity', () => {
  it('names itself OPEN-VERSE everywhere the user sees it', () => {
    vi.stubEnv('OPENVERSE_DESKTOP_VARIANT', 'bundled')
    const config = loadBuilderConfig()

    expect(config.productName).toBe('OPEN-VERSE')
    expect(config.appId).toBe('dev.cn2.openverse')
    expect(config.win.executableName).toBe('OPEN-VERSE')
    expect(config.nsis.shortcutName).toBe('OPEN-VERSE')
    expect(config.nsis.createStartMenuShortcut).toBe(true)
    expect(config.nsis.createDesktopShortcut).toBe(true)
  })

  it('ships a real multi-size Windows icon', () => {
    vi.stubEnv('OPENVERSE_DESKTOP_VARIANT', 'bundled')
    const config = loadBuilderConfig()

    const icon = path.join(APP_ROOT, config.win.icon)
    expect(fs.existsSync(icon)).toBe(true)

    const buffer = fs.readFileSync(icon)
    expect(buffer.readUInt16LE(0)).toBe(0) // reserved
    expect(buffer.readUInt16LE(2)).toBe(1) // 1 = icon
    const count = buffer.readUInt16LE(4)
    const sizes = new Set<number>()
    for (let index = 0; index < count; index++) {
      const entry = 6 + index * 16
      sizes.add(buffer.readUInt8(entry) || 256)
    }
    // The Start menu and the taskbar ask for 32; the installer and the shell
    // ask for 256. A file with neither renders as a blank square.
    expect(sizes.has(32)).toBe(true)
    expect(sizes.has(256)).toBe(true)
  })

  it('refuses to build a package that brands itself Electron', () => {
    vi.stubEnv('OPENVERSE_DESKTOP_VARIANT', 'bundled')

    const real = require(IDENTITY_FILE)
    require.cache[require.resolve(IDENTITY_FILE)] = {
      id: IDENTITY_FILE,
      filename: IDENTITY_FILE,
      loaded: true,
      exports: { ...real, displayName: 'Electron', windowsExecutableName: 'Electron' }
    } as unknown as NodeModule
    delete require.cache[require.resolve(CONFIG_FILE)]

    expect(() => require(CONFIG_FILE)).toThrow(/Windows package identity/)
  })
})

