"""Mock LLM provider for testing without API calls."""

import asyncio
import json
import random
from typing import Any, Dict, List

from reasoning.providers.base_provider import BaseLLMProvider, LLMConfig, LLMResponse


class MockProvider(BaseLLMProvider):
    """Mock LLM provider for testing and development.

    Provides realistic mock responses for incident analysis tasks
    without making actual API calls. Useful for:
    - Testing without API keys
    - Development and debugging
    - Cost-free experimentation
    - CI/CD pipelines

    Default model: mock-model
    """

    @property
    def default_model(self) -> str:
        """Return the default mock model."""
        return "mock-model"

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "mock"

    @property
    def is_available(self) -> bool:
        """Mock provider is always available."""
        return True

    def _setup_client(self) -> None:
        """No client setup needed for mock provider."""
        self._client = True  # Mark as available

    async def complete(self, prompt: str, **kwargs) -> LLMResponse:
        """Generate a mock completion.

        Analyzes the prompt to determine what type of response is expected
        and returns appropriate mock data.

        Args:
            prompt: The input prompt
            **kwargs: Additional parameters (ignored for mock)

        Returns:
            LLMResponse with mock content
        """
        # Simulate network latency
        await asyncio.sleep(random.uniform(0.1, 0.3))

        # Determine response type based on prompt content
        prompt_lower = prompt.lower()

        if "root cause" in prompt_lower or "hypothesis" in prompt_lower:
            content = self._mock_root_cause_response()
        elif "correlation" in prompt_lower or "cascade" in prompt_lower:
            content = self._mock_correlation_response()
        elif "five whys" in prompt_lower or "5 whys" in prompt_lower:
            content = self._mock_five_whys_response()
        elif "score" in prompt_lower and "hypothesis" in prompt_lower:
            content = self._mock_hypothesis_score_response()
        elif "timeline" in prompt_lower or "event" in prompt_lower:
            content = self._mock_timeline_response()
        elif "summary" in prompt_lower or "report" in prompt_lower:
            content = self._mock_summary_response()
        elif "pattern" in prompt_lower or "similar" in prompt_lower:
            content = self._mock_pattern_response()
        else:
            content = self._mock_generic_response()

        return LLMResponse(
            content=content,
            model=self.model,
            provider=self.provider_name,
            usage={
                "input_tokens": len(prompt.split()),
                "output_tokens": len(content.split()),
            },
            cached=False,
            latency_ms=random.uniform(100, 300),
        )

    def _mock_root_cause_response(self) -> str:
        """Generate mock root cause analysis response."""
        return json.dumps([
            {
                "hypothesis": "Database connection pool exhaustion due to connection leak in recent deployment",
                "supporting_evidence": [
                    "Connection pool metrics showing 100% utilization",
                    "Response time degradation correlates with deployment timestamp",
                    "No increase in traffic volume during incident window"
                ],
                "contradicting_evidence": [],
                "confidence": 0.87,
                "reasoning": "The timing of the incident matches the deployment window, and connection metrics show clear exhaustion pattern without corresponding traffic increase."
            },
            {
                "hypothesis": "Memory leak causing gradual service degradation",
                "supporting_evidence": [
                    "Memory usage trend showing consistent increase",
                    "Garbage collection pause times increasing over time"
                ],
                "contradicting_evidence": [
                    "Memory usage did not reach OOM threshold",
                    "No OOM kills observed in system logs"
                ],
                "confidence": 0.65,
                "reasoning": "While memory metrics show concerning trends, the incident resolved before memory exhaustion, suggesting this may be a contributing factor rather than root cause."
            },
            {
                "hypothesis": "Downstream service timeout causing request backlog",
                "supporting_evidence": [
                    "Increased timeout errors in logs",
                    "Request queue depth increased"
                ],
                "contradicting_evidence": [
                    "Downstream service metrics appear normal",
                    "Timeout pattern doesn't match incident onset"
                ],
                "confidence": 0.45,
                "reasoning": "Timeouts appear to be a symptom rather than cause, likely resulting from connection pool exhaustion."
            }
        ], indent=2)

    def _mock_correlation_response(self) -> str:
        """Generate mock correlation analysis response."""
        return json.dumps({
            "cascade_chain": [
                {
                    "event": "Deployment of service version 2.5.0",
                    "timestamp": "2024-01-15T14:30:00Z",
                    "caused_by": None
                },
                {
                    "event": "Connection pool utilization begins increasing",
                    "timestamp": "2024-01-15T14:35:00Z",
                    "caused_by": "Deployment of service version 2.5.0"
                },
                {
                    "event": "Response time degradation detected",
                    "timestamp": "2024-01-15T14:45:00Z",
                    "caused_by": "Connection pool utilization begins increasing"
                },
                {
                    "event": "Error rate spike triggers alert",
                    "timestamp": "2024-01-15T14:50:00Z",
                    "caused_by": "Response time degradation detected"
                }
            ],
            "triggering_event": {
                "event": "Deployment of service version 2.5.0",
                "timestamp": "2024-01-15T14:30:00Z",
                "confidence": 0.92,
                "reasoning": "This is the first event that deviates from normal operation and temporally precedes all subsequent issues."
            },
            "correlations": [
                {
                    "event_a": "Connection pool exhaustion",
                    "event_b": "Response time increase",
                    "relationship": "causal",
                    "confidence": 0.88,
                    "reasoning": "Connection pool exhaustion directly causes requests to wait for available connections, increasing response time."
                },
                {
                    "event_a": "Response time increase",
                    "event_b": "Error rate increase",
                    "relationship": "causal",
                    "confidence": 0.85,
                    "reasoning": "Increased response times lead to client timeouts which manifest as errors."
                }
            ],
            "unusual_patterns": [
                "Gradual degradation over 15 minutes rather than sudden failure",
                "No corresponding traffic increase during incident",
                "Connection count remained high even as request rate dropped"
            ]
        }, indent=2)

    def _mock_five_whys_response(self) -> str:
        """Generate mock Five Whys analysis response."""
        return json.dumps({
            "problem_statement": "Service became unresponsive causing customer impact",
            "whys": [
                {
                    "question": "Why did the service become unresponsive?",
                    "answer": "Because database queries were timing out",
                    "evidence": ["Timeout errors in application logs", "Database query latency exceeded 30s"],
                    "depth": 1
                },
                {
                    "question": "Why were database queries timing out?",
                    "answer": "Because the connection pool was exhausted",
                    "evidence": ["Connection pool at 100% capacity", "Connection wait time exceeded threshold"],
                    "depth": 2
                },
                {
                    "question": "Why was the connection pool exhausted?",
                    "answer": "Because connections were not being properly released",
                    "evidence": ["Long-lived connections detected", "Connection count did not decrease with request count"],
                    "depth": 3
                },
                {
                    "question": "Why were connections not being released?",
                    "answer": "Because the error handling code path was missing connection cleanup",
                    "evidence": ["Code review shows missing finally block", "Error path does not close connection"],
                    "depth": 4
                },
                {
                    "question": "Why was the error handling missing connection cleanup?",
                    "answer": "Because the recent refactoring removed the try-finally block without preserving cleanup logic",
                    "evidence": ["Git diff shows removal of finally block in commit abc123", "No test coverage for error path"],
                    "depth": 5
                }
            ],
            "root_cause": "Code refactoring removed connection cleanup in error handling path, causing connection leak under error conditions",
            "confidence": 0.89
        }, indent=2)

    def _mock_hypothesis_score_response(self) -> str:
        """Generate mock hypothesis scoring response."""
        return json.dumps({
            "score": 0.84,
            "breakdown": {
                "evidence_support": 0.88,
                "evidence_contradiction": 0.05,
                "completeness": 0.82,
                "plausibility": 0.92,
                "precedent": 0.78
            },
            "supporting_points": [
                "Timeline matches the hypothesis",
                "Multiple independent metrics confirm the pattern",
                "Similar incidents have been documented with this root cause",
                "Technical mechanism is well understood"
            ],
            "concerns": [
                "Some secondary metrics don't fully align with expected pattern",
                "Limited visibility into downstream dependencies"
            ],
            "recommendation": "accept"
        }, indent=2)

    def _mock_timeline_response(self) -> str:
        """Generate mock timeline enhancement response."""
        return json.dumps({
            "key_events": [
                {
                    "timestamp": "2024-01-15T14:30:00Z",
                    "event": "Deployment initiated",
                    "significance": "high",
                    "reasoning": "Marks the beginning of the incident chain"
                },
                {
                    "timestamp": "2024-01-15T14:45:00Z",
                    "event": "First performance degradation alert",
                    "significance": "high",
                    "reasoning": "First observable symptom of the issue"
                },
                {
                    "timestamp": "2024-01-15T15:10:00Z",
                    "event": "Rollback completed",
                    "significance": "high",
                    "reasoning": "Resolution action that ended the incident"
                }
            ],
            "phases": [
                {
                    "name": "Trigger",
                    "start": "2024-01-15T14:30:00Z",
                    "end": "2024-01-15T14:35:00Z",
                    "description": "Deployment triggered the incident"
                },
                {
                    "name": "Escalation",
                    "start": "2024-01-15T14:35:00Z",
                    "end": "2024-01-15T14:50:00Z",
                    "description": "Issue escalated from degradation to failure"
                },
                {
                    "name": "Response",
                    "start": "2024-01-15T14:50:00Z",
                    "end": "2024-01-15T15:10:00Z",
                    "description": "Team identified issue and performed rollback"
                }
            ],
            "anomalies": [
                "15-minute delay between deployment and first alert",
                "Connection pool exhaustion without traffic increase"
            ]
        }, indent=2)

    def _mock_summary_response(self) -> str:
        """Generate mock summary/report response."""
        return json.dumps({
            "executive_summary": "A deployment on January 15th introduced a connection leak that caused service degradation over a 40-minute period. The issue was resolved via rollback with limited customer impact due to quick detection.",
            "impact_summary": {
                "duration_minutes": 40,
                "affected_users_percentage": 15,
                "requests_affected": 12500,
                "severity": "P2"
            },
            "key_findings": [
                "Connection leak introduced in version 2.5.0",
                "Error handling path missing connection cleanup",
                "Existing monitoring detected issue within 15 minutes",
                "Rollback procedure worked as expected"
            ],
            "recommendations": [
                "Add connection cleanup validation to CI pipeline",
                "Implement connection pool monitoring alerts",
                "Add integration tests for error handling paths",
                "Review similar code patterns in other services"
            ]
        }, indent=2)

    def _mock_pattern_response(self) -> str:
        """Generate mock pattern detection response."""
        return json.dumps({
            "similar_incidents": [
                {
                    "incident_id": "INC-2023-089",
                    "similarity": 0.85,
                    "common_factors": ["connection pool exhaustion", "deployment trigger"]
                },
                {
                    "incident_id": "INC-2023-045",
                    "similarity": 0.72,
                    "common_factors": ["resource leak", "gradual degradation"]
                }
            ],
            "patterns_detected": [
                {
                    "pattern": "Post-deployment resource leak",
                    "occurrences": 4,
                    "confidence": 0.82,
                    "recommendation": "Enhance pre-deployment resource testing"
                },
                {
                    "pattern": "Gradual degradation over 15-30 minutes",
                    "occurrences": 7,
                    "confidence": 0.75,
                    "recommendation": "Add trend-based alerting for key metrics"
                }
            ],
            "preventive_measures": [
                {
                    "priority": "high",
                    "measure": "Implement automated connection pool health checks in CI",
                    "rationale": "Would have caught this issue before deployment"
                },
                {
                    "priority": "medium",
                    "measure": "Add canary deployment with resource monitoring",
                    "rationale": "Would limit blast radius and provide early warning"
                }
            ]
        }, indent=2)

    def _mock_generic_response(self) -> str:
        """Generate generic mock response for unrecognized prompts."""
        return json.dumps({
            "response": "This is a mock response for testing purposes.",
            "analysis": {
                "confidence": 0.75,
                "findings": [
                    "Mock finding 1",
                    "Mock finding 2",
                    "Mock finding 3"
                ],
                "recommendations": [
                    "Mock recommendation 1",
                    "Mock recommendation 2"
                ]
            },
            "metadata": {
                "provider": "mock",
                "model": "mock-model",
                "note": "This response was generated by the mock provider for testing"
            }
        }, indent=2)

    def get_stats(self) -> Dict[str, Any]:
        """Get provider statistics."""
        stats = super().get_stats()
        stats["note"] = "Mock provider - no API calls made"
        stats["available_models"] = ["mock-model"]
        return stats
