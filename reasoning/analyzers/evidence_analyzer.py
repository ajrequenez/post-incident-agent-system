"""Evidence-specific LLM analyzer for evidence filtering and summarization.

This module provides the EvidenceAnalyzer class which wraps LLM providers
to provide evidence-specific analysis capabilities including:
- Evidence relevance scoring and filtering
- Log summarization and pattern detection
- Metric anomaly explanation
- Alert correlation and deduplication
- Communication thread summarization
"""

import json
from typing import Any, Dict, List, Optional

from reasoning.providers.base_provider import BaseLLMProvider


class EvidenceAnalyzer:
    """LLM-powered evidence analyzer for evidence filtering and summarization.

    Provides specialized analysis capabilities for incident evidence:
    - Scores evidence relevance to the incident
    - Summarizes logs to highlight key information
    - Explains metric anomalies in context
    - Correlates and deduplicates alerts
    - Summarizes communication threads

    Attributes:
        provider: The LLM provider instance for generating analysis
    """

    # Prompt for scoring evidence relevance
    RELEVANCE_SCORING_PROMPT = """You are an expert SRE analyzing evidence for an incident investigation.
Score and filter the collected evidence based on relevance to the incident.

Incident Details:
{incident_data}

Evidence to Analyze:
{evidence}

For each piece of evidence:
1. Score its relevance (0.0 to 1.0) to the incident
2. Categorize as: critical, important, supporting, tangential, or noise
3. Explain why this evidence matters or doesn't matter
4. Flag if it might indicate root cause or contributing factors

Return your analysis as JSON:
{{
    "scored_evidence": [
        {{
            "evidence_id": "Unique identifier",
            "evidence_type": "log|metric|alert|trace|communication",
            "relevance_score": 0.85,
            "category": "critical|important|supporting|tangential|noise",
            "reasoning": "Why this evidence is relevant/irrelevant",
            "indicates_root_cause": false,
            "indicates_contributing_factor": false,
            "key_information": "What key info this provides",
            "timestamp": "ISO timestamp if available"
        }}
    ],
    "high_value_evidence": [
        {{
            "evidence_id": "ID",
            "summary": "Why this is high value",
            "investigation_action": "What to investigate based on this"
        }}
    ],
    "evidence_gaps": [
        {{
            "gap": "What evidence is missing",
            "importance": "high|medium|low",
            "collection_suggestion": "How to collect this evidence"
        }}
    ],
    "filtering_summary": {{
        "total_evidence": 100,
        "critical_count": 5,
        "important_count": 15,
        "noise_filtered": 40,
        "recommended_focus": ["evidence_id_1", "evidence_id_2"]
    }}
}}

Focus on identifying evidence that helps determine root cause and timeline."""

    # Prompt for log summarization
    LOG_SUMMARIZATION_PROMPT = """You are analyzing logs from an incident investigation.
Summarize the logs to highlight key information and patterns.

Incident Context:
{incident_context}

Logs to Summarize (chronological):
{logs}

Provide a structured summary that:
1. Identifies key events and state changes
2. Detects error patterns and frequencies
3. Highlights unusual log entries
4. Groups related log entries
5. Identifies the progression of the incident

Return your analysis as JSON:
{{
    "log_summary": {{
        "total_logs": 500,
        "time_span": {{
            "start": "ISO timestamp",
            "end": "ISO timestamp",
            "duration_minutes": 60
        }},
        "narrative": "Brief narrative of what logs show",
        "key_findings": ["Finding 1", "Finding 2"]
    }},
    "key_events": [
        {{
            "timestamp": "ISO timestamp",
            "event": "Description of event",
            "significance": "critical|high|medium",
            "log_source": "Service or component",
            "related_logs_count": 10
        }}
    ],
    "error_patterns": [
        {{
            "pattern": "Error pattern description",
            "frequency": 25,
            "first_occurrence": "ISO timestamp",
            "last_occurrence": "ISO timestamp",
            "severity": "critical|error|warning",
            "likely_cause": "What might cause this"
        }}
    ],
    "state_changes": [
        {{
            "timestamp": "ISO timestamp",
            "from_state": "Previous state",
            "to_state": "New state",
            "trigger": "What caused the change"
        }}
    ],
    "unusual_entries": [
        {{
            "timestamp": "ISO timestamp",
            "log_entry": "The unusual log",
            "why_unusual": "Explanation"
        }}
    ],
    "log_groups": [
        {{
            "group_name": "Name for this group",
            "description": "What these logs represent",
            "count": 50,
            "time_range": "14:30 - 14:45"
        }}
    ]
}}"""

    # Prompt for metric anomaly explanation
    METRIC_ANOMALY_PROMPT = """You are analyzing metric anomalies from an incident.
Explain the anomalies and their potential significance.

Incident Context:
{incident_context}

Metric Anomalies Detected:
{anomalies}

Normal Baseline Metrics:
{baselines}

For each anomaly:
1. Explain what the anomaly indicates
2. Assess its severity and impact
3. Identify potential causes
4. Suggest what to investigate

Return your analysis as JSON:
{{
    "anomaly_analysis": [
        {{
            "metric_name": "system.cpu.usage",
            "anomaly_type": "spike|dip|trend|oscillation",
            "severity": "critical|high|medium|low",
            "deviation_description": "Description of how it deviated",
            "potential_causes": ["Cause 1", "Cause 2"],
            "impact_assessment": "What this anomaly might cause",
            "related_metrics": ["Other affected metrics"],
            "investigation_steps": ["Step 1", "Step 2"]
        }}
    ],
    "anomaly_correlations": [
        {{
            "primary_metric": "First metric",
            "correlated_metrics": ["Related metrics"],
            "correlation_type": "causal|symptomatic|coincidental",
            "explanation": "Why these correlate"
        }}
    ],
    "cascade_detection": {{
        "cascade_detected": true,
        "cascade_sequence": [
            {{
                "metric": "First metric to anomaly",
                "timestamp": "ISO timestamp",
                "caused": "What it triggered"
            }}
        ],
        "cascade_origin": "Where the cascade started"
    }},
    "severity_ranking": [
        {{
            "metric_name": "Most critical metric",
            "rank": 1,
            "reasoning": "Why this is most critical"
        }}
    ],
    "baseline_comparison": {{
        "metrics_above_normal": ["Metrics significantly above normal"],
        "metrics_below_normal": ["Metrics significantly below normal"],
        "recovery_status": "How close metrics are to normal now"
    }}
}}"""

    # Prompt for alert correlation
    ALERT_CORRELATION_PROMPT = """You are correlating alerts from an incident investigation.
Identify relationships, deduplicate, and prioritize alerts.

Incident Context:
{incident_context}

Alerts Triggered:
{alerts}

Analyze the alerts to:
1. Group related alerts together
2. Identify root cause vs symptom alerts
3. Deduplicate redundant alerts
4. Prioritize based on significance
5. Identify alert timing patterns

Return your analysis as JSON:
{{
    "alert_groups": [
        {{
            "group_id": "group_1",
            "group_name": "Database Connection Alerts",
            "alerts": ["alert_id_1", "alert_id_2"],
            "root_alert": "alert_id_1",
            "is_symptom_group": false,
            "description": "All alerts related to DB connections"
        }}
    ],
    "root_cause_alerts": [
        {{
            "alert_id": "alert_1",
            "alert_name": "Alert name",
            "reasoning": "Why this might be root cause",
            "confidence": 0.85,
            "triggered_alerts": ["Alerts this caused"]
        }}
    ],
    "symptom_alerts": [
        {{
            "alert_id": "alert_2",
            "alert_name": "Alert name",
            "caused_by": "What caused this alert",
            "root_alert_id": "The root cause alert"
        }}
    ],
    "deduplicated_alerts": {{
        "original_count": 50,
        "unique_count": 15,
        "duplicates": [
            {{
                "canonical_alert": "The main alert",
                "duplicate_count": 5,
                "suppressed_alerts": ["Duplicate alert IDs"]
            }}
        ]
    }},
    "alert_timeline": [
        {{
            "timestamp": "ISO timestamp",
            "alert": "Alert name",
            "significance": "First alert|Escalation|Resolution",
            "notes": "Additional context"
        }}
    ],
    "priority_ranking": [
        {{
            "rank": 1,
            "alert_id": "alert_1",
            "alert_name": "Alert name",
            "reasoning": "Why highest priority"
        }}
    ],
    "alert_gaps": [
        {{
            "gap": "What should have alerted but didn't",
            "recommendation": "How to improve alerting"
        }}
    ]
}}"""

    # Prompt for communication summarization
    COMMUNICATION_SUMMARY_PROMPT = """You are summarizing incident communications from Slack/Teams.
Extract key information and decisions from the conversation.

Incident Context:
{incident_context}

Communications:
{communications}

Summarize the communications to identify:
1. Key decisions made
2. Investigation findings shared
3. Action items assigned
4. Timeline of response
5. Escalations and handoffs

Return your analysis as JSON:
{{
    "communication_summary": {{
        "total_messages": 150,
        "participants": ["User 1", "User 2"],
        "time_span": {{
            "start": "ISO timestamp",
            "end": "ISO timestamp"
        }},
        "narrative": "Brief summary of the conversation flow"
    }},
    "key_decisions": [
        {{
            "timestamp": "ISO timestamp",
            "decision": "What was decided",
            "made_by": "Who made it",
            "context": "Why this decision",
            "impact": "What it affected"
        }}
    ],
    "investigation_findings": [
        {{
            "timestamp": "ISO timestamp",
            "finding": "What was discovered",
            "found_by": "Who found it",
            "significance": "high|medium|low"
        }}
    ],
    "action_items": [
        {{
            "action": "Action to take",
            "assigned_to": "Who should do it",
            "mentioned_at": "ISO timestamp",
            "status": "pending|in_progress|done",
            "priority": "high|medium|low"
        }}
    ],
    "response_timeline": [
        {{
            "timestamp": "ISO timestamp",
            "phase": "Detection|Investigation|Mitigation|Resolution",
            "event": "What happened",
            "participants": ["Who was involved"]
        }}
    ],
    "escalations": [
        {{
            "timestamp": "ISO timestamp",
            "from": "Who escalated",
            "to": "Who was escalated to",
            "reason": "Why escalated"
        }}
    ],
    "handoffs": [
        {{
            "timestamp": "ISO timestamp",
            "from_team": "Original team",
            "to_team": "New team",
            "context_shared": "What info was passed"
        }}
    ],
    "sentiment_analysis": {{
        "overall_tone": "urgent|calm|confused|resolving",
        "stress_peaks": ["Times when stress was highest"],
        "turning_point": "When things started improving"
    }}
}}"""

    def __init__(self, provider: BaseLLMProvider):
        """Initialize the evidence analyzer.

        Args:
            provider: LLM provider instance for generating analysis
        """
        self.provider = provider

    async def score_evidence_relevance(
        self,
        evidence: Dict[str, Any],
        incident_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Score and filter evidence based on relevance to the incident.

        Args:
            evidence: Collected evidence (logs, metrics, alerts, etc.)
            incident_data: Incident information

        Returns:
            Dictionary with scored evidence, high value items, and gaps
        """
        incident_str = json.dumps(incident_data, indent=2)
        evidence_str = self._format_evidence_for_scoring(evidence)

        prompt = self.RELEVANCE_SCORING_PROMPT.format(
            incident_data=incident_str,
            evidence=evidence_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "scored_evidence": []}

    async def summarize_logs(
        self,
        logs: List[Dict[str, Any]],
        incident_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Summarize logs to highlight key information and patterns.

        Args:
            logs: List of log entries
            incident_context: Context about the incident

        Returns:
            Dictionary with log summary, key events, patterns, and groups
        """
        context_str = json.dumps(incident_context, indent=2)
        logs_str = self._format_logs(logs)

        prompt = self.LOG_SUMMARIZATION_PROMPT.format(
            incident_context=context_str,
            logs=logs_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "log_summary": {}}

    async def explain_metric_anomalies(
        self,
        anomalies: List[Dict[str, Any]],
        baselines: Dict[str, Any],
        incident_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Explain metric anomalies and their potential significance.

        Args:
            anomalies: List of detected metric anomalies
            baselines: Baseline/normal metric values
            incident_context: Context about the incident

        Returns:
            Dictionary with anomaly analysis, correlations, and severity ranking
        """
        context_str = json.dumps(incident_context, indent=2)
        anomalies_str = json.dumps(anomalies, indent=2)
        baselines_str = json.dumps(baselines, indent=2)

        prompt = self.METRIC_ANOMALY_PROMPT.format(
            incident_context=context_str,
            anomalies=anomalies_str,
            baselines=baselines_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "anomaly_analysis": []}

    async def correlate_alerts(
        self,
        alerts: List[Dict[str, Any]],
        incident_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Correlate alerts to identify relationships and prioritize.

        Args:
            alerts: List of triggered alerts
            incident_context: Context about the incident

        Returns:
            Dictionary with alert groups, root cause alerts, and timeline
        """
        context_str = json.dumps(incident_context, indent=2)
        alerts_str = self._format_alerts(alerts)

        prompt = self.ALERT_CORRELATION_PROMPT.format(
            incident_context=context_str,
            alerts=alerts_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "alert_groups": []}

    async def summarize_communications(
        self,
        communications: List[Dict[str, Any]],
        incident_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Summarize incident communications to extract key information.

        Args:
            communications: List of Slack/Teams messages
            incident_context: Context about the incident

        Returns:
            Dictionary with communication summary, decisions, and action items
        """
        context_str = json.dumps(incident_context, indent=2)
        comms_str = self._format_communications(communications)

        prompt = self.COMMUNICATION_SUMMARY_PROMPT.format(
            incident_context=context_str,
            communications=comms_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "communication_summary": {}}

    async def enhance_evidence(
        self,
        evidence: Dict[str, Any],
        incident_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform comprehensive evidence enhancement.

        Runs multiple analysis passes to provide complete enhanced evidence.

        Args:
            evidence: All collected evidence
            incident_data: Incident information

        Returns:
            Dictionary with comprehensive enhanced evidence analysis
        """
        # Score evidence relevance
        relevance_result = await self.score_evidence_relevance(evidence, incident_data)

        # Summarize logs if present
        log_result = {}
        logs = evidence.get("logs", [])
        if logs:
            log_result = await self.summarize_logs(logs, incident_data)

        # Explain metric anomalies if present
        anomaly_result = {}
        anomalies = evidence.get("metric_anomalies", [])
        if anomalies:
            # Create baselines from normal metrics or use empty
            baselines = self._extract_baselines(evidence.get("metrics", []))
            anomaly_result = await self.explain_metric_anomalies(
                anomalies, baselines, incident_data
            )

        # Correlate alerts if present
        alert_result = {}
        alerts = evidence.get("alerts", [])
        if alerts:
            alert_result = await self.correlate_alerts(alerts, incident_data)

        # Summarize communications if present
        comms_result = {}
        communications = evidence.get("slack_messages", []) or evidence.get("teams_messages", [])
        if communications:
            comms_result = await self.summarize_communications(communications, incident_data)

        # Combine all results
        return {
            "enhanced": True,
            "relevance_analysis": {
                "scored_evidence": relevance_result.get("scored_evidence", []),
                "high_value_evidence": relevance_result.get("high_value_evidence", []),
                "evidence_gaps": relevance_result.get("evidence_gaps", []),
                "filtering_summary": relevance_result.get("filtering_summary", {}),
            },
            "log_analysis": {
                "summary": log_result.get("log_summary", {}),
                "key_events": log_result.get("key_events", []),
                "error_patterns": log_result.get("error_patterns", []),
                "state_changes": log_result.get("state_changes", []),
                "unusual_entries": log_result.get("unusual_entries", []),
            },
            "anomaly_analysis": {
                "explanations": anomaly_result.get("anomaly_analysis", []),
                "correlations": anomaly_result.get("anomaly_correlations", []),
                "cascade_detection": anomaly_result.get("cascade_detection", {}),
                "severity_ranking": anomaly_result.get("severity_ranking", []),
            },
            "alert_analysis": {
                "groups": alert_result.get("alert_groups", []),
                "root_cause_alerts": alert_result.get("root_cause_alerts", []),
                "symptom_alerts": alert_result.get("symptom_alerts", []),
                "deduplicated": alert_result.get("deduplicated_alerts", {}),
                "timeline": alert_result.get("alert_timeline", []),
                "priority_ranking": alert_result.get("priority_ranking", []),
            },
            "communication_analysis": {
                "summary": comms_result.get("communication_summary", {}),
                "key_decisions": comms_result.get("key_decisions", []),
                "investigation_findings": comms_result.get("investigation_findings", []),
                "action_items": comms_result.get("action_items", []),
                "response_timeline": comms_result.get("response_timeline", []),
                "escalations": comms_result.get("escalations", []),
            },
            "llm_provider": self.provider.provider_name,
            "llm_model": self.provider.model,
        }

    def _format_evidence_for_scoring(
        self,
        evidence: Dict[str, Any],
        max_items_per_type: int = 30
    ) -> str:
        """Format evidence for relevance scoring prompt.

        Args:
            evidence: All collected evidence
            max_items_per_type: Maximum items to include per evidence type

        Returns:
            Formatted string representation
        """
        lines = []

        # Format logs
        logs = evidence.get("logs", [])[:max_items_per_type]
        if logs:
            lines.append("=== LOGS ===")
            for i, log in enumerate(logs, 1):
                timestamp = log.get("timestamp", "unknown")
                level = log.get("level", log.get("severity", "info"))
                message = log.get("message", "")[:200]
                source = log.get("source", log.get("service", ""))
                lines.append(f"LOG-{i}: [{timestamp}] ({level}) {source}: {message}")
            lines.append("")

        # Format metrics
        metrics = evidence.get("metrics", [])[:max_items_per_type]
        if metrics:
            lines.append("=== METRICS ===")
            for i, metric in enumerate(metrics, 1):
                name = metric.get("metric_name", metric.get("name", "unknown"))
                value = metric.get("value", metric.get("datapoints", []))
                if isinstance(value, list) and value:
                    value = f"[{len(value)} datapoints]"
                lines.append(f"METRIC-{i}: {name} = {value}")
            lines.append("")

        # Format alerts
        alerts = evidence.get("alerts", [])[:max_items_per_type]
        if alerts:
            lines.append("=== ALERTS ===")
            for i, alert in enumerate(alerts, 1):
                timestamp = alert.get("timestamp", "unknown")
                name = alert.get("name", alert.get("alert_name", "unknown"))
                severity = alert.get("severity", "unknown")
                message = alert.get("message", alert.get("description", ""))[:150]
                lines.append(f"ALERT-{i}: [{timestamp}] ({severity}) {name}: {message}")
            lines.append("")

        # Format traces
        traces = evidence.get("traces", [])[:max_items_per_type]
        if traces:
            lines.append("=== TRACES ===")
            for i, trace in enumerate(traces, 1):
                trace_id = trace.get("trace_id", "unknown")
                service = trace.get("service", "unknown")
                duration = trace.get("duration_ms", 0)
                status = trace.get("status", "unknown")
                lines.append(f"TRACE-{i}: {trace_id} ({service}) {duration}ms - {status}")
            lines.append("")

        # Format anomalies
        anomalies = evidence.get("metric_anomalies", [])[:max_items_per_type]
        if anomalies:
            lines.append("=== ANOMALIES ===")
            for i, anomaly in enumerate(anomalies, 1):
                metric = anomaly.get("metric_name", "unknown")
                severity = anomaly.get("severity", "unknown")
                value = anomaly.get("value", "unknown")
                z_score = anomaly.get("z_score", "N/A")
                lines.append(f"ANOMALY-{i}: {metric} = {value} (z-score: {z_score}, {severity})")
            lines.append("")

        # Format communications
        comms = (evidence.get("slack_messages", []) or
                 evidence.get("teams_messages", []))[:max_items_per_type]
        if comms:
            lines.append("=== COMMUNICATIONS ===")
            for i, msg in enumerate(comms, 1):
                timestamp = msg.get("timestamp", "unknown")
                user = msg.get("user", msg.get("sender", "unknown"))
                text = msg.get("text", msg.get("message", ""))[:150]
                channel = msg.get("channel", "")
                lines.append(f"MSG-{i}: [{timestamp}] {user}@{channel}: {text}")
            lines.append("")

        return "\n".join(lines)

    def _format_logs(
        self,
        logs: List[Dict[str, Any]],
        max_logs: int = 100
    ) -> str:
        """Format logs for summarization prompt.

        Args:
            logs: List of log entries
            max_logs: Maximum logs to include

        Returns:
            Formatted string representation
        """
        limited_logs = logs[:max_logs]
        lines = []

        for i, log in enumerate(limited_logs, 1):
            timestamp = log.get("timestamp", "unknown")
            level = log.get("level", log.get("severity", "info"))
            source = log.get("source", log.get("service", "unknown"))
            message = log.get("message", "")

            line = f"{i}. [{timestamp}] {level.upper():8} {source}: {message}"
            lines.append(line[:300])  # Truncate long lines

        if len(logs) > max_logs:
            lines.append(f"... and {len(logs) - max_logs} more log entries")

        return "\n".join(lines)

    def _format_alerts(
        self,
        alerts: List[Dict[str, Any]],
        max_alerts: int = 50
    ) -> str:
        """Format alerts for correlation prompt.

        Args:
            alerts: List of alerts
            max_alerts: Maximum alerts to include

        Returns:
            Formatted string representation
        """
        limited_alerts = alerts[:max_alerts]
        lines = []

        for i, alert in enumerate(limited_alerts, 1):
            alert_id = alert.get("id", alert.get("alert_id", f"alert_{i}"))
            timestamp = alert.get("timestamp", "unknown")
            name = alert.get("name", alert.get("alert_name", "unknown"))
            severity = alert.get("severity", "unknown")
            message = alert.get("message", alert.get("description", ""))
            source = alert.get("source", alert.get("service", ""))

            lines.append(f"""
Alert {i}:
  ID: {alert_id}
  Name: {name}
  Timestamp: {timestamp}
  Severity: {severity}
  Source: {source}
  Message: {message[:200]}
""")

        if len(alerts) > max_alerts:
            lines.append(f"... and {len(alerts) - max_alerts} more alerts")

        return "\n".join(lines)

    def _format_communications(
        self,
        communications: List[Dict[str, Any]],
        max_messages: int = 75
    ) -> str:
        """Format communications for summarization prompt.

        Args:
            communications: List of messages
            max_messages: Maximum messages to include

        Returns:
            Formatted string representation
        """
        limited_comms = communications[:max_messages]
        lines = []

        for i, msg in enumerate(limited_comms, 1):
            timestamp = msg.get("timestamp", "unknown")
            user = msg.get("user", msg.get("sender", msg.get("from", "unknown")))
            channel = msg.get("channel", "")
            text = msg.get("text", msg.get("message", msg.get("content", "")))
            thread = msg.get("thread_ts", msg.get("reply_to", ""))

            thread_indicator = " [thread reply]" if thread else ""
            line = f"[{timestamp}] {user}@{channel}{thread_indicator}: {text}"
            lines.append(line[:400])  # Truncate long messages

        if len(communications) > max_messages:
            lines.append(f"... and {len(communications) - max_messages} more messages")

        return "\n".join(lines)

    def _extract_baselines(
        self,
        metrics: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract baseline values from metrics.

        Args:
            metrics: List of metric data

        Returns:
            Dictionary of metric baselines
        """
        baselines = {}

        for metric in metrics:
            name = metric.get("metric_name", metric.get("name"))
            if not name:
                continue

            datapoints = metric.get("datapoints", [])
            if not datapoints:
                value = metric.get("value")
                if value is not None:
                    baselines[name] = {"typical_value": value}
                continue

            # Calculate basic stats from datapoints
            values = []
            for dp in datapoints:
                if isinstance(dp, list) and len(dp) > 1:
                    values.append(dp[1])
                elif isinstance(dp, (int, float)):
                    values.append(dp)

            if values:
                avg = sum(values) / len(values)
                min_val = min(values)
                max_val = max(values)
                baselines[name] = {
                    "average": round(avg, 2),
                    "min": round(min_val, 2),
                    "max": round(max_val, 2),
                    "sample_count": len(values)
                }

        return baselines

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics.

        Returns:
            Dictionary with analyzer stats
        """
        return {
            "analyzer": "evidence",
            "provider": self.provider.provider_name,
            "model": self.provider.model,
            "available": self.provider.is_available,
        }
