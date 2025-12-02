"""Tests for EvidenceAnalyzer and EvidenceCollectorAgent LLM integration.

This module tests:
- EvidenceAnalyzer methods and prompts
- EvidenceCollectorAgent with LLM provider
- Integration between evidence analyzer and mock provider
"""

import asyncio
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import importlib.util

# Add parent directory to path for imports
project_root = str(Path(__file__).parent.parent)
sys.path.insert(0, project_root)


def import_module_directly(module_name: str, file_path: str):
    """Import a module directly from file path, bypassing package __init__.py."""
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


# Import modules directly to avoid numpy dependency
base_provider = import_module_directly(
    "reasoning.providers.base_provider",
    os.path.join(project_root, "reasoning/providers/base_provider.py")
)
LLMConfig = base_provider.LLMConfig
LLMProviderType = base_provider.LLMProviderType
LLMResponse = base_provider.LLMResponse

mock_provider = import_module_directly(
    "reasoning.providers.mock_provider",
    os.path.join(project_root, "reasoning/providers/mock_provider.py")
)
MockProvider = mock_provider.MockProvider

evidence_analyzer = import_module_directly(
    "reasoning.analyzers.evidence_analyzer",
    os.path.join(project_root, "reasoning/analyzers/evidence_analyzer.py")
)
EvidenceAnalyzer = evidence_analyzer.EvidenceAnalyzer


class TestEvidenceAnalyzerPrompts(unittest.TestCase):
    """Tests for EvidenceAnalyzer prompt templates."""

    def test_relevance_scoring_prompt_exists(self):
        """Test that relevance scoring prompt template is defined."""
        self.assertIn("relevance", EvidenceAnalyzer.RELEVANCE_SCORING_PROMPT.lower())
        self.assertIn("{incident_data}", EvidenceAnalyzer.RELEVANCE_SCORING_PROMPT)
        self.assertIn("{evidence}", EvidenceAnalyzer.RELEVANCE_SCORING_PROMPT)

    def test_log_summarization_prompt_exists(self):
        """Test that log summarization prompt template is defined."""
        self.assertIn("log", EvidenceAnalyzer.LOG_SUMMARIZATION_PROMPT.lower())
        self.assertIn("{incident_context}", EvidenceAnalyzer.LOG_SUMMARIZATION_PROMPT)
        self.assertIn("{logs}", EvidenceAnalyzer.LOG_SUMMARIZATION_PROMPT)

    def test_metric_anomaly_prompt_exists(self):
        """Test that metric anomaly prompt template is defined."""
        self.assertIn("anomal", EvidenceAnalyzer.METRIC_ANOMALY_PROMPT.lower())
        self.assertIn("{incident_context}", EvidenceAnalyzer.METRIC_ANOMALY_PROMPT)
        self.assertIn("{anomalies}", EvidenceAnalyzer.METRIC_ANOMALY_PROMPT)

    def test_alert_correlation_prompt_exists(self):
        """Test that alert correlation prompt template is defined."""
        self.assertIn("alert", EvidenceAnalyzer.ALERT_CORRELATION_PROMPT.lower())
        self.assertIn("{incident_context}", EvidenceAnalyzer.ALERT_CORRELATION_PROMPT)
        self.assertIn("{alerts}", EvidenceAnalyzer.ALERT_CORRELATION_PROMPT)

    def test_communication_summary_prompt_exists(self):
        """Test that communication summary prompt template is defined."""
        self.assertIn("communicat", EvidenceAnalyzer.COMMUNICATION_SUMMARY_PROMPT.lower())
        self.assertIn("{incident_context}", EvidenceAnalyzer.COMMUNICATION_SUMMARY_PROMPT)
        self.assertIn("{communications}", EvidenceAnalyzer.COMMUNICATION_SUMMARY_PROMPT)


