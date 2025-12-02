"""System tracer for observability and monitoring of multi-agent system."""

import time
import os

# Conditional import for psutil (optional dependency)
try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    psutil = None
    _HAS_PSUTIL = False
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import deque
from enum import Enum


class AgentHealth(Enum):
    """Agent health status."""
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"
    STARTING = "starting"


@dataclass
class AgentMetrics:
    """Metrics for a single agent."""
    name: str
    health: AgentHealth = AgentHealth.STOPPED
    queue_size: int = 0
    tasks_processed: int = 0
    messages_sent: int = 0
    messages_received: int = 0
    total_processing_time: float = 0.0
    avg_processing_time: float = 0.0
    last_activity: Optional[float] = None
    errors: int = 0


@dataclass
class PhaseMetrics:
    """Metrics for investigation phases."""
    current_phase: str = "INITIALIZING"
    phase_start_time: float = field(default_factory=time.time)
    phase_progress: float = 0.0  # 0-100%
    phases_completed: List[str] = field(default_factory=list)
    phase_durations: Dict[str, float] = field(default_factory=dict)


@dataclass
class APIMetrics:
    """Metrics for API calls."""
    total_calls: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0
    api_latencies: List[float] = field(default_factory=list)
    avg_latency: float = 0.0


@dataclass
class SystemMetrics:
    """System-level metrics."""
    start_time: float = field(default_factory=time.time)
    memory_mb: float = 0.0
    peak_memory_mb: float = 0.0
    total_messages: int = 0
    dead_letters: int = 0


@dataclass
class MessageTrace:
    """Trace of a message between agents."""
    timestamp: float
    sender: str
    receiver: str
    msg_type: str
    msg_id: str
    payload_summary: str = ""


