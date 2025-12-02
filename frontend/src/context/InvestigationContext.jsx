import { createContext, useContext, useState, useCallback } from 'react'

const InvestigationContext = createContext(null)

export function InvestigationProvider({ children }) {
  const [investigations, setInvestigations] = useState([])
  const [currentInvestigation, setCurrentInvestigation] = useState(null)
  const [agents, setAgents] = useState({})
  const [phase, setPhase] = useState('INITIALIZING')
  const [progress, setProgress] = useState(0)
  const [metrics, setMetrics] = useState({
    memory: 0,
    api_calls: 0,
    cost: 0,
    cpu: 0,
  })
  const [timeline, setTimeline] = useState([])
  const [logs, setLogs] = useState([])
  const [reports, setReports] = useState([])

  const updateAgent = useCallback((agentName, status) => {
    setAgents(prev => ({
      ...prev,
      [agentName]: {
        ...prev[agentName],
        ...status,
        updatedAt: Date.now(),
      },
    }))
  }, [])

  const addTimelineEvent = useCallback((event) => {
    setTimeline(prev => [event, ...prev].slice(0, 100))
  }, [])

  const addLog = useCallback((log) => {
    setLogs(prev => [log, ...prev].slice(0, 500))
  }, [])

  const updatePhase = useCallback((newPhase, newProgress) => {
    setPhase(newPhase)
    setProgress(newProgress)
  }, [])

  const updateMetrics = useCallback((newMetrics) => {
    setMetrics(prev => ({ ...prev, ...newMetrics }))
  }, [])

  const addReport = useCallback((report) => {
    setReports(prev => {
      // Avoid duplicates
      if (prev.find(r => r.report_id === report.report_id || 
                       (r.incident_id === report.incident_id && !report.report_id))) {
        return prev
      }
      return [report, ...prev]
    })
  }, [])

  const value = {
    investigations,
    currentInvestigation,
    agents,
    phase,
    progress,
    metrics,
    timeline,
    logs,
    reports,
    setCurrentInvestigation,
    updateAgent,
    addTimelineEvent,
    addLog,
    updatePhase,
    updateMetrics,
    setInvestigations,
    addReport,
  }

  return (
    <InvestigationContext.Provider value={value}>
      {children}
    </InvestigationContext.Provider>
  )
}

export function useInvestigationContext() {
  const context = useContext(InvestigationContext)
  if (!context) {
    throw new Error('useInvestigationContext must be used within InvestigationProvider')
  }
  return context
}

