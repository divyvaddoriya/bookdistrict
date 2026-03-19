"""Service layer for seat booking reservations."""

from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException, status

from app.core.config import Settings
from app.core.enums import BookingStatus
from app.core.security import utc_now
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.booking import (
    CreateBookingRequest,
    CreateBookingResponse,
    BookedSeatInfo,
    ConfirmBookingRequest,
    ConfirmBookingResponse,
    CancelBookingResponse,
    BookingDetailResponse,
    UserBookingsResponse,
    BookingSummary,
    PaginationInfo,
    ShowDetails,
)


class SeatBookingService:
    """Service for creating, confirming, and managing seat bookings."""

    def __init__(
        self,
        repository: Repository,
        settings: Settings,
    ) -> None:
        self.repository = repository
        self.settings = settings

    def create_booking(
        self,
        *,
        user: User,
        payload: CreateBookingRequest,
    ) -> CreateBookingResponse:
        """
        Create a booking from locked seats.
        
        Process:
        1. Begin transaction
        2. SELECT FOR UPDATE on seat_shows
        3. Validate all seats are LOCKED by user
        4. Validate locks haven't expired
        5. Get pricing for each seat
        6. Create booking record (status: PENDING)
        7. Create booking_seats records
        8. Update seat_shows to BOOKED
        9. Clear locked_by and lock_expires_at
        10. Commit transaction
        11. Create audit log entries
        12. Broadcast WebSocket updates (future)
        13. Initiate payment flow (future)
        
        Atomicity:
        - All operations in single transaction
        - Rollback on any failure
        - Seats remain locked if booking fails
        
        Requirements: 5.1-5.8
        """
        show_id = payload.show_id
        seat_show_ids = payload.seat_show_ids
        user_id = user.id
        
        # Validate show exists
        show = self.repository.get_show_by_id(show_id)
        if not show:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Show not found"
            )
        
        # Get seat_shows with details to validate and calculate pricing
        all_seat_shows = self.repository.get_show_seat_shows(show_id=show_id)
        seat_show_map = {ss.id: ss for ss in all_seat_shows}
        
        # Validate all requested seat_shows exist
        for seat_show_id in seat_show_ids:
            if seat_show_id not in seat_show_map:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid seat_show_id: {seat_show_id}"
                )
        
        # Validate all seats are locked by this user and not expired
        now = utc_now()
        invalid_seats = []
        
        for seat_show_id in seat_show_ids:
            ss = seat_show_map[seat_show_id]
            
            if ss.status.value != "LOCKED":
                invalid_seats.append(f"{ss.seat_identifier} (not locked)")
            elif ss.locked_by != user_id:
                invalid_seats.append(f"{ss.seat_identifier} (locked by another user)")
            elif ss.lock_expires_at and ss.lock_expires_at < now:
                invalid_seats.append(f"{ss.seat_identifier} (lock expired)")
        
        if invalid_seats:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid seat selection: {', '.join(invalid_seats)}"
            )
        
        # Calculate total amount
        total_amount_cents = sum(
            seat_show_map[seat_show_id].price_cents
            for seat_show_id in seat_show_ids
        )
        
        # Create booking record
        booking = self.repository.create_booking(
            user_id=user_id,
            show_id=show_id,
            total_amount_cents=total_amount_cents,
            status=BookingStatus.PENDING.value,
        )
        
        # Create booking_seats records and update seat_shows to BOOKED
        prices = {
            seat_show_id: seat_show_map[seat_show_id].price_cents
            for seat_show_id in seat_show_ids
        }
        
        try:
            # Create booking_seats junction records
            self.repository.create_booking_seats(
                booking_id=booking.id,
                seat_show_ids=seat_show_ids,
                prices=prices,
            )
            
            # Update seat_shows to BOOKED atomically
            booked_seat_shows = self.repository.book_seats_atomic(
                booking_id=booking.id,
                seat_show_ids=seat_show_ids,
                user_id=user_id,
            )
            
            # Create audit log entries
            for ss in booked_seat_shows:
                self.repository.create_audit_log(
                    seat_show_id=ss.id,
                    user_id=user_id,
                    action="BOOK",
                    previous_status="LOCKED",
                    new_status="BOOKED",
                    metadata={
                        "booking_id": booking.id,
                        "seat_identifier": ss.seat_identifier,
                    }
                )
        
        except Exception as e:
            # If anything fails, the transaction will rollback
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create booking: {str(e)}"
            )
        
        # Build response with seat details
        seats = [
            BookedSeatInfo(
                seat_identifier=seat_show_map[seat_show_id].seat_identifier,
                seat_type=seat_show_map[seat_show_id].seat_type,
                price_cents=seat_show_map[seat_show_id].price_cents,
            )
            for seat_show_id in seat_show_ids
        ]
        
        # Payment deadline is 10 minutes from now
        payment_deadline = now + timedelta(minutes=10)
        
        return CreateBookingResponse(
            booking_id=booking.id,
            show_id=show_id,
            status=BookingStatus.PENDING,
            seats=seats,
            total_amount_cents=total_amount_cents,
            payment_required=True,
            payment_deadline=payment_deadline,
            created_at=booking.created_at,
        )

    def confirm_booking(
        self,
        *,
        user: User,
        booking_id: str,
        payload: ConfirmBookingRequest,
    ) -> ConfirmBookingResponse:
        """
        Confirm booking after successful payment.
        
        Process:
        1. Validate payment with payment gateway (future)
        2. Update booking status to CONFIRMED
        3. Store payment_reference
        4. Send confirmation email (future)
        
        Requirements: 5.1-5.8
        """
        # Get booking
        booking = self.repository.get_booking(booking_id=booking_id)
        if not booking:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        
        # Validate ownership
        if booking.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this booking"
            )
        
        # Validate booking status
        if booking.status == BookingStatus.CONFIRMED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking is already confirmed"
            )
        
        if booking.status == BookingStatus.CANCELLED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking is cancelled"
            )
        
        # Update booking status to CONFIRMED
        # In a real system, we would verify payment_reference with payment gateway
        self.repository.update_booking_status(
            booking_id=booking_id,
            status=BookingStatus.CONFIRMED.value,
            payment_reference=payload.payment_reference,
        )
        
        # Get booking details for response
        booking_details = self.repository.get_booking_with_details(booking_id=booking_id)
        if not booking_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking details not found"
            )
        
        # Generate confirmation code
        confirmation_code = f"BK-{booking_id[:8].upper()}"
        
        # Get seat identifiers
        seat_identifiers = [seat.seat_identifier for seat in booking_details.seats]
        
        return ConfirmBookingResponse(
            booking_id=booking_id,
            status=BookingStatus.CONFIRMED,
            confirmation_code=confirmation_code,
            seats=seat_identifiers,
            total_amount_cents=booking_details.total_amount_cents,
            confirmed_at=utc_now(),
        )

    def cancel_booking(
        self,
        *,
        user: User,
        booking_id: str,
    ) -> CancelBookingResponse:
        """
        Cancel a booking and release seats.
        
        Process:
        1. Validate booking ownership
        2. Validate booking can be cancelled (not past show time)
        3. Begin transaction
        4. Update booking status to CANCELLED
        5. Update seat_shows to AVAILABLE
        6. Commit transaction
        7. Initiate refund (future)
        8. Broadcast WebSocket updates (future)
        
        Requirements: 29.1-29.5
        """
        # Get booking with details
        booking_details = self.repository.get_booking_with_details(booking_id=booking_id)
        if not booking_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        
        # Validate ownership
        if booking_details.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this booking"
            )
        
        # Validate booking can be cancelled
        if booking_details.status == BookingStatus.CANCELLED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Booking is already cancelled"
            )
        
        # Check if show has already started (future enhancement)
        # For now, allow cancellation of any booking
        
        # Update booking status to CANCELLED
        self.repository.update_booking_status(
            booking_id=booking_id,
            status=BookingStatus.CANCELLED.value,
            payment_reference=None,
        )
        
        # Release seats back to AVAILABLE
        seat_show_ids = [seat.seat_show_id for seat in booking_details.seats]
        if seat_show_ids:
            self.repository.release_seats_atomic(seat_show_ids=seat_show_ids)
        
        # Create audit log entries for seat releases
        for seat in booking_details.seats:
            self.repository.create_audit_log(
                seat_show_id=seat.seat_show_id,
                user_id=user.id,
                action="CANCEL",
                previous_status="BOOKED",
                new_status="AVAILABLE",
                metadata={
                    "booking_id": booking_id,
                    "seat_identifier": seat.seat_identifier,
                }
            )
        
        # In a real system, we would initiate refund here
        refund_amount_cents = booking_details.total_amount_cents
        refund_reference = None  # Would be set by payment gateway
        
        return CancelBookingResponse(
            booking_id=booking_id,
            status=BookingStatus.CANCELLED,
            refund_amount_cents=refund_amount_cents,
            refund_reference=refund_reference,
            cancelled_at=utc_now(),
        )

    def get_booking(
        self,
        *,
        user: User,
        booking_id: str,
    ) -> BookingDetailResponse:
        """
        Get booking details with seat information.
        
        Requirements: 5.1-5.8
        """
        # Get booking with details
        booking_details = self.repository.get_booking_with_details(booking_id=booking_id)
        if not booking_details:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Booking not found"
            )
        
        # Validate ownership (users can only see their own bookings)
        if booking_details.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not own this booking"
            )
        
        # Build seat info
        seats = [
            BookedSeatInfo(
                seat_identifier=seat.seat_identifier,
                seat_type=seat.seat_type,
                price_cents=seat.price_cents,
            )
            for seat in booking_details.seats
        ]
        
        # Build show details
        show_details = ShowDetails(
            movie_title=booking_details.movie_title,
            screen_name=booking_details.screen_name,
            start_time=booking_details.show_start_time,
        )
        
        return BookingDetailResponse(
            id=booking_details.id,
            user_id=booking_details.user_id,
            show_id=booking_details.show_id,
            status=BookingStatus(booking_details.status),
            total_amount_cents=booking_details.total_amount_cents,
            payment_reference=booking_details.payment_reference,
            seats=seats,
            show_details=show_details,
            created_at=booking_details.created_at,
        )

    def get_user_bookings(
        self,
        *,
        user: User,
        status_filter: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> UserBookingsResponse:
        """
        Get user's booking history with pagination.
        
        Requirements: 5.1-5.8
        """
        # Validate pagination parameters
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20
        
        # Calculate offset
        offset = (page - 1) * per_page
        
        # Get user's bookings
        bookings = self.repository.get_user_bookings(
            user_id=user.id,
            status=status_filter,
            limit=per_page,
            offset=offset,
        )
        
        # Build booking summaries
        booking_summaries = []
        for booking in bookings:
            show_details = ShowDetails(
                movie_title=booking.movie_title,
                screen_name=booking.screen_name,
                start_time=booking.show_start_time,
            )
            
            booking_summaries.append(
                BookingSummary(
                    id=booking.id,
                    show_id=booking.show_id,
                    status=BookingStatus(booking.status),
                    total_amount_cents=booking.total_amount_cents,
                    seat_count=len(booking.seats),
                    show_details=show_details,
                    created_at=booking.created_at,
                )
            )
        
        # For pagination total, we need to count all bookings
        # For now, we'll use the length of returned bookings
        # In a real system, we'd have a separate count query
        total = len(bookings) if len(bookings) < per_page else (page * per_page) + 1
        
        pagination = PaginationInfo(
            page=page,
            per_page=per_page,
            total=total,
        )
        
        return UserBookingsResponse(
            bookings=booking_summaries,
            pagination=pagination,
        )
