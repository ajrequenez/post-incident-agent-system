"""Service for managing investigations and integrating with agents."""

import asyncio
import uuid
import json
from typing import Dict, Any, Optional
from pathlib import Path

from agents.orchestrator import OrchestratorAgent
from agents.evidence_collector import EvidenceCollectorAgent
from agents.timeline_builder import TimelineBuilderAgent
from agents.root_cause_analyzer import RootCauseAnalyzerAgent
from agents.learning_agent import LearningAgent
from agents.documentation_generator import DocumentationGeneratorAgent
from tools.mock_data_source import MockDataSource
from tools.slack_tool import SlackTool
from tools.metrics_simulator import MetricsSimulator, IncidentPattern
from reasoning.llm_analyzer import LLMAnalyzer
from memory.incident_store import IncidentStore
from utils.logger import setup_logger
from config import Config, DEFAULT_CONFIG
from observability import SystemTracer
from api.state_manager import StateManager, InvestigationStatus
from api.connection_manager import ConnectionManager
import logging

logger = logging.getLogger(__name__)


def load_historical_incidents(incident_store: IncidentStore) -> int:
    """Load historical incidents from JSON files.

    Args:
        incident_store: Incident store instance

    Returns:
        Number of incidents loaded
    """
    historical_dir = Path("memory/historical_incidents")
    if not historical_dir.exists():
        return 0

    count = 0
    for incident_file in sorted(historical_dir.glob("*.json")):
        try:
            with open(incident_file, 'r') as f:
                incident_data = json.load(f)
            incident_store.store_incident(incident_data)
            count += 1
        except Exception as e:
            logger.warning(f"Failed to load {incident_file.name}: {e}")

    return count