class TestEvidenceAnalyzerWithMockProvider(unittest.TestCase):
    """Tests for EvidenceAnalyzer using MockProvider."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = EvidenceAnalyzer(self.provider)

        # Sample incident data
        self.sample_incident = {
            "incident_id": "INC-2024-001",
            "title": "Database connection pool exhaustion",
            "severity": "high",
            "start_time": "2024-01-15T14:30:00Z",
            "end_time": "2024-01-15T16:00:00Z",
            "affected_services": ["api-server", "payment-service", "database"]
        }

        # Sample evidence
        self.sample_evidence = {
            "logs": [
                {
                    "timestamp": "2024-01-15T14:30:00Z",
                    "level": "info",
                    "message": "Connection pool size: 50/100",
                    "service": "api-server"
                },
                {
                    "timestamp": "2024-01-15T14:45:00Z",
                    "level": "warning",
                    "message": "Connection pool utilization at 85%",
                    "service": "api-server"
                },
                {
                    "timestamp": "2024-01-15T14:55:00Z",
                    "level": "error",
                    "message": "Failed to acquire database connection",
                    "service": "api-server"
                }
            ],
            "metrics": [
                {
                    "metric_name": "db.connection_pool.active",
                    "datapoints": [
                        ["2024-01-15T14:30:00Z", 50],
                        ["2024-01-15T14:45:00Z", 85],
                        ["2024-01-15T14:55:00Z", 100]
                    ]
                }
            ],
            "alerts": [
                {
                    "id": "alert-001",
                    "timestamp": "2024-01-15T14:50:00Z",
                    "name": "High DB Connection Usage",
                    "severity": "warning",
                    "message": "Database connection pool at 90%",
                    "source": "monitoring"
                },
                {
                    "id": "alert-002",
                    "timestamp": "2024-01-15T14:55:00Z",
                    "name": "Service Degradation",
                    "severity": "high",
                    "message": "API response time exceeded 5s threshold",
                    "source": "monitoring"
                }
            ],
            "traces": [
                {
                    "trace_id": "trace-001",
                    "service": "api-server",
                    "duration_ms": 5200,
                    "status": "error"
                }
            ],
            "metric_anomalies": [
                {
                    "timestamp": "2024-01-15T14:55:00Z",
                    "metric_name": "db.connection_pool.active",
                    "value": 100,
                    "z_score": 4.5,
                    "severity": "critical"
                }
            ],
            "slack_messages": [
                {
                    "timestamp": "2024-01-15T14:52:00Z",
                    "user": "oncall-engineer",
                    "channel": "#incidents",
                    "text": "Seeing DB connection errors in api-server"
                },
                {
                    "timestamp": "2024-01-15T14:58:00Z",
                    "user": "db-admin",
                    "channel": "#incidents",
                    "text": "Connection pool exhausted, increasing max connections"
                }
            ]
        }

    def test_analyzer_initialization(self):
        """Test analyzer initialization with provider."""
        self.assertEqual(self.analyzer.provider, self.provider)
        self.assertEqual(self.analyzer.provider.provider_name, "mock")

    def test_score_evidence_relevance(self):
        """Test evidence relevance scoring."""
        result = asyncio.run(
            self.analyzer.score_evidence_relevance(
                self.sample_evidence,
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)
        # Mock provider returns a response, should contain some analysis
        # The exact structure depends on mock response

    def test_summarize_logs(self):
        """Test log summarization."""
        result = asyncio.run(
            self.analyzer.summarize_logs(
                self.sample_evidence["logs"],
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)

    def test_explain_metric_anomalies(self):
        """Test metric anomaly explanation."""
        baselines = {
            "db.connection_pool.active": {
                "average": 60,
                "min": 40,
                "max": 80
            }
        }

        result = asyncio.run(
            self.analyzer.explain_metric_anomalies(
                self.sample_evidence["metric_anomalies"],
                baselines,
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)

    def test_correlate_alerts(self):
        """Test alert correlation."""
        result = asyncio.run(
            self.analyzer.correlate_alerts(
                self.sample_evidence["alerts"],
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)

    def test_summarize_communications(self):
        """Test communication summarization."""
        result = asyncio.run(
            self.analyzer.summarize_communications(
                self.sample_evidence["slack_messages"],
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)

    def test_enhance_evidence(self):
        """Test comprehensive evidence enhancement."""
        result = asyncio.run(
            self.analyzer.enhance_evidence(
                self.sample_evidence,
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))
        self.assertIn("relevance_analysis", result)
        self.assertIn("log_analysis", result)
        self.assertIn("anomaly_analysis", result)
        self.assertIn("alert_analysis", result)
        self.assertIn("communication_analysis", result)
        self.assertEqual(result.get("llm_provider"), "mock")

    def test_format_evidence_for_scoring(self):
        """Test evidence formatting for scoring prompt."""
        formatted = self.analyzer._format_evidence_for_scoring(self.sample_evidence)

        self.assertIsInstance(formatted, str)
        # Check section headers
        self.assertIn("=== LOGS ===", formatted)
        self.assertIn("=== ALERTS ===", formatted)
        self.assertIn("=== ANOMALIES ===", formatted)
        self.assertIn("=== COMMUNICATIONS ===", formatted)

    def test_format_evidence_with_limit(self):
        """Test evidence formatting respects limits."""
        # Create many logs
        many_logs = self.sample_evidence["logs"] * 20  # 60 logs
        evidence = {"logs": many_logs, "metrics": [], "alerts": [], "traces": []}

        formatted = self.analyzer._format_evidence_for_scoring(evidence, max_items_per_type=5)

        # Should be limited
        log_count = formatted.count("LOG-")
        self.assertEqual(log_count, 5)

    def test_format_logs(self):
        """Test log formatting."""
        formatted = self.analyzer._format_logs(self.sample_evidence["logs"])

        self.assertIsInstance(formatted, str)
        self.assertIn("INFO", formatted.upper())
        self.assertIn("api-server", formatted)

    def test_format_logs_with_limit(self):
        """Test log formatting respects max_logs limit."""
        many_logs = self.sample_evidence["logs"] * 50  # 150 logs

        formatted = self.analyzer._format_logs(many_logs, max_logs=10)

        self.assertIn("... and", formatted)
        self.assertIn("more log entries", formatted)

    def test_format_alerts(self):
        """Test alert formatting."""
        formatted = self.analyzer._format_alerts(self.sample_evidence["alerts"])

        self.assertIsInstance(formatted, str)
        self.assertIn("alert-001", formatted)
        self.assertIn("High DB Connection Usage", formatted)

    def test_format_communications(self):
        """Test communication formatting."""
        formatted = self.analyzer._format_communications(self.sample_evidence["slack_messages"])

        self.assertIsInstance(formatted, str)
        self.assertIn("oncall-engineer", formatted)
        self.assertIn("#incidents", formatted)

    def test_extract_baselines_from_datapoints(self):
        """Test baseline extraction from metrics with datapoints."""
        baselines = self.analyzer._extract_baselines(self.sample_evidence["metrics"])

        self.assertIn("db.connection_pool.active", baselines)
        self.assertIn("average", baselines["db.connection_pool.active"])
        self.assertIn("min", baselines["db.connection_pool.active"])
        self.assertIn("max", baselines["db.connection_pool.active"])

    def test_extract_baselines_from_simple_values(self):
        """Test baseline extraction from metrics with simple values."""
        metrics = [
            {"metric_name": "cpu.usage", "value": 50},
            {"metric_name": "memory.usage", "value": 70}
        ]

        baselines = self.analyzer._extract_baselines(metrics)

        self.assertIn("cpu.usage", baselines)
        self.assertEqual(baselines["cpu.usage"]["typical_value"], 50)

    def test_get_stats(self):
        """Test analyzer statistics."""
        stats = self.analyzer.get_stats()

        self.assertEqual(stats["analyzer"], "evidence")
        self.assertEqual(stats["provider"], "mock")
        self.assertTrue(stats["available"])


class TestEvidenceCollectorAgentWithLLM(unittest.TestCase):
    """Tests for EvidenceCollectorAgent with LLM provider integration."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures - import agent module once."""
        cls.EvidenceCollectorAgent = None
        try:
            from agents.evidence_collector import EvidenceCollectorAgent
            cls.EvidenceCollectorAgent = EvidenceCollectorAgent
        except ImportError:
            pass  # Tests will be skipped if import fails

    def setUp(self):
        """Set up test fixtures."""
        if self.EvidenceCollectorAgent is None:
            self.skipTest("Could not import EvidenceCollectorAgent")

        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

        # Mock data source
        self.mock_data_source = MagicMock()
        self.mock_data_source.get_logs = AsyncMock(return_value=[
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "level": "info",
                "message": "Service started",
                "service": "api-server"
            }
        ])
        self.mock_data_source.get_metrics = AsyncMock(return_value=[
            {"metric_name": "cpu.usage", "value": 50}
        ])
        self.mock_data_source.get_alerts = AsyncMock(return_value=[
            {
                "timestamp": "2024-01-15T14:45:00Z",
                "name": "High CPU",
                "severity": "warning"
            }
        ])
        self.mock_data_source.get_traces = AsyncMock(return_value=[])

    def test_agent_initialization_without_llm(self):
        """Test agent initialization without LLM provider."""
        agent = self.EvidenceCollectorAgent(
            name="TestEvidenceCollector",
            correlation_id="test-123",
            data_source=self.mock_data_source
        )

        self.assertIsNone(agent.llm_provider)
        self.assertFalse(agent.has_llm())
        self.assertIsNone(agent.evidence_analyzer)

    def test_agent_initialization_with_llm(self):
        """Test agent initialization with LLM provider."""
        agent = self.EvidenceCollectorAgent(
            name="TestEvidenceCollector",
            correlation_id="test-123",
            data_source=self.mock_data_source,
            llm_provider=self.provider
        )

        self.assertIsNotNone(agent.llm_provider)
        self.assertTrue(agent.has_llm())
        self.assertIsNotNone(agent.evidence_analyzer)

    def test_collect_evidence_without_llm(self):
        """Test evidence collection without LLM enhancement."""
        agent = self.EvidenceCollectorAgent(
            name="TestEvidenceCollector",
            correlation_id="test-123",
            data_source=self.mock_data_source
        )

        incident_data = {
            "incident_id": "INC-001",
            "start_time": "2024-01-15T14:00:00Z",
            "end_time": "2024-01-15T16:00:00Z",
            "affected_services": ["api-server"]
        }

        evidence = asyncio.run(agent._collect_evidence(incident_data))

        self.assertIsInstance(evidence, dict)
        self.assertIn("logs", evidence)
        self.assertIn("alerts", evidence)
        self.assertFalse(evidence.get("enhanced", False))

    def test_collect_evidence_with_llm(self):
        """Test evidence collection with LLM enhancement."""
        agent = self.EvidenceCollectorAgent(
            name="TestEvidenceCollector",
            correlation_id="test-123",
            data_source=self.mock_data_source,
            llm_provider=self.provider
        )

        incident_data = {
            "incident_id": "INC-001",
            "title": "Database issues",
            "start_time": "2024-01-15T14:00:00Z",
            "end_time": "2024-01-15T16:00:00Z",
            "affected_services": ["api-server"]
        }

        evidence = asyncio.run(agent._collect_evidence(incident_data))

        self.assertIsInstance(evidence, dict)
        self.assertTrue(evidence.get("enhanced", False))
        self.assertIn("enhanced_analysis", evidence)
        self.assertEqual(evidence.get("llm_provider"), "mock")


