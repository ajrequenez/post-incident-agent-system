"""Evidence collector agent that gathers data from various sources."""

import asyncio
from typing import Dict, Any, List, Optional

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType, A2AProtocol
from tools.slack_tool import SlackTool
from tools.metrics_simulator import MetricsSimulator
from reasoning.providers.base_provider import BaseLLMProvider


class EvidenceCollectorAgent(BaseAgent):
    """Agent responsible for collecting evidence from various data sources."""

    def __init__(self, name: str, correlation_id: str, data_source,
                 slack_tool: Optional[SlackTool] = None,
                 metrics_simulator: Optional[MetricsSimulator] = None,
                 tracer=None,
                 llm_provider: Optional[BaseLLMProvider] = None):
        """Initialize evidence collector.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            data_source: Data source to collect evidence from
            slack_tool: Optional Slack tool for collecting communications
            metrics_simulator: Optional metrics simulator for generating realistic monitoring data
            tracer: Optional system tracer for observability
            llm_provider: Optional LLM provider for evidence analysis and filtering
        """
        super().__init__(name, correlation_id, heartbeat_interval=30.0, tracer=tracer)
        self.data_source = data_source
        self.slack_tool = slack_tool
        self.metrics_simulator = metrics_simulator
        self.llm_provider = llm_provider
        self.evidence_analyzer = None

        # Initialize evidence analyzer if LLM provider is available
        if self.llm_provider:
            from reasoning.analyzers.evidence_analyzer import EvidenceAnalyzer
            self.evidence_analyzer = EvidenceAnalyzer(self.llm_provider)

    def has_llm(self) -> bool:
        """Check if this agent has an LLM provider configured.

        Returns:
            True if LLM provider is available
        """
        return self.llm_provider is not None

    async def process_task(self, message: Message):
        """Process evidence collection task.

        Args:
            message: Task message with incident details
        """
        incident_data = message.payload.get('incident', {})
        incident_id = incident_data.get('incident_id', 'unknown')

        self.logger.info(f"Collecting evidence for incident: {incident_id}")

        try:
            # Simulate evidence collection
            await asyncio.sleep(0.5)  # Simulate async work

            evidence = await self._collect_evidence(incident_data)

            # Send completion message back to orchestrator via outbox
            response = Message(
                msg_type=MessageType.EVIDENCE_COLLECTED,
                sender=self.name,
                receiver=message.sender,
                payload={'evidence': evidence, 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )

            await self.send_message(response)

            self.logger.info(f"Evidence collection completed for incident: {incident_id}")

        except Exception as e:
            self.logger.error(f"Failed to collect evidence: {e}", exc_info=True)
            error_response = Message(
                msg_type=MessageType.TASK_FAILED,
                sender=self.name,
                receiver=message.sender,
                payload={'error': str(e), 'incident_id': incident_id},
                correlation_id=self.correlation_id,
                reply_to=message.msg_id
            )
            await self.send_message(error_response)

    async def _collect_evidence(self, incident_data: Dict[str, Any]) -> Dict[str, Any]:
        """Collect evidence from data sources.

        Args:
            incident_data: Incident information

        Returns:
            Collected evidence
        """
        evidence = {
            'logs': [],
            'metrics': [],
            'alerts': [],
            'traces': [],
            'slack_messages': [],
            'simulated_metrics': [],
            'metric_anomalies': []
        }

        incident_id = incident_data.get('incident_id')
        start_time = incident_data.get('start_time')
        end_time = incident_data.get('end_time')
        affected_services = incident_data.get('affected_services', [])

        # Collect logs
        logs = await self.data_source.get_logs(incident_id, start_time, end_time)
        evidence['logs'] = logs

        # Collect metrics
        for service in affected_services:
            metrics = await self.data_source.get_metrics(service, start_time, end_time)
            evidence['metrics'].extend(metrics)

        # Collect alerts
        alerts = await self.data_source.get_alerts(incident_id, start_time, end_time)
        evidence['alerts'] = alerts

        # Collect traces
        traces = await self.data_source.get_traces(incident_id, start_time, end_time)
        evidence['traces'] = traces

        # Collect Slack messages if tool is available
        if self.slack_tool:
            slack_messages = await self._collect_slack_communications(
                incident_id, start_time, end_time
            )
            evidence['slack_messages'] = slack_messages

        # Generate simulated metrics if simulator is available
        if self.metrics_simulator:
            simulated_metrics, anomalies = await self._collect_simulated_metrics(
                start_time, end_time, incident_data.get('start_time'), incident_data.get('end_time')
            )
            evidence['simulated_metrics'] = simulated_metrics
            evidence['metric_anomalies'] = anomalies

        self.logger.info(
            f"Collected evidence",
            extra={
                'extra_fields': {
                    'logs_count': len(evidence['logs']),
                    'metrics_count': len(evidence['metrics']),
                    'alerts_count': len(evidence['alerts']),
                    'traces_count': len(evidence['traces']),
                    'slack_messages_count': len(evidence['slack_messages']),
                    'simulated_metrics_count': len(evidence['simulated_metrics']),
                    'anomalies_detected': len(evidence['metric_anomalies'])
                }
            }
        )

        # Enhance evidence with LLM analysis if available
        if self.evidence_analyzer:
            self.logger.info("Enhancing evidence with LLM analysis")
            try:
                enhanced_analysis = await self.evidence_analyzer.enhance_evidence(
                    evidence, incident_data
                )
                evidence['enhanced_analysis'] = enhanced_analysis
                evidence['enhanced'] = True
                evidence['llm_provider'] = self.llm_provider.provider_name
                evidence['llm_model'] = self.llm_provider.model

                self.logger.info(
                    "Evidence enhancement completed",
                    extra={
                        'extra_fields': {
                            'llm_provider': self.llm_provider.provider_name,
                            'llm_model': self.llm_provider.model,
                            'high_value_evidence_count': len(
                                enhanced_analysis.get('relevance_analysis', {}).get('high_value_evidence', [])
                            ),
                            'error_patterns_count': len(
                                enhanced_analysis.get('log_analysis', {}).get('error_patterns', [])
                            ),
                            'alert_groups_count': len(
                                enhanced_analysis.get('alert_analysis', {}).get('groups', [])
                            )
                        }
                    }
                )
            except Exception as e:
                self.logger.error(f"Failed to enhance evidence with LLM: {e}", exc_info=True)
                evidence['enhanced'] = False
                evidence['enhancement_error'] = str(e)
        else:
            evidence['enhanced'] = False

        return evidence

    async def _collect_slack_communications(
        self,
        incident_id: str,
        start_time: str,
        end_time: str
    ) -> List[Dict[str, Any]]:
        """Collect Slack communications related to incident.

        Args:
            incident_id: Incident identifier
            start_time: Start time (ISO format)
            end_time: End time (ISO format)

        Returns:
            List of Slack messages with threads and mentions
        """
        try:
            self.logger.info("Collecting Slack communications")

            # Fetch messages from Slack
            messages = await self.slack_tool.fetch_messages(
                start_time=start_time,
                end_time=end_time,
                incident_id=incident_id
            )

            # Aggregate by thread for better context
            threads = self.slack_tool.aggregate_by_thread(messages)

            # Extract unique mentioned users and channels
            all_mentioned_users = set()
            all_mentioned_channels = set()

            for msg in messages:
                all_mentioned_users.update(msg.get('mentioned_users', []))
                all_mentioned_channels.update(msg.get('mentioned_channels', []))

            self.logger.info(
                f"Collected Slack communications",
                extra={
                    'extra_fields': {
                        'messages_count': len(messages),
                        'threads_count': len(threads),
                        'mentioned_users': len(all_mentioned_users),
                        'mentioned_channels': len(all_mentioned_channels)
                    }
                }
            )

            # Add aggregated metadata
            for msg in messages:
                msg['aggregated_thread_count'] = len(threads.get(msg.get('thread_ts', msg['timestamp']), []))

            return messages

        except Exception as e:
            self.logger.error(f"Failed to collect Slack communications: {e}", exc_info=True)
            return []

    async def _collect_simulated_metrics(
        self,
        collection_start: str,
        collection_end: str,
        incident_start: str,
        incident_end: str
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Collect simulated metrics and detect anomalies.

        Args:
            collection_start: Start of collection window (ISO format)
            collection_end: End of collection window (ISO format)
            incident_start: When the incident started (ISO format)
            incident_end: When the incident ended (ISO format)

        Returns:
            Tuple of (simulated metrics, detected anomalies)
        """
        try:
            self.logger.info("Generating simulated metrics data")

            # Generate metrics using the simulator
            metrics = self.metrics_simulator.generate_metrics(
                start_time=collection_start,
                end_time=collection_end,
                incident_start=incident_start,
                incident_end=incident_end,
                interval=60  # 1 minute intervals
            )

            # Detect anomalies in the generated metrics
            anomalies = self.metrics_simulator.detect_anomalies(metrics)

            self.logger.info(
                f"Generated simulated metrics",
                extra={
                    'extra_fields': {
                        'metrics_generated': len(metrics),
                        'anomalies_detected': len(anomalies),
                        'pattern': self.metrics_simulator.pattern.value
                    }
                }
            )

            return metrics, anomalies

        except Exception as e:
            self.logger.error(f"Failed to generate simulated metrics: {e}", exc_info=True)
            return [], []
