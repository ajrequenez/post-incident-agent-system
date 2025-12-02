"""Timeline-specific LLM analyzer for event analysis and enhancement.

This module provides the TimelineAnalyzer class which wraps LLM providers
to provide timeline-specific analysis capabilities including:
- Event significance identification
- Phase detection and grouping
- Anomaly detection in event sequences
- Causal relationship inference
"""

import json
from typing import Any, Dict, List, Optional

from reasoning.providers.base_provider import BaseLLMProvider


class TimelineAnalyzer:
    """LLM-powered timeline analyzer for event sequence analysis.

    Provides specialized analysis capabilities for incident timelines:
    - Identifies key events and their significance
    - Groups events into logical phases
    - Detects anomalies and unusual patterns in event sequences
    - Infers causal relationships between events

    Attributes:
        provider: The LLM provider instance for generating analysis
    """

    # Prompt for identifying key events and their significance
    KEY_EVENTS_PROMPT = """You are an expert Site Reliability Engineer analyzing an incident timeline.
Examine the following timeline events and identify the most significant events.

For each key event, provide:
1. The original event timestamp and details
2. A significance level (critical, high, medium, low)
3. Reasoning for why this event is significant
4. Whether this event is a trigger, symptom, or resolution action

Timeline Events (chronological):
{events}

Incident Context:
{context}

Return your analysis as JSON:
{{
    "key_events": [
        {{
            "timestamp": "ISO timestamp",
            "event": "event description",
            "significance": "critical|high|medium|low",
            "event_type": "trigger|symptom|escalation|response|resolution",
            "reasoning": "why this event is significant"
        }}
    ],
    "summary": "Brief summary of the timeline",
    "first_symptom": {{
        "timestamp": "ISO timestamp",
        "event": "description",
        "confidence": 0.9
    }},
    "resolution_point": {{
        "timestamp": "ISO timestamp",
        "event": "description",
        "confidence": 0.9
    }}
}}

Focus on events that represent state changes, triggers, or decision points."""

    # Prompt for grouping events into phases
    PHASE_DETECTION_PROMPT = """You are analyzing an incident timeline to identify distinct phases.
Group the following timeline events into logical incident phases.

Common incident phases include:
- Trigger: Initial event that started the incident
- Onset: First observable symptoms
- Escalation: Issue spreading or worsening
- Detection: When the issue was detected/alerted
- Response: Actions taken to address the issue
- Mitigation: Temporary fixes applied
- Resolution: Final fix that ended the incident
- Recovery: System returning to normal state

Timeline Events:
{events}

Incident Details:
- Title: {incident_title}
- Severity: {severity}
- Affected Services: {affected_services}

Return your analysis as JSON:
{{
    "phases": [
        {{
            "name": "phase name",
            "start_time": "ISO timestamp",
            "end_time": "ISO timestamp",
            "duration_seconds": 300,
            "description": "what happened during this phase",
            "events": ["event 1", "event 2"],
            "key_observations": ["observation 1"]
        }}
    ],
    "total_duration_seconds": 3600,
    "time_to_detection_seconds": 600,
    "time_to_mitigation_seconds": 1200,
    "time_to_resolution_seconds": 3600,
    "phase_transitions": [
        {{
            "from_phase": "Onset",
            "to_phase": "Detection",
            "trigger": "Alert fired",
            "timestamp": "ISO timestamp"
        }}
    ]
}}

Identify clear boundaries between phases based on event characteristics."""

    # Prompt for detecting anomalies in event sequences
    ANOMALY_DETECTION_PROMPT = """Analyze this incident timeline for anomalies and unusual patterns.

Look for:
1. Unusual gaps in the timeline (missing expected events)
2. Events occurring in unexpected order
3. Abnormally fast or slow progressions
4. Repeated patterns that might indicate retry loops or cascading failures
5. Events that don't fit the expected incident pattern

Timeline Events:
{events}

Expected Incident Pattern (based on type):
{expected_pattern}

Return your analysis as JSON:
{{
    "anomalies": [
        {{
            "type": "gap|order|timing|repetition|unexpected",
            "description": "description of the anomaly",
            "location": {{
                "start_time": "ISO timestamp",
                "end_time": "ISO timestamp"
            }},
            "severity": "high|medium|low",
            "possible_explanation": "why this might have occurred",
            "investigation_recommendation": "what to check"
        }}
    ],
    "timeline_quality": {{
        "completeness": 0.85,
        "consistency": 0.90,
        "coverage_gaps": ["area 1", "area 2"]
    }},
    "unusual_patterns": [
        {{
            "pattern": "description",
            "events_involved": ["event 1", "event 2"],
            "significance": "why this matters"
        }}
    ]
}}"""

    # Prompt for inferring causal relationships
    CAUSAL_INFERENCE_PROMPT = """Analyze the causal relationships between events in this incident timeline.

For each potential causal link:
1. Identify the cause event and effect event
2. Estimate confidence in the causal relationship
3. Distinguish between causation and correlation
4. Note any confounding factors

Timeline Events:
{events}

System Architecture Context:
{architecture_context}

Return your analysis as JSON:
{{
    "causal_chains": [
        {{
            "chain_id": 1,
            "name": "Primary incident chain",
            "events": [
                {{
                    "event": "description",
                    "timestamp": "ISO timestamp",
                    "role": "root_cause|intermediate|effect"
                }}
            ],
            "confidence": 0.85
        }}
    ],
    "causal_links": [
        {{
            "cause": "event description",
            "effect": "event description",
            "relationship": "causal|correlated|coincidental",
            "confidence": 0.8,
            "mechanism": "how cause led to effect",
            "time_lag_seconds": 60
        }}
    ],
    "root_cause_candidates": [
        {{
            "event": "description",
            "timestamp": "ISO timestamp",
            "confidence": 0.9,
            "evidence": ["supporting point 1", "supporting point 2"]
        }}
    ],
    "confounding_factors": ["factor 1", "factor 2"]
}}"""

    def __init__(self, provider: BaseLLMProvider):
        """Initialize the timeline analyzer.

        Args:
            provider: LLM provider instance for generating analysis
        """
        self.provider = provider

    async def identify_key_events(
        self,
        events: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Identify key events and their significance in the timeline.

        Args:
            events: List of timeline events with timestamp, type, message, etc.
            context: Optional incident context information

        Returns:
            Dictionary with key_events, summary, first_symptom, resolution_point
        """
        events_str = self._format_events(events)
        context_str = json.dumps(context or {}, indent=2)

        prompt = self.KEY_EVENTS_PROMPT.format(
            events=events_str,
            context=context_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            # Return empty result on error
            return {"error": str(e), "key_events": []}

    async def detect_phases(
        self,
        events: List[Dict[str, Any]],
        incident_title: str = "",
        severity: str = "",
        affected_services: List[str] = None
    ) -> Dict[str, Any]:
        """Group events into logical incident phases.

        Args:
            events: List of timeline events
            incident_title: Title of the incident
            severity: Incident severity level
            affected_services: List of affected service names

        Returns:
            Dictionary with phases, durations, and phase transitions
        """
        events_str = self._format_events(events)
        services_str = ", ".join(affected_services or [])

        prompt = self.PHASE_DETECTION_PROMPT.format(
            events=events_str,
            incident_title=incident_title,
            severity=severity,
            affected_services=services_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "phases": []}

    async def detect_anomalies(
        self,
        events: List[Dict[str, Any]],
        expected_pattern: str = "standard incident progression"
    ) -> Dict[str, Any]:
        """Detect anomalies and unusual patterns in the event sequence.

        Args:
            events: List of timeline events
            expected_pattern: Description of expected incident pattern

        Returns:
            Dictionary with anomalies, timeline_quality, unusual_patterns
        """
        events_str = self._format_events(events)

        prompt = self.ANOMALY_DETECTION_PROMPT.format(
            events=events_str,
            expected_pattern=expected_pattern
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "anomalies": []}

    async def infer_causality(
        self,
        events: List[Dict[str, Any]],
        architecture_context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Infer causal relationships between events.

        Args:
            events: List of timeline events
            architecture_context: Optional system architecture description

        Returns:
            Dictionary with causal_chains, causal_links, root_cause_candidates
        """
        events_str = self._format_events(events)
        arch_str = architecture_context or "No architecture context provided"

        prompt = self.CAUSAL_INFERENCE_PROMPT.format(
            events=events_str,
            architecture_context=arch_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "causal_chains": [], "causal_links": []}

    async def enhance_timeline(
        self,
        events: List[Dict[str, Any]],
        incident_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Perform comprehensive timeline enhancement.

        Runs multiple analysis passes to provide a complete enhanced timeline.

        Args:
            events: List of timeline events
            incident_context: Optional incident context information

        Returns:
            Dictionary with enhanced timeline including key_events, phases,
            anomalies, and causal_analysis
        """
        # Run key events analysis
        key_events_result = await self.identify_key_events(events, incident_context)

        # Extract incident info for phase detection
        incident_title = ""
        severity = ""
        affected_services = []
        if incident_context:
            incident_title = incident_context.get("title", "")
            severity = incident_context.get("severity", "")
            affected_services = incident_context.get("affected_services", [])

        # Run phase detection
        phases_result = await self.detect_phases(
            events, incident_title, severity, affected_services
        )

        # Determine expected pattern based on incident type
        expected_pattern = self._determine_expected_pattern(incident_context)

        # Run anomaly detection
        anomalies_result = await self.detect_anomalies(events, expected_pattern)

        # Combine all results
        return {
            "enhanced": True,
            "original_event_count": len(events),
            "key_events": key_events_result.get("key_events", []),
            "summary": key_events_result.get("summary", ""),
            "first_symptom": key_events_result.get("first_symptom"),
            "resolution_point": key_events_result.get("resolution_point"),
            "phases": phases_result.get("phases", []),
            "time_to_detection_seconds": phases_result.get("time_to_detection_seconds"),
            "time_to_mitigation_seconds": phases_result.get("time_to_mitigation_seconds"),
            "time_to_resolution_seconds": phases_result.get("time_to_resolution_seconds"),
            "anomalies": anomalies_result.get("anomalies", []),
            "timeline_quality": anomalies_result.get("timeline_quality", {}),
            "unusual_patterns": anomalies_result.get("unusual_patterns", []),
        }

    def _format_events(self, events: List[Dict[str, Any]], max_events: int = 50) -> str:
        """Format timeline events for prompt inclusion.

        Args:
            events: List of timeline events
            max_events: Maximum number of events to include

        Returns:
            Formatted string representation of events
        """
        # Limit number of events for prompt size management
        limited_events = events[:max_events]

        lines = []
        for i, event in enumerate(limited_events, 1):
            timestamp = event.get("timestamp", "unknown")
            event_type = event.get("type", "unknown")
            severity = event.get("severity", "info")
            message = event.get("message", "")
            source = event.get("source", "")

            line = f"{i}. [{timestamp}] ({event_type}/{severity}) {message}"
            if source:
                line += f" [source: {source}]"
            lines.append(line)

        if len(events) > max_events:
            lines.append(f"... and {len(events) - max_events} more events")

        return "\n".join(lines)

    def _determine_expected_pattern(
        self,
        incident_context: Optional[Dict[str, Any]]
    ) -> str:
        """Determine the expected incident pattern based on context.

        Args:
            incident_context: Incident context information

        Returns:
            Description of expected incident pattern
        """
        if not incident_context:
            return "standard incident progression (trigger -> symptoms -> detection -> response -> resolution)"

        title = incident_context.get("title", "").lower()
        severity = incident_context.get("severity", "").lower()

        # Pattern matching for common incident types
        if "memory" in title or "oom" in title:
            return "memory exhaustion pattern (gradual increase -> threshold breach -> OOM -> restart/crash)"
        elif "database" in title or "connection" in title:
            return "database issue pattern (connection issues -> query slowdown -> timeouts -> service degradation)"
        elif "deploy" in title or "release" in title:
            return "deployment issue pattern (deploy start -> health check failures -> rollback/fix)"
        elif "traffic" in title or "load" in title or "spike" in title:
            return "traffic spike pattern (load increase -> saturation -> degradation -> scaling/throttling)"
        elif "network" in title or "latency" in title:
            return "network issue pattern (latency increase -> timeouts -> service communication failures)"
        elif "cascade" in title or "chain" in title:
            return "cascade failure pattern (initial failure -> dependency failures -> widespread impact)"

        # Default pattern based on severity
        if severity in ["critical", "p1"]:
            return "critical incident pattern (rapid onset -> immediate detection -> emergency response -> resolution)"
        elif severity in ["high", "p2"]:
            return "high severity pattern (onset -> detection within minutes -> coordinated response -> resolution)"
        else:
            return "standard incident progression (trigger -> symptoms -> detection -> response -> resolution)"

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics.

        Returns:
            Dictionary with analyzer stats
        """
        return {
            "analyzer": "timeline",
            "provider": self.provider.provider_name,
            "model": self.provider.model,
            "available": self.provider.is_available,
        }
