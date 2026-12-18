// @vitest-environment node
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

// The welcome screen (the one-time first-install experience) and the chat
// landing dashboard both draw a HUD frame and a corner telemetry block, and
// they both call them ".cn2-hud-*" / ".cn2-telemetry*". Two stylesheets, two
// owners, one class name: the later stylesheet's rule won for BOTH surfaces.
// The welcome screen's "bottom: 20px" therefore pushed the dashboard's
// NEURAL LINK status footer down into the composer's band, and the
// dashboard's rounded HUD corners reached the welcome screen's angled ones.
//
// Each surface now owns its rules, and this test keeps it that way: an
// unscoped rule in either stylesheet leaks into the other surface again.

const HERE = dirname(fileURLToPath(import.meta.url))

function readCss(path: string): string {
  return readFileSync(path, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')
}

/** Every rule's selector, split on commas outside parentheses. */
function selectorsOf(css: string): { selector: string; line: number }[] {
  const found: { selector: string; line: number }[] = []

  css.split('\n').forEach((raw, index) => {
    const brace = raw.indexOf('{')
    if (brace < 0) return
    const prelude = raw.slice(0, brace).trim()
    // An at-rule ("@media ...") opens a block, not a selector.
    if (!prelude || prelude.startsWith('@')) return
    for (const part of prelude.split(',')) {
      const selector = part.trim()
      if (selector) found.push({ selector, line: index + 1 })
    }
  })

  return found
}

/** The rules of a stylesheet that style one of the shared class names. */
function sharedRules(path: string): { selector: string; line: number }[] {
  return selectorsOf(readCss(path)).filter(rule => /\.cn2-(?:hud-|telemetry)/.test(rule.selector))
}

describe('the two CN2 surfaces own their shared class names', () => {
  it('scopes the welcome screen\'s HUD and telemetry to the welcome screen', () => {
    const rules = sharedRules(join(HERE, '../onboarding/welcome-screen.css'))

    expect(rules.length).toBeGreaterThan(0)
    for (const rule of rules) {
      expect(
        rule.selector.startsWith('.cn2-welcome-screen '),
        `${rule.selector} (line ${rule.line}) must be scoped to the welcome screen`
      ).toBe(true)
    }
  })

  it('scopes the landing dashboard\'s HUD and corner telemetry to the dashboard', () => {
    const rules = sharedRules(join(HERE, 'landing-dashboard.css'))
    // The telemetry STRIP (the "tasks completed / agents active" row) has no
    // counterpart on the welcome screen, so it keeps the plain class names.
    const stripOnly = /^\.cn2-telemetry-(?:strip|grid|item|metric|divider|label-text)$/
    const cornerRules = rules.filter(rule => !stripOnly.test(rule.selector))

    expect(cornerRules.length).toBeGreaterThan(0)
    for (const rule of cornerRules) {
      expect(
        rule.selector.startsWith('.cn2-landing-dashboard '),
        `${rule.selector} (line ${rule.line}) must be scoped to the landing dashboard`
      ).toBe(true)
    }
  })
})
