"""Reasoning package for LLM-powered analysis."""

from .llm_analyzer import LLMAnalyzer
from .ollama_manager import OllamaManager, TaskType, ModelResponse
from .ollama_prompts import OllamaPrompts, PromptStyle

# Conditional imports for modules with external dependencies
try:
    from .offline_embeddings import OfflineEmbeddings, SimilarityResult
    _HAS_NUMPY = True
except ImportError:
    OfflineEmbeddings = None
    SimilarityResult = None
    _HAS_NUMPY = False

from .hybrid_analyzer import HybridAnalyzer, AnalysisBackend

# Provider interface exports
from .providers import (
    BaseLLMProvider,
    LLMConfig,
    LLMProviderType,
    LLMResponse,
    AnthropicProvider,
    OpenAIProvider,
    GoogleProvider,
    MockProvider,
)
from .llm_factory import LLMFactory

__all__ = [
    'LLMAnalyzer',
    'OllamaManager',
    'TaskType',
    'ModelResponse',
    'OllamaPrompts',
    'PromptStyle',
    'OfflineEmbeddings',
    'SimilarityResult',
    'HybridAnalyzer',
    'AnalysisBackend',
    # Provider interface
    'BaseLLMProvider',
    'LLMConfig',
    'LLMProviderType',
    'LLMResponse',
    'AnthropicProvider',
    'OpenAIProvider',
    'GoogleProvider',
    'MockProvider',
    'LLMFactory',
]
