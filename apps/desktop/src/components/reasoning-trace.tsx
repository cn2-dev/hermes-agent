import { useState, useEffect, useMemo } from 'react'
import { useStore } from '@nanostores/react'
import { cn } from '@/lib/utils'
import { atom, computed } from 'nanostores'

// Types
interface ReasoningStep {
  id: string
  type: 'thought' | 'analysis' | 'decision' | 'verification' | 'planning' | 'observation'
  content: string
  timestamp: number
  depth?: 'fast' | 'balanced' | 'deep'
  metadata?: Record<string, unknown>
  children?: ReasoningStep[]
}

interface ReasoningTrace {
  id: string
  sessionId: string
  turnId: string
  query: string
  steps: ReasoningStep[]
  startedAt: number
  completedAt?: number
  depth: 'fast' | 'balanced' | 'deep'
  totalTokens: number
}

interface ReasoningState {
  traces: Array<{
    id: string
    trace: ReasoningTrace
    status: 'active' | 'completed' | 'error'
  }>
  activeTraceId: string | null
}

type ThinkingDepth = 'fast' | 'balanced' | 'deep'

const DEPTH_LABELS: Record<ThinkingDepth, string> = {
  fast: 'Fast',
  balanced: 'Balanced',
  deep: 'Deep Thinking',
}

const TYPE_COLORS: Record<ReasoningStep['type'], string> = {
  thought: 'text-purple-300',
  analysis: 'text-blue-300',
  decision: 'text-green-300',
  verification: 'text-yellow-300',
  planning: 'text-orange-300',
  observation: 'text-cyan-300',
}

const TYPE_ICONS: Record<ReasoningStep['type'], string> = {
  thought: '💭',
  analysis: '🔍',
  decision: '✅',
  verification: '⚠️',
  planning: '📋',
  observation: '👁️',
}

// Reasoning trace management functions
function startReasoningTrace(
  sessionId: string,
  turnId: string,
  query: string,
  depth: ThinkingDepth = 'balanced'
): string {
  const id = `trace-${Date.now()}-${Math.random().toString(36).slice(2)}`
  // In a real implementation, this would create a new trace in the store
  return id
}

function addReasoningStep(
  traceId: string,
  step: Omit<ReasoningStep, 'id' | 'timestamp'>
): string {
  const id = `step-${Date.now()}-${Math.random().toString(36).slice(2)}`
  // In a real implementation, this would add the step to the trace in the store
  return id
}

function completeReasoningTrace(traceId: string): void {
  // In a real implementation, this would mark the trace as completed in the store
}

function setThinkingDepth(traceId: string, depth: ThinkingDepth): void {
  // In a real implementation, this would update the trace's depth in the store
}

interface ReasoningStepCardProps {
  step: ReasoningStep
  index: number
  isExpanded: boolean
  onToggle: () => void
}

function ReasoningStepCard({ step, index, isExpanded, onToggle }: ReasoningStepCardProps) {
  const typeColor = TYPE_COLORS[step.type] || 'text-gray-300'
  const typeIcon = TYPE_ICONS[step.type] || '•'

  const shouldRenderChildren = step.children && step.children.length > 0
  let childrenContent: React.ReactNode = null
  if (isExpanded && step.children && step.children.length > 0) {
    childrenContent = (
      <>
        <div className="px-3 pb-3 border-t border-gray-700/50 ml-8 border-l border-gray-700/30">
          {step.children.map((child, i) => (
            <ReasoningStepCard key={child.id} step={child} index={i} isExpanded={false} onToggle={() => {}} />
          ))}
        </div>
      </>
    )
  }

  return (
    <div className={cn(
      'bg-gray-800/50 border rounded-lg transition-all',
      isExpanded && 'ring-1 ring-cyan-500/30'
    )}>
      <button
        onClick={onToggle}
        className="w-full p-3 flex items-start gap-3 text-left"
        aria-expanded={isExpanded}
      >
        <span className={cn('text-lg flex-shrink-0', typeColor)}>{typeIcon}</span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className={cn('font-medium text-white', typeColor)}>
              {step.type.charAt(0).toUpperCase() + step.type.slice(1)}
            </span>
            <span className="text-xs text-gray-500">#{index + 1}</span>
            <span className="text-xs text-gray-500">
              {new Date(step.timestamp).toLocaleTimeString()}
            </span>
            {step.depth && (
              <span className={cn(
                'px-1.5 py-0.5 text-xs font-medium rounded',
                step.depth === 'fast' && 'bg-yellow-500/20 text-yellow-400',
                step.depth === 'balanced' && 'bg-blue-500/20 text-blue-400',
                step.depth === 'deep' && 'bg-purple-500/20 text-purple-400',
              )}>
                {step.depth}
              </span>
            )}
          </div>
          <div className="text-sm text-gray-300 line-clamp-2 pr-4">
            {step.content}
          </div>
        </div>
        <svg 
          className={cn('w-5 h-5 text-gray-400 flex-shrink-0 transition-transform', isExpanded && 'rotate-180')}
          fill="none" stroke="currentColor" viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>
      
      {isExpanded && step.metadata && (
        <div className="px-3 pb-3 border-t border-gray-700/50">
          <details className="text-xs">
            <summary className="text-gray-500 cursor-pointer mb-1">Metadata</summary>
            <pre className="bg-gray-900 p-2 rounded text-gray-300 overflow-auto max-h-32">
              {JSON.stringify(step.metadata, null, 2)}
            </pre>
          </details>
        </div>
      )}
      
      {isExpanded && step.children && step.children.length > 0 && (
        <>
          <div className="px-3 pb-3 border-t border-gray-700/50 ml-8 border-l border-gray-700/30">
            {step.children.map((child, i) => (
              <ReasoningStepCard key={child.id} step={child} index={i} isExpanded={false} onToggle={() => {}} />
            ))}
          </div>
        </>
      )}
    </div>
  )
}

