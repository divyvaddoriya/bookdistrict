"""Service layer for seat configuration management."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import HTTPException, status

from app.core.enums import ApprovalStatus, Role, SeatType
from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.seat import (
    GenerateSeatsRequest,
    GenerateSeatsResponse,
    ScreenSeatsResponse,
    SeatResponse,
    UpdateSeatTypeRequest,
    SetScreenPricingRequest,
    SetScreenPricingResponse,
)


class SeatService:
    """Service for managing seat configuration and pricing."""

    def __init__(self, repository: Repository) -> None:
        self.repository = repository

    def generate_seats(
        self,
        *,
        user: User,
        screen_id: str,
        payload: GenerateSeatsRequest,
    ) -> GenerateSeatsResponse:
        """
        Generate seat layout for a screen.
        
        Validates:
        - User is approved multiplex owner
        - User owns the screen
        - No seats already exist for screen
        - row_labels are valid (validated by schema)
        - column_count is valid (validated by schema)
        
        Creates seats in a single transaction.
        
        Requirements: 7.1-7.6, 27.1-27.5
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        
        # Validate screen exists and user owns it
        screen = self.repository.get_screen_by_id(screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )
        
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )
        
        # Check if seats already exist
        existing_seats = self.repository.get_screen_seats(screen_id=screen_id)
        print(f"DEBUG: Found {len(existing_seats)} existing seats for screen {screen_id}")
        if existing_seats:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Seats already configured for this screen ({len(existing_seats)} seats found)"
            )
        
        # Generate seat data
        seats_to_create = []
        for row_label in payload.row_labels:
            for column_number in range(1, payload.column_count + 1):
                seats_to_create.append({
                    "row_label": row_label,
                    "column_number": column_number,
                    "seat_type": payload.default_seat_type,
                })
        
        # Create seats in repository
        seats_created = self.repository.create_seats(
            screen_id=screen_id,
            seats=seats_to_create,
        )
        
        return GenerateSeatsResponse(
            screen_id=screen_id,
            seats_created=len(seats_created),
            message="Seat layout generated successfully"
        )

    def get_screen_seats(
        self,
        *,
        user: User,
        screen_id: str,
    ) -> ScreenSeatsResponse:
        """
        Get all seats for a screen, ordered by row and column.
        
        Requirements: 8.1
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        
        # Validate screen exists and user owns it
        screen = self.repository.get_screen_by_id(screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )
        
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )
        
        seats = self.repository.get_screen_seats(screen_id=screen_id)
        
        seat_responses = [
            SeatResponse(
                id=seat.id,
                screen_id=seat.screen_id,
                row_label=seat.row_label,
                column_number=seat.column_number,
                seat_type=seat.seat_type,
                seat_identifier=seat.seat_identifier,
                created_at=seat.created_at,
            )
            for seat in seats
        ]
        
        return ScreenSeatsResponse(
            screen_id=screen_id,
            seats=seat_responses
        )

    def update_seat_type(
        self,
        *,
        user: User,
        seat_id: str,
        payload: UpdateSeatTypeRequest,
    ) -> SeatResponse:
        """
        Update seat type with ownership validation.
        
        Requirements: 8.2-8.3
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)

        seat = self.repository.get_seat_by_id(seat_id=seat_id)
        if not seat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Seat with id {seat_id} not found",
            )

        # Validate ownership before mutating seat data.
        screen = self.repository.get_screen_by_id(seat.screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )
        
        # Update seat type (will raise ValueError if seat not found)
        try:
            updated_seat = self.repository.update_seat_type(
                seat_id=seat_id,
                seat_type=payload.seat_type,
            )
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )
        
        return SeatResponse(
            id=updated_seat.id,
            screen_id=updated_seat.screen_id,
            row_label=updated_seat.row_label,
            column_number=updated_seat.column_number,
            seat_type=updated_seat.seat_type,
            seat_identifier=updated_seat.seat_identifier,
            created_at=updated_seat.created_at,
        )

    def delete_seat(
        self,
        *,
        user: User,
        seat_id: str,
    ) -> None:
        """
        Delete a seat if no future bookings exist.
        
        Validates:
        - User owns the screen
        - No future seat_shows reference this seat
        
        Requirements: 8.4-8.5
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)

        seat = self.repository.get_seat_by_id(seat_id=seat_id)
        if not seat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Seat with id {seat_id} not found",
            )

        # Validate ownership before deletion.
        screen = self.repository.get_screen_by_id(seat.screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )
        
        # Check for future bookings first
        has_future_bookings = self.repository.check_seat_has_future_bookings(
            seat_id=seat_id
        )
        
        if has_future_bookings:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Seat has future bookings"
            )
        
        # Delete seat (will raise ValueError if seat not found)
        try:
            self.repository.delete_seat(seat_id=seat_id)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(e)
            )

    def clear_screen_seats(
        self,
        *,
        user: User,
        screen_id: str,
    ) -> int:
        """
        Clear all seats for a screen in one operation.
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)

        screen = self.repository.get_screen_by_id(screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )

        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )

        has_future_bookings = self.repository.check_screen_has_future_bookings(
            screen_id=screen_id
        )
        if has_future_bookings:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot clear seats: this screen has future locked/booked seats"
            )

        return self.repository.delete_screen_seats(screen_id=screen_id)

    def set_screen_pricing(
        self,
        *,
        user: User,
        screen_id: str,
        payload: SetScreenPricingRequest,
    ) -> SetScreenPricingResponse:
        """
        Set pricing for seat types in a screen.
        
        Requirements: 19.1-19.4
        """
        self._assert_approved_role(user=user, role=Role.MULTIPLEX_OWNER)
        
        # Validate screen exists and user owns it
        screen = self.repository.get_screen_by_id(screen_id)
        if not screen:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Screen not found"
            )
        
        multiplex = self.repository.get_multiplex_by_id(screen.multiplex_id)
        if not multiplex or multiplex.owner_user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this screen"
            )
        
        # Upsert pricing for each seat type
        for pricing_item in payload.pricing:
            self.repository.upsert_seat_pricing(
                screen_id=screen_id,
                seat_type=pricing_item.seat_type,
                price_cents=pricing_item.price_cents,
                now=utc_now(),
            )
        
        return SetScreenPricingResponse(
            screen_id=screen_id,
            pricing_updated=True
        )

    @staticmethod
    def _assert_approved_role(*, user: User, role: Role) -> None:
        """Validate user has required role and is approved."""
        if user.role is not role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized"
            )
        if user.approval_status is not ApprovalStatus.APPROVED:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account not approved"
            )
