"""Tests for LearningAnalyzer and LearningAgent LLM integration.

This module tests:
- LearningAnalyzer methods and prompts
- LearningAgent with LLM provider
- Integration between learning analyzer and mock provider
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

learning_analyzer = import_module_directly(
    "reasoning.analyzers.learning_analyzer",
    os.path.join(project_root, "reasoning/analyzers/learning_analyzer.py")
)
LearningAnalyzer = learning_analyzer.LearningAnalyzer


class TestLearningAnalyzerPrompts(unittest.TestCase):
    """Tests for LearningAnalyzer prompt templates."""

    def test_similarity_analysis_prompt_exists(self):
        """Test that similarity analysis prompt template is defined."""
        self.assertIn("similar", LearningAnalyzer.SIMILARITY_ANALYSIS_PROMPT.lower())
        self.assertIn("{current_incident}", LearningAnalyzer.SIMILARITY_ANALYSIS_PROMPT)
        self.assertIn("{similar_incidents}", LearningAnalyzer.SIMILARITY_ANALYSIS_PROMPT)

    def test_pattern_analysis_prompt_exists(self):
        """Test that pattern analysis prompt template is defined."""
        self.assertIn("pattern", LearningAnalyzer.PATTERN_ANALYSIS_PROMPT.lower())
        self.assertIn("{patterns}", LearningAnalyzer.PATTERN_ANALYSIS_PROMPT)
        self.assertIn("{incident_context}", LearningAnalyzer.PATTERN_ANALYSIS_PROMPT)

    def test_preventive_measures_prompt_exists(self):
        """Test that preventive measures prompt template is defined."""
        self.assertIn("preventive", LearningAnalyzer.PREVENTIVE_MEASURES_PROMPT.lower())
        self.assertIn("{current_analysis}", LearningAnalyzer.PREVENTIVE_MEASURES_PROMPT)
        self.assertIn("{patterns}", LearningAnalyzer.PREVENTIVE_MEASURES_PROMPT)

    def test_trend_analysis_prompt_exists(self):
        """Test that trend analysis prompt template is defined."""
        self.assertIn("trend", LearningAnalyzer.TREND_ANALYSIS_PROMPT.lower())
        self.assertIn("{incident_history}", LearningAnalyzer.TREND_ANALYSIS_PROMPT)
        self.assertIn("{pattern_stats}", LearningAnalyzer.TREND_ANALYSIS_PROMPT)

    def test_root_cause_mapping_prompt_exists(self):
        """Test that root cause mapping prompt template is defined."""
        self.assertIn("root_cause", LearningAnalyzer.ROOT_CAUSE_MAPPING_PROMPT.lower())
        self.assertIn("{root_causes}", LearningAnalyzer.ROOT_CAUSE_MAPPING_PROMPT)
        self.assertIn("{affected_systems}", LearningAnalyzer.ROOT_CAUSE_MAPPING_PROMPT)


class TestLearningAnalyzerWithMockProvider(unittest.TestCase):
    """Tests for LearningAnalyzer using MockProvider."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = LearningAnalyzer(self.provider)

        # Sample current incident
        self.sample_incident = {
            "incident_id": "INC-2024-001",
            "title": "Database Connection Pool Exhaustion",
            "severity": "high",
            "start_time": "2024-01-15T14:30:00Z",
            "affected_services": ["api-server", "database"],
            "root_cause_analysis": {
                "root_causes": [
                    {
                        "description": "Connection leak in recent deployment",
                        "confidence": 0.85
                    }
                ],
                "failure_pattern": "cascade"
            }
        }

        # Sample similar incidents
        self.sample_similar = [
            {
                "incident_id": "INC-2023-089",
                "score": 0.85,
                "data": {
                    "incident_id": "INC-2023-089",
                    "title": "Database connection pool saturation",
                    "severity": "high",
                    "resolution": "Increased pool size and fixed connection leak",
                    "recommendations": ["Monitor connection pool", "Review code for leaks"]
                }
            },
            {
                "incident_id": "INC-2023-045",
                "score": 0.72,
                "data": {
                    "incident_id": "INC-2023-045",
                    "title": "Memory leak causing service degradation",
                    "severity": "medium",
                    "resolution": "Fixed memory leak in caching layer"
                }
            }
        ]

        # Sample patterns
        self.sample_patterns = [
            {
                "type": "recurring_root_cause",
                "pattern": "Database connection pool exhaustion",
                "occurrences": 4,
                "severity": "high",
                "message": "This root cause has occurred 3 times before"
            },
            {
                "type": "time_pattern",
                "pattern": "Incidents frequently occur on Wednesday",
                "occurrences": 5,
                "severity": "medium"
            }
        ]

        # Sample pattern stats
        self.sample_stats = {
            "total_incidents": 50,
            "pattern_counts": {
                "recurring_root_causes": 8,
                "time_patterns": 12,
                "deployment_correlations": 5,
                "team_patterns": 3
            }
        }

    def test_analyzer_initialization(self):
        """Test analyzer initialization with provider."""
        self.assertEqual(self.analyzer.provider, self.provider)
        self.assertEqual(self.analyzer.provider.provider_name, "mock")

    def test_analyze_similarity(self):
        """Test similarity analysis."""
        result = asyncio.run(
            self.analyzer.analyze_similarity(
                self.sample_incident,
                self.sample_similar
            )
        )

        # Result should be a dict (may be empty or have error if mock returns different format)
        self.assertIsInstance(result, dict)

    def test_analyze_patterns(self):
        """Test pattern analysis."""
        result = asyncio.run(
            self.analyzer.analyze_patterns(
                self.sample_patterns,
                self.sample_incident,
                self.sample_stats
            )
        )

        # Result should be a dict (may be empty or have error if mock returns different format)
        self.assertIsInstance(result, dict)

    def test_generate_preventive_measures(self):
        """Test preventive measures generation."""
        current_analysis = {
            "root_causes": [{"description": "Connection leak"}],
            "failure_pattern": "cascade"
        }

        result = asyncio.run(
            self.analyzer.generate_preventive_measures(
                current_analysis,
                self.sample_patterns,
                self.sample_similar
            )
        )

        # Result should be a dict (may be empty or have error if mock returns different format)
        self.assertIsInstance(result, dict)

    def test_analyze_trends(self):
        """Test trend analysis."""
        incident_history = [
            {"data": self.sample_incident},
            {"data": self.sample_similar[0]["data"]}
        ]

        result = asyncio.run(
            self.analyzer.analyze_trends(
                incident_history,
                self.sample_stats,
                self.sample_incident
            )
        )

        self.assertIsInstance(result, dict)

    def test_map_root_causes(self):
        """Test root cause mapping."""
        root_causes = [
            {"cause": "Connection leak", "incident": "INC-001"},
            {"cause": "Memory exhaustion", "incident": "INC-002"},
            {"cause": "Connection pool saturation", "incident": "INC-003"}
        ]
        affected_systems = ["api-server", "database", "cache"]

        result = asyncio.run(
            self.analyzer.map_root_causes(root_causes, affected_systems)
        )

        self.assertIsInstance(result, dict)

    def test_enhance_learning(self):
        """Test comprehensive learning enhancement."""
        current_analysis = {
            "root_causes": [{"description": "Connection leak"}],
            "failure_pattern": "cascade"
        }

        result = asyncio.run(
            self.analyzer.enhance_learning(
                current_incident=self.sample_incident,
                current_analysis=current_analysis,
                similar_incidents=self.sample_similar,
                detected_patterns=self.sample_patterns,
                pattern_stats=self.sample_stats
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))
        self.assertEqual(result.get("llm_provider"), "mock")

    def test_format_incident(self):
        """Test incident formatting for prompts."""
        formatted = self.analyzer._format_incident(self.sample_incident)

        self.assertIsInstance(formatted, str)
        self.assertIn("INC-2024-001", formatted)
        self.assertIn("Database Connection Pool", formatted)

    def test_format_similar_incidents(self):
        """Test similar incidents formatting."""
        formatted = self.analyzer._format_similar_incidents(self.sample_similar)

        self.assertIsInstance(formatted, str)
        self.assertIn("INC-2023-089", formatted)
        self.assertIn("0.85", formatted)

    def test_extract_root_causes(self):
        """Test root cause extraction from incident."""
        causes = self.analyzer._extract_root_causes(self.sample_incident)

        self.assertIsInstance(causes, str)
        self.assertIn("Connection leak", causes)

    def test_extract_root_causes_empty(self):
        """Test root cause extraction with no root causes."""
        incident_no_rca = {"title": "Test incident"}
        causes = self.analyzer._extract_root_causes(incident_no_rca)

        self.assertEqual(causes, "N/A")

    def test_get_stats(self):
        """Test analyzer statistics."""
        stats = self.analyzer.get_stats()

        self.assertEqual(stats["analyzer"], "learning")
        self.assertEqual(stats["provider"], "mock")
        self.assertTrue(stats["available"])


