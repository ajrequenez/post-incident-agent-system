"""Orchestrator agent that coordinates all other agents with state machine."""

import asyncio
from enum import Enum
from typing import Dict, Any, Optional, List, TYPE_CHECKING
from collections import deque
from asyncio import Queue

from agents.base_agent import BaseAgent
from protocols.a2a_protocol import Message, MessageType, A2AProtocol

if TYPE_CHECKING:
    from observability.tracer import SystemTracer


class InvestigationPhase(Enum):
    """Phases of incident investigation."""

    COLLECTING = "collecting"
    ANALYZING = "analyzing"
    LEARNING = "learning"
    DOCUMENTING = "documenting"
    COMPLETE = "complete"


class OrchestratorAgent(BaseAgent):
    """Orchestrator agent that coordinates the investigation workflow."""

    def __init__(
        self,
        name: str,
        correlation_id: str,
        evidence_collector_inbox,
        timeline_builder_inbox,
        root_cause_analyzer_inbox,
        learning_agent_inbox,
        documentation_generator_inbox,
        tracer: Optional['SystemTracer'] = None
    ):
        """Initialize orchestrator.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            evidence_collector_inbox: Evidence collector's inbox
            timeline_builder_inbox: Timeline builder's inbox
            root_cause_analyzer_inbox: Root cause analyzer's inbox
            learning_agent_inbox: Learning agent's inbox
            documentation_generator_inbox: Documentation generator's inbox
            tracer: Optional system tracer for observability
        """
        super().__init__(name, correlation_id, heartbeat_interval=10.0, tracer=tracer)  # Shorter interval for orchestrator

        # Agent routing table
        self._routing_table: Dict[str, Queue] = {
            'EvidenceCollector': evidence_collector_inbox,
            'TimelineBuilder': timeline_builder_inbox,
            'RootCauseAnalyzer': root_cause_analyzer_inbox,
            'LearningAgent': learning_agent_inbox,
            'DocumentationGenerator': documentation_generator_inbox,
            'Orchestrator': self.inbox  # Route to self
        }

        # Dead letter queue for undeliverable messages
        self.dead_letter_queue: deque = deque(maxlen=100)

        # Message history for observability (keep last 1000 messages)
        self.message_history: deque = deque(maxlen=1000)

        # Agent heartbeat tracking
        self._agent_heartbeats: Dict[str, Dict[str, Any]] = {}

        self.current_phase = InvestigationPhase.COLLECTING
        self.incident_data: Optional[Dict[str, Any]] = None
        self.evidence: Optional[Dict[str, Any]] = None
        self.timeline: Optional[list] = None
        self.analysis: Optional[Dict[str, Any]] = None
        self.learning_insights: Optional[Dict[str, Any]] = None
        self.report: Optional[Dict[str, Any]] = None

        # Register additional message handlers
        self._message_handlers[MessageType.EVIDENCE_COLLECTED] = self._handle_evidence_collected
        self._message_handlers[MessageType.TIMELINE_BUILT] = self._handle_timeline_built
        self._message_handlers[MessageType.ROOT_CAUSE_IDENTIFIED] = self._handle_root_cause_identified
        self._message_handlers[MessageType.TASK_COMPLETED] = self._handle_learning_complete
        self._message_handlers[MessageType.DOCUMENTATION_GENERATED] = self._handle_documentation_generated
        self._message_handlers[MessageType.TASK_FAILED] = self._handle_task_failed
        self._message_handlers[MessageType.HEARTBEAT] = self._handle_heartbeat

    async def start_investigation(self, incident_data: Dict[str, Any]):
        """Start the incident investigation process.

        Args:
            incident_data: Incident information to investigate
        """
        self.incident_data = incident_data
        incident_id = incident_data.get('incident_id', 'unknown')

        # Update tracer
        if self._tracer:
            self._tracer.set_incident(incident_id)
            self._tracer.update_phase(InvestigationPhase.COLLECTING.value.upper(), 0.0)

        self.logger.info(
            f"Starting investigation for incident: {incident_id}",
            extra={'extra_fields': {'phase': self.current_phase.value}}
        )

        # Transition to COLLECTING phase and start evidence collection
        await self._transition_phase(InvestigationPhase.COLLECTING)
        await self._start_evidence_collection()

    async def _transition_phase(self, new_phase: InvestigationPhase):
        """Transition to a new investigation phase.

        Args:
            new_phase: New phase to transition to
        """
        old_phase = self.current_phase
        self.current_phase = new_phase

        # Update tracer
        if self._tracer:
            self._tracer.update_phase(new_phase.value.upper(), 0.0)

        self.logger.info(
            f"Phase transition: {old_phase.value} -> {new_phase.value}",
            extra={
                'extra_fields': {
                    'from_phase': old_phase.value,
                    'to_phase': new_phase.value
                }
            }
        )

    async def _start_evidence_collection(self):
        """Start evidence collection phase."""
        task_message = A2AProtocol.create_task_assignment(
            sender=self.name,
            receiver="EvidenceCollector",
            task_data={'incident': self.incident_data},
            correlation_id=self.correlation_id
        )

        await self.send_message(task_message, self._routing_table['EvidenceCollector'])
        self.logger.info("Evidence collection task assigned")

    async def _handle_evidence_collected(self, message: Message):
        """Handle evidence collection completion.

        Args:
            message: Evidence collected message
        """
        self.evidence = message.payload.get('evidence')
        self.logger.info("Evidence collection completed")

        # Transition to ANALYZING phase
        await self._transition_phase(InvestigationPhase.ANALYZING)
        await self._start_timeline_building()

    async def _start_timeline_building(self):
        """Start timeline building phase."""
        task_message = A2AProtocol.create_task_assignment(
            sender=self.name,
            receiver="TimelineBuilder",
            task_data={
                'evidence': self.evidence,
                'incident_id': self.incident_data.get('incident_id'),
                'incident_data': self.incident_data  # Pass full incident data for LLM context
            },
            correlation_id=self.correlation_id
        )

        await self.send_message(task_message, self._routing_table['TimelineBuilder'])
        self.logger.info("Timeline building task assigned")

    async def _handle_timeline_built(self, message: Message):
        """Handle timeline building completion.

        Args:
            message: Timeline built message
        """
        self.timeline = message.payload.get('timeline')
        self.logger.info("Timeline building completed")

        # Start root cause analysis
        await self._start_root_cause_analysis()

    async def _start_root_cause_analysis(self):
        """Start root cause analysis phase."""
        task_message = A2AProtocol.create_task_assignment(
            sender=self.name,
            receiver="RootCauseAnalyzer",
            task_data={
                'timeline': self.timeline,
                'evidence': self.evidence,  # Pass evidence for LLM analysis
                'incident_id': self.incident_data.get('incident_id')
            },
            correlation_id=self.correlation_id
        )

        await self.send_message(task_message, self._routing_table['RootCauseAnalyzer'])
        self.logger.info("Root cause analysis task assigned")

    async def _handle_root_cause_identified(self, message: Message):
        """Handle root cause analysis completion.

        Args:
            message: Root cause identified message
        """
        self.analysis = message.payload.get('analysis')
        self.logger.info("Root cause analysis completed")

        # Transition to LEARNING phase
        await self._transition_phase(InvestigationPhase.LEARNING)
        await self._start_learning()

    async def _start_learning(self):
        """Start learning phase."""
        task_message = A2AProtocol.create_task_assignment(
            sender=self.name,
            receiver="LearningAgent",
            task_data={
                'incident': self.incident_data,
                'analysis': self.analysis
            },
            correlation_id=self.correlation_id
        )

        await self.send_message(task_message, self._routing_table['LearningAgent'])
        self.logger.info("Learning task assigned")

    async def _handle_learning_complete(self, message: Message):
        """Handle learning completion.

        Args:
            message: Task complete message from learning agent
        """
        self.learning_insights = message.payload.get('learning_insights')
        self.logger.info("Learning completed")

        # Transition to DOCUMENTING phase
        await self._transition_phase(InvestigationPhase.DOCUMENTING)
        await self._start_documentation_generation()

    async def _start_documentation_generation(self):
        """Start documentation generation phase."""
        task_message = A2AProtocol.create_task_assignment(
            sender=self.name,
            receiver="DocumentationGenerator",
            task_data={
                'incident': self.incident_data,
                'evidence': self.evidence,
                'timeline': self.timeline,
                'analysis': self.analysis,
                'learning_insights': self.learning_insights
            },
            correlation_id=self.correlation_id
        )

        await self.send_message(task_message, self._routing_table['DocumentationGenerator'])
        self.logger.info("Documentation generation task assigned")

    async def _handle_documentation_generated(self, message: Message):
        """Handle documentation generation completion.

        Args:
            message: Documentation generated message
        """
        self.report = message.payload.get('report')
        report_path = message.payload.get('report_path')

        self.logger.info(f"Documentation generated at: {report_path}")

        # Transition to COMPLETE phase
        await self._transition_phase(InvestigationPhase.COMPLETE)

        # Log investigation summary
        await self._log_investigation_summary()

    async def _handle_task_failed(self, message: Message):
        """Handle task failure.

        Args:
            message: Task failed message
        """
        error = message.payload.get('error')
        incident_id = message.payload.get('incident_id')

        self.logger.error(
            f"Task failed for incident {incident_id}: {error}",
            extra={'extra_fields': {'sender': message.sender, 'error': error}}
        )

    async def _log_investigation_summary(self):
        """Log summary of completed investigation."""
        # Count evidence items, handling both lists and non-list values
        evidence_count = 0
        if self.evidence:
            for v in self.evidence.values():
                if isinstance(v, list):
                    evidence_count += len(v)

        summary = {
            'incident_id': self.incident_data.get('incident_id'),
            'total_phases': 5,
            'current_phase': self.current_phase.value,
            'evidence_items': evidence_count,
            'timeline_events': len(self.timeline) if self.timeline else 0,
            'root_causes': len(self.analysis.get('root_causes', [])) if self.analysis else 0,
            'similar_incidents': len(self.learning_insights.get('similar_incidents', [])) if self.learning_insights else 0,
            'patterns_detected': len(self.learning_insights.get('detected_patterns', [])) if self.learning_insights else 0,
            'status': 'completed'
        }

        self.logger.info(
            "Investigation completed successfully",
            extra={'extra_fields': summary}
        )

    async def route_message(self, message: Message):
        """Route a message to the appropriate agent.

        Args:
            message: Message to route
        """
        # Trace message flow
        if self._tracer:
            self._tracer.trace_message(
                message.sender,
                message.receiver,
                message.msg_type.value,
                message.msg_id,
                message.payload
            )

        # Add to message history
        self.message_history.append({
            'timestamp': message.timestamp,
            'msg_id': message.msg_id,
            'sender': message.sender,
            'receiver': message.receiver,
            'msg_type': message.msg_type.value,
            'category': message.msg_type.get_category().value
        })

        # Look up receiver in routing table
        target_inbox = self._routing_table.get(message.receiver)

        if target_inbox:
            await target_inbox.put(message)
            self.logger.debug(
                f"Routed message {message.msg_id} from {message.sender} to {message.receiver}",
                extra={
                    'extra_fields': {
                        'msg_type': message.msg_type.value,
                        'msg_id': message.msg_id
                    }
                }
            )
        else:
            # Message is undeliverable, send to dead letter queue
            dead_letter = {
                'timestamp': message.timestamp,
                'original_message': message.to_dict(),
                'reason': f'Unknown receiver: {message.receiver}'
            }
            self.dead_letter_queue.append(dead_letter)

            # Record dead letter in tracer
            if self._tracer:
                self._tracer.record_dead_letter()

            self.logger.warning(
                f"Message {message.msg_id} sent to dead letter queue: unknown receiver {message.receiver}",
                extra={'extra_fields': dead_letter}
            )

    async def _handle_heartbeat(self, message: Message):
        """Handle heartbeat message from an agent.

        Args:
            message: Heartbeat message
        """
        agent_name = message.sender
        metadata = message.payload.get('metadata', {})

        self._agent_heartbeats[agent_name] = {
            'timestamp': message.timestamp,
            'status': message.payload.get('status', 'unknown'),
            'tasks_processed': metadata.get('tasks_processed', 0),
            'messages_sent': metadata.get('messages_sent', 0),
            'messages_received': metadata.get('messages_received', 0),
            'uptime_seconds': metadata.get('uptime_seconds', 0)
        }

        self.logger.debug(
            f"Heartbeat received from {agent_name}",
            extra={'extra_fields': self._agent_heartbeats[agent_name]}
        )

    def get_agent_status(self) -> Dict[str, Any]:
        """Get status of all agents.

        Returns:
            Dictionary with agent status information
        """
        return {
            'agents': self._agent_heartbeats.copy(),
            'message_history_count': len(self.message_history),
            'dead_letter_count': len(self.dead_letter_queue),
            'current_phase': self.current_phase.value
        }

    def get_message_flow_summary(self) -> List[Dict[str, Any]]:
        """Get summary of message flow for observability.

        Returns:
            List of recent messages
        """
        return list(self.message_history)

    async def process_task(self, message: Message):
        """Process task. Not used directly by orchestrator.

        Args:
            message: Task message
        """
        pass

    def is_complete(self) -> bool:
        """Check if investigation is complete.

        Returns:
            True if investigation is complete
        """
        return self.current_phase == InvestigationPhase.COMPLETE
