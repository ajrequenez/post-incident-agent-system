"""Abstract base class for LLM providers.

This module defines the interface that all LLM providers must implement,
ensuring consistent behavior across different AI services.
"""

import hashlib
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional


class LLMProviderType(Enum):
    """Supported LLM provider types."""

    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    MOCK = "mock"


@dataclass
class LLMConfig:
    """Configuration for an LLM provider.

    Attributes:
        provider: The LLM provider type
        api_key: API key for authentication (optional, can use env var)
        model: Specific model to use (optional, uses provider default)
        temperature: Sampling temperature (0.0-1.0)
        max_tokens: Maximum tokens in response
        cache_enabled: Whether to cache responses
        cache_dir: Directory for response cache
        timeout: Request timeout in seconds
        extra_params: Additional provider-specific parameters
    """

    provider: LLMProviderType
    api_key: Optional[str] = None
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000
    cache_enabled: bool = True
    cache_dir: str = ".llm_cache"
    timeout: int = 60
    extra_params: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.temperature < 0.0 or self.temperature > 1.0:
            raise ValueError("Temperature must be between 0.0 and 1.0")
        if self.max_tokens < 1:
            raise ValueError("max_tokens must be positive")


@dataclass
class LLMResponse:
    """Response from an LLM provider.

    Attributes:
        content: The generated text content
        model: The model that generated the response
        provider: The provider that generated the response
        usage: Token usage statistics
        cached: Whether this response was served from cache
        latency_ms: Response latency in milliseconds
        raw_response: The raw response from the provider (for debugging)
    """

    content: str
    model: str
    provider: str
    usage: Dict[str, int] = field(default_factory=dict)
    cached: bool = False
    latency_ms: float = 0.0
    raw_response: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert response to dictionary."""
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider,
            "usage": self.usage,
            "cached": self.cached,
            "latency_ms": self.latency_ms,
        }


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers.

    All LLM provider implementations must inherit from this class
    and implement the abstract methods.

    Attributes:
        config: Provider configuration
        cache_dir: Path to cache directory
    """

    def __init__(self, config: LLMConfig):
        """Initialize the LLM provider.

        Args:
            config: Provider configuration
        """
        self.config = config
        self.cache_dir = Path(config.cache_dir)

        if config.cache_enabled:
            self.cache_dir.mkdir(exist_ok=True)

        self._client = None
        self._setup_client()

    @abstractmethod
    def _setup_client(self) -> None:
        """Initialize the provider-specific client.

        This method should set up the SDK client and handle
        any provider-specific initialization.
        """
        pass

    @abstractmethod
    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        """Generate a completion for the given prompt.

        Args:
            prompt: The input prompt
            **kwargs: Additional provider-specific parameters

        Returns:
            LLMResponse with the generated content
        """
        pass

    @property
    @abstractmethod
    def default_model(self) -> str:
        """Return the default model for this provider."""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider name."""
        pass

    @property
    def model(self) -> str:
        """Return the configured model or default."""
        return self.config.model or self.default_model

    @property
    def is_available(self) -> bool:
        """Check if the provider is available (client initialized)."""
        return self._client is not None

    async def analyze_json(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate a completion and parse as JSON.

        Args:
            prompt: The input prompt (should request JSON output)
            **kwargs: Additional provider-specific parameters

        Returns:
            Parsed JSON response as dictionary

        Raises:
            ValueError: If the response cannot be parsed as JSON
        """
        response = await self.complete(prompt, **kwargs)
        return self._parse_json_response(response.content)

    async def analyze_json_list(self, prompt: str, **kwargs) -> List[Dict[str, Any]]:
        """Generate a completion and parse as JSON list.

        Args:
            prompt: The input prompt (should request JSON array output)
            **kwargs: Additional provider-specific parameters

        Returns:
            Parsed JSON response as list of dictionaries

        Raises:
            ValueError: If the response cannot be parsed as JSON list
        """
        response = await self.complete(prompt, **kwargs)
        result = self._parse_json_response(response.content)

        if isinstance(result, list):
            return result
        elif isinstance(result, dict):
            # Some models wrap arrays in an object
            for key in ["items", "results", "data", "hypotheses", "events"]:
                if key in result and isinstance(result[key], list):
                    return result[key]
            return [result]
        else:
            return []

    def _parse_json_response(self, response: str) -> Any:
        """Parse JSON from LLM response.

        Handles common response formats including markdown code blocks.

        Args:
            response: Raw response text

        Returns:
            Parsed JSON object

        Raises:
            ValueError: If the response cannot be parsed as JSON
        """
        text = response.strip()

        # Try to extract JSON from markdown code blocks
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end > start:
                text = text[start:end].strip()

        # Try to find JSON object or array
        if not text.startswith(("{", "[")):
            # Look for first { or [
            obj_start = text.find("{")
            arr_start = text.find("[")

            if obj_start >= 0 and (arr_start < 0 or obj_start < arr_start):
                text = text[obj_start:]
            elif arr_start >= 0:
                text = text[arr_start:]

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse JSON response: {e}\nResponse: {text[:500]}...")

    def _get_cache_key(self, prompt: str, **kwargs) -> str:
        """Generate a cache key for a prompt.

        Args:
            prompt: The input prompt
            **kwargs: Additional parameters that affect the response

        Returns:
            SHA-256 hash as cache key
        """
        cache_data = {
            "provider": self.provider_name,
            "model": self.model,
            "prompt": prompt,
            "temperature": self.config.temperature,
            **{k: v for k, v in kwargs.items() if k not in ["timeout"]},
        }
        content = json.dumps(cache_data, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()

    def _get_cached_response(self, cache_key: str) -> Optional[LLMResponse]:
        """Retrieve cached response if available and not expired.

        Args:
            cache_key: Cache key

        Returns:
            Cached LLMResponse or None
        """
        if not self.config.cache_enabled:
            return None

        cache_file = self.cache_dir / f"{cache_key}.json"

        if not cache_file.exists():
            return None

        try:
            with open(cache_file, "r") as f:
                cached = json.load(f)

            # Check if cache is less than 24 hours old
            cache_time = datetime.fromisoformat(cached["timestamp"])
            age = (datetime.utcnow() - cache_time).total_seconds()

            if age >= 86400:  # 24 hours
                return None

            return LLMResponse(
                content=cached["response"]["content"],
                model=cached["response"]["model"],
                provider=cached["response"]["provider"],
                usage=cached["response"].get("usage", {}),
                cached=True,
                latency_ms=0.0,
            )
        except (json.JSONDecodeError, KeyError, ValueError):
            return None

    def _cache_response(self, cache_key: str, response: LLMResponse) -> None:
        """Cache a response.

        Args:
            cache_key: Cache key
            response: Response to cache
        """
        if not self.config.cache_enabled:
            return

        cache_file = self.cache_dir / f"{cache_key}.json"

        try:
            with open(cache_file, "w") as f:
                json.dump(
                    {
                        "timestamp": datetime.utcnow().isoformat(),
                        "response": response.to_dict(),
                    },
                    f,
                )
        except Exception:
            pass  # Silently fail on cache write errors

    def get_stats(self) -> Dict[str, Any]:
        """Get provider statistics.

        Returns:
            Dictionary with provider stats
        """
        return {
            "provider": self.provider_name,
            "model": self.model,
            "available": self.is_available,
            "cache_enabled": self.config.cache_enabled,
        }
