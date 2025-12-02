"""Tests for Ollama integration.

Tests the OllamaManager, HybridAnalyzer, and OfflineEmbeddings components
with both real Ollama (if available) and mock fallbacks.
"""

import unittest
import asyncio
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestOllamaManager(unittest.TestCase):
    """Test OllamaManager functionality."""

    def setUp(self):
        """Set up test fixtures."""
        from reasoning.ollama_manager import OllamaManager, TaskType
        self.OllamaManager = OllamaManager
        self.TaskType = TaskType

    def test_initialization(self):
        """Test OllamaManager initialization."""
        manager = self.OllamaManager(warmup_on_init=False)

        self.assertIsNotNone(manager)
        self.assertIsInstance(manager.available_models, list)
        self.assertIsInstance(manager.gpu_available, bool)
        self.assertIsInstance(manager.cache, dict)

    def test_model_selection(self):
        """Test task-based model selection."""
        manager = self.OllamaManager(warmup_on_init=False)

        if manager.available_models:
            # Test different task types
            root_cause_model = manager.select_model(self.TaskType.ROOT_CAUSE)
            fast_model = manager.select_model(self.TaskType.FAST_ANALYSIS, prefer_speed=True)

            self.assertIsNotNone(root_cause_model)
            self.assertIn(root_cause_model, manager.available_models)

            if fast_model:
                self.assertIn(fast_model, manager.available_models)

    def test_cache_key_generation(self):
        """Test cache key generation."""
        manager = self.OllamaManager(warmup_on_init=False)

        key1 = manager._get_cache_key("test prompt", "mistral", 0.7)
        key2 = manager._get_cache_key("test prompt", "mistral", 0.7)
        key3 = manager._get_cache_key("different prompt", "mistral", 0.7)

        # Same inputs should produce same key
        self.assertEqual(key1, key2)
        # Different inputs should produce different keys
        self.assertNotEqual(key1, key3)

    def test_confidence_calculation(self):
        """Test confidence score calculation."""
        manager = self.OllamaManager(warmup_on_init=False)

        # Test various responses
        good_response = '[{"hypothesis": "test", "confidence": 0.8}]'
        short_response = "test"
        empty_response = ""

        conf_good = manager._calculate_confidence(good_response, self.TaskType.ROOT_CAUSE)
        conf_short = manager._calculate_confidence(short_response, self.TaskType.ROOT_CAUSE)
        conf_empty = manager._calculate_confidence(empty_response, self.TaskType.ROOT_CAUSE)

        self.assertGreater(conf_good, 0.5)
        self.assertLess(conf_short, 0.5)
        self.assertLess(conf_empty, 0.2)

    @patch('subprocess.run')
    def test_ollama_call_with_http_api(self, mock_run):
        """Test Ollama HTTP API call."""
        manager = self.OllamaManager(warmup_on_init=False)

        # Mock successful HTTP response
        with patch('urllib.request.urlopen') as mock_urlopen:
            mock_response = MagicMock()
            mock_response.read.return_value = b'{"response": "test response"}'
            mock_urlopen.return_value.__enter__.return_value = mock_response

            result = manager._call_ollama_sync("mistral", "test prompt", 100, 0.7)

            self.assertIsInstance(result, tuple)
            self.assertEqual(len(result), 3)
            response_text, tokens, duration_ms = result
            self.assertIsInstance(response_text, str)
            self.assertGreater(tokens, 0)
            self.assertGreater(duration_ms, 0)

    def test_stats_tracking(self):
        """Test performance statistics tracking."""
        manager = self.OllamaManager(warmup_on_init=False)

        stats = manager.get_stats()

        self.assertIn('available_models', stats)
        self.assertIn('gpu_available', stats)
        self.assertIn('api_calls', stats)
        self.assertIn('cache_hits', stats)
        self.assertIn('total_tokens', stats)
        self.assertIsInstance(stats['api_calls'], int)


