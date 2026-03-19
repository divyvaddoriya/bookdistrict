"""
WebSocket Manager for real-time seat updates.
Task 5: WebSocket Manager Implementation
Requirements: 10.1-10.5, 22.1-22.6
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionMetadata:
    """Metadata for a WebSocket connection."""
    
    def __init__(self, websocket: WebSocket, user_id: str | None = None):
        self.websocket = websocket
        self.user_id = user_id
        self.connected_at = datetime.utcnow()
        self.last_ping = datetime.utcnow()


class ConnectionManager:
    """
    Manages WebSocket connections grouped by show_id.
    
    Features:
    - Connection management with JWT validation
    - Message broadcasting to show groups
    - Heartbeat mechanism for stale connection detection
    - Automatic cleanup of disconnected clients
    
    Requirements: 10.1-10.5, 22.1-22.6
    """
    
    def __init__(self):
        # Store active connections per show: {show_id: [ConnectionMetadata, ...]}
        self.active_connections: dict[str, list[ConnectionMetadata]] = {}
        self._heartbeat_task: asyncio.Task | None = None
        self._running = False

    async def connect(self, show_id: str, websocket: WebSocket, user_id: str | None = None):
        """
        Connect a WebSocket client to a show group.
        
        Requirements: 10.1-10.5, 22.1-22.6
        
        Args:
            show_id: The show to subscribe to
            websocket: The WebSocket connection
            user_id: Optional authenticated user ID
        """
        await websocket.accept()
        
        metadata = ConnectionMetadata(websocket, user_id)
        
        if show_id not in self.active_connections:
            self.active_connections[show_id] = []
        
        self.active_connections[show_id].append(metadata)
        
        logger.info(f"Client connected to show {show_id}. Total connections: {len(self.active_connections[show_id])}")

    def disconnect(self, show_id: str, websocket: WebSocket):
        """
        Disconnect a WebSocket client from a show group.
        
        Requirements: 10.1-10.5, 22.1-22.6
        """
        if show_id not in self.active_connections:
            return
        
        # Find and remove the connection
        self.active_connections[show_id] = [
            conn for conn in self.active_connections[show_id]
            if conn.websocket != websocket
        ]
        
        # Clean up empty show groups
        if not self.active_connections[show_id]:
            del self.active_connections[show_id]
            logger.info(f"No more connections for show {show_id}, cleaned up group")
        else:
            logger.info(f"Client disconnected from show {show_id}. Remaining: {len(self.active_connections[show_id])}")

    async def broadcast_seat_update(self, show_id: str, seat_id: str, status: str, seat_identifier: str | None = None):
        """
        Broadcast a single seat status update to all clients viewing the show.
        
        Requirements: 10.1-10.5
        
        Args:
            show_id: The show ID
            seat_id: The seat ID that changed
            status: New status (AVAILABLE, LOCKED, BOOKED)
            seat_identifier: Human-readable seat identifier (e.g., "A1")
        """
        message = {
            "type": "seat_update",
            "show_id": show_id,
            "seat_id": seat_id,
            "status": status,
            "seat_identifier": seat_identifier,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        await self._broadcast_to_show(show_id, message)

    async def broadcast_bulk_update(self, show_id: str, seat_updates: list[dict[str, Any]]):
        """
        Broadcast multiple seat updates at once (e.g., for lock expiry).
        
        Requirements: 10.1-10.5
        
        Args:
            show_id: The show ID
            seat_updates: List of seat update dicts with seat_id, status, seat_identifier
        """
        message = {
            "type": "bulk_update",
            "show_id": show_id,
            "updates": seat_updates,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        await self._broadcast_to_show(show_id, message)

    async def _broadcast_to_show(self, show_id: str, message: dict):
        """
        Internal method to broadcast a message to all clients in a show group.
        
        Handles disconnected clients gracefully.
        """
        if show_id not in self.active_connections:
            return
        
        disconnected = []
        
        for conn_metadata in self.active_connections[show_id]:
            try:
                await conn_metadata.websocket.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send message to client: {e}")
                disconnected.append(conn_metadata.websocket)
        
        # Clean up disconnected clients
        for websocket in disconnected:
            self.disconnect(show_id, websocket)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """
        Send a message to a specific client.
        
        Args:
            message: The message to send
            websocket: The target WebSocket connection
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.warning(f"Failed to send personal message: {e}")

    def start_heartbeat(self):
        """
        Start the heartbeat mechanism for detecting stale connections.
        
        Requirements: 22.5-22.6
        """
        if self._heartbeat_task is None or self._heartbeat_task.done():
            self._running = True
            self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            logger.info("Heartbeat mechanism started")

    def stop_heartbeat(self):
        """
        Stop the heartbeat mechanism.
        
        Requirements: 22.5-22.6
        """
        self._running = False
        if self._heartbeat_task and not self._heartbeat_task.done():
            self._heartbeat_task.cancel()
            logger.info("Heartbeat mechanism stopped")

    async def _heartbeat_loop(self):
        """
        Periodically ping all connections and detect stale ones.
        
        Runs every 30 seconds, closes connections that haven't responded in 60 seconds.
        
        Requirements: 22.5-22.6
        """
        while self._running:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                now = datetime.utcnow()
                stale_threshold = 60  # seconds
                
                for show_id in list(self.active_connections.keys()):
                    stale_connections = []
                    
                    for conn_metadata in self.active_connections[show_id]:
                        # Check if connection is stale
                        time_since_ping = (now - conn_metadata.last_ping).total_seconds()
                        
                        if time_since_ping > stale_threshold:
                            logger.info(f"Closing stale connection for show {show_id}")
                            stale_connections.append(conn_metadata.websocket)
                            try:
                                await conn_metadata.websocket.close()
                            except Exception:
                                pass
                        else:
                            # Send ping
                            try:
                                await conn_metadata.websocket.send_json({"type": "ping"})
                            except Exception:
                                stale_connections.append(conn_metadata.websocket)
                    
                    # Clean up stale connections
                    for websocket in stale_connections:
                        self.disconnect(show_id, websocket)
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat loop: {e}")

    def update_last_ping(self, show_id: str, websocket: WebSocket):
        """
        Update the last ping timestamp for a connection.
        
        Called when receiving a pong from the client.
        
        Requirements: 22.5-22.6
        """
        if show_id not in self.active_connections:
            return
        
        for conn_metadata in self.active_connections[show_id]:
            if conn_metadata.websocket == websocket:
                conn_metadata.last_ping = datetime.utcnow()
                break
