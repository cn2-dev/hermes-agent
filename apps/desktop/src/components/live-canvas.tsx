import { useState, useEffect, useRef } from 'react'
import { useStore } from '@nanostores/react'
import { cn } from '@/lib/utils'
import { atom, computed } from 'nanostores'

// Types
interface CanvasArtifact {
  id: string
  type: 'html' | 'react' | 'markdown' | 'diagram' | 'code' | 'svg' | 'mermaid'
  title: string
  content: string
  language?: string
  version: number
  createdAt: number
  updatedAt: number
  metadata?: Record<string, any>
}

interface CanvasState {
  artifacts: CanvasArtifact[]
  activeArtifactId: string | null
  viewMode: 'preview' | 'code' | 'split'
  isOpen: boolean
  history: Map<string, CanvasArtifact[]> // artifactId -> versions
}

const $canvas = atom<CanvasState>({
  artifacts: [],
  activeArtifactId: null,
  viewMode: 'split',
  isOpen: false,
  history: new Map(),
})

const $activeArtifact = computed($canvas, (state) => {
  if (!state.activeArtifactId) return null
  return state.artifacts.find(a => a.id === state.activeArtifactId) || null
})

// Global function to open canvas with artifact (called from agent)
export function openCanvasArtifact(artifact: Omit<CanvasArtifact, 'id' | 'version' | 'createdAt' | 'updatedAt'> & { id?: string }) {
  const id = artifact.id || `artifact-${Date.now()}-${Math.random().toString(36).slice(2)}`
  const now = Date.now()
  
  const newArtifact: CanvasArtifact = {
    ...artifact,
    id,
    version: 1,
    createdAt: now,
    updatedAt: now,
  }
  
  $canvas.setKey('artifacts', (prev) => {
    const existing = prev.find(a => a.id === id)
    if (existing) {
      return prev.map(a => a.id === id ? { ...newArtifact, version: existing.version + 1 } : a)
    }
    return [...prev, newArtifact]
  })
  
  $canvas.setKey('activeArtifactId', id)
  $canvas.setKey('isOpen', true)
  $canvas.setKey('viewMode', 'split')
  
  // Initialize history
  $canvas.setKey('history', (prev) => {
    const newHistory = new Map(prev)
    newHistory.set(id, [newArtifact])
    return newHistory
  })
  
  return id
}

export function updateCanvasArtifact(id: string, content: string) {
  $canvas.setKey('artifacts', (prev) => 
    prev.map(a => a.id === id ? { ...a, content, version: a.version + 1, updatedAt: Date.now() } : a)
  )
  
  // Update history
  $canvas.setKey('history', (prev) => {
    const newHistory = new Map(prev)
    const history = newHistory.get(id) || []
    const artifact = prev.artifacts.find(a => a.id === id)
    if (artifact) {
      newHistory.set(id, [...history, { ...artifact }])
    }
    return newHistory
  })
}

