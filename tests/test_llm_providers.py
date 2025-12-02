"""Tests for LLM provider implementations.

This module tests:
- Base provider functionality (caching, JSON parsing)
- Individual provider implementations (Anthropic, OpenAI, Google, Mock)
- LLM factory creation and environment-based configuration
"""

import asyncio
import json
import os
import sys
import tempfile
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


# Import modules directly to avoid numpy dependency in reasoning/__init__.py
base_provider = import_module_directly(
    "reasoning.providers.base_provider",
    os.path.join(project_root, "reasoning/providers/base_provider.py")
)
BaseLLMProvider = base_provider.BaseLLMProvider
LLMConfig = base_provider.LLMConfig
LLMProviderType = base_provider.LLMProviderType
LLMResponse = base_provider.LLMResponse

mock_provider = import_module_directly(
    "reasoning.providers.mock_provider",
    os.path.join(project_root, "reasoning/providers/mock_provider.py")
)
MockProvider = mock_provider.MockProvider

anthropic_provider = import_module_directly(
    "reasoning.providers.anthropic_provider",
    os.path.join(project_root, "reasoning/providers/anthropic_provider.py")
)
AnthropicProvider = anthropic_provider.AnthropicProvider

openai_provider = import_module_directly(
    "reasoning.providers.openai_provider",
    os.path.join(project_root, "reasoning/providers/openai_provider.py")
)
OpenAIProvider = openai_provider.OpenAIProvider

google_provider = import_module_directly(
    "reasoning.providers.google_provider",
    os.path.join(project_root, "reasoning/providers/google_provider.py")
)
GoogleProvider = google_provider.GoogleProvider

llm_factory = import_module_directly(
    "reasoning.llm_factory",
    os.path.join(project_root, "reasoning/llm_factory.py")
)
LLMFactory = llm_factory.LLMFactory


class TestLLMConfig(unittest.TestCase):
    """Tests for LLMConfig dataclass."""

    def test_default_values(self):
        """Test default configuration values."""
        config = LLMConfig(provider=LLMProviderType.MOCK)

        self.assertEqual(config.provider, LLMProviderType.MOCK)
        self.assertIsNone(config.api_key)
        self.assertIsNone(config.model)
        self.assertEqual(config.temperature, 0.7)
        self.assertEqual(config.max_tokens, 2000)
        self.assertTrue(config.cache_enabled)
        self.assertEqual(config.cache_dir, ".llm_cache")
        self.assertEqual(config.timeout, 60)

    def test_custom_values(self):
        """Test custom configuration values."""
        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            api_key="test-key",
            model="custom-model",
            temperature=0.5,
            max_tokens=1000,
            cache_enabled=False,
        )

        self.assertEqual(config.api_key, "test-key")
        self.assertEqual(config.model, "custom-model")
        self.assertEqual(config.temperature, 0.5)
        self.assertEqual(config.max_tokens, 1000)
        self.assertFalse(config.cache_enabled)

    def test_temperature_validation(self):
        """Test temperature validation."""
        with self.assertRaises(ValueError):
            LLMConfig(provider=LLMProviderType.MOCK, temperature=-0.1)

        with self.assertRaises(ValueError):
            LLMConfig(provider=LLMProviderType.MOCK, temperature=1.5)

    def test_max_tokens_validation(self):
        """Test max_tokens validation."""
        with self.assertRaises(ValueError):
            LLMConfig(provider=LLMProviderType.MOCK, max_tokens=0)

        with self.assertRaises(ValueError):
            LLMConfig(provider=LLMProviderType.MOCK, max_tokens=-100)


