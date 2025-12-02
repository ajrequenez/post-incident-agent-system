"""FastAPI application with WebSocket support for real-time incident investigation dashboard."""

import asyncio
import json
import logging
from typing import Dict, Any, Optional, List
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from api.connection_manager import ConnectionManager
from api.state_manager import StateManager, InvestigationStatus
from api.investigation_service import InvestigationService
from config import Config, DEFAULT_CONFIG

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Incident Investigation API",
    description="Real-time incident investigation dashboard with WebSocket support",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize managers
connection_manager = ConnectionManager()
state_manager = StateManager()
investigation_service = InvestigationService(
    state_manager, connection_manager, DEFAULT_CONFIG
)


# Pydantic models for request/response
class InvestigationRequest(BaseModel):
    """Request model for starting an investigation."""
    incident_data: Dict[str, Any] = Field(..., description="Incident data dictionary")
    collect_slack: bool = Field(False, description="Collect Slack communications")
    simulate_incident: Optional[str] = Field(None, description="Incident pattern to simulate")
    duration: Optional[int] = Field(None, description="Duration override in seconds")
    use_llm: bool = Field(False, description="Use LLM API for analysis")
    use_ollama: bool = Field(False, description="Use Ollama for analysis")
    prefer_offline: bool = Field(False, description="Prefer offline backends")
    model: Optional[str] = Field(None, description="Specific Ollama model")


class InvestigationResponse(BaseModel):
    """Response model for investigation creation."""
    investigation_id: str
    status: str
    correlation_id: Optional[str] = None


class StatusResponse(BaseModel):
    """Response model for investigation status."""
    investigation_id: str
    status: str
    incident_id: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    correlation_id: Optional[str] = None


class AgentStatusResponse(BaseModel):
    """Response model for agent status."""
    agent_name: str
    status: str
    queue_size: int
    processed_count: int
    avg_time: float
    errors: int


# REST Endpoints

@app.get("/")
async def root():
    """Serve dashboard HTML."""
    dashboard_path = Path("static/index.html")
    if dashboard_path.exists():
        return FileResponse(dashboard_path)
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Incident Investigation Dashboard</title>
    </head>
    <body>
        <h1>Incident Investigation Dashboard</h1>
        <p>Dashboard frontend not found. Please create static/index.html</p>
    </body>
    </html>
    """)


@app.post("/api/investigate", response_model=InvestigationResponse)
async def start_investigation(request: InvestigationRequest):
    """Start a new investigation.

    Args:
        request: Investigation request with incident data

    Returns:
        Investigation response with ID and status
    """
    try:
        investigation_id = await investigation_service.start_investigation(
            incident_data=request.incident_data,
            collect_slack=request.collect_slack,
            simulate_incident=request.simulate_incident,
            duration=request.duration,
            use_llm=request.use_llm,
            use_ollama=request.use_ollama,
            prefer_offline=request.prefer_offline,
            model=request.model
        )

        investigation = await state_manager.get_investigation(investigation_id)

        return InvestigationResponse(
            investigation_id=investigation_id,
            status=investigation.status.value,
            correlation_id=investigation.correlation_id
        )
    except Exception as e:
        logger.error(f"Error starting investigation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/stop/{investigation_id}")
async def stop_investigation_agents_endpoint(investigation_id: str):
    """Stop agents for an investigation (for testing/cleanup).

    Args:
        investigation_id: Investigation identifier

    Returns:
        Success status
    """
    try:
        await investigation_service.stop_investigation_agents(investigation_id)
        return {"status": "stopped", "investigation_id": investigation_id}
    except Exception as e:
        logger.error(f"Error stopping agents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/status/{investigation_id}", response_model=StatusResponse)
async def get_investigation_status(investigation_id: str):
    """Get investigation status.

    Args:
        investigation_id: Investigation identifier

    Returns:
        Investigation status information
    """
    investigation = await state_manager.get_investigation(investigation_id)
    if not investigation:
        raise HTTPException(status_code=404, detail="Investigation not found")

    inv_dict = investigation.to_dict()
    return StatusResponse(**inv_dict)


@app.get("/api/agents", response_model=List[AgentStatusResponse])
async def get_agents_status():
    """Get status of all agents.

    Returns:
        List of agent status information
    """
    agent_states = await state_manager.get_agent_states()
    
    # If no agent states, return empty list
    if not agent_states:
        return []

    agents = []
    for agent_name, state in agent_states.items():
        agents.append(AgentStatusResponse(
            agent_name=agent_name,
            status=state.get('status', 'unknown'),
            queue_size=state.get('queue_size', 0),
            processed_count=state.get('processed_count', 0),
            avg_time=state.get('avg_time', 0.0),
            errors=state.get('errors', 0)
        ))

    return agents


@app.post("/api/pause/{investigation_id}")
async def pause_investigation(investigation_id: str):
    """Pause an investigation.

    Args:
        investigation_id: Investigation identifier

    Returns:
        Success status
    """
    success = await investigation_service.pause_investigation(investigation_id)
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Investigation not found or cannot be paused"
        )
    return {"status": "paused", "investigation_id": investigation_id}


@app.post("/api/resume/{investigation_id}")
async def resume_investigation(investigation_id: str):
    """Resume a paused investigation.

    Args:
        investigation_id: Investigation identifier

    Returns:
        Success status
    """
    success = await investigation_service.resume_investigation(investigation_id)
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Investigation not found or cannot be resumed"
        )
    return {"status": "resumed", "investigation_id": investigation_id}


# WebSocket Endpoint

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time dashboard updates.

    Args:
        websocket: WebSocket connection
    """
    client_id = f"client-{asyncio.get_event_loop().time()}"
    await connection_manager.connect(websocket, client_id)

    try:
        # Send initial connection confirmation
        await connection_manager.send_personal_message(
            {
                'type': 'connection',
                'status': 'connected',
                'client_id': client_id,
                'timestamp': asyncio.get_event_loop().time()
            },
            websocket
        )

        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages from client (with timeout for keepalive)
                try:
                    message = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                    logger.debug(f"Received message from {client_id}: {message}")
                    # Handle client messages here if needed
                except asyncio.TimeoutError:
                    # Send keepalive ping
                    try:
                        await websocket.send_json({
                            'type': 'ping',
                            'timestamp': asyncio.get_event_loop().time()
                        })
                    except:
                        break

            except WebSocketDisconnect:
                break

    except WebSocketDisconnect:
        logger.info(f"WebSocket client {client_id} disconnected")
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {e}", exc_info=True)
    finally:
        await connection_manager.disconnect(websocket)


