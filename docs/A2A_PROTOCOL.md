# A2A (Agent-to-Agent) Protocol Documentation

## Overview

The A2A protocol provides a comprehensive message-passing framework for inter-agent communication with built-in observability, routing, and error handling.

## Message Structure

### Message Class

```python
@dataclass
class Message:
    msg_type: MessageType          # Type of message
    sender: str                    # Agent name sending the message
    receiver: str                  # Agent name receiving the message
    payload: Dict[str, Any]        # Message data
    msg_id: str                    # Unique message identifier (UUID)
    timestamp: str                 # ISO 8601 timestamp
    correlation_id: Optional[str]  # For request/response matching
    reply_to: Optional[str]        # Original message ID being replied to
```

### Message Categories

Messages are categorized into 4 types:

1. **REQUEST** - Request for action or data
   - `TASK_ASSIGNED`, `DATA_REQUEST`, `STATUS_REQUEST`, `START`, `STOP`

2. **RESPONSE** - Response to a request
   - `TASK_COMPLETED`, `DATA_RESPONSE`, `STATUS_RESPONSE`, `EVIDENCE_COLLECTED`, etc.

3. **ERROR** - Error notifications
   - `TASK_FAILED`, `ERROR`, `DEAD_LETTER`

4. **STATUS** - Status updates and health checks
   - `HEARTBEAT`, `PHASE_TRANSITION`, `INVESTIGATION_COMPLETE`

## Agent Components

### Inbox Queue
- **Purpose**: Receive messages from other agents
- **Type**: `asyncio.Queue`
- **Processing**: Messages processed in FIFO order

### Outbox Queue
- **Purpose**: Send messages to other agents via the message router
- **Type**: `asyncio.Queue`
- **Processing**: Background task processes outbound messages

### Message Router
- **Location**: Orchestrator agent
- **Function**: Routes messages to the correct agent inbox
- **Features**:
  - Routing table lookup
  - Dead letter queue for undeliverable messages
  - Message history tracking

### Heartbeat Mechanism

Agents send periodic heartbeat messages to the orchestrator:

```python
{
    'status': 'healthy',
    'metadata': {
        'tasks_processed': int,
        'messages_sent': int,
        'messages_received': int,
        'uptime_seconds': float
    }
}
```

**Heartbeat Intervals:**
- Regular agents: 30 seconds (configurable)
- Orchestrator: 10 seconds (faster monitoring)

## Orchestrator Features

### Message Router

The orchestrator maintains a routing table and forwards all messages:

```python
_routing_table = {
    'EvidenceCollector': evidence_collector.inbox,
    'TimelineBuilder': timeline_builder.inbox,
    'RootCauseAnalyzer': root_cause_analyzer.inbox,
    'DocumentationGenerator': documentation_generator.inbox,
    'Orchestrator': self.inbox
}
```

**Routing Process:**
1. Message arrives in outbox
2. Outbox processor extracts message
3. Calls `orchestrator.route_message(message)`
4. Orchestrator logs to message history
5. Looks up receiver in routing table
6. Delivers to inbox or dead letter queue

### Dead Letter Queue

Messages that cannot be delivered are sent to the dead letter queue:

```python
{
    'timestamp': str,
    'original_message': Message.to_dict(),
    'reason': str  # e.g., "Unknown receiver: InvalidAgent"
}
```

**Maximum Size:** 100 messages (circular buffer)

### Message History

All routed messages are tracked for observability:

```python
{
    'timestamp': str,
    'msg_id': str,
    'sender': str,
    'receiver': str,
    'msg_type': str,
    'category': str  # request/response/error/status
}
```

**Maximum Size:** 1000 messages (circular buffer)

## Usage Example

### Setting Up Agents with A2A Protocol

```python
# Create agents
orchestrator = OrchestratorAgent(
    name="Orchestrator",
    correlation_id=correlation_id,
    evidence_collector_inbox=evidence_collector.inbox,
    timeline_builder_inbox=timeline_builder.inbox,
    root_cause_analyzer_inbox=root_cause_analyzer.inbox,
    documentation_generator_inbox=documentation_generator.inbox
)

# Wire all agents to use orchestrator as message router
for agent in [evidence_collector, timeline_builder,
              root_cause_analyzer, documentation_generator, orchestrator]:
    agent.set_message_router(orchestrator.route_message)

# Start agents
await asyncio.gather(
    evidence_collector.start(),
    timeline_builder.start(),
    root_cause_analyzer.start(),
    documentation_generator.start(),
    orchestrator.start()
)
```

### Sending Messages

Agents use the outbox for all communication:

```python
# Create message
message = Message(
    msg_type=MessageType.EVIDENCE_COLLECTED,
    sender=self.name,
    receiver="Orchestrator",
    payload={'evidence': evidence_data},
    correlation_id=self.correlation_id
)

# Send via outbox (routes through orchestrator)
await self.send_message(message)
```