class TestHybridAnalyzer(unittest.TestCase):
    """Test HybridAnalyzer functionality."""

    def setUp(self):
        """Set up test fixtures."""
        from reasoning.hybrid_analyzer import HybridAnalyzer, AnalysisBackend
        self.HybridAnalyzer = HybridAnalyzer
        self.AnalysisBackend = AnalysisBackend

    def test_initialization(self):
        """Test HybridAnalyzer initialization."""
        analyzer = self.HybridAnalyzer(
            prefer_offline=True,
            enable_ollama=False,  # Disable to avoid requiring Ollama
            enable_claude=False
        )

        self.assertIsNotNone(analyzer)
        self.assertTrue(analyzer.prefer_offline)

    def test_fallback_chain(self):
        """Test fallback chain configuration."""
        # Offline preference
        analyzer_offline = self.HybridAnalyzer(
            prefer_offline=True,
            enable_ollama=True,
            enable_claude=True
        )
        chain_offline = analyzer_offline._get_fallback_chain()

        # First backend should be ollama when prefer_offline=True
        if self.AnalysisBackend.OLLAMA in analyzer_offline.backends:
            self.assertEqual(chain_offline[0], self.AnalysisBackend.OLLAMA)

        # API preference
        analyzer_api = self.HybridAnalyzer(
            prefer_offline=False,
            enable_ollama=True,
            enable_claude=True
        )
        chain_api = analyzer_api._get_fallback_chain()

        # First backend should be claude when prefer_offline=False
        if self.AnalysisBackend.CLAUDE in analyzer_api.backends:
            self.assertEqual(chain_api[0], self.AnalysisBackend.CLAUDE)

    def test_json_parsing(self):
        """Test robust JSON parsing."""
        analyzer = self.HybridAnalyzer(enable_ollama=False, enable_claude=False)

        # Test various JSON formats
        test_cases = [
            ('{"test": "value"}', {"test": "value"}),
            ('```json\n{"test": "value"}\n```', {"test": "value"}),
            ('Some text {"test": "value"} more text', {"test": "value"}),
            ('[1, 2, 3]', [1, 2, 3]),
            ('', {}),  # Empty response
        ]

        for input_str, expected in test_cases:
            result = analyzer._parse_json_response(input_str)
            self.assertEqual(result, expected, f"Failed for input: {input_str}")

    def test_ollama_response_unwrapping(self):
        """Test Ollama response wrapper handling."""
        analyzer = self.HybridAnalyzer(enable_ollama=False, enable_claude=False)

        # Test unwrapping
        wrapped = {"data": [1, 2, 3]}
        unwrapped = analyzer._unwrap_ollama_response(wrapped)
        self.assertEqual(unwrapped, [1, 2, 3])

        # Test non-wrapped passthrough
        normal = {"result": "value"}
        passthrough = analyzer._unwrap_ollama_response(normal)
        self.assertEqual(passthrough, normal)

    def test_rules_based_fallback(self):
        """Test rule-based analysis fallback."""
        analyzer = self.HybridAnalyzer(enable_ollama=False, enable_claude=False)

        evidence = {
            'logs': [
                {'level': 'ERROR', 'message': 'Database timeout'}
            ],
            'metric_anomalies': [
                {'metric': 'db.connections', 'value': 100}
            ],
            'alerts': []
        }

        result = analyzer._analyze_root_cause_rules(evidence)

        self.assertIn('hypotheses', result)
        self.assertIsInstance(result['hypotheses'], list)
        self.assertGreater(len(result['hypotheses']), 0)

    def test_stats_collection(self):
        """Test statistics collection."""
        analyzer = self.HybridAnalyzer(enable_ollama=False, enable_claude=False)

        stats = analyzer.get_stats()

        self.assertIn('backends', stats)
        self.assertIn('fallback_chain', stats)
        self.assertIn('prefer_offline', stats)
        self.assertIn('performance', stats)


class TestOfflineEmbeddings(unittest.TestCase):
    """Test OfflineEmbeddings functionality."""

    def setUp(self):
        """Set up test fixtures."""
        try:
            from reasoning.offline_embeddings import OfflineEmbeddings, SimilarityResult
            self.OfflineEmbeddings = OfflineEmbeddings
            self.SimilarityResult = SimilarityResult
            self.has_embeddings = True
        except ImportError:
            self.has_embeddings = False

    def test_initialization(self):
        """Test OfflineEmbeddings initialization."""
        if not self.has_embeddings:
            self.skipTest("sentence-transformers not available")

        embeddings = self.OfflineEmbeddings(use_gpu=False)
        self.assertIsNotNone(embeddings)
        self.assertEqual(embeddings.model_name, "all-MiniLM-L6-v2")

    def test_fallback_embedding(self):
        """Test fallback embedding generation."""
        if not self.has_embeddings:
            self.skipTest("sentence-transformers not available")

        embeddings = self.OfflineEmbeddings(use_gpu=False)

        # Generate fallback embedding (when model not loaded)
        embedding = embeddings._fallback_embedding("test text")

        self.assertIsInstance(embedding, list)
        self.assertEqual(len(embedding), embeddings.config.dimension)
        self.assertTrue(all(isinstance(x, float) for x in embedding))

    def test_cosine_similarity(self):
        """Test cosine similarity calculation."""
        if not self.has_embeddings:
            self.skipTest("sentence-transformers not available")

        embeddings = self.OfflineEmbeddings(use_gpu=False)

        vec1 = [1.0, 0.0, 0.0]
        vec2 = [1.0, 0.0, 0.0]
        vec3 = [0.0, 1.0, 0.0]

        # Identical vectors should have similarity of 1.0
        sim_identical = embeddings._cosine_similarity(vec1, vec2)
        self.assertAlmostEqual(sim_identical, 1.0, places=5)

        # Orthogonal vectors should have similarity of 0.0
        sim_orthogonal = embeddings._cosine_similarity(vec1, vec3)
        self.assertAlmostEqual(sim_orthogonal, 0.0, places=5)

    def test_cache_key_generation(self):
        """Test cache key generation for embeddings."""
        if not self.has_embeddings:
            self.skipTest("sentence-transformers not available")

        embeddings = self.OfflineEmbeddings(use_gpu=False)

        key1 = embeddings._get_cache_key("test text")
        key2 = embeddings._get_cache_key("test text")
        key3 = embeddings._get_cache_key("different text")

        self.assertEqual(key1, key2)
        self.assertNotEqual(key1, key3)

    def test_stats(self):
        """Test embedding statistics."""
        if not self.has_embeddings:
            self.skipTest("sentence-transformers not available")

        embeddings = self.OfflineEmbeddings(use_gpu=False)
        stats = embeddings.get_stats()

        self.assertIn('model_name', stats)
        self.assertIn('dimension', stats)
        self.assertIn('cached_embeddings', stats)


