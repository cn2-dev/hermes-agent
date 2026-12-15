import { atom, computed } from 'nanostores'

import { recordIaAction } from './ia-metrics'
import { $desktopOnboarding } from './onboarding'

const WELCOME_SEEN_KEY = 'openverse-welcome-seen-v1'

function readWelcomeSeen(): boolean {
  if (typeof window === 'undefined') {
    return false
  }
  try {
    return window.localStorage.getItem(WELCOME_SEEN_KEY) === '1'
  } catch {
    return false
  }
}

function writeWelcomeSeen(value: boolean) {
  if (typeof window === 'undefined') {
    return
  }
  try {
    if (value) {
      window.localStorage.setItem(WELCOME_SEEN_KEY, '1')
    } else {
      window.localStorage.removeItem(WELCOME_SEEN_KEY)
    }
  } catch {
    // localStorage unavailable — degrade silently
  }
}

export const $welcomeSeen = atom<boolean>(readWelcomeSeen())

export const $showWelcomeScreen = computed(
  [$desktopOnboarding, $welcomeSeen],
  (onboarding, welcomeSeen) => {
    // Show welcome screen if:
    // - Not yet seen (first install)
    // - Onboarding is not manually triggered
    // - Onboarding is not already configured
    return !welcomeSeen && !onboarding.configured && !onboarding.manual
  }
)

export function markWelcomeSeen(): void {
  writeWelcomeSeen(true)
  $welcomeSeen.set(true)
  recordIaAction('ia.splash.first_time_shown', 'state')
}

export function resetWelcomeSeen(): void {
  writeWelcomeSeen(false)
  $welcomeSeen.set(false)
}