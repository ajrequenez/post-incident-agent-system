"""Documentation-specific LLM analyzer for report generation and enhancement.

This module provides the DocumentationAnalyzer class which wraps LLM providers
to provide documentation-specific analysis capabilities including:
- Executive summary generation
- Technical summary generation
- Impact assessment
- Lessons learned synthesis
- Natural language report writing
"""

import json
from typing import Any, Dict, List, Optional

from reasoning.providers.base_provider import BaseLLMProvider


class DocumentationAnalyzer:
    """LLM-powered documentation analyzer for incident report generation.

    Provides specialized capabilities for generating incident documentation:
    - Generates executive summaries for leadership
    - Creates technical summaries for engineering teams
    - Assesses business and technical impact
    - Synthesizes lessons learned from analysis
    - Produces action item prioritization

    Attributes:
        provider: The LLM provider instance for generating content
    """

    # Prompt for generating executive summary
    EXECUTIVE_SUMMARY_PROMPT = """You are an expert technical writer creating an executive summary for leadership.

Incident Details:
{incident_data}

Root Cause Analysis:
{analysis}

Timeline Summary:
{timeline_summary}

Learning Insights:
{learning_insights}

Write a clear, concise executive summary that:
1. Explains what happened in non-technical terms
2. Describes the business impact
3. Summarizes the root cause
4. Lists key actions being taken
5. Provides assurance about prevention

Return your analysis as JSON:
{{
    "executive_summary": {{
        "headline": "One-sentence summary of the incident",
        "what_happened": "2-3 sentence description of what occurred",
        "business_impact": {{
            "description": "Impact in business terms",
            "affected_users": "Estimated user impact",
            "duration": "How long users were affected",
            "severity_explanation": "Why this severity level"
        }},
        "root_cause_summary": "Simple explanation of why this happened",
        "immediate_actions": ["Action 1", "Action 2"],
        "prevention_measures": ["Measure 1", "Measure 2"],
        "confidence_statement": "Statement about confidence in findings",
        "next_steps": ["Next step 1", "Next step 2"]
    }},
    "key_metrics": {{
        "time_to_detect": "How long until detected",
        "time_to_mitigate": "How long until mitigated",
        "time_to_resolve": "Total resolution time"
    }}
}}

Keep language accessible to non-technical leadership."""

    # Prompt for generating technical summary
    TECHNICAL_SUMMARY_PROMPT = """You are a senior SRE writing a technical summary for the engineering team.

Incident Details:
{incident_data}

Evidence Collected:
{evidence_summary}

Root Cause Analysis:
{analysis}

Timeline Events:
{timeline_events}

Write a detailed technical summary that:
1. Describes the technical sequence of events
2. Explains the root cause with technical detail
3. Documents the contributing factors
4. Lists affected systems and dependencies
5. Provides technical recommendations

Return your analysis as JSON:
{{
    "technical_summary": {{
        "incident_classification": "Type of incident (e.g., availability, performance, security)",
        "technical_description": "Detailed technical explanation of what occurred",
        "affected_systems": [
            {{
                "system": "System name",
                "impact": "How it was affected",
                "recovery_status": "Current status"
            }}
        ],
        "root_cause_technical": {{
            "primary_cause": "Technical root cause",
            "mechanism": "How the cause led to the incident",
            "code_or_config": "Relevant code/config changes if applicable"
        }},
        "contributing_factors": [
            {{
                "factor": "Contributing factor",
                "how_it_contributed": "Explanation"
            }}
        ],
        "detection_analysis": {{
            "how_detected": "How the incident was detected",
            "detection_gap": "Any gaps in detection",
            "monitoring_recommendations": ["Recommendation 1"]
        }},
        "recovery_steps": [
            {{
                "step": "Recovery step taken",
                "timestamp": "When",
                "effectiveness": "How effective"
            }}
        ],
        "technical_debt_identified": ["Technical debt item 1"]
    }}
}}

Use precise technical terminology appropriate for engineers."""

    # Prompt for impact assessment
    IMPACT_ASSESSMENT_PROMPT = """You are assessing the full impact of this incident.

Incident Details:
{incident_data}

Evidence:
{evidence_summary}

Analysis:
{analysis}

Provide a comprehensive impact assessment covering:
1. Customer/user impact
2. Business impact
3. Technical impact
4. Operational impact
5. Reputational considerations

Return your analysis as JSON:
{{
    "impact_assessment": {{
        "customer_impact": {{
            "users_affected": "Estimated number or percentage",
            "experience_degradation": "Description of user experience impact",
            "data_impact": "Any data loss or corruption",
            "service_availability": "Availability percentage during incident"
        }},
        "business_impact": {{
            "revenue_impact": "Estimated revenue impact if applicable",
            "sla_breach": "Any SLA violations",
            "contractual_implications": "Contract/agreement implications",
            "opportunity_cost": "Opportunities missed"
        }},
        "technical_impact": {{
            "systems_affected": ["System 1", "System 2"],
            "data_integrity": "Impact on data integrity",
            "performance_degradation": "Performance impact details",
            "cascading_effects": ["Cascading effect 1"]
        }},
        "operational_impact": {{
            "team_hours_spent": "Estimated engineer hours",
            "teams_involved": ["Team 1", "Team 2"],
            "process_disruption": "Impact on normal operations",
            "on_call_burden": "Additional on-call burden created"
        }},
        "risk_assessment": {{
            "immediate_risks": ["Risk 1"],
            "residual_risks": ["Residual risk 1"],
            "risk_mitigation_status": "Current mitigation status"
        }}
    }},
    "impact_score": {{
        "overall": "critical|high|medium|low",
        "customer": "critical|high|medium|low",
        "business": "critical|high|medium|low",
        "technical": "critical|high|medium|low"
    }}
}}"""

    # Prompt for lessons learned synthesis
    LESSONS_LEARNED_PROMPT = """You are synthesizing lessons learned from this incident.

Incident Details:
{incident_data}

Root Cause Analysis:
{analysis}

Similar Historical Incidents:
{similar_incidents}

Detected Patterns:
{detected_patterns}

Preventive Measures Proposed:
{preventive_measures}

Synthesize comprehensive lessons learned that:
1. Identify what went well
2. Identify what needs improvement
3. Extract actionable insights
4. Connect to broader organizational learning
5. Prioritize recommendations

Return your analysis as JSON:
{{
    "lessons_learned": {{
        "what_went_well": [
            {{
                "observation": "What worked well",
                "recommendation": "How to reinforce this"
            }}
        ],
        "what_needs_improvement": [
            {{
                "observation": "What didn't work well",
                "recommendation": "How to improve",
                "priority": "high|medium|low"
            }}
        ],
        "key_insights": [
            {{
                "insight": "Key learning",
                "evidence": "What supports this insight",
                "applicability": "Where else this applies"
            }}
        ],
        "process_improvements": [
            {{
                "area": "Process area",
                "current_state": "Current process",
                "proposed_change": "Recommended change",
                "expected_benefit": "Expected improvement"
            }}
        ],
        "training_needs": [
            {{
                "topic": "Training topic",
                "target_audience": "Who needs this",
                "urgency": "high|medium|low"
            }}
        ],
        "documentation_gaps": [
            {{
                "gap": "Missing documentation",
                "recommendation": "What to document"
            }}
        ]
    }},
    "organizational_themes": [
        {{
            "theme": "Recurring organizational theme",
            "incidents_connected": ["This incident", "Similar incidents"],
            "strategic_recommendation": "Strategic action"
        }}
    ],
    "follow_up_actions": [
        {{
            "action": "Follow-up action",
            "owner": "Suggested owner role",
            "timeline": "Suggested timeline",
            "success_criteria": "How to measure success"
        }}
    ]
}}

Focus on actionable, specific lessons that can drive real improvement."""

    # Prompt for action item generation
    ACTION_ITEMS_PROMPT = """You are creating prioritized action items from this incident analysis.

Incident Details:
{incident_data}

Root Cause Analysis:
{analysis}

Learning Insights:
{learning_insights}

Generate comprehensive, prioritized action items that:
1. Address root causes
2. Improve detection
3. Enhance prevention
4. Strengthen response capabilities

Return your analysis as JSON:
{{
    "action_items": [
        {{
            "id": "ACTION-001",
            "title": "Clear action title",
            "description": "Detailed description of what needs to be done",
            "category": "prevention|detection|response|process|infrastructure",
            "priority": "critical|high|medium|low",
            "effort": "small|medium|large",
            "timeline": "immediate|short_term|long_term",
            "owner_suggestion": "Suggested team or role",
            "success_criteria": "How to know when complete",
            "dependencies": ["Dependency 1"],
            "rationale": "Why this action is important"
        }}
    ],
    "quick_wins": [
        {{
            "action": "Quick action that can be done immediately",
            "impact": "Expected impact",
            "effort": "minimal"
        }}
    ],
    "blocking_items": [
        {{
            "item": "Item that blocks other actions",
            "blocks": ["ACTION-002", "ACTION-003"],
            "resolution_path": "How to resolve"
        }}
    ],
    "prioritization_rationale": "Explanation of how items were prioritized"
}}

Ensure actions are specific, measurable, and achievable."""

    def __init__(self, provider: BaseLLMProvider):
        """Initialize the documentation analyzer.

        Args:
            provider: LLM provider instance for generating content
        """
        self.provider = provider

    async def generate_executive_summary(
        self,
        incident_data: Dict[str, Any],
        analysis: Dict[str, Any],
        timeline_summary: str,
        learning_insights: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate an executive summary for leadership.

        Args:
            incident_data: Incident information
            analysis: Root cause analysis
            timeline_summary: Brief timeline summary
            learning_insights: Learning insights from pattern detection

        Returns:
            Dictionary with executive summary and key metrics
        """
        incident_str = json.dumps(incident_data, indent=2)
        analysis_str = json.dumps(analysis, indent=2)
        learning_str = json.dumps(learning_insights, indent=2)[:2000]

        prompt = self.EXECUTIVE_SUMMARY_PROMPT.format(
            incident_data=incident_str,
            analysis=analysis_str,
            timeline_summary=timeline_summary,
            learning_insights=learning_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "executive_summary": {}}

    async def generate_technical_summary(
        self,
        incident_data: Dict[str, Any],
        evidence_summary: Dict[str, Any],
        analysis: Dict[str, Any],
        timeline_events: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a technical summary for engineering teams.

        Args:
            incident_data: Incident information
            evidence_summary: Summary of collected evidence
            analysis: Root cause analysis
            timeline_events: List of timeline events

        Returns:
            Dictionary with technical summary
        """
        incident_str = json.dumps(incident_data, indent=2)
        evidence_str = json.dumps(evidence_summary, indent=2)
        analysis_str = json.dumps(analysis, indent=2)
        timeline_str = self._format_timeline_events(timeline_events)

        prompt = self.TECHNICAL_SUMMARY_PROMPT.format(
            incident_data=incident_str,
            evidence_summary=evidence_str,
            analysis=analysis_str,
            timeline_events=timeline_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "technical_summary": {}}

    async def assess_impact(
        self,
        incident_data: Dict[str, Any],
        evidence_summary: Dict[str, Any],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Assess the full impact of the incident.

        Args:
            incident_data: Incident information
            evidence_summary: Summary of collected evidence
            analysis: Root cause analysis

        Returns:
            Dictionary with impact assessment and scores
        """
        incident_str = json.dumps(incident_data, indent=2)
        evidence_str = json.dumps(evidence_summary, indent=2)
        analysis_str = json.dumps(analysis, indent=2)

        prompt = self.IMPACT_ASSESSMENT_PROMPT.format(
            incident_data=incident_str,
            evidence_summary=evidence_str,
            analysis=analysis_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "impact_assessment": {}}

    async def synthesize_lessons_learned(
        self,
        incident_data: Dict[str, Any],
        analysis: Dict[str, Any],
        similar_incidents: List[Dict[str, Any]],
        detected_patterns: List[Dict[str, Any]],
        preventive_measures: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Synthesize lessons learned from the incident.

        Args:
            incident_data: Incident information
            analysis: Root cause analysis
            similar_incidents: Similar historical incidents
            detected_patterns: Detected patterns
            preventive_measures: Proposed preventive measures

        Returns:
            Dictionary with lessons learned and follow-up actions
        """
        incident_str = json.dumps(incident_data, indent=2)
        analysis_str = json.dumps(analysis, indent=2)
        similar_str = self._format_similar_incidents(similar_incidents)
        patterns_str = json.dumps(detected_patterns, indent=2)
        measures_str = json.dumps(preventive_measures, indent=2)[:1500]

        prompt = self.LESSONS_LEARNED_PROMPT.format(
            incident_data=incident_str,
            analysis=analysis_str,
            similar_incidents=similar_str,
            detected_patterns=patterns_str,
            preventive_measures=measures_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "lessons_learned": {}}

    async def generate_action_items(
        self,
        incident_data: Dict[str, Any],
        analysis: Dict[str, Any],
        learning_insights: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate prioritized action items.

        Args:
            incident_data: Incident information
            analysis: Root cause analysis
            learning_insights: Learning insights

        Returns:
            Dictionary with action items and quick wins
        """
        incident_str = json.dumps(incident_data, indent=2)
        analysis_str = json.dumps(analysis, indent=2)
        learning_str = json.dumps(learning_insights, indent=2)[:2000]

        prompt = self.ACTION_ITEMS_PROMPT.format(
            incident_data=incident_str,
            analysis=analysis_str,
            learning_insights=learning_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "action_items": []}

    async def enhance_documentation(
        self,
        incident_data: Dict[str, Any],
        evidence_summary: Dict[str, Any],
        timeline: List[Dict[str, Any]],
        analysis: Dict[str, Any],
        learning_insights: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform comprehensive documentation enhancement.

        Runs multiple generation passes to provide complete enhanced documentation.

        Args:
            incident_data: Incident information
            evidence_summary: Summary of collected evidence
            timeline: Timeline events
            analysis: Root cause analysis
            learning_insights: Learning insights

        Returns:
            Dictionary with comprehensive enhanced documentation
        """
        # Create timeline summary for executive summary
        timeline_summary = self._create_timeline_summary(timeline, incident_data)

        # Generate executive summary
        exec_result = await self.generate_executive_summary(
            incident_data, analysis, timeline_summary, learning_insights
        )

        # Generate technical summary
        tech_result = await self.generate_technical_summary(
            incident_data, evidence_summary, analysis, timeline
        )

        # Assess impact
        impact_result = await self.assess_impact(
            incident_data, evidence_summary, analysis
        )

        # Extract similar incidents and patterns from learning insights
        similar_incidents = learning_insights.get("similar_incidents", [])
        detected_patterns = learning_insights.get("detected_patterns", [])
        preventive_measures = learning_insights.get("preventive_measures", [])

        # Synthesize lessons learned
        lessons_result = await self.synthesize_lessons_learned(
            incident_data, analysis, similar_incidents, detected_patterns, preventive_measures
        )

        # Generate action items
        actions_result = await self.generate_action_items(
            incident_data, analysis, learning_insights
        )

        # Combine all results
        return {
            "enhanced": True,
            "executive_summary": exec_result.get("executive_summary", {}),
            "key_metrics": exec_result.get("key_metrics", {}),
            "technical_summary": tech_result.get("technical_summary", {}),
            "impact_assessment": impact_result.get("impact_assessment", {}),
            "impact_score": impact_result.get("impact_score", {}),
            "lessons_learned": lessons_result.get("lessons_learned", {}),
            "organizational_themes": lessons_result.get("organizational_themes", []),
            "follow_up_actions": lessons_result.get("follow_up_actions", []),
            "enhanced_action_items": actions_result.get("action_items", []),
            "quick_wins": actions_result.get("quick_wins", []),
            "llm_provider": self.provider.provider_name,
            "llm_model": self.provider.model,
        }

    def _format_timeline_events(
        self,
        events: List[Dict[str, Any]],
        max_events: int = 30
    ) -> str:
        """Format timeline events for prompt inclusion.

        Args:
            events: List of timeline events
            max_events: Maximum number of events to include

        Returns:
            Formatted string representation
        """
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

    def _format_similar_incidents(
        self,
        incidents: List[Dict[str, Any]],
        max_incidents: int = 5
    ) -> str:
        """Format similar incidents for prompt inclusion.

        Args:
            incidents: List of similar incidents
            max_incidents: Maximum number to include

        Returns:
            Formatted string representation
        """
        if not incidents:
            return "No similar historical incidents found."

        lines = []
        for i, inc in enumerate(incidents[:max_incidents], 1):
            data = inc.get("data", inc)
            score = inc.get("similarity_score", inc.get("score", "N/A"))
            lines.append(f"""
--- Incident {i} (Similarity: {score}) ---
ID: {data.get('incident_id', 'unknown')}
Title: {data.get('title', 'N/A')}
Severity: {data.get('severity', 'N/A')}
Resolution: {data.get('resolution', 'N/A')}
""")
        return "\n".join(lines)

    def _create_timeline_summary(
        self,
        timeline: List[Dict[str, Any]],
        incident_data: Dict[str, Any]
    ) -> str:
        """Create a brief timeline summary for executive summary.

        Args:
            timeline: Timeline events
            incident_data: Incident data

        Returns:
            Brief timeline summary string
        """
        if not timeline:
            return "No timeline events available."

        first_event = timeline[0] if timeline else {}
        last_event = timeline[-1] if timeline else {}

        start_time = incident_data.get("start_time", first_event.get("timestamp", "Unknown"))
        end_time = incident_data.get("end_time", last_event.get("timestamp", "Unknown"))

        summary_parts = [
            f"Timeline spans from {start_time} to {end_time}",
            f"Total events: {len(timeline)}"
        ]

        # Count event types
        event_types = {}
        for event in timeline:
            etype = event.get("type", "unknown")
            event_types[etype] = event_types.get(etype, 0) + 1

        if event_types:
            types_str = ", ".join([f"{count} {etype}" for etype, count in event_types.items()])
            summary_parts.append(f"Event breakdown: {types_str}")

        # Get key severity events
        critical_events = [e for e in timeline if e.get("severity") in ["critical", "error"]]
        if critical_events:
            summary_parts.append(f"Critical/Error events: {len(critical_events)}")

        return ". ".join(summary_parts)

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics.

        Returns:
            Dictionary with analyzer stats
        """
        return {
            "analyzer": "documentation",
            "provider": self.provider.provider_name,
            "model": self.provider.model,
            "available": self.provider.is_available,
        }
