"""Tests for DocumentationAnalyzer and DocumentationGeneratorAgent LLM integration.

This module tests:
- DocumentationAnalyzer methods and prompts
- DocumentationGeneratorAgent with LLM provider
- Integration between documentation analyzer and mock provider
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

documentation_analyzer = import_module_directly(
    "reasoning.analyzers.documentation_analyzer",
    os.path.join(project_root, "reasoning/analyzers/documentation_analyzer.py")
)
DocumentationAnalyzer = documentation_analyzer.DocumentationAnalyzer


class TestDocumentationAnalyzerPrompts(unittest.TestCase):
    """Tests for DocumentationAnalyzer prompt templates."""

    def test_executive_summary_prompt_exists(self):
        """Test that executive summary prompt template is defined."""
        self.assertIn("executive", DocumentationAnalyzer.EXECUTIVE_SUMMARY_PROMPT.lower())
        self.assertIn("{incident_data}", DocumentationAnalyzer.EXECUTIVE_SUMMARY_PROMPT)
        self.assertIn("{analysis}", DocumentationAnalyzer.EXECUTIVE_SUMMARY_PROMPT)
        self.assertIn("{timeline_summary}", DocumentationAnalyzer.EXECUTIVE_SUMMARY_PROMPT)

    def test_technical_summary_prompt_exists(self):
        """Test that technical summary prompt template is defined."""
        self.assertIn("technical", DocumentationAnalyzer.TECHNICAL_SUMMARY_PROMPT.lower())
        self.assertIn("{incident_data}", DocumentationAnalyzer.TECHNICAL_SUMMARY_PROMPT)
        self.assertIn("{evidence_summary}", DocumentationAnalyzer.TECHNICAL_SUMMARY_PROMPT)
        self.assertIn("{analysis}", DocumentationAnalyzer.TECHNICAL_SUMMARY_PROMPT)

    def test_impact_assessment_prompt_exists(self):
        """Test that impact assessment prompt template is defined."""
        self.assertIn("impact", DocumentationAnalyzer.IMPACT_ASSESSMENT_PROMPT.lower())
        self.assertIn("{incident_data}", DocumentationAnalyzer.IMPACT_ASSESSMENT_PROMPT)
        self.assertIn("{evidence_summary}", DocumentationAnalyzer.IMPACT_ASSESSMENT_PROMPT)

    def test_lessons_learned_prompt_exists(self):
        """Test that lessons learned prompt template is defined."""
        self.assertIn("lessons", DocumentationAnalyzer.LESSONS_LEARNED_PROMPT.lower())
        self.assertIn("{incident_data}", DocumentationAnalyzer.LESSONS_LEARNED_PROMPT)
        self.assertIn("{similar_incidents}", DocumentationAnalyzer.LESSONS_LEARNED_PROMPT)

    def test_action_items_prompt_exists(self):
        """Test that action items prompt template is defined."""
        self.assertIn("action", DocumentationAnalyzer.ACTION_ITEMS_PROMPT.lower())
        self.assertIn("{incident_data}", DocumentationAnalyzer.ACTION_ITEMS_PROMPT)
        self.assertIn("{analysis}", DocumentationAnalyzer.ACTION_ITEMS_PROMPT)


class TestDocumentationAnalyzerWithMockProvider(unittest.TestCase):
    """Tests for DocumentationAnalyzer using MockProvider."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = DocumentationAnalyzer(self.provider)

        # Sample incident data
        self.sample_incident = {
            "incident_id": "INC-2024-001",
            "title": "Database Connection Pool Exhaustion",
            "severity": "high",
            "status": "resolved",
            "start_time": "2024-01-15T14:30:00Z",
            "end_time": "2024-01-15T16:45:00Z",
            "affected_services": ["api-server", "database", "user-service"]
        }

        # Sample evidence summary
        self.sample_evidence = {
            "logs_collected": 150,
            "metrics_collected": 45,
            "alerts_collected": 8,
            "traces_collected": 25,
            "slack_messages_collected": 12,
            "anomalies_detected": 5
        }

        # Sample analysis
        self.sample_analysis = {
            "root_causes": [
                {
                    "description": "Connection leak in recent deployment",
                    "component": "api-server",
                    "confidence": 0.85
                }
            ],
            "contributing_factors": [
                {
                    "factor": "High traffic during peak hours",
                    "component": "load-balancer"
                }
            ],
            "failure_pattern": "cascade"
        }

        # Sample timeline
        self.sample_timeline = [
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "type": "alert",
                "severity": "warning",
                "message": "Database connection pool at 80%",
                "source": "monitoring"
            },
            {
                "timestamp": "2024-01-15T14:45:00Z",
                "type": "alert",
                "severity": "critical",
                "message": "Database connection pool exhausted",
                "source": "monitoring"
            },
            {
                "timestamp": "2024-01-15T15:00:00Z",
                "type": "response",
                "severity": "info",
                "message": "On-call engineer engaged",
                "source": "pagerduty"
            },
            {
                "timestamp": "2024-01-15T16:45:00Z",
                "type": "resolution",
                "severity": "info",
                "message": "Service restored after connection leak fix",
                "source": "deployment"
            }
        ]

        # Sample learning insights
        self.sample_learning_insights = {
            "similar_incidents": [
                {
                    "incident_id": "INC-2023-089",
                    "score": 0.85,
                    "data": {
                        "title": "Database connection pool saturation",
                        "severity": "high",
                        "resolution": "Increased pool size and fixed connection leak"
                    }
                }
            ],
            "detected_patterns": [
                {
                    "type": "recurring_root_cause",
                    "pattern": "Connection pool exhaustion",
                    "occurrences": 4,
                    "severity": "high"
                }
            ],
            "preventive_measures": [
                {
                    "priority": "high",
                    "measure": "Implement connection pool monitoring",
                    "category": "monitoring"
                }
            ]
        }

    def test_analyzer_initialization(self):
        """Test analyzer initialization with provider."""
        self.assertEqual(self.analyzer.provider, self.provider)
        self.assertEqual(self.analyzer.provider.provider_name, "mock")

    def test_generate_executive_summary(self):
        """Test executive summary generation."""
        result = asyncio.run(
            self.analyzer.generate_executive_summary(
                self.sample_incident,
                self.sample_analysis,
                "Timeline spans 2 hours with 4 key events",
                self.sample_learning_insights
            )
        )

        # Result should be a dict (may be empty or have error if mock returns different format)
        self.assertIsInstance(result, dict)

    def test_generate_technical_summary(self):
        """Test technical summary generation."""
        result = asyncio.run(
            self.analyzer.generate_technical_summary(
                self.sample_incident,
                self.sample_evidence,
                self.sample_analysis,
                self.sample_timeline
            )
        )

        self.assertIsInstance(result, dict)

    def test_assess_impact(self):
        """Test impact assessment."""
        result = asyncio.run(
            self.analyzer.assess_impact(
                self.sample_incident,
                self.sample_evidence,
                self.sample_analysis
            )
        )

        self.assertIsInstance(result, dict)

    def test_synthesize_lessons_learned(self):
        """Test lessons learned synthesis."""
        result = asyncio.run(
            self.analyzer.synthesize_lessons_learned(
                self.sample_incident,
                self.sample_analysis,
                self.sample_learning_insights["similar_incidents"],
                self.sample_learning_insights["detected_patterns"],
                self.sample_learning_insights["preventive_measures"]
            )
        )

        self.assertIsInstance(result, dict)

    def test_generate_action_items(self):
        """Test action items generation."""
        result = asyncio.run(
            self.analyzer.generate_action_items(
                self.sample_incident,
                self.sample_analysis,
                self.sample_learning_insights
            )
        )

        self.assertIsInstance(result, dict)

    def test_enhance_documentation(self):
        """Test comprehensive documentation enhancement."""
        result = asyncio.run(
            self.analyzer.enhance_documentation(
                incident_data=self.sample_incident,
                evidence_summary=self.sample_evidence,
                timeline=self.sample_timeline,
                analysis=self.sample_analysis,
                learning_insights=self.sample_learning_insights
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))
        self.assertEqual(result.get("llm_provider"), "mock")

    def test_format_timeline_events(self):
        """Test timeline events formatting for prompts."""
        formatted = self.analyzer._format_timeline_events(self.sample_timeline)

        self.assertIsInstance(formatted, str)
        self.assertIn("Database connection pool", formatted)
        self.assertIn("monitoring", formatted)

    def test_format_timeline_events_limit(self):
        """Test timeline events formatting with limit."""
        # Create 50 events
        many_events = [
            {
                "timestamp": f"2024-01-15T14:{i:02d}:00Z",
                "type": "log",
                "message": f"Event {i}",
                "severity": "info"
            }
            for i in range(50)
        ]

        formatted = self.analyzer._format_timeline_events(many_events, max_events=10)

        # Should mention remaining events
        self.assertIn("40 more events", formatted)

    def test_format_similar_incidents(self):
        """Test similar incidents formatting."""
        formatted = self.analyzer._format_similar_incidents(
            self.sample_learning_insights["similar_incidents"]
        )

        self.assertIsInstance(formatted, str)
        # Check for data from the similar incident
        self.assertIn("Database connection pool saturation", formatted)
        self.assertIn("0.85", formatted)

    def test_format_similar_incidents_empty(self):
        """Test formatting with no similar incidents."""
        formatted = self.analyzer._format_similar_incidents([])

        self.assertIn("No similar historical incidents", formatted)

    def test_create_timeline_summary(self):
        """Test timeline summary creation."""
        summary = self.analyzer._create_timeline_summary(
            self.sample_timeline,
            self.sample_incident
        )

        self.assertIsInstance(summary, str)
        self.assertIn("Total events: 4", summary)
        self.assertIn("2024-01-15T14:30:00Z", summary)

    def test_create_timeline_summary_empty(self):
        """Test timeline summary with empty timeline."""
        summary = self.analyzer._create_timeline_summary([], self.sample_incident)

        self.assertIn("No timeline events", summary)

    def test_get_stats(self):
        """Test analyzer statistics."""
        stats = self.analyzer.get_stats()

        self.assertEqual(stats["analyzer"], "documentation")
        self.assertEqual(stats["provider"], "mock")
        self.assertTrue(stats["available"])


