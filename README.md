# Post-Incident Intelligence System

A complete multi-agent system for automated incident investigation and root cause analysis, built with Python's asyncio for concurrent agent execution.

## Overview

This system uses multiple specialized agents that communicate via an Agent-to-Agent (A2A) protocol to investigate incidents, build timelines, identify root causes, and generate comprehensive reports.

### Architecture

```
┌─────────────────┐
│  Orchestrator   │ ◄── State Machine Controller
└────────┬────────┘
         │
    ┌────┴──────┬─────────┬────────────┐
    │           │         │            │
┌───▼─────┐ ┌───▼────┐ ┌──▼───┐  ┌─────▼───────┐
│Evidence │ │Timeline│ │Root  │  │Documentation│
│Collector│ │Builder │ │Cause │  │Generator    │
└─────────┘ └────────┘ └──────┘  └─────────────┘
```

### Agent Communication Flow

```mermaid
sequenceDiagram
    participant User
    participant Orch as Orchestrator<br/>(State Machine)
    participant EC as Evidence<br/>Collector
    participant TB as Timeline<br/>Builder
    participant RCA as Root Cause<br/>Analyzer
    participant LA as Learning<br/>Agent
    participant DG as Documentation<br/>Generator

    User->>Orch: Start Investigation
    Note over Orch: Phase: COLLECTING

    Orch->>EC: TASK_ASSIGNED<br/>(collect evidence)
    activate EC
    EC->>EC: Gather logs, metrics,<br/>alerts, traces, Slack/Teams
    EC->>Orch: EVIDENCE_COLLECTED<br/>(evidence data)
    deactivate EC

    Note over Orch: Phase: ANALYZING

    Orch->>TB: TASK_ASSIGNED<br/>(build timeline)
    activate TB
    TB->>TB: Order events,<br/>detect phases,<br/>infer causality
    TB->>Orch: TIMELINE_BUILT<br/>(timeline data)
    deactivate TB

    Orch->>RCA: TASK_ASSIGNED<br/>(analyze root cause)
    activate RCA
    RCA->>RCA: Generate hypotheses,<br/>Five Whys,<br/>cascade analysis
    RCA->>Orch: ROOT_CAUSE_IDENTIFIED<br/>(analysis data)
    deactivate RCA

    Note over Orch: Phase: LEARNING

    Orch->>LA: TASK_ASSIGNED<br/>(learn patterns)
    activate LA
    LA->>LA: Search similar incidents,<br/>detect patterns,<br/>generate preventive measures
    LA->>Orch: LEARNING_COMPLETE<br/>(insights data)
    deactivate LA

    Note over Orch: Phase: DOCUMENTING

    Orch->>DG: TASK_ASSIGNED<br/>(generate report)
    activate DG
    DG->>DG: Create comprehensive<br/>JSON report with<br/>all findings
    DG->>Orch: DOCUMENTATION_GENERATED<br/>(report data)
    deactivate DG

    Note over Orch: Phase: COMPLETE
    Orch->>User: Investigation Complete<br/>(report saved)

    Note over Orch,DG: All messages flow through Orchestrator's<br/>message router with correlation IDs,<br/>heartbeats every 30s, dead letter queue
```

### State Machine Phases

1. **COLLECTING**: Gather evidence from data sources (logs, metrics, alerts, traces)
2. **ANALYZING**: Build timeline and identify root causes
3. **LEARNING**: Detect patterns and find similar historical incidents
4. **DOCUMENTING**: Generate comprehensive incident report
5. **COMPLETE**: Investigation finished

## Features

### A2A Protocol

- **Message Routing**: Centralized orchestrator routes all inter-agent messages
- **Heartbeat Monitoring**: Automatic health checks every 30 seconds
- **Dead Letter Queue**: Captures undeliverable messages (max 100)
- **Message History**: Tracks all messages for observability (max 1000)
- **Message Categories**: REQUEST, RESPONSE, ERROR, STATUS

### Core Features

