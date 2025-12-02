"""Agent-to-Agent (A2A) communication protocol."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional
import uuid


class MessageCategory(Enum):
    """High-level message categories."""

    REQUEST = "request"
    RESPONSE = "response"
    ERROR = "error"
    STATUS = "status"


class MessageType(Enum):
    """Types of messages that can be exchanged between agents."""

    # Control messages
    START = "start"
    STOP = "stop"
    STATUS_REQUEST = "status_request"
    STATUS_RESPONSE = "status_response"
    HEARTBEAT = "heartbeat"

    # Data messages
    DATA_REQUEST = "data_request"
    DATA_RESPONSE = "data_response"

    # Task messages
    TASK_ASSIGNED = "task_assigned"
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"

    # Results
    EVIDENCE_COLLECTED = "evidence_collected"
    TIMELINE_BUILT = "timeline_built"
    ROOT_CAUSE_IDENTIFIED = "root_cause_identified"
    DOCUMENTATION_GENERATED = "documentation_generated"

    # Orchestration
    PHASE_TRANSITION = "phase_transition"
    INVESTIGATION_COMPLETE = "investigation_complete"

    # Error
    ERROR = "error"
    DEAD_LETTER = "dead_letter"

    def get_category(self) -> MessageCategory:
        """Get the category for this message type."""
        request_types = {
            MessageType.START, MessageType.STOP, MessageType.STATUS_REQUEST,
            MessageType.DATA_REQUEST, MessageType.TASK_ASSIGNED
        }
        response_types = {
            MessageType.STATUS_RESPONSE, MessageType.DATA_RESPONSE,
            MessageType.TASK_STARTED, MessageType.TASK_COMPLETED,
            MessageType.EVIDENCE_COLLECTED, MessageType.TIMELINE_BUILT,
            MessageType.ROOT_CAUSE_IDENTIFIED, MessageType.DOCUMENTATION_GENERATED
        }
        error_types = {MessageType.TASK_FAILED, MessageType.ERROR, MessageType.DEAD_LETTER}
        status_types = {MessageType.HEARTBEAT, MessageType.PHASE_TRANSITION,
                       MessageType.INVESTIGATION_COMPLETE}

        if self in request_types:
            return MessageCategory.REQUEST
        elif self in response_types:
            return MessageCategory.RESPONSE
        elif self in error_types:
            return MessageCategory.ERROR
        elif self in status_types:
            return MessageCategory.STATUS
        else:
            return MessageCategory.REQUEST  # default


@dataclass
class Message:
    """Message structure for agent-to-agent communication."""

    msg_type: MessageType
    sender: str
    receiver: str
    payload: Dict[str, Any] = field(default_factory=dict)
    msg_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat() + 'Z')
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            'msg_id': self.msg_id,
            'msg_type': self.msg_type.value,
            'sender': self.sender,
            'receiver': self.receiver,
            'payload': self.payload,
            'timestamp': self.timestamp,
            'correlation_id': self.correlation_id,
            'reply_to': self.reply_to,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Message':
        """Create message from dictionary."""
        msg_type = MessageType(data['msg_type'])
        return cls(
            msg_type=msg_type,
            sender=data['sender'],
            receiver=data['receiver'],
            payload=data.get('payload', {}),
            msg_id=data.get('msg_id', str(uuid.uuid4())),
            timestamp=data.get('timestamp', datetime.utcnow().isoformat() + 'Z'),
            correlation_id=data.get('correlation_id'),
            reply_to=data.get('reply_to'),
        )


class A2AProtocol:
    """Protocol handler for agent-to-agent communication."""

    @staticmethod
    def create_task_assignment(
        sender: str,
        receiver: str,
        task_data: Dict[str, Any],
        correlation_id: str
    ) -> Message:
        """Create a task assignment message."""
        return Message(
            msg_type=MessageType.TASK_ASSIGNED,
            sender=sender,
            receiver=receiver,
            payload=task_data,
            correlation_id=correlation_id
        )

    @staticmethod
    def create_task_completion(
        sender: str,
        receiver: str,
        result: Dict[str, Any],
        correlation_id: str,
        reply_to: Optional[str] = None
    ) -> Message:
        """Create a task completion message."""
        return Message(
            msg_type=MessageType.TASK_COMPLETED,
            sender=sender,
            receiver=receiver,
            payload=result,
            correlation_id=correlation_id,
            reply_to=reply_to
        )

    @staticmethod
    def create_data_request(
        sender: str,
        receiver: str,
        request: Dict[str, Any],
        correlation_id: str
    ) -> Message:
        """Create a data request message."""
        return Message(
            msg_type=MessageType.DATA_REQUEST,
            sender=sender,
            receiver=receiver,
            payload=request,
            correlation_id=correlation_id
        )

    @staticmethod
    def create_data_response(
        sender: str,
        receiver: str,
        data: Dict[str, Any],
        correlation_id: str,
        reply_to: str
    ) -> Message:
        """Create a data response message."""
        return Message(
            msg_type=MessageType.DATA_RESPONSE,
            sender=sender,
            receiver=receiver,
            payload=data,
            correlation_id=correlation_id,
            reply_to=reply_to
        )

    @staticmethod
    def create_phase_transition(
        sender: str,
        receiver: str,
        from_phase: str,
        to_phase: str,
        correlation_id: str
    ) -> Message:
        """Create a phase transition message."""
        return Message(
            msg_type=MessageType.PHASE_TRANSITION,
            sender=sender,
            receiver=receiver,
            payload={'from_phase': from_phase, 'to_phase': to_phase},
            correlation_id=correlation_id
        )

    @staticmethod
    def create_heartbeat(
        sender: str,
        status: str = "healthy",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Message:
        """Create a heartbeat message."""
        payload = {
            'status': status,
            'metadata': metadata or {}
        }
        return Message(
            msg_type=MessageType.HEARTBEAT,
            sender=sender,
            receiver="Orchestrator",  # Heartbeats go to orchestrator
            payload=payload
        )

    @staticmethod
    def create_error(
        sender: str,
        receiver: str,
        error_message: str,
        correlation_id: str,
        reply_to: Optional[str] = None
    ) -> Message:
        """Create an error message."""
        return Message(
            msg_type=MessageType.ERROR,
            sender=sender,
            receiver=receiver,
            payload={'error': error_message},
            correlation_id=correlation_id,
            reply_to=reply_to
        )

    @staticmethod
    def create_status_request(
        sender: str,
        receiver: str
    ) -> Message:
        """Create a status request message."""
        return Message(
            msg_type=MessageType.STATUS_REQUEST,
            sender=sender,
            receiver=receiver
        )

    @staticmethod
    def create_status_response(
        sender: str,
        receiver: str,
        status: Dict[str, Any],
        reply_to: str
    ) -> Message:
        """Create a status response message."""
        return Message(
            msg_type=MessageType.STATUS_RESPONSE,
            sender=sender,
            receiver=receiver,
            payload=status,
            reply_to=reply_to
        )
