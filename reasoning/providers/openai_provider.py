"""OpenAI GPT LLM provider implementation."""

import asyncio
import os
import time
from typing import Any, Dict, Optional

from reasoning.providers.base_provider import BaseLLMProvider, LLMConfig, LLMResponse


class OpenAIProvider(BaseLLMProvider):
    """LLM provider for OpenAI GPT models.

    Supports GPT-4o, GPT-4 Turbo, GPT-4, and GPT-3.5 Turbo models.

    Default model: gpt-4o
    """

    # Available models with their characteristics
    MODELS = {
        "gpt-4o": {
            "name": "GPT-4o",
            "context_window": 128000,
            "output_tokens": 16384,
            "description": "Most capable model, multimodal",
        },
        "gpt-4o-mini": {
            "name": "GPT-4o Mini",
            "context_window": 128000,
            "output_tokens": 16384,
            "description": "Smaller, faster, cheaper GPT-4o variant",
        },
        "gpt-4-turbo": {
            "name": "GPT-4 Turbo",
            "context_window": 128000,
            "output_tokens": 4096,
            "description": "GPT-4 Turbo with vision",
        },
        "gpt-4": {
            "name": "GPT-4",
            "context_window": 8192,
            "output_tokens": 4096,
            "description": "Original GPT-4",
        },
        "gpt-3.5-turbo": {
            "name": "GPT-3.5 Turbo",
            "context_window": 16385,
            "output_tokens": 4096,
            "description": "Fast and cost-effective",
        },
    }

    @property
    def default_model(self) -> str:
        """Return the default OpenAI model."""
        return "gpt-4o"

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "openai"

    def _setup_client(self) -> None:
        """Initialize the OpenAI client."""
        api_key = self.config.api_key or os.getenv("OPENAI_API_KEY")
        org_id = self.config.extra_params.get("org_id") or os.getenv("OPENAI_ORG_ID")

        if not api_key:
            self._client = None
            return

        try:
            from openai import OpenAI

            client_kwargs = {"api_key": api_key}
            if org_id:
                client_kwargs["organization"] = org_id

            self._client = OpenAI(**client_kwargs)
        except ImportError:
            print("Warning: openai library not installed. Run: pip install openai")
            self._client = None
        except Exception as e:
            print(f"Warning: Failed to initialize OpenAI client: {e}")
            self._client = None

    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        """Generate a completion using OpenAI GPT.

        Args:
            prompt: The input prompt
            **kwargs: Additional parameters:
                - system: System prompt (optional)
                - max_tokens: Override max tokens
                - temperature: Override temperature
                - response_format: JSON mode if {"type": "json_object"}

        Returns:
            LLMResponse with the generated content

        Raises:
            RuntimeError: If the client is not initialized
        """
        if not self._client:
            raise RuntimeError(
                "OpenAI client not initialized. "
                "Ensure OPENAI_API_KEY is set and openai library is installed."
            )

        # Check cache first
        cache_key = self._get_cache_key(prompt, **kwargs)
        cached = self._get_cached_response(cache_key)
        if cached:
            return cached

        # Prepare request parameters
        max_tokens = kwargs.get("max_tokens", self.config.max_tokens)
        temperature = kwargs.get("temperature", self.config.temperature)
        system = kwargs.get("system", "You are a helpful assistant.")
        response_format = kwargs.get("response_format")

        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ]

        start_time = time.time()

        try:
            # Run synchronous API call in thread pool
            response = await asyncio.to_thread(
                self._call_api,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                response_format=response_format,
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
            raise RuntimeError(f"OpenAI API call failed: {e}")

    def _call_api(
        self,
        messages: list,
        max_tokens: int,
        temperature: float,
        response_format: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Make synchronous API call to OpenAI.

        Args:
            messages: List of message dicts
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            response_format: Optional response format (e.g., {"type": "json_object"})

        Returns:
            Dictionary with content and usage
        """
        kwargs = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if response_format:
            kwargs["response_format"] = response_format

        response = self._client.chat.completions.create(**kwargs)

        return {
            "content": response.choices[0].message.content,
            "usage": {
                "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
            "raw": {
                "id": response.id,
                "model": response.model,
                "finish_reason": response.choices[0].finish_reason,
            },
        }

    async def analyze_json(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate a completion and parse as JSON.

        OpenAI supports native JSON mode which ensures valid JSON output.

        Args:
            prompt: The input prompt (should mention JSON in the prompt)
            **kwargs: Additional provider-specific parameters

        Returns:
            Parsed JSON response as dictionary
        """
        # Use JSON mode for more reliable JSON output
        if "response_format" not in kwargs:
            kwargs["response_format"] = {"type": "json_object"}

        # Ensure the prompt mentions JSON (required for JSON mode)
        if "json" not in prompt.lower():
            prompt = prompt + "\n\nRespond with valid JSON."

        response = await self.complete(prompt, **kwargs)
        return self._parse_json_response(response.content)

    def get_stats(self) -> Dict[str, Any]:
        """Get provider statistics including available models."""
        stats = super().get_stats()
        stats["available_models"] = list(self.MODELS.keys())
        stats["model_info"] = self.MODELS.get(self.model, {})
        return stats
