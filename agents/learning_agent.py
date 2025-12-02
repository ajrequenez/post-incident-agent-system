"""Learning agent that identifies patterns across incidents."""

import asyncio
from typing import Dict, Any, List, Optional

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType
from memory.incident_store import IncidentStore
from reasoning.providers.base_provider import BaseLLMProvider


class LearningAgent(BaseAgent):
    """Agent responsible for learning from historical incidents and detecting patterns.

    This agent:
    1. Finds similar historical incidents
    2. Detects patterns (recurring causes, time patterns, deployment correlations)
    3. Generates preventive measures
    4. Optionally uses LLM to enhance analysis with:
       - Semantic similarity analysis
       - Intelligent pattern descriptions
       - Context-aware preventive measures
       - Trend analysis and predictions

    Attributes:
        incident_store: Storage for incidents and patterns
        llm_provider: Optional LLM provider for enhanced analysis
        learning_analyzer: LearningAnalyzer instance if LLM is configured
    """

    def __init__(
        self,
        name: str,
        correlation_id: str,
        incident_store: Optional[IncidentStore] = None,
        tracer=None,
        llm_provider: Optional[BaseLLMProvider] = None
    ):
        """Initialize learning agent.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            incident_store: Incident storage system
            tracer: Optional system tracer for observability
            llm_provider: Optional LLM provider for enhanced analysis
        """
        super().__init__(name, correlation_id, heartbeat_interval=30.0, tracer=tracer)
        self.incident_store = incident_store or IncidentStore()
        self.llm_provider = llm_provider
        self.learning_analyzer = None

        # Initialize learning analyzer if LLM provider is available
        if self.llm_provider:
            try:
                from reasoning.analyzers.learning_analyzer import LearningAnalyzer
                self.learning_analyzer = LearningAnalyzer(self.llm_provider)
                self.logger.info(
                    f"Learning analyzer initialized",
                    extra={'extra_fields': {
                        'provider': self.llm_provider.provider_name,
                        'model': self.llm_provider.model
                    }}
                )
            except ImportError as e:
                self.logger.warning(f"Could not import LearningAnalyzer: {e}")

    def has_llm(self) -> bool:
        """Check if this agent has an LLM provider configured.

        Returns:
            True if LLM provider is available
        """
        return self.llm_provider is not None and self.learning_analyzer is not None

    async def process_task(self, message: Message):
        """Process learning task.

        Args:
            message: Task message with incident data
        """
        incident_data = message.payload.get('incident', {})
        analysis = message.payload.get('analysis', {})
        incident_id = incident_data.get('incident_id', 'unknown')

        self.logger.info(f"Learning from incident: {incident_id}")

        try:
            # Simulate learning work
            await asyncio.sleep(0.3)

            # Combine incident data with analysis for storage
            full_incident = {
                **incident_data,
                'root_cause_analysis': analysis
            }

            # Find similar incidents
            similar_incidents = self.incident_store.search_similar(full_incident, limit=5)

            # Detect patterns
            detected_patterns = self.incident_store.detect_patterns(full_incident)

            # Generate preventive measures (basic)
            preventive_measures = self._generate_preventive_measures(
                similar_incidents,
                detected_patterns,
                analysis
            )

            # Get pattern stats
            pattern_stats = self.incident_store.get_pattern_stats()

            # Build learning insights
            learning_insights = {
                'similar_incidents': similar_incidents,
                'detected_patterns': detected_patterns,
                'preventive_measures': preventive_measures,
                'pattern_stats': pattern_stats,
                'enhanced': False
            }

            # Enhance with LLM if available
            if self.has_llm():
                self.logger.info("Enhancing learning with LLM analysis...")
                try:
                    enhanced_result = await self.learning_analyzer.enhance_learning(
                        current_incident=full_incident,
                        current_analysis=analysis,
                        similar_incidents=similar_incidents,
                        detected_patterns=detected_patterns,
                        pattern_stats=pattern_stats
                    )

                    # Merge enhanced results
                    learning_insights.update({
                        'enhanced': True,
                        'similarity_insights': enhanced_result.get('similarity_insights', []),
                        'cross_incident_insights': enhanced_result.get('cross_incident_insights', []),
                        'focus_areas': enhanced_result.get('focus_areas', []),
                        'pattern_insights': enhanced_result.get('pattern_insights', []),
                        'systemic_issues': enhanced_result.get('systemic_issues', []),
                        'pattern_correlations': enhanced_result.get('pattern_correlations', []),
                        'enhanced_measures': enhanced_result.get('enhanced_measures', []),
                        'quick_wins': enhanced_result.get('quick_wins', []),
                        'strategic_initiatives': enhanced_result.get('strategic_initiatives', []),
                        'llm_provider': self.llm_provider.provider_name,
                        'llm_model': self.llm_provider.model,
                    })

                    # Merge enhanced measures with basic measures
                    if enhanced_result.get('enhanced_measures'):
                        learning_insights['preventive_measures'] = self._merge_measures(
                            preventive_measures,
                            enhanced_result.get('enhanced_measures', [])
                        )

                    self.logger.info(
                        f"Learning enhanced with LLM",
                        extra={'extra_fields': {
                            'similarity_insights': len(learning_insights.get('similarity_insights', [])),
                            'pattern_insights': len(learning_insights.get('pattern_insights', [])),
                            'enhanced_measures': len(learning_insights.get('enhanced_measures', []))
                        }}
                    )

                except Exception as e:
                    self.logger.warning(
                        f"LLM enhancement failed, using basic learning: {e}",
                        exc_info=True
                    )
                    learning_insights['llm_error'] = str(e)

            # Store the incident for future learning
            self.incident_store.store_incident(full_incident)

            # Send completion message
            response = Message(
                msg_type=MessageType.TASK_COMPLETED,
                sender=self.name,
                receiver=message.sender,
                payload={
                    'learning_insights': learning_insights,
                    'incident_id': incident_id
                },
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )

            await self.send_message(response)

            self.logger.info(
                f"Learning completed for incident: {incident_id}",
                extra={
                    'extra_fields': {
                        'similar_incidents': len(similar_incidents),
                        'patterns_detected': len(detected_patterns),
                        'preventive_measures': len(learning_insights.get('preventive_measures', [])),
                        'enhanced': learning_insights.get('enhanced', False)
                    }
                }
            )

        except Exception as e:
            self.logger.error(f"Failed to learn from incident: {e}", exc_info=True)
            error_response = Message(
                msg_type=MessageType.TASK_FAILED,
                sender=self.name,
                receiver=message.sender,
                payload={'error': str(e), 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )
            await self.send_message(error_response)

    def _generate_preventive_measures(
        self,
        similar_incidents: List[Dict[str, Any]],
        detected_patterns: List[Dict[str, Any]],
        current_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate preventive measures based on patterns and history.

        Args:
            similar_incidents: List of similar past incidents
            detected_patterns: Detected patterns
            current_analysis: Current incident analysis

        Returns:
            List of preventive measures
        """
        measures = []

        # Generate measures from detected patterns
        for pattern in detected_patterns:
            if pattern['type'] == 'recurring_root_cause':
                measures.append({
                    'priority': 'high',
                    'category': 'process_improvement',
                    'measure': f"Implement automated checks to prevent: {pattern['pattern'][:80]}",
                    'reasoning': f"This issue has occurred {pattern['occurrences']} times",
                    'based_on': 'recurring_pattern'
                })

                measures.append({
                    'priority': 'high',
                    'category': 'monitoring',
                    'measure': f"Add proactive monitoring for early detection of this pattern",
                    'reasoning': f"Recurring issue detected {pattern['occurrences']} times",
                    'based_on': 'recurring_pattern'
                })

            elif pattern['type'] == 'deployment_correlation':
                measures.append({
                    'priority': 'high',
                    'category': 'deployment_process',
                    'measure': "Implement stricter pre-deployment testing and canary releases",
                    'reasoning': f"Deployment issues detected {pattern['occurrences']} times",
                    'based_on': 'deployment_pattern'
                })

                measures.append({
                    'priority': 'medium',
                    'category': 'deployment_process',
                    'measure': "Add automated rollback triggers for deployment anomalies",
                    'reasoning': "Prevent deployment-related incidents from escalating",
                    'based_on': 'deployment_pattern'
                })

            elif pattern['type'] == 'time_pattern':
                measures.append({
                    'priority': 'medium',
                    'category': 'capacity_planning',
                    'measure': f"Investigate capacity/load during: {pattern['pattern']}",
                    'reasoning': f"Time-based pattern detected with {pattern['occurrences']} occurrences",
                    'based_on': 'time_pattern'
                })

            elif pattern['type'] == 'team_pattern':
                measures.append({
                    'priority': 'medium',
                    'category': 'training',
                    'measure': f"Provide additional training and review processes for team",
                    'reasoning': f"Multiple incidents ({pattern['occurrences']}) from same team",
                    'based_on': 'team_pattern'
                })

        # Generate measures from similar incidents
        if similar_incidents:
            # Find common solutions from similar incidents
            common_recommendations = self._extract_common_recommendations(similar_incidents)

            for rec in common_recommendations:
                measures.append({
                    'priority': 'medium',
                    'category': 'best_practice',
                    'measure': rec,
                    'reasoning': f"Effective solution in {len(similar_incidents)} similar incidents",
                    'based_on': 'historical_incidents'
                })

        # Generate measures from current failure pattern
        failure_pattern = current_analysis.get('failure_pattern')

        if failure_pattern == 'cascade':
            measures.append({
                'priority': 'high',
                'category': 'architecture',
                'measure': "Implement circuit breakers and bulkheads to prevent cascade failures",
                'reasoning': "Cascade failure pattern detected in current incident",
                'based_on': 'failure_pattern'
            })

        elif failure_pattern == 'performance_degradation':
            measures.append({
                'priority': 'high',
                'category': 'monitoring',
                'measure': "Enhance performance monitoring and set up degradation alerts",
                'reasoning': "Performance degradation pattern detected",
                'based_on': 'failure_pattern'
            })

        # Deduplicate similar measures
        unique_measures = []
        seen_measures = set()

        for measure in measures:
            measure_key = measure['measure'][:50].lower()
            if measure_key not in seen_measures:
                seen_measures.add(measure_key)
                unique_measures.append(measure)

        # Sort by priority
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        unique_measures.sort(key=lambda m: priority_order.get(m['priority'], 3))

        return unique_measures[:10]  # Return top 10 measures

    def _merge_measures(
        self,
        basic_measures: List[Dict[str, Any]],
        enhanced_measures: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Merge basic and enhanced preventive measures.

        Args:
            basic_measures: Basic rule-based measures
            enhanced_measures: LLM-generated enhanced measures

        Returns:
            Merged and deduplicated list of measures
        """
        # Start with enhanced measures (higher quality)
        merged = list(enhanced_measures)
        seen_titles = {m.get('title', m.get('measure', ''))[:50].lower() for m in enhanced_measures}

        # Add basic measures that aren't duplicates
        for measure in basic_measures:
            measure_key = measure.get('measure', '')[:50].lower()
            if measure_key not in seen_titles:
                seen_titles.add(measure_key)
                merged.append(measure)

        # Sort by priority
        priority_order = {'critical': 0, 'high': 1, 'medium': 2, 'low': 3}
        merged.sort(key=lambda m: priority_order.get(m.get('priority', 'low'), 4))

        return merged[:15]  # Return top 15 measures

    def _extract_common_recommendations(self, similar_incidents: List[Dict[str, Any]]) -> List[str]:
        """Extract common recommendations from similar incidents.

        Args:
            similar_incidents: List of similar incidents

        Returns:
            List of common recommendations
        """
        recommendations = []

        for incident in similar_incidents[:3]:  # Top 3 similar
            incident_data = incident.get('data', {})

            # Extract recommendations from the incident report
            if 'recommendations' in incident_data:
                recommendations.extend(incident_data['recommendations'][:2])

        # Return unique recommendations
        return list(set(recommendations))[:5]