class TestEvidenceAnalyzerErrorHandling(unittest.TestCase):
    """Tests for EvidenceAnalyzer error handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = EvidenceAnalyzer(self.provider)

    def test_score_evidence_with_empty_evidence(self):
        """Test scoring with empty evidence."""
        result = asyncio.run(
            self.analyzer.score_evidence_relevance({}, {"incident_id": "INC-001"})
        )

        self.assertIsInstance(result, dict)

    def test_summarize_logs_with_empty_logs(self):
        """Test log summarization with empty log list."""
        result = asyncio.run(
            self.analyzer.summarize_logs([], {"incident_id": "INC-001"})
        )

        self.assertIsInstance(result, dict)

    def test_explain_anomalies_with_empty_anomalies(self):
        """Test anomaly explanation with empty anomaly list."""
        result = asyncio.run(
            self.analyzer.explain_metric_anomalies([], {}, {"incident_id": "INC-001"})
        )

        self.assertIsInstance(result, dict)

    def test_correlate_alerts_with_empty_alerts(self):
        """Test alert correlation with empty alert list."""
        result = asyncio.run(
            self.analyzer.correlate_alerts([], {"incident_id": "INC-001"})
        )

        self.assertIsInstance(result, dict)

    def test_enhance_evidence_with_minimal_data(self):
        """Test evidence enhancement with minimal data."""
        result = asyncio.run(
            self.analyzer.enhance_evidence(
                {"logs": [], "metrics": [], "alerts": [], "traces": []},
                {"incident_id": "INC-001"}
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))

    def test_extract_baselines_with_empty_metrics(self):
        """Test baseline extraction with empty metrics."""
        baselines = self.analyzer._extract_baselines([])

        self.assertIsInstance(baselines, dict)
        self.assertEqual(len(baselines), 0)

    def test_extract_baselines_with_invalid_datapoints(self):
        """Test baseline extraction handles invalid datapoints gracefully."""
        metrics = [
            {"metric_name": "test.metric", "datapoints": "invalid"},
            {"metric_name": "test.metric2", "datapoints": []},
            {"name": "test.metric3"}  # Missing metric_name
        ]

        baselines = self.analyzer._extract_baselines(metrics)

        # Should not crash, may have empty or partial results
        self.assertIsInstance(baselines, dict)


class TestEvidenceIntegration(unittest.TestCase):
    """Integration tests for evidence analysis flow."""

    def test_full_evidence_analysis_flow(self):
        """Test complete evidence analysis with mock provider."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)
        analyzer = EvidenceAnalyzer(provider)

        incident = {
            "incident_id": "INC-001",
            "title": "Payment service outage",
            "severity": "critical",
            "start_time": "2024-01-15T10:00:00Z",
            "end_time": "2024-01-15T12:00:00Z",
            "affected_services": ["payment-service", "api-gateway"]
        }

        evidence = {
            "logs": [
                {
                    "timestamp": "2024-01-15T10:00:00Z",
                    "level": "info",
                    "message": "Deployment started",
                    "service": "payment-service"
                },
                {
                    "timestamp": "2024-01-15T10:15:00Z",
                    "level": "error",
                    "message": "Connection refused to payment provider",
                    "service": "payment-service"
                },
                {
                    "timestamp": "2024-01-15T10:30:00Z",
                    "level": "error",
                    "message": "Circuit breaker opened",
                    "service": "api-gateway"
                },
                {
                    "timestamp": "2024-01-15T11:30:00Z",
                    "level": "info",
                    "message": "Rollback completed",
                    "service": "payment-service"
                }
            ],
            "alerts": [
                {
                    "id": "alert-001",
                    "timestamp": "2024-01-15T10:16:00Z",
                    "name": "Payment Service Error Rate",
                    "severity": "critical",
                    "message": "Error rate exceeded 50%",
                    "source": "monitoring"
                },
                {
                    "id": "alert-002",
                    "timestamp": "2024-01-15T10:20:00Z",
                    "name": "API Gateway Degradation",
                    "severity": "high",
                    "message": "Response time exceeded SLA",
                    "source": "monitoring"
                }
            ],
            "metrics": [
                {
                    "metric_name": "payment.success_rate",
                    "datapoints": [
                        ["2024-01-15T09:55:00Z", 99.9],
                        ["2024-01-15T10:15:00Z", 45.2],
                        ["2024-01-15T10:30:00Z", 0.0]
                    ]
                }
            ],
            "metric_anomalies": [
                {
                    "timestamp": "2024-01-15T10:15:00Z",
                    "metric_name": "payment.success_rate",
                    "value": 45.2,
                    "z_score": 8.5,
                    "severity": "critical"
                }
            ],
            "slack_messages": [
                {
                    "timestamp": "2024-01-15T10:17:00Z",
                    "user": "oncall",
                    "channel": "#incidents",
                    "text": "Payment failures spiking, investigating"
                },
                {
                    "timestamp": "2024-01-15T10:25:00Z",
                    "user": "payments-lead",
                    "channel": "#incidents",
                    "text": "Looks like the deployment broke the provider connection"
                },
                {
                    "timestamp": "2024-01-15T10:30:00Z",
                    "user": "oncall",
                    "channel": "#incidents",
                    "text": "Initiating rollback"
                }
            ],
            "traces": []
        }

        # Run full enhancement
        result = asyncio.run(analyzer.enhance_evidence(evidence, incident))

        # Verify result structure
        self.assertTrue(result.get("enhanced"))
        self.assertIn("relevance_analysis", result)
        self.assertIn("log_analysis", result)
        self.assertIn("anomaly_analysis", result)
        self.assertIn("alert_analysis", result)
        self.assertIn("communication_analysis", result)
        self.assertEqual(result.get("llm_provider"), "mock")
        self.assertEqual(result.get("llm_model"), "mock-model")

    def test_evidence_analysis_without_optional_data(self):
        """Test evidence analysis when optional data is missing."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)
        analyzer = EvidenceAnalyzer(provider)

        incident = {
            "incident_id": "INC-002",
            "title": "Simple error",
            "severity": "medium"
        }

        # Only logs, no communications or anomalies
        evidence = {
            "logs": [
                {
                    "timestamp": "2024-01-15T10:00:00Z",
                    "level": "error",
                    "message": "Error occurred",
                    "service": "service-a"
                }
            ],
            "alerts": [],
            "metrics": [],
            "traces": []
        }

        result = asyncio.run(analyzer.enhance_evidence(evidence, incident))

        # Should still succeed
        self.assertTrue(result.get("enhanced"))
        # Communication analysis should have empty results since no messages
        self.assertEqual(
            result.get("communication_analysis", {}).get("summary", {}),
            {}
        )


class TestEvidenceFormattingEdgeCases(unittest.TestCase):
    """Tests for edge cases in evidence formatting."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = EvidenceAnalyzer(self.provider)

    def test_format_logs_truncates_long_messages(self):
        """Test that long log messages are truncated."""
        logs = [
            {
                "timestamp": "2024-01-15T10:00:00Z",
                "level": "error",
                "message": "A" * 500,  # Very long message
                "service": "test"
            }
        ]

        formatted = self.analyzer._format_logs(logs)

        # Each line should be truncated to 300 chars
        lines = formatted.split("\n")
        for line in lines:
            self.assertLessEqual(len(line), 300)

    def test_format_communications_truncates_long_messages(self):
        """Test that long communication messages are truncated."""
        comms = [
            {
                "timestamp": "2024-01-15T10:00:00Z",
                "user": "user1",
                "channel": "#test",
                "text": "B" * 500  # Very long message
            }
        ]

        formatted = self.analyzer._format_communications(comms)

        # Each line should be truncated to 400 chars
        lines = formatted.split("\n")
        for line in lines:
            self.assertLessEqual(len(line), 400)

    def test_format_evidence_handles_missing_fields(self):
        """Test evidence formatting handles missing fields gracefully."""
        evidence = {
            "logs": [
                {"timestamp": "2024-01-15T10:00:00Z"}  # Missing most fields
            ],
            "metrics": [
                {"name": "test"}  # Using 'name' instead of 'metric_name'
            ],
            "alerts": [
                {"severity": "high"}  # Missing timestamp and name
            ],
            "traces": [],
            "slack_messages": [
                {"text": "hello"}  # Missing timestamp, user, channel
            ]
        }

        formatted = self.analyzer._format_evidence_for_scoring(evidence)

        # Should not crash
        self.assertIsInstance(formatted, str)

    def test_format_alerts_handles_various_id_fields(self):
        """Test alert formatting handles different ID field names."""
        alerts = [
            {"id": "alert-1", "name": "Alert 1"},
            {"alert_id": "alert-2", "alert_name": "Alert 2"},
            {"name": "Alert 3"}  # No ID field
        ]

        formatted = self.analyzer._format_alerts(alerts)

        self.assertIn("alert-1", formatted)
        self.assertIn("alert-2", formatted)
        self.assertIn("Alert 3", formatted)


if __name__ == "__main__":
    unittest.main()
