import { useInvestigation } from '../hooks/useInvestigation'
import { Activity, Clock, AlertCircle, CheckCircle2 } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

export default function AgentStatusGrid() {
  const { agents } = useInvestigation()

  const getStatusIcon = (status) => {
    switch (status) {
      case 'running':
        return <Activity className="w-4 h-4 text-dark-success" />
      case 'stopped':
        return <CheckCircle2 className="w-4 h-4 text-dark-textMuted" />
      case 'error':
        return <AlertCircle className="w-4 h-4 text-dark-error" />
      default:
        return <Clock className="w-4 h-4 text-dark-warning" />
    }
  }

  const getStatusBadge = (status) => {
    switch (status) {
      case 'running':
        return 'badge-success'
      case 'stopped':
        return 'badge-info'
      case 'error':
        return 'badge-error'
      default:
        return 'badge-warning'
    }
  }

  if (agents.length === 0) {
    return (
      <div className="card">
        <h2 className="text-lg font-semibold mb-4">Agent Status</h2>
        <div className="text-center py-8 text-dark-textMuted">
          No agents active
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <h2 className="text-lg font-semibold mb-4">Agent Status</h2>
      <div className="space-y-2">
        {agents.map((agent) => (
          <div
            key={agent.agent_name}
            className="glass-hover p-3 rounded-lg border border-dark-border"
          >
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2">
                {getStatusIcon(agent.status)}
                <span className="font-medium">{agent.agent_name}</span>
              </div>
              <span className={getStatusBadge(agent.status)}>
                {agent.status}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm text-dark-textMuted">
              <div>
                <span className="text-xs">Queue:</span> {agent.queue_size || 0}
              </div>
              <div>
                <span className="text-xs">Processed:</span> {agent.processed_count || 0}
              </div>
              {agent.avg_time > 0 && (
                <div className="col-span-2">
                  <span className="text-xs">Avg Time:</span>{' '}
                  {agent.avg_time.toFixed(2)}s
                </div>
              )}
              {agent.updatedAt && (
                <div className="col-span-2 text-xs">
                  {formatDistanceToNow(agent.updatedAt, { addSuffix: true })}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

