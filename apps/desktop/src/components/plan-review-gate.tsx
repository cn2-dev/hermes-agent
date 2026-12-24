import { useState, useEffect } from 'react'
import { useStore } from '@nanostores/react'
import { cn } from '@/lib/utils'
import { atom, computed } from 'nanostores'
import ExpandedStepContent from './ExpandedStepContent'

// Types
interface PlanStep {
  id: string
  order: number
  title: string
  description: string
  type: 'read' | 'write' | 'edit' | 'delete' | 'command' | 'verify' | 'test' | 'refactor'
  files?: string[]
  command?: string
  expectedOutcome: string
  riskLevel: 'low' | 'medium' | 'high'
  estimatedTokens: number
  dependencies: string[] // step IDs this depends on
  status: 'pending' | 'approved' | 'rejected' | 'executing' | 'completed' | 'failed'
  result?: string
  error?: string
}

interface Plan {
  id: string
  sessionId: string
  turnId: string
  title: string
  description: string
  steps: PlanStep[]
  createdAt: number
  updatedAt: number
  status: 'draft' | 'under_review' | 'approved' | 'rejected' | 'executing' | 'completed' | 'failed'
  requestedBy: 'user' | 'agent'
  reviewerNotes?: string
}

interface PlanReviewState {
  plans: Plan[]
  activePlanId: string | null
  isOpen: boolean
  autoOpenOnPlan: boolean
}

const $planReview = atom<PlanReviewState>({
  plans: [],
  activePlanId: null,
  isOpen: false,
  autoOpenOnPlan: true,
})

const $activePlan = computed($planReview, (state) => {
  if (!state.activePlanId) return null
  return state.plans.find(p => p.id === state.activePlanId) || null
})

// Global functions
export function createPlan(
  sessionId: string,
  turnId: string,
  title: string,
  description: string,
  steps: Omit<PlanStep, 'id' | 'status'>[],
  requestedBy: 'user' | 'agent' = 'agent'
): string {
  const id = `plan-${Date.now()}-${Math.random().toString(36).slice(2)}`
  const now = Date.now()
  
  const plan: Plan = {
    id,
    sessionId,
    turnId,
    title,
    description,
    steps: steps.map((s, i) => ({
      ...s,
      id: `step-${id}-${i}`,
      status: 'pending' as const,
    })),
    createdAt: now,
    updatedAt: now,
    status: 'draft',
    requestedBy,
  }
  
  $planReview.setKey('plans', (prev) => [...prev, plan])
  $planReview.setKey('activePlanId', id)
  
  const state = $planReview.get()
  if (state.autoOpenOnPlan) {
    $planReview.setKey('isOpen', true)
  }
  
  return id
}

export function updatePlanStep(planId: string, stepId: string, updates: Partial<PlanStep>) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      steps: p.steps.map(s => s.id === stepId ? { ...s, ...updates } : s),
      updatedAt: Date.now(),
    } : p)
  )
}

export function approvePlan(planId: string, reviewerNotes?: string) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      status: 'approved',
      updatedAt: Date.now(),
      reviewerNotes,
    } : p)
  )
}

export function rejectPlan(planId: string, reviewerNotes?: string) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      status: 'rejected',
      updatedAt: Date.now(),
      reviewerNotes,
    } : p)
  )
}

export function startPlanExecution(planId: string) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      status: 'executing',
      updatedAt: Date.now(),
    } : p)
  )
}

export function completePlan(planId: string) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      status: 'completed',
      updatedAt: Date.now(),
    } : p)
  )
}

export function failPlan(planId: string, error: string) {
  $planReview.setKey('plans', (prev) => 
    prev.map(p => p.id === planId ? {
      ...p,
      status: 'failed',
      updatedAt: Date.now(),
      reviewerNotes: error,
    } : p)
  )
}

export function setAutoOpenOnPlan(enabled: boolean) {
  $planReview.setKey('autoOpenOnPlan', enabled)
}

// Type styles
const TYPE_STYLES = {
  read: { icon: '📖', color: 'text-blue-300', bg: 'bg-blue-500/10' },
  write: { icon: '✍️', color: 'text-green-300', bg: 'bg-green-500/10' },
  edit: { icon: '✏️', color: 'text-yellow-300', bg: 'bg-yellow-500/10' },
  delete: { icon: '🗑️', color: 'text-red-300', bg: 'bg-red-500/10' },
  command: { icon: '⚡', color: 'text-purple-300', bg: 'bg-purple-500/10' },
  verify: { icon: '✅', color: 'text-green-300', bg: 'bg-green-500/10' },
  test: { icon: '🧪', color: 'text-cyan-300', bg: 'bg-cyan-500/10' },
  refactor: { icon: '🔄', color: 'text-orange-300', bg: 'bg-orange-500/10' },
}

