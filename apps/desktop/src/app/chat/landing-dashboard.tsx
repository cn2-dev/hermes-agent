import { useStore } from '@nanostores/react'
import { useEffect, useRef, useState } from 'react'
import { useLandingDashboardCopy } from '@/i18n/landing-dashboard'
import { APP_VERSION } from '@/lib/app-version'
import { $gatewayState } from '@/store/session'
import { Button } from '@/components/ui/button'

import {
  drawGrid,
  drawParticles,
  useCanvasBitmap,
} from '@/app/onboarding/welcome-screen-canvas'

import './landing-dashboard.css'

interface LandingDashboardProps {
  /** Whether this is a returning user (has tasks) */
  hasTasks: boolean
  /** Called when user clicks to create a new task */
  onNewTask: () => void
  /** Called when user clicks a capability card */
  onCapabilityClick: (capability: string) => void
}

interface CapabilityCard {
  id: string
  title: string
  description: string
  icon: string
  gradient: string
}

/**
 * The HUD's link state, read from the gateway's own connection state.
 *
 * These two readouts used to be hardcoded ("● ONLINE", "● CONNECTED"), so the
 * landing screen claimed a live local gateway while the workspace banner said
 * "Still connecting to the local gateway" — two truths, one of them fiction.
 */
function gatewayLinkStatus(state: string): { system: string; systemClass: string; link: string; linkClass: string } {
  if (state === 'open') {
    return {
      system: '● ONLINE',
      systemClass: 'cn2-status-online',
      link: '● CONNECTED',
      linkClass: 'cn2-status-connected'
    }
  }

  if (state === 'connecting') {
    return {
      system: '● STARTING',
      systemClass: 'cn2-status-connecting',
      link: '● CONNECTING',
      linkClass: 'cn2-status-connecting'
    }
  }

  return { system: '● DEGRADED', systemClass: 'cn2-status-offline', link: '● OFFLINE', linkClass: 'cn2-status-offline' }
}

/** Live-animated CN2 Infinity dashboard for empty workspace state.
 *  Features:
 *  - Animated infinity emblem with cyan→violet flow
 *  - Dynamic particle system
 *  - Capability cards with hover effects
 *  - Telemetry strip with live metrics
 *  - "ACTIVE TASKS" section header
 */
export function LandingDashboard({ hasTasks, onNewTask, onCapabilityClick }: LandingDashboardProps) {
  const t = useLandingDashboardCopy()
  const gatewayState = useStore($gatewayState)
  const linkStatus = gatewayLinkStatus(gatewayState)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animationRef = useRef<number>(0)
  const lastTimeRef = useRef(0)
  const bitmapRef = useCanvasBitmap(canvasRef)
  const [particles, setParticles] = useState<Array<{
    x: number; y: number; size: number; speed: number; opacity: number; hue: number
  }>>([])

  // Initialize particles
  useEffect(() => {
    const newParticles = Array.from({ length: 32 }, (_, i) => ({
      x: Math.random(),
      y: Math.random(),
      size: Math.random() * 1.5 + 0.5,
      speed: Math.random() * 0.3 + 0.1,
      opacity: Math.random() * 0.4 + 0.1,
      hue: Math.random() > 0.5 ? 180 : 270,
    }))
    setParticles(newParticles)
  }, [])

  // Animation loop for the ambient backdrop (grid + particles).
  useEffect(() => {
    const animate = (timestamp: number) => {
      const dt = (timestamp - lastTimeRef.current) / 1000
      lastTimeRef.current = timestamp

      const canvas = canvasRef.current
      if (!canvas) return

      const ctx = canvas.getContext('2d')
      if (!ctx) return

      // The canvas draws the AMBIENT backdrop only: the emblem is the hero's
      // own SVG. A second, canvas-drawn infinity landed in the middle of the
      // stage — right behind the headline and the action buttons — and read as
      // a glowing smear over them.
      const { width, height, scale } = bitmapRef.current

      if (width === 0 || height === 0) {
        animationRef.current = requestAnimationFrame(animate)
        return
      }

      ctx.setTransform(scale, 0, 0, scale, 0, 0)

      // Clear with slight trail
      ctx.fillStyle = 'rgba(5, 10, 20, 0.15)'
      ctx.fillRect(0, 0, width, height)

      // Draw animated grid
      drawGrid(ctx, width, height, Date.now())

      // Draw floating particles
      drawParticles(ctx, width, height, particles, setParticles, canvasRef)

      animationRef.current = requestAnimationFrame(animate)
    }

    lastTimeRef.current = performance.now()
    animationRef.current = requestAnimationFrame(animate)

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current)
      }
    }
  }, [particles, bitmapRef])

  const capabilities: CapabilityCard[] = [
    {
      id: 'research',
      title: t.capabilities.research.title,
      description: t.capabilities.research.description,
      icon: 'search',
      gradient: 'linear-gradient(135deg, rgba(0, 229, 255, 0.15), rgba(168, 85, 247, 0.1))'
    },
    {
      id: 'coding',
      title: t.capabilities.coding.title,
      description: t.capabilities.coding.description,
      icon: 'symbol-code',
      gradient: 'linear-gradient(135deg, rgba(168, 85, 247, 0.15), rgba(0, 229, 255, 0.1))'
    },
    {
      id: 'analysis',
      title: t.capabilities.analysis.title,
      description: t.capabilities.analysis.description,
      icon: 'graph-line',
      gradient: 'linear-gradient(135deg, rgba(34, 197, 94, 0.15), rgba(0, 229, 255, 0.1))'
    },
    {
      id: 'automation',
      title: t.capabilities.automation.title,
      description: t.capabilities.automation.description,
      icon: 'sync',
      gradient: 'linear-gradient(135deg, rgba(251, 191, 36, 0.15), rgba(168, 85, 247, 0.1))'
    }
  ]

  return (
    <div className="cn2-landing-dashboard" data-testid="cn2-landing-dashboard">
      {/* Live Animation Canvas — the ambient backdrop, strictly behind the content. */}
      <canvas ref={canvasRef} className="cn2-dashboard-canvas" aria-hidden="true" />

      {/* HUD Frame */}
      <div className="cn2-dashboard-hud-frame" aria-hidden="true">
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
        <span className="cn2-telemetry-detail">WORKSPACE v{APP_VERSION}</span>
      </div>
      <div className="cn2-telemetry cn2-telemetry--tr">
        <span className="cn2-telemetry-label">ACTIVE TASKS</span>
        <span className="cn2-telemetry-value" data-metric="active-tasks">0</span>
      </div>
      <div className="cn2-telemetry cn2-telemetry--bl">
        <span className="cn2-telemetry-label">SYSTEM STATUS</span>
        <span className={`cn2-telemetry-value ${linkStatus.systemClass}`}>{linkStatus.system}</span>
      </div>
      <div className="cn2-telemetry cn2-telemetry--br">
        <span className="cn2-telemetry-label">NEURAL LINK</span>
        <span className={`cn2-telemetry-value ${linkStatus.linkClass}`}>{linkStatus.link}</span>
      </div>

      <div className="cn2-dashboard-content">
        {/* Infinity Hero Section */}
        <section className="cn2-hero-section" aria-labelledby="hero-title">
          <div className="cn2-infinity-hero" aria-hidden="true">
            <svg className="cn2-hero-infinity-svg" viewBox="0 0 200 100" preserveAspectRatio="xMidYMid meet">
              <defs>
                <linearGradient id="cn2-hero-gradient-left" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.9" />
                  <stop offset="50%" stopColor="#00e5ff" stopOpacity="1" />
                  <stop offset="100%" stopColor="#00d4ff" stopOpacity="0.7" />
                </linearGradient>
                <linearGradient id="cn2-hero-gradient-right" x1="0%" y1="0%" x2="100%" y2="0%">
                  <stop offset="0%" stopColor="#a855f7" stopOpacity="0.9" />
                  <stop offset="50%" stopColor="#c084fc" stopOpacity="1" />
                  <stop offset="100%" stopColor="#d8b4fe" stopOpacity="0.7" />
                </linearGradient>
              </defs>
              <path
                d="M50,50 C30,50 15,35 15,20 C15,10 25,5 35,5 C45,5 55,10 55,20 C55,35 40,50 50,50 C60,50 75,35 75,20 C75,10 85,5 95,5 C105,5 115,10 115,20 C115,35 100,50 90,50 C80,50 65,35 65,20 C65,10 75,5 85,5 C95,5 105,10 115,20 C115,35 100,50 90,50 C70,50 55,35 55,20 C55,10 65,5 75,5 C85,5 95,10 95,20 C95,35 80,50 70,50 C60,50 50,35 50,20 Z"
                fill="none" stroke="url(#cn2-hero-gradient-left)" strokeWidth="4" strokeLinecap="round"
                style={{ filter: 'drop-shadow(0 0 12px #00f0ff) drop-shadow(0 0 24px #00f0ff)' }}
              />
              <path
                d="M110,50 C130,50 145,35 145,20 C145,10 155,5 165,5 C175,5 185,10 185,20 C185,35 170,50 160,50 C150,50 135,35 135,20 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 Z"
                fill="none" stroke="url(#cn2-hero-gradient-right)" strokeWidth="4" strokeLinecap="round"
                style={{ filter: 'drop-shadow(0 0 12px #a855f7) drop-shadow(0 0 24px #a855f7)' }}
              />
            </svg>
          </div>

          <div className="cn2-hero-text">
            <h1 id="hero-title" className="cn2-hero-title">
              {hasTasks ? t.hero.welcomeBack : t.hero.welcome}
            </h1>
            <p className="cn2-hero-subtitle">
              {hasTasks ? t.hero.welcomeBackDesc : t.hero.welcomeDesc}
            </p>
          </div>

          <div className="cn2-hero-actions">
            <Button
              className="cn2-primary-btn"
              onClick={onNewTask}
              size="lg"
            >
              <span className="btn-icon" aria-hidden="true">+</span>
              {t.hero.newTask}
            </Button>
            <Button
              className="cn2-secondary-btn"
              onClick={() => onCapabilityClick('connections')}
              size="lg"
              variant="outline"
            >
              {t.hero.connectApps}
            </Button>
          </div>
        </section>

        {/* Capability Cards Section */}
        <section className="cn2-capabilities-section" aria-labelledby="capabilities-title">
          <h2 id="capabilities-title" className="cn2-section-title">
            {t.capabilities.title}
          </h2>
          <div className="cn2-capabilities-grid">
            {capabilities.map(cap => (
              <article
                key={cap.id}
                className="cn2-capability-card"
                onClick={() => onCapabilityClick(cap.id)}
                style={{ '--card-gradient': cap.gradient } as React.CSSProperties}
                tabIndex={0}
                role="button"
                onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onCapabilityClick(cap.id); } }}
              >
                <div className="cn2-card-icon" aria-hidden="true">
                  <Codicon name={cap.icon} className="size-6" />
                </div>
                <h3 className="cn2-card-title">{cap.title}</h3>
                <p className="cn2-card-description">{cap.description}</p>
                <div className="cn2-card-accent" aria-hidden="true"></div>
              </article>
            ))}
          </div>
        </section>

        {/* Telemetry Strip */}
        <section className="cn2-telemetry-strip" aria-label={t.telemetry.label}>
          <div className="cn2-telemetry-grid">
            <div className="cn2-telemetry-item">
              <span className="cn2-telemetry-metric" data-metric="tasks-completed">0</span>
              <span className="cn2-telemetry-label-text">{t.telemetry.tasksCompleted}</span>
            </div>
            <div className="cn2-telemetry-divider" aria-hidden="true"></div>
            <div className="cn2-telemetry-item">
              <span className="cn2-telemetry-metric" data-metric="agents-active">0</span>
              <span className="cn2-telemetry-label-text">{t.telemetry.agentsActive}</span>
            </div>
            <div className="cn2-telemetry-divider" aria-hidden="true"></div>
            <div className="cn2-telemetry-item">
              <span className="cn2-telemetry-metric" data-metric="routines-running">0</span>
              <span className="cn2-telemetry-label-text">{t.telemetry.routinesRunning}</span>
            </div>
            <div className="cn2-telemetry-divider" aria-hidden="true"></div>
            <div className="cn2-telemetry-item">
              <span className="cn2-telemetry-metric" data-metric="uptime">00:00</span>
              <span className="cn2-telemetry-label-text">{t.telemetry.uptime}</span>
            </div>
          </div>
        </section>

        {/* Active Tasks Section Header */}
        <section className="cn2-active-tasks-section" aria-labelledby="active-tasks-title">
          <header className="cn2-section-header">
            <h2 id="active-tasks-title" className="cn2-section-title">
              {t.activeTasks.title}
            </h2>
            <Button
              className="cn2-section-action"
              onClick={onNewTask}
              variant="ghost"
              size="sm"
            >
              {t.activeTasks.newTask}
            </Button>
          </header>
          {!hasTasks && (
            <div className="cn2-empty-tasks" role="status">
              <p className="cn2-empty-tasks-text">{t.activeTasks.noTasks}</p>
              <Button
                className="cn2-empty-tasks-btn"
                onClick={onNewTask}
                size="sm"
              >
                {t.activeTasks.createFirst}
              </Button>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}

// Need to import Codicon
import { Codicon } from '@/components/ui/codicon'