class TestDocumentationGeneratorAgentWithLLM(unittest.TestCase):
    """Tests for DocumentationGeneratorAgent with LLM provider integration."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures - import agent module once."""
        cls.DocumentationGeneratorAgent = None
        try:
            from agents.documentation_generator import DocumentationGeneratorAgent
            cls.DocumentationGeneratorAgent = DocumentationGeneratorAgent
        except ImportError:
            pass  # Tests will be skipped if import fails

    def setUp(self):
        """Set up test fixtures."""
        if self.DocumentationGeneratorAgent is None:
            self.skipTest("Could not import DocumentationGeneratorAgent")

        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

    def test_agent_initialization_without_llm(self):
        """Test agent initialization without LLM provider."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        self.assertIsNone(agent.llm_provider)
        self.assertFalse(agent.has_llm())
        self.assertIsNone(agent.documentation_analyzer)

    def test_agent_initialization_with_llm(self):
        """Test agent initialization with LLM provider."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123",
            llm_provider=self.provider
        )

        self.assertIsNotNone(agent.llm_provider)
        self.assertTrue(agent.has_llm())
        self.assertIsNotNone(agent.documentation_analyzer)

    def test_generate_action_items_basic(self):
        """Test basic action item generation without LLM."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        analysis = {
            "root_causes": [
                {
                    "description": "Connection leak in API server",
                    "component": "api-server"
                }
            ],
            "contributing_factors": [
                {
                    "factor": "Insufficient monitoring",
                    "component": "monitoring"
                }
            ],
            "failure_pattern": "cascade"
        }

        action_items = agent._generate_action_items(analysis)

        self.assertIsInstance(action_items, list)
        self.assertGreater(len(action_items), 0)

        # Should include items for root causes and contributing factors
        high_priority = [a for a in action_items if a.get("priority") == "high"]
        self.assertGreater(len(high_priority), 0)

    def test_generate_recommendations_cascade(self):
        """Test recommendations for cascade failure pattern."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        analysis = {"failure_pattern": "cascade"}
        learning_insights = {}

        recommendations = agent._generate_recommendations(analysis, learning_insights)

        # Should include circuit breaker recommendation
        circuit_breaker_found = any("circuit" in r.lower() for r in recommendations)
        self.assertTrue(circuit_breaker_found)

    def test_generate_recommendations_with_learning(self):
        """Test recommendations including learning insights."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        analysis = {"failure_pattern": "performance_degradation"}
        learning_insights = {
            "preventive_measures": [
                {"priority": "high", "measure": "Add connection pool monitoring"},
                {"priority": "low", "measure": "Update documentation"}
            ]
        }

        recommendations = agent._generate_recommendations(analysis, learning_insights)

        # Should include high-priority pattern-based recommendation
        pattern_based = [r for r in recommendations if "Pattern-Based" in r]
        self.assertEqual(len(pattern_based), 1)
        self.assertIn("connection pool monitoring", pattern_based[0].lower())

    def test_merge_action_items(self):
        """Test merging basic and enhanced action items."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        basic = [
            {"id": "ACTION-1", "priority": "high", "title": "Fix root cause"},
            {"id": "ACTION-2", "priority": "medium", "title": "Update monitoring"}
        ]

        enhanced = [
            {"id": "ACTION-E1", "priority": "critical", "title": "Implement circuit breaker", "description": "Details"},
            {"id": "ACTION-E2", "priority": "high", "title": "Add health checks", "description": "Details"}
        ]

        quick_wins = [
            {"action": "Enable connection pool alerts", "impact": "High", "effort": "minimal"}
        ]

        merged = agent._merge_action_items(basic, enhanced, quick_wins)

        self.assertIsInstance(merged, list)
        # Critical items should come first
        self.assertEqual(merged[0]["priority"], "critical")
        # Quick wins should have high priority
        quick_win_items = [m for m in merged if m.get("source") == "llm_quick_win"]
        self.assertEqual(len(quick_win_items), 1)

    def test_format_learning_insights(self):
        """Test formatting learning insights."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        learning_insights = {
            "similar_incidents": [
                {
                    "incident_id": "INC-001",
                    "score": 0.85,
                    "data": {
                        "title": "Similar incident",
                        "severity": "high"
                    },
                    "stored_at": "2024-01-01"
                }
            ],
            "detected_patterns": [
                {
                    "type": "recurring_root_cause",
                    "pattern": "Connection issues",
                    "occurrences": 3,
                    "severity": "high",
                    "message": "Pattern detected"
                }
            ],
            "preventive_measures": [
                {
                    "priority": "high",
                    "category": "monitoring",
                    "measure": "Add monitoring",
                    "reasoning": "Prevent recurrence",
                    "based_on": "pattern"
                }
            ],
            "pattern_stats": {"total_incidents": 10}
        }

        formatted = agent._format_learning_insights(learning_insights)

        self.assertIsInstance(formatted, dict)
        self.assertEqual(len(formatted["similar_incidents"]), 1)
        self.assertEqual(len(formatted["detected_patterns"]), 1)
        self.assertEqual(len(formatted["preventive_measures"]), 1)

    def test_format_learning_insights_empty(self):
        """Test formatting empty learning insights."""
        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123"
        )

        formatted = agent._format_learning_insights({})

        self.assertEqual(formatted["similar_incidents"], [])
        self.assertEqual(formatted["detected_patterns"], [])
        self.assertEqual(formatted["preventive_measures"], [])


class TestDocumentationAnalyzerErrorHandling(unittest.TestCase):
    """Tests for DocumentationAnalyzer error handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = DocumentationAnalyzer(self.provider)

    def test_generate_executive_summary_with_empty_data(self):
        """Test executive summary with empty data."""
        result = asyncio.run(
            self.analyzer.generate_executive_summary({}, {}, "", {})
        )

        self.assertIsInstance(result, dict)

    def test_generate_technical_summary_with_empty_data(self):
        """Test technical summary with empty data."""
        result = asyncio.run(
            self.analyzer.generate_technical_summary({}, {}, {}, [])
        )

        self.assertIsInstance(result, dict)

    def test_enhance_documentation_with_minimal_data(self):
        """Test documentation enhancement with minimal data."""
        result = asyncio.run(
            self.analyzer.enhance_documentation(
                incident_data={},
                evidence_summary={},
                timeline=[],
                analysis={},
                learning_insights={}
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))