- **Async Agent Communication**: All agents use asyncio with message queues
- **Structured Logging**: JSON logs with correlation IDs for tracing
- **State Machine**: Clear 5-phase investigation workflow (COLLECTING → ANALYZING → LEARNING → DOCUMENTING → COMPLETE)
- **Learning System**: Pattern detection and preventive recommendations from historical incidents
- **Mock Data Source**: Built-in test data for immediate use
- **No External Dependencies**: Uses only Python standard library (optional: anthropic, slack-sdk, httpx)
- **Type Safety**: Full type hints throughout

## Quick Start

### Installation

```bash
cd post-incident-intelligence
```

No package installation needed - uses only Python standard library!

### Run with Sample Incident

```bash
# Standard mode
python3 main.py --incident-file examples/sample_incident_database.json

# A2A Protocol Demonstration (with message flow visualization)
python3 scripts/main_a2a_demo.py --incident-file examples/sample_incident_database.json
```

### Available Sample Incidents

1. `examples/sample_incident_database.json` - Database connection pool exhaustion
2. `examples/sample_incident_memory.json` - Memory leak causing OOM errors
3. `examples/sample_incident_cascade.json` - Cascading service failures

### A2A Protocol Demo

The enhanced A2A demonstration shows real-time message flow with color-coded visualization:

```bash
python3 scripts/main_a2a_demo.py --incident-file examples/sample_incident_cascade.json
```

**Features:**

- Real-time message flow with color coding
  - 🔵 Blue: Request messages
  - 🟢 Green: Response messages
  - 🔴 Red: Error messages
  - 🟡 Yellow: Status/heartbeat messages
- Phase transition notifications
- Agent health monitoring
- Message routing statistics
- Dead letter queue monitoring

## Usage

### Basic Usage

```bash
python main.py --incident-file <path-to-incident.json>
```

### Web Dashboard

The system includes a real-time web dashboard for monitoring investigations through a browser interface.

![Dashboard Screenshot](docs/images/Dashboard.png)

**Features:**

- **Live Investigation Status**: Monitor investigation phase (COLLECTING, ANALYZING, LEARNING, DOCUMENTING, COMPLETE) with real-time progress
- **Agent Health Monitoring**: View status of all agents (running/stopped), queue depth, tasks processed, and average processing time
- **System Metrics**: Track memory usage, API calls, estimated cost, and total messages
- **Timeline Events**: See investigation events as they occur with timestamps and source agents
- **Interactive Controls**:
  - Start new investigations with custom incident JSON
  - Load sample incidents with one click
  - Clear logs between investigations
  - Connection status indicator

**Dashboard Panels:**

1. **Start New Investigation**

   - JSON editor for incident data input
   - "Start Investigation" button to begin analysis
   - "Load Sample" button to populate with example incident
   - "Clear Logs" button to reset the view

2. **Investigation Phase**

   - Current phase display (COLLECTING → ANALYZING → LEARNING → DOCUMENTING → COMPLETE)
   - Progress bar showing completion percentage
   - Duration tracker

3. **System Metrics**

   - Memory usage (current)
   - API calls count (for LLM-powered analysis)
   - Estimated cost (based on API usage)
   - Total messages exchanged between agents

4. **Agent Status**

   - Real-time status for each agent (running/stopped)
   - Queue depth (pending messages)
   - Tasks processed count
   - Average processing time per task

5. **Timeline Events**
   - Live event feed with timestamps
   - Event types (evidence_collected, timeline_built, root_cause_identified, etc.)
   - Source agent for each event

**Access:**

The dashboard runs as a web service alongside the investigation system. When an investigation starts, the dashboard automatically updates to show progress and metrics in real-time.

### Advanced Options

```bash
python main.py \
  --incident-file examples/sample_incident_cascade.json \
  --output-dir ./reports \
  --log-level DEBUG
```

### Slack Integration

Collect Slack communications related to incidents to include in the investigation:

