import { useState, useEffect, useCallback } from 'react'
import { FileText, Download, X, ExternalLink, Eye } from 'lucide-react'
import { useInvestigationContext } from '../context/InvestigationContext'
import toast from 'react-hot-toast'
import { format } from 'date-fns'

export default function ReportViewer() {
  const { reports, addReport } = useInvestigationContext()
  const [selectedReport, setSelectedReport] = useState(null)
  const [reportData, setReportData] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    // Load reports from localStorage on mount
    const storedReports = localStorage.getItem('investigation_reports')
    if (storedReports) {
      try {
        const parsed = JSON.parse(storedReports)
        parsed.forEach(report => {
          addReport(report)
        })
      } catch (e) {
        console.error('Error parsing stored reports:', e)
      }
    }
  }, [addReport])

  const handleReportGenerated = useCallback(async (reportInfo) => {
    try {
      let fullReport = null
      
      // Try to use report from broadcast if available
      if (reportInfo.report) {
        fullReport = reportInfo.report
      } else if (reportInfo.report_paths?.json) {
        // Otherwise fetch from API
        const response = await fetch(reportInfo.report_paths.json)
        if (!response.ok) {
          throw new Error('Failed to fetch report')
        }
        fullReport = await response.json()
      } else {
        throw new Error('No report data available')
      }
      
      const report = {
        ...reportInfo,
        data: fullReport,
      }
      
      addReport(report)
      
      // Save to localStorage
      setTimeout(() => {
        const currentReports = JSON.parse(localStorage.getItem('investigation_reports') || '[]')
        if (!currentReports.find(r => r.report_id === report.report_id || 
                                     (r.incident_id === report.incident_id && !report.report_id))) {
          currentReports.unshift(report)
          localStorage.setItem('investigation_reports', JSON.stringify(currentReports))
        }
      }, 100)
      
      toast.success(`Report generated: ${report.incident_id}`)
    } catch (error) {
      console.error('Error loading report:', error)
      toast.error('Failed to load report')
    }
  }, [addReport])

  // Listen for report_generated messages from WebSocket
  useEffect(() => {
    const handleCustomEvent = (event) => {
      handleReportGenerated(event.detail)
    }

    window.addEventListener('report-generated', handleCustomEvent)

    return () => {
      window.removeEventListener('report-generated', handleCustomEvent)
    }
  }, [handleReportGenerated])

  const handleDownload = async (report) => {
    try {
      if (!report.report_paths?.json) {
        // Fallback: download from report data if available
        if (report.data) {
          const dataStr = JSON.stringify(report.data, null, 2)
          const dataBlob = new Blob([dataStr], { type: 'application/json' })
          const url = URL.createObjectURL(dataBlob)
          const link = document.createElement('a')
          link.href = url
          link.download = `report-${report.incident_id || report.report_id || Date.now()}.json`
          link.click()
          URL.revokeObjectURL(url)
          toast.success('Report downloaded')
          return
        }
        throw new Error('Report path not available')
      }

      const response = await fetch(report.report_paths.json)
      if (!response.ok) {
        throw new Error('Failed to download report')
      }
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `report-${report.incident_id || report.report_id}.json`
      link.click()
      URL.revokeObjectURL(url)
      toast.success('Report downloaded')
    } catch (error) {
      console.error('Error downloading report:', error)
      toast.error('Failed to download report')
    }
  }

  const handleViewHtml = (report) => {
    if (!report.report_paths?.html) {
      toast.error('HTML report not available')
      return
    }
    
    const url = `${window.location.origin}${report.report_paths.html}`
    window.open(url, '_blank')
  }

  const handleViewReport = async (report) => {
    setSelectedReport(report)
    setLoading(true)
    
    try {
      if (report.data) {
        setReportData(report.data)
      } else if (report.report_paths?.json) {
        const response = await fetch(report.report_paths.json)
        if (!response.ok) {
          throw new Error('Failed to fetch report')
        }
        const data = await response.json()
        setReportData(data)
      } else {
        setReportData(null)
      }
    } catch (error) {
      console.error('Error loading report data:', error)
      toast.error('Failed to load report data')
      setReportData(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold">Generated Reports</h2>
        <span className="text-sm text-dark-textMuted">
          {reports.length} report{reports.length !== 1 ? 's' : ''}
        </span>
      </div>

      {reports.length === 0 ? (
        <div className="text-center py-8 text-dark-textMuted">
          No reports generated yet. Reports will appear here when investigations complete.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {reports.map((report) => (
            <div
              key={report.report_id || report.incident_id}
              className="glass-hover p-4 rounded-lg border border-dark-border"
            >
              <div className="flex items-center gap-2 mb-2">
                <FileText className="w-5 h-5 text-dark-accent" />
                <span className="font-medium">{report.incident_id || 'Report'}</span>
              </div>
              <div className="text-sm text-dark-textMuted mb-3">
                {report.generated_at 
                  ? format(new Date(report.generated_at), 'MMM d, yyyy HH:mm')
                  : 'Unknown date'}
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleViewReport(report)}
                  className="btn-secondary text-xs flex items-center gap-1"
                >
                  <Eye className="w-3 h-3" />
                  View
                </button>
                <button
                  onClick={() => handleDownload(report)}
                  className="btn-secondary text-xs flex items-center gap-1"
                  title="Download JSON"
                >
                  <Download className="w-3 h-3" />
                  JSON
                </button>
                {report.report_paths?.html && (
                  <button
                    onClick={() => handleViewHtml(report)}
                    className="btn-secondary text-xs flex items-center gap-1"
                    title="View HTML Report"
                  >
                    <ExternalLink className="w-3 h-3" />
                    HTML
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {selectedReport && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="card max-w-6xl w-full max-h-[90vh] overflow-hidden flex flex-col">
            <div className="flex items-center justify-between mb-4 pb-4 border-b border-dark-border">
              <div>
                <h3 className="text-xl font-semibold">
                  {selectedReport.incident_id || 'Report Details'}
                </h3>
                {selectedReport.generated_at && (
                  <div className="text-sm text-dark-textMuted mt-1">
                    Generated: {format(new Date(selectedReport.generated_at), 'PPpp')}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleDownload(selectedReport)}
                  className="btn-secondary p-2"
                  title="Download JSON"
                >
                  <Download className="w-5 h-5" />
                </button>
                {selectedReport.report_paths?.html && (
                  <button
                    onClick={() => handleViewHtml(selectedReport)}
                    className="btn-secondary p-2"
                    title="View HTML Report"
                  >
                    <ExternalLink className="w-5 h-5" />
                  </button>
                )}
                <button
                  onClick={() => {
                    setSelectedReport(null)
                    setReportData(null)
                  }}
                  className="btn-secondary p-2"
                  title="Close"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>
            <div className="flex-1 overflow-y-auto">
              {loading ? (
                <div className="text-center py-8 text-dark-textMuted">
                  Loading report...
                </div>
              ) : reportData ? (
                <div className="space-y-4">
                  {/* Report Summary */}
                  {reportData.incident_summary && (
                    <div className="glass p-4 rounded-lg">
                      <h4 className="font-semibold mb-2">Incident Summary</h4>
                      <div className="grid grid-cols-2 gap-2 text-sm">
                        <div>
                          <span className="text-dark-textMuted">Title:</span>{' '}
                          {reportData.incident_summary.title}
                        </div>
                        <div>
                          <span className="text-dark-textMuted">Severity:</span>{' '}
                          <span className={`badge badge-${reportData.incident_summary.severity === 'high' ? 'error' : 'warning'}`}>
                            {reportData.incident_summary.severity}
                          </span>
                        </div>
                        <div>
                          <span className="text-dark-textMuted">Status:</span>{' '}
                          {reportData.incident_summary.status}
                        </div>
                        <div>
                          <span className="text-dark-textMuted">Affected Services:</span>{' '}
                          {reportData.incident_summary.affected_services?.join(', ')}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Evidence Summary */}
                  {reportData.evidence_summary && (
                    <div className="glass p-4 rounded-lg">
                      <h4 className="font-semibold mb-2">Evidence Summary</h4>
                      <div className="grid grid-cols-3 gap-2 text-sm">
                        <div>Logs: {reportData.evidence_summary.logs_collected || 0}</div>
                        <div>Metrics: {reportData.evidence_summary.metrics_collected || 0}</div>
                        <div>Alerts: {reportData.evidence_summary.alerts_collected || 0}</div>
                        <div>Traces: {reportData.evidence_summary.traces_collected || 0}</div>
                        {reportData.evidence_summary.anomalies_detected > 0 && (
                          <div>Anomalies: {reportData.evidence_summary.anomalies_detected}</div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Root Cause Analysis */}
                  {reportData.root_cause_analysis && (
                    <div className="glass p-4 rounded-lg">
                      <h4 className="font-semibold mb-2">Root Cause Analysis</h4>
                      {reportData.root_cause_analysis.root_causes?.map((cause, idx) => (
                        <div key={idx} className="mb-2 text-sm">
                          <div className="font-medium">{cause.description}</div>
                          {cause.confidence && (
                            <div className="text-dark-textMuted">
                              Confidence: {(cause.confidence * 100).toFixed(0)}%
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Full JSON View */}
                  <details className="glass p-4 rounded-lg">
                    <summary className="font-semibold cursor-pointer">Full JSON Report</summary>
                    <pre className="mt-4 bg-dark-bg p-4 rounded-lg overflow-x-auto text-xs">
                      {JSON.stringify(reportData, null, 2)}
                    </pre>
                  </details>
                </div>
              ) : (
                <div className="text-center py-8 text-dark-textMuted">
                  Report data not available
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