class TestDocumentationIntegration(unittest.TestCase):
    """Integration tests for documentation generation flow."""

    def test_full_documentation_analysis_flow(self):
        """Test complete documentation generation with mock provider."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)
        analyzer = DocumentationAnalyzer(provider)

        incident_data = {
            "incident_id": "INC-001",
            "title": "API Gateway Timeout",
            "severity": "high",
            "status": "resolved",
            "start_time": "2024-01-15T14:30:00Z",
            "end_time": "2024-01-15T16:30:00Z",
            "affected_services": ["api-gateway", "auth-service"]
        }

        evidence_summary = {
            "logs_collected": 100,
            "metrics_collected": 50,
            "alerts_collected": 5,
            "traces_collected": 20,
            "anomalies_detected": 3
        }

        timeline = [
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "type": "alert",
                "severity": "critical",
                "message": "API gateway timeout"
            },
            {
                "timestamp": "2024-01-15T16:30:00Z",
                "type": "resolution",
                "severity": "info",
                "message": "Service restored"
            }
        ]

        analysis = {
            "root_causes": [{"description": "Connection timeout"}],
            "failure_pattern": "cascade"
        }

        learning_insights = {
            "similar_incidents": [],
            "detected_patterns": [],
            "preventive_measures": []
        }

        # Run full enhancement
        result = asyncio.run(analyzer.enhance_documentation(
            incident_data=incident_data,
            evidence_summary=evidence_summary,
            timeline=timeline,
            analysis=analysis,
            learning_insights=learning_insights
        ))

        # Verify result structure
        self.assertTrue(result.get("enhanced"))
        self.assertEqual(result.get("llm_provider"), "mock")
        self.assertIn("executive_summary", result)
        self.assertIn("technical_summary", result)
        self.assertIn("impact_assessment", result)
        self.assertIn("lessons_learned", result)


class TestDocumentationGeneratorIntegration(unittest.TestCase):
    """Integration tests for DocumentationGeneratorAgent with LLM."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures."""
        cls.DocumentationGeneratorAgent = None
        try:
            from agents.documentation_generator import DocumentationGeneratorAgent
            cls.DocumentationGeneratorAgent = DocumentationGeneratorAgent
        except ImportError:
            pass

    def test_report_generation_with_llm(self):
        """Test report generation with LLM enhancement."""
        if self.DocumentationGeneratorAgent is None:
            self.skipTest("Could not import DocumentationGeneratorAgent")

        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)

        agent = self.DocumentationGeneratorAgent(
            name="TestDocGen",
            correlation_id="test-123",
            llm_provider=provider
        )

        incident_data = {
            "incident_id": "INC-001",
            "title": "Test Incident",
            "severity": "high",
            "status": "resolved",
            "start_time": "2024-01-15T14:30:00Z",
            "end_time": "2024-01-15T16:30:00Z",
            "affected_services": ["service-a"]
        }

        evidence = {
            "logs": [{"message": "Error"}],
            "metrics": [],
            "alerts": [],
            "traces": []
        }

        timeline = [
            {
                "timestamp": "2024-01-15T14:30:00Z",
                "type": "alert",
                "message": "Service down"
            }
        ]

        analysis = {
            "root_causes": [{"description": "Bug in code"}],
            "failure_pattern": "single_point_failure"
        }

        learning_insights = {}

        # Generate report
        report = asyncio.run(agent._generate_report(
            incident_data, evidence, timeline, analysis, learning_insights
        ))

        # Verify report structure
        self.assertIn("report_metadata", report)
        self.assertIn("incident_summary", report)
        self.assertIn("enhanced_documentation", report)
        self.assertTrue(report["enhanced_documentation"].get("enhanced"))


if __name__ == "__main__":
    unittest.main()
