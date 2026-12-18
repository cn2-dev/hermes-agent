import { describe, expect, it } from 'vitest'

import desktopPackage from '../../package.json'

import { APP_VERSION, appVersionLabel } from './app-version'

describe('the shipped app version', (): void => {
  // The copy in this file used to be hand-kept ('2.0.3') while the manifest
  // said 2.0.4, so the splash and the workspace telemetry named a build that
  // was not the running one.
  it("is the desktop package's own version — there is no second copy to drift", (): void => {
    expect(APP_VERSION).toBe(desktopPackage.version)
    expect(APP_VERSION).not.toBe('')
  })

  it('names the running build when the main process has not answered yet', (): void => {
    expect(appVersionLabel('')).toBe(APP_VERSION)
    expect(appVersionLabel(null)).toBe(APP_VERSION)
    expect(appVersionLabel(undefined)).toBe(APP_VERSION)
    expect(appVersionLabel('unknown')).toBe(APP_VERSION)
  })

  it('keeps the version the main process reported', (): void => {
    expect(appVersionLabel('2.0.4')).toBe('2.0.4')
    expect(appVersionLabel('2.0.4+gabc1234')).toBe('2.0.4+gabc1234')
  })
})
