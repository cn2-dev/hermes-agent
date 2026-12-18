// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'

import { sizeCanvasBitmap } from './welcome-screen-canvas'

function canvasWithBox(width: number, height: number): HTMLCanvasElement {
  const canvas = document.createElement('canvas')

  canvas.getBoundingClientRect = (): DOMRect =>
    ({ width, height, top: 0, left: 0, right: width, bottom: height, x: 0, y: 0, toJSON: () => ({}) }) as DOMRect

  return canvas
}

describe('canvas bitmap sizing', (): void => {
  it('matches the canvas box instead of the 300x150 default', (): void => {
    const canvas = canvasWithBox(1280, 720)
    const bitmap = sizeCanvasBitmap(canvas)

    expect(bitmap.width).toBe(1280)
    expect(bitmap.height).toBe(720)
    expect(canvas.width).toBe(1280)
    expect(canvas.height).toBe(720)
  })

  it('scales the bitmap with the display, and keeps drawing in CSS pixels', (): void => {
    const original = window.devicePixelRatio
    Object.defineProperty(window, 'devicePixelRatio', { configurable: true, value: 2 })

    try {
      const canvas = canvasWithBox(800, 600)
      const bitmap = sizeCanvasBitmap(canvas)

      expect(bitmap.scale).toBe(2)
      expect(canvas.width).toBe(1600)
      expect(canvas.height).toBe(1200)
      // The drawing helpers work in CSS pixels; the transform scales them.
      expect(bitmap.width).toBe(800)
      expect(bitmap.height).toBe(600)
    } finally {
      Object.defineProperty(window, 'devicePixelRatio', { configurable: true, value: original })
    }
  })

  it('never collapses to a zero-sized bitmap', (): void => {
    const canvas = canvasWithBox(0, 0)
    const bitmap = sizeCanvasBitmap(canvas)

    expect(bitmap.width).toBe(1)
    expect(bitmap.height).toBe(1)
    expect(canvas.width).toBe(1)
    expect(canvas.height).toBe(1)
  })
})