class SystemTracer:
    """Central tracer for system observability."""

    def __init__(self, correlation_id: str, verbose: bool = False):
        """Initialize system tracer.

        Args:
            correlation_id: Investigation correlation ID
            verbose: Enable verbose trace logging
        """
        self.correlation_id = correlation_id
        self.verbose = verbose

        # Metrics storage
        self.agent_metrics: Dict[str, AgentMetrics] = {}
        self.phase_metrics = PhaseMetrics()
        self.api_metrics = APIMetrics()
        self.system_metrics = SystemMetrics()

        # Message trace history (last 100 messages)
        self.message_traces: deque = deque(maxlen=100)

        # Investigation metadata
        self.incident_id: Optional[str] = None
        self.investigation_start: float = time.time()

        # Progress tracking
        self.evidence_sources_total: int = 0
        self.evidence_sources_complete: int = 0

    def register_agent(self, name: str):
        """Register an agent for tracking.

        Args:
            name: Agent name
        """
        if name not in self.agent_metrics:
            self.agent_metrics[name] = AgentMetrics(name=name)

    def update_agent_health(self, name: str, health: AgentHealth):
        """Update agent health status.

        Args:
            name: Agent name
            health: Health status
        """
        if name in self.agent_metrics:
            self.agent_metrics[name].health = health
            self.agent_metrics[name].last_activity = time.time()

    def update_agent_queue(self, name: str, queue_size: int):
        """Update agent queue size.

        Args:
            name: Agent name
            queue_size: Current queue size
        """
        if name in self.agent_metrics:
            self.agent_metrics[name].queue_size = queue_size

    def record_task_processed(
        self,
        name: str,
        processing_time: float,
        success: bool = True
    ):
        """Record a task completion.

        Args:
            name: Agent name
            processing_time: Time taken to process task (seconds)
            success: Whether task succeeded
        """
        if name not in self.agent_metrics:
            self.register_agent(name)

        metrics = self.agent_metrics[name]
        metrics.tasks_processed += 1
        metrics.total_processing_time += processing_time
        metrics.avg_processing_time = (
            metrics.total_processing_time / metrics.tasks_processed
        )
        metrics.last_activity = time.time()

        if not success:
            metrics.errors += 1

    def record_message_sent(self, name: str):
        """Record a message sent by agent.

        Args:
            name: Agent name
        """
        if name not in self.agent_metrics:
            self.register_agent(name)

        self.agent_metrics[name].messages_sent += 1
        self.system_metrics.total_messages += 1

    def record_message_received(self, name: str):
        """Record a message received by agent.

        Args:
            name: Agent name
        """
        if name not in self.agent_metrics:
            self.register_agent(name)

        self.agent_metrics[name].messages_received += 1

    def trace_message(
        self,
        sender: str,
        receiver: str,
        msg_type: str,
        msg_id: str,
        payload: Optional[Dict[str, Any]] = None
    ):
        """Trace a message between agents.

        Args:
            sender: Sender agent name
            receiver: Receiver agent name
            msg_type: Message type
            msg_id: Message ID
            payload: Optional message payload for summary
        """
        # Create payload summary
        payload_summary = ""
        if payload and self.verbose:
            keys = list(payload.keys())[:3]  # First 3 keys
            payload_summary = f"({', '.join(keys)})"

        trace = MessageTrace(
            timestamp=time.time(),
            sender=sender,
            receiver=receiver,
            msg_type=msg_type,
            msg_id=msg_id[:8],  # Short ID
            payload_summary=payload_summary
        )
        self.message_traces.append(trace)

        # Log trace if verbose
        if self.verbose:
            TraceLogger.log_message(trace)

    def update_phase(self, phase: str, progress: float = 0.0):
        """Update current investigation phase.

        Args:
            phase: Phase name
            progress: Progress percentage (0-100)
        """
        # Record duration of previous phase
        if self.phase_metrics.current_phase != "INITIALIZING":
            duration = time.time() - self.phase_metrics.phase_start_time
            self.phase_metrics.phase_durations[
                self.phase_metrics.current_phase
            ] = duration
            self.phase_metrics.phases_completed.append(
                self.phase_metrics.current_phase
            )

        # Update to new phase
        self.phase_metrics.current_phase = phase
        self.phase_metrics.phase_start_time = time.time()
        self.phase_metrics.phase_progress = progress

    def update_phase_progress(self, progress: float):
        """Update progress of current phase.

        Args:
            progress: Progress percentage (0-100)
        """
        self.phase_metrics.phase_progress = min(100.0, max(0.0, progress))

    def record_api_call(
        self,
        tokens: int = 0,
        cost: float = 0.0,
        latency: float = 0.0
    ):
        """Record an API call.

        Args:
            tokens: Tokens used
            cost: Estimated cost in USD
            latency: API call latency in seconds
        """
        self.api_metrics.total_calls += 1
        self.api_metrics.total_tokens += tokens
        self.api_metrics.estimated_cost += cost

        if latency > 0:
            self.api_metrics.api_latencies.append(latency)
            self.api_metrics.avg_latency = (
                sum(self.api_metrics.api_latencies) /
                len(self.api_metrics.api_latencies)
            )

    def record_dead_letter(self):
        """Record a dead letter message."""
        self.system_metrics.dead_letters += 1

    def update_system_metrics(self):
        """Update system-level metrics (memory, etc.)."""
        if _HAS_PSUTIL and psutil is not None:
            process = psutil.Process(os.getpid())
            memory_mb = process.memory_info().rss / 1024 / 1024
            self.system_metrics.memory_mb = memory_mb
            self.system_metrics.peak_memory_mb = max(
                self.system_metrics.peak_memory_mb,
                memory_mb
            )

    def set_incident(self, incident_id: str):
        """Set the current incident being investigated.

        Args:
            incident_id: Incident identifier
        """
        self.incident_id = incident_id

    def set_evidence_sources(self, total: int, complete: int):
        """Update evidence source progress.

        Args:
            total: Total evidence sources
            complete: Completed evidence sources
        """
        self.evidence_sources_total = total
        self.evidence_sources_complete = complete

    def get_uptime(self) -> float:
        """Get investigation uptime in seconds.

        Returns:
            Uptime in seconds
        """
        return time.time() - self.investigation_start

    def get_current_phase_duration(self) -> float:
        """Get duration of current phase in seconds.

        Returns:
            Phase duration in seconds
        """
        return time.time() - self.phase_metrics.phase_start_time

    def get_avg_phase_time(self) -> float:
        """Get average phase completion time.

        Returns:
            Average phase time in seconds
        """
        if not self.phase_metrics.phase_durations:
            return 0.0
        return sum(self.phase_metrics.phase_durations.values()) / len(
            self.phase_metrics.phase_durations
        )

    def get_snapshot(self) -> Dict[str, Any]:
        """Get current metrics snapshot.

        Returns:
            Dictionary of all current metrics
        """
        self.update_system_metrics()

        return {
            'correlation_id': self.correlation_id,
            'incident_id': self.incident_id,
            'uptime': self.get_uptime(),
            'phase': {
                'current': self.phase_metrics.current_phase,
                'progress': self.phase_metrics.phase_progress,
                'duration': self.get_current_phase_duration(),
                'avg_time': self.get_avg_phase_time(),
                'completed': self.phase_metrics.phases_completed
            },
            'agents': {
                name: {
                    'health': m.health.value,
                    'queue': m.queue_size,
                    'processed': m.tasks_processed,
                    'avg_time': m.avg_processing_time,
                    'errors': m.errors
                }
                for name, m in self.agent_metrics.items()
            },
            'api': {
                'calls': self.api_metrics.total_calls,
                'tokens': self.api_metrics.total_tokens,
                'cost': self.api_metrics.estimated_cost,
                'avg_latency': self.api_metrics.avg_latency
            },
            'system': {
                'memory_mb': self.system_metrics.memory_mb,
                'peak_memory_mb': self.system_metrics.peak_memory_mb,
                'total_messages': self.system_metrics.total_messages,
                'dead_letters': self.system_metrics.dead_letters
            },
            'evidence': {
                'total': self.evidence_sources_total,
                'complete': self.evidence_sources_complete
            }
        }


