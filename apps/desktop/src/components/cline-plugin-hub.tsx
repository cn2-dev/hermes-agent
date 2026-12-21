import { useState, useEffect } from 'react'
import { useStore } from '@nanostores/react'
import { cn } from '@/lib/utils'
import { atom, computed } from 'nanostores'

// Store for plugin hub state
import { atom, computed } from 'nanostores'

interface Plugin {
  name: string
  version: string
  description: string
  author: string
  category: string
  status: 'installed' | 'enabled' | 'disabled' | 'error'
  path: string
  providesMcpServers: string[]
  providesTools: string[]
  supportedModes: string[]
  config: Record<string, any>
}

interface PluginHubState {
  plugins: Plugin[]
  activeTab: 'discover' | 'installed' | 'configure' | 'test'
  loading: boolean
  error: string | null
  selectedPlugin: Plugin | null
  searchQuery: string
  categoryFilter: string
}

const $pluginHub = atom<PluginHubState>({
  plugins: [],
  activeTab: 'installed',
  loading: false,
  error: null,
  selectedPlugin: null,
  searchQuery: '',
  categoryFilter: 'all',
})

const $filteredPlugins = computed($pluginHub, (state) => {
  let plugins = state.plugins
  
  if (state.searchQuery) {
    const query = state.searchQuery.toLowerCase()
    plugins = plugins.filter(p => 
      p.name.toLowerCase().includes(query) ||
      p.description.toLowerCase().includes(query) ||
      p.author.toLowerCase().includes(query)
    )
  }
  
  if (state.categoryFilter !== 'all') {
    plugins = plugins.filter(p => p.category === state.categoryFilter)
  }
  
  if (state.activeTab === 'installed') {
    plugins = plugins.filter(p => p.status !== 'error')
  }
  
  return plugins
})

// Categories
const CATEGORIES = [
  'all', 'code-generation', 'code-analysis', 'testing', 'documentation',
  'deployment', 'monitoring', 'security', 'database',
  'ai-ml', 'devops', 'ui', 'api', 'other'
]

