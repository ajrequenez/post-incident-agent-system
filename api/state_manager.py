"""State management for investigations and agents."""

import asyncio
import uuid
from typing import Dict, Optional, Any, List
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class InvestigationStatus(Enum):
    """Investigation status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


class InvestigationState:
    """State for a single investigation."""

    def __init__(self, investigation_id: str, incident_data: Dict[str, Any]):
        """Initialize investigation state.

        Args:
            investigation_id: Unique investigation identifier
            incident_data: Incident data dictionary
        """
        self.investigation_id = investigation_id
        self.incident_data = incident_data
        self.status = InvestigationStatus.PENDING
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.error: Optional[str] = None
        self.correlation_id: Optional[str] = None
        self.orchestrator: Optional[Any] = None
        self.agent_tasks: list = []
        self.tracer: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert state to dictionary.

        Returns:
            State dictionary
        """
        return {
            'investigation_id': self.investigation_id,
            'incident_id': self.incident_data.get('incident_id'),
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error': self.error,
            'correlation_id': self.correlation_id
        }


class StateManager:
    """Manages investigation and agent state."""

    def __init__(self):
        """Initialize state manager."""
        self.investigations: Dict[str, InvestigationState] = {}
        self.agent_states: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def create_investigation(
        self,
        incident_data: Dict[str, Any],
        investigation_id: Optional[str] = None
    ) -> str:
        """Create a new investigation state.

        Args:
            incident_data: Incident data dictionary
            investigation_id: Optional investigation ID (generated if not provided)

        Returns:
            Investigation ID
        """
        if investigation_id is None:
            investigation_id = f"INV-{uuid.uuid4().hex[:8].upper()}"

        async with self._lock:
            state = InvestigationState(investigation_id, incident_data)
            self.investigations[investigation_id] = state

        logger.info(f"Created investigation state: {investigation_id}")
        return investigation_id

    async def get_investigation(self, investigation_id: str) -> Optional[InvestigationState]:
        """Get investigation state by ID.

        Args:
            investigation_id: Investigation identifier

        Returns:
            Investigation state or None if not found
        """
        async with self._lock:
            return self.investigations.get(investigation_id)

    async def update_investigation_status(
        self,
        investigation_id: str,
        status: InvestigationStatus,
        error: Optional[str] = None
    ):
        """Update investigation status.

        Args:
            investigation_id: Investigation identifier
            status: New status
            error: Optional error message
        """
        async with self._lock:
            investigation = self.investigations.get(investigation_id)
            if investigation:
                investigation.status = status
                if error:
                    investigation.error = error
                if status == InvestigationStatus.RUNNING and not investigation.started_at:
                    investigation.started_at = datetime.utcnow()
                if status in [InvestigationStatus.COMPLETED, InvestigationStatus.FAILED]:
                    investigation.completed_at = datetime.utcnow()
                logger.info(f"Updated investigation {investigation_id} status to {status.value}")

    async def set_investigation_orchestrator(
        self,
        investigation_id: str,
        orchestrator: Any,
        tracer: Any,
        correlation_id: str
    ):
        """Set orchestrator and tracer for an investigation.

        Args:
            investigation_id: Investigation identifier
            orchestrator: Orchestrator agent instance
            tracer: System tracer instance
            correlation_id: Correlation ID
        """
        async with self._lock:
            investigation = self.investigations.get(investigation_id)
            if investigation:
                investigation.orchestrator = orchestrator
                investigation.tracer = tracer
                investigation.correlation_id = correlation_id

    async def list_investigations(self) -> List[Dict[str, Any]]:
        """List all investigations.

        Returns:
            List of investigation dictionaries
        """
        async with self._lock:
            return [inv.to_dict() for inv in self.investigations.values()]

    async def update_agent_state(self, agent_name: str, state: Dict[str, Any]):
        """Update agent state.

        Args:
            agent_name: Agent name
            state: Agent state dictionary
        """
        async with self._lock:
            self.agent_states[agent_name] = {
                **state,
                'updated_at': datetime.utcnow().isoformat()
            }

    async def get_agent_states(self) -> Dict[str, Dict[str, Any]]:
        """Get all agent states.

        Returns:
            Dictionary of agent states
        """
        async with self._lock:
            return self.agent_states.copy()

    async def delete_investigation(self, investigation_id: str):
        """Delete an investigation state.

        Args:
            investigation_id: Investigation identifier
        """
        async with self._lock:
            self.investigations.pop(investigation_id, None)
            logger.info(f"Deleted investigation state: {investigation_id}")