class Dashboard:
    """Real-time console dashboard for system monitoring."""

    @staticmethod
    def render(tracer: SystemTracer, clear_screen: bool = True):
        """Render dashboard to console.

        Args:
            tracer: System tracer instance
            clear_screen: Whether to clear screen before rendering
        """
        if clear_screen:
            # Clear screen (works on Unix/Windows)
            os.system('cls' if os.name == 'nt' else 'clear')

        snapshot = tracer.get_snapshot()

        # Header
        print("=" * 70)
        print("🔍 Incident Intelligence System Dashboard")
        print("=" * 70)

        # Phase progress
        phase = snapshot['phase']
        progress_bar = Dashboard._progress_bar(phase['progress'], width=40)
        print(f"\nPhase: {phase['current']}")
        print(f"{progress_bar} {phase['progress']:.0f}%")
        print(f"Duration: {phase['duration']:.1f}s")

        # Agent status
        print("\n" + "=" * 70)
        print("Agent Status:")
        print("-" * 70)
        print(f"{'Agent':<20} {'Status':<10} {'Queue':<8} {'Processed':<10} {'Avg Time':<10}")
        print("-" * 70)

        for name, metrics in sorted(snapshot['agents'].items()):
            status_icon = Dashboard._health_icon(metrics['health'])
            avg_time = f"{metrics['avg_time']:.2f}s" if metrics['avg_time'] > 0 else "-"

            print(
                f"{name[:18]:<20} "
                f"{status_icon} {metrics['health']:<6} "
                f"{metrics['queue']:<8} "
                f"{metrics['processed']:<10} "
                f"{avg_time:<10}"
            )

        # Performance summary
        print("\n" + "=" * 70)
        print("Performance:")
        print("-" * 70)

        api = snapshot['api']
        system = snapshot['system']

        avg_phase = snapshot['phase']['avg_time']
        avg_phase_str = f"{avg_phase:.1f}s" if avg_phase > 0 else "N/A"

        print(f"Avg Phase Time: {avg_phase_str}")
        print(f"Total API Calls: {api['calls']} (${api['cost']:.4f})")
        print(f"Memory Used: {system['memory_mb']:.1f}MB (peak: {system['peak_memory_mb']:.1f}MB)")
        print(f"Total Messages: {system['total_messages']}")
        if system['dead_letters'] > 0:
            print(f"⚠️  Dead Letters: {system['dead_letters']}")

        # Investigation info
        print("\n" + "=" * 70)
        print("Current Investigation:")
        print("-" * 70)

        incident_id = snapshot['incident_id'] or "Not started"
        print(f"Incident ID: {incident_id}")

        uptime = snapshot['uptime']
        minutes = int(uptime // 60)
        seconds = int(uptime % 60)
        print(f"Started: {minutes}m {seconds}s ago")

        evidence = snapshot['evidence']
        if evidence['total'] > 0:
            print(f"Evidence Sources: {evidence['complete']}/{evidence['total']} complete")

        print("=" * 70)

    @staticmethod
    def _progress_bar(progress: float, width: int = 40) -> str:
        """Create a progress bar string.

        Args:
            progress: Progress percentage (0-100)
            width: Width of progress bar

        Returns:
            Progress bar string
        """
        filled = int((progress / 100) * width)
        empty = width - filled
        return f"[{'=' * filled}>{'.' * empty}]"

    @staticmethod
    def _health_icon(health: str) -> str:
        """Get icon for health status.

        Args:
            health: Health status string

        Returns:
            Status icon
        """
        icons = {
            'running': '✅',
            'stopped': '⏸️',
            'error': '❌',
            'starting': '⚡'
        }
        return icons.get(health, '❓')


class TraceLogger:
    """Logger for message trace events."""

    @staticmethod
    def log_message(trace: MessageTrace):
        """Log a message trace event.

        Args:
            trace: Message trace to log
        """
        timestamp = datetime.fromtimestamp(trace.timestamp).strftime('%H:%M:%S')

        # Truncate long names
        sender = trace.sender[:15]
        receiver = trace.receiver[:15]
        msg_type = trace.msg_type.lower().replace('_', ' ')

        print(
            f"[{timestamp}] {sender:>15} → {receiver:<15}: "
            f"{msg_type} {trace.payload_summary}"
        )

    @staticmethod
    def log_event(event: str, details: str = ""):
        """Log a general system event.

        Args:
            event: Event name
            details: Event details
        """
        timestamp = datetime.now().strftime('%H:%M:%S')
        print(f"[{timestamp}] 🔔 {event}: {details}")
