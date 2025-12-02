"""Base agent class with async message handling."""

import asyncio
from abc import ABC, abstractmethod
from typing import Dict, Optional, Callable, TYPE_CHECKING
from asyncio import Queue
import time

from protocols.a2a_protocol import Message, MessageType, A2AProtocol
from utils.logger import get_logger, setup_logger

if TYPE_CHECKING:
    from observability.tracer import SystemTracer


class BaseAgent(ABC):
    """Abstract base class for all agents."""

    def __init__(
        self,
        name: str,
        correlation_id: str,
        heartbeat_interval: float = 30.0,
        tracer: Optional['SystemTracer'] = None
    ):
        """Initialize base agent.

        Args:
            name: Agent name
            correlation_id: Correlation ID for tracking
            heartbeat_interval: Interval in seconds for heartbeat messages
            tracer: Optional system tracer for observability
        """
        self.name = name
        self.correlation_id = correlation_id
        self.inbox: Queue = Queue()
        self.outbox: Queue = Queue()
        self.running = False
        self.logger = get_logger(__name__, correlation_id, name)
        self._message_handlers: Dict[MessageType, Callable] = {}
        self._message_router: Optional[Callable] = None
        self._heartbeat_interval = heartbeat_interval
        self._last_heartbeat = 0.0
        self._tasks_processed = 0
        self._messages_sent = 0
        self._messages_received = 0
        self._tracer = tracer
        self._register_handlers()

        # Register with tracer if available
        if self._tracer:
            from observability.tracer import AgentHealth
            self._tracer.register_agent(self.name)
            self._tracer.update_agent_health(self.name, AgentHealth.STARTING)

    def set_message_router(self, router: Callable):
        """Set the message router for sending messages via the orchestrator.

        Args:
            router: Callable that routes messages
        """
        self._message_router = router

    def _register_handlers(self):
        """Register message type handlers. Override to add custom handlers."""
        self._message_handlers[MessageType.START] = self._handle_start
        self._message_handlers[MessageType.STOP] = self._handle_stop
        self._message_handlers[MessageType.TASK_ASSIGNED] = self._handle_task_assigned
        self._message_handlers[MessageType.STATUS_REQUEST] = self._handle_status_request

    async def start(self):
        """Start the agent's message processing loop."""
        self.running = True
        self.logger.info(f"Agent {self.name} started")
        self._last_heartbeat = time.time()

        # Update tracer
        if self._tracer:
            from observability.tracer import AgentHealth
            self._tracer.update_agent_health(self.name, AgentHealth.RUNNING)

        await self.on_start()

        # Start background tasks
        heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        outbox_task = asyncio.create_task(self._outbox_processor())

        try:
            while self.running:
                try:
                    # Wait for messages with timeout to allow graceful shutdown
                    message = await asyncio.wait_for(self.inbox.get(), timeout=0.1)
                    self._messages_received += 1

                    # Update tracer
                    if self._tracer:
                        self._tracer.record_message_received(self.name)
                        self._tracer.update_agent_queue(self.name, self.inbox.qsize())

                    await self._process_message(message)
                except asyncio.TimeoutError:
                    # No message received, continue loop
                    # Update queue size periodically
                    if self._tracer:
                        self._tracer.update_agent_queue(self.name, self.inbox.qsize())
                    continue
                except Exception as e:
                    self.logger.error(f"Error processing message: {e}", exc_info=True)
        finally:
            # Cancel background tasks
            heartbeat_task.cancel()
            outbox_task.cancel()
            try:
                await heartbeat_task
            except asyncio.CancelledError:
                pass
            try:
                await outbox_task
            except asyncio.CancelledError:
                pass

        # Update tracer
        if self._tracer:
            from observability.tracer import AgentHealth
            self._tracer.update_agent_health(self.name, AgentHealth.STOPPED)

        await self.on_stop()
        self.logger.info(f"Agent {self.name} stopped")

    async def _process_message(self, message: Message):
        """Process incoming message.

        Args:
            message: Message to process
        """
        self.logger.info(
            f"Received message",
            extra={
                'extra_fields': {
                    'msg_type': message.msg_type.value,
                    'sender': message.sender,
                    'msg_id': message.msg_id
                }
            }
        )

        handler = self._message_handlers.get(message.msg_type)
        if handler:
            await handler(message)
        else:
            self.logger.warning(f"No handler for message type: {message.msg_type}")

    async def _heartbeat_loop(self):
        """Background task that sends periodic heartbeats."""
        while self.running:
            try:
                await asyncio.sleep(self._heartbeat_interval)
                if self.running:
                    await self._send_heartbeat()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in heartbeat loop: {e}", exc_info=True)

    async def _send_heartbeat(self):
        """Send a heartbeat message to the orchestrator."""
        current_time = time.time()
        heartbeat = A2AProtocol.create_heartbeat(
            sender=self.name,
            status="healthy",
            metadata={
                'tasks_processed': self._tasks_processed,
                'messages_sent': self._messages_sent,
                'messages_received': self._messages_received,
                'uptime_seconds': current_time - self._last_heartbeat if self._last_heartbeat else 0
            }
        )
        await self.outbox.put(heartbeat)
        self._last_heartbeat = current_time

    async def _outbox_processor(self):
        """Background task that processes outgoing messages."""
        while self.running:
            try:
                # Wait for messages in outbox with timeout
                message = await asyncio.wait_for(self.outbox.get(), timeout=0.1)
                if self._message_router:
                    await self._message_router(message)
                    self._messages_sent += 1
                else:
                    self.logger.warning(f"No message router configured, dropping message: {message.msg_id}")
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in outbox processor: {e}", exc_info=True)

    async def send_message(self, message: Message, target_inbox: Optional[Queue] = None):
        """Send message to another agent.

        Args:
            message: Message to send
            target_inbox: (Deprecated) Target agent's inbox queue. Use outbox instead.
        """
        self.logger.info(
            f"Sending message",
            extra={
                'extra_fields': {
                    'msg_type': message.msg_type.value,
                    'receiver': message.receiver,
                    'msg_id': message.msg_id
                }
            }
        )

        # Update tracer
        if self._tracer:
            self._tracer.record_message_sent(self.name)

        if target_inbox:
            # Legacy direct send
            await target_inbox.put(message)
        else:
            # Use outbox and message router
            await self.outbox.put(message)

    async def _handle_start(self, message: Message):
        """Handle START message."""
        self.logger.info("Received START message")

    async def _handle_stop(self, message: Message):
        """Handle STOP message."""
        self.logger.info("Received STOP message")
        self.running = False

    async def _handle_task_assigned(self, message: Message):
        """Handle TASK_ASSIGNED message.

        Args:
            message: Task assignment message
        """
        self.logger.info("Task assigned", extra={'extra_fields': message.payload})
        self._tasks_processed += 1

        # Track processing time
        start_time = time.time()
        success = True

        try:
            await self.process_task(message)
        except Exception as e:
            success = False
            raise
        finally:
            processing_time = time.time() - start_time
            if self._tracer:
                self._tracer.record_task_processed(
                    self.name,
                    processing_time,
                    success
                )

    async def _handle_status_request(self, message: Message):
        """Handle STATUS_REQUEST message.

        Args:
            message: Status request message
        """
        status = {
            'agent_name': self.name,
            'status': 'healthy' if self.running else 'stopped',
            'tasks_processed': self._tasks_processed,
            'messages_sent': self._messages_sent,
            'messages_received': self._messages_received,
            'uptime_seconds': time.time() - self._last_heartbeat if self._last_heartbeat else 0
        }

        response = A2AProtocol.create_status_response(
            sender=self.name,
            receiver=message.sender,
            status=status,
            reply_to=message.msg_id
        )
        await self.send_message(response)

    @abstractmethod
    async def process_task(self, message: Message):
        """Process assigned task. Must be implemented by subclasses.

        Args:
            message: Task message containing task details
        """
        pass

    async def on_start(self):
        """Called when agent starts. Override for custom initialization."""
        pass

    async def on_stop(self):
        """Called when agent stops. Override for custom cleanup."""
        pass
