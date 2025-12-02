"""Root cause analyzer agent that identifies failure causes."""

import asyncio
from typing import Dict, Any, List, Optional, Union

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType
from reasoning.llm_analyzer import LLMAnalyzer
from reasoning.providers.base_provider import BaseLLMProvider


class RootCauseAnalyzerAgent(BaseAgent):
    """Agent responsible for analyzing timeline to identify root causes."""

    def __init__(
        self,
        name: str,
        correlation_id: str,
        llm_analyzer: Optional[LLMAnalyzer] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        tracer=None
    ):
        """Initialize root cause analyzer.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            llm_analyzer: Optional LLM analyzer for intelligent analysis (legacy)
            llm_provider: Optional LLM provider for intelligent analysis (new)
            tracer: Optional system tracer for observability

        Note:
            If both llm_analyzer and llm_provider are provided, llm_analyzer takes precedence.
            If only llm_provider is provided, an LLMAnalyzer will be created wrapping it.
        """
        super().__init__(name, correlation_id, heartbeat_interval=30.0, tracer=tracer)

        # Handle both legacy LLMAnalyzer and new provider interface
        if llm_analyzer:
            self.llm_analyzer = llm_analyzer
        elif llm_provider:
            # Create an LLMAnalyzer wrapping the provider
            self.llm_analyzer = LLMAnalyzer(provider=llm_provider)
        else:
            self.llm_analyzer = None

        self.evidence_cache = None  # Cache evidence for LLM analysis

    async def process_task(self, message: Message):
        """Process root cause analysis task.

        Args:
            message: Task message with timeline data
        """
        timeline_data = message.payload.get('timeline', [])
        incident_id = message.payload.get('incident_id', 'unknown')
        evidence = message.payload.get('evidence', {})  # Get evidence for LLM analysis

        # Handle both old format (list) and new format (dict with 'events' key)
        if isinstance(timeline_data, dict):
            timeline = timeline_data.get('events', [])
            # Store enhanced timeline data for potential use
            self.timeline_insights = {
                'key_events': timeline_data.get('key_events', []),
                'phases': timeline_data.get('phases', []),
                'anomalies': timeline_data.get('anomalies', []),
                'summary': timeline_data.get('summary', ''),
                'enhanced': timeline_data.get('enhanced', False)
            }
        else:
            timeline = timeline_data
            self.timeline_insights = {}

        self.logger.info(f"Analyzing root cause for incident: {incident_id}")

        # Cache evidence for LLM analysis
        self.evidence_cache = evidence

        try:
            # Simulate root cause analysis
            await asyncio.sleep(0.5)  # Simulate async work

            analysis = await self._analyze_root_cause(timeline, evidence)

            # Send completion message back to orchestrator
            response = Message(
                msg_type=MessageType.ROOT_CAUSE_IDENTIFIED,
                sender=self.name,
                receiver=message.sender,
                payload={'analysis': analysis, 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )

            await self.send_message(response)

            self.logger.info(f"Root cause analysis completed for incident: {incident_id}")

        except Exception as e:
            self.logger.error(f"Failed to analyze root cause: {e}", exc_info=True)
            error_response = Message(
                msg_type=MessageType.TASK_FAILED,
                sender=self.name,
                receiver=message.sender,
                payload={'error': str(e), 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )
            await self.send_message(error_response)

    async def _analyze_root_cause(self, timeline: List[Dict[str, Any]],
                                  evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze timeline to identify root causes.

        Args:
            timeline: Chronological list of events
            evidence: Evidence dictionary with logs, metrics, alerts, etc.

        Returns:
            Root cause analysis results
        """
        if self.llm_analyzer:
            return await self._llm_enhanced_analysis(timeline, evidence)
        else:
            return await self._traditional_analysis(timeline)

    async def _llm_enhanced_analysis(self, timeline: List[Dict[str, Any]],
                                    evidence: Dict[str, Any]) -> Dict[str, Any]:
        """Perform LLM-enhanced root cause analysis.

        Args:
            timeline: Chronological list of events
            evidence: Evidence dictionary

        Returns:
            Enhanced analysis with LLM insights
        """
        self.logger.info("Using LLM for intelligent root cause analysis")

        # Check if analyzer has async methods (HybridAnalyzer) or sync methods (LLMAnalyzer)
        import inspect
        is_async_analyzer = inspect.iscoroutinefunction(self.llm_analyzer.analyze_root_cause)

        # Generate hypotheses using LLM
        if is_async_analyzer:
            hypotheses_result = await self.llm_analyzer.analyze_root_cause(evidence)
            # HybridAnalyzer returns dict with 'hypotheses' key
            hypotheses = hypotheses_result.get('hypotheses', []) if isinstance(hypotheses_result, dict) else hypotheses_result
        else:
            hypotheses = await asyncio.to_thread(
                self.llm_analyzer.analyze_root_cause, evidence
            )

        # Find correlations in timeline
        if is_async_analyzer:
            correlations = await self.llm_analyzer.find_correlations(timeline)
        else:
            correlations = await asyncio.to_thread(
                self.llm_analyzer.find_correlations, timeline
            )

        # Score and rank hypotheses
        scored_hypotheses = []
        for hyp in hypotheses:
            if is_async_analyzer:
                # HybridAnalyzer doesn't have score_hypothesis, skip detailed scoring
                scored_hypotheses.append({
                    **hyp,
                    'detailed_score': None
                })
            else:
                score_result = await asyncio.to_thread(
                    self.llm_analyzer.score_hypothesis,
                    hyp['hypothesis'],
                    evidence
                )
                scored_hypotheses.append({
                    **hyp,
                    'detailed_score': score_result
                })

        # Sort by confidence
        scored_hypotheses.sort(key=lambda h: h.get('confidence', 0), reverse=True)

        # Perform Five Whys on top hypothesis
        five_whys = None
        if scored_hypotheses and not is_async_analyzer:
            # Five Whys only available in LLMAnalyzer, not HybridAnalyzer
            top_hypothesis = scored_hypotheses[0]
            context = {
                'timeline': timeline[:10],  # Limit context size
                'evidence_summary': {
                    'anomalies': len(evidence.get('metric_anomalies', [])),
                    'alerts': len(evidence.get('alerts', [])),
                    'logs': len(evidence.get('logs', []))
                }
            }
            five_whys = await asyncio.to_thread(
                self.llm_analyzer.generate_five_whys,
                top_hypothesis['hypothesis'],
                context
            )

        # Build analysis structure
        analysis = {
            'hypotheses': scored_hypotheses,
            'root_causes': self._extract_root_causes(scored_hypotheses),
            'contributing_factors': self._extract_contributing_factors(correlations),
            'affected_components': self._extract_affected_components(timeline),
            'failure_pattern': self._determine_failure_pattern(timeline, correlations),
            'cascade_analysis': correlations.get('cascade_chain', []),
            'triggering_event': correlations.get('triggering_event'),
            'five_whys': five_whys,
            'unusual_patterns': correlations.get('unusual_patterns', []),
            'llm_insights': {
                'hypotheses_generated': len(hypotheses),
                'correlations_found': len(correlations.get('correlations', [])),
                'top_confidence': scored_hypotheses[0]['confidence'] if scored_hypotheses else 0
            }
        }

        self.logger.info(
            f"LLM-enhanced analysis completed",
            extra={
                'extra_fields': {
                    'hypotheses_count': len(scored_hypotheses),
                    'top_confidence': analysis['llm_insights']['top_confidence'],
                    'failure_pattern': analysis['failure_pattern']
                }
            }
        )

        return analysis

    async def _traditional_analysis(self, timeline: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Perform traditional rule-based analysis.

        Args:
            timeline: Chronological list of events

        Returns:
            Traditional analysis results
        """
        analysis = {
            'root_causes': [],
            'contributing_factors': [],
            'affected_components': [],
            'failure_pattern': None
        }

        # Find first error event (likely root cause)
        errors = [e for e in timeline if e.get('severity') in ['error', 'critical']]
        if errors:
            first_error = errors[0]
            analysis['root_causes'].append({
                'timestamp': first_error.get('timestamp'),
                'component': first_error.get('source'),
                'description': first_error.get('message'),
                'confidence': 0.85  # High confidence as numeric value (0.0-1.0)
            })

        # Find metric anomalies that preceded errors
        anomalies = [e for e in timeline if e.get('type') == 'metric_anomaly']
        for anomaly in anomalies:
            if errors and anomaly.get('timestamp', '') < errors[0].get('timestamp', ''):
                analysis['contributing_factors'].append({
                    'timestamp': anomaly.get('timestamp'),
                    'factor': anomaly.get('message'),
                    'component': anomaly.get('source')
                })

        # Extract affected components
        components = set()
        for event in timeline:
            if event.get('source'):
                components.add(event.get('source'))
        analysis['affected_components'] = list(components)

        # Determine failure pattern
        if len(errors) > 5:
            analysis['failure_pattern'] = 'cascade'
        elif anomalies and errors:
            analysis['failure_pattern'] = 'performance_degradation'
        elif errors:
            analysis['failure_pattern'] = 'single_point_failure'
        else:
            analysis['failure_pattern'] = 'unknown'

        self.logger.info(
            f"Traditional analysis completed",
            extra={
                'extra_fields': {
                    'root_causes_count': len(analysis['root_causes']),
                    'contributing_factors_count': len(analysis['contributing_factors']),
                    'failure_pattern': analysis['failure_pattern']
                }
            }
        )

        return analysis

    def _extract_root_causes(self, hypotheses: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract root causes from scored hypotheses.

        Args:
            hypotheses: List of scored hypotheses

        Returns:
            List of root causes with confidence scores
        """
        root_causes = []
        for hyp in hypotheses[:3]:  # Top 3 hypotheses
            root_causes.append({
                'description': hyp['hypothesis'],
                'confidence': hyp['confidence'],
                'supporting_evidence': hyp.get('supporting_evidence', []),
                'reasoning': hyp.get('reasoning', '')
            })
        return root_causes

    def _extract_contributing_factors(self, correlations: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract contributing factors from correlation analysis.

        Args:
            correlations: Correlation analysis results

        Returns:
            List of contributing factors
        """
        factors = []
        for corr in correlations.get('correlations', []):
            if corr.get('relationship') == 'causal' and corr.get('confidence', 0) > 0.7:
                factors.append({
                    'factor': f"{corr['event_a']} led to {corr['event_b']}",
                    'confidence': corr['confidence'],
                    'reasoning': corr.get('reasoning', '')
                })
        return factors

    def _extract_affected_components(self, timeline: List[Dict[str, Any]]) -> List[str]:
        """Extract affected components from timeline.

        Args:
            timeline: Event timeline

        Returns:
            List of affected component names
        """
        components = set()
        for event in timeline:
            if event.get('source'):
                components.add(event.get('source'))
        return list(components)

    def _determine_failure_pattern(self, timeline: List[Dict[str, Any]],
                                   correlations: Dict[str, Any]) -> str:
        """Determine the failure pattern.

        Args:
            timeline: Event timeline
            correlations: Correlation analysis

        Returns:
            Failure pattern name
        """
        errors = [e for e in timeline if e.get('severity') in ['error', 'critical']]
        cascade_chain = correlations.get('cascade_chain', [])

        if len(cascade_chain) > 3:
            return 'cascade'
        elif len(errors) > 5:
            return 'cascade'
        elif any('degradation' in str(p).lower() for p in correlations.get('unusual_patterns', [])):
            return 'performance_degradation'
        elif errors:
            return 'single_point_failure'
        else:
            return 'unknown'