class TestLLMResponse(unittest.TestCase):
    """Tests for LLMResponse dataclass."""

    def test_response_creation(self):
        """Test response object creation."""
        response = LLMResponse(
            content="Test content",
            model="test-model",
            provider="test-provider",
            usage={"input_tokens": 10, "output_tokens": 20},
            cached=False,
            latency_ms=150.5,
        )

        self.assertEqual(response.content, "Test content")
        self.assertEqual(response.model, "test-model")
        self.assertEqual(response.provider, "test-provider")
        self.assertEqual(response.usage["input_tokens"], 10)
        self.assertFalse(response.cached)
        self.assertEqual(response.latency_ms, 150.5)

    def test_to_dict(self):
        """Test response serialization."""
        response = LLMResponse(
            content="Test",
            model="model",
            provider="provider",
            usage={"tokens": 100},
            cached=True,
            latency_ms=50.0,
        )

        result = response.to_dict()

        self.assertEqual(result["content"], "Test")
        self.assertEqual(result["model"], "model")
        self.assertEqual(result["provider"], "provider")
        self.assertTrue(result["cached"])
        self.assertNotIn("raw_response", result)


class TestMockProvider(unittest.TestCase):
    """Tests for MockProvider implementation."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

    def test_provider_properties(self):
        """Test provider property values."""
        self.assertEqual(self.provider.provider_name, "mock")
        self.assertEqual(self.provider.default_model, "mock-model")
        self.assertTrue(self.provider.is_available)

    def test_complete_returns_response(self):
        """Test basic completion."""
        response = asyncio.run(self.provider.complete("Test prompt"))

        self.assertIsInstance(response, LLMResponse)
        self.assertEqual(response.provider, "mock")
        self.assertFalse(response.cached)
        self.assertGreater(len(response.content), 0)

    def test_root_cause_prompt_detection(self):
        """Test that root cause prompts return appropriate responses."""
        response = asyncio.run(
            self.provider.complete("Analyze root cause hypothesis for this incident")
        )

        # Should contain JSON with hypotheses
        content = json.loads(response.content)
        self.assertIsInstance(content, list)
        self.assertGreater(len(content), 0)
        self.assertIn("hypothesis", content[0])
        self.assertIn("confidence", content[0])

    def test_correlation_prompt_detection(self):
        """Test that correlation prompts return appropriate responses."""
        response = asyncio.run(
            self.provider.complete("Find cascade effects and correlations")
        )

        content = json.loads(response.content)
        self.assertIn("cascade_chain", content)
        self.assertIn("triggering_event", content)
        self.assertIn("correlations", content)

    def test_five_whys_prompt_detection(self):
        """Test that Five Whys prompts return appropriate responses."""
        response = asyncio.run(
            self.provider.complete("Perform five whys analysis on this problem")
        )

        content = json.loads(response.content)
        self.assertIn("whys", content)
        self.assertIn("root_cause", content)
        self.assertEqual(len(content["whys"]), 5)

    def test_analyze_json(self):
        """Test JSON analysis method."""
        result = asyncio.run(
            self.provider.analyze_json("Generate root cause hypotheses")
        )

        self.assertIsInstance(result, (dict, list))

    def test_analyze_json_list(self):
        """Test JSON list analysis method."""
        result = asyncio.run(
            self.provider.analyze_json_list("Generate root cause hypotheses")
        )

        self.assertIsInstance(result, list)

    def test_get_stats(self):
        """Test provider statistics."""
        stats = self.provider.get_stats()

        self.assertEqual(stats["provider"], "mock")
        self.assertTrue(stats["available"])
        self.assertIn("note", stats)


class TestBaseLLMProviderCaching(unittest.TestCase):
    """Tests for base provider caching functionality."""

    def setUp(self):
        """Set up test fixtures with temp directory."""
        self.temp_dir = tempfile.mkdtemp()
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=True,
            cache_dir=self.temp_dir,
        )
        self.provider = MockProvider(self.config)

    def tearDown(self):
        """Clean up temp directory."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_cache_key_generation(self):
        """Test cache key is deterministic."""
        key1 = self.provider._get_cache_key("test prompt", temperature=0.5)
        key2 = self.provider._get_cache_key("test prompt", temperature=0.5)
        key3 = self.provider._get_cache_key("different prompt", temperature=0.5)

        self.assertEqual(key1, key2)
        self.assertNotEqual(key1, key3)

    def test_cache_stores_response(self):
        """Test that responses are cached via cache methods."""
        # Use a unique prompt to avoid any residual cache
        unique_prompt = f"Cache test prompt {os.getpid()}"
        cache_key = self.provider._get_cache_key(unique_prompt)

        # Create a response and cache it manually
        response1 = LLMResponse(
            content='{"test": "data"}',
            model="mock-model",
            provider="mock",
            usage={"tokens": 10},
            cached=False,
            latency_ms=100.0,
        )
        self.provider._cache_response(cache_key, response1)

        # Retrieve from cache
        cached_response = self.provider._get_cached_response(cache_key)

        self.assertIsNotNone(cached_response)
        self.assertTrue(cached_response.cached)
        self.assertEqual(cached_response.content, response1.content)

    def test_cache_disabled(self):
        """Test caching can be disabled."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)

        response1 = asyncio.run(provider.complete("No cache test"))
        response2 = asyncio.run(provider.complete("No cache test"))

        self.assertFalse(response1.cached)
        self.assertFalse(response2.cached)


class TestBaseLLMProviderJSONParsing(unittest.TestCase):
    """Tests for base provider JSON parsing functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        self.provider = MockProvider(self.config)

    def test_parse_plain_json(self):
        """Test parsing plain JSON."""
        result = self.provider._parse_json_response('{"key": "value"}')
        self.assertEqual(result, {"key": "value"})

    def test_parse_json_array(self):
        """Test parsing JSON array."""
        result = self.provider._parse_json_response('[{"a": 1}, {"b": 2}]')
        self.assertEqual(len(result), 2)

    def test_parse_json_code_block(self):
        """Test parsing JSON from markdown code block."""
        response = '''Here is the analysis:

```json
{"hypothesis": "test", "confidence": 0.8}
```

That's my analysis.'''

        result = self.provider._parse_json_response(response)
        self.assertEqual(result["hypothesis"], "test")
        self.assertEqual(result["confidence"], 0.8)

    def test_parse_generic_code_block(self):
        """Test parsing JSON from generic code block."""
        response = '''```
{"data": "test"}
```'''

        result = self.provider._parse_json_response(response)
        self.assertEqual(result["data"], "test")

    def test_parse_json_with_leading_text(self):
        """Test parsing JSON with leading text."""
        response = 'The result is: {"status": "ok"}'
        result = self.provider._parse_json_response(response)
        self.assertEqual(result["status"], "ok")

    def test_parse_invalid_json_raises(self):
        """Test that invalid JSON raises ValueError."""
        with self.assertRaises(ValueError):
            self.provider._parse_json_response("not valid json at all")