class TestDocumentationGenerator(unittest.TestCase):
    """Test documentation generator fixes."""

    def test_null_safe_five_whys_markdown(self):
        """Test markdown generator handles None five_whys."""
        from agents.documentation_generator import DocumentationGeneratorAgent

        generator = DocumentationGeneratorAgent(
            name="TestDoc",
            correlation_id="test-123",
            output_dir=".",
            report_format="markdown"
        )

        # Mock analysis with None five_whys
        analysis = {
            'root_causes': [{'description': 'Test cause', 'confidence': 0.8}],
            'five_whys': None,
            'contributing_factors': [],
            'affected_components': ['service-a']
        }

        incident_data = {
            'incident_id': 'TEST-001',
            'title': 'Test Incident',
            'severity': 'high',
            'start_time': '2025-01-01T00:00:00Z',
            'end_time': '2025-01-01T01:00:00Z'
        }

        # Should not raise AttributeError
        try:
            markdown = generator._generate_markdown_report(
                incident_data=incident_data,
                evidence={},
                timeline=[],
                analysis=analysis,
                learning_insights={},
                json_report={}
            )
            self.assertIsInstance(markdown, str)
            self.assertGreater(len(markdown), 0)
        except AttributeError as e:
            self.fail(f"Markdown generator failed with None five_whys: {e}")

    def test_null_safe_five_whys_html(self):
        """Test HTML generator handles None five_whys."""
        from agents.documentation_generator_html import generate_html_report

        # Mock analysis with None five_whys
        analysis = {
            'root_causes': [{'description': 'Test cause', 'confidence': 0.8}],
            'five_whys': None,
            'contributing_factors': [],
            'affected_components': ['service-a']
        }

        incident_data = {
            'incident_id': 'TEST-001',
            'title': 'Test Incident',
            'severity': 'high',
            'start_time': '2025-01-01T00:00:00Z',
            'end_time': '2025-01-01T01:00:00Z'
        }

        # Mock calculate_duration function
        def mock_calculate_duration(start, end):
            return (0, 45)  # 0 hours, 45 minutes

        # Should not raise AttributeError
        try:
            html = generate_html_report(
                incident_data=incident_data,
                evidence={},
                timeline=[],
                analysis=analysis,
                learning_insights={},
                json_report={},
                calculate_duration_func=mock_calculate_duration
            )
            self.assertIsInstance(html, str)
            self.assertGreater(len(html), 0)
            self.assertIn('<!DOCTYPE html>', html)
        except AttributeError as e:
            self.fail(f"HTML generator failed with None five_whys: {e}")


def run_async_test(coro):
    """Helper to run async tests."""
    loop = asyncio.get_event_loop()
    return loop.run_until_complete(coro)


class TestAsyncIntegration(unittest.TestCase):
    """Test async integration scenarios."""

    def test_hybrid_analyzer_with_mock_ollama(self):
        """Test HybridAnalyzer with mocked Ollama backend."""
        async def run_test():
            from reasoning.hybrid_analyzer import HybridAnalyzer

            analyzer = HybridAnalyzer(
                prefer_offline=True,
                enable_ollama=False,  # Disable to use rules only
                enable_claude=False
            )

            evidence = {
                'logs': [{'level': 'ERROR', 'message': 'Test error'}],
                'metric_anomalies': [],
                'alerts': []
            }

            # Should fall back to rules
            result = await analyzer.analyze_root_cause(evidence)

            self.assertIn('_metadata', result)
            self.assertEqual(result['_metadata']['backend'], 'rules')
            self.assertIn('hypotheses', result)

        run_async_test(run_test())


if __name__ == '__main__':
    # Run tests
    unittest.main(verbosity=2)
