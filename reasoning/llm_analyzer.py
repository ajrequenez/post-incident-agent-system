"""LLM-powered incident analysis using multiple provider backends.

This module provides the LLMAnalyzer class which wraps the unified provider
interface to provide incident analysis capabilities. It supports multiple
LLM providers (Anthropic, OpenAI, Google, Mock) through the provider abstraction.
"""

import asyncio
import json
import os
from typing import Dict, List, Any, Optional

from reasoning.providers.base_provider import (
    BaseLLMProvider,
    LLMConfig,
    LLMProviderType,
)
from reasoning.llm_factory import LLMFactory


class LLMAnalyzer:
    """Intelligent incident analyzer using LLM providers.

    Provides advanced analysis capabilities including root cause hypothesis generation,
    event correlation, Five Whys analysis, and hypothesis scoring.

    This class wraps the unified provider interface to maintain backward compatibility
    while supporting multiple LLM backends.

    Attributes:
        provider: The LLM provider instance
        use_mock: Whether using mock responses (for backward compatibility)
    """

    # Prompt templates for different analysis types
    ROOT_CAUSE_PROMPT = """You are an expert SRE analyzing a production incident. Based on the evidence below, generate 3-5 hypotheses for the root cause.

For each hypothesis:
1. Provide a clear, specific root cause statement
2. List supporting evidence from the data
3. Identify contradicting evidence (if any)
4. Estimate confidence (0.0 to 1.0)

Evidence:
{evidence_summary}

Logs (sample):
{logs_sample}

Metrics anomalies:
{anomalies}

Alerts:
{alerts}

Return your analysis as a JSON array with this structure:
[
  {{
    "hypothesis": "Clear statement of the root cause",
    "supporting_evidence": ["evidence point 1", "evidence point 2"],
    "contradicting_evidence": ["any contradictions"],
    "confidence": 0.85,
    "reasoning": "Why this hypothesis is likely"
  }}
]

Focus on technical accuracy and evidence-based reasoning. Be specific about technical details."""

    CORRELATION_PROMPT = """You are analyzing event timelines to find causal relationships. Examine these events and identify:

1. Cascade effects (A caused B caused C)
2. The triggering event (first event that started the chain)
3. Correlation vs causation (distinguish between them)
4. Unusual patterns compared to normal operation

Events (chronological):
{events}

Deployment history:
{deployments}

Metric trends:
{metrics_summary}

Return your analysis as JSON:
{{
  "cascade_chain": [
    {{"event": "description", "timestamp": "ISO timestamp", "caused_by": "previous event or null"}}
  ],
  "triggering_event": {{
    "event": "description",
    "timestamp": "ISO timestamp",
    "confidence": 0.9,
    "reasoning": "why this is the trigger"
  }},
  "correlations": [
    {{
      "event_a": "description",
      "event_b": "description",
      "relationship": "causal|correlated|coincidental",
      "confidence": 0.8,
      "reasoning": "explanation"
    }}
  ],
  "unusual_patterns": ["pattern 1", "pattern 2"]
}}

Be precise about causality vs correlation. Look for timing patterns."""

    FIVE_WHYS_PROMPT = """Perform a Five Whys root cause analysis on this problem statement.

Problem: {problem}

Context:
{context}

For each "why", provide:
1. The question being asked
2. The answer based on evidence
3. Supporting evidence from the incident data

Return as JSON:
{{
  "problem_statement": "the initial problem",
  "whys": [
    {{
      "question": "Why did X happen?",
      "answer": "Because Y",
      "evidence": ["supporting fact 1", "supporting fact 2"],
      "depth": 1
    }}
  ],
  "root_cause": "The fundamental root cause identified",
  "confidence": 0.85
}}

Continue asking "why" until you reach a fundamental root cause (typically 5 levels deep)."""

    HYPOTHESIS_SCORING_PROMPT = """Score this hypothesis against the available evidence.

Hypothesis: {hypothesis}

Evidence:
{evidence}

Evaluate based on:
1. Evidence support (how much evidence supports this?)
2. Evidence contradiction (does any evidence contradict this?)
3. Completeness (does this explain all symptoms?)
4. Plausibility (is this technically feasible?)
5. Precedent (has this happened before in similar systems?)

Return as JSON:
{{
  "score": 0.85,
  "breakdown": {{
    "evidence_support": 0.9,
    "evidence_contradiction": 0.1,
    "completeness": 0.8,
    "plausibility": 0.95,
    "precedent": 0.7
  }},
  "supporting_points": ["point 1", "point 2"],
  "concerns": ["concern 1"],
  "recommendation": "accept|investigate_further|reject"
}}"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        cache_dir: str = ".llm_cache",
        provider: Optional[BaseLLMProvider] = None,
        provider_type: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """Initialize the LLM analyzer.

        Args:
            api_key: API key for the provider (defaults to env var based on provider)
            cache_dir: Directory for caching API responses
            provider: Optional pre-configured provider instance
            provider_type: Provider type string (anthropic, openai, google, mock)
            model: Optional model override

        Example usage:
            # Legacy usage (backward compatible)
            analyzer = LLMAnalyzer()

            # With explicit provider type
            analyzer = LLMAnalyzer(provider_type="openai", model="gpt-4o")

            # With pre-configured provider
            provider = LLMFactory.create(config)
            analyzer = LLMAnalyzer(provider=provider)
        """
        if provider:
            # Use provided provider instance
            self.provider = provider
        else:
            # Create provider from configuration
            self.provider = self._create_provider(
                api_key=api_key,
                cache_dir=cache_dir,
                provider_type=provider_type,
                model=model,
            )

        # Backward compatibility attributes
        self.use_mock = not self.provider.is_available or isinstance(
            self.provider, type(LLMFactory.create(LLMConfig(provider=LLMProviderType.MOCK)))
        )
        self.client = self.provider._client if hasattr(self.provider, '_client') else None

    def _create_provider(
        self,
        api_key: Optional[str],
        cache_dir: str,
        provider_type: Optional[str],
        model: Optional[str],
    ) -> BaseLLMProvider:
        """Create an LLM provider based on configuration.

        Args:
            api_key: API key for the provider
            cache_dir: Cache directory
            provider_type: Provider type string
            model: Model name

        Returns:
            Configured LLM provider
        """
        # Determine provider type
        if provider_type:
            try:
                ptype = LLMProviderType(provider_type.lower())
            except ValueError:
                print(f"Warning: Unknown provider type '{provider_type}', using mock")
                ptype = LLMProviderType.MOCK
        else:
            # Default to anthropic for backward compatibility, or mock if no key
            ptype = LLMProviderType(os.getenv("LLM_PROVIDER", "anthropic").lower())

        # Get API key from parameter or environment
        if not api_key:
            env_keys = {
                LLMProviderType.ANTHROPIC: "ANTHROPIC_API_KEY",
                LLMProviderType.OPENAI: "OPENAI_API_KEY",
                LLMProviderType.GOOGLE: "GOOGLE_API_KEY",
            }
            api_key = os.getenv(env_keys.get(ptype, ""))

        # If no API key and not mock, fall back to mock
        if not api_key and ptype != LLMProviderType.MOCK:
            print(f"Warning: No API key for {ptype.value}, using mock provider")
            ptype = LLMProviderType.MOCK

        config = LLMConfig(
            provider=ptype,
            api_key=api_key,
            model=model,
            cache_dir=cache_dir,
        )

        return LLMFactory.create(config)

    def analyze_root_cause(self, evidence: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate root cause hypotheses from evidence.

        Args:
            evidence: Evidence dictionary with logs, metrics, alerts, etc.

        Returns:
            List of hypotheses with confidence scores
        """
        # Prepare evidence summary
        evidence_summary = self._format_evidence_summary(evidence)
        logs_sample = self._format_logs_sample(evidence.get('logs', []))
        anomalies = self._format_anomalies(evidence.get('metric_anomalies', []))
        alerts = self._format_alerts(evidence.get('alerts', []))

        prompt = self.ROOT_CAUSE_PROMPT.format(
            evidence_summary=evidence_summary,
            logs_sample=logs_sample,
            anomalies=anomalies,
            alerts=alerts
        )

        # Use the provider to get response
        try:
            response = asyncio.get_event_loop().run_until_complete(
                self.provider.analyze_json_list(prompt)
            )
            return response if isinstance(response, list) else []
        except RuntimeError:
            # No event loop running, create new one
            return asyncio.run(self._async_analyze_root_cause(prompt))

    async def _async_analyze_root_cause(self, prompt: str) -> List[Dict[str, Any]]:
        """Async helper for root cause analysis."""
        try:
            response = await self.provider.analyze_json_list(prompt)
            return response if isinstance(response, list) else []
        except Exception as e:
            print(f"Error in root cause analysis: {e}")
            return []

    def find_correlations(
        self,
        events: List[Dict[str, Any]],
        deployments: List[Dict[str, Any]] = None,
        metrics_summary: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Find causal relationships and correlations in events.

        Args:
            events: List of timeline events
            deployments: Optional deployment history
            metrics_summary: Optional metrics summary

        Returns:
            Dictionary with cascade chains, triggering event, correlations
        """
        events_str = self._format_events(events)
        deployments_str = self._format_deployments(deployments or [])
        metrics_str = json.dumps(metrics_summary or {}, indent=2)

        prompt = self.CORRELATION_PROMPT.format(
            events=events_str,
            deployments=deployments_str,
            metrics_summary=metrics_str
        )

        try:
            response = asyncio.get_event_loop().run_until_complete(
                self.provider.analyze_json(prompt)
            )
            return response if isinstance(response, dict) else {}
        except RuntimeError:
            return asyncio.run(self._async_find_correlations(prompt))

    async def _async_find_correlations(self, prompt: str) -> Dict[str, Any]:
        """Async helper for correlation analysis."""
        try:
            response = await self.provider.analyze_json(prompt)
            return response if isinstance(response, dict) else {}
        except Exception as e:
            print(f"Error in correlation analysis: {e}")
            return {}

    def generate_five_whys(self, problem: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate Five Whys analysis for a problem.

        Args:
            problem: Problem statement
            context: Context dictionary with incident data

        Returns:
            Five Whys analysis with root cause
        """
        context_str = json.dumps(context, indent=2)

        prompt = self.FIVE_WHYS_PROMPT.format(
            problem=problem,
            context=context_str
        )

        try:
            response = asyncio.get_event_loop().run_until_complete(
                self.provider.analyze_json(prompt)
            )
            return response if isinstance(response, dict) else {}
        except RuntimeError:
            return asyncio.run(self._async_generate_five_whys(prompt))

    async def _async_generate_five_whys(self, prompt: str) -> Dict[str, Any]:
        """Async helper for Five Whys analysis."""
        try:
            response = await self.provider.analyze_json(prompt)
            return response if isinstance(response, dict) else {}
        except Exception as e:
            print(f"Error in Five Whys analysis: {e}")
            return {}

    def score_hypothesis(self, hypothesis: str, evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Score a hypothesis against evidence.

        Args:
            hypothesis: Hypothesis to evaluate
            evidence: Evidence dictionary

        Returns:
            Score (0.0 to 1.0) and detailed breakdown
        """
        evidence_str = json.dumps(evidence, indent=2)[:2000]  # Limit size

        prompt = self.HYPOTHESIS_SCORING_PROMPT.format(
            hypothesis=hypothesis,
            evidence=evidence_str
        )

        try:
            response = asyncio.get_event_loop().run_until_complete(
                self.provider.analyze_json(prompt)
            )
            return response if isinstance(response, dict) else {}
        except RuntimeError:
            return asyncio.run(self._async_score_hypothesis(prompt))

    async def _async_score_hypothesis(self, prompt: str) -> Dict[str, Any]:
        """Async helper for hypothesis scoring."""
        try:
            response = await self.provider.analyze_json(prompt)
            return response if isinstance(response, dict) else {}
        except Exception as e:
            print(f"Error in hypothesis scoring: {e}")
            return {}

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics.

        Returns:
            Dictionary with analyzer stats
        """
        return {
            "provider": self.provider.provider_name,
            "model": self.provider.model,
            "available": self.provider.is_available,
            "use_mock": self.use_mock,
            **self.provider.get_stats()
        }

    # Formatting helper methods
    def _format_evidence_summary(self, evidence: Dict[str, Any]) -> str:
        """Format evidence summary for prompts."""
        return f"""
Logs: {len(evidence.get('logs', []))} entries
Metrics: {len(evidence.get('metrics', []))} datapoints
Alerts: {len(evidence.get('alerts', []))} alerts
Traces: {len(evidence.get('traces', []))} traces
Slack Messages: {len(evidence.get('slack_messages', []))} messages
Simulated Metrics: {len(evidence.get('simulated_metrics', []))} metrics
Anomalies Detected: {len(evidence.get('metric_anomalies', []))} anomalies
"""

    def _format_logs_sample(self, logs: List[Dict[str, Any]], max_logs: int = 10) -> str:
        """Format a sample of logs."""
        sample = logs[:max_logs]
        return "\n".join([
            f"[{log.get('timestamp')}] {log.get('level', 'INFO')}: {log.get('message', '')}"
            for log in sample
        ])

    def _format_anomalies(self, anomalies: List[Dict[str, Any]], max_anomalies: int = 10) -> str:
        """Format anomalies for display."""
        sample = anomalies[:max_anomalies]
        return "\n".join([
            f"- {a.get('metric')}: {a.get('value')} (z-score: {a.get('z_score', 0):.2f}, severity: {a.get('severity')})"
            for a in sample
        ])

    def _format_alerts(self, alerts: List[Dict[str, Any]]) -> str:
        """Format alerts for display."""
        return "\n".join([
            f"[{alert.get('timestamp')}] {alert.get('severity', 'UNKNOWN')}: {alert.get('message', '')}"
            for alert in alerts
        ])

    def _format_events(self, events: List[Dict[str, Any]]) -> str:
        """Format events for correlation analysis."""
        return "\n".join([
            f"{i+1}. [{event.get('timestamp')}] {event.get('type', 'unknown')}: {event.get('description', '')}"
            for i, event in enumerate(events)
        ])

    def _format_deployments(self, deployments: List[Dict[str, Any]]) -> str:
        """Format deployment history."""
        if not deployments:
            return "No deployment history available"
        return "\n".join([
            f"[{d.get('timestamp')}] {d.get('service')}: {d.get('version')} - {d.get('status')}"
            for d in deployments
        ])