class InvestigationService:
    """Service for managing investigations."""

    def __init__(
        self,
        state_manager: StateManager,
        connection_manager: ConnectionManager,
        config: Config = None
    ):
        """Initialize investigation service.

        Args:
            state_manager: State manager instance
            connection_manager: Connection manager for WebSocket broadcasts
            config: System configuration
        """
        self.state_manager = state_manager
        self.connection_manager = connection_manager
        self.config = config or DEFAULT_CONFIG
        self._broadcast_task: Optional[asyncio.Task] = None

    async def start_investigation(
        self,
        incident_data: Dict[str, Any],
        investigation_id: Optional[str] = None,
        collect_slack: bool = False,
        simulate_incident: Optional[str] = None,
        duration: Optional[int] = None,
        use_llm: bool = False,
        use_ollama: bool = False,
        prefer_offline: bool = False,
        model: Optional[str] = None
    ) -> str:
        """Start a new investigation.

        Args:
            incident_data: Incident data dictionary
            investigation_id: Optional investigation ID
            collect_slack: Whether to collect Slack communications
            simulate_incident: Incident pattern to simulate
            duration: Duration override for simulated incident
            use_llm: Whether to use LLM API
            use_ollama: Whether to use Ollama
            prefer_offline: Prefer offline backends
            model: Specific Ollama model to use

        Returns:
            Investigation ID
        """
        # Create investigation state
        inv_id = await self.state_manager.create_investigation(incident_data, investigation_id)
        correlation_id = str(uuid.uuid4())

        # Setup logging
        setup_logger('post-incident-intelligence', self.config.log_level)

        # Initialize tracer
        tracer = SystemTracer(correlation_id, verbose=True)

        # Initialize data source
        data_source = MockDataSource()

        # Initialize Slack tool if requested
        slack_tool = None
        if collect_slack:
            slack_tool = SlackTool()

        # Initialize metrics simulator if requested
        metrics_simulator = None
        if simulate_incident:
            try:
                pattern = IncidentPattern(simulate_incident)
                metrics_simulator = MetricsSimulator(pattern=pattern)
                if duration:
                    from datetime import datetime, timedelta
                    incident_start = datetime.fromisoformat(
                        incident_data['start_time'].replace('Z', '+00:00')
                    )
                    new_end = incident_start + timedelta(seconds=duration)
                    incident_data['end_time'] = new_end.strftime('%Y-%m-%dT%H:%M:%S') + 'Z'
            except ValueError:
                logger.error(f"Unknown incident pattern: {simulate_incident}")

        # Initialize LLM analyzer if requested
        llm_analyzer = None
        if use_llm or use_ollama:
            if use_ollama or (use_llm and prefer_offline):
                try:
                    from reasoning import HybridAnalyzer
                    llm_analyzer = HybridAnalyzer(
                        prefer_offline=prefer_offline or use_ollama,
                        enable_claude=use_llm,
                        enable_ollama=use_ollama or prefer_offline
                    )
                except ImportError:
                    llm_analyzer = LLMAnalyzer()
            else:
                llm_analyzer = LLMAnalyzer()

        # Initialize incident store
        incident_store = IncidentStore()
        load_historical_incidents(incident_store)

        # Create agents
        evidence_collector = EvidenceCollectorAgent(
            name=self.config.evidence_collector_name,
            correlation_id=correlation_id,
            data_source=data_source,
            slack_tool=slack_tool,
            metrics_simulator=metrics_simulator,
            tracer=tracer
        )

        timeline_builder = TimelineBuilderAgent(
            name=self.config.timeline_builder_name,
            correlation_id=correlation_id,
            tracer=tracer
        )

        root_cause_analyzer = RootCauseAnalyzerAgent(
            name=self.config.root_cause_analyzer_name,
            correlation_id=correlation_id,
            llm_analyzer=llm_analyzer,
            tracer=tracer
        )

        learning_agent = LearningAgent(
            name="LearningAgent",
            correlation_id=correlation_id,
            incident_store=incident_store,
            tracer=tracer
        )

        documentation_generator = DocumentationGeneratorAgent(
            name=self.config.documentation_generator_name,
            correlation_id=correlation_id,
            output_dir=self.config.output_dir,
            report_format="all",  # Generate JSON, HTML, and Markdown
            tracer=tracer
        )

        orchestrator = OrchestratorAgent(
            name=self.config.orchestrator_name,
            correlation_id=correlation_id,
            evidence_collector_inbox=evidence_collector.inbox,
            timeline_builder_inbox=timeline_builder.inbox,
            root_cause_analyzer_inbox=root_cause_analyzer.inbox,
            learning_agent_inbox=learning_agent.inbox,
            documentation_generator_inbox=documentation_generator.inbox,
            tracer=tracer
        )

        # Set message router
        for agent in [evidence_collector, timeline_builder, root_cause_analyzer,
                      learning_agent, documentation_generator, orchestrator]:
            agent.set_message_router(orchestrator.route_message)

        # Store orchestrator and tracer
        await self.state_manager.set_investigation_orchestrator(
            inv_id, orchestrator, tracer, correlation_id
        )

        # Store all agents for cleanup
        investigation = await self.state_manager.get_investigation(inv_id)
        if investigation:
            investigation.agent_tasks = [
                evidence_collector,
                timeline_builder,
                root_cause_analyzer,
                learning_agent,
                documentation_generator,
                orchestrator
            ]

        # Start agents in background
        agent_tasks = [
            asyncio.create_task(evidence_collector.start()),
            asyncio.create_task(timeline_builder.start()),
            asyncio.create_task(root_cause_analyzer.start()),
            asyncio.create_task(learning_agent.start()),
            asyncio.create_task(documentation_generator.start()),
            asyncio.create_task(orchestrator.start())
        ]

        await asyncio.sleep(0.1)  # Give agents time to initialize

        # Update status
        await self.state_manager.update_investigation_status(
            inv_id, InvestigationStatus.RUNNING
        )

        # Store agent tasks for cleanup
        investigation = await self.state_manager.get_investigation(inv_id)
        if investigation:
            investigation.agent_tasks_list = agent_tasks

        # Start investigation (non-blocking)
        asyncio.create_task(orchestrator.start_investigation(incident_data))

        # Start monitoring task
        asyncio.create_task(
            self._monitor_investigation(inv_id, orchestrator, agent_tasks)
        )

        return inv_id

    async def _monitor_investigation(
        self,
        investigation_id: str,
        orchestrator: OrchestratorAgent,
        agent_tasks: list
    ):
        """Monitor investigation progress and broadcast updates.

        Args:
            investigation_id: Investigation ID
            orchestrator: Orchestrator agent
            agent_tasks: List of agent tasks
        """
        try:
            while not orchestrator.is_complete():
                # Broadcast updates
                await self._broadcast_investigation_updates(investigation_id)
                await asyncio.sleep(1.0)  # Update every second

            # Final update
            await self._broadcast_investigation_updates(investigation_id)

            # Check if report was generated and broadcast it
            if orchestrator.report:
                await self._broadcast_report_generated(investigation_id, orchestrator.report)

            # Update status
            await self.state_manager.update_investigation_status(
                investigation_id, InvestigationStatus.COMPLETED
            )

            # Shutdown agents
            logger.info(f"Shutting down agents for investigation {investigation_id}")
            
            # Get all agents from investigation state
            investigation = await self.state_manager.get_investigation(investigation_id)
            agents_to_stop = [orchestrator]
            if investigation and hasattr(investigation, 'agent_tasks') and investigation.agent_tasks:
                agents_to_stop = investigation.agent_tasks
            
            for agent in agents_to_stop:
                if hasattr(agent, 'running'):
                    agent.running = False

            # Wait for tasks to complete
            try:
                await asyncio.wait_for(
                    asyncio.gather(*agent_tasks, return_exceptions=True),
                    timeout=self.config.agent_shutdown_timeout
                )
            except asyncio.TimeoutError:
                logger.warning("Agent shutdown timeout")
                # Cancel remaining tasks
                for task in agent_tasks:
                    if not task.done():
                        task.cancel()

        except Exception as e:
            logger.error(f"Error monitoring investigation {investigation_id}: {e}", exc_info=True)
            await self.state_manager.update_investigation_status(
                investigation_id, InvestigationStatus.FAILED, str(e)
            )

    async def _broadcast_investigation_updates(self, investigation_id: str):
        """Broadcast investigation updates via WebSocket.

        Args:
            investigation_id: Investigation ID
        """
        investigation = await self.state_manager.get_investigation(investigation_id)
        if not investigation or not investigation.tracer:
            return

        tracer = investigation.tracer
        snapshot = tracer.get_snapshot()

        # Update agent states in state manager
        for agent_name, agent_data in snapshot.get('agents', {}).items():
            await self.state_manager.update_agent_state(agent_name, {
                'status': agent_data.get('health'),
                'queue_size': agent_data.get('queue', 0),
                'processed_count': agent_data.get('processed', 0),
                'avg_time': agent_data.get('avg_time', 0.0),
                'errors': agent_data.get('errors', 0)
            })

            # Broadcast agent status
            await self.connection_manager.broadcast_to_type(
                {
                    'agent_name': agent_name,
                    'status': agent_data.get('health'),
                    'queue_size': agent_data.get('queue', 0),
                    'processed_count': agent_data.get('processed', 0),
                    'avg_time': agent_data.get('avg_time', 0.0),
                    'errors': agent_data.get('errors', 0)
                },
                'agent_status'
            )

        # Broadcast phase change
        phase_data = snapshot.get('phase', {})
        await self.connection_manager.broadcast_to_type(
            {
                'phase': phase_data.get('current'),
                'progress_percentage': phase_data.get('progress', 0.0),
                'estimated_time': phase_data.get('avg_time', 0.0),
                'duration': phase_data.get('duration', 0.0)
            },
            'phase_change'
        )

        # Broadcast metrics
        api_data = snapshot.get('api', {})
        system_data = snapshot.get('system', {})
        await self.connection_manager.broadcast_to_type(
            {
                'cpu': 0.0,  # CPU not tracked in tracer
                'memory': system_data.get('memory_mb', 0.0),
                'api_calls': api_data.get('calls', 0),
                'cost': api_data.get('cost', 0.0)
            },
            'metrics_update'
        )

        # Broadcast timeline events from message traces
        if tracer.message_traces:
            for trace in list(tracer.message_traces)[-5:]:  # Last 5 messages
                await self.connection_manager.broadcast_to_type(
                    {
                        'timestamp': trace.timestamp,
                        'event': trace.msg_type,
                        'severity': 'info',
                        'source': trace.sender
                    },
                    'timeline_event'
                )

    async def _broadcast_report_generated(self, investigation_id: str, report: Dict[str, Any]):
        """Broadcast report generation completion.

        Args:
            investigation_id: Investigation ID
            report: Generated report dictionary
        """
        incident_id = report.get('incident_summary', {}).get('incident_id', investigation_id)
        report_metadata = report.get('report_metadata', {})
        
        await self.connection_manager.broadcast_to_type(
            {
                'investigation_id': investigation_id,
                'incident_id': incident_id,
                'report_id': report_metadata.get('report_id'),
                'generated_at': report_metadata.get('generated_at'),
                'report_paths': {
                    'json': f'/api/reports/{incident_id}.json',
                    'html': f'/api/reports/{incident_id}.html',
                    'markdown': f'/api/reports/{incident_id}.md',
                },
                'report': report  # Include full report in broadcast
            },
            'report_generated'
        )

    async def pause_investigation(self, investigation_id: str) -> bool:
        """Pause an investigation.

        Args:
            investigation_id: Investigation ID

        Returns:
            True if paused successfully
        """
        investigation = await self.state_manager.get_investigation(investigation_id)
        if not investigation:
            return False

        if investigation.status == InvestigationStatus.RUNNING:
            # Note: Actual pausing would require agent coordination
            # For now, we just update the status
            await self.state_manager.update_investigation_status(
                investigation_id, InvestigationStatus.PAUSED
            )
            return True

        return False

    async def resume_investigation(self, investigation_id: str) -> bool:
        """Resume a paused investigation.

        Args:
            investigation_id: Investigation ID

        Returns:
            True if resumed successfully
        """
        investigation = await self.state_manager.get_investigation(investigation_id)
        if not investigation:
            return False

        if investigation.status == InvestigationStatus.PAUSED:
            await self.state_manager.update_investigation_status(
                investigation_id, InvestigationStatus.RUNNING
            )
            return True

        return False

    async def stop_investigation_agents(self, investigation_id: str):
        """Stop all agents for an investigation (for testing/cleanup).

        Args:
            investigation_id: Investigation ID
        """
        investigation = await self.state_manager.get_investigation(investigation_id)
        if investigation and hasattr(investigation, 'agent_tasks') and investigation.agent_tasks:
            logger.info(f"Stopping agents for investigation {investigation_id}")
            for agent in investigation.agent_tasks:
                if hasattr(agent, 'running'):
                    agent.running = False
            # Brief wait for agents to process stop
            await asyncio.sleep(0.2)