class TestAnthropicProvider(unittest.TestCase):
    """Tests for AnthropicProvider implementation."""

    def test_provider_properties(self):
        """Test provider property values."""
        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            api_key="test-key",
            cache_enabled=False,
        )

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}):
            with patch.object(AnthropicProvider, "_setup_client", lambda self: None):
                provider = AnthropicProvider(config)
                provider._client = None  # Simulate no client

        self.assertEqual(provider.provider_name, "anthropic")
        self.assertEqual(provider.default_model, "claude-sonnet-4-20250514")

    def test_model_override(self):
        """Test model can be overridden."""
        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            api_key="test-key",
            model="claude-3-5-haiku-20241022",
            cache_enabled=False,
        )

        with patch.object(AnthropicProvider, "_setup_client", lambda self: None):
            provider = AnthropicProvider(config)

        self.assertEqual(provider.model, "claude-3-5-haiku-20241022")

    def test_no_api_key_sets_client_none(self):
        """Test that missing API key results in None client."""
        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            cache_enabled=False,
        )

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": ""}, clear=False):
            provider = AnthropicProvider(config)

        self.assertIsNone(provider._client)
        self.assertFalse(provider.is_available)

    def test_available_models(self):
        """Test available models list."""
        self.assertIn("claude-sonnet-4-20250514", AnthropicProvider.MODELS)
        self.assertIn("claude-opus-4-20250514", AnthropicProvider.MODELS)
        self.assertIn("claude-3-5-sonnet-20241022", AnthropicProvider.MODELS)

    def test_complete_with_mock_client(self):
        """Test completion with mocked Anthropic client."""
        # Setup mock client
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text='{"result": "test"}')]
        mock_response.usage.input_tokens = 10
        mock_response.usage.output_tokens = 20
        mock_response.id = "msg-123"
        mock_response.model = "claude-sonnet-4-20250514"
        mock_response.stop_reason = "end_turn"
        mock_client.messages.create.return_value = mock_response

        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            api_key="test-key",
            cache_enabled=False,
        )

        with patch.object(AnthropicProvider, "_setup_client", lambda self: None):
            provider = AnthropicProvider(config)
            provider._client = mock_client

        response = asyncio.run(provider.complete("Test prompt"))

        self.assertEqual(response.content, '{"result": "test"}')
        self.assertEqual(response.provider, "anthropic")
        self.assertEqual(response.usage["input_tokens"], 10)


