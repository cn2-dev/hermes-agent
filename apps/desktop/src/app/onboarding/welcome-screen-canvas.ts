import { type RefObject, useEffect, useRef } from 'react'

export interface Particle {
  x: number
  y: number
  size: number
  speed: number
  opacity: number
  hue: number
}

/** The canvas's CSS box and the device-pixel scale its bitmap is drawn at. */
export interface CanvasBitmap {
  /** CSS pixels — the coordinate space the drawing helpers work in. */
  width: number
  height: number
  /** Device pixels per CSS pixel. */
  scale: number
}

/**
 * Size a canvas's bitmap to its CSS box.
 *
 * A canvas that was never sized keeps the 300x150 default bitmap, which the
 * stylesheet then STRETCHES over the whole surface: the art lands in the
 * top-left corner of the bitmap and is blown up to a blurry smear across the
 * screen. The bitmap is sized to the box here (device-pixel aware, so the art
 * is crisp on a HiDPI display) and the drawing happens in CSS pixels.
 */
export function sizeCanvasBitmap(canvas: HTMLCanvasElement): CanvasBitmap {
  const rect = canvas.getBoundingClientRect()
  const scale = Math.min(Math.max(window.devicePixelRatio || 1, 1), 2)
  const width = Math.max(1, Math.round(rect.width))
  const height = Math.max(1, Math.round(rect.height))
  const bitmapWidth = Math.round(width * scale)
  const bitmapHeight = Math.round(height * scale)

  if (canvas.width !== bitmapWidth) {
    canvas.width = bitmapWidth
  }

  if (canvas.height !== bitmapHeight) {
    canvas.height = bitmapHeight
  }

  return { width, height, scale }
}

/**
 * Keep a canvas's bitmap matched to its box and publish the measured size.
 *
 * The measurement lives in a ref: the animation loop reads it every frame and
 * must not re-render the tree to do so.
 */
export function useCanvasBitmap(canvasRef: RefObject<HTMLCanvasElement | null>): RefObject<CanvasBitmap> {
  const bitmapRef = useRef<CanvasBitmap>({ width: 0, height: 0, scale: 1 })

  // eslint-disable-next-line hermes-desktop/no-atom-mirrored-ref -- a measured DOM box, not an atom mirror: the canvas bitmap is sized from the element, not from reactive state
  useEffect((): (() => void) | undefined => {
    const canvas = canvasRef.current

    if (!canvas) {
      return undefined
    }

    const sync = (): void => {
      bitmapRef.current = sizeCanvasBitmap(canvas)
    }

    sync()

    const observer = new ResizeObserver(sync)
    observer.observe(canvas)
    window.addEventListener('resize', sync)

    return () => {
      observer.disconnect()
      window.removeEventListener('resize', sync)
    }
  }, [canvasRef])

  return bitmapRef
}

export const drawGrid = (ctx: CanvasRenderingContext2D, width: number, height: number, time: number): void => {
  ctx.strokeStyle = 'rgba(0, 229, 255, 0.02)'
  ctx.lineWidth = 0.5
  const gridSize = 60
  const offsetX = (time * 5) % 60
  const offsetY = (time * 3) % 60
  ctx.beginPath()
  for (let x = -offsetX; x < width + 60; x += 60) {
    ctx.moveTo(x, 0); ctx.lineTo(x, height)
  }
  for (let y = -offsetY; y < height + 60; y += 60) {
    ctx.moveTo(0, y); ctx.lineTo(width, y)
  }
  ctx.stroke()
}

export const drawParticles = (
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  particles: Particle[],
  setParticles: React.Dispatch<React.SetStateAction<Particle[]>>,
  canvasRef: RefObject<HTMLCanvasElement | null>
): void => {
  setParticles(prev => prev.map(p => {
    const newY = (p.y - p.speed * 0.01) % 1
    const newX = (p.x + Math.sin(Date.now() * 0.0005 + p.y * 10) * 0.001) % 1
    return { ...p, x: newX < 0 ? 1 + newX : newX, y: newY < 0 ? 1 + newY : newY }
  }))

  particles.forEach(p => {
    const x = p.x * width
    const y = p.y * height
    const alpha = p.opacity * (0.5 + 0.5 * Math.sin(Date.now() * 0.002 + p.x * 100))
    ctx.fillStyle = `hsla(${p.hue}, 100%, 70%, ${alpha})`
    ctx.beginPath()
    ctx.arc(x, y, p.size, 0, Math.PI * 2)
    ctx.fill()
  })
}

