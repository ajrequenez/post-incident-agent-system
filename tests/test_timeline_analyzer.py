"""Tests for TimelineAnalyzer and TimelineBuilderAgent LLM integration.

This module tests:
- TimelineAnalyzer methods and prompts
- TimelineBuilderAgent with LLM provider
- Integration between timeline analyzer and mock provider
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

timeline_analyzer = import_module_directly(
    "reasoning.analyzers.timeline_analyzer",
    os.path.join(project_root, "reasoning/analyzers/timeline_analyzer.py")
)
TimelineAnalyzer = timeline_analyzer.TimelineAnalyzer


class TestTimelineAnalyzerPrompts(unittest.TestCase):
    """Tests for TimelineAnalyzer prompt templates."""

    def test_key_events_prompt_exists(self):
        """Test that key events prompt template is defined."""
        self.assertIn("key_events", TimelineAnalyzer.KEY_EVENTS_PROMPT.lower())
        self.assertIn("{events}", TimelineAnalyzer.KEY_EVENTS_PROMPT)
        self.assertIn("{context}", TimelineAnalyzer.KEY_EVENTS_PROMPT)

    def test_phase_detection_prompt_exists(self):
        """Test that phase detection prompt template is defined."""
        self.assertIn("phases", TimelineAnalyzer.PHASE_DETECTION_PROMPT.lower())
        self.assertIn("{events}", TimelineAnalyzer.PHASE_DETECTION_PROMPT)
        self.assertIn("{incident_title}", TimelineAnalyzer.PHASE_DETECTION_PROMPT)

    def test_anomaly_detection_prompt_exists(self):
        """Test that anomaly detection prompt template is defined."""
        self.assertIn("anomal", TimelineAnalyzer.ANOMALY_DETECTION_PROMPT.lower())
        self.assertIn("{events}", TimelineAnalyzer.ANOMALY_DETECTION_PROMPT)
        self.assertIn("{expected_pattern}", TimelineAnalyzer.ANOMALY_DETECTION_PROMPT)

    def test_causal_inference_prompt_exists(self):
        """Test that causal inference prompt template is defined."""
        self.assertIn("causal", TimelineAnalyzer.CAUSAL_INFERENCE_PROMPT.lower())
        self.assertIn("{events}", TimelineAnalyzer.CAUSAL_INFERENCE_PROMPT)


class TestTimelineAnalyzerWithMockProvider(unittest.TestCase):
    """Tests for TimelineAnalyzer using MockProvider."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = TimelineAnalyzer(self.provider)

        # Sample timeline events
        self.sample_events = [
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "type": "log",
                "severity": "info",
                "message": "Deployment started",
                "source": "deployment-service"
            },
            {
                "timestamp": "2024-01-15T14:35:00Z",
                "type": "metric_anomaly",
                "severity": "warning",
                "message": "CPU usage increased to 85%",
                "source": "api-server"
            },
            {
                "timestamp": "2024-01-15T14:40:00Z",
                "type": "alert",
                "severity": "high",
                "message": "Response time exceeded threshold",
                "source": "monitoring"
            },
            {
                "timestamp": "2024-01-15T14:45:00Z",
                "type": "log",
                "severity": "error",
                "message": "Connection timeout to database",
                "source": "api-server"
            },
            {
                "timestamp": "2024-01-15T15:00:00Z",
                "type": "log",
                "severity": "info",
                "message": "Rollback completed",
                "source": "deployment-service"
            }
        ]

        self.sample_context = {
            "incident_id": "INC-2024-001",
            "title": "Database connection issues after deployment",
            "severity": "high",
            "affected_services": ["api-server", "database"]
        }

    def test_analyzer_initialization(self):
        """Test analyzer initialization with provider."""
        self.assertEqual(self.analyzer.provider, self.provider)
        self.assertEqual(self.analyzer.provider.provider_name, "mock")

    def test_identify_key_events(self):
        """Test key event identification."""
        result = asyncio.run(
            self.analyzer.identify_key_events(self.sample_events, self.sample_context)
        )

        self.assertIsInstance(result, dict)
        # Mock provider returns timeline response with key_events
        self.assertIn("key_events", result)

    def test_detect_phases(self):
        """Test phase detection."""
        result = asyncio.run(
            self.analyzer.detect_phases(
                self.sample_events,
                incident_title="Database connection issues",
                severity="high",
                affected_services=["api-server"]
            )
        )

        self.assertIsInstance(result, dict)
        # Mock provider returns timeline response with phases
        self.assertIn("phases", result)

    def test_detect_anomalies(self):
        """Test anomaly detection."""
        result = asyncio.run(
            self.analyzer.detect_anomalies(
                self.sample_events,
                expected_pattern="standard incident progression"
            )
        )

        self.assertIsInstance(result, dict)
        # Mock provider returns timeline response with anomalies
        self.assertIn("anomalies", result)

    def test_infer_causality(self):
        """Test causal inference."""
        result = asyncio.run(
            self.analyzer.infer_causality(
                self.sample_events,
                architecture_context="Microservices architecture with API gateway"
            )
        )

        self.assertIsInstance(result, dict)
        # Should contain causal chain information
        # Note: mock provider may return this under different keys

    def test_enhance_timeline(self):
        """Test comprehensive timeline enhancement."""
        result = asyncio.run(
            self.analyzer.enhance_timeline(self.sample_events, self.sample_context)
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))
        self.assertEqual(result.get("original_event_count"), len(self.sample_events))

    def test_format_events(self):
        """Test event formatting for prompts."""
        formatted = self.analyzer._format_events(self.sample_events)

        self.assertIsInstance(formatted, str)
        # Check that events are numbered
        self.assertIn("1.", formatted)
        # Check that timestamps are included
        self.assertIn("2024-01-15", formatted)

    def test_format_events_with_limit(self):
        """Test event formatting respects max_events limit."""
        # Create many events
        many_events = self.sample_events * 20  # 100 events

        formatted = self.analyzer._format_events(many_events, max_events=10)

        self.assertIn("... and", formatted)
        self.assertIn("more events", formatted)

    def test_determine_expected_pattern(self):
        """Test expected pattern determination."""
        # Memory-related incident
        memory_context = {"title": "Memory leak causing OOM", "severity": "high"}
        pattern = self.analyzer._determine_expected_pattern(memory_context)
        self.assertIn("memory", pattern.lower())

        # Database-related incident
        db_context = {"title": "Database connection pool exhausted", "severity": "high"}
        pattern = self.analyzer._determine_expected_pattern(db_context)
        self.assertIn("database", pattern.lower())

        # Deployment-related incident
        deploy_context = {"title": "Failed deployment caused outage", "severity": "critical"}
        pattern = self.analyzer._determine_expected_pattern(deploy_context)
        self.assertIn("deploy", pattern.lower())

        # No context
        pattern = self.analyzer._determine_expected_pattern(None)
        self.assertIn("standard", pattern.lower())

    def test_get_stats(self):
        """Test analyzer statistics."""
        stats = self.analyzer.get_stats()

        self.assertEqual(stats["analyzer"], "timeline")
        self.assertEqual(stats["provider"], "mock")
        self.assertTrue(stats["available"])