const RISK_STYLES = {
  low: { color: 'text-green-300', label: 'Low' },
  medium: { color: 'text-yellow-300', label: 'Medium' },
  high: { color: 'text-red-300', label: 'High' },
}

const STATUS_STYLES = {
  pending: { color: 'text-gray-400', label: 'Pending', bg: 'bg-gray-500/10' },
  approved: { color: 'text-green-300', label: 'Approved', bg: 'bg-green-500/10' },
  rejected: { color: 'text-red-300', label: 'Rejected', bg: 'bg-red-500/10' },
  executing: { color: 'text-blue-300', label: 'Executing', bg: 'bg-blue-500/10' },
  completed: { color: 'text-green-300', label: 'Completed', bg: 'bg-green-500/10' },
  failed: { color: 'text-red-300', label: 'Failed', bg: 'bg-red-500/10' },
}

export function PlanReviewGate() {
  const state = useStore($planReview)
  const plan = useStore($activePlan)
  const [expandedSteps, setExpandedSteps] = useState<Set<string>>(new Set())
  const [showDetails, setShowDetails] = useState<string | null>(null)
  
  if (!state.isOpen) return null
  
  const handleClose = () => {
    $planReview.setKey('isOpen', false)
    $planReview.setKey('activePlanId', null)
  }
  
  const toggleStep = (stepId: string) => {
    setExpandedSteps(prev => {
      const next = new Set(prev)
      if (next.has(stepId)) next.delete(stepId)
      else next.add(stepId)
      return next
    })
  }
  
  const handleApprove = () => {
    if (plan) approvePlan(plan.id)
  }
  
  const handleReject = () => {
    if (plan) {
      const notes = prompt('Rejection reason (optional):')
      rejectPlan(plan.id, notes || undefined)
    }
  }
  
  const handleModify = () => {
    // In real impl, would open plan editor
    alert('Plan editor would open here')
  }
  
  if (!plan) {
    return (
      <PlanOverlay onClose={handleClose}>
        <div className="flex-1 flex items-center justify-center text-gray-500">
          No plan selected
        </div>
      </PlanOverlay>
    )
  }
  
  const pendingCount = plan.steps.filter(s => s.status === 'pending').length
  const approvedCount = plan.steps.filter(s => s.status === 'approved').length
  const rejectedCount = plan.steps.filter(s => s.status === 'rejected').length
  const executingCount = plan.steps.filter(s => s.status === 'executing').length
  const completedCount = plan.steps.filter(s => s.status === 'completed').length
  const failedCount = plan.steps.filter(s => s.status === 'failed').length
  
  return (
    <PlanOverlay onClose={handleClose}>
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-3 border-b border-gray-700 bg-gray-900/50">
          <div className="flex items-center gap-3">
            <h3 className="font-semibold text-white">Plan Review Gate</h3>
            <span className={cn(
              'px-2 py-0.5 text-xs font-medium rounded-full',
              STATUS_STYLES[plan.status].bg,
              STATUS_STYLES[plan.status].color
            )}>
              {STATUS_STYLES[plan.status].label}
            </span>
            {plan.requestedBy === 'agent' && (
              <span className="px-2 py-0.5 text-xs font-medium rounded-full bg-purple-500/20 text-purple-300">
                AI-Proposed
              </span>
            )}
          </div>
          
          <div className="flex items-center gap-2">
            {/* Progress */}
            <div className="flex items-center gap-2 text-xs text-gray-400">
              <span>{approvedCount}/{plan.steps.length} approved</span>
              {executingCount > 0 && <span className="text-blue-300">• {executingCount} executing</span>}
              {failedCount > 0 && <span className="text-red-300">• {failedCount} failed</span>}
            </div>
            
            <button onClick={handleClose} className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded" aria-label="Close">
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </div>
        
        {/* Plan Info */}
        <div className="p-3 border-b border-gray-700 bg-gray-900/30">
          <div className="flex items-start justify-between gap-4">
            <div className="flex-1">
              <div className="font-medium text-white mb-1">{plan.title}</div>
              <div className="text-sm text-gray-300">{plan.description}</div>
              <div className="flex flex-wrap gap-3 mt-2 text-xs text-gray-500">
                <span>Session: {plan.sessionId.slice(0, 8)}...</span>
                <span>Turn: {plan.turnId.slice(0, 8)}...</span>
                <span>Created: {new Date(plan.createdAt).toLocaleString()}</span>
                {plan.reviewerNotes && <span>Notes: {plan.reviewerNotes}</span>}
              </div>
            </div>
            <div className="flex flex-col gap-2">
              <button
                onClick={handleApprove}
                disabled={plan.status !== 'under_review' && plan.status !== 'draft'}
                className={cn(
                  'px-3 py-1.5 text-sm font-medium rounded transition-colors',
                  plan.status === 'under_review' || plan.status === 'draft'
                    ? 'bg-green-500/20 text-green-300 hover:bg-green-500/30'
                    : 'bg-gray-700 text-gray-500 cursor-not-allowed'
                )}
              >
                ✅ Approve Plan
              </button>
              <button
                onClick={handleReject}
                disabled={plan.status !== 'under_review' && plan.status !== 'draft'}
                className={cn(
                  'px-3 py-1.5 text-sm font-medium rounded transition-colors',
                  plan.status === 'under_review' || plan.status === 'draft'
                    ? 'bg-red-500/20 text-red-300 hover:bg-red-500/30'
                    : 'bg-gray-700 text-gray-500 cursor-not-allowed'
                )}
              >
                ❌ Reject
              </button>
              <button
                onClick={handleModify}
                className="px-3 py-1.5 text-sm font-medium rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
              >
                ✏️ Modify
              </button>
            </div>
          </div>
        </div>
        
        {/* Progress Bar */}
        <div className="p-3 border-b border-gray-700 bg-gray-900/30">
          <div className="flex items-center justify-between text-xs text-gray-400 mb-1">
            <span>Progress</span>
            <span>{approvedCount + completedCount}/{plan.steps.length} steps</span>
          </div>
          <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-green-500 to-emerald-500 transition-all duration-300"
              style={{ width: `${((approvedCount + completedCount) / plan.steps.length) * 100}%` }}
            />
          </div>
          <div className="flex justify-between text-xs text-gray-500 mt-1">
            <span>✅ {approvedCount} approved</span>
            <span>⏳ {pendingCount} pending</span>
            {rejectedCount > 0 && <span className="text-red-400">❌ {rejectedCount} rejected</span>}
            {executingCount > 0 && <span className="text-blue-400">⚡ {executingCount} executing</span>}
            {completedCount > 0 && <span className="text-green-400">✓ {completedCount} done</span>}
            {failedCount > 0 && <span className="text-red-400">💥 {failedCount} failed</span>}
          </div>
        </div>
        
        {/* Steps */}
        <div className="flex-1 overflow-auto p-3 space-y-2">
          {plan.steps.length === 0 ? (
            <div className="flex-1 flex items-center justify-center text-gray-500">
              No steps in this plan
            </div>
          ) : (
            plan.steps.map((step, index) => (
              <PlanStepCard
                key={step.id}
                step={step}
                index={index}
                planId={plan.id}
                isExpanded={expandedSteps.has(step.id)}
                onToggle={() => toggleStep(step.id)}
                showDetails={showDetails === step.id}
                onShowDetails={setShowDetails}
              />
            ))
          )}
        </div>
        
        {/* Detail Panel */}
        {showDetails && (
          <PlanStepDetail 
            step={plan.steps.find(s => s.id === showDetails)!} 
            onClose={() => setShowDetails(null)}
          />
        )}
      </div>
    </PlanOverlay>
  )
}

