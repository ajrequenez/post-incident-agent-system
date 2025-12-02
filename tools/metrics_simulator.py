"""Metrics simulator for generating realistic monitoring data (Datadog/CloudWatch style)."""

import random
import math
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum


class IncidentPattern(Enum):
    """Types of incident patterns to simulate."""
    MEMORY_LEAK = "memory_leak"
    TRAFFIC_SPIKE = "traffic_spike"
    DATABASE_ISSUE = "database_issue"
    DEPLOY_FAILURE = "deploy_failure"
    NORMAL = "normal"


class MetricsSimulator:
    """Simulates realistic metrics data similar to Datadog/CloudWatch.

    Generates time series data for various system metrics with realistic
    patterns and anomalies during incidents.
    """

    def __init__(self, pattern: IncidentPattern = IncidentPattern.NORMAL):
        """Initialize the metrics simulator.

        Args:
            pattern: The incident pattern to simulate
        """
        self.pattern = pattern
        self.random = random.Random(42)  # Deterministic for testing

    def generate_metrics(
        self,
        start_time: str,
        end_time: str,
        incident_start: Optional[str] = None,
        incident_end: Optional[str] = None,
        interval: int = 60
    ) -> List[Dict[str, Any]]:
        """Generate realistic metrics data for the given time range.

        Args:
            start_time: Start timestamp (ISO format)
            end_time: End timestamp (ISO format)
            incident_start: When the incident started (ISO format)
            incident_end: When the incident ended (ISO format)
            interval: Data point interval in seconds (default: 60s)

        Returns:
            List of metric dictionaries in time series format
        """
        start_dt = self._parse_timestamp(start_time)
        end_dt = self._parse_timestamp(end_time)
        incident_start_dt = self._parse_timestamp(incident_start) if incident_start else None
        incident_end_dt = self._parse_timestamp(incident_end) if incident_end else None

        # Generate timestamps
        timestamps = self._generate_timestamps(start_dt, end_dt, interval)

        # Generate metrics
        metrics = []

        # CPU Usage
        metrics.append(self._generate_cpu_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Memory Usage
        metrics.append(self._generate_memory_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Request Rate
        metrics.append(self._generate_request_rate_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Error Rate
        metrics.append(self._generate_error_rate_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Response Time
        metrics.append(self._generate_response_time_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Database Connection Pool
        metrics.append(self._generate_db_connections_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        # Disk I/O
        metrics.append(self._generate_disk_io_metric(
            timestamps, incident_start_dt, incident_end_dt
        ))

        return metrics

    def detect_anomalies(self, metrics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Detect anomalies in the metrics data.

        Args:
            metrics: List of metric dictionaries

        Returns:
            List of detected anomalies with metadata
        """
        anomalies = []

        for metric in metrics:
            metric_name = metric['metric_name']
            datapoints = metric['datapoints']

            # Calculate baseline statistics (first 20% of data)
            baseline_size = max(5, len(datapoints) // 5)
            baseline_values = [dp[1] for dp in datapoints[:baseline_size]]
            baseline_mean = sum(baseline_values) / len(baseline_values)
            baseline_std = self._calculate_std(baseline_values, baseline_mean)

            # Detect anomalies (values beyond 3 standard deviations)
            threshold = 3.0
            for timestamp, value in datapoints:
                if baseline_std > 0:
                    z_score = abs(value - baseline_mean) / baseline_std
                    if z_score > threshold:
                        anomalies.append({
                            'metric': metric_name,
                            'timestamp': timestamp,
                            'value': value,
                            'baseline_mean': baseline_mean,
                            'baseline_std': baseline_std,
                            'z_score': z_score,
                            'severity': self._classify_severity(z_score)
                        })

        return anomalies

    def _generate_timestamps(
        self,
        start: datetime,
        end: datetime,
        interval: int
    ) -> List[datetime]:
        """Generate list of timestamps at given interval."""
        timestamps = []
        current = start
        while current <= end:
            timestamps.append(current)
            current += timedelta(seconds=interval)
        return timestamps

    def _generate_cpu_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate CPU usage metric."""
        datapoints = []

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                # During incident behavior
                if self.pattern == IncidentPattern.MEMORY_LEAK:
                    # CPU stays relatively normal during memory leak
                    base = 45.0
                    value = base + self.random.gauss(0, 8)
                elif self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # CPU spikes with traffic
                    base = 85.0
                    value = base + self.random.gauss(0, 5)
                elif self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # CPU normal, database is slow
                    base = 50.0
                    value = base + self.random.gauss(0, 10)
                elif self.pattern == IncidentPattern.DEPLOY_FAILURE:
                    # CPU normal, errors spike
                    base = 42.0
                    value = base + self.random.gauss(0, 8)
                else:
                    base = 40.0
                    value = base + self.random.gauss(0, 5)
            else:
                # Normal operation
                base = 40.0
                value = base + self.random.gauss(0, 5)

            # Clamp between 0 and 100
            value = max(0, min(100, value))
            datapoints.append([self._format_timestamp(ts), round(value, 2)])

        return {
            'metric_name': 'system.cpu.usage',
            'datapoints': datapoints,
            'unit': 'percentage',
            'tags': ['host:web-server-01', 'env:production']
        }

    def _generate_memory_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate memory usage metric."""
        datapoints = []
        base_memory = 55.0  # Start at 55% memory usage

        for i, ts in enumerate(timestamps):
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.MEMORY_LEAK:
                    # Gradual increase for memory leak
                    incident_duration = (incident_end - incident_start).total_seconds() if incident_end else 7200
                    time_into_incident = (ts - incident_start).total_seconds()
                    leak_rate = 30.0 / incident_duration  # 30% increase over incident
                    value = base_memory + (leak_rate * time_into_incident) + self.random.gauss(0, 2)
                elif self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # Memory increases with traffic
                    base = 75.0
                    value = base + self.random.gauss(0, 3)
                else:
                    # Normal memory usage
                    value = base_memory + self.random.gauss(0, 2)
            else:
                # Normal operation with slight upward drift
                value = base_memory + (i * 0.01) + self.random.gauss(0, 2)

            # Clamp between 0 and 100
            value = max(0, min(100, value))
            datapoints.append([self._format_timestamp(ts), round(value, 2)])

        return {
            'metric_name': 'system.memory.usage',
            'datapoints': datapoints,
            'unit': 'percentage',
            'tags': ['host:web-server-01', 'env:production']
        }

    def _generate_request_rate_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate request rate metric."""
        datapoints = []
        normal_rate = 250.0  # requests per second

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # 10x traffic spike
                    base = normal_rate * 10
                    value = base + self.random.gauss(0, 200)
                elif self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # Requests drop as system becomes unresponsive
                    base = normal_rate * 0.3
                    value = base + self.random.gauss(0, 20)
                elif self.pattern == IncidentPattern.DEPLOY_FAILURE:
                    # Requests drop due to errors
                    base = normal_rate * 0.5
                    value = base + self.random.gauss(0, 30)
                else:
                    base = normal_rate
                    value = base + self.random.gauss(0, 20)
            else:
                # Normal operation
                base = normal_rate
                value = base + self.random.gauss(0, 20)

            value = max(0, value)
            datapoints.append([self._format_timestamp(ts), round(value, 2)])

        return {
            'metric_name': 'http.request.rate',
            'datapoints': datapoints,
            'unit': 'requests_per_second',
            'tags': ['service:web-api', 'env:production']
        }

    def _generate_error_rate_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate error rate metric."""
        datapoints = []
        normal_error_rate = 0.1  # 0.1% error rate

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.DEPLOY_FAILURE:
                    # Immediate spike in errors after deploy
                    base = 15.0
                    value = base + self.random.gauss(0, 2)
                elif self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # Errors increase as DB times out
                    base = 8.0
                    value = base + self.random.gauss(0, 1.5)
                elif self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # Some errors due to overload
                    base = 3.0
                    value = base + self.random.gauss(0, 0.5)
                elif self.pattern == IncidentPattern.MEMORY_LEAK:
                    # Errors increase as memory fills up
                    incident_duration = (incident_end - incident_start).total_seconds() if incident_end else 7200
                    time_into_incident = (ts - incident_start).total_seconds()
                    error_growth = 10.0 / incident_duration
                    value = normal_error_rate + (error_growth * time_into_incident) + self.random.gauss(0, 0.5)
                else:
                    value = normal_error_rate + self.random.gauss(0, 0.05)
            else:
                # Normal operation
                value = normal_error_rate + self.random.gauss(0, 0.05)

            value = max(0, min(100, value))
            datapoints.append([self._format_timestamp(ts), round(value, 3)])

        return {
            'metric_name': 'http.error.rate',
            'datapoints': datapoints,
            'unit': 'percentage',
            'tags': ['service:web-api', 'env:production']
        }

    def _generate_response_time_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate response time metric."""
        datapoints = []
        normal_response = 200.0  # 200ms

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # Response time spikes dramatically
                    base = 5000.0
                    value = base + self.random.gauss(0, 500)
                elif self.pattern == IncidentPattern.MEMORY_LEAK:
                    # Response time degrades gradually
                    incident_duration = (incident_end - incident_start).total_seconds() if incident_end else 7200
                    time_into_incident = (ts - incident_start).total_seconds()
                    degradation = 3000.0 / incident_duration
                    value = normal_response + (degradation * time_into_incident) + self.random.gauss(0, 100)
                elif self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # Response time increases under load
                    base = 800.0
                    value = base + self.random.gauss(0, 100)
                elif self.pattern == IncidentPattern.DEPLOY_FAILURE:
                    # Some requests slow, some fast (mixed behavior)
                    base = 600.0
                    value = base + self.random.gauss(0, 200)
                else:
                    value = normal_response + self.random.gauss(0, 20)
            else:
                # Normal operation
                value = normal_response + self.random.gauss(0, 20)

            value = max(0, value)
            datapoints.append([self._format_timestamp(ts), round(value, 2)])

        return {
            'metric_name': 'http.response.time',
            'datapoints': datapoints,
            'unit': 'milliseconds',
            'tags': ['service:web-api', 'env:production']
        }

    def _generate_db_connections_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate database connection pool metric."""
        datapoints = []
        normal_connections = 25  # out of 100 max

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # Connection pool exhaustion
                    base = 95
                    value = base + self.random.gauss(0, 3)
                elif self.pattern == IncidentPattern.TRAFFIC_SPIKE:
                    # High connection usage
                    base = 75
                    value = base + self.random.gauss(0, 5)
                else:
                    value = normal_connections + self.random.gauss(0, 3)
            else:
                # Normal operation
                value = normal_connections + self.random.gauss(0, 3)

            value = max(0, min(100, value))
            datapoints.append([self._format_timestamp(ts), int(value)])

        return {
            'metric_name': 'database.connections.active',
            'datapoints': datapoints,
            'unit': 'count',
            'tags': ['database:postgres-primary', 'env:production']
        }

    def _generate_disk_io_metric(
        self,
        timestamps: List[datetime],
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> Dict[str, Any]:
        """Generate disk I/O metric."""
        datapoints = []
        normal_io = 150.0  # MB/s

        for ts in timestamps:
            if self._is_during_incident(ts, incident_start, incident_end):
                if self.pattern == IncidentPattern.DATABASE_ISSUE:
                    # Heavy disk I/O during database issues
                    base = 450.0
                    value = base + self.random.gauss(0, 50)
                elif self.pattern == IncidentPattern.MEMORY_LEAK:
                    # Increased I/O as system swaps
                    incident_duration = (incident_end - incident_start).total_seconds() if incident_end else 7200
                    time_into_incident = (ts - incident_start).total_seconds()
                    io_increase = 200.0 / incident_duration
                    value = normal_io + (io_increase * time_into_incident) + self.random.gauss(0, 20)
                else:
                    value = normal_io + self.random.gauss(0, 20)
            else:
                # Normal operation
                value = normal_io + self.random.gauss(0, 20)

            value = max(0, value)
            datapoints.append([self._format_timestamp(ts), round(value, 2)])

        return {
            'metric_name': 'system.disk.io',
            'datapoints': datapoints,
            'unit': 'megabytes_per_second',
            'tags': ['host:web-server-01', 'env:production']
        }

    def _is_during_incident(
        self,
        timestamp: datetime,
        incident_start: Optional[datetime],
        incident_end: Optional[datetime]
    ) -> bool:
        """Check if timestamp falls during the incident window."""
        if not incident_start:
            return False
        if not incident_end:
            return timestamp >= incident_start
        return incident_start <= timestamp <= incident_end

    def _parse_timestamp(self, timestamp: str) -> datetime:
        """Parse ISO format timestamp."""
        if timestamp.endswith('Z'):
            timestamp = timestamp[:-1] + '+00:00'
        return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))

    def _format_timestamp(self, dt: datetime) -> str:
        """Format datetime as ISO timestamp."""
        return dt.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'

    def _calculate_std(self, values: List[float], mean: float) -> float:
        """Calculate standard deviation."""
        if len(values) < 2:
            return 0
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return math.sqrt(variance)

    def _classify_severity(self, z_score: float) -> str:
        """Classify anomaly severity based on z-score."""
        if z_score > 5:
            return 'critical'
        elif z_score > 4:
            return 'high'
        elif z_score > 3:
            return 'medium'
        else:
            return 'low'


def get_pattern_description(pattern: IncidentPattern) -> Dict[str, str]:
    """Get human-readable description of incident pattern.

    Args:
        pattern: The incident pattern

    Returns:
        Dictionary with pattern details
    """
    descriptions = {
        IncidentPattern.MEMORY_LEAK: {
            'name': 'Memory Leak',
            'description': 'Gradual memory increase over 2 hours leading to OOM',
            'symptoms': 'Memory usage increases from 55% to 85%+, response time degrades, errors increase gradually'
        },
        IncidentPattern.TRAFFIC_SPIKE: {
            'name': 'Traffic Spike',
            'description': 'Sudden 10x increase in request volume',
            'symptoms': 'Request rate spikes 10x, CPU at 85%+, response time increases to 800ms, some errors'
        },
        IncidentPattern.DATABASE_ISSUE: {
            'name': 'Database Issue',
            'description': 'Database connection pool exhaustion or slow queries',
            'symptoms': 'Response time spikes to 5000ms, connections at 95%+, high disk I/O, request rate drops'
        },
        IncidentPattern.DEPLOY_FAILURE: {
            'name': 'Deploy Failure',
            'description': 'Bad deployment causing immediate error spike',
            'symptoms': 'Error rate jumps to 15% immediately, request rate drops 50%, response time increases'
        },
        IncidentPattern.NORMAL: {
            'name': 'Normal Operation',
            'description': 'No incident, normal baseline metrics',
            'symptoms': 'All metrics within normal ranges'
        }
    }
    return descriptions.get(pattern, {'name': 'Unknown', 'description': '', 'symptoms': ''})
