"""Learning-specific LLM analyzer for pattern analysis and insights.

This module provides the LearningAnalyzer class which wraps LLM providers
to provide learning-specific analysis capabilities including:
- Semantic similarity analysis between incidents
- Pattern description and significance analysis
- Intelligent preventive measure generation
- Trend analysis and predictions
- Root cause relationship mapping
"""

import json
from typing import Any, Dict, List, Optional

from reasoning.providers.base_provider import BaseLLMProvider


class LearningAnalyzer:
    """LLM-powered learning analyzer for incident pattern analysis.

    Provides specialized analysis capabilities for learning from incidents:
    - Analyzes semantic similarity between incidents
    - Generates meaningful pattern descriptions
    - Creates context-aware preventive measures
    - Identifies trends and makes predictions
    - Maps relationships between root causes

    Attributes:
        provider: The LLM provider instance for generating analysis
    """

    # Prompt for analyzing incident similarity
    SIMILARITY_ANALYSIS_PROMPT = """You are an expert SRE analyzing incident patterns.
Compare the current incident with similar historical incidents to identify meaningful connections.

Current Incident:
{current_incident}

Similar Historical Incidents:
{similar_incidents}

Analyze the similarities and differences:
1. What technical factors make these incidents similar?
2. Are there common root causes or contributing factors?
3. What lessons from past incidents apply to this one?
4. Are there any differences that suggest different mitigation strategies?

Return your analysis as JSON:
{{
    "similarity_analysis": [
        {{
            "incident_id": "historical incident ID",
            "similarity_type": "root_cause|symptom|affected_system|failure_mode",
            "similarity_score": 0.85,
            "common_factors": ["factor 1", "factor 2"],
            "key_differences": ["difference 1"],
            "applicable_lessons": ["lesson 1", "lesson 2"]
        }}
    ],
    "cross_incident_insights": [
        {{
            "insight": "Description of cross-incident insight",
            "confidence": 0.8,
            "evidence": ["supporting point 1", "supporting point 2"]
        }}
    ],
    "recommended_focus_areas": ["area 1", "area 2"]
}}"""

    # Prompt for pattern analysis and description
    PATTERN_ANALYSIS_PROMPT = """You are analyzing incident patterns to identify systemic issues.

Detected Patterns:
{patterns}

Incident Context:
{incident_context}

Historical Pattern Statistics:
{pattern_stats}

For each pattern:
1. Explain why this pattern is significant
2. Identify the underlying systemic cause
3. Assess the risk if unaddressed
4. Suggest targeted interventions

Return your analysis as JSON:
{{
    "pattern_analysis": [
        {{
            "pattern_type": "recurring_root_cause|time_pattern|deployment_correlation|team_pattern",
            "description": "Human-readable pattern description",
            "significance": "high|medium|low",
            "underlying_cause": "Root systemic cause",
            "risk_assessment": {{
                "likelihood_of_recurrence": "high|medium|low",
                "potential_impact": "high|medium|low",
                "time_to_next_occurrence": "estimated timeframe"
            }},
            "intervention": {{
                "immediate_action": "What to do now",
                "long_term_fix": "Permanent solution",
                "owner": "Suggested team/role to own this"
            }}
        }}
    ],
    "systemic_issues": [
        {{
            "issue": "Description of systemic issue",
            "affected_patterns": ["pattern 1", "pattern 2"],
            "recommended_initiative": "Strategic recommendation"
        }}
    ],
    "pattern_correlations": [
        {{
            "patterns": ["pattern A", "pattern B"],
            "correlation": "How these patterns are related",
            "combined_risk": "Risk when patterns co-occur"
        }}
    ]
}}"""

    # Prompt for generating preventive measures
    PREVENTIVE_MEASURES_PROMPT = """You are an expert SRE creating actionable preventive measures.

Current Incident Analysis:
{current_analysis}

Detected Patterns:
{patterns}

Similar Incidents and Their Resolutions:
{similar_resolutions}

Generate comprehensive preventive measures that:
1. Address immediate risks from this incident
2. Prevent recurrence of detected patterns
3. Apply lessons from similar incidents
4. Improve overall system resilience

Return your analysis as JSON:
{{
    "preventive_measures": [
        {{
            "priority": "critical|high|medium|low",
            "category": "architecture|monitoring|process|automation|training|documentation",
            "title": "Brief title",
            "description": "Detailed description of the measure",
            "rationale": "Why this measure is important",
            "implementation": {{
                "effort": "small|medium|large",
                "timeline": "immediate|short_term|long_term",
                "dependencies": ["dependency 1"],
                "success_metrics": ["metric 1", "metric 2"]
            }},
            "expected_impact": {{
                "risk_reduction": "high|medium|low",
                "incident_prevention": "Specific incidents this would prevent",
                "additional_benefits": ["benefit 1"]
            }},
            "based_on": "pattern|similar_incident|current_analysis"
        }}
    ],
    "quick_wins": [
        {{
            "action": "Simple action that can be done immediately",
            "impact": "Expected impact",
            "effort": "minimal"
        }}
    ],
    "strategic_initiatives": [
        {{
            "initiative": "Larger strategic effort",
            "scope": "Description of scope",
            "business_case": "Why leadership should prioritize this"
        }}
    ]
}}"""

    # Prompt for trend analysis
    TREND_ANALYSIS_PROMPT = """You are analyzing incident trends to predict and prevent future issues.

Recent Incident History:
{incident_history}

Pattern Statistics:
{pattern_stats}

Current Incident:
{current_incident}

Analyze trends and make predictions:
1. Are incidents increasing, decreasing, or stable?
2. Are there emerging patterns not yet detected?
3. What incidents are likely to occur next?
4. What proactive measures could prevent future incidents?

Return your analysis as JSON:
{{
    "trend_analysis": {{
        "overall_trend": "improving|stable|degrading",
        "trend_confidence": 0.8,
        "trend_factors": ["factor driving the trend"],
        "rate_of_change": "Description of how fast things are changing"
    }},
    "emerging_patterns": [
        {{
            "pattern": "Description of emerging pattern",
            "early_indicators": ["indicator 1", "indicator 2"],
            "confidence": 0.7,
            "recommended_monitoring": "How to track this pattern"
        }}
    ],
    "predictions": [
        {{
            "prediction": "What might happen",
            "probability": "high|medium|low",
            "timeframe": "When this might occur",
            "prevention_opportunity": "How to prevent this",
            "early_warning_signs": ["sign 1", "sign 2"]
        }}
    ],
    "proactive_recommendations": [
        {{
            "recommendation": "Proactive measure",
            "addresses": "What this prevents",
            "priority": "high|medium|low"
        }}
    ]
}}"""

    # Prompt for root cause relationship mapping
    ROOT_CAUSE_MAPPING_PROMPT = """You are mapping relationships between root causes across incidents.

Root Causes from Current and Historical Incidents:
{root_causes}

Affected Systems:
{affected_systems}

Analyze the relationships between root causes:
1. Which root causes are fundamentally the same issue?
2. Which root causes share common contributing factors?
3. Are there root causes that trigger other root causes?
4. What are the deepest underlying issues?

Return your analysis as JSON:
{{
    "root_cause_clusters": [
        {{
            "cluster_name": "Name for this group of related causes",
            "root_causes": ["cause 1", "cause 2"],
            "common_factor": "What these causes share",
            "fundamental_issue": "The deepest underlying problem"
        }}
    ],
    "causal_chains": [
        {{
            "trigger": "Initial cause",
            "intermediate": ["intermediate cause"],
            "final_effect": "Ultimate impact",
            "breaking_points": ["Where to intervene"]
        }}
    ],
    "systemic_root_causes": [
        {{
            "cause": "Systemic issue",
            "manifestations": ["How it appears as different incidents"],
            "scope": "How widespread this issue is",
            "resolution_approach": "How to address at the root"
        }}
    ],
    "priority_fixes": [
        {{
            "fix": "What to fix",
            "addresses_causes": ["list of root causes this fixes"],
            "impact_multiplier": "How many issues this resolves"
        }}
    ]
}}"""

    def __init__(self, provider: BaseLLMProvider):
        """Initialize the learning analyzer.

        Args:
            provider: LLM provider instance for generating analysis
        """
        self.provider = provider

    async def analyze_similarity(
        self,
        current_incident: Dict[str, Any],
        similar_incidents: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze semantic similarity between incidents.

        Args:
            current_incident: Current incident data
            similar_incidents: List of similar historical incidents

        Returns:
            Dictionary with similarity analysis, insights, and focus areas
        """
        current_str = self._format_incident(current_incident)
        similar_str = self._format_similar_incidents(similar_incidents)

        prompt = self.SIMILARITY_ANALYSIS_PROMPT.format(
            current_incident=current_str,
            similar_incidents=similar_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "similarity_analysis": []}

    async def analyze_patterns(
        self,
        patterns: List[Dict[str, Any]],
        incident_context: Dict[str, Any],
        pattern_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze detected patterns for significance and interventions.

        Args:
            patterns: List of detected patterns
            incident_context: Current incident context
            pattern_stats: Historical pattern statistics

        Returns:
            Dictionary with pattern analysis, systemic issues, and correlations
        """
        patterns_str = json.dumps(patterns, indent=2)
        context_str = json.dumps(incident_context, indent=2)
        stats_str = json.dumps(pattern_stats, indent=2)

        prompt = self.PATTERN_ANALYSIS_PROMPT.format(
            patterns=patterns_str,
            incident_context=context_str,
            pattern_stats=stats_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "pattern_analysis": []}

    async def generate_preventive_measures(
        self,
        current_analysis: Dict[str, Any],
        patterns: List[Dict[str, Any]],
        similar_incidents: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate intelligent preventive measures.

        Args:
            current_analysis: Current incident analysis
            patterns: Detected patterns
            similar_incidents: Similar historical incidents with resolutions

        Returns:
            Dictionary with preventive measures, quick wins, and strategic initiatives
        """
        analysis_str = json.dumps(current_analysis, indent=2)
        patterns_str = json.dumps(patterns, indent=2)
        resolutions_str = self._format_resolutions(similar_incidents)

        prompt = self.PREVENTIVE_MEASURES_PROMPT.format(
            current_analysis=analysis_str,
            patterns=patterns_str,
            similar_resolutions=resolutions_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "preventive_measures": []}

    async def analyze_trends(
        self,
        incident_history: List[Dict[str, Any]],
        pattern_stats: Dict[str, Any],
        current_incident: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze trends and make predictions.

        Args:
            incident_history: List of recent incidents
            pattern_stats: Pattern statistics
            current_incident: Current incident

        Returns:
            Dictionary with trend analysis, emerging patterns, and predictions
        """
        history_str = self._format_incident_history(incident_history)
        stats_str = json.dumps(pattern_stats, indent=2)
        current_str = self._format_incident(current_incident)

        prompt = self.TREND_ANALYSIS_PROMPT.format(
            incident_history=history_str,
            pattern_stats=stats_str,
            current_incident=current_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "trend_analysis": {}}

    async def map_root_causes(
        self,
        root_causes: List[Dict[str, Any]],
        affected_systems: List[str]
    ) -> Dict[str, Any]:
        """Map relationships between root causes.

        Args:
            root_causes: List of root causes from current and historical incidents
            affected_systems: List of affected systems

        Returns:
            Dictionary with root cause clusters, causal chains, and priority fixes
        """
        causes_str = json.dumps(root_causes, indent=2)
        systems_str = json.dumps(affected_systems, indent=2)

        prompt = self.ROOT_CAUSE_MAPPING_PROMPT.format(
            root_causes=causes_str,
            affected_systems=systems_str
        )

        try:
            result = await self.provider.analyze_json(prompt)
            return result if isinstance(result, dict) else {}
        except Exception as e:
            return {"error": str(e), "root_cause_clusters": []}

    async def enhance_learning(
        self,
        current_incident: Dict[str, Any],
        current_analysis: Dict[str, Any],
        similar_incidents: List[Dict[str, Any]],
        detected_patterns: List[Dict[str, Any]],
        pattern_stats: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Perform comprehensive learning enhancement.

        Runs multiple analysis passes to provide complete learning insights.

        Args:
            current_incident: Current incident data
            current_analysis: Current incident analysis
            similar_incidents: Similar historical incidents
            detected_patterns: Detected patterns
            pattern_stats: Pattern statistics

        Returns:
            Dictionary with comprehensive learning insights
        """
        # Run similarity analysis
        similarity_result = await self.analyze_similarity(
            current_incident, similar_incidents
        )

        # Run pattern analysis
        pattern_result = await self.analyze_patterns(
            detected_patterns,
            current_incident,
            pattern_stats
        )

        # Generate preventive measures
        measures_result = await self.generate_preventive_measures(
            current_analysis,
            detected_patterns,
            similar_incidents
        )

        # Combine all results
        return {
            "enhanced": True,
            "similarity_insights": similarity_result.get("similarity_analysis", []),
            "cross_incident_insights": similarity_result.get("cross_incident_insights", []),
            "focus_areas": similarity_result.get("recommended_focus_areas", []),
            "pattern_insights": pattern_result.get("pattern_analysis", []),
            "systemic_issues": pattern_result.get("systemic_issues", []),
            "pattern_correlations": pattern_result.get("pattern_correlations", []),
            "enhanced_measures": measures_result.get("preventive_measures", []),
            "quick_wins": measures_result.get("quick_wins", []),
            "strategic_initiatives": measures_result.get("strategic_initiatives", []),
            "llm_provider": self.provider.provider_name,
            "llm_model": self.provider.model,
        }

    def _format_incident(self, incident: Dict[str, Any]) -> str:
        """Format incident for prompt inclusion.

        Args:
            incident: Incident data

        Returns:
            Formatted string representation
        """
        return f"""
Incident ID: {incident.get('incident_id', 'unknown')}
Title: {incident.get('title', 'N/A')}
Severity: {incident.get('severity', 'N/A')}
Start Time: {incident.get('start_time', 'N/A')}
Affected Services: {', '.join(incident.get('affected_services', []))}

Root Cause Analysis:
{json.dumps(incident.get('root_cause_analysis', {}), indent=2)[:1000]}
"""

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
        lines = []
        for i, inc in enumerate(incidents[:max_incidents], 1):
            data = inc.get('data', inc)
            lines.append(f"""
--- Incident {i} (Similarity: {inc.get('score', 'N/A')}) ---
ID: {data.get('incident_id', 'unknown')}
Title: {data.get('title', 'N/A')}
Severity: {data.get('severity', 'N/A')}
Root Causes: {self._extract_root_causes(data)}
Resolution: {data.get('resolution', 'N/A')}
""")
        return "\n".join(lines)

    def _format_resolutions(
        self,
        incidents: List[Dict[str, Any]],
        max_incidents: int = 5
    ) -> str:
        """Format incident resolutions for prompt inclusion.

        Args:
            incidents: List of incidents
            max_incidents: Maximum number to include

        Returns:
            Formatted string representation
        """
        lines = []
        for i, inc in enumerate(incidents[:max_incidents], 1):
            data = inc.get('data', inc)
            lines.append(f"""
--- Resolution {i} ---
Incident: {data.get('title', 'N/A')}
Root Cause: {self._extract_root_causes(data)}
Resolution: {data.get('resolution', 'N/A')}
Recommendations: {json.dumps(data.get('recommendations', []), indent=2)[:500]}
""")
        return "\n".join(lines)

    def _format_incident_history(
        self,
        incidents: List[Dict[str, Any]],
        max_incidents: int = 10
    ) -> str:
        """Format incident history for trend analysis.

        Args:
            incidents: List of historical incidents
            max_incidents: Maximum number to include

        Returns:
            Formatted string representation
        """
        lines = []
        for i, inc in enumerate(incidents[:max_incidents], 1):
            data = inc.get('data', inc)
            lines.append(
                f"{i}. [{data.get('start_time', 'N/A')}] "
                f"{data.get('severity', 'N/A').upper()}: "
                f"{data.get('title', 'N/A')} "
                f"(Services: {', '.join(data.get('affected_services', []))})"
            )
        return "\n".join(lines)

    def _extract_root_causes(self, incident: Dict[str, Any]) -> str:
        """Extract root causes from incident data.

        Args:
            incident: Incident data

        Returns:
            Formatted root causes string
        """
        rca = incident.get('root_cause_analysis', {})
        root_causes = rca.get('root_causes', [])

        if not root_causes:
            return "N/A"

        causes = []
        for rc in root_causes[:3]:
            desc = rc.get('description', '') or rc.get('hypothesis', '')
            if desc:
                causes.append(desc[:100])

        return "; ".join(causes) if causes else "N/A"

    def get_stats(self) -> Dict[str, Any]:
        """Get analyzer statistics.

        Returns:
            Dictionary with analyzer stats
        """
        return {
            "analyzer": "learning",
            "provider": self.provider.provider_name,
            "model": self.provider.model,
            "available": self.provider.is_available,
        }