// React component
export function LiveCanvas() {
  const state = useStore($canvas)
  const artifact = useStore($activeArtifact)
  const [showHistory, setShowHistory] = useState(false)
  const previewRef = useRef<HTMLIFrameElement>(null)
  
  if (!state.isOpen) return null
  
  const handleClose = () => {
    $canvas.setKey('isOpen', false)
    $canvas.setKey('activeArtifactId', null)
  }
  
  const handleViewModeChange = (mode: 'preview' | 'code' | 'split') => {
    $canvas.setKey('viewMode', mode)
  }
  
  const handleCopy = async () => {
    if (artifact) {
      await navigator.clipboard.writeText(artifact.content)
    }
  }
  
  const handleExport = () => {
    if (!artifact) return
    const blob = new Blob([artifact.content], { 
      type: artifact.type === 'html' ? 'text/html' : 
          artifact.type === 'markdown' ? 'text/markdown' : 'text/plain' 
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${artifact.title}.${getExtension(artifact.type)}`
    a.click()
    URL.revokeObjectURL(url)
  }
  
  const handleVersionSelect = (version: CanvasArtifact) => {
    updateCanvasArtifact(artifact!.id, version.content)
    setShowHistory(false)
  }
  
  if (!artifact) {
    return (
      <CanvasOverlay onClose={handleClose}>
        <div className="flex-1 flex items-center justify-center text-gray-500">
          No artifact selected
        </div>
      </CanvasOverlay>
    )
  }
  
  const history = state.history.get(artifact.id) || []
  
  return (
    <CanvasOverlay onClose={handleClose}>
      <div className="flex-1 flex flex-col">
        {/* Toolbar */}
        <div className="flex items-center justify-between p-3 border-b border-gray-700 bg-gray-900/50">
          <div className="flex items-center gap-3">
            <h3 className="font-medium text-white truncate max-w-xs">{artifact.title}</h3>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-cyan-500/20 text-cyan-300">
              v{artifact.version}
            </span>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-gray-700 text-gray-300">
              {artifact.type}
            </span>
          </div>
          
          <div className="flex items-center gap-2">
            {/* View mode toggle */}
            <div className="flex bg-gray-800 rounded p-1" role="group" aria-label="View mode">
              {['preview', 'code', 'split'].map(mode => (
                <button
                  key={mode}
                  onClick={() => handleViewModeChange(mode as any)}
                  className={cn(
                    'px-3 py-1.5 text-xs font-medium rounded transition-colors',
                    state.viewMode === mode
                      ? 'bg-cyan-500/20 text-cyan-300'
                      : 'text-gray-400 hover:text-white hover:bg-gray-700'
                  )}
                  aria-pressed={state.viewMode === mode}
                >
                  {mode === 'preview' ? '👁️ Preview' : mode === 'code' ? '💻 Code' : '⟳ Split'}
                </button>
              ))}
            </div>
            
            {/* History button */}
            <button
              onClick={() => setShowHistory(!showHistory)}
              className={cn(
                'px-3 py-1.5 text-xs font-medium rounded transition-colors',
                showHistory
                  ? 'bg-cyan-500/20 text-cyan-300'
                  : 'text-gray-400 hover:text-white hover:bg-gray-700'
              )}
            >
              📜 History ({history.length})
            </button>
            
            {/* Copy button */}
            <button
              onClick={handleCopy}
              className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded"
              title="Copy to clipboard"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
            </button>
            
            {/* Export button */}
            <button
              onClick={handleExport}
              className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded"
              title="Export as file"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
            </button>
            
            {/* Close button */}
            <button
              onClick={handleClose}
              className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded"
              aria-label="Close canvas"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
        
        {/* History Panel */}
        {showHistory && history.length > 0 && (
          <div className="border-b border-gray-700 bg-gray-900/50 p-3">
            <div className="flex items-center justify-between mb-2">
              <h4 className="font-medium text-white">Version History</h4>
              <button
                onClick={() => setShowHistory(false)}
                className="text-gray-400 hover:text-white text-sm"
              >
                Hide
              </button>
            </div>
            <div className="max-h-48 overflow-auto space-y-1">
              {[...history].reverse().map((v, i) => (
                <button
                  key={v.version}
                  onClick={() => handleVersionSelect(v)}
                  className={cn(
                    'w-full px-3 py-2 text-left text-sm rounded transition-colors',
                    v.version === artifact.version
                      ? 'bg-cyan-500/20 text-cyan-300'
                      : 'text-gray-300 hover:bg-gray-700'
                  )}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-medium">v{v.version}</span>
                    <span className="text-xs text-gray-500">
                      {new Date(v.updatedAt).toLocaleString()}
                    </span>
                  </div>
                  <div className="text-xs text-gray-500 truncate">
                    {v.content.slice(0, 100)}...
                  </div>
                </button>
              ))}
            </div>
          </div>
        )}
        
        {/* Content Area */}
        <div className="flex-1 overflow-hidden">
          {state.viewMode === 'preview' && (
            <PreviewPane artifact={artifact} ref={previewRef} />
          )}
          
          {state.viewMode === 'code' && (
            <CodePane artifact={artifact} />
          )}
          
          {state.viewMode === 'split' && (
            <div className="flex h-full">
              <div className="flex-1 border-r border-gray-700 min-w-0">
                <CodePane artifact={artifact} />
              </div>
              <div className="flex-1 min-w-0">
                <PreviewPane artifact={artifact} ref={previewRef} />
              </div>
            </div>
          )}
        </div>
      </div>
    </CanvasOverlay>
  )
}

function PreviewPane({ artifact }: { artifact: CanvasArtifact }) {
  const iframeRef = useRef<HTMLIFrameElement>(null)
  
  useEffect(() => {
    if (!iframeRef.current) return
    
    const doc = iframeRef.current.contentDocument
    if (!doc) return
    
    let htmlContent = ''
    
    switch (artifact.type) {
      case 'html':
        htmlContent = artifact.content
        break
      case 'markdown':
        // Simple markdown rendering (in real impl, use a markdown renderer)
        htmlContent = markedRender(artifact.content)
        break
      case 'svg':
        htmlContent = `<div style="padding: 20px; display: flex; justify-content: center; align-items: center; min-height: 100%;">${artifact.content}</div>`
        break
      case 'mermaid':
        htmlContent = `
          <div id="mermaid-container" style="padding: 20px;">${artifact.content}</div>
          <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
          <script>mermaid.initialize({startOnLoad: true});</script>
        `
        break
      case 'diagram':
        htmlContent = `<div style="padding: 20px; font-family: monospace; white-space: pre-wrap;">${artifact.content}</div>`
        break
      case 'react':
      case 'code':
      default:
        htmlContent = `<pre style="padding: 20px; font-family: monospace; white-space: pre-wrap; overflow: auto;">${escapeHtml(artifact.content)}</pre>`
        break
    }
    
    doc.open()
    doc.write(htmlContent)
    doc.close()
  }, [artifact.content, artifact.type])
  
  return (
    <iframe
      ref={iframeRef}
      className="w-full h-full bg-white"
      title={`Preview: ${artifact.title}`}
      sandbox="allow-scripts allow-same-origin allow-forms"
    />
  )
}

function CodePane({ artifact }: { artifact: CanvasArtifact }) {
  return (
    <div className="h-full flex flex-col bg-gray-950">
      <div className="flex items-center justify-between p-2 border-b border-gray-700 bg-gray-900">
        <span className="text-xs text-gray-400">{artifact.language || 'plaintext'}</span>
        <div className="flex gap-1">
          <button className="p-1.5 text-gray-400 hover:text-white hover:bg-gray-700 rounded" title="Format">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5a2.121 2.121 0 013 3z" />
            </svg>
          </button>
          <button className="p-1.5 text-gray-400 hover:text-white hover:bg-gray-700 rounded" title="Copy">
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
            </svg>
          </button>
        </div>
      </div>
      <pre className="flex-1 p-4 overflow-auto text-sm font-mono text-gray-100">
        <code>{artifact.content}</code>
      </pre>
    </div>
  )
}

function CanvasOverlay({ children, onClose }: { children: React.ReactNode; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label="Live Canvas">
      <div className="fixed inset-0 bg-black/50" onClick={onClose} />
      <div className="flex-1 max-w-5xl h-full bg-gray-900 border-l border-gray-700 flex flex-col">
        {children}
      </div>
    </div>
  )
}

// Utility functions
function getExtension(type: CanvasArtifact['type']): string {
  switch (type) {
    case 'html': return 'html'
    case 'markdown': return 'md'
    case 'svg': return 'svg'
    case 'mermaid': return 'mmd'
    case 'diagram': return 'txt'
    case 'react': return 'jsx'
    case 'code': return 'txt'
    default: return 'txt'
  }
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}

// Simple markdown renderer (placeholder - use marked.js in production)
function markedRender(markdown: string): string {
  return markdown
    .replace(/^### (.*$)/gim, '<h3>$1</h3>')
    .replace(/^## (.*$)/gim, '<h2>$1</h2>')
    .replace(/^# (.*$)/gim, '<h1>$1</h1>')
    .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/gim, '<em>$1</em>')
    .replace(/`(.*?)`/gim, '<code>$1</code>')
    .replace(/```(\w+)?\n([\s\S]*?)```/gim, '<pre><code class="language-$1">$2</code></pre>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/gim, '<a href="$2" target="_blank">$1</a>')
    .replace(/\n/gim, '<br>')
}

// Hook for opening canvas from anywhere
export function useLiveCanvas() {
  return {
    open: openCanvasArtifact,
    update: updateCanvasArtifact,
    close: () => $canvas.setKey('isOpen', false),
  }
}