export function ClinePluginHub() {
  const state = useStore($pluginHub)
  const filteredPlugins = useStore($filteredPlugins)
  
  const [isOpen, setIsOpen] = useState(false)
  
  useEffect(() => {
    if (isOpen) {
      loadPlugins()
    }
  }, [isOpen])
  
  async function loadPlugins() {
    $pluginHub.setKey('loading', true)
    $pluginHub.setKey('error', null)
    
    try {
      // In real implementation, call cn2 cline-plugins list --json
      // For now, mock data
      const mockPlugins: Plugin[] = [
        {
          name: 'typescript-analyzer',
          version: '1.2.0',
          description: 'Advanced TypeScript code analysis and refactoring',
          author: 'CN2 Team',
          category: 'code-analysis',
          status: 'enabled',
          path: '~/.cn2/plugins/typescript-analyzer',
          providesMcpServers: ['ts-analyzer'],
          providesTools: ['ts-analyze', 'ts-refactor', 'ts-generate-types'],
          supportedModes: ['plan', 'act', 'architect', 'review'],
          config: { strictMode: true, autoImport: true },
        },
        {
          name: 'test-generator',
          version: '2.0.1',
          description: 'AI-powered test generation for multiple frameworks',
          author: 'Community',
          category: 'testing',
          status: 'enabled',
          path: '~/.cn2/plugins/test-generator',
          providesMcpServers: [],
          providesTools: ['generate-tests', 'generate-mocks', 'test-coverage'],
          supportedModes: ['act', 'review'],
          config: { framework: 'jest', coverageThreshold: 80 },
        },
        {
          name: 'docker-helper',
          version: '1.0.0',
          description: 'Dockerfile generation and container optimization',
          author: 'CN2 Team',
          category: 'devops',
          status: 'disabled',
          path: '~/.cn2/plugins/docker-helper',
          providesMcpServers: ['docker-hub'],
          providesTools: ['docker-build', 'docker-scan', 'docker-compose-gen'],
          supportedModes: ['act', 'architect'],
          config: { baseImages: ['node:20-alpine', 'python:3.11-slim'] },
        },
      ]
      
      $pluginHub.setKey('plugins', mockPlugins)
      $pluginHub.setKey('loading', false)
    } catch (err) {
      $pluginHub.setKey('error', err instanceof Error ? err.message : 'Failed to load plugins')
      $pluginHub.setKey('loading', false)
    }
  }
  
  if (!isOpen) return null
  
  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label="Cline Plugin Hub">
      <div className="fixed inset-0 bg-black/50" onClick={() => setIsOpen(false)} />
      
      <div className="flex-1 max-w-4xl bg-gray-900 border-l border-gray-700 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <h2 className="text-xl font-semibold text-white">Cline Plugin Hub</h2>
          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Search plugins..."
              value={state.searchQuery}
              onChange={(e) => $pluginHub.setKey('searchQuery', e.target.value)}
              className="px-3 py-1.5 bg-gray-800 border border-gray-600 rounded text-white placeholder-gray-500 w-64"
            />
            <button
              onClick={() => setIsOpen(false)}
              className="p-2 text-gray-400 hover:text-white hover:bg-gray-800 rounded"
              aria-label="Close"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
        
        {/* Tabs */}
        <div className="flex border-b border-gray-700">
          {[
            { id: 'discover', label: 'Discover', icon: '🔍' },
            { id: 'installed', label: 'Installed', icon: '📦' },
            { id: 'configure', label: 'Configure', icon: '⚙️' },
            { id: 'test', label: 'Test', icon: '🧪' },
          ].map(tab => (
            <button
              key={tab.id}
              onClick={() => $pluginHub.setKey('activeTab', tab.id as any)}
              className={cn(
                'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 transition-colors',
                state.activeTab === tab.id
                  ? 'border-cyan-400 text-cyan-300'
                  : 'border-transparent text-gray-400 hover:text-white hover:bg-gray-800'
              )}
            >
              <span>{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-auto p-4">
          {state.loading && (
            <div className="flex items-center justify-center h-64">
              <div className="text-gray-500">Loading plugins...</div>
            </div>
          )}
          
          {state.error && (
            <div className="p-4 bg-red-900/30 border border-red-600/50 rounded text-red-300">
              {state.error}
            </div>
          )}
          
          {!state.loading && !state.error && (
            <>
              {/* Category filter for Discover tab */}
              {state.activeTab === 'discover' && (
                <div className="mb-4 flex flex-wrap gap-2">
                  {CATEGORIES.map(cat => (
                    <button
                      key={cat}
                      onClick={() => $pluginHub.setKey('categoryFilter', cat)}
                      className={cn(
                        'px-3 py-1 text-xs font-medium rounded-full transition-colors',
                        state.categoryFilter === cat
                          ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
                          : 'bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700'
                      )}
                    >
                      {cat === 'all' ? 'All' : cat}
                    </button>
                  ))}
                </div>
              )}
              
              {/* Plugin List */}
              <div className="space-y-3">
                {filteredPlugins.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    {state.activeTab === 'discover' 
                      ? 'No plugins found. Adjust search or category filter.'
                      : 'No plugins installed. Visit the Discover tab to browse.'}
                  </div>
                ) : (
                  filteredPlugins.map(plugin => (
                    <PluginCard key={plugin.name} plugin={plugin} />
                  ))
                )}
              </div>
              
              {/* Selected Plugin Detail */}
              {state.selectedPlugin && (
                <PluginDetail plugin={state.selectedPlugin} onClose={() => $pluginHub.setKey('selectedPlugin', null)} />
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}

function PluginCard({ plugin }: { plugin: Plugin }) {
  const state = useStore($pluginHub)
  
  const statusColors = {
    enabled: 'bg-green-500/20 text-green-400 border-green-500/30',
    disabled: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
    installed: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    error: 'bg-red-500/20 text-red-400 border-red-500/30',
  }
  
  return (
    <div 
      className={cn(
        'p-4 bg-gray-800/50 border rounded-lg transition-all hover:bg-gray-800',
        state.selectedPlugin?.name === plugin.name && 'ring-2 ring-cyan-500'
      )}
      onClick={() => $pluginHub.setKey('selectedPlugin', plugin)}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-3">
            <h3 className="font-medium text-white truncate max-w-xs">{plugin.name}</h3>
            <span className={cn(
              'px-2 py-0.5 text-xs font-medium rounded-full',
              statusColors[plugin.status]
            )}>
              {plugin.status}
            </span>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-gray-700 text-gray-300">
              v{plugin.version}
            </span>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-purple-500/20 text-purple-300">
              {plugin.category}
            </span>
          </div>
          <p className="mt-2 text-sm text-gray-400 line-clamp-2">{plugin.description}</p>
          <div className="mt-2 flex flex-wrap gap-1">
            {plugin.supportedModes.map(mode => (
              <span key={mode} className="px-2 py-0.5 text-xs font-medium rounded bg-cyan-500/10 text-cyan-400">
                {mode}
              </span>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={(e) => {
              e.stopPropagation()
              $pluginHub.setKey('selectedPlugin', plugin)
            }}
            className="p-2 text-gray-400 hover:text-cyan-300 hover:bg-gray-700 rounded"
            aria-label={`Configure ${plugin.name}`}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </button>
          {plugin.status !== 'error' && (
            <button
              onClick={(e) => {
                e.stopPropagation()
                // Toggle would call backend
              }}
              className={cn(
                'px-3 py-1.5 text-sm font-medium rounded transition-colors',
                plugin.status === 'enabled'
                  ? 'bg-red-500/20 text-red-400 hover:bg-red-500/30'
                  : 'bg-green-500/20 text-green-400 hover:bg-green-500/30'
              )}
            >
              {plugin.status === 'enabled' ? 'Disable' : 'Enable'}
            </button>
          )}
        </div>
      </div>
      
      <div className="mt-3 pt-3 border-t border-gray-700/50 flex flex-wrap gap-2 text-xs text-gray-500">
        <span>MCP: {plugin.providesMcpServers.join(', ') || 'none'}</span>
        <span>Tools: {plugin.providesTools.slice(0, 3).join(', ')}{plugin.providesTools.length > 3 ? '...' : ''}</span>
        <span>By {plugin.author}</span>
      </div>
    </div>
  )
}

function PluginDetail({ plugin, onClose }: { plugin: Plugin; onClose: () => void }) {
  const state = useStore($pluginHub)
  
  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label={`Plugin: ${plugin.name}`}>
      <div className="fixed inset-0 bg-black/50" onClick={onClose} />
      
      <div className="flex-1 max-w-2xl bg-gray-900 border-l border-gray-700 flex flex-col">
        <div className="flex items-center justify-between p-4 border-b border-gray-700">
          <div className="flex items-center gap-3">
            <h3 className="font-semibold text-white">{plugin.name}</h3>
            <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-gray-700 text-gray-300">
              v{plugin.version}
            </span>
          </div>
          <button onClick={onClose} className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        <div className="flex-1 overflow-auto p-4 space-y-6">
          <div>
            <h4 className="text-sm font-medium text-gray-400 mb-2">Description</h4>
            <p className="text-gray-300">{plugin.description}</p>
          </div>
          
          <div className="grid grid-cols-2 gap-4">
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-2">MCP Servers</h4>
              <ul className="space-y-1 text-sm">
                {plugin.providesMcpServers.length > 0 ? (
                  plugin.providesMcpServers.map(s => <li key={s} className="text-gray-300">• {s}</li>)
                ) : (
                  <li className="text-gray-500">None</li>
                )}
              </ul>
            </div>
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-2">Tools</h4>
              <ul className="space-y-1 text-sm">
                {plugin.providesTools.length > 0 ? (
                  plugin.providesTools.map(t => <li key={t} className="text-gray-300">• {t}</li>)
                ) : (
                  <li className="text-gray-500">None</li>
                )}
              </ul>
            </div>
          </div>
          
          <div>
            <h4 className="text-sm font-medium text-gray-400 mb-2">Supported Modes</h4>
            <div className="flex flex-wrap gap-2">
              {plugin.supportedModes.map(mode => (
                <span key={mode} className="px-2 py-1 text-xs font-medium rounded bg-cyan-500/10 text-cyan-400">
                  {mode}
                </span>
              ))}
            </div>
          </div>
          
          <div>
            <h4 className="text-sm font-medium text-gray-400 mb-2">Configuration</h4>
            <pre className="bg-gray-800 p-3 rounded text-xs text-gray-300 overflow-auto max-h-64">
              {JSON.stringify(plugin.config, null, 2)}
            </pre>
          </div>
          
          <div className="flex gap-3 pt-4 border-t border-gray-700">
            <button
              onClick={() => {}}
              className="flex-1 px-4 py-2 text-sm font-medium rounded bg-cyan-500/20 text-cyan-300 hover:bg-cyan-500/30"
            >
              Test Plugin
            </button>
            <button
              onClick={() => {}}
              className="flex-1 px-4 py-2 text-sm font-medium rounded bg-gray-700 text-gray-300 hover:bg-gray-600"
            >
              {plugin.status === 'enabled' ? 'Disable' : 'Enable'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

// Export hook for opening the hub
export function usePluginHub() {
  return {
    open: () => $pluginHub.setKey('activeTab', 'installed'),
  }
}