interface ReasoningTraceProps {
  trace: ReasoningTrace | null
  onStepToggle: (stepId: string) => void
}

function ReasoningTrace({ trace, onStepToggle }: ReasoningTraceProps) {
  if (!trace) return null

  return (
    <div className="w-full h-full flex flex-col">
      <div className="p-4 space-y-4 overflow-y-auto flex-1">
        {trace.steps.map((step, index) => (
          <ReasoningStepCard
            key={step.id}
            step={step}
            index={index}
            isExpanded={false}
            onToggle={() => onStepToggle(step.id)}
          />
        ))}
        {trace.completedAt ? (
          <>
            <div className="p-4 border-t border-gray-700 bg-gray-900/30">
              <div className="grid grid-cols-3 gap-4 text-center">
                <div>
                  <div className="text-2xl font-bold text-cyan-300">{trace.steps.length}</div>
                  <div className="text-xs text-gray-500">Total Steps</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-yellow-300">
                    {Math.round((trace.completedAt! - trace.startedAt) / 1000)}s
                  </div>
                  <div className="text-xs text-gray-500">Duration</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-purple-300">{trace.totalTokens}</div>
                  <div className="text-xs text-gray-500">Est. Tokens</div>
                </div>
              </div>
            </div>
          </>
        ) : null}
      </div>
    </div>
  )
}

interface ReasoningTracePanelProps {
  trace: ReasoningTrace | null
  onStepToggle: (stepId: string) => void
}

function ReasoningTracePanel({ trace, onStepToggle }: ReasoningTracePanelProps) {
  if (!trace) return null

  return (
    <div className="w-full h-full flex flex-col">
      <div className="p-4 space-y-4 overflow-y-auto flex-1">
        {trace.steps.map((step, index) => (
          <ReasoningStepCard
            key={step.id}
            step={step}
            index={index}
            isExpanded={false}
            onToggle={() => onStepToggle(step.id)}
          />
        ))}
        {trace.completedAt ? (
          <>
            <div className="p-4 border-t border-gray-700 bg-gray-900/30">
              <div className="grid grid-cols-3 gap-4 text-center">
                <div>
                  <div className="text-2xl font-bold text-cyan-300">{trace.steps.length}</div>
                  <div className="text-xs text-gray-500">Total Steps</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-yellow-300">
                    {Math.round((trace.completedAt! - trace.startedAt) / 1000)}s
                  </div>
                  <div className="text-xs text-gray-500">Duration</div>
                </div>
                <div>
                  <div className="text-2xl font-bold text-purple-300">{trace.totalTokens}</div>
                  <div className="text-xs text-gray-500">Est. Tokens</div>
                </div>
              </div>
            </div>
          </>
        ) : null}
      </div>
    </div>
  )
}

export { ReasoningTrace, ReasoningStepCard, ReasoningTracePanel }
export type { ReasoningStep, ReasoningTrace as ReasoningTraceType, ReasoningStepCardProps, ReasoningTraceProps, ReasoningTracePanelProps }