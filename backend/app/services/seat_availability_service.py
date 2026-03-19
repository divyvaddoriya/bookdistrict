"""Service layer for seat availability queries."""

from __future__ import annotations

from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.seat import (
    ShowSeatsResponse,
    SeatWithStatusResponse,
    AvailabilitySummary,
    MyLockedSeatsResponse,
    LockedSeatResponse,
)


class SeatAvailabilityService:
    """Service for querying seat availability and status."""

    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def get_show_seats(
        self,
        *,
        show_id: str,
        user_id: str | None = None,
    ) -> ShowSeatsResponse:
        """
        Get all seats for a show with availability status.
        
        Returns:
        - Seat details (row, column, type)
        - Current status (AVAILABLE, LOCKED, BOOKED)
        - Pricing information
        - locked_by_current_user flag
        
        Requirements: 9.1-9.5
        """
        # Get all seat_shows with details (joins seats and pricing)
        seat_shows = self.repository.get_show_seat_shows(show_id=show_id)

        # Backfill seat_shows for older shows that were created before
        # seat_show initialization was enforced at show creation time.
        if not seat_shows:
            show = self.repository.get_show_by_id(show_id)
            if show:
                screen_seats = self.repository.get_screen_seats(screen_id=show.screen_id)
                if screen_seats:
                    self.repository.initialize_seat_shows(
                        show_id=show_id,
                        screen_id=show.screen_id,
                    )
                    seat_shows = self.repository.get_show_seat_shows(show_id=show_id)
        
        # Get screen_id from first seat (all seats belong to same screen)
        if seat_shows:
            screen_id = seat_shows[0].screen_id
        else:
            show = self.repository.get_show_by_id(show_id)
            screen_id = show.screen_id if show else ""
        
        # Build response with seat status
        seat_responses = []
        for ss in seat_shows:
            locked_by_current_user = False
            if user_id and ss.locked_by == user_id:
                locked_by_current_user = True
            
            seat_responses.append(
                SeatWithStatusResponse(
                    id=ss.id,  # seat_show_id
                    seat_id=ss.seat_id,
                    row_label=ss.row_label,
                    column_number=ss.column_number,
                    seat_type=ss.seat_type,
                    seat_identifier=ss.seat_identifier,
                    status=ss.status,
                    price_cents=ss.price_cents,
                    locked_by_current_user=locked_by_current_user,
                )
            )
        
        # Get availability summary
        summary = self.get_availability_summary(show_id=show_id)
        
        return ShowSeatsResponse(
            show_id=show_id,
            screen_id=screen_id,
            seats=seat_responses,
            summary=summary,
        )

    def get_availability_summary(
        self,
        *,
        show_id: str,
    ) -> AvailabilitySummary:
        """
        Get aggregated availability statistics.
        
        Requirements: 9.1-9.5
        """
        summary = self.repository.get_availability_summary(show_id=show_id)
        
        return AvailabilitySummary(
            total_seats=summary["total_seats"],
            available=summary["available"],
            locked=summary["locked"],
            booked=summary["booked"],
        )

    def get_user_locked_seats(
        self,
        *,
        show_id: str,
        user_id: str,
    ) -> MyLockedSeatsResponse:
        """
        Get seats currently locked by user.
        
        Requirements: 9.1-9.5
        """
        # Get all seat_shows for the show
        seat_shows = self.repository.get_show_seat_shows(show_id=show_id)
        
        # Filter for seats locked by this user
        now = utc_now()
        locked_seats = []
        
        for ss in seat_shows:
            if ss.status.value == "LOCKED" and ss.locked_by == user_id and ss.lock_expires_at:
                seconds_remaining = int((ss.lock_expires_at - now).total_seconds())
                if seconds_remaining > 0:  # Only include non-expired locks
                    locked_seats.append(
                        LockedSeatResponse(
                            seat_show_id=ss.id,
                            seat_identifier=ss.seat_identifier,
                            lock_expires_at=ss.lock_expires_at,
                            seconds_remaining=seconds_remaining,
                        )
                    )
        
        return MyLockedSeatsResponse(locked_seats=locked_seats)
