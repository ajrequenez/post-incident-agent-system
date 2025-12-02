"""Google Gemini LLM provider implementation."""

import asyncio
import os
import time
from typing import Any, Dict, Optional

from reasoning.providers.base_provider import BaseLLMProvider, LLMConfig, LLMResponse


class GoogleProvider(BaseLLMProvider):
    """LLM provider for Google Gemini models.

    Supports Gemini 1.5 Pro, Gemini 1.5 Flash, and Gemini 1.0 Pro models
    via Google AI Studio or Vertex AI.

    Default model: gemini-1.5-pro
    """

    # Available models with their characteristics
    MODELS = {
        "gemini-1.5-pro": {
            "name": "Gemini 1.5 Pro",
            "context_window": 2097152,  # 2M tokens
            "output_tokens": 8192,
            "description": "Most capable Gemini model with long context",
        },
        "gemini-1.5-flash": {
            "name": "Gemini 1.5 Flash",
            "context_window": 1048576,  # 1M tokens
            "output_tokens": 8192,
            "description": "Fast and efficient for high-volume tasks",
        },
        "gemini-1.5-flash-8b": {
            "name": "Gemini 1.5 Flash 8B",
            "context_window": 1048576,
            "output_tokens": 8192,
            "description": "Smallest and fastest Flash variant",
        },
        "gemini-1.0-pro": {
            "name": "Gemini 1.0 Pro",
            "context_window": 32760,
            "output_tokens": 8192,
            "description": "Original Gemini Pro model",
        },
    }

    @property
    def default_model(self) -> str:
        """Return the default Google model."""
        return "gemini-1.5-pro"

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "google"

    def _setup_client(self) -> None:
        """Initialize the Google Generative AI client."""
        api_key = self.config.api_key or os.getenv("GOOGLE_API_KEY")

        if not api_key:
            self._client = None
            return

        try:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            self._client = genai.GenerativeModel(self.model)
            self._genai = genai
        except ImportError:
            print(
                "Warning: google-generativeai library not installed. "
                "Run: pip install google-generativeai"
            )
            self._client = None
        except Exception as e:
            print(f"Warning: Failed to initialize Google Generative AI client: {e}")
            self._client = None

    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        """Generate a completion using Google Gemini.

        Args:
            prompt: The input prompt
            **kwargs: Additional parameters:
                - system: System instruction (optional)
                - max_tokens: Override max tokens (maps to max_output_tokens)
                - temperature: Override temperature

        Returns:
            LLMResponse with the generated content

        Raises:
            RuntimeError: If the client is not initialized
        """
        if not self._client:
            raise RuntimeError(
                "Google Generative AI client not initialized. "
                "Ensure GOOGLE_API_KEY is set and google-generativeai library is installed."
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

        start_time = time.time()

        try:
            # Run API call in thread pool (the library is synchronous)
            response = await asyncio.to_thread(
                self._call_api,
                prompt=prompt,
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
            raise RuntimeError(f"Google Generative AI API call failed: {e}")

    def _call_api(
        self,
        prompt: str,
        max_tokens: int,
        temperature: float,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Make synchronous API call to Google Generative AI.

        Args:
            prompt: The input prompt
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature
            system: Optional system instruction

        Returns:
            Dictionary with content and usage
        """
        # Configure generation parameters
        generation_config = self._genai.GenerationConfig(
            max_output_tokens=max_tokens,
            temperature=temperature,
        )

        # If system instruction is provided, create a new model instance with it
        if system:
            model = self._genai.GenerativeModel(
                self.model,
                system_instruction=system,
            )
        else:
            model = self._client

        response = model.generate_content(
            prompt,
            generation_config=generation_config,
        )

        # Extract text from response
        content = ""
        if response.parts:
            content = response.parts[0].text
        elif hasattr(response, "text"):
            content = response.text

        # Build usage info if available
        usage = {}
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            usage = {
                "input_tokens": getattr(response.usage_metadata, "prompt_token_count", 0),
                "output_tokens": getattr(response.usage_metadata, "candidates_token_count", 0),
                "total_tokens": getattr(response.usage_metadata, "total_token_count", 0),
            }

        return {
            "content": content,
            "usage": usage,
            "raw": {
                "model": self.model,
                "finish_reason": (
                    response.candidates[0].finish_reason.name
                    if response.candidates
                    else None
                ),
            },
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get provider statistics including available models."""
        stats = super().get_stats()
        stats["available_models"] = list(self.MODELS.keys())
        stats["model_info"] = self.MODELS.get(self.model, {})
        return stats
