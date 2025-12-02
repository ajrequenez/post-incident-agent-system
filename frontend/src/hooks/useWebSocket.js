import { useState, useEffect, useRef, useCallback } from 'react'
import toast from 'react-hot-toast'
import { useInvestigationContext } from '../context/InvestigationContext'

export function useWebSocket() {
  const [connected, setConnected] = useState(false)
  const [reconnectAttempts, setReconnectAttempts] = useState(0)
  const wsRef = useRef(null)
  const reconnectTimeoutRef = useRef(null)
  const {
    updateAgent,
    addTimelineEvent,
    addLog,
    updatePhase,
    updateMetrics,
  } = useInvestigationContext()

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.hostname}:8000/ws`
    
    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws

      ws.onopen = () => {
        setConnected(true)
        setReconnectAttempts(0)
        toast.success('Connected to server')
      }

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          handleMessage(message)
        } catch (error) {
          console.error('Error parsing WebSocket message:', error)
        }
      }

      ws.onerror = (error) => {
        console.error('WebSocket error:', error)
        toast.error('WebSocket connection error')
      }

      ws.onclose = () => {
        setConnected(false)
        scheduleReconnect()
      }
    } catch (error) {
      console.error('Error creating WebSocket:', error)
      scheduleReconnect()
    }
  }, [])

  const handleMessage = useCallback((message) => {
    switch (message.type) {
      case 'connection':
        addLog({
          level: 'info',
          message: `Connected as ${message.client_id}`,
          timestamp: Date.now(),
          agent: 'System',
        })
        break

      case 'agent_status':
        updateAgent(message.data.agent_name, message.data)
        break

      case 'phase_change':
        updatePhase(message.data.phase, message.data.progress_percentage)
        addLog({
          level: 'info',
          message: `Phase changed to ${message.data.phase}`,
          timestamp: Date.now(),
          agent: 'System',
        })
        break

      case 'metrics_update':
        updateMetrics(message.data)
        break

      case 'timeline_event':
        addTimelineEvent({
          ...message.data,
          id: `${message.data.timestamp}-${message.data.event}`,
        })
        break

      case 'log_message':
        addLog(message.data)
        break

      case 'report_generated':
        // Dispatch custom event for ReportViewer to handle
        window.dispatchEvent(new CustomEvent('report-generated', { detail: message.data }))
        break

      case 'ping':
        // Keepalive, no action needed
        break

      default:
        console.log('Unknown message type:', message.type)
    }
  }, [updateAgent, addTimelineEvent, addLog, updatePhase, updateMetrics])

  const scheduleReconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }

    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), 30000)
    setReconnectAttempts(prev => prev + 1)

    reconnectTimeoutRef.current = setTimeout(() => {
      if (!connected) {
        toast.loading('Reconnecting...', { id: 'reconnect' })
        connect()
      }
    }, delay)
  }, [connected, reconnectAttempts, connect])

  const reconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
    }
    connect()
  }, [connect])

  useEffect(() => {
    connect()

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, []) // Only connect once on mount

  return { connected, reconnect, reconnectAttempts }
}

