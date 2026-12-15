import { useEffect, useRef, useState } from 'react'
import { useI18n } from '@/i18n'
import { cn } from '@/lib/utils'
import { bootStatusDetail } from '@/lib/boot-copy'
import type { ConnectionState } from '@hermes/shared'

interface CN2InfinitySplashProps {
  /** Lead headline (from boot copy) */
  headline: string
  /** Subtitle line (from boot copy) */
  subtitle: string
  /** Current app version */
  appVersion: string
  /** Called when the gateway is ready and the splash should dismiss */
  onComplete: () => void
  /** Whether to use reduced motion */
  reduceMotion: boolean
  /** Gateway state for dynamic status */
  gatewayState: ConnectionState
  /** Boot progress 0-100 */
  progress: number
}

/**
 * CN2 INTELLIGENCE SYSTEM — Live Animated Infinity Splash
 *
 * Deep midnight-blue cyber architect HUD with:
 * - Animated horizontal infinity (∞) emblem with flowing cyan→violet light streaks
 * - Floating micro-particles and corner constellation nodes
 * - HUD frame with angled corner cuts and telemetry labels
 * - Smooth cyan→violet wave progress pulse
 * - Dynamic gateway boot status readout
 */
export function CN2InfinitySplash({
  headline,
  subtitle,
  appVersion,
  onComplete,
  reduceMotion,
  gatewayState,
  progress,
}: CN2InfinitySplashProps) {
  const { t } = useI18n()
  const statusDetail = bootStatusDetail(t, appVersion)
  const [phase, setPhase] = useState<'loading' | 'ready' | 'exiting'>('loading')
  const [particles, setParticles] = useState<Array<{
    x: number
    y: number
    size: number
    speed: number
    opacity: number
    hue: number
  }>>([])
  const [constellations, setConstellations] = useState<Array<{
    x: number
    y: number
    size: number
    pulse: number
  }>>([])
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animationRef = useRef<number | undefined>(undefined)
  const lastTimeRef = useRef(0)

  // Initialize particles and constellations
  useEffect(() => {
    const newParticles = Array.from({ length: 48 }, (_, i) => ({
      x: Math.random(),
      y: Math.random(),
      size: Math.random() * 1.5 + 0.5,
      speed: Math.random() * 0.3 + 0.1,
      opacity: Math.random() * 0.4 + 0.1,
      hue: Math.random() > 0.5 ? 180 : 270, // cyan or violet
    }))

    const newConstellations = [
      { x: 0.08, y: 0.08, size: 4, pulse: 0 },
      { x: 0.92, y: 0.08, size: 3, pulse: 0.5 },
      { x: 0.08, y: 0.92, size: 3, pulse: 0.3 },
      { x: 0.92, y: 0.92, size: 4, pulse: 0.7 },
      { x: 0.15, y: 0.15, size: 2, pulse: 0.2 },
      { x: 0.85, y: 0.15, size: 2, pulse: 0.8 },
      { x: 0.15, y: 0.85, size: 2, pulse: 0.4 },
      { x: 0.85, y: 0.85, size: 2, pulse: 0.6 },
    ]

    setParticles(newParticles)
    setConstellations(newConstellations)
  }, [])

  // Animation loop for particles and infinity flow
  useEffect(() => {
    if (reduceMotion) return

    const animate = (timestamp: number) => {
      const dt = (timestamp - lastTimeRef.current) / 1000
      lastTimeRef.current = timestamp

      const canvas = canvasRef.current
      if (!canvas) return

      const ctx = canvas.getContext('2d')
      if (!ctx) return

      const { width, height } = canvas
      const centerX = width / 2
      const centerY = height / 2

      // Clear with slight trail for motion blur effect
      ctx.fillStyle = 'rgba(5, 10, 20, 0.15)'
      ctx.fillRect(0, 0, width, height)

      // Draw animated grid
      drawGrid(ctx, width, height, timestamp)

      // Draw corner constellations
      drawConstellations(ctx, width, height, timestamp)

      // Draw floating particles
      drawParticles(ctx, width, height, dt)

      // Draw animated infinity symbol
      drawInfinity(ctx, width, height, timestamp)

      animationRef.current = requestAnimationFrame(animate)
    }

    lastTimeRef.current = performance.now()
    animationRef.current = requestAnimationFrame(animate)

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
      }
    }
  }, [reduceMotion])

  // Canvas drawing functions
  function drawGrid(ctx: CanvasRenderingContext2D, width: number, height: number, time: number) {
    ctx.strokeStyle = 'rgba(0, 229, 255, 0.025)'
    ctx.lineWidth = 0.5

    const gridSize = 60
    const offsetX = (time * 5) % gridSize
    const offsetY = (time * 3) % gridSize

    ctx.beginPath()
    for (let x = -offsetX; x < width + gridSize; x += gridSize) {
      ctx.moveTo(x, 0)
      ctx.lineTo(x, height)
    }
    for (let y = -offsetY; y < height + gridSize; y += gridSize) {
      ctx.moveTo(0, y)
      ctx.lineTo(width, y)
    }
    ctx.stroke()
  }

  function drawConstellations(
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    time: number
  ) {
    constellations.forEach((c, i) => {
      const pulse = Math.sin(time * 0.001 + c.pulse) * 0.3 + 0.7
      const x = c.x * width
      const y = c.y * height

      // Outer glow
      const gradient = ctx.createRadialGradient(x, y, 0, x, y, c.size * 8 * pulse)
      gradient.addColorStop(0, `rgba(0, 229, 255, ${0.08 * pulse})`)
      gradient.addColorStop(1, 'rgba(0, 229, 255, 0)')
      ctx.fillStyle = gradient
      ctx.beginPath()
      ctx.arc(x, y, c.size * 8 * pulse, 0, Math.PI * 2)
      ctx.fill()

      // Core node
      ctx.fillStyle = `rgba(0, 229, 255, ${0.6 * pulse})`
      ctx.beginPath()
      ctx.arc(x, y, c.size * pulse, 0, Math.PI * 2)
      ctx.fill()

      // Crosshair
      ctx.strokeStyle = `rgba(0, 229, 255, ${0.3 * pulse})`
      ctx.lineWidth = 0.5
      ctx.beginPath()
      ctx.moveTo(x - c.size * 4 * pulse, y)
      ctx.lineTo(x + c.size * 4 * pulse, y)
      ctx.moveTo(x, y - c.size * 4 * pulse)
      ctx.lineTo(x, y + c.size * 4 * pulse)
      ctx.stroke()
    })
  }

  function drawParticles(
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    dt: number
  ) {
    setParticles(prev =>
      prev.map(p => {
        const newY = (p.y - p.speed * dt * 0.1) % 1
        const newX = (p.x + Math.sin(Date.now() * 0.0005 + p.y * 10) * 0.001) % 1
        return { ...p, x: newX < 0 ? 1 + newX : newX, y: newY < 0 ? 1 + newY : newY }
      })
    )

    particles.forEach(p => {
      const x = p.x * width
      const y = p.y * height
      const hue = p.hue
      const alpha = p.opacity * (0.5 + 0.5 * Math.sin(Date.now() * 0.002 + p.x * 100))

      ctx.fillStyle = `hsla(${hue}, 100%, 70%, ${alpha})`
      ctx.beginPath()
      ctx.arc(x, y, p.size, 0, Math.PI * 2)
      ctx.fill()
    })
  }

  function drawInfinity(
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    time: number
  ) {
    const centerX = width / 2
    const centerY = height / 2
    const scale = Math.min(width, height) * 0.18

    // Infinity symbol path (two loops)
    const loopRadius = scale * 0.6
    const spacing = scale * 0.35

    // Flowing light along the infinity path
    const flowOffset = (time * 0.05) % (Math.PI * 4)

    // Left loop (cyan)
    drawInfinityLoop(
      ctx,
      centerX - spacing,
      centerY,
      loopRadius,
      time,
      flowOffset,
      180, // cyan hue
      true
    )

    // Right loop (violet)
    drawInfinityLoop(
      ctx,
      centerX + spacing,
      centerY,
      loopRadius,
      time,
      flowOffset + Math.PI * 2,
      270, // violet hue
      false
    )

    // Central crossing glow
    const crossGradient = ctx.createRadialGradient(
      centerX,
      centerY,
      0,
      centerX,
      centerY,
      scale * 0.4
    )
    crossGradient.addColorStop(0, 'rgba(0, 229, 255, 0.15)')
    crossGradient.addColorStop(0.5, 'rgba(168, 85, 247, 0.08)')
    crossGradient.addColorStop(1, 'rgba(0, 229, 255, 0)')
    ctx.fillStyle = crossGradient
    ctx.beginPath()
    ctx.arc(centerX, centerY, scale * 0.4, 0, Math.PI * 2)
    ctx.fill()
  }

  function drawInfinityLoop(
    ctx: CanvasRenderingContext2D,
    cx: number,
    cy: number,
    radius: number,
    time: number,
    flowOffset: number,
    baseHue: number,
    isLeft: boolean
  ) {
    const segments = 64
    const pulse = 0.85 + Math.sin(time * 0.0015) * 0.15

    // Draw the loop path
    for (let i = 0; i < segments; i++) {
      const t1 = (i / segments) * Math.PI * 2
      const t2 = ((i + 1) / segments) * Math.PI * 2

      // Figure-8 parametric
      const x1 = cx + radius * Math.sin(t1)
      const y1 = cy + radius * Math.sin(t1) * Math.cos(t1)
      const x2 = cx + radius * Math.sin(t2)
      const y2 = cy + radius * Math.sin(t2) * Math.cos(t2)

      // Flow position along path
      const flowPos1 = (i / segments) * Math.PI * 2 + flowOffset
      const flowPos2 = ((i + 1) / segments) * Math.PI * 2 + flowOffset
      const intensity1 = (Math.sin(flowPos1 * 4) + 1) * 0.5
      const intensity2 = (Math.sin(flowPos2 * 4) + 1) * 0.5

      const avgIntensity = (intensity1 + intensity2) * 0.5
      const alpha = 0.15 + 0.6 * avgIntensity * pulse

      // Gradient along segment
      const grad = ctx.createLinearGradient(x1, y1, x2, y2)
      const hueShift = avgIntensity * 30
      grad.addColorStop(0, `hsla(${baseHue + hueShift}, 100%, 70%, ${alpha * 0.3})`)
      grad.addColorStop(0.5, `hsla(${baseHue + hueShift}, 100%, 85%, ${alpha})`)
      grad.addColorStop(1, `hsla(${baseHue + hueShift}, 100%, 70%, ${alpha * 0.3})`)

      ctx.strokeStyle = grad
      ctx.lineWidth = 2.5 * (0.7 + 0.3 * avgIntensity) * pulse
      ctx.lineCap = 'round'
      ctx.beginPath()
      ctx.moveTo(x1, y1)
      ctx.lineTo(x2, y2)
      ctx.stroke()

      // Spark particles at peak intensity
      if (avgIntensity > 0.9 && Math.random() < 0.15) {
        const sx = (x1 + x2) / 2
        const sy = (y1 + y2) / 2
        drawSpark(ctx, sx, sy, baseHue)
      }
    }
  }

  function drawSpark(ctx: CanvasRenderingContext2D, x: number, y: number, hue: number) {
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

  // Determine status text based on gateway state
  const getStatusText = () => {
    switch (gatewayState) {
      case 'idle':
      case 'connecting':
        return t.boot.statusDetailConnecting?.replace('{version}', appVersion) ??
          `CONNECTING TO LOCAL GATEWAY • LOADING MEMORIES & MCP TOOLS • v${appVersion}`
      case 'open':
        return t.boot.statusDetailConnected?.replace('{version}', appVersion) ??
          `GATEWAY CONNECTED • INITIALIZING AI OS... • v${appVersion}`
      case 'error':
        return t.boot.statusDetailError?.replace('{version}', appVersion) ??
          `GATEWAY ERROR • RETRYING CONNECTION • v${appVersion}`
      case 'closed':
        return t.boot.statusDetailError?.replace('{version}', appVersion) ??
          `GATEWAY DISCONNECTED • RETRYING CONNECTION • v${appVersion}`
      default:
        return statusDetail
    }
  }

  const dynamicStatus = getStatusText()
  const progressPercent = Math.min(Math.max(progress, 0), 100)

  // Trigger exit when gateway is open
  useEffect(() => {
    if (gatewayState === 'open' && phase === 'loading') {
      setPhase('ready')
      const timer = setTimeout(() => {
        setPhase('exiting')
        setTimeout(onComplete, 300)
      }, 500)
      return () => clearTimeout(timer)
    }
  }, [gatewayState, phase, onComplete])

  if (phase === 'exiting') {
    return null
  }

  return (
    <div
      className="cn2-infinity-splash"
      data-testid="cn2-infinity-splash"
      style={{
        '--progress': `${progressPercent}%`,
      } as React.CSSProperties}
    >
      {/* Canvas for live animations */}
      <canvas
        ref={canvasRef}
        className="cn2-infinity-canvas"
        aria-hidden="true"
        style={{
          position: 'fixed',
          inset: 0,
          width: '100%',
          height: '100%',
          zIndex: 0,
        }}
      />

      {/* HUD Frame with Angled Corners */}
      <div className="cn2-hud-frame" aria-hidden="true">
        <div className="cn2-hud-corner cn2-hud-corner--tl"></div>
        <div className="cn2-hud-corner cn2-hud-corner--tr"></div>
        <div className="cn2-hud-corner cn2-hud-corner--bl"></div>
        <div className="cn2-hud-corner cn2-hud-corner--br"></div>
        <div className="cn2-hud-border cn2-hud-border--top"></div>
        <div className="cn2-hud-border cn2-hud-border--bottom"></div>
        <div className="cn2-hud-border cn2-hud-border--left"></div>
        <div className="cn2-hud-border cn2-hud-border--right"></div>
      </div>

      {/* Corner Telemetry */}
      <div className="cn2-telemetry cn2-telemetry--tl">
        <span className="cn2-telemetry-label">CN2 INTELLIGENCE SYSTEM</span>
      </div>
      <div className="cn2-telemetry cn2-telemetry--br">
        <span className="cn2-telemetry-label">
          v{appVersion} <span className="cn2-telemetry-sep">•</span> SECURE LOCAL INSTANCE
        </span>
      </div>

      {/* Main Content Stack */}
      <div className="cn2-splash-content">
        {/* Infinity Emblem */}
        <div className="cn2-infinity-wrapper" aria-hidden="true">
          <svg className="cn2-infinity-svg" viewBox="0 0 200 100" preserveAspectRatio="xMidYMid meet">
            <defs>
              <linearGradient id="cn2-infinity-gradient-left" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.8" />
                <stop offset="50%" stopColor="#00e5ff" stopOpacity="1" />
                <stop offset="100%" stopColor="#00d4ff" stopOpacity="0.6" />
              </linearGradient>
              <linearGradient id="cn2-infinity-gradient-right" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#a855f7" stopOpacity="0.8" />
                <stop offset="50%" stopColor="#c084fc" stopOpacity="1" />
                <stop offset="100%" stopColor="#d8b4fe" stopOpacity="0.6" />
              </linearGradient>
            </defs>
            {/* Infinity path - figure 8 */}
            <path
              d="M50,50 C30,50 15,35 15,20 C15,10 25,5 35,5 C45,5 55,10 55,20 C55,35 40,50 50,50 C60,50 75,35 75,20 C75,10 85,5 95,5 C105,5 115,10 115,20 C115,35 100,50 90,50 C80,50 65,35 65,20 C65,10 75,5 85,5 C95,5 105,10 105,20 C105,35 90,50 80,50 C70,50 55,35 55,20 C55,10 65,5 75,5 C85,5 95,10 95,20 C95,35 80,50 70,50 C60,50 50,35 50,20 Z"
              fill="none"
              stroke="url(#cn2-infinity-gradient-left)"
              strokeWidth="3"
              strokeLinecap="round"
              style={{
                filter: 'drop-shadow(0 0 8px #00f0ff) drop-shadow(0 0 16px #00f0ff)',
              }}
            />
            <path
              d="M110,50 C130,50 145,35 145,20 C145,10 155,5 165,5 C175,5 185,10 185,20 C185,35 170,50 160,50 C150,50 135,35 135,20 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 Z"
              fill="none"
              stroke="url(#cn2-infinity-gradient-right)"
              strokeWidth="3"
              strokeLinecap="round"
              style={{
                filter: 'drop-shadow(0 0 8px #a855f7) drop-shadow(0 0 16px #a855f7)',
              }}
            />
          </svg>
        </div>

        {/* Typography */}
        <h1 className="cn2-title">{headline}</h1>
        <p className="cn2-subtitle">{subtitle}</p>

        {/* Live Progress Wave */}
        <div className="cn2-progress-wave" role="progressbar" aria-valuenow={progressPercent} aria-valuemin={0} aria-valuemax={100} aria-label="Initialization progress">
          <div
            className="cn2-progress-fill"
            style={{ width: `${progressPercent}%` } as React.CSSProperties}
          />
          <div className="cn2-progress-glow" />
        </div>

        {/* Status Lines */}
        <div className="cn2-status-stack">
          <p className="cn2-status-main">INITIALIZING YOUR AI OS...</p>
          <p className="cn2-status-detail">{dynamicStatus}</p>
        </div>
      </div>

      {/* Boot Step Indicators (optional subtle dots) */}
      <div className="cn2-step-indicators" aria-hidden="true">
        <span className={cn('cn2-step', progress >= 20 && 'active')} />
        <span className={cn('cn2-step', progress >= 40 && 'active')} />
        <span className={cn('cn2-step', progress >= 60 && 'active')} />
        <span className={cn('cn2-step', progress >= 80 && 'active')} />
        <span className={cn('cn2-step', progress >= 100 && 'active')} />
      </div>
    </div>
  )
}