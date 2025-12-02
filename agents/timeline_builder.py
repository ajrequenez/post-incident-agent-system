"""Timeline builder agent that reconstructs event sequences."""

import asyncio
from typing import Dict, Any, List, Optional

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType
from reasoning.providers.base_provider import BaseLLMProvider


class TimelineBuilderAgent(BaseAgent):
    """Agent responsible for building incident timeline from evidence.

    This agent:
    1. Extracts events from logs, alerts, metrics, and traces
    2. Orders events chronologically
    3. Optionally uses LLM to enhance timeline with:
       - Key event identification
       - Phase detection
       - Anomaly detection
       - Causal relationship inference

    Attributes:
        llm_provider: Optional LLM provider for enhanced timeline analysis
        timeline_analyzer: TimelineAnalyzer instance if LLM is configured
    """

    def __init__(
        self,
        name: str,
        correlation_id: str,
        tracer=None,
        llm_provider: Optional[BaseLLMProvider] = None
    ):
        """Initialize timeline builder.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            tracer: Optional system tracer for observability
            llm_provider: Optional LLM provider for enhanced analysis
        """
        super().__init__(name, correlation_id, heartbeat_interval=30.0, tracer=tracer)
        self.llm_provider = llm_provider
        self.timeline_analyzer = None

        # Initialize timeline analyzer if LLM provider is available
        if self.llm_provider:
            try:
                from reasoning.analyzers.timeline_analyzer import TimelineAnalyzer
                self.timeline_analyzer = TimelineAnalyzer(self.llm_provider)
                self.logger.info(
                    f"Timeline analyzer initialized",
                    extra={'extra_fields': {
                        'provider': self.llm_provider.provider_name,
                        'model': self.llm_provider.model
                    }}
                )
            except ImportError as e:
                self.logger.warning(f"Could not import TimelineAnalyzer: {e}")

    def has_llm(self) -> bool:
        """Check if this agent has an LLM provider configured.

        Returns:
            True if LLM provider is available
        """
        return self.llm_provider is not None and self.timeline_analyzer is not None

    async def process_task(self, message: Message):
        """Process timeline building task.

        Args:
            message: Task message with evidence data
        """
        evidence = message.payload.get('evidence', {})
        incident_id = message.payload.get('incident_id', 'unknown')
        incident_data = message.payload.get('incident_data', {})

        self.logger.info(f"Building timeline for incident: {incident_id}")

        try:
            # Simulate timeline building
            await asyncio.sleep(0.5)  # Simulate async work

            # Build basic chronological timeline
            timeline_events = await self._build_timeline(evidence)

            # Prepare timeline response
            timeline_result = {
                'events': timeline_events,
                'total_events': len(timeline_events),
                'enhanced': False
            }

            # Enhance with LLM if available
            if self.has_llm():
                self.logger.info("Enhancing timeline with LLM analysis...")
                try:
                    # Prepare incident context for LLM
                    incident_context = {
                        'incident_id': incident_id,
                        'title': incident_data.get('title', ''),
                        'severity': incident_data.get('severity', ''),
                        'affected_services': incident_data.get('affected_services', []),
                        'start_time': incident_data.get('start_time', ''),
                        'end_time': incident_data.get('end_time', ''),
                    }

                    # Get enhanced timeline analysis
                    enhanced_result = await self.timeline_analyzer.enhance_timeline(
                        timeline_events,
                        incident_context
                    )

                    # Merge enhanced results
                    timeline_result.update({
                        'enhanced': True,
                        'key_events': enhanced_result.get('key_events', []),
                        'summary': enhanced_result.get('summary', ''),
                        'first_symptom': enhanced_result.get('first_symptom'),
                        'resolution_point': enhanced_result.get('resolution_point'),
                        'phases': enhanced_result.get('phases', []),
                        'time_to_detection_seconds': enhanced_result.get('time_to_detection_seconds'),
                        'time_to_mitigation_seconds': enhanced_result.get('time_to_mitigation_seconds'),
                        'time_to_resolution_seconds': enhanced_result.get('time_to_resolution_seconds'),
                        'anomalies': enhanced_result.get('anomalies', []),
                        'timeline_quality': enhanced_result.get('timeline_quality', {}),
                        'unusual_patterns': enhanced_result.get('unusual_patterns', []),
                        'llm_provider': self.llm_provider.provider_name,
                        'llm_model': self.llm_provider.model,
                    })

                    self.logger.info(
                        f"Timeline enhanced with LLM",
                        extra={'extra_fields': {
                            'key_events_found': len(timeline_result.get('key_events', [])),
                            'phases_detected': len(timeline_result.get('phases', [])),
                            'anomalies_found': len(timeline_result.get('anomalies', []))
                        }}
                    )

                except Exception as e:
                    self.logger.warning(
                        f"LLM enhancement failed, using basic timeline: {e}",
                        exc_info=True
                    )
                    timeline_result['llm_error'] = str(e)

            # Send completion message back to orchestrator via outbox
            response = Message(
                msg_type=MessageType.TIMELINE_BUILT,
                sender=self.name,
                receiver=message.sender,
                payload={'timeline': timeline_result, 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )

            await self.send_message(response)

            self.logger.info(f"Timeline built for incident: {incident_id}")

        except Exception as e:
            self.logger.error(f"Failed to build timeline: {e}", exc_info=True)
            error_response = Message(
                msg_type=MessageType.TASK_FAILED,
                sender=self.name,
                receiver=message.sender,
                payload={'error': str(e), 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )
            await self.send_message(error_response)

    async def _build_timeline(self, evidence: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Build chronological timeline from evidence.

        Args:
            evidence: Collected evidence

        Returns:
            Chronological list of events
        """
        events = []

        # Extract events from logs
        for log in evidence.get('logs', []):
            events.append({
                'timestamp': log.get('timestamp'),
                'type': 'log',
                'severity': log.get('level'),
                'message': log.get('message'),
                'source': log.get('service')
            })

        # Extract events from alerts
        for alert in evidence.get('alerts', []):
            events.append({
                'timestamp': alert.get('timestamp'),
                'type': 'alert',
                'severity': alert.get('severity'),
                'message': alert.get('message'),
                'source': alert.get('source')
            })

        # Extract events from metrics (anomalies)
        for metric in evidence.get('metrics', []):
            if metric.get('anomaly'):
                events.append({
                    'timestamp': metric.get('timestamp'),
                    'type': 'metric_anomaly',
                    'severity': 'warning',
                    'message': f"{metric.get('name')}: {metric.get('value')} (threshold: {metric.get('threshold')})",
                    'source': metric.get('service')
                })

        # Extract events from traces
        for trace in evidence.get('traces', []):
            if trace.get('error'):
                events.append({
                    'timestamp': trace.get('timestamp'),
                    'type': 'trace_error',
                    'severity': 'error',
                    'message': trace.get('error_message'),
                    'source': trace.get('service')
                })

        # Extract events from simulated metric anomalies
        for anomaly in evidence.get('metric_anomalies', []):
            events.append({
                'timestamp': anomaly.get('timestamp'),
                'type': 'metric_anomaly',
                'severity': anomaly.get('severity', 'warning'),
                'message': f"{anomaly.get('metric')}: {anomaly.get('value'):.2f} (z-score: {anomaly.get('z_score', 0):.2f})",
                'source': 'metrics_simulator'
            })

        # Extract events from Slack messages
        for msg in evidence.get('slack_messages', []):
            if msg.get('is_incident_related', True):
                events.append({
                    'timestamp': msg.get('timestamp'),
                    'type': 'communication',
                    'severity': 'info',
                    'message': f"[Slack] {msg.get('user', 'unknown')}: {msg.get('text', '')[:100]}",
                    'source': msg.get('channel', 'unknown')
                })

        # Extract events from Teams messages
        for msg in evidence.get('teams_messages', []):
            if msg.get('is_incident_related', True):
                events.append({
                    'timestamp': msg.get('timestamp'),
                    'type': 'communication',
                    'severity': 'info',
                    'message': f"[Teams] {msg.get('user', 'unknown')}: {msg.get('text', '')[:100]}",
                    'source': msg.get('channel', 'unknown')
                })

        # Sort events chronologically
        events.sort(key=lambda x: x.get('timestamp', ''))

        self.logger.info(
            f"Timeline built",
            extra={'extra_fields': {'events_count': len(events)}}
        )

        return events