/**
 * The animated infinity emblem, drawn in the canvas's CSS-pixel space.
 *
 * The canvas bitmap is device-pixel sized, so the crossing glow is measured
 * from the SAME box the loops are drawn in — otherwise it is sized against
 * the bitmap and blooms dpr times too wide.
 */
export const drawInfinity = (ctx: CanvasRenderingContext2D, width: number, height: number, time: number): void => {
  const centerX = width / 2
  const centerY = height / 2

  // Left loop (cyan)
  drawInfinityLoop(ctx, centerX - 30, centerY, 25, time, 0, 180, true)
  // Right loop (violet)
  drawInfinityLoop(ctx, centerX + 30, centerY, 25, time, Math.PI * 2, 270, false)

  // Central crossing glow
  const crossGradient = ctx.createRadialGradient(centerX, centerY, 0, centerX, centerY, 40)
  crossGradient.addColorStop(0, 'rgba(0, 229, 255, 0.15)')
  crossGradient.addColorStop(0.5, 'rgba(168, 85, 247, 0.08)')
  crossGradient.addColorStop(1, 'rgba(0, 229, 255, 0)')
  ctx.fillStyle = crossGradient
  ctx.beginPath()
  ctx.arc(centerX, centerY, 40, 0, Math.PI * 2)
  ctx.fill()
}

export const drawInfinityLoop = (
  ctx: CanvasRenderingContext2D,
  cx: number,
  cy: number,
  radius: number,
  time: number,
  flowOffset: number,
  baseHue: number,
  _isLeft: boolean
): void => {
  const pulse = 0.85 + Math.sin(Date.now() * 0.0015) * 0.15

  for (let i = 0; i < 48; i++) {
    const t1 = (i / 48) * Math.PI * 2
    const t2 = ((i + 1) / 48) * Math.PI * 2

    const x1 = cx + radius * Math.sin(t1)
    const y1 = cy + radius * Math.sin(t1) * Math.cos(t1)
    const x2 = cx + radius * Math.sin(t2)
    const y2 = cy + radius * Math.sin(t2) * Math.cos(t2)

    const flowPos1 = (i / 48) * Math.PI * 2 + Date.now() * 0.05
    const flowPos2 = ((i + 1) / 48) * Math.PI * 2 + Date.now() * 0.05
    const intensity1 = (Math.sin(flowPos1 * 4) + 1) * 0.5
    const intensity2 = (Math.sin(flowPos2 * 4) + 1) * 0.5
    const avgIntensity = (intensity1 + intensity2) * 0.5
    const alpha = 0.15 + 0.6 * avgIntensity

    const grad = ctx.createLinearGradient(x1, y1, x2, y2)
    const hueShift = avgIntensity * 30
    grad.addColorStop(0, `hsla(${baseHue + hueShift}, 100%, 70%, ${alpha * 0.3})`)
    grad.addColorStop(0.5, `hsla(${baseHue + hueShift}, 100%, 85%, ${alpha})`)
    grad.addColorStop(1, `hsla(${baseHue + hueShift}, 100%, 70%, ${alpha * 0.3})`)

    ctx.strokeStyle = grad
    ctx.lineWidth = 2 * (0.7 + 0.3 * avgIntensity)
    ctx.lineCap = 'round'
    ctx.beginPath()
    ctx.moveTo(x1, y1)
    ctx.lineTo(x2, y2)
    ctx.stroke()

    if (avgIntensity > 0.9 && Math.random() < 0.1) {
      drawSpark(ctx, (x1 + x2) / 2, (y1 + y2) / 2, baseHue)
    }
  }
}

export const drawSpark = (ctx: CanvasRenderingContext2D, x: number, y: number, hue: number): void => {
  const size = 2 + Math.random() * 3
  const alpha = 0.8 + Math.random() * 0.2

  const grad = ctx.createRadialGradient(x, y, 0, x, y, size * 3)
  grad.addColorStop(0, `hsla(${hue}, 100%, 90%, ${alpha})`)
  grad.addColorStop(1, `hsla(${hue}, 100%, 50%, 0)`)

  ctx.fillStyle = grad
  ctx.beginPath()
  ctx.arc(x, y, size * 3, 0, Math.PI * 2)
  ctx.fill()
}

// These are placeholder values used by the drawing functions above
// They will be overridden by the actual values passed from the component
const baseHue = 180
const alpha = 0.5