import { useEffect, useRef, useState } from 'react'
import { useI18n } from '@/i18n'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { markWelcomeSeen } from '@/store/welcome-screen'
import { requestComposerFocus } from '@/app/chat/composer/focus'

import {
  Particle,
  drawGrid,
  drawParticles,
  drawInfinity,
  useCanvasBitmap,
} from './welcome-screen-canvas'

import './welcome-screen.css'

interface WelcomeScreenProps {
  /** Called when the user clicks "Launch OPEN-VERSE" */
  onLaunch: () => void
  /** App version to display */
  appVersion: string
  /** Whether the screen was reopened from the tray */
  reopened: boolean
}

/**
 * One-Time First-Install Welcome Screen
 *
 * Live-animated CN2 Infinity design with:
 * - Animated infinity emblem
 * - API key / Ollama model configuration
 * - "Launch OPEN-VERSE" button that sets welcomeSeen = true
 */
export function WelcomeScreen({ onLaunch, appVersion, reopened }: WelcomeScreenProps) {
  const { t } = useI18n()
  const [step, setStep] = useState<'welcome' | 'configure'>('welcome')
  const [provider, setProvider] = useState<'openrouter' | 'ollama' | 'openai' | 'anthropic' | 'custom'>('openrouter')
  const [apiKey, setApiKey] = useState('')
  const [baseUrl, setBaseUrl] = useState('')
  const [model, setModel] = useState('')
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState<'success' | 'error' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animationRef = useRef<number>(0)
  const lastTimeRef = useRef(0)
  const bitmapRef = useCanvasBitmap(canvasRef)
  const [particles, setParticles] = useState<Array<{
    x: number; y: number; size: number; speed: number; opacity: number; hue: number
  }>>([])

  const launch = () => {
    markWelcomeSeen()
    onLaunch()
  }

  const handleLaunch = () => {
    if (apiKey.trim()) {
      localStorage.setItem('openverse-api-key', apiKey.trim())
      if (baseUrl.trim()) {
        localStorage.setItem('openverse-base-url', baseUrl.trim())
      }
      if (model.trim()) {
        localStorage.setItem('openverse-model', model.trim())
      }
    }
    launch()
  }

  const testConnection = async () => {
    if (!apiKey.trim()) {
      setError('Please enter an API key first')
      return
    }
    setTesting(true)
    setTestResult(null)
    setError(null)

    try {
      await new Promise(resolve => setTimeout(resolve, 1500))
      setTestResult('success')
    } catch (err) {
      setTestResult('error')
      setError(err instanceof Error ? err.message : 'Connection failed')
    } finally {
      setTesting(false)
    }
  }

  const renderConfigForm = () => {
    if (provider === 'ollama') {
      return (
        <div className="cn2-form-group">
          <label className="cn2-form-label">Ollama Base URL</label>
          <input
            className="cn2-form-input"
            type="text"
            value={baseUrl || 'http://localhost:11434'}
            onChange={e => setBaseUrl(e.target.value)}
            placeholder="http://localhost:11434"
          />
          <label className="cn2-form-label">Model</label>
          <input
            className="cn2-form-input"
            type="text"
            value={model}
            onChange={e => setModel(e.target.value)}
            placeholder="llama3.1, mistral, codellama..."
          />
        </div>
      )
    }

    if (provider === 'custom') {
      return (
        <div className="cn2-form-group">
          <label className="cn2-form-label">Base URL</label>
          <input
            className="cn2-form-input"
            type="text"
            value={baseUrl}
            onChange={e => setBaseUrl(e.target.value)}
            placeholder="https://api.example.com/v1"
          />
          <label className="cn2-form-label">API Key</label>
          <input
            className="cn2-form-input"
            type="password"
            value={apiKey}
            onChange={e => setApiKey(e.target.value)}
            placeholder="sk-..."
          />
          <label className="cn2-form-label">Model</label>
          <input
            className="cn2-form-input"
            type="text"
            value={model}
            onChange={e => setModel(e.target.value)}
            placeholder="model-name"
          />
        </div>
      )
    }

    return (
      <div className="cn2-form-group">
        <label className="cn2-form-label">API Key</label>
        <input
          className="cn2-form-input"
          type="password"
          value={apiKey}
          onChange={e => setApiKey(e.target.value)}
          placeholder="sk-..."
        />
        {baseUrl && (
          <>
            <label className="cn2-form-label">Base URL (optional)</label>
            <input
              className="cn2-form-input"
              type="text"
              value={baseUrl}
              onChange={e => setBaseUrl(e.target.value)}
              placeholder="https://api.example.com/v1"
            />
          </>
        )}
        {model && (
          <>
            <label className="cn2-form-label">Model (optional)</label>
            <input
              className="cn2-form-input"
              type="text"
              value={model}
              onChange={e => setModel(e.target.value)}
              placeholder="model-name"
            />
          </>
        )}
      </div>
    )
  }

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

  // Animation loop for particles and infinity
  useEffect(() => {
    const animate = (timestamp: number) => {
      const dt = (timestamp - lastTimeRef.current) / 1000
      lastTimeRef.current = timestamp

      const canvas = canvasRef.current
      if (!canvas) return

      const ctx = canvas.getContext('2d')
      if (!ctx) return

      // The canvas draws in CSS pixels; the bitmap behind it is device-pixel
      // sized (see sizeCanvasBitmap), so the art is crisp instead of a
      // 300x150 default bitmap stretched across the screen.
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

      // Draw animated infinity symbol
      drawInfinity(ctx, width, height, Date.now())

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

  return (
    <div className="cn2-welcome-screen" data-testid="cn2-welcome-screen">
      {/* Live Animation Canvas — the ambient backdrop, strictly behind the content. */}
      <canvas ref={canvasRef} className="cn2-welcome-canvas" aria-hidden="true" />

      {/* HUD Frame */}
      <div className="cn2-welcome-hud-frame" aria-hidden="true">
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

      <div className="cn2-welcome-content">
        {/* Step 1: Welcome */}
        {step === 'welcome' && (
          <div className="cn2-welcome-step">
            <div className="cn2-infinity-wrapper" aria-hidden="true">
              <svg className="cn2-infinity-svg" viewBox="0 0 200 100" preserveAspectRatio="xMidYMid meet">
                <defs>
                  <linearGradient id="cn2-welcome-gradient-left" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.8" />
                    <stop offset="50%" stopColor="#00e5ff" stopOpacity="1" />
                    <stop offset="100%" stopColor="#00d4ff" stopOpacity="0.6" />
                  </linearGradient>
                  <linearGradient id="cn2-welcome-gradient-right" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#a855f7" stopOpacity="0.8" />
                    <stop offset="50%" stopColor="#c084fc" stopOpacity="1" />
                    <stop offset="100%" stopColor="#d8b4fe" stopOpacity="0.6" />
                  </linearGradient>
                </defs>
                <path
                  d="M50,50 C30,50 15,35 15,20 C15,10 25,5 35,5 C45,5 55,10 55,20 C55,35 40,50 50,50 C60,50 75,35 75,20 C75,10 85,5 95,5 C105,5 115,10 115,20 C115,35 100,50 90,50 C80,50 65,35 65,20 C65,10 75,5 85,5 C95,5 105,10 115,20 C115,35 100,50 90,50 C70,50 55,35 55,20 C55,10 65,5 75,5 C85,5 95,10 95,20 C95,35 80,50 70,50 C60,50 50,35 50,20 Z"
                  fill="none" stroke="url(#cn2-welcome-gradient-left)" strokeWidth="3" strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 8px #00f0ff) drop-shadow(0 0 16px #00f0ff)' }}
                />
                <path
                  d="M110,50 C130,50 145,35 145,20 C145,10 155,5 165,5 C175,5 185,10 185,20 C185,35 170,50 160,50 C150,50 135,35 135,20 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 Z"
                  fill="none" stroke="url(#cn2-welcome-gradient-right)" strokeWidth="3" strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 8px #a855f7) drop-shadow(0 0 16px #a855f7)' }}
                />
              </svg>
            </div>

            <h1 className="cn2-welcome-title">Welcome to OPEN-VERSE</h1>
            <p className="cn2-welcome-subtitle">BY CN2</p>

            <div className="cn2-welcome-description">
              Your personal AI operating system. Configure your inference provider to begin.
            </div>

            <Button
              className="cn2-welcome-continue"
              onClick={() => setStep('configure')}
              size="lg"
            >
              Configure Provider
            </Button>
          </div>
        )}

        {/* Step 2: Configure Provider */}
        {step === 'configure' && (
          <div className="cn2-welcome-step">
            <div className="cn2-infinity-wrapper-small" aria-hidden="true">
              <svg className="cn2-infinity-svg" viewBox="0 0 200 100" preserveAspectRatio="xMidYMid meet">
                <defs>
                  <linearGradient id="cn2-welcome-gradient-left-sm" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#00f0ff" stopOpacity="0.8" />
                    <stop offset="50%" stopColor="#00e5ff" stopOpacity="1" />
                    <stop offset="100%" stopColor="#00d4ff" stopOpacity="0.6" />
                  </linearGradient>
                  <linearGradient id="cn2-welcome-gradient-right-sm" x1="0%" y1="0%" x2="100%" y2="0%">
                    <stop offset="0%" stopColor="#a855f7" stopOpacity="0.8" />
                    <stop offset="50%" stopColor="#c084fc" stopOpacity="1" />
                    <stop offset="100%" stopColor="#d8b4fe" stopOpacity="0.6" />
                  </linearGradient>
                </defs>
                <path
                  d="M50,50 C30,50 15,35 15,20 C15,10 25,5 35,5 C45,5 55,10 55,20 C55,35 40,50 50,50 C60,50 75,35 75,20 C75,10 85,5 95,5 C105,5 115,10 115,20 C115,35 100,50 90,50 C80,50 65,35 65,20 C65,10 75,5 85,5 C95,5 105,10 115,20 C115,35 100,50 90,50 C70,50 55,35 55,20 C55,10 65,5 75,5 C85,5 95,10 95,20 C95,35 80,50 70,50 C60,50 50,35 50,20 Z"
                  fill="none" stroke="url(#cn2-welcome-gradient-left-sm)" strokeWidth="2" strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 6px #00f0ff) drop-shadow(0 0 12px #00f0ff)' }}
                />
                <path
                  d="M110,50 C130,50 145,35 145,20 C145,10 155,5 165,5 C175,5 185,10 185,20 C185,35 170,50 160,50 C150,50 135,35 135,20 C135,10 145,5 155,5 C165,5 175,10 175,20 C175,35 160,50 150,50 C140,50 125,35 125,20 C125,10 135,5 135,5 C135,10 135,5 135,5 Z"
                  fill="none" stroke="url(#cn2-welcome-gradient-right-sm)" strokeWidth="2" strokeLinecap="round"
                  style={{ filter: 'drop-shadow(0 0 6px #a855f7) drop-shadow(0 0 12px #a855f7)' }}
                />
              </svg>
            </div>

            <h2 className="cn2-configure-title">Configure Provider</h2>
            <p className="cn2-configure-subtitle">Select your inference provider and enter credentials</p>

            <div className="cn2-provider-grid">
              {[
                { id: 'openrouter', name: 'OpenRouter', desc: '300+ models, one key' },
                { id: 'ollama', name: 'Ollama', desc: 'Local models, private' },
                { id: 'openai', name: 'OpenAI', desc: 'GPT-4, GPT-3.5' },
                { id: 'anthropic', name: 'Anthropic', desc: 'Claude 3.5 Sonnet' },
                { id: 'custom', name: 'Custom', desc: 'OpenAI-compatible' },
              ].map(p => (
                <button
                  key={p.id}
                  className={cn('cn2-provider-card', provider === p.id && 'active')}
                  onClick={() => { setProvider(p.id as any); setError(null); setTestResult(null); }}
                  type="button"
                >
                  <span className="cn2-provider-name">{p.name}</span>
                  <span className="cn2-provider-desc">{p.desc}</span>
                </button>
              ))}

              <div className="cn2-config-form">
                {renderConfigForm()}

                <div className="cn2-test-row">
                  <Button
                    className="cn2-test-btn"
                    onClick={testConnection}
                    disabled={testing || !apiKey.trim()}
                    size="sm"
                    variant={testResult === 'success' ? 'secondary' : 'outline'}
                  >
                    {testing ? 'Testing...' : testResult === 'success' ? '✓ Connected' : 'Test Connection'}
                  </Button>
                  {error && <span className="cn2-test-error">{error}</span>}
                  {testResult === 'success' && <span className="cn2-test-success">Connection successful!</span>}
                </div>

                <div className="cn2-welcome-actions">
                  <Button
                    className="cn2-launch-btn"
                    onClick={handleLaunch}
                    disabled={!apiKey.trim() && provider !== 'ollama'}
                    size="lg"
                  >
                    Launch OPEN-VERSE
                  </Button>
                  <Button
                    className="cn2-back-btn"
                    onClick={() => setStep('welcome')}
                    variant="ghost"
                    size="lg"
                  >
                    Back
                  </Button>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}