"""Anthropic Claude LLM provider implementation."""

import asyncio
import os
import time
from typing import Any, Dict, Optional

from reasoning.providers.base_provider import BaseLLMProvider, LLMConfig, LLMResponse


class AnthropicProvider(BaseLLMProvider):
    """LLM provider for Anthropic Claude models.

    Supports Claude Sonnet, Opus, and Haiku models via the Anthropic API.

    Default model: claude-sonnet-4-20250514
    """

    # Available models with their characteristics
    MODELS = {
        "claude-sonnet-4-20250514": {
            "name": "Claude Sonnet 4",
            "context_window": 200000,
            "output_tokens": 8192,
        },
        "claude-opus-4-20250514": {
            "name": "Claude Opus 4",
            "context_window": 200000,
            "output_tokens": 8192,
        },
        "claude-3-5-sonnet-20241022": {
            "name": "Claude 3.5 Sonnet",
            "context_window": 200000,
            "output_tokens": 8192,
        },
        "claude-3-5-haiku-20241022": {
            "name": "Claude 3.5 Haiku",
            "context_window": 200000,
            "output_tokens": 8192,
        },
    }

    @property
    def default_model(self) -> str:
        """Return the default Anthropic model."""
        return "claude-sonnet-4-20250514"

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "anthropic"

    def _setup_client(self) -> None:
        """Initialize the Anthropic client."""
        api_key = self.config.api_key or os.getenv("ANTHROPIC_API_KEY")

        if not api_key:
            self._client = None
            return

        try:
            from anthropic import Anthropic

            self._client = Anthropic(api_key=api_key)
        except ImportError:
            print("Warning: anthropic library not installed. Run: pip install anthropic")
            self._client = None
        except Exception as e:
            print(f"Warning: Failed to initialize Anthropic client: {e}")
            self._client = None

    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        """Generate a completion using Anthropic Claude.

        Args:
            prompt: The input prompt
            **kwargs: Additional parameters:
                - system: System prompt (optional)
                - max_tokens: Override max tokens
                - temperature: Override temperature

        Returns:
            LLMResponse with the generated content

        Raises:
            RuntimeError: If the client is not initialized
        """
        if not self._client:
            raise RuntimeError(
                "Anthropic client not initialized. "
                "Ensure ANTHROPIC_API_KEY is set and anthropic library is installed."
            )

        # Check cache first
        cache_key = self._get_cache_key(prompt, **kwargs)
        cached = self._get_cached_response(cache_key)
        if cached:
            return cached

        # Prepare request parameters
        max_tokens = kwargs.get("max_tokens", self.config.max_tokens)
        temperature = kwargs.get("temperature", self.config.temperature)
        system = kwargs.get("system")

        messages = [{"role": "user", "content": prompt}]

        start_time = time.time()

        try:
            # Run synchronous API call in thread pool
            response = await asyncio.to_thread(
                self._call_api,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system,
            )

            latency_ms = (time.time() - start_time) * 1000

            llm_response = LLMResponse(
                content=response["content"],
                model=self.model,
                provider=self.provider_name,
                usage=response.get("usage", {}),
                cached=False,
                latency_ms=latency_ms,
                raw_response=response.get("raw"),
            )

            # Cache the response
            self._cache_response(cache_key, llm_response)

            return llm_response

        except Exception as e:
            raise RuntimeError(f"Anthropic API call failed: {e}")

    def _call_api(
        self,
        messages: list,
        max_tokens: int,
        temperature: float,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Make synchronous API call to Anthropic.

        Args:
            messages: List of message dicts
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            system: Optional system prompt

        Returns:
            Dictionary with content and usage
        """
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages,
        }

        # Only add temperature if not using default (some models prefer no temperature)
        if temperature != 1.0:
            kwargs["temperature"] = temperature

        if system:
            kwargs["system"] = system

        response = self._client.messages.create(**kwargs)

        return {
            "content": response.content[0].text,
            "usage": {
                "input_tokens": response.usage.input_tokens,
                "output_tokens": response.usage.output_tokens,
            },
            "raw": {
                "id": response.id,
                "model": response.model,
                "stop_reason": response.stop_reason,
            },
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get provider statistics including available models."""
        stats = super().get_stats()
        stats["available_models"] = list(self.MODELS.keys())
        stats["model_info"] = self.MODELS.get(self.model, {})
        return stats
