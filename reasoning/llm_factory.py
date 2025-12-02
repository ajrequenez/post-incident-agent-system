"""Factory for creating LLM providers.

This module provides a factory pattern for instantiating LLM providers
based on configuration, supporting both global and per-agent settings.
"""

import os
from typing import Dict, Optional, Any

from reasoning.providers.base_provider import (
    BaseLLMProvider,
    LLMConfig,
    LLMProviderType,
)
from reasoning.providers.anthropic_provider import AnthropicProvider
from reasoning.providers.openai_provider import OpenAIProvider
from reasoning.providers.google_provider import GoogleProvider
from reasoning.providers.mock_provider import MockProvider


class LLMFactory:
    """Factory for creating LLM providers.

    Supports creating providers from:
    - Explicit LLMConfig objects
    - Environment variables (global or per-agent)
    - Default configurations

    Example usage:
        # From explicit config
        config = LLMConfig(provider=LLMProviderType.OPENAI, api_key="sk-...")
        provider = LLMFactory.create(config)

        # From environment variables for a specific agent
        provider = LLMFactory.from_env("root_cause_analyzer")

        # Get the best available provider
        provider = LLMFactory.create_best_available()
    """

    # Provider class registry
    _PROVIDERS: Dict[LLMProviderType, type] = {
        LLMProviderType.ANTHROPIC: AnthropicProvider,
        LLMProviderType.OPENAI: OpenAIProvider,
        LLMProviderType.GOOGLE: GoogleProvider,
        LLMProviderType.MOCK: MockProvider,
    }

    # Environment variable mappings
    _ENV_KEYS: Dict[LLMProviderType, str] = {
        LLMProviderType.ANTHROPIC: "ANTHROPIC_API_KEY",
        LLMProviderType.OPENAI: "OPENAI_API_KEY",
        LLMProviderType.GOOGLE: "GOOGLE_API_KEY",
    }

    # Default models per provider
    _DEFAULT_MODELS: Dict[LLMProviderType, str] = {
        LLMProviderType.ANTHROPIC: "claude-sonnet-4-20250514",
        LLMProviderType.OPENAI: "gpt-4o",
        LLMProviderType.GOOGLE: "gemini-1.5-pro",
        LLMProviderType.MOCK: "mock-model",
    }

    @classmethod
    def create(cls, config: LLMConfig) -> BaseLLMProvider:
        """Create an LLM provider based on configuration.

        Args:
            config: LLM configuration

        Returns:
            Initialized LLM provider

        Raises:
            ValueError: If the provider type is unknown
        """
        provider_class = cls._PROVIDERS.get(config.provider)

        if provider_class is None:
            raise ValueError(
                f"Unknown provider type: {config.provider}. "
                f"Available: {list(cls._PROVIDERS.keys())}"
            )

        return provider_class(config)

    @classmethod
    def from_env(
        cls,
        agent_name: Optional[str] = None,
        fallback_to_mock: bool = True,
    ) -> Optional[BaseLLMProvider]:
        """Create provider from environment variables.

        Checks for agent-specific configuration first, then falls back
        to global configuration.

        Environment variable patterns:
        - Agent-specific: {AGENT_NAME}_LLM_PROVIDER, {AGENT_NAME}_LLM_MODEL
        - Global: LLM_PROVIDER, plus provider-specific API keys

        Args:
            agent_name: Name of the agent (e.g., "root_cause_analyzer")
            fallback_to_mock: If True, returns MockProvider when no API key is available

        Returns:
            LLM provider or None if not configured

        Example:
            # Environment variables:
            # ROOT_CAUSE_ANALYZER_LLM_PROVIDER=openai
            # ROOT_CAUSE_ANALYZER_LLM_MODEL=gpt-4o
            # OPENAI_API_KEY=sk-...

            provider = LLMFactory.from_env("root_cause_analyzer")
        """
        # Check if agent-specific LLM is enabled
        if agent_name:
            agent_prefix = agent_name.upper().replace("-", "_")
            enabled_key = f"{agent_prefix}_LLM_ENABLED"
            enabled = os.getenv(enabled_key, "").lower() in ("true", "1", "yes")

            if not enabled:
                # Check if there's any agent-specific config at all
                provider_key = f"{agent_prefix}_LLM_PROVIDER"
                if not os.getenv(provider_key):
                    return None

        # Determine provider type
        provider_str = cls._get_provider_string(agent_name)
        if not provider_str:
            return None

        try:
            provider_type = LLMProviderType(provider_str.lower())
        except ValueError:
            print(f"Warning: Unknown LLM provider '{provider_str}'")
            return None

        # Get API key
        api_key = cls._get_api_key(agent_name, provider_type)

        # If no API key and not mock, optionally fall back to mock
        if not api_key and provider_type != LLMProviderType.MOCK:
            if fallback_to_mock:
                print(
                    f"Warning: No API key for {provider_type.value}, "
                    f"using mock provider for {agent_name or 'global'}"
                )
                provider_type = LLMProviderType.MOCK
            else:
                return None

        # Get model override
        model = cls._get_model(agent_name, provider_type)

        # Build config
        config = LLMConfig(
            provider=provider_type,
            api_key=api_key,
            model=model,
        )

        return cls.create(config)

    @classmethod
    def create_best_available(cls) -> BaseLLMProvider:
        """Create the best available provider based on configured API keys.

        Checks for API keys in order of preference:
        1. Anthropic (Claude)
        2. OpenAI (GPT)
        3. Google (Gemini)
        4. Mock (fallback)

        Returns:
            The best available LLM provider
        """
        # Check providers in preference order
        preference_order = [
            LLMProviderType.ANTHROPIC,
            LLMProviderType.OPENAI,
            LLMProviderType.GOOGLE,
        ]

        for provider_type in preference_order:
            env_key = cls._ENV_KEYS.get(provider_type)
            if env_key and os.getenv(env_key):
                config = LLMConfig(
                    provider=provider_type,
                    api_key=os.getenv(env_key),
                )
                provider = cls.create(config)
                if provider.is_available:
                    return provider

        # Fall back to mock
        return cls.create(LLMConfig(provider=LLMProviderType.MOCK))

    @classmethod
    def create_for_agent(
        cls,
        agent_name: str,
        global_provider: Optional[str] = None,
        fallback_to_mock: bool = True,
    ) -> Optional[BaseLLMProvider]:
        """Create provider for a specific agent with fallback chain.

        Fallback chain:
        1. Agent-specific environment config
        2. Global provider parameter
        3. Global environment config
        4. Mock provider (if fallback_to_mock=True)

        Args:
            agent_name: Name of the agent
            global_provider: Optional global provider override
            fallback_to_mock: Whether to fall back to mock

        Returns:
            LLM provider or None
        """
        # Try agent-specific config first
        provider = cls.from_env(agent_name, fallback_to_mock=False)
        if provider and provider.is_available:
            return provider

        # Try global provider override
        if global_provider:
            try:
                provider_type = LLMProviderType(global_provider.lower())
                api_key = os.getenv(cls._ENV_KEYS.get(provider_type, ""))
                if api_key:
                    config = LLMConfig(provider=provider_type, api_key=api_key)
                    provider = cls.create(config)
                    if provider.is_available:
                        return provider
            except ValueError:
                pass

        # Try global environment config
        provider = cls.from_env(None, fallback_to_mock=False)
        if provider and provider.is_available:
            return provider

        # Fall back to mock if requested
        if fallback_to_mock:
            return cls.create(LLMConfig(provider=LLMProviderType.MOCK))

        return None

    @classmethod
    def _get_provider_string(cls, agent_name: Optional[str]) -> Optional[str]:
        """Get provider string from environment.

        Args:
            agent_name: Optional agent name for agent-specific lookup

        Returns:
            Provider string or None
        """
        if agent_name:
            agent_prefix = agent_name.upper().replace("-", "_")
            agent_provider = os.getenv(f"{agent_prefix}_LLM_PROVIDER")
            if agent_provider:
                return agent_provider

        return os.getenv("LLM_PROVIDER", "anthropic")

    @classmethod
    def _get_api_key(
        cls,
        agent_name: Optional[str],
        provider_type: LLMProviderType,
    ) -> Optional[str]:
        """Get API key from environment.

        Args:
            agent_name: Optional agent name for agent-specific lookup
            provider_type: The provider type

        Returns:
            API key or None
        """
        # Check agent-specific API key first
        if agent_name:
            agent_prefix = agent_name.upper().replace("-", "_")
            agent_key = os.getenv(f"{agent_prefix}_API_KEY")
            if agent_key:
                return agent_key

        # Fall back to global API key for provider
        env_key = cls._ENV_KEYS.get(provider_type)
        if env_key:
            return os.getenv(env_key)

        return None

    @classmethod
    def _get_model(
        cls,
        agent_name: Optional[str],
        provider_type: LLMProviderType,
    ) -> Optional[str]:
        """Get model from environment.

        Args:
            agent_name: Optional agent name for agent-specific lookup
            provider_type: The provider type

        Returns:
            Model name or None (uses provider default)
        """
        # Check agent-specific model first
        if agent_name:
            agent_prefix = agent_name.upper().replace("-", "_")
            agent_model = os.getenv(f"{agent_prefix}_LLM_MODEL")
            if agent_model:
                return agent_model

        # Check global model override for provider
        provider_upper = provider_type.value.upper()
        global_model = os.getenv(f"{provider_upper}_MODEL")
        if global_model:
            return global_model

        return None

    @classmethod
    def list_available_providers(cls) -> Dict[str, bool]:
        """List all providers and their availability.

        Returns:
            Dictionary mapping provider names to availability status
        """
        available = {}

        for provider_type in LLMProviderType:
            if provider_type == LLMProviderType.MOCK:
                available[provider_type.value] = True
                continue

            env_key = cls._ENV_KEYS.get(provider_type)
            has_key = bool(env_key and os.getenv(env_key))
            available[provider_type.value] = has_key

        return available

    @classmethod
    def get_provider_info(cls, provider_type: LLMProviderType) -> Dict[str, Any]:
        """Get information about a provider.

        Args:
            provider_type: The provider type

        Returns:
            Dictionary with provider information
        """
        return {
            "name": provider_type.value,
            "env_key": cls._ENV_KEYS.get(provider_type, "N/A"),
            "default_model": cls._DEFAULT_MODELS.get(provider_type, "unknown"),
            "available": (
                provider_type == LLMProviderType.MOCK
                or bool(os.getenv(cls._ENV_KEYS.get(provider_type, "")))
            ),
        }
