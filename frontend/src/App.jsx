import { useState, useEffect } from 'react'
import { Toaster } from 'react-hot-toast'
import { useWebSocket } from './hooks/useWebSocket'
import { useInvestigation } from './hooks/useInvestigation'
import Header from './components/Header'
import AgentStatusGrid from './components/AgentStatusGrid'
import InvestigationControl from './components/InvestigationControl'
import TimelineVisualization from './components/TimelineVisualization'
import MetricsCharts from './components/MetricsCharts'
import LogStream from './components/LogStream'
import ProgressTracker from './components/ProgressTracker'
import ReportViewer from './components/ReportViewer'
import ErrorBoundary from './components/ErrorBoundary'
import { InvestigationProvider } from './context/InvestigationContext'

function DashboardContent() {
  const [theme, setTheme] = useState('dark')
  const { connected, reconnect } = useWebSocket()
  const { currentPhase, agents, metrics, timeline, logs } = useInvestigation()

  useEffect(() => {
    document.documentElement.className = theme
  }, [theme])

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark')
  }

  return (
    <div className="min-h-screen bg-dark-bg">
      <Toaster
        position="top-right"
        toastOptions={{
          className: 'glass',
          duration: 4000,
          style: {
            background: 'rgba(30, 41, 59, 0.9)',
            color: '#e2e8f0',
            border: '1px solid rgba(51, 65, 85, 0.5)',
          },
        }}
      />
      
      <Header
        phase={currentPhase}
        connected={connected}
        onReconnect={reconnect}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      <main className="container mx-auto px-4 py-6 space-y-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column */}
          <div className="lg:col-span-2 space-y-6">
            <ProgressTracker />
            <InvestigationControl />
            <TimelineVisualization />
            <MetricsCharts />
          </div>

          {/* Right Column */}
          <div className="space-y-6">
            <AgentStatusGrid />
            <LogStream />
          </div>
        </div>

        {/* Full Width */}
        <ReportViewer />
      </main>
    </div>
  )
}

function App() {
  return (
    <ErrorBoundary>
      <InvestigationProvider>
        <DashboardContent />
      </InvestigationProvider>
    </ErrorBoundary>
  )
}

export default App