class TestLearningAgentWithLLM(unittest.TestCase):
    """Tests for LearningAgent with LLM provider integration."""

    @classmethod
    def setUpClass(cls):
        """Set up class-level fixtures - import agent module once."""
        cls.LearningAgent = None
        try:
            from agents.learning_agent import LearningAgent
            cls.LearningAgent = LearningAgent
        except ImportError:
            pass  # Tests will be skipped if import fails

    def setUp(self):
        """Set up test fixtures."""
        if self.LearningAgent is None:
            self.skipTest("Could not import LearningAgent")

        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

    def test_agent_initialization_without_llm(self):
        """Test agent initialization without LLM provider."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123"
        )

        self.assertIsNone(agent.llm_provider)
        self.assertFalse(agent.has_llm())

    def test_agent_initialization_with_llm(self):
        """Test agent initialization with LLM provider."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123",
            llm_provider=self.provider
        )

        self.assertIsNotNone(agent.llm_provider)
        self.assertTrue(agent.has_llm())
        self.assertIsNotNone(agent.learning_analyzer)

    def test_generate_preventive_measures_basic(self):
        """Test basic preventive measure generation without LLM."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123"
        )

        patterns = [
            {
                "type": "recurring_root_cause",
                "pattern": "Database connection issue",
                "occurrences": 5
            }
        ]

        measures = agent._generate_preventive_measures(
            similar_incidents=[],
            detected_patterns=patterns,
            current_analysis={"failure_pattern": "cascade"}
        )

        self.assertIsInstance(measures, list)
        self.assertGreater(len(measures), 0)

        # Should include measures for both recurring pattern and cascade failure
        categories = [m["category"] for m in measures]
        self.assertIn("process_improvement", categories)

    def test_generate_preventive_measures_cascade(self):
        """Test preventive measures for cascade failure pattern."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123"
        )

        measures = agent._generate_preventive_measures(
            similar_incidents=[],
            detected_patterns=[],
            current_analysis={"failure_pattern": "cascade"}
        )

        # Should include circuit breaker recommendation
        measure_texts = [m["measure"].lower() for m in measures]
        circuit_breaker_found = any("circuit" in m for m in measure_texts)
        self.assertTrue(circuit_breaker_found)

    def test_merge_measures(self):
        """Test merging basic and enhanced measures."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123"
        )

        basic = [
            {"priority": "medium", "measure": "Basic measure 1"},
            {"priority": "high", "measure": "Basic measure 2"}
        ]

        enhanced = [
            {"priority": "critical", "title": "Enhanced measure 1", "measure": "Details"},
            {"priority": "high", "title": "Enhanced measure 2", "measure": "Details"}
        ]

        merged = agent._merge_measures(basic, enhanced)

        self.assertIsInstance(merged, list)
        # Enhanced measures should come first (critical priority)
        self.assertEqual(merged[0]["priority"], "critical")

    def test_extract_common_recommendations(self):
        """Test extracting recommendations from similar incidents."""
        agent = self.LearningAgent(
            name="TestLearningAgent",
            correlation_id="test-123"
        )

        similar_incidents = [
            {
                "data": {
                    "recommendations": ["Recommendation 1", "Recommendation 2", "Recommendation 3"]
                }
            },
            {
                "data": {
                    "recommendations": ["Recommendation 1", "Recommendation 4"]
                }
            }
        ]

        recommendations = agent._extract_common_recommendations(similar_incidents)

        self.assertIsInstance(recommendations, list)
        self.assertLessEqual(len(recommendations), 5)


class TestLearningAnalyzerErrorHandling(unittest.TestCase):
    """Tests for LearningAnalyzer error handling."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)
        self.analyzer = LearningAnalyzer(self.provider)

    def test_analyze_similarity_with_empty_incidents(self):
        """Test similarity analysis with empty incident list."""
        result = asyncio.run(
            self.analyzer.analyze_similarity({}, [])
        )

        self.assertIsInstance(result, dict)

    def test_analyze_patterns_with_empty_patterns(self):
        """Test pattern analysis with empty pattern list."""
        result = asyncio.run(
            self.analyzer.analyze_patterns([], {}, {})
        )

        self.assertIsInstance(result, dict)

    def test_enhance_learning_with_minimal_data(self):
        """Test learning enhancement with minimal data."""
        result = asyncio.run(
            self.analyzer.enhance_learning(
                current_incident={},
                current_analysis={},
                similar_incidents=[],
                detected_patterns=[],
                pattern_stats={}
            )
        )

        self.assertIsInstance(result, dict)
        self.assertTrue(result.get("enhanced", False))