# Health check endpoint

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "connections": connection_manager.get_connection_count(),
        "investigations": len(await state_manager.list_investigations())
    }


# Serve static files if static directory exists
static_dir = Path("static")
if static_dir.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")


# Serve generated reports
@app.get("/api/reports/{incident_id}.json")
async def get_report_json(incident_id: str):
    """Get JSON report for an incident.

    Args:
        incident_id: Incident identifier

    Returns:
        JSON report
    """
    # Check in current directory and output_dir
    output_dir = DEFAULT_CONFIG.output_dir
    report_path = Path(output_dir) / f"incident_report_{incident_id}.json"
    
    if not report_path.exists():
        # Fallback to current directory
        report_path = Path(f"incident_report_{incident_id}.json")
        if not report_path.exists():
            raise HTTPException(status_code=404, detail="Report not found")
    
    try:
        with open(report_path, 'r') as f:
            report_data = json.load(f)
        return report_data
    except Exception as e:
        logger.error(f"Error reading report: {e}")
        raise HTTPException(status_code=500, detail="Error reading report")


@app.get("/api/reports/{incident_id}.html")
async def get_report_html(incident_id: str):
    """Get HTML report for an incident.

    Args:
        incident_id: Incident identifier

    Returns:
        HTML report
    """
    # Check in current directory and output_dir
    output_dir = DEFAULT_CONFIG.output_dir
    report_path = Path(output_dir) / f"incident_report_{incident_id}.html"
    
    if not report_path.exists():
        # Fallback to current directory
        report_path = Path(f"incident_report_{incident_id}.html")
        if not report_path.exists():
            raise HTTPException(status_code=404, detail="Report not found")
    
    try:
        with open(report_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        return HTMLResponse(
            content=html_content,
            media_type="text/html",
            headers={"Content-Disposition": f'inline; filename="incident_report_{incident_id}.html"'}
        )
    except Exception as e:
        logger.error(f"Error reading HTML report: {e}")
        raise HTTPException(status_code=500, detail="Error reading HTML report")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