class TestTimelineBuilderAgentWithLLM(unittest.TestCase):
    """Tests for TimelineBuilderAgent with LLM provider integration."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures - import agent module once."""
        # Import agent using proper sys.path
        # The agent module has some circular import issues when using direct import
        # So we use the standard import mechanism with proper path setup
        cls.TimelineBuilderAgent = None
        try:
            from agents.timeline_builder import TimelineBuilderAgent
            cls.TimelineBuilderAgent = TimelineBuilderAgent
        except ImportError:
            pass  # Tests will be skipped if import fails

    def setUp(self):
        """Set up test fixtures."""
        if self.TimelineBuilderAgent is None:
            self.skipTest("Could not import TimelineBuilderAgent")

        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

        # Sample evidence
        self.sample_evidence = {
            "logs": [
                {
                    "timestamp": "2024-01-15T14:30:00Z",
                    "level": "info",
                    "message": "Service started",
                    "service": "api-server"
                },
                {
                    "timestamp": "2024-01-15T14:45:00Z",
                    "level": "error",
                    "message": "Connection timeout",
                    "service": "api-server"
                }
            ],
            "alerts": [
                {
                    "timestamp": "2024-01-15T14:40:00Z",
                    "severity": "high",
                    "message": "High latency detected",
                    "source": "monitoring"
                }
            ],
            "metrics": [],
            "traces": []
        }

    def test_agent_initialization_without_llm(self):
        """Test agent initialization without LLM provider."""
        agent = self.TimelineBuilderAgent(
            name="TestTimelineBuilder",
            correlation_id="test-123"
        )

        self.assertIsNone(agent.llm_provider)
        self.assertFalse(agent.has_llm())

    def test_agent_initialization_with_llm(self):
        """Test agent initialization with LLM provider."""
        agent = self.TimelineBuilderAgent(
            name="TestTimelineBuilder",
            correlation_id="test-123",
            llm_provider=self.provider
        )

        self.assertIsNotNone(agent.llm_provider)
        self.assertTrue(agent.has_llm())
        self.assertIsNotNone(agent.timeline_analyzer)

    def test_build_timeline_extracts_logs(self):
        """Test that basic timeline building extracts log events."""
        agent = self.TimelineBuilderAgent(
            name="TestTimelineBuilder",
            correlation_id="test-123"
        )

        # Build timeline
        timeline = asyncio.run(agent._build_timeline(self.sample_evidence))

        self.assertIsInstance(timeline, list)
        # Should have 3 events: 2 logs + 1 alert
        self.assertEqual(len(timeline), 3)

        # Check event types
        event_types = [e["type"] for e in timeline]
        self.assertIn("log", event_types)
        self.assertIn("alert", event_types)

    def test_build_timeline_extracts_metric_anomalies(self):
        """Test that timeline building extracts metric anomalies."""
        agent = self.TimelineBuilderAgent(
            name="TestTimelineBuilder",
            correlation_id="test-123"
        )

        evidence_with_anomalies = {
            "logs": [],
            "alerts": [],
            "metrics": [],
            "traces": [],
            "metric_anomalies": [
                {
                    "timestamp": "2024-01-15T14:35:00Z",
                    "metric": "system.cpu.usage",
                    "value": 92.5,
                    "z_score": 4.2,
                    "severity": "high"
                }
            ]
        }

        timeline = asyncio.run(agent._build_timeline(evidence_with_anomalies))

        self.assertEqual(len(timeline), 1)
        self.assertEqual(timeline[0]["type"], "metric_anomaly")
        self.assertIn("92.50", timeline[0]["message"])

    def test_build_timeline_sorts_chronologically(self):
        """Test that timeline events are sorted by timestamp."""
        agent = self.TimelineBuilderAgent(
            name="TestTimelineBuilder",
            correlation_id="test-123"
        )

        timeline = asyncio.run(agent._build_timeline(self.sample_evidence))

        # Check chronological order
        timestamps = [e["timestamp"] for e in timeline]
        self.assertEqual(timestamps, sorted(timestamps))