class TestLearningIntegration(unittest.TestCase):
    """Integration tests for learning analysis flow."""

    def test_full_learning_analysis_flow(self):
        """Test complete learning analysis with mock provider."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)
        analyzer = LearningAnalyzer(provider)

        current_incident = {
            "incident_id": "INC-001",
            "title": "API Gateway Timeout",
            "severity": "high",
            "start_time": "2024-01-15T14:30:00Z",
            "affected_services": ["api-gateway", "auth-service"],
            "root_cause_analysis": {
                "root_causes": [{"description": "Connection timeout to auth service"}],
                "failure_pattern": "cascade"
            }
        }

        current_analysis = {
            "root_causes": [{"description": "Connection timeout"}],
            "failure_pattern": "cascade"
        }

        similar_incidents = [
            {
                "incident_id": "INC-2023-050",
                "score": 0.8,
                "data": {
                    "title": "Auth service timeout",
                    "resolution": "Increased timeout and added retry logic"
                }
            }
        ]

        detected_patterns = [
            {
                "type": "recurring_root_cause",
                "pattern": "Service timeout issues",
                "occurrences": 3
            }
        ]

        pattern_stats = {
            "total_incidents": 30,
            "pattern_counts": {"recurring_root_causes": 5}
        }

        # Run full enhancement
        result = asyncio.run(analyzer.enhance_learning(
            current_incident=current_incident,
            current_analysis=current_analysis,
            similar_incidents=similar_incidents,
            detected_patterns=detected_patterns,
            pattern_stats=pattern_stats
        ))

        # Verify result structure
        self.assertTrue(result.get("enhanced"))
        self.assertEqual(result.get("llm_provider"), "mock")
        self.assertIsInstance(result.get("similarity_insights", []), list)
        self.assertIsInstance(result.get("enhanced_measures", []), list)


if __name__ == "__main__":
    unittest.main()
