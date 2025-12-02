import { useInvestigation } from '../hooks/useInvestigation'
import { Clock, CheckCircle2 } from 'lucide-react'

export default function ProgressTracker() {
  const { phase, progress } = useInvestigation()

  const phases = [
    'INITIALIZING',
    'COLLECTING',
    'ANALYZING',
    'LEARNING',
    'DOCUMENTING',
    'COMPLETE',
  ]

  const currentPhaseIndex = phases.indexOf(phase)

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold">Investigation Progress</h2>
        <div className="flex items-center gap-2 text-sm text-dark-textMuted">
          <Clock className="w-4 h-4" />
          <span>{phase}</span>
        </div>
      </div>

      <div className="mb-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-dark-textMuted">Overall Progress</span>
          <span className="text-sm font-medium">{progress.toFixed(0)}%</span>
        </div>
        <div className="w-full bg-dark-surface rounded-full h-3 overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-dark-accent to-blue-400 transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <div className="flex items-center justify-between">
        {phases.map((phaseName, index) => {
          const isActive = index === currentPhaseIndex
          const isComplete = index < currentPhaseIndex
          
          return (
            <div key={phaseName} className="flex-1 flex flex-col items-center">
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center mb-2 ${
                  isComplete
                    ? 'bg-dark-success'
                    : isActive
                    ? 'bg-dark-accent animate-pulse'
                    : 'bg-dark-surface border-2 border-dark-border'
                }`}
              >
                {isComplete ? (
                  <CheckCircle2 className="w-5 h-5 text-white" />
                ) : (
                  <span className="text-xs font-bold">
                    {index + 1}
                  </span>
                )}
              </div>
              <div
                className={`text-xs text-center ${
                  isActive ? 'text-dark-accent font-medium' : 'text-dark-textMuted'
                }`}
              >
                {phaseName}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