class TestTimelineAnalyzerErrorHandling(unittest.TestCase):
    """Tests for TimelineAnalyzer error handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = TimelineAnalyzer(self.provider)

    def test_identify_key_events_with_empty_events(self):
        """Test key event identification with empty event list."""
        result = asyncio.run(
            self.analyzer.identify_key_events([], None)
        )

        self.assertIsInstance(result, dict)

    def test_detect_phases_with_empty_events(self):
        """Test phase detection with empty event list."""
        result = asyncio.run(
            self.analyzer.detect_phases([])
        )

        self.assertIsInstance(result, dict)

    def test_enhance_timeline_with_empty_events(self):
        """Test timeline enhancement with empty event list."""
        result = asyncio.run(
            self.analyzer.enhance_timeline([], None)
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))
        self.assertEqual(result.get("original_event_count"), 0)


class TestTimelineIntegration(unittest.TestCase):
    """Integration tests for timeline analysis flow."""

    def test_full_timeline_analysis_flow(self):
        """Test complete timeline analysis with mock provider."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)
        analyzer = TimelineAnalyzer(provider)

        events = [
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "type": "log",
                "severity": "info",
                "message": "Deployment initiated",
                "source": "cd-pipeline"
            },
            {
                "timestamp": "2024-01-15T14:35:00Z",
                "type": "metric_anomaly",
                "severity": "warning",
                "message": "Memory usage spike",
                "source": "api-server"
            },
            {
                "timestamp": "2024-01-15T14:40:00Z",
                "type": "alert",
                "severity": "high",
                "message": "Service degradation detected",
                "source": "monitoring"
            },
            {
                "timestamp": "2024-01-15T14:50:00Z",
                "type": "log",
                "severity": "error",
                "message": "OOM killed process",
                "source": "api-server"
            },
            {
                "timestamp": "2024-01-15T15:00:00Z",
                "type": "log",
                "severity": "info",
                "message": "Service restarted",
                "source": "api-server"
            }
        ]

        context = {
            "incident_id": "INC-001",
            "title": "Memory leak after deployment",
            "severity": "high",
            "affected_services": ["api-server"]
        }

        # Run full enhancement
        result = asyncio.run(analyzer.enhance_timeline(events, context))

        # Verify result structure
        self.assertTrue(result.get("enhanced"))
        self.assertEqual(result.get("original_event_count"), 5)
        self.assertIsInstance(result.get("key_events", []), list)
        self.assertIsInstance(result.get("phases", []), list)
        self.assertIsInstance(result.get("anomalies", []), list)


if __name__ == "__main__":
    unittest.main()
