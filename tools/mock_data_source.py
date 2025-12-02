"""Mock data source for testing the incident investigation system."""

import asyncio
from typing import List, Dict, Any
from datetime import datetime, timedelta


class MockDataSource:
    """Mock data source that simulates logs, metrics, alerts, and traces."""

    def __init__(self):
        """Initialize mock data source."""
        self.logs_db = []
        self.metrics_db = []
        self.alerts_db = []
        self.traces_db = []

    async def get_logs(
        self,
        incident_id: str,
        start_time: str,
        end_time: str
    ) -> List[Dict[str, Any]]:
        """Get logs for the incident time range.

        Args:
            incident_id: Incident identifier
            start_time: Start time (ISO format)
            end_time: End time (ISO format)

        Returns:
            List of log entries
        """
        await asyncio.sleep(0.1)  # Simulate async I/O

        # Generate mock logs based on incident ID
        logs = []
        base_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))

        # Simulate different log patterns based on incident type
        if 'database' in incident_id.lower():
            logs.extend([
                {
                    'timestamp': (base_time + timedelta(minutes=i)).isoformat() + 'Z',
                    'level': 'ERROR' if i > 3 else 'WARNING',
                    'message': f'Database connection pool exhausted (attempt {i})' if i > 3 else f'High database latency detected: {100 + i*50}ms',
                    'service': 'api-server'
                }
                for i in range(10)
            ])
        elif 'memory' in incident_id.lower():
            logs.extend([
                {
                    'timestamp': (base_time + timedelta(minutes=i)).isoformat() + 'Z',
                    'level': 'ERROR' if i > 5 else 'WARNING',
                    'message': f'Memory usage at {60 + i*5}%' if i <= 5 else 'Out of memory error',
                    'service': 'worker-service'
                }
                for i in range(8)
            ])
        else:
            logs.extend([
                {
                    'timestamp': (base_time + timedelta(minutes=i)).isoformat() + 'Z',
                    'level': 'ERROR',
                    'message': f'Service unavailable: timeout after {i*2}s',
                    'service': 'api-gateway'
                }
                for i in range(5)
            ])

        return logs

    async def get_metrics(
        self,
        service: str,
        start_time: str,
        end_time: str
    ) -> List[Dict[str, Any]]:
        """Get metrics for a service.

        Args:
            service: Service name
            start_time: Start time (ISO format)
            end_time: End time (ISO format)

        Returns:
            List of metric data points
        """
        await asyncio.sleep(0.1)  # Simulate async I/O

        metrics = []
        base_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))

        # Generate mock metrics
        for i in range(6):
            timestamp = (base_time + timedelta(minutes=i*2)).isoformat() + 'Z'

            # CPU metrics
            metrics.append({
                'timestamp': timestamp,
                'service': service,
                'name': 'cpu_usage_percent',
                'value': 45 + i * 10,
                'threshold': 80,
                'anomaly': i >= 4
            })

            # Memory metrics
            metrics.append({
                'timestamp': timestamp,
                'service': service,
                'name': 'memory_usage_percent',
                'value': 50 + i * 8,
                'threshold': 85,
                'anomaly': i >= 5
            })

            # Response time metrics
            metrics.append({
                'timestamp': timestamp,
                'service': service,
                'name': 'response_time_ms',
                'value': 100 + i * 150,
                'threshold': 500,
                'anomaly': i >= 3
            })

        return metrics

    async def get_alerts(
        self,
        incident_id: str,
        start_time: str,
        end_time: str
    ) -> List[Dict[str, Any]]:
        """Get alerts for the incident.

        Args:
            incident_id: Incident identifier
            start_time: Start time (ISO format)
            end_time: End time (ISO format)

        Returns:
            List of alerts
        """
        await asyncio.sleep(0.1)  # Simulate async I/O

        alerts = []
        base_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))

        # Generate mock alerts
        alerts.extend([
            {
                'timestamp': (base_time + timedelta(minutes=1)).isoformat() + 'Z',
                'severity': 'warning',
                'message': 'High CPU usage detected',
                'source': 'monitoring-system'
            },
            {
                'timestamp': (base_time + timedelta(minutes=3)).isoformat() + 'Z',
                'severity': 'critical',
                'message': 'Service health check failed',
                'source': 'health-checker'
            },
            {
                'timestamp': (base_time + timedelta(minutes=5)).isoformat() + 'Z',
                'severity': 'critical',
                'message': 'Multiple service failures detected',
                'source': 'monitoring-system'
            }
        ])

        return alerts

    async def get_traces(
        self,
        incident_id: str,
        start_time: str,
        end_time: str
    ) -> List[Dict[str, Any]]:
        """Get distributed traces for the incident.

        Args:
            incident_id: Incident identifier
            start_time: Start time (ISO format)
            end_time: End time (ISO format)

        Returns:
            List of trace data
        """
        await asyncio.sleep(0.1)  # Simulate async I/O

        traces = []
        base_time = datetime.fromisoformat(start_time.replace('Z', '+00:00'))

        # Generate mock traces
        for i in range(4):
            traces.append({
                'timestamp': (base_time + timedelta(minutes=i*2)).isoformat() + 'Z',
                'trace_id': f'trace-{incident_id}-{i}',
                'service': 'api-gateway',
                'duration_ms': 200 + i * 300,
                'error': i >= 2,
                'error_message': f'Downstream service timeout' if i >= 2 else None
            })

        return traces