function PlanStepCard({ 
  step, 
  index, 
  planId, 
  isExpanded, 
  onToggle, 
  showDetails, 
  onShowDetails 
}: { 
  step: PlanStep
  index: number
  planId: string
  isExpanded: boolean
  onToggle: () => void
  showDetails: string | null
  onShowDetails: (id: string | null) => void
}) {
  const typeStyle = TYPE_STYLES[step.type]
  const riskStyle = RISK_STYLES[step.riskLevel]
  const statusStyle = STATUS_STYLES[step.status]
  
  return (
    <div className={cn(
      'bg-gray-800/50 border rounded-lg transition-all',
      isExpanded && 'ring-1 ring-cyan-500/30',
      step.status === 'executing' && 'ring-1 ring-blue-500/50 animate-pulse',
      step.status === 'failed' && 'ring-1 ring-red-500/50'
    )}>
      <button
        onClick={onToggle}
        className="w-full p-3 flex items-start gap-3 text-left"
        aria-expanded={isExpanded}
      >
        <span className={cn('text-lg flex-shrink-0', typeStyle.color)}>
          {typeStyle.icon}
        </span>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className={cn('font-medium text-white', typeStyle.color)}>
              {typeStyle.icon} {step.title}
            </span>
            <span className={cn(
              'px-2 py-0.5 text-xs font-medium rounded',
              statusStyle.bg,
              statusStyle.color
            )}>
              {statusStyle.label}
            </span>
            <span className={cn(
              'px-2 py-0.5 text-xs font-medium rounded',
              RISK_STYLES[step.riskLevel].color,
              `bg-${step.riskLevel === 'high' ? 'red' : step.riskLevel === 'medium' ? 'yellow' : 'green'}-500/10`
            )}>
              {RISK_STYLES[step.riskLevel].label} Risk
            </span>
            <span className="px-2 py-0.5 text-xs font-medium rounded bg-gray-700 text-gray-300">
              ~{step.estimatedTokens} tok
            </span>
          </div>
          <div className="text-sm text-gray-300 line-clamp-2 pr-4 mt-1">
            {step.description}
          </div>
          {step.files && step.files.length > 0 && (
            <div className="mt-1 flex flex-wrap gap-1">
              {step.files.slice(0, 5).map(f => (
                <span key={f} className="px-2 py-0.5 text-xs font-mono rounded bg-gray-700 text-gray-300">
                  {f}
                </span>
              ))}
              {step.files.length > 5 && (
                <span className="px-2 py-0.5 text-xs text-gray-500">+{step.files.length - 5} more</span>
              )}
            </div>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => onShowDetails(step.id)}
            className="px-3 py-1.5 text-xs font-medium rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
          >
            Details
          </button>
          {step.status === 'pending' && (
            <button
              onClick={() => updatePlanStep(planId, step.id, { status: 'approved' })}
              className="px-3 py-1.5 text-xs font-medium rounded bg-green-500/20 text-green-300 hover:bg-green-500/30 transition-colors"
            >
              ✅ Approve
            </button>
          )}
          {step.status === 'approved' && (
            <button
              onClick={() => updatePlanStep(planId, step.id, { status: 'executing' })}
              className="px-3 py-1.5 text-xs font-medium rounded bg-blue-500/20 text-blue-300 hover:bg-blue-500/30 transition-colors"
            >
              ▶️ Execute
            </button>
          )}
        </div>
      </button>
      
      {isExpanded && (
        <div className="px-3 pb-3 border-t border-gray-700/50">
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <div className="text-xs text-gray-500">Expected Outcome</div>
              <div className="text-gray-300">{step.expectedOutcome}</div>
            </div>
            {step.command && (
              <div className="col-span-2">
                <div className="text-xs text-gray-500">Command</div>
                <code className="block bg-gray-900 p-2 rounded text-xs text-gray-300 overflow-x-auto">
                  {step.command}
                </code>
              </div>
            )}
            {step.dependencies.length > 0 && (
              <div>
                <div className="text-xs text-gray-500">Dependencies</div>
                <div className="flex flex-wrap gap-1 mt-1">
                  {step.dependencies.map(d => (
                    <span key={d} className="px-2 py-0.5 text-xs font-mono rounded bg-gray-700 text-gray-300">
                      {d}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {step.result && (
              <div className="col-span-2">
                <div className="text-xs text-gray-500">Result</div>
                <pre className="bg-gray-900 p-2 rounded text-xs text-green-300 overflow-auto max-h-32">
                  {step.result}
                </pre>
              </div>
            )}
            {step.error && (
              <div className="col-span-2">
                <div className="text-xs text-gray-500">Error</div>
                <pre className="bg-gray-900 p-2 rounded text-xs text-red-300 overflow-auto max-h-32">
                  {step.error}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function PlanStepDetail({ step, onClose }: { step: PlanStep; onClose: () => void }) {
  const typeStyle = TYPE_STYLES[step.type]
  const riskStyle = RISK_STYLES[step.riskLevel]
  const statusStyle = STATUS_STYLES[step.status]
  
  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label={`Step: ${step.title}`}>
      <div className="fixed inset-0 bg-black/50" onClick={onClose} />
      <div className="flex-1 max-w-2xl bg-gray-900 border-l border-gray-700 flex flex-col">
        <div className="flex items-center justify-between p-3 border-b border-gray-700">
          <div className="flex items-center gap-3">
            <span className="text-xl">{typeStyle.icon}</span>
            <h3 className="font-semibold text-white">{step.title}</h3>
            <span className={cn('px-2 py-0.5 text-xs font-medium rounded', statusStyle.bg, statusStyle.color)}>
              {statusStyle.label}
            </span>
          </div>
          <button onClick={onClose} className="p-2 text-gray-400 hover:text-white hover:bg-gray-700 rounded">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        
        <div className="flex-1 overflow-auto p-4 space-y-4">
          <div className="flex flex-wrap gap-2">
            <span className={cn('px-2 py-1 text-xs font-medium rounded', typeStyle.bg, typeStyle.color)}>
              {typeStyle.icon} {step.type}
            </span>
            <span className={cn('px-2 py-1 text-xs font-medium rounded', riskStyle.color, `bg-${step.riskLevel === 'high' ? 'red' : step.riskLevel === 'medium' ? 'yellow' : 'green'}-500/10`)}>
              {riskStyle.label} Risk
            </span>
            <span className={cn('px-2 py-1 text-xs font-medium rounded', statusStyle.bg, statusStyle.color)}>
              {statusStyle.label}
            </span>
            <span className="px-2 py-1 text-xs font-medium rounded bg-gray-700 text-gray-300">
              ~{step.estimatedTokens} tokens
            </span>
          </div>
          
          <div>
            <h4 className="text-sm font-medium text-gray-400 mb-1">Description</h4>
            <p className="text-gray-300">{step.description}</p>
          </div>
          
          <div>
            <h4 className="text-sm font-medium text-gray-400 mb-1">Expected Outcome</h4>
            <p className="text-gray-300">{step.expectedOutcome}</p>
          </div>
          
          {step.files && step.files.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-1">Files</h4>
              <div className="flex flex-wrap gap-1">
                {step.files.map(f => (
                  <span key={f} className="px-2 py-1 text-xs font-mono rounded bg-gray-700 text-gray-300">
                    {f}
                  </span>
                ))}
              </div>
            </div>
          )}
          
          {step.command && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-1">Command</h4>
              <pre className="bg-gray-900 p-3 rounded text-sm text-gray-300 overflow-auto">{step.command}</pre>
            </div>
          )}
          
          {step.dependencies.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-1">Dependencies</h4>
              <div className="flex flex-wrap gap-1">
                {step.dependencies.map(d => (
                  <span key={d} className="px-2 py-1 text-xs font-mono rounded bg-gray-700 text-gray-300">
                    {d}
                  </span>
                ))}
              </div>
            </div>
          )}
          
          {step.result && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-1">Result</h4>
              <pre className="bg-gray-900 p-3 rounded text-sm text-green-300 overflow-auto max-h-64">{step.result}</pre>
            </div>
          )}
          
          {step.error && (
            <div>
              <h4 className="text-sm font-medium text-gray-400 mb-1">Error</h4>
              <pre className="bg-gray-900 p-3 rounded text-sm text-red-300 overflow-auto max-h-64">{step.error}</pre>
            </div>
          )}
        </div>
        
        <div className="flex gap-3 p-4 border-t border-gray-700">
          <button onClick={onClose} className="flex-1 px-4 py-2 text-sm font-medium rounded bg-gray-700 text-gray-300 hover:bg-gray-600">
            Close
          </button>
        </div>
      </div>
    </div>
  )
}

function PlanOverlay({ children, onClose }: { children: React.ReactNode; onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-50 flex" role="dialog" aria-modal="true" aria-label="Plan Review Gate">
      <div className="fixed inset-0 bg-black/50" onClick={onClose} />
      <div className="flex-1 max-w-4xl h-full bg-gray-900 border-l border-gray-700 flex flex-col">
        {children}
      </div>
    </div>
  )
}

// Hook for using plan review
export function usePlanReview() {
  return {
    create: createPlan,
    updateStep: updatePlanStep,
    approve: approvePlan,
    reject: rejectPlan,
    execute: startPlanExecution,
    complete: completePlan,
    fail: failPlan,
    setAutoOpen: setAutoOpenOnPlan,
    open: () => $planReview.setKey('isOpen', true),
    close: () => $planReview.setKey('isOpen', false),
  }
}
