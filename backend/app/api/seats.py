"""API endpoints for seat management and booking."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.api.deps import (
    authorize,
    get_current_user,
    get_seat_service,
    get_seat_availability_service,
    get_seat_lock_service,
    get_seat_booking_service,
)
from app.core.enums import Role
from app.db.entities import User
from app.services.seat_service import SeatService
from app.services.seat_availability_service import SeatAvailabilityService
from app.services.seat_lock_service import SeatLockService
from app.services.seat_booking_service import SeatBookingService
from app.schemas.seat import (
    GenerateSeatsRequest,
    GenerateSeatsResponse,
    ScreenSeatsResponse,
    UpdateSeatTypeRequest,
    SeatResponse,
    SetScreenPricingRequest,
    SetScreenPricingResponse,
    ShowSeatsResponse,
    LockSeatsRequest,
    LockSeatsResponse,
    UnlockSeatsRequest,
    UnlockSeatsResponse,
    MyLockedSeatsResponse,
)
from app.schemas.booking import (
    CreateBookingRequest,
    CreateBookingResponse,
    ConfirmBookingRequest,
    ConfirmBookingResponse,
    BookingDetailResponse,
    UserBookingsResponse,
    CancelBookingResponse,
)


router = APIRouter(tags=["seats"])


# ============================================================================
# TASK 7.1: SEAT CONFIGURATION APIs (Multiplex Owner)
# ============================================================================

@router.post("/screens/{screen_id}/seats/generate", response_model=GenerateSeatsResponse)
def generate_seats(
    screen_id: str,
    payload: GenerateSeatsRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> GenerateSeatsResponse:
    """
    Generate seat layout for a screen.
    
    Requirements: 7.1-7.6, 27.1-27.5
    
    Validates:
    - User is approved multiplex owner
    - User owns the screen
    - No seats already exist for screen
    - row_labels are valid (validated by schema)
    - column_count is valid (validated by schema)
    
    Creates seats in a single transaction.
    """
    return seat_service.generate_seats(
        user=user,
        screen_id=screen_id,
        payload=payload,
    )


@router.get("/screens/{screen_id}/seats", response_model=ScreenSeatsResponse)
def get_screen_seats(
    screen_id: str,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> ScreenSeatsResponse:
    """
    Get all seats for a screen, ordered by row and column.
    
    Requirements: 8.1
    """
    return seat_service.get_screen_seats(
        user=user,
        screen_id=screen_id,
    )


@router.delete("/screens/{screen_id}/seats")
def clear_screen_seats(
    screen_id: str,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> dict:
    """Clear all configured seats for a screen."""
    deleted_count = seat_service.clear_screen_seats(
        user=user,
        screen_id=screen_id,
    )
    return {"deleted_seats": deleted_count, "message": "Seat layout cleared successfully"}


@router.patch("/seats/{seat_id}", response_model=SeatResponse)
def update_seat_type(
    seat_id: str,
    payload: UpdateSeatTypeRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> SeatResponse:
    """
    Update seat type with ownership validation.
    
    Requirements: 8.2-8.3
    """
    return seat_service.update_seat_type(
        user=user,
        seat_id=seat_id,
        payload=payload,
    )


@router.delete("/seats/{seat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_seat(
    seat_id: str,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> None:
    """
    Delete a seat if no future bookings exist.
    
    Requirements: 8.4-8.5
    
    Validates:
    - User owns the screen
    - No future seat_shows reference this seat
    """
    seat_service.delete_seat(
        user=user,
        seat_id=seat_id,
    )


@router.post("/screens/{screen_id}/pricing", response_model=SetScreenPricingResponse)
def set_screen_pricing(
    screen_id: str,
    payload: SetScreenPricingRequest,
    user: User = Depends(authorize(Role.MULTIPLEX_OWNER)),
    seat_service: SeatService = Depends(get_seat_service),
) -> SetScreenPricingResponse:
    """
    Set pricing for seat types in a screen.
    
    Requirements: 19.1-19.4
    """
    return seat_service.set_screen_pricing(
        user=user,
        screen_id=screen_id,
        payload=payload,
    )


# ============================================================================
# TASK 7.2: SEAT AVAILABILITY APIs (User)
# ============================================================================

@router.get("/shows/{show_id}/seats", response_model=ShowSeatsResponse)
def get_show_seats(
    show_id: str,
    user: User = Depends(get_current_user),
    seat_availability_service: SeatAvailabilityService = Depends(get_seat_availability_service),
) -> ShowSeatsResponse:
    """
    Get seat availability for a show with status and pricing.
    
    Requirements: 9.1-9.5
    
    Returns:
    - Seat details (row, column, type)
    - Current status (AVAILABLE, LOCKED, BOOKED)
    - Pricing information
    - locked_by_current_user flag
    """
    return seat_availability_service.get_show_seats(
        show_id=show_id,
        user_id=user.id,
    )


# ============================================================================
# TASK 7.3: SEAT LOCKING APIs
# ============================================================================

@router.post("/shows/{show_id}/seats/lock", response_model=LockSeatsResponse)
async def lock_seats(
    show_id: str,
    payload: LockSeatsRequest,
    user: User = Depends(authorize(Role.USER)),
    seat_lock_service: SeatLockService = Depends(get_seat_lock_service),
) -> LockSeatsResponse:
    """
    Lock seats for booking.
    
    Requirements: 3.1-3.6, 16.1-16.4
    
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
    """
    return await seat_lock_service.lock_seats(
        show_id=show_id,
        seat_ids=payload.seat_ids,
        user_id=user.id,
    )


@router.post("/shows/{show_id}/seats/unlock", response_model=UnlockSeatsResponse)
async def unlock_seats(
    show_id: str,
    payload: UnlockSeatsRequest,
    user: User = Depends(authorize(Role.USER)),
    seat_lock_service: SeatLockService = Depends(get_seat_lock_service),
) -> UnlockSeatsResponse:
    """
    Unlock previously locked seats.
    
    Requirements: 3.1-3.6
    
    Process:
    1. Begin transaction
    2. SELECT FOR UPDATE on seat_shows
    3. Validate seats are locked by user
    4. Update status to AVAILABLE
    5. Clear locked_by and lock_expires_at
    6. Commit transaction
    7. Create audit log entries
    8. Broadcast WebSocket updates
    """
    return await seat_lock_service.unlock_seats(
        show_id=show_id,
        seat_ids=payload.seat_ids,
        user_id=user.id,
    )


@router.get("/shows/{show_id}/my-locks", response_model=MyLockedSeatsResponse)
def get_my_locked_seats(
    show_id: str,
    user: User = Depends(authorize(Role.USER)),
    seat_availability_service: SeatAvailabilityService = Depends(get_seat_availability_service),
) -> MyLockedSeatsResponse:
    """
    Get current user's locked seats for a show.
    
    Requirements: 9.1-9.5
    """
    return seat_availability_service.get_user_locked_seats(
        show_id=show_id,
        user_id=user.id,
    )


# ============================================================================
# TASK 7.4: BOOKING APIs
# ============================================================================

@router.post("/bookings", response_model=CreateBookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: CreateBookingRequest,
    user: User = Depends(authorize(Role.USER)),
    seat_booking_service: SeatBookingService = Depends(get_seat_booking_service),
) -> CreateBookingResponse:
    """
    Create a booking from locked seats.
    
    Requirements: 5.1-5.8
    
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
    """
    return seat_booking_service.create_booking(
        user=user,
        payload=payload,
    )


@router.post("/bookings/{booking_id}/confirm", response_model=ConfirmBookingResponse)
def confirm_booking(
    booking_id: str,
    payload: ConfirmBookingRequest,
    user: User = Depends(authorize(Role.USER)),
    seat_booking_service: SeatBookingService = Depends(get_seat_booking_service),
) -> ConfirmBookingResponse:
    """
    Confirm booking after payment.
    
    Requirements: 5.1-5.8
    
    Process:
    1. Validate payment with payment gateway (future)
    2. Update booking status to CONFIRMED
    3. Store payment_reference
    4. Send confirmation email (future)
    """
    return seat_booking_service.confirm_booking(
        user=user,
        booking_id=booking_id,
        payload=payload,
    )


@router.get("/bookings/{booking_id}", response_model=BookingDetailResponse)
def get_booking(
    booking_id: str,
    user: User = Depends(authorize(Role.USER)),
    seat_booking_service: SeatBookingService = Depends(get_seat_booking_service),
) -> BookingDetailResponse:
    """
    Get booking details.
    
    Requirements: 5.1-5.8
    """
    return seat_booking_service.get_booking(
        user=user,
        booking_id=booking_id,
    )


@router.get("/bookings", response_model=UserBookingsResponse)
def get_user_bookings(
    status_filter: str | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: User = Depends(authorize(Role.USER)),
    seat_booking_service: SeatBookingService = Depends(get_seat_booking_service),
) -> UserBookingsResponse:
    """
    Get user's booking history.
    
    Requirements: 5.1-5.8
    
    Query Parameters:
    - status: Filter by booking status (PENDING, CONFIRMED, CANCELLED)
    - page: Page number (default: 1)
    - per_page: Items per page (default: 20, max: 100)
    """
    return seat_booking_service.get_user_bookings(
        user=user,
        status_filter=status_filter,
        page=page,
        per_page=per_page,
    )


@router.post("/bookings/{booking_id}/cancel", response_model=CancelBookingResponse)
def cancel_booking(
    booking_id: str,
    user: User = Depends(authorize(Role.USER)),
    seat_booking_service: SeatBookingService = Depends(get_seat_booking_service),
) -> CancelBookingResponse:
    """
    Cancel a booking.
    
    Requirements: 29.1-29.5
    
    Process:
    1. Validate booking ownership
    2. Validate booking can be cancelled (not past show time)
    3. Begin transaction
    4. Update booking status to CANCELLED
    5. Update seat_shows to AVAILABLE
    6. Commit transaction
    7. Initiate refund (future)
    8. Broadcast WebSocket updates (future)
    """
    return seat_booking_service.cancel_booking(
        user=user,
        booking_id=booking_id,
    )

