"""Configuration management for the incident investigation system."""

import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class AgentLLMConfig:
    """LLM configuration for a specific agent.

    Allows each agent to have its own LLM provider and model settings,
    enabling specialized models for different tasks.

    Attributes:
        enabled: Whether LLM is enabled for this agent
        provider: LLM provider (anthropic, openai, google, mock)
        model: Specific model to use (optional, uses provider default)
        api_key: Override API key (optional, uses global key)
        temperature: Sampling temperature (0.0-1.0)
        max_tokens: Maximum tokens in response
    """

    enabled: bool = False
    provider: Optional[str] = None  # anthropic, openai, google, mock
    model: Optional[str] = None
    api_key: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2000

    @classmethod
    def from_env(cls, agent_name: str) -> 'AgentLLMConfig':
        """Create agent LLM config from environment variables.

        Environment variable pattern:
        - {AGENT_NAME}_LLM_ENABLED=true
        - {AGENT_NAME}_LLM_PROVIDER=openai
        - {AGENT_NAME}_LLM_MODEL=gpt-4o
        - {AGENT_NAME}_LLM_TEMPERATURE=0.7
        - {AGENT_NAME}_LLM_MAX_TOKENS=2000

        Args:
            agent_name: Name of the agent (e.g., "evidence_collector")

        Returns:
            AgentLLMConfig instance
        """
        prefix = agent_name.upper().replace("-", "_")

        enabled_str = os.getenv(f"{prefix}_LLM_ENABLED", "false")
        enabled = enabled_str.lower() in ("true", "1", "yes")

        provider = os.getenv(f"{prefix}_LLM_PROVIDER")
        model = os.getenv(f"{prefix}_LLM_MODEL")
        api_key = os.getenv(f"{prefix}_API_KEY")

        temperature_str = os.getenv(f"{prefix}_LLM_TEMPERATURE", "0.7")
        try:
            temperature = float(temperature_str)
        except ValueError:
            temperature = 0.7

        max_tokens_str = os.getenv(f"{prefix}_LLM_MAX_TOKENS", "2000")
        try:
            max_tokens = int(max_tokens_str)
        except ValueError:
            max_tokens = 2000

        return cls(
            enabled=enabled,
            provider=provider,
            model=model,
            api_key=api_key,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "enabled": self.enabled,
            "provider": self.provider,
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }


@dataclass
class Config:
    """System configuration.

    Attributes:
        log_level: Logging level
        orchestrator_name: Name of orchestrator agent
        evidence_collector_name: Name of evidence collector agent
        timeline_builder_name: Name of timeline builder agent
        root_cause_analyzer_name: Name of root cause analyzer agent
        documentation_generator_name: Name of documentation generator agent
        output_dir: Directory for output files
        agent_shutdown_timeout: Timeout for agent shutdown in seconds
        global_llm_provider: Default LLM provider for all agents
        evidence_collector_llm: LLM config for evidence collector
        timeline_builder_llm: LLM config for timeline builder
        root_cause_analyzer_llm: LLM config for root cause analyzer
        learning_agent_llm: LLM config for learning agent
        documentation_generator_llm: LLM config for documentation generator
    """

    # Logging
    log_level: int = logging.INFO

    # Agent names
    orchestrator_name: str = "Orchestrator"
    evidence_collector_name: str = "EvidenceCollector"
    timeline_builder_name: str = "TimelineBuilder"
    root_cause_analyzer_name: str = "RootCauseAnalyzer"
    documentation_generator_name: str = "DocumentationGenerator"

    # Output
    output_dir: str = "."

    # Timeouts (in seconds)
    agent_shutdown_timeout: float = 5.0

    # Global LLM settings
    global_llm_provider: str = "google"

    # Per-agent LLM configuration
    evidence_collector_llm: Optional[AgentLLMConfig] = None
    timeline_builder_llm: Optional[AgentLLMConfig] = None
    root_cause_analyzer_llm: Optional[AgentLLMConfig] = None
    learning_agent_llm: Optional[AgentLLMConfig] = None
    documentation_generator_llm: Optional[AgentLLMConfig] = None

    @classmethod
    def from_dict(cls, config_dict: dict) -> 'Config':
        """Create config from dictionary.

        Args:
            config_dict: Configuration dictionary

        Returns:
            Config instance
        """
        # Handle nested AgentLLMConfig objects
        processed = config_dict.copy()

        llm_fields = [
            'evidence_collector_llm',
            'timeline_builder_llm',
            'root_cause_analyzer_llm',
            'learning_agent_llm',
            'documentation_generator_llm',
        ]

        for field_name in llm_fields:
            if field_name in processed and isinstance(processed[field_name], dict):
                processed[field_name] = AgentLLMConfig(**processed[field_name])

        return cls(**processed)

    @classmethod
    def from_env(cls) -> 'Config':
        """Create config from environment variables.

        Reads global and per-agent LLM configuration from environment.

        Returns:
            Config instance with environment-based settings
        """
        # Global LLM provider
        global_provider = os.getenv("LLM_PROVIDER", "google")

        # Per-agent LLM configs
        evidence_collector_llm = AgentLLMConfig.from_env("evidence_collector")
        timeline_builder_llm = AgentLLMConfig.from_env("timeline_builder")
        root_cause_analyzer_llm = AgentLLMConfig.from_env("root_cause_analyzer")
        learning_agent_llm = AgentLLMConfig.from_env("learning_agent")
        documentation_generator_llm = AgentLLMConfig.from_env("documentation_generator")

        return cls(
            global_llm_provider=global_provider,
            evidence_collector_llm=evidence_collector_llm,
            timeline_builder_llm=timeline_builder_llm,
            root_cause_analyzer_llm=root_cause_analyzer_llm,
            learning_agent_llm=learning_agent_llm,
            documentation_generator_llm=documentation_generator_llm,
        )

    def to_dict(self) -> dict:
        """Convert config to dictionary.

        Returns:
            Configuration dictionary
        """
        result = {
            'log_level': self.log_level,
            'orchestrator_name': self.orchestrator_name,
            'evidence_collector_name': self.evidence_collector_name,
            'timeline_builder_name': self.timeline_builder_name,
            'root_cause_analyzer_name': self.root_cause_analyzer_name,
            'documentation_generator_name': self.documentation_generator_name,
            'output_dir': self.output_dir,
            'agent_shutdown_timeout': self.agent_shutdown_timeout,
            'global_llm_provider': self.global_llm_provider,
        }

        # Add per-agent LLM configs if set
        if self.evidence_collector_llm:
            result['evidence_collector_llm'] = self.evidence_collector_llm.to_dict()
        if self.timeline_builder_llm:
            result['timeline_builder_llm'] = self.timeline_builder_llm.to_dict()
        if self.root_cause_analyzer_llm:
            result['root_cause_analyzer_llm'] = self.root_cause_analyzer_llm.to_dict()
        if self.learning_agent_llm:
            result['learning_agent_llm'] = self.learning_agent_llm.to_dict()
        if self.documentation_generator_llm:
            result['documentation_generator_llm'] = self.documentation_generator_llm.to_dict()

        return result

    def get_agent_llm_config(self, agent_name: str) -> Optional[AgentLLMConfig]:
        """Get LLM configuration for a specific agent.

        Args:
            agent_name: Name of the agent

        Returns:
            AgentLLMConfig or None
        """
        config_map = {
            'evidence_collector': self.evidence_collector_llm,
            'evidencecollector': self.evidence_collector_llm,
            'timeline_builder': self.timeline_builder_llm,
            'timelinebuilder': self.timeline_builder_llm,
            'root_cause_analyzer': self.root_cause_analyzer_llm,
            'rootcauseanalyzer': self.root_cause_analyzer_llm,
            'learning_agent': self.learning_agent_llm,
            'learningagent': self.learning_agent_llm,
            'documentation_generator': self.documentation_generator_llm,
            'documentationgenerator': self.documentation_generator_llm,
        }

        return config_map.get(agent_name.lower().replace("-", "_"))


# Default configuration
DEFAULT_CONFIG = Config()
