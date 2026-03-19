"""Service layer for seat locking with concurrency control."""

from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException, status

from app.core.config import Settings
from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.services.redis_service import RedisService
from app.services.websocket_manager import ConnectionManager
from app.schemas.seat import (
    LockSeatsResponse,
    LockedSeatInfo,
    UnlockSeatsResponse,
)


class SeatLockService:
    """Service for locking and unlocking seats with concurrency control."""

    def __init__(
        self,
        repository: Repository,
        settings: Settings,
        redis_service: RedisService | None = None,
        websocket_manager: ConnectionManager | None = None,
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.redis_service = redis_service
        self.websocket_manager = websocket_manager

    async def lock_seats(
        self,
        *,
        show_id: str,
        seat_ids: list[str],
        user_id: str,
    ) -> LockSeatsResponse:
        """
        Lock seats for a user.
        
        Process:
        1. Check rate limit (Redis)
        2. Begin database transaction
        3. SELECT FOR UPDATE on seat_shows
        4. Validate all seats are AVAILABLE
        5. Update status to LOCKED with expiry
        6. Commit transaction
        7. Create audit log entries
        8. Broadcast WebSocket updates
        
        Concurrency:
        - Uses SELECT FOR UPDATE (row-level locking)
        - Other transactions wait or timeout
        - Prevents race conditions
        
        Rate Limiting:
        - Max 10 lock requests per user per minute
        - Tracked in Redis with 60s TTL
        
        Requirements: 3.1-3.6, 6.1-6.6, 16.1-16.4
        """
        # Check rate limit
        self._check_rate_limit(user_id=user_id)
        
        # Calculate lock expiry time
        lock_duration_seconds = getattr(
            self.settings, 
            'seat_lock_ttl_seconds', 
            300
        )
        lock_expires_at = utc_now() + timedelta(seconds=lock_duration_seconds)
        
        # Lock seats atomically with SELECT FOR UPDATE
        try:
            locked_seat_shows = self.repository.lock_seats_atomic(
                show_id=show_id,
                seat_ids=seat_ids,
                user_id=user_id,
                lock_expires_at=lock_expires_at,
            )
        except ValueError as e:
            # Seat not available or other validation error
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e)
            )
        except Exception as e:
            # Database error or transaction failure
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to lock seats: {str(e)}"
            )
        
        # Create audit log entries
        for ss in locked_seat_shows:
            self.repository.create_audit_log(
                seat_show_id=ss.id,
                user_id=user_id,
                action="LOCK",
                previous_status="AVAILABLE",
                new_status="LOCKED",
                metadata={
                    "seat_identifier": ss.seat_identifier,
                    "lock_duration_seconds": lock_duration_seconds,
                }
            )
        
        # Broadcast WebSocket updates
        if self.websocket_manager:
            for ss in locked_seat_shows:
                await self.websocket_manager.broadcast_seat_update(
                    show_id=show_id,
                    seat_id=ss.seat_id,
                    status="LOCKED",
                    seat_identifier=ss.seat_identifier,
                )
        
        # Build response
        locked_seats = [
            LockedSeatInfo(
                seat_show_id=ss.id,
                seat_identifier=ss.seat_identifier,
                lock_expires_at=lock_expires_at,
            )
            for ss in locked_seat_shows
        ]
        
        return LockSeatsResponse(
            locked_seats=locked_seats,
            lock_duration_seconds=lock_duration_seconds,
        )

    async def unlock_seats(
        self,
        *,
        show_id: str,
        seat_ids: list[str],
        user_id: str,
    ) -> UnlockSeatsResponse:
        """
        Unlock seats locked by user.
        
        Process:
        1. Begin transaction
        2. SELECT FOR UPDATE on seat_shows
        3. Validate seats are locked by user
        4. Update status to AVAILABLE
        5. Clear locked_by and lock_expires_at
        6. Commit transaction
        7. Create audit log entries
        8. Broadcast WebSocket updates
        
        Requirements: 3.1-3.6
        """
        # Unlock seats atomically
        try:
            unlocked_seat_shows = self.repository.unlock_seats_atomic(
                show_id=show_id,
                seat_ids=seat_ids,
                user_id=user_id,
            )
        except ValueError as e:
            # Seat not locked by user or other validation error
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        except Exception as e:
            # Database error or transaction failure
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to unlock seats: {str(e)}"
            )
        
        # Create audit log entries
        for ss in unlocked_seat_shows:
            self.repository.create_audit_log(
                seat_show_id=ss.id,
                user_id=user_id,
                action="UNLOCK",
                previous_status="LOCKED",
                new_status="AVAILABLE",
                metadata={
                    "seat_identifier": ss.seat_identifier,
                }
            )
        
        # Broadcast WebSocket updates
        if self.websocket_manager:
            for ss in unlocked_seat_shows:
                await self.websocket_manager.broadcast_seat_update(
                    show_id=show_id,
                    seat_id=ss.seat_id,
                    status="AVAILABLE",
                    seat_identifier=ss.seat_identifier,
                )
        
        # Build response
        unlocked_seat_identifiers = [ss.seat_identifier for ss in unlocked_seat_shows]
        
        return UnlockSeatsResponse(
            unlocked_seats=unlocked_seat_identifiers,
            message="Seats unlocked successfully",
        )

    def _check_rate_limit(self, *, user_id: str) -> None:
        """
        Check if user has exceeded rate limit.
        
        Requirements: 16.1-16.4
        """
        if not self.redis_service:
            return
        
        # Check rate limit: max 10 requests per minute
        allowed = self.redis_service.check_rate_limit(
            user_id=user_id,
            action="lock_seats",
            max_requests=10,
            window_seconds=60,
        )
        
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please wait before trying again."
            )