class TestOpenAIProvider(unittest.TestCase):
    """Tests for OpenAIProvider implementation."""

    def test_provider_properties(self):
        """Test provider property values."""
        config = LLMConfig(
            provider=LLMProviderType.OPENAI,
            api_key="test-key",
            cache_enabled=False,
        )

        with patch.object(OpenAIProvider, "_setup_client", lambda self: None):
            provider = OpenAIProvider(config)

        self.assertEqual(provider.provider_name, "openai")
        self.assertEqual(provider.default_model, "gpt-4o")

    def test_model_override(self):
        """Test model can be overridden."""
        config = LLMConfig(
            provider=LLMProviderType.OPENAI,
            api_key="test-key",
            model="gpt-3.5-turbo",
            cache_enabled=False,
        )

        with patch.object(OpenAIProvider, "_setup_client", lambda self: None):
            provider = OpenAIProvider(config)

        self.assertEqual(provider.model, "gpt-3.5-turbo")

    def test_no_api_key_sets_client_none(self):
        """Test that missing API key results in None client."""
        config = LLMConfig(
            provider=LLMProviderType.OPENAI,
            cache_enabled=False,
        )

        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            provider = OpenAIProvider(config)

        self.assertIsNone(provider._client)
        self.assertFalse(provider.is_available)

    def test_available_models(self):
        """Test available models list."""
        self.assertIn("gpt-4o", OpenAIProvider.MODELS)
        self.assertIn("gpt-4o-mini", OpenAIProvider.MODELS)
        self.assertIn("gpt-4-turbo", OpenAIProvider.MODELS)
        self.assertIn("gpt-3.5-turbo", OpenAIProvider.MODELS)

    def test_complete_with_mock_client(self):
        """Test completion with mocked OpenAI client."""
        # Setup mock client
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '{"result": "test"}'
        mock_response.choices[0].finish_reason = "stop"
        mock_response.usage.prompt_tokens = 10
        mock_response.usage.completion_tokens = 20
        mock_response.usage.total_tokens = 30
        mock_response.id = "chatcmpl-123"
        mock_response.model = "gpt-4o"
        mock_client.chat.completions.create.return_value = mock_response

        config = LLMConfig(
            provider=LLMProviderType.OPENAI,
            api_key="test-key",
            cache_enabled=False,
        )

        with patch.object(OpenAIProvider, "_setup_client", lambda self: None):
            provider = OpenAIProvider(config)
            provider._client = mock_client

        response = asyncio.run(provider.complete("Test prompt"))

        self.assertEqual(response.content, '{"result": "test"}')
        self.assertEqual(response.provider, "openai")
        self.assertEqual(response.usage["input_tokens"], 10)


