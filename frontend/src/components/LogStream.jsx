import { useInvestigation } from '../hooks/useInvestigation'
import { Search, X } from 'lucide-react'
import { format } from 'date-fns'
import { useState, useMemo, useEffect, useRef } from 'react'

export default function LogStream() {
  const { logs } = useInvestigation()
  const [searchTerm, setSearchTerm] = useState('')
  const [filterAgent, setFilterAgent] = useState('all')
  const [filterLevel, setFilterLevel] = useState('all')
  const logEndRef = useRef(null)

  const agents = useMemo(() => {
    const uniqueAgents = [...new Set(logs.map(log => log.agent))]
    return uniqueAgents.sort()
  }, [logs])

  const filteredLogs = useMemo(() => {
    return logs.filter(log => {
      const matchesSearch = !searchTerm || 
        log.message.toLowerCase().includes(searchTerm.toLowerCase()) ||
        log.agent.toLowerCase().includes(searchTerm.toLowerCase())
      const matchesAgent = filterAgent === 'all' || log.agent === filterAgent
      const matchesLevel = filterLevel === 'all' || log.level === filterLevel
      return matchesSearch && matchesAgent && matchesLevel
    })
  }, [logs, searchTerm, filterAgent, filterLevel])

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [filteredLogs])

  const getLevelColor = (level) => {
    switch (level) {
      case 'error':
        return 'text-dark-error border-l-dark-error'
      case 'warning':
        return 'text-dark-warning border-l-dark-warning'
      case 'info':
        return 'text-dark-accent border-l-dark-accent'
      default:
        return 'text-dark-textMuted border-l-dark-border'
    }
  }

  return (
    <div className="card">
      <h2 className="text-lg font-semibold mb-4">Log Stream</h2>
      
      <div className="space-y-2 mb-4">
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-dark-textMuted" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search logs..."
            className="input pl-10 pr-10"
          />
          {searchTerm && (
            <button
              onClick={() => setSearchTerm('')}
              className="absolute right-3 top-1/2 transform -translate-y-1/2"
            >
              <X className="w-4 h-4 text-dark-textMuted" />
            </button>
          )}
        </div>
        
        <div className="grid grid-cols-2 gap-2">
          <select
            value={filterAgent}
            onChange={(e) => setFilterAgent(e.target.value)}
            className="input text-sm py-1"
          >
            <option value="all">All Agents</option>
            {agents.map(agent => (
              <option key={agent} value={agent}>{agent}</option>
            ))}
          </select>
          
          <select
            value={filterLevel}
            onChange={(e) => setFilterLevel(e.target.value)}
            className="input text-sm py-1"
          >
            <option value="all">All Levels</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
      </div>

      <div className="space-y-1 max-h-96 overflow-y-auto">
        {filteredLogs.length === 0 ? (
          <div className="text-center py-8 text-dark-textMuted">
            No logs matching filters
          </div>
        ) : (
          filteredLogs.map((log, index) => (
            <div
              key={index}
              className={`p-2 rounded border-l-4 text-sm ${getLevelColor(log.level)} bg-dark-surface/50`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-medium text-xs">{log.agent}</span>
                    <span className="text-xs opacity-75">
                      {format(new Date(log.timestamp), 'HH:mm:ss.SSS')}
                    </span>
                  </div>
                  <div className="text-xs break-words">{log.message}</div>
                </div>
              </div>
            </div>
          ))
        )}
        <div ref={logEndRef} />
      </div>
    </div>
  )
}

