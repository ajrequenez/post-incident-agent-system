import { useInvestigation } from '../hooks/useInvestigation'
import { LineChart, Line, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { useState, useEffect } from 'react'

export default function MetricsCharts() {
  const { metrics } = useInvestigation()
  const [history, setHistory] = useState([])

  useEffect(() => {
    const newPoint = {
      time: new Date().toLocaleTimeString(),
      memory: metrics.memory,
      api_calls: metrics.api_calls,
      cost: metrics.cost,
    }
    setHistory(prev => [...prev.slice(-19), newPoint])
  }, [metrics])

  const chartData = history.map((point, index) => ({
    ...point,
    index,
  }))

  return (
    <div className="card">
      <h2 className="text-lg font-semibold mb-4">System Metrics</h2>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
        <div className="glass p-4 rounded-lg">
          <div className="text-sm text-dark-textMuted mb-1">Memory Usage</div>
          <div className="text-2xl font-bold text-dark-accent">
            {metrics.memory.toFixed(1)} MB
          </div>
        </div>
        <div className="glass p-4 rounded-lg">
          <div className="text-sm text-dark-textMuted mb-1">API Calls</div>
          <div className="text-2xl font-bold text-dark-accent">
            {metrics.api_calls}
          </div>
        </div>
        <div className="glass p-4 rounded-lg">
          <div className="text-sm text-dark-textMuted mb-1">Estimated Cost</div>
          <div className="text-2xl font-bold text-dark-accent">
            ${metrics.cost.toFixed(4)}
          </div>
        </div>
        <div className="glass p-4 rounded-lg">
          <div className="text-sm text-dark-textMuted mb-1">CPU Usage</div>
          <div className="text-2xl font-bold text-dark-accent">
            {metrics.cpu.toFixed(1)}%
          </div>
        </div>
      </div>

      {chartData.length > 0 && (
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="colorMemory" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#60a5fa" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="#60a5fa" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="time" stroke="#94a3b8" />
              <YAxis stroke="#94a3b8" />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#1e293b',
                  border: '1px solid #334155',
                  borderRadius: '8px',
                }}
              />
              <Area
                type="monotone"
                dataKey="memory"
                stroke="#60a5fa"
                fillOpacity={1}
                fill="url(#colorMemory)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}

