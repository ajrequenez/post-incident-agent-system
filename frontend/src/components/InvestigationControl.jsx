import { useState } from 'react'
import { Play, Pause, Square, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'

const SAMPLE_INCIDENT = {
  incident_id: 'INC-2025-001-DATABASE',
  title: 'Database Connection Pool Exhaustion',
  severity: 'high',
  status: 'open',
  start_time: new Date().toISOString(),
  end_time: new Date(Date.now() + 3600000).toISOString(),
  affected_services: ['database', 'api-service'],
}

export default function InvestigationControl() {
  const [incidentData, setIncidentData] = useState(JSON.stringify(SAMPLE_INCIDENT, null, 2))
  const [loading, setLoading] = useState(false)
  const [investigationId, setInvestigationId] = useState(null)

  const handleStart = async () => {
    try {
      const data = JSON.parse(incidentData)
      setLoading(true)

      const response = await fetch('/api/investigate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          incident_data: data,
          collect_slack: false,
          use_llm: false,
        }),
      })

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Failed to start investigation')
      }

      const result = await response.json()
      setInvestigationId(result.investigation_id)
      toast.success(`Investigation started: ${result.investigation_id}`)
    } catch (error) {
      toast.error(error.message || 'Failed to start investigation')
    } finally {
      setLoading(false)
    }
  }

  const handlePause = async () => {
    if (!investigationId) return
    try {
      const response = await fetch(`/api/pause/${investigationId}`, {
        method: 'POST',
      })
      if (response.ok) {
        toast.success('Investigation paused')
      }
    } catch (error) {
      toast.error('Failed to pause investigation')
    }
  }

  const handleResume = async () => {
    if (!investigationId) return
    try {
      const response = await fetch(`/api/resume/${investigationId}`, {
        method: 'POST',
      })
      if (response.ok) {
        toast.success('Investigation resumed')
      }
    } catch (error) {
      toast.error('Failed to resume investigation')
    }
  }

  const handleStop = async () => {
    if (!investigationId) return
    try {
      const response = await fetch(`/api/stop/${investigationId}`, {
        method: 'POST',
      })
      if (response.ok) {
        toast.success('Investigation stopped')
        setInvestigationId(null)
      }
    } catch (error) {
      toast.error('Failed to stop investigation')
    }
  }

  const loadSample = () => {
    setIncidentData(JSON.stringify(SAMPLE_INCIDENT, null, 2))
  }

  return (
    <div className="card">
      <h2 className="text-lg font-semibold mb-4">Investigation Control</h2>
      
      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium mb-2">
            Incident Data (JSON)
          </label>
          <textarea
            value={incidentData}
            onChange={(e) => setIncidentData(e.target.value)}
            className="input font-mono text-sm"
            rows={8}
            placeholder="Enter incident JSON data..."
          />
        </div>

        <div className="flex gap-2 flex-wrap">
          <button
            onClick={handleStart}
            disabled={loading}
            className="btn-primary flex items-center gap-2"
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Play className="w-4 h-4" />
            )}
            Start Investigation
          </button>
          
          {investigationId && (
            <>
              <button onClick={handlePause} className="btn-secondary flex items-center gap-2">
                <Pause className="w-4 h-4" />
                Pause
              </button>
              <button onClick={handleResume} className="btn-secondary flex items-center gap-2">
                <Play className="w-4 h-4" />
                Resume
              </button>
              <button onClick={handleStop} className="btn-danger flex items-center gap-2">
                <Square className="w-4 h-4" />
                Stop
              </button>
            </>
          )}
          
          <button onClick={loadSample} className="btn-secondary">
            Load Sample
          </button>
        </div>

        {investigationId && (
          <div className="text-sm text-dark-textMuted">
            Active Investigation: <span className="text-dark-accent">{investigationId}</span>
          </div>
        )}
      </div>
    </div>
  )
}