### Monitoring Agent Status

```python
# Get status of all agents
status = orchestrator.get_agent_status()

# Returns:
{
    'agents': {
        'EvidenceCollector': {
            'timestamp': str,
            'status': 'healthy',
            'tasks_processed': int,
            'messages_sent': int,
            'messages_received': int,
            'uptime_seconds': float
        },
        ...
    },
    'message_history_count': int,
    'dead_letter_count': int,
    'current_phase': str
}
```

### Viewing Message Flow

```python
# Get message flow history
messages = orchestrator.get_message_flow_summary()

# Returns list of:
[
    {
        'timestamp': '2025-01-15T10:00:00Z',
        'msg_id': 'uuid',
        'sender': 'EvidenceCollector',
        'receiver': 'Orchestrator',
        'msg_type': 'evidence_collected',
        'category': 'response'
    },
    ...
]
```

## Running the A2A Demonstration

The enhanced demonstration shows real-time message flow with color coding:

```bash
python3 scripts/main_a2a_demo.py --incident-file examples/sample_incident_database.json
```

**Features:**
- ✅ Real-time message flow visualization
- ✅ Color-coded message categories
  - 🔵 Blue: Requests
  - 🟢 Green: Responses
  - 🔴 Red: Errors
  - 🟡 Yellow: Status updates
- ✅ Phase transition notifications
- ✅ Agent health monitoring
- ✅ Message routing statistics
- ✅ Dead letter queue monitoring

## Protocol Helper Methods

The `A2AProtocol` class provides helper methods for common message types:

```python
# Task assignment
A2AProtocol.create_task_assignment(sender, receiver, task_data, correlation_id)

# Task completion
A2AProtocol.create_task_completion(sender, receiver, result, correlation_id, reply_to)

# Heartbeat
A2AProtocol.create_heartbeat(sender, status, metadata)

# Error
A2AProtocol.create_error(sender, receiver, error_message, correlation_id, reply_to)

# Status request/response
A2AProtocol.create_status_request(sender, receiver)
A2AProtocol.create_status_response(sender, receiver, status, reply_to)
```

## Benefits

1. **Observability**: Complete message history and agent health tracking
2. **Reliability**: Dead letter queue prevents message loss
3. **Debugging**: Color-coded message flow visualization
4. **Scalability**: Easy to add new agents via routing table
5. **Monitoring**: Heartbeat mechanism for agent health
6. **Tracing**: Correlation IDs link related messages
7. **Decoupling**: Agents don't need direct references to each other

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Orchestrator                            │
│  ┌────────────────┐  ┌──────────────┐  ┌─────────────────┐ │
│  │ Message Router │  │ Dead Letter  │  │ Message History │ │
│  │   (Routing     │  │    Queue     │  │   (1000 msgs)   │ │
│  │    Table)      │  │  (100 msgs)  │  │                 │ │
│  └────────────────┘  └──────────────┘  └─────────────────┘ │
└──────────────┬──────────────────────────────────────────────┘
               │
       ┌───────┼───────┬─────────┬──────────┐
       │       │       │         │          │
   ┌───▼───┐ ┌▼────┐ ┌▼─────┐ ┌▼──────┐  ┌▼────┐
   │Inbox  │ │Inbox│ │Inbox │ │Inbox  │  │Inbox│
   │Outbox │ │Out  │ │Out   │ │Out    │  │Out  │
   ├───────┤ ├─────┤ ├──────┤ ├───────┤  ├─────┤
   │Evid   │ │Time │ │Root  │ │Doc    │  │Orch │
   │Coll   │ │Build│ │Cause │ │Gen    │  │     │
   └───────┘ └─────┘ └──────┘ └───────┘  └─────┘
      ↑          ↑        ↑         ↑         ↑
      └──────────┴────────┴─────────┴─────────┘
                 Heartbeat (every 30s)
```

## Message Flow Example

```
1. Orchestrator → EvidenceCollector: TASK_ASSIGNED
2. EvidenceCollector → Orchestrator: HEARTBEAT
3. EvidenceCollector → Orchestrator: EVIDENCE_COLLECTED
4. Orchestrator → TimelineBuilder: TASK_ASSIGNED
5. TimelineBuilder → Orchestrator: TIMELINE_BUILT
6. Orchestrator → RootCauseAnalyzer: TASK_ASSIGNED
7. All Agents → Orchestrator: HEARTBEAT (periodic)
8. RootCauseAnalyzer → Orchestrator: ROOT_CAUSE_IDENTIFIED
9. Orchestrator → DocumentationGenerator: TASK_ASSIGNED
10. DocumentationGenerator → Orchestrator: DOCUMENTATION_GENERATED
11. Orchestrator → All: INVESTIGATION_COMPLETE
```

All messages flow through the orchestrator's message router for tracking and observability.
