import { useInvestigation } from '../hooks/useInvestigation'
import { Download, Filter } from 'lucide-react'
import { format } from 'date-fns'
import { useState, useMemo } from 'react'

export default function TimelineVisualization() {
  const { timeline } = useInvestigation()
  const [filter, setFilter] = useState('all')

  const filteredTimeline = useMemo(() => {
    if (filter === 'all') return timeline
    return timeline.filter(event => event.severity === filter)
  }, [timeline, filter])

  const handleExport = () => {
    const dataStr = JSON.stringify(filteredTimeline, null, 2)
    const dataBlob = new Blob([dataStr], { type: 'application/json' })
    const url = URL.createObjectURL(dataBlob)
    const link = document.createElement('a')
    link.href = url
    link.download = `timeline-${Date.now()}.json`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (timeline.length === 0) {
    return (
      <div className="card">
        <h2 className="text-lg font-semibold mb-4">Timeline Events</h2>
        <div className="text-center py-8 text-dark-textMuted">
          No timeline events yet
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold">Timeline Events</h2>
        <div className="flex items-center gap-2">
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="input text-sm py-1"
          >
            <option value="all">All Events</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
          <button
            onClick={handleExport}
            className="btn-secondary p-2"
            title="Export timeline"
          >
            <Download className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="space-y-2 max-h-96 overflow-y-auto">
        {filteredTimeline.map((event) => (
          <div
            key={event.id}
            className="glass-hover p-3 rounded-lg border-l-4 border-dark-accent"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-medium">{event.event}</span>
                  <span className={`badge badge-${event.severity === 'error' ? 'error' : event.severity === 'warning' ? 'warning' : 'info'}`}>
                    {event.severity}
                  </span>
                </div>
                <div className="text-sm text-dark-textMuted">
                  Source: {event.source}
                </div>
              </div>
              <div className="text-xs text-dark-textMuted ml-4">
                {format(new Date(event.timestamp * 1000), 'HH:mm:ss')}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

