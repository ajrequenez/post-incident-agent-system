"""WebSocket connection manager for real-time dashboard updates."""

import json
import asyncio
from typing import Dict, Set, List
from fastapi import WebSocket, WebSocketDisconnect
import logging

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and broadcasts messages to all connected clients."""

    def __init__(self):
        """Initialize connection manager."""
        self.active_connections: Set[WebSocket] = set()
        self.connection_metadata: Dict[WebSocket, Dict] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, client_id: str = None):
        """Accept a new WebSocket connection.

        Args:
            websocket: WebSocket connection
            client_id: Optional client identifier
        """
        await websocket.accept()
        async with self._lock:
            self.active_connections.add(websocket)
            self.connection_metadata[websocket] = {
                'client_id': client_id,
                'connected_at': asyncio.get_event_loop().time()
            }
        logger.info(f"WebSocket client connected (total: {len(self.active_connections)})")

    async def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection.

        Args:
            websocket: WebSocket connection to remove
        """
        async with self._lock:
            self.active_connections.discard(websocket)
            self.connection_metadata.pop(websocket, None)
        logger.info(f"WebSocket client disconnected (total: {len(self.active_connections)})")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific WebSocket connection.

        Args:
            message: Message dictionary to send
            websocket: Target WebSocket connection
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            await self.disconnect(websocket)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected WebSocket clients.

        Args:
            message: Message dictionary to broadcast
        """
        if not self.active_connections:
            return

        disconnected = []
        async with self._lock:
            connections = list(self.active_connections)

        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Error broadcasting to client: {e}")
                disconnected.append(connection)

        # Clean up disconnected clients
        for connection in disconnected:
            await self.disconnect(connection)

    async def broadcast_to_type(self, message: dict, message_type: str):
        """Broadcast a typed message to all connected clients.

        Args:
            message: Message dictionary to broadcast
            message_type: Type of message (agent_status, phase_change, etc.)
        """
        formatted_message = {
            'type': message_type,
            'timestamp': asyncio.get_event_loop().time(),
            'data': message
        }
        await self.broadcast(formatted_message)

    def get_connection_count(self) -> int:
        """Get the number of active connections.

        Returns:
            Number of active WebSocket connections
        """
        return len(self.active_connections)

    def get_connections_info(self) -> List[Dict]:
        """Get information about all active connections.

        Returns:
            List of connection metadata dictionaries
        """
        return [
            {
                'client_id': meta.get('client_id'),
                'connected_at': meta.get('connected_at')
            }
            for meta in self.connection_metadata.values()
        ]

