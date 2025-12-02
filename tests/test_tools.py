"""Unit tests for tools module."""

import asyncio
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.mock_data_source import MockDataSource
from tools.metrics_simulator import MetricsSimulator, IncidentPattern


async def test_mock_data_source():
    """Test MockDataSource functionality."""
    print("Running test: MockDataSource")

    data_source = MockDataSource()

    # Test logs
    logs = await data_source.get_logs(
        'TEST-001',
        '2025-01-15T10:00:00Z',
        '2025-01-15T11:00:00Z'
    )
    assert len(logs) > 0, "No logs returned"
    assert 'timestamp' in logs[0], "Log missing timestamp"
    assert 'message' in logs[0], "Log missing message"
    assert 'level' in logs[0], "Log missing level"
    print(f"  ✓ Logs: {len(logs)} entries")

    # Test metrics
    metrics = await data_source.get_metrics(
        'api-server',
        '2025-01-15T10:00:00Z',
        '2025-01-15T11:00:00Z'
    )
    assert len(metrics) > 0, "No metrics returned"
    assert 'timestamp' in metrics[0], "Metric missing timestamp"
    assert 'name' in metrics[0], "Metric missing name"
    assert 'value' in metrics[0], "Metric missing value"
    print(f"  ✓ Metrics: {len(metrics)} entries")

    # Test alerts
    alerts = await data_source.get_alerts(
        'TEST-001',
        '2025-01-15T10:00:00Z',
        '2025-01-15T11:00:00Z'
    )
    assert len(alerts) > 0, "No alerts returned"
    assert 'timestamp' in alerts[0], "Alert missing timestamp"
    assert 'severity' in alerts[0], "Alert missing severity"
    print(f"  ✓ Alerts: {len(alerts)} entries")

    # Test traces
    traces = await data_source.get_traces(
        'TEST-001',
        '2025-01-15T10:00:00Z',
        '2025-01-15T11:00:00Z'
    )
    assert len(traces) > 0, "No traces returned"
    assert 'timestamp' in traces[0], "Trace missing timestamp"
    assert 'service' in traces[0], "Trace missing service"
    print(f"  ✓ Traces: {len(traces)} entries")

    print("  ✅ MockDataSource test passed!\n")


def test_metrics_simulator_memory_leak():
    """Test MetricsSimulator with memory leak pattern."""
    print("Running test: MetricsSimulator - Memory Leak")

    simulator = MetricsSimulator(pattern=IncidentPattern.MEMORY_LEAK)

    start_time = '2025-01-15T14:00:00Z'
    end_time = '2025-01-15T15:00:00Z'
    incident_start = '2025-01-15T14:30:00Z'
    incident_end = '2025-01-15T15:00:00Z'

    metrics = simulator.generate_metrics(
        start_time, end_time, incident_start, incident_end, interval=60
    )

    assert len(metrics) == 7, f"Expected 7 metric types, got {len(metrics)}"

    # Check metric structure
    for metric in metrics:
        assert 'metric_name' in metric, "Metric missing name"
        assert 'datapoints' in metric, "Metric missing datapoints"
        assert 'unit' in metric, "Metric missing unit"
        assert 'tags' in metric, "Metric missing tags"
        assert len(metric['datapoints']) > 0, "No datapoints"

    print(f"  ✓ Generated {len(metrics)} metric types")

    # Find memory metric and verify pattern
    memory_metric = next(m for m in metrics if 'memory' in m['metric_name'])
    memory_values = [dp[1] for dp in memory_metric['datapoints']]

    # Memory should increase during incident
    assert max(memory_values) > min(memory_values), "Memory didn't increase"
    print(f"  ✓ Memory leak pattern detected: {min(memory_values):.1f}% → {max(memory_values):.1f}%")

    # Test anomaly detection
    anomalies = simulator.detect_anomalies(metrics)
    assert len(anomalies) > 0, "No anomalies detected"
    print(f"  ✓ Detected {len(anomalies)} anomalies")

    # Verify anomaly structure
    anomaly = anomalies[0]
    assert 'metric' in anomaly, "Anomaly missing metric"
    assert 'timestamp' in anomaly, "Anomaly missing timestamp"
    assert 'value' in anomaly, "Anomaly missing value"
    assert 'z_score' in anomaly, "Anomaly missing z-score"
    assert 'severity' in anomaly, "Anomaly missing severity"
    assert 'baseline_mean' in anomaly, "Anomaly missing baseline_mean"
    assert 'baseline_std' in anomaly, "Anomaly missing baseline_std"

    print("  ✅ MetricsSimulator memory leak test passed!\n")


def test_metrics_simulator_traffic_spike():
    """Test MetricsSimulator with traffic spike pattern."""
    print("Running test: MetricsSimulator - Traffic Spike")

    simulator = MetricsSimulator(pattern=IncidentPattern.TRAFFIC_SPIKE)

    start_time = '2025-01-15T14:00:00Z'
    end_time = '2025-01-15T15:00:00Z'
    incident_start = '2025-01-15T14:30:00Z'
    incident_end = '2025-01-15T14:35:00Z'

    metrics = simulator.generate_metrics(
        start_time, end_time, incident_start, incident_end, interval=60
    )

    # Find request rate metric
    request_metric = next(m for m in metrics if m['metric_name'] == 'http.request.rate')
    request_values = [dp[1] for dp in request_metric['datapoints']]

    # Request rate should spike significantly
    spike_ratio = max(request_values) / min(request_values)
    assert spike_ratio > 5, f"Expected >5x spike, got {spike_ratio:.1f}x"
    print(f"  ✓ Traffic spike detected: {spike_ratio:.1f}x increase")

    print("  ✅ MetricsSimulator traffic spike test passed!\n")


def test_metrics_simulator_database_issue():
    """Test MetricsSimulator with database issue pattern."""
    print("Running test: MetricsSimulator - Database Issue")

    simulator = MetricsSimulator(pattern=IncidentPattern.DATABASE_ISSUE)

    start_time = '2025-01-15T14:00:00Z'
    end_time = '2025-01-15T15:00:00Z'
    incident_start = '2025-01-15T14:30:00Z'
    incident_end = '2025-01-15T15:00:00Z'

    metrics = simulator.generate_metrics(
        start_time, end_time, incident_start, incident_end, interval=60
    )

    # Find DB connections metric
    db_metric = next(m for m in metrics if m['metric_name'] == 'database.connections.active')
    db_values = [dp[1] for dp in db_metric['datapoints']]

    # DB connections should be high during incident
    assert max(db_values) > 80, "DB connections didn't reach high levels"
    print(f"  ✓ DB connection pool exhaustion: max {max(db_values):.0f} connections")

    # Find response time metric
    response_metric = next(m for m in metrics if m['metric_name'] == 'http.response.time')
    response_values = [dp[1] for dp in response_metric['datapoints']]

    # Response time should spike significantly
    response_spike = max(response_values) / min(response_values)
    assert response_spike > 10, f"Expected >10x response time spike, got {response_spike:.1f}x"
    print(f"  ✓ Response time degradation: {response_spike:.1f}x slower")

    print("  ✅ MetricsSimulator database issue test passed!\n")


def main():
    """Run all tool tests."""
    print("="*80)
    print("Tool Module - Unit Tests")
    print("="*80)
    print()

    try:
        # Run async tests
        asyncio.run(test_mock_data_source())

        # Run sync tests
        test_metrics_simulator_memory_leak()
        test_metrics_simulator_traffic_spike()
        test_metrics_simulator_database_issue()

        print("="*80)
        print("All tool tests passed! ✅")
        print("="*80)

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