```bash
# With Slack integration (uses mock data if SLACK_TOKEN not configured)
python main.py \
  --incident-file examples/sample_incident_database.json \
  --collect-slack

# With custom time range
python main.py \
  --incident-file examples/sample_incident_database.json \
  --collect-slack \
  --start "2024-01-01T10:00:00" \
  --end "2024-01-01T12:00:00"
```

**Setup:**

1. Copy `.env.example` to `.env`
2. Configure `SLACK_TOKEN` (get from https://api.slack.com/apps)
3. Configure `SLACK_CHANNELS` (comma-separated list)
4. Install optional dependency: `pip install slack-sdk`
5. If no token is configured, mock Slack data will be used automatically

**Features:**

- Fetches messages from configured channels
- Searches for incident-related keywords
- Captures thread replies and mentions
- Rate limiting (3 requests/second)
- Falls back to realistic mock data if API unavailable

### Microsoft Teams Integration

Collect Microsoft Teams communications related to incidents to include in the investigation:

```bash
# With Teams integration (uses mock data if credentials not configured)
python main.py \
  --incident-file examples/sample_incident_database.json \
  --collect-teams

# With custom time range
python main.py \
  --incident-file examples/sample_incident_database.json \
  --collect-teams \
  --start "2024-01-01T10:00:00" \
  --end "2024-01-01T12:00:00"
```

**Setup:**

1. Copy `.env.example` to `.env`
2. Configure Azure AD credentials:
   - `TEAMS_TENANT_ID` - Azure AD tenant ID
   - `TEAMS_CLIENT_ID` - Application (client) ID
   - `TEAMS_CLIENT_SECRET` - Application secret
   - `TEAMS_TEAM_ID` - Microsoft Teams team ID
3. Configure `TEAMS_CHANNELS` (comma-separated list)
4. Install optional dependency: `pip install httpx`
5. If credentials are not configured, mock Teams data will be used automatically
6. See `.env.example` for complete Azure AD setup instructions

**Features:**

- Fetches messages from configured Teams channels
- Searches for incident-related keywords
- Captures thread replies, mentions, and reactions
- Parses adaptive cards (alerts, meeting invites)
- Extracts file attachment metadata
- Retrieves meeting transcripts (if available)
- User presence detection
- Rate limiting (10 requests/second)
- Falls back to realistic mock data if API unavailable

**Architecture:**

Both Slack and Teams integrations inherit from `BaseCommunicationTool`, providing a consistent interface and identical output format for seamless integration.

### Metrics Simulation

Generate realistic monitoring data similar to Datadog/CloudWatch with various incident patterns:

```bash
# Simulate memory leak incident
python main.py \
  --incident-file examples/sample_incident_database.json \
  --simulate-incident memory_leak \
  --duration 3600

# Simulate traffic spike
python main.py \
  --incident-file examples/sample_incident_cascade.json \
  --simulate-incident traffic_spike

# Simulate database issue
python main.py \
  --incident-file examples/sample_incident_database.json \
  --simulate-incident database_issue

# Simulate deploy failure
python main.py \
  --incident-file examples/sample_incident_memory.json \
  --simulate-incident deploy_failure
```

**Available Patterns:**

1. **memory_leak**: Gradual memory increase over 2 hours leading to OOM

   - Memory usage: 55% → 85%+
   - Response time degrades gradually
   - Errors increase over time

2. **traffic_spike**: Sudden 10x increase in request volume

   - Request rate spikes 10x (250 → 2500 req/s)
   - CPU at 85%+
   - Response time increases to 800ms

3. **database_issue**: Database connection pool exhaustion or slow queries

   - Response time spikes to 5000ms
   - DB connections at 95%+
   - High disk I/O, request rate drops

4. **deploy_failure**: Bad deployment causing immediate errors
   - Error rate jumps to 15% immediately
   - Request rate drops 50%
   - Response time increases

**Generated Metrics:**

- CPU usage (normal ~40%, spike to 95%)
- Memory usage (gradual increase for memory leaks)
- Request rate (drop during outage)
- Error rate (spike from 0.1% to 15%)
- Response time (increase from 200ms to 5000ms)
- Database connections
- Disk I/O

**Anomaly Detection:**

- Statistical analysis using z-score (3σ threshold)
- Baseline calculated from first 20% of data
- Anomalies classified by severity (low, medium, high, critical)

### LLM-Powered Analysis

Use multiple LLM providers for intelligent analysis with advanced reasoning across all agents:

```bash
# Basic LLM analysis (uses mock responses if no API key)
python main.py \
  --incident-file examples/sample_incident_database.json \
  --use-llm

# LLM with metrics simulation
python main.py \
  --incident-file examples/sample_incident_database.json \
  --simulate-incident memory_leak \
  --use-llm

# With Google Gemini (default)
export GOOGLE_API_KEY=...
python main.py --incident-file examples/sample_incident_database.json --use-llm

# With Anthropic Claude
export LLM_PROVIDER=anthropic
export ANTHROPIC_API_KEY=sk-ant-...
python main.py --incident-file examples/sample_incident_database.json --use-llm

# With OpenAI GPT
export LLM_PROVIDER=openai
export OPENAI_API_KEY=sk-...
python main.py --incident-file examples/sample_incident_database.json --use-llm
```

**Setup:**

1. Set `LLM_PROVIDER` environment variable (google, anthropic, or openai) - default is `google`
2. Set the appropriate API key (or use `.env` file)
3. Install the provider SDK: `pip install google-generativeai` or `pip install anthropic` or `pip install openai`
4. If no API key configured, mock LLM responses will be used automatically

**Supported Providers:**

| Provider         | API Key Variable    | Default Model            |
| ---------------- | ------------------- | ------------------------ |
| Google (default) | `GOOGLE_API_KEY`    | gemini-1.5-pro           |
| Anthropic        | `ANTHROPIC_API_KEY` | claude-sonnet-4-20250514 |
| OpenAI           | `OPENAI_API_KEY`    | gpt-4o                   |

**Per-Agent Configuration:**

Each agent can use a different LLM provider/model. Configure via environment variables:

```bash
# Enable LLM for specific agents with custom providers
EVIDENCE_COLLECTOR_LLM_ENABLED=true
EVIDENCE_COLLECTOR_LLM_PROVIDER=google
EVIDENCE_COLLECTOR_LLM_MODEL=gemini-1.5-flash

ROOT_CAUSE_ANALYZER_LLM_ENABLED=true
ROOT_CAUSE_ANALYZER_LLM_PROVIDER=google
ROOT_CAUSE_ANALYZER_LLM_MODEL=gemini-1.5-pro

DOCUMENTATION_GENERATOR_LLM_ENABLED=true
DOCUMENTATION_GENERATOR_LLM_PROVIDER=google
DOCUMENTATION_GENERATOR_LLM_MODEL=gemini-1.5-flash
```

**LLM-Enhanced Agents:**

When `--use-llm` is enabled, all agents gain enhanced capabilities:

1. **Evidence Collector**: Scores evidence relevance, summarizes logs, explains anomalies, correlates alerts
2. **Timeline Builder**: Identifies key events, detects phases, finds anomalies, infers causality
3. **Root Cause Analyzer**: Generates hypotheses, performs Five Whys, detects cascade effects
4. **Learning Agent**: Analyzes semantic similarity, identifies patterns, generates preventive measures
5. **Documentation Generator**: Creates executive/technical summaries, assesses impact, synthesizes lessons

**Analysis Output (Root Cause):**

```json
{
  "hypotheses": [
    {
      "hypothesis": "Database connection pool exhaustion due to connection leak",
      "supporting_evidence": [...],
      "confidence": 0.85,
      "reasoning": "Multiple metrics point to database issues..."
    }
  ],
  "five_whys": {
    "whys": [
      {"question": "Why?", "answer": "Because...", "depth": 1}
    ],
    "root_cause": "Recent code refactoring removed connection cleanup"
  },
  "cascade_analysis": [...],
  "triggering_event": {...},
  "llm_insights": {
    "hypotheses_generated": 3,
    "top_confidence": 0.85
  }
}
```

**Caching:**

- API responses cached for 24 hours in `.llm_cache/`
- Prevents duplicate API calls for same analysis
- Cache keys based on SHA-256 hash of prompts

### Learning System

The system includes intelligent pattern detection and learning from historical incidents to provide preventive recommendations:

```bash
# Runs automatically with every investigation
python main.py --incident-file examples/sample_incident_database.json
```

**Features:**

- **Historical Incident Storage**: All analyzed incidents are stored in `memory/incidents/incidents.json`
- **Similarity Search**: Finds similar past incidents using keyword-based matching (Jaccard similarity)
- **Pattern Detection**: Automatically detects 4 types of recurring patterns:
  - **Recurring Root Causes**: Same issue occurring 3+ times (60% similarity threshold)
  - **Time Patterns**: Incidents clustering on specific days of week (3+ occurrences) or hours (5+ occurrences)
  - **Deployment Correlations**: Issues after deploying specific services (2+ occurrences)
  - **Team Patterns**: Multiple incidents from same team (3+ occurrences)
- **Preventive Measures**: Generates priority-ranked recommendations based on:
  - Detected patterns (high priority for recurring issues)
  - Historical solutions from similar incidents
  - Current incident failure patterns

**Pre-loaded Historical Data:**

The system includes 10 historical incidents in `memory/historical_incidents/` covering:

- Database connection pool issues (4 incidents - triggers recurring pattern)
- Memory leaks and performance degradation
- Deployment failures
- Time-based patterns (multiple Monday/Wednesday incidents)

**Learning Insights Output:**

```json
{
  "similar_incidents": [
    {
      "incident_id": "INC-20241211-006",
      "similarity_score": 0.15,
      "title": "Order Service Degraded - Database Connection Pool Issues",
      "severity": "high"
    }
  ],
  "detected_patterns": [
    {
      "type": "recurring_root_cause",
      "pattern": "Database connection pool exhaustion",
      "occurrences": 4,
      "severity": "high",
      "message": "This root cause has occurred 3 times before"
    },
    {
      "type": "time_pattern",
      "pattern": "Incidents frequently occur on Monday",
      "occurrences": 4,
      "severity": "medium"
    }
  ],
  "preventive_measures": [
    {
      "priority": "high",
      "category": "process_improvement",
      "measure": "Implement automated checks to prevent recurring issue",
      "reasoning": "This issue has occurred 4 times",
      "based_on": "recurring_pattern"
    },
    {
      "priority": "medium",
      "category": "capacity_planning",
      "measure": "Investigate capacity/load during Monday peak hours",
      "based_on": "time_pattern"
    }
  ]
}
```

**Pattern Statistics:**

View pattern database stats in the report's `pattern_statistics` section:

- Total incidents tracked
- Number of patterns per type (recurring root causes, time patterns, etc.)

### Options

- `--incident-file`: Path to incident JSON file (required)
- `--output-dir`: Directory for reports (default: current directory)
- `--log-level`: Logging level - DEBUG, INFO, WARNING, ERROR (default: INFO)
- `--collect-slack`: Collect Slack communications related to the incident
- `--start`: Start time for Slack collection (ISO format). Defaults to incident start_time
- `--end`: End time for Slack collection (ISO format). Defaults to incident end_time
- `--simulate-incident`: Incident pattern to simulate (memory_leak, traffic_spike, database_issue, deploy_failure, normal)
- `--duration`: Override incident duration in seconds (only used with --simulate-incident)
- `--use-llm`: Use Claude API for intelligent root cause analysis (requires ANTHROPIC_API_KEY)

## Incident JSON Format

```json
{
  "incident_id": "INC-2025-001",
  "title": "Service Outage",
  "description": "Brief description",
  "severity": "high|critical",
  "status": "resolved",
  "start_time": "2025-01-15T14:30:00Z",
  "end_time": "2025-01-15T15:15:00Z",
  "affected_services": ["service1", "service2"],
  "reported_by": "source",
  "initial_impact": "Impact description"
}
```

## Project Structure

```
post-incident-intelligence/
├── agents/
│   ├── base_agent.py              # Abstract base class for all agents
│   ├── orchestrator.py            # State machine coordinator
│   ├── evidence_collector.py     # Gathers logs, metrics, alerts, traces
│   ├── timeline_builder.py       # Reconstructs event sequence
│   ├── root_cause_analyzer.py    # Identifies failure causes
│   ├── learning_agent.py          # Pattern detection and learning
│   └── documentation_generator.py # Creates incident reports
├── protocols/
│   └── a2a_protocol.py            # Inter-agent communication protocol
├── reasoning/
│   ├── providers/                  # LLM provider implementations
│   │   ├── base_provider.py       # Abstract LLM provider interface
│   │   ├── anthropic_provider.py  # Anthropic Claude implementation
│   │   ├── openai_provider.py     # OpenAI GPT implementation
│   │   ├── google_provider.py     # Google Gemini implementation
│   │   └── mock_provider.py       # Mock provider for testing
│   ├── analyzers/                  # Agent-specific LLM analyzers
│   │   ├── evidence_analyzer.py   # Evidence filtering/summarization
│   │   ├── timeline_analyzer.py   # Timeline enhancement
│   │   ├── learning_analyzer.py   # Pattern analysis
│   │   └── documentation_analyzer.py # Report generation
│   ├── llm_analyzer.py            # Root cause analysis (legacy)
│   └── llm_factory.py             # Factory for creating LLM providers
├── memory/
│   ├── incident_store.py          # Incident storage and pattern detection
│   ├── incidents/                 # Stored incidents (auto-generated)
│   └── historical_incidents/      # Pre-loaded historical incidents (10 samples)
├── tools/
│   ├── base_tool.py               # Base communication tool interface
│   ├── mock_data_source.py        # Simulated data for testing
│   ├── slack_tool.py              # Slack integration (optional)
│   ├── teams_tool.py              # Microsoft Teams integration (optional)
│   └── metrics_simulator.py       # Metrics simulation (Datadog/CloudWatch style)
├── utils/
│   └── logger.py                  # Structured logging with correlation IDs
├── tests/
│   └── test_integration.py        # Integration tests
├── config.py                       # Configuration management
├── main.py                         # Entry point
├── requirements.txt                # Dependencies (optional: anthropic, slack-sdk, httpx)
└── README.md                       # This file
```

## Agent Details

### Base Agent

- Abstract class with async message handling
- Message queue-based inbox and outbox
- Pluggable message handlers
- Lifecycle hooks (on_start, on_stop)
- Heartbeat mechanism (30-second intervals)
- Message router integration

### Orchestrator

- Implements 5-phase state machine (COLLECTING → ANALYZING → LEARNING → DOCUMENTING → COMPLETE)
- Coordinates all other agents
- Manages investigation workflow
- Collects and aggregates results
- **Message Router**: Routes all inter-agent messages
- **Dead Letter Queue**: Handles undeliverable messages
- **Message History**: Tracks all routed messages
- **Agent Health Tracking**: Monitors heartbeats from all agents

### Evidence Collector

- Queries mock data sources
- Collects logs, metrics, alerts, traces
- **Collects Slack communications** (optional, with --collect-slack)
- **Collects Microsoft Teams communications** (optional, with --collect-teams)
- **Generates simulated metrics** (optional, with --simulate-incident)
- **Detects metric anomalies** using statistical analysis (z-score)
- Filters by time range and services
- Structured evidence output

### Timeline Builder

- Chronologically orders events
- Merges data from multiple sources
- Identifies event types and severity
- Creates unified timeline view

### Root Cause Analyzer

- **Dual-mode analysis**: Traditional rule-based or LLM-enhanced (with --use-llm)
- **LLM mode features**:
  - Generates 3-5 hypotheses with confidence scores
  - Performs Five Whys analysis on top hypothesis
  - Identifies cascade effects and triggering events
  - Scores hypotheses using multi-factor evaluation
  - Detects unusual patterns and correlations
- Analyzes timeline patterns
- Identifies root causes and contributing factors
- Determines failure patterns (cascade, degradation, single-point)
- Calculates confidence levels

### Learning Agent

- **Searches historical incidents** for similar past issues (Jaccard similarity)
- **Detects recurring patterns**:
  - Recurring root causes (same issue 3+ times)
  - Time-based patterns (specific days/hours)
  - Deployment correlations (issues after specific deployments)
  - Team patterns (multiple incidents from same team)
- **Generates preventive measures** ranked by priority:
  - High priority for recurring patterns
  - Based on historical solutions from similar incidents
  - Tailored to current incident failure pattern
- **Stores incidents** for future learning
- **Provides pattern statistics** across all stored incidents

### Documentation Generator

- Generates comprehensive JSON reports
- Includes learning insights (similar incidents, patterns, preventive measures)
- Creates recommendations (including pattern-based recommendations)
- Generates action items
- Saves reports to disk

## A2A (Agent-to-Agent) Protocol

The A2A protocol provides comprehensive inter-agent communication with built-in observability.

### Message Categories

Messages are classified into four categories:

1. **REQUEST**: Requesting action or data (`TASK_ASSIGNED`, `DATA_REQUEST`, `STATUS_REQUEST`)
2. **RESPONSE**: Responding to requests (`TASK_COMPLETED`, `EVIDENCE_COLLECTED`, `STATUS_RESPONSE`)
3. **ERROR**: Error notifications (`TASK_FAILED`, `ERROR`, `DEAD_LETTER`)
4. **STATUS**: Status updates (`HEARTBEAT`, `PHASE_TRANSITION`)

### Message Types

**Control Messages**

- `START`, `STOP`: Agent lifecycle
- `STATUS_REQUEST`, `STATUS_RESPONSE`: Health checks
- `HEARTBEAT`: Periodic health updates (every 30s)

**Task Messages**

- `TASK_ASSIGNED`: Work assignment
- `TASK_STARTED`, `TASK_COMPLETED`, `TASK_FAILED`: Status updates

**Result Messages**

- `EVIDENCE_COLLECTED`: Evidence gathering complete
- `TIMELINE_BUILT`: Timeline reconstruction complete
- `ROOT_CAUSE_IDENTIFIED`: Analysis complete
- `DOCUMENTATION_GENERATED`: Report ready

**Orchestration Messages**

- `PHASE_TRANSITION`: State machine transition
- `INVESTIGATION_COMPLETE`: Workflow finished

**Error Messages**

- `ERROR`: General error notification
- `DEAD_LETTER`: Undeliverable message

### Message Structure

Each message contains:

- `msg_id`: Unique identifier (UUID)
- `msg_type`: Type of message
- `sender`: Agent name sending the message
- `receiver`: Agent name receiving the message
- `payload`: Message data (dict)
- `timestamp`: ISO 8601 timestamp
- `correlation_id`: For request/response tracking
- `reply_to`: Original message ID (for responses)

### Orchestrator Features

**Message Router**

- Routes all messages to correct agent inbox
- Maintains routing table for all agents
- Tracks all routed messages

**Dead Letter Queue**

- Captures undeliverable messages
- Stores last 100 failed messages
- Includes failure reason for debugging

**Message History**

- Tracks all routed messages
- Stores last 1000 messages
- Provides complete observability

**Agent Health Monitoring**

- Receives heartbeats from all agents
- Tracks tasks processed, messages sent/received
- Monitors agent uptime

See [A2A_PROTOCOL.md](A2A_PROTOCOL.md) for complete protocol documentation.

## Running Tests

```bash
python3 tests/test_integration.py
```

Tests verify:

- **A2A Message Protocol**: Message creation, categorization, serialization
- **Orchestrator A2A Features**: Message routing, dead letter queue, message history
- **Complete Investigation Workflow**: End-to-end investigation with all agents
- **Agent Coordination**: Proper message passing and phase transitions
- **Report Generation**: Complete report structure and content

## Output

The system generates a JSON report containing:

```json
{
  "report_metadata": {
    "report_id": "RPT-INC-001",
    "generated_at": "2025-01-15T15:30:00Z",
    "correlation_id": "uuid"
  },
  "incident_summary": { ... },
  "evidence_summary": { ... },
  "timeline": {
    "total_events": 42,
    "events": [ ... ]
  },
  "root_cause_analysis": {
    "root_causes": [ ... ],
    "contributing_factors": [ ... ],
    "affected_components": [ ... ],
    "failure_pattern": "cascade|degradation|single_point"
  },
  "recommendations": [ ... ],
  "action_items": [ ... ]
}
```

## Example Run

```bash
$ python main.py --incident-file examples/sample_incident_database.json

================================================================================
Post-Incident Intelligence System
================================================================================
Correlation ID: 550e8400-e29b-41d4-a716-446655440000
Incident ID: INC-2025-001-DATABASE
Title: Database Connection Pool Exhaustion
================================================================================

Investigation in progress...

Investigation complete!
Shutting down agents...

================================================================================
Investigation Summary
================================================================================
Report ID: RPT-INC-2025-001-DATABASE
Incident: INC-2025-001-DATABASE
Severity: high

Evidence Collected:
  - Logs: 10
  - Metrics: 18
  - Alerts: 3
  - Traces: 4

Timeline Events: 35

Root Causes Identified: 1
Failure Pattern: performance_degradation

Recommendations: 2
  1. Set up proactive monitoring and alerting for performance metrics
  2. Implement auto-scaling policies

Action Items: 2

================================================================================
Full report saved to: incident_report_INC-2025-001-DATABASE.json
================================================================================
```

## Extending the System

### Add a New Agent

1. Inherit from `BaseAgent`
2. Implement `process_task()` method
3. Register message handlers
4. Add to orchestrator workflow

### Add New Data Sources

Replace `MockDataSource` with real integrations:

- Elasticsearch for logs
- Prometheus for metrics
- PagerDuty for alerts
- Jaeger for traces

### Customize Analysis

Modify `RootCauseAnalyzerAgent` to implement:

- Machine learning-based anomaly detection
- Pattern recognition algorithms
- Custom heuristics for your domain

## Requirements

- Python >= 3.7
- No external dependencies for core functionality!

Uses only Python standard library:

- `asyncio` - Concurrent execution
- `dataclasses` - Structured data
- `typing` - Type hints
- `enum` - Enumerations
- `json` - Serialization
- `datetime` - Timestamps
- `uuid` - Correlation IDs
- `logging` - Structured logging
- `argparse` - CLI parsing

**Optional Dependencies:**

All optional - system falls back to mock data/responses if not installed:

| Dependency                   | Purpose                       | Install Command                   |
| ---------------------------- | ----------------------------- | --------------------------------- |
| `anthropic>=0.18.0`          | Anthropic Claude LLM provider | `pip install anthropic`           |
| `openai>=1.0.0`              | OpenAI GPT LLM provider       | `pip install openai`              |
| `google-generativeai>=0.3.0` | Google Gemini LLM provider    | `pip install google-generativeai` |
| `slack-sdk>=3.19.0`          | Slack integration             | `pip install slack-sdk`           |
| `httpx>=0.24.0`              | Microsoft Teams integration   | `pip install httpx`               |

**Install All Optional Dependencies:**

```bash
pip install -r requirements.txt
```

## License

This is example code for demonstration purposes.

## Contributing

This is a demonstration system. For production use:

- Add authentication/authorization
- Implement real data source integrations
- Add data validation and error handling
- Implement distributed tracing
- Add metrics and monitoring
- Implement agent health checks
- Add configuration validation
- Implement graceful degradation
