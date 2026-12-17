import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'

import { OpenVerseBrandArtwork } from './openverse-brand-splash'

afterEach(cleanup)

const artwork = (props: Partial<React.ComponentProps<typeof OpenVerseBrandArtwork>> = {}) =>
  render(<OpenVerseBrandArtwork {...props} />)

describe('OpenVerseBrandArtwork', () => {
  it('shows the brand artwork, not a drawn infinity emblem', () => {
    artwork()

    const art = screen.getByTestId('openverse-brand-artwork')
    const image = art.querySelector('img')

    expect(image?.getAttribute('src')).toContain('openverse-welcome-splash.png')
    // The old splash drew its own cyan-purple infinity over the artwork.
    expect(art.querySelector('svg')).toBeNull()
    expect(art.querySelector('canvas')).toBeNull()
  })

  it('offers a real Get Started control over the artwork', () => {
    let pressed = 0

    artwork({ onGetStarted: () => { pressed += 1 } })

    screen.getByRole('button', { name: 'Get Started' }).click()

    expect(pressed).toBe(1)
  })

  it('puts the control on the artwork’s own Get Started button', () => {
    artwork({ onGetStarted: () => undefined })

    const button = screen.getByRole('button', { name: 'Get Started' })

    // Measured off the 576 x 973 artwork: the baked frame spans x 55..519,
    // y 862..921.
    expect(button.style.left).toBe('9.55%')
    expect(button.style.top).toBe('88.59%')
    expect(button.style.width).toBe('80.56%')
    expect(button.style.height).toBe('6.06%')
  })

  it('names the control for the caller when the copy differs', () => {
    artwork({ ctaLabel: 'Continue with Google', onGetStarted: () => undefined })

    expect(screen.getByRole('button', { name: 'Continue with Google' })).toBeTruthy()
  })

  it('renders no control when there is nothing to start', () => {
    artwork()

    expect(screen.queryByRole('button')).toBeNull()
  })
})
