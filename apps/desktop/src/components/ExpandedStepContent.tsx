import { cn } from '@/lib/utils'

interface ExpandedStepContentProps {
  step: {
    expectedOutcome: string
    command?: string
    dependencies: string[]
    result?: string
    error?: string
  }
  planId: string
  onUpdate: (planId: string, stepId: string, updates: { status: string }) => void
}

export function ExpandedStepContent({ step, planId, onUpdate }: ExpandedStepContentProps) {
  return (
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
  )
}

export default ExpandedStepContent