class TestGoogleProvider(unittest.TestCase):
    """Tests for GoogleProvider implementation."""

    def test_provider_properties(self):
        """Test provider property values."""
        config = LLMConfig(
            provider=LLMProviderType.GOOGLE,
            api_key="test-key",
            cache_enabled=False,
        )

        with patch.object(GoogleProvider, "_setup_client", lambda self: None):
            provider = GoogleProvider(config)

        self.assertEqual(provider.provider_name, "google")
        self.assertEqual(provider.default_model, "gemini-1.5-pro")

    def test_model_override(self):
        """Test model can be overridden."""
        config = LLMConfig(
            provider=LLMProviderType.GOOGLE,
            api_key="test-key",
            model="gemini-1.5-flash",
            cache_enabled=False,
        )

        with patch.object(GoogleProvider, "_setup_client", lambda self: None):
            provider = GoogleProvider(config)

        self.assertEqual(provider.model, "gemini-1.5-flash")

    def test_no_api_key_sets_client_none(self):
        """Test that missing API key results in None client."""
        config = LLMConfig(
            provider=LLMProviderType.GOOGLE,
            cache_enabled=False,
        )

        with patch.dict(os.environ, {"GOOGLE_API_KEY": ""}, clear=False):
            provider = GoogleProvider(config)

        self.assertIsNone(provider._client)
        self.assertFalse(provider.is_available)

    def test_available_models(self):
        """Test available models list."""
        self.assertIn("gemini-1.5-pro", GoogleProvider.MODELS)
        self.assertIn("gemini-1.5-flash", GoogleProvider.MODELS)
        self.assertIn("gemini-1.0-pro", GoogleProvider.MODELS)


class TestLLMFactory(unittest.TestCase):
    """Tests for LLMFactory."""

    def test_create_mock_provider(self):
        """Test creating mock provider."""
        config = LLMConfig(provider=LLMProviderType.MOCK)
        provider = LLMFactory.create(config)

        self.assertIsInstance(provider, MockProvider)
        self.assertTrue(provider.is_available)

    def test_create_anthropic_provider(self):
        """Test creating Anthropic provider."""
        config = LLMConfig(
            provider=LLMProviderType.ANTHROPIC,
            api_key="test-key",
        )

        with patch.object(AnthropicProvider, "_setup_client", lambda self: None):
            provider = LLMFactory.create(config)

        self.assertIsInstance(provider, AnthropicProvider)

    def test_create_openai_provider(self):
        """Test creating OpenAI provider."""
        config = LLMConfig(
            provider=LLMProviderType.OPENAI,
            api_key="test-key",
        )

        with patch.object(OpenAIProvider, "_setup_client", lambda self: None):
            provider = LLMFactory.create(config)

        self.assertIsInstance(provider, OpenAIProvider)

    def test_create_google_provider(self):
        """Test creating Google provider."""
        config = LLMConfig(
            provider=LLMProviderType.GOOGLE,
            api_key="test-key",
        )

        with patch.object(GoogleProvider, "_setup_client", lambda self: None):
            provider = LLMFactory.create(config)

        self.assertIsInstance(provider, GoogleProvider)

    def test_from_env_with_global_config(self):
        """Test creating provider from global environment config."""
        env_vars = {
            "LLM_PROVIDER": "mock",
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GOOGLE_API_KEY": "",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            provider = LLMFactory.from_env()

        self.assertIsInstance(provider, MockProvider)

    def test_from_env_with_agent_config(self):
        """Test creating provider from agent-specific environment config."""
        env_vars = {
            "ROOT_CAUSE_ANALYZER_LLM_ENABLED": "true",
            "ROOT_CAUSE_ANALYZER_LLM_PROVIDER": "mock",
            "LLM_PROVIDER": "anthropic",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            provider = LLMFactory.from_env("root_cause_analyzer")

        self.assertIsInstance(provider, MockProvider)

    def test_from_env_no_agent_config_returns_none(self):
        """Test that agent without config returns None when fallback disabled."""
        env_vars = {
            "LLM_PROVIDER": "anthropic",
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GOOGLE_API_KEY": "",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            # No agent-specific config, and global anthropic has no key
            provider = LLMFactory.from_env("evidence_collector", fallback_to_mock=False)

        # Should return None since no valid provider available and fallback disabled
        self.assertIsNone(provider)

    def test_create_best_available_with_mock(self):
        """Test best available falls back to mock when no API keys."""
        env_vars = {
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GOOGLE_API_KEY": "",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            provider = LLMFactory.create_best_available()

        self.assertIsInstance(provider, MockProvider)

    def test_list_available_providers(self):
        """Test listing available providers."""
        env_vars = {
            "ANTHROPIC_API_KEY": "test-key",
            "OPENAI_API_KEY": "",
            "GOOGLE_API_KEY": "",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            available = LLMFactory.list_available_providers()

        self.assertTrue(available["anthropic"])
        self.assertFalse(available["openai"])
        self.assertFalse(available["google"])
        self.assertTrue(available["mock"])

    def test_get_provider_info(self):
        """Test getting provider information."""
        info = LLMFactory.get_provider_info(LLMProviderType.ANTHROPIC)

        self.assertEqual(info["name"], "anthropic")
        self.assertEqual(info["env_key"], "ANTHROPIC_API_KEY")
        self.assertEqual(info["default_model"], "claude-sonnet-4-20250514")

    def test_create_for_agent_fallback_chain(self):
        """Test agent provider creation with fallback chain."""
        env_vars = {
            "TIMELINE_BUILDER_LLM_ENABLED": "false",
            "LLM_PROVIDER": "mock",
            "ANTHROPIC_API_KEY": "",
            "OPENAI_API_KEY": "",
            "GOOGLE_API_KEY": "",
        }

        with patch.dict(os.environ, env_vars, clear=False):
            provider = LLMFactory.create_for_agent(
                "timeline_builder",
                global_provider="mock",
                fallback_to_mock=True,
            )

        self.assertIsInstance(provider, MockProvider)


class TestProviderIntegration(unittest.TestCase):
    """Integration tests for provider functionality."""

    def test_mock_provider_full_workflow(self):
        """Test complete workflow with mock provider."""
        config = LLMConfig(
            provider=LLMProviderType.MOCK,
            cache_enabled=False,
        )
        provider = MockProvider(config)

        # Test root cause analysis
        hypotheses = asyncio.run(
            provider.analyze_json_list("Generate root cause hypotheses")
        )
        self.assertIsInstance(hypotheses, list)
        self.assertGreater(len(hypotheses), 0)

        # Test correlation analysis
        correlations = asyncio.run(
            provider.analyze_json("Find cascade correlations")
        )
        self.assertIn("cascade_chain", correlations)

        # Test Five Whys
        five_whys = asyncio.run(
            provider.analyze_json("Perform five whys analysis")
        )
        self.assertIn("whys", five_whys)
        self.assertIn("root_cause", five_whys)

    def test_factory_to_provider_workflow(self):
        """Test factory creates working provider."""
        config = LLMConfig(provider=LLMProviderType.MOCK)
        provider = LLMFactory.create(config)

        response = asyncio.run(provider.complete("Test prompt"))

        self.assertIsInstance(response, LLMResponse)
        self.assertEqual(response.provider, "mock")


def run_tests():
    """Run all tests."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestLLMConfig))
    suite.addTests(loader.loadTestsFromTestCase(TestLLMResponse))
    suite.addTests(loader.loadTestsFromTestCase(TestMockProvider))
    suite.addTests(loader.loadTestsFromTestCase(TestBaseLLMProviderCaching))
    suite.addTests(loader.loadTestsFromTestCase(TestBaseLLMProviderJSONParsing))
    suite.addTests(loader.loadTestsFromTestCase(TestAnthropicProvider))
    suite.addTests(loader.loadTestsFromTestCase(TestOpenAIProvider))
    suite.addTests(loader.loadTestsFromTestCase(TestGoogleProvider))
    suite.addTests(loader.loadTestsFromTestCase(TestLLMFactory))
    suite.addTests(loader.loadTestsFromTestCase(TestProviderIntegration))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
