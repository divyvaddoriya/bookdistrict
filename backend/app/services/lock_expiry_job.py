"""
Background job for automatic lock expiry.
Task 6: Background Jobs Implementation
Requirements: 4.1-4.5
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from app.repositories.repository import Repository
from app.services.websocket_manager import ConnectionManager

logger = logging.getLogger(__name__)


class LockExpiryJob:
    """
    Background job that releases expired seat locks.
    
    Runs every 60 seconds and broadcasts updates via WebSocket.
    
    Requirements: 4.1-4.5
    """
    
    def __init__(self, repository: Repository, websocket_manager: ConnectionManager):
        self.repository = repository
        self.websocket_manager = websocket_manager
        self._task: asyncio.Task | None = None
        self._running = False

    def start(self):
        """
        Start the lock expiry job.
        
        Creates an asyncio task that runs the job loop.
        """
        if self._task is None or self._task.done():
            self._running = True
            self._task = asyncio.create_task(self._run_loop())
            logger.info("Lock expiry job started")

    def stop(self):
        """
        Stop the lock expiry job.
        
        Cancels the asyncio task.
        """
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
            logger.info("Lock expiry job stopped")

    async def _run_loop(self):
        """
        Main loop that executes every 60 seconds.
        
        Requirements: 4.1-4.5
        """
        while self._running:
            try:
                await asyncio.sleep(60)  # Run every 60 seconds
                await self._release_expired_locks()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in lock expiry job: {e}", exc_info=True)

    async def _release_expired_locks(self):
        """
        Release expired locks and broadcast updates.
        
        Process:
        1. Call repository.release_expired_locks()
        2. Group released seats by show_id
        3. Broadcast bulk updates via WebSocket
        
        Requirements: 4.1-4.5
        """
        try:
            # Release expired locks using database function
            released_seats = self.repository.release_expired_locks()
            
            if not released_seats:
                return
            
            logger.info(f"Released {len(released_seats)} expired seat locks")
            
            # Group seats by show_id for efficient broadcasting
            seats_by_show: dict[str, list[dict]] = {}
            
            for seat_show in released_seats:
                show_id = seat_show.show_id
                
                if show_id not in seats_by_show:
                    seats_by_show[show_id] = []
                
                seats_by_show[show_id].append({
                    "seat_id": seat_show.seat_id,
                    "seat_show_id": seat_show.id,
                    "status": "AVAILABLE",
                    "seat_identifier": seat_show.seat_identifier,
                })
            
            # Broadcast updates to each show
            for show_id, seat_updates in seats_by_show.items():
                await self.websocket_manager.broadcast_bulk_update(
                    show_id=show_id,
                    seat_updates=seat_updates
                )
                logger.info(f"Broadcasted {len(seat_updates)} seat updates for show {show_id}")
                
        except Exception as e:
            logger.error(f"Failed to release expired locks: {e}", exc_info=True)
