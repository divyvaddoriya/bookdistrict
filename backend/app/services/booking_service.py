from __future__ import annotations

from dataclasses import asdict
from fastapi import HTTPException, status
from psycopg import Error as PostgresError

from app.core.config import Settings
from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.booking import BookingResponse, ConfirmBookingRequest, InitiateBookingRequest
from app.services.redis_service import RedisService

class BookingService:
    def __init__(self, repository: Repository, redis_service: RedisService, settings: Settings) -> None:
        self.repository = repository
        self.redis_service = redis_service
        self.settings = settings

    def initiate_booking(self, *, user: User, payload: InitiateBookingRequest) -> BookingResponse:
        show = self.repository.get_show_by_id(payload.show_id)
        if not show:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Show not found")
            
        now = utc_now()
        total_amount = show.base_price_cents * len(payload.seats)

        # Check if all seats can be locked
        for seat in payload.seats:
            if not self._can_lock_seat(show.id, seat, user.id):
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Seat {seat} is not available")
        
        # Lock all seats
        for seat in payload.seats:
            self.redis_service.lock_seat(
                show_id=show.id,
                seat_id=seat,
                user_id=user.id,
                ttl_seconds=self.settings.seat_lock_ttl_seconds
            )
                
        booking = self.repository.create_booking(
            user_id=user.id,
            show_id=show.id,
            status="PENDING",
            total_amount_cents=total_amount,
            now=now,
        )
        
        for seat in payload.seats:
            self.repository.create_ticket(
                booking_id=booking.id,
                show_id=show.id,
                seat_identifier=seat,
                status="PENDING",
                now=now,
            )
            
        return BookingResponse(
            id=booking.id,
            show_id=booking.show_id,
            status=booking.status,
            total_amount_cents=booking.total_amount_cents,
            created_at=booking.created_at,
            seats=payload.seats
        )

    def confirm_booking(self, *, user: User, booking_id: str, payload: ConfirmBookingRequest) -> BookingResponse:
        booking = self.repository.get_booking_by_id(booking_id)
        if not booking:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
        if booking.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this booking")
        if booking.status == "CONFIRMED":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Booking is already confirmed")
            
        # Here we would normally verify the payment_reference with Stripe/Razorpay
        self.repository.update_booking_status(booking_id, "CONFIRMED")
        
        # Get tickets and release locks
        tickets = self.repository.get_show_tickets(booking.show_id)
        user_tickets = [t for t in tickets if t.booking_id == booking_id]
        
        for ticket in user_tickets:
            self.redis_service.unlock_seat(
                show_id=booking.show_id,
                seat_id=ticket.seat_identifier,
                user_id=user.id
            )
        
        # Reload booking
        updated_booking = self.repository.get_booking_by_id(booking_id)
        assert updated_booking is not None
        
        return BookingResponse(
            id=updated_booking.id,
            show_id=updated_booking.show_id,
            status=updated_booking.status,
            total_amount_cents=updated_booking.total_amount_cents,
            created_at=updated_booking.created_at,
            seats=[t.seat_identifier for t in user_tickets]
        )
        
    def get_my_bookings(self, *, user: User) -> list[BookingResponse]:
        bookings = self.repository.list_user_bookings(user.id)
        result = []
        for b in bookings:
            tickets = self.repository.get_show_tickets(b.show_id)
            user_tickets = [t.seat_identifier for t in tickets if t.booking_id == b.id]
            result.append(BookingResponse(
                id=b.id,
                show_id=b.show_id,
                status=b.status,
                total_amount_cents=b.total_amount_cents,
                created_at=b.created_at,
                seats=user_tickets
            ))
        return result

    def get_show_seats(self, *, show_id: str) -> list[dict]:
        tickets = self.repository.get_show_tickets(show_id)
        locked_seats = self.redis_service.get_all_locked_seats(show_id=show_id)
        
        result = []
        for t in tickets:
            status = t.status
            if status == "PENDING" and t.seat_identifier in locked_seats:
                status = "LOCKED"
            result.append({
                "seat_identifier": t.seat_identifier,
                "status": status,
                "locked_by": locked_seats.get(t.seat_identifier)
            })
        return result

    def _can_lock_seat(self, show_id: str, seat_id: str, user_id: str) -> bool:
        """Check if a seat can be locked by the user."""
        # Check if seat is already confirmed
        tickets = self.repository.get_show_tickets(show_id)
        for t in tickets:
            if t.seat_identifier == seat_id and t.status == "CONFIRMED":
                return False
        
        # Check if seat is locked by another user
        lock_owner = self.redis_service.get_seat_lock_owner(show_id=show_id, seat_id=seat_id)
        if lock_owner and lock_owner != user_id:
            return False
        
        return True
