# FastAPI Backend for Real-Time Incident Investigation Dashboard

This FastAPI backend provides a REST API and WebSocket support for real-time monitoring of incident investigations.

## Features

- **REST API** for investigation management
- **WebSocket** for real-time updates
- **Connection Management** for multiple dashboard clients
- **State Persistence** for investigations and agents
- **Static File Serving** for dashboard frontend

## Installation

Install required dependencies:

```bash
pip install fastapi uvicorn websockets psutil
```

Or install all dependencies:

```bash
pip install -r requirements.txt
```

## Running the Server

### Option 1: Using the run script

```bash
python api/run_server.py
```

### Option 2: Using uvicorn directly

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

The server will start on `http://localhost:8000`

## API Endpoints

### REST Endpoints

#### POST `/api/investigate`
Start a new investigation.

**Request Body:**
```json
{
  "incident_data": {
    "incident_id": "INC-001",
    "title": "Database Connection Issue",
    "severity": "high",
    "start_time": "2024-01-01T10:00:00Z",
    "end_time": "2024-01-01T12:00:00Z",
    "affected_services": ["database"]
  },
  "collect_slack": false,
  "simulate_incident": null,
  "duration": null,
  "use_llm": false,
  "use_ollama": false,
  "prefer_offline": false,
  "model": null
}
```

**Response:**
```json
{
  "investigation_id": "INV-abc123",
  "status": "running",
  "correlation_id": "uuid-here"
}
```

#### GET `/api/status/{investigation_id}`
Get investigation status.

**Response:**
```json
{
  "investigation_id": "INV-abc123",
  "status": "running",
  "incident_id": "INC-001",
  "created_at": "2024-01-01T10:00:00",
  "started_at": "2024-01-01T10:00:01",
  "completed_at": null,
  "error": null,
  "correlation_id": "uuid-here"
}
```

#### GET `/api/agents`
Get status of all agents.

**Response:**
```json
[
  {
    "agent_name": "EvidenceCollector",
    "status": "running",
    "queue_size": 0,
    "processed_count": 1,
    "avg_time": 1.23,
    "errors": 0
  }
]
```

#### POST `/api/pause/{investigation_id}`
Pause an investigation.

**Response:**
```json
{
  "status": "paused",
  "investigation_id": "INV-abc123"
}
```

#### POST `/api/resume/{investigation_id}`
Resume a paused investigation.

**Response:**
```json
{
  "status": "resumed",
  "investigation_id": "INV-abc123"
}
```

#### GET `/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "connections": 2,
  "investigations": 1
}
```

### WebSocket Endpoint

#### `/ws`
WebSocket endpoint for real-time updates.

**Connection:**
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');
```

**Message Types:**

1. **agent_status** - Agent status updates
```json
{
  "type": "agent_status",
  "timestamp": 1234567890.123,
  "data": {
    "agent_name": "EvidenceCollector",
    "status": "running",
    "queue_size": 0,
    "processed_count": 1,
    "avg_time": 1.23,
    "errors": 0
  }
}
```

2. **phase_change** - Investigation phase changes
```json
{
  "type": "phase_change",
  "timestamp": 1234567890.123,
  "data": {
    "phase": "COLLECTING",
    "progress_percentage": 45.5,
    "estimated_time": 2.3,
    "duration": 1.2
  }
}
```

3. **metrics_update** - System metrics
```json
{
  "type": "metrics_update",
  "timestamp": 1234567890.123,
  "data": {
    "cpu": 0.0,
    "memory": 125.5,
    "api_calls": 5,
    "cost": 0.0012
  }
}
```

4. **timeline_event** - Timeline events
```json
{
  "type": "timeline_event",
  "timestamp": 1234567890.123,
  "data": {
    "timestamp": 1234567890.123,
    "event": "evidence_collected",
    "severity": "info",
    "source": "EvidenceCollector"
  }
}
```

5. **connection** - Connection confirmation
```json
{
  "type": "connection",
  "status": "connected",
  "client_id": "client-1234567890.123",
  "timestamp": 1234567890.123
}
```

6. **ping** - Keepalive ping
```json
{
  "type": "ping",
  "timestamp": 1234567890.123
}
```

## Dashboard

The dashboard is served at `/` and provides a real-time view of:

- Investigation phase and progress
- Agent status and metrics
- System metrics (memory, API calls, cost)
- Timeline events
- Log messages

Open `http://localhost:8000` in your browser to access the dashboard.

## Architecture

### Components

1. **ConnectionManager** (`api/connection_manager.py`)
   - Manages WebSocket connections
   - Broadcasts messages to all connected clients
   - Handles connection lifecycle

2. **StateManager** (`api/state_manager.py`)
   - Manages investigation state
   - Tracks agent states
   - Provides state persistence (in-memory, can be extended to Redis)

3. **InvestigationService** (`api/investigation_service.py`)
   - Orchestrates investigation lifecycle
   - Integrates with existing agent system
   - Monitors investigations and broadcasts updates

4. **FastAPI App** (`api/main.py`)
   - REST API endpoints
   - WebSocket endpoint
   - Static file serving
   - CORS configuration

### Integration with Agents

The backend integrates with the existing agent system:

- Creates and manages agent instances
- Uses `SystemTracer` for observability
- Broadcasts updates from tracer snapshots
- Monitors investigation progress

## Error Handling

- All endpoints include comprehensive error handling
- WebSocket connections are gracefully handled
- Failed investigations are marked with error status
- Dead connections are automatically cleaned up

## CORS Configuration

CORS is configured to allow all origins by default. In production, specify allowed origins:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Development

Enable auto-reload for development:

```bash
uvicorn api.main:app --reload
```

## Production Deployment

For production, use a production ASGI server like Gunicorn with Uvicorn workers:

```bash
gunicorn api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

Or use Uvicorn with production settings:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

