from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import authorize, get_booking_service, get_redis_service
from app.core.enums import Role
from app.db.entities import User
from app.schemas.booking import BookingResponse, ConfirmBookingRequest, InitiateBookingRequest
from app.services.booking_service import BookingService
from app.services.redis_service import RedisService

router = APIRouter(prefix="/bookings", tags=["bookings"])

@router.post("/lock-seat")
def lock_seat(
    payload: dict,
    user: User = Depends(authorize(Role.USER)),
    redis_service: RedisService = Depends(get_redis_service),
) -> dict:
    """Lock a seat for the user. Returns success status."""
    show_id = payload.get("show_id")
    seat_id = payload.get("seat_id")
    
    if not show_id or not seat_id:
        raise HTTPException(status_code=400, detail="show_id and seat_id required")
    
    locked = redis_service.lock_seat(show_id=show_id, seat_id=seat_id, user_id=user.id)
    if not locked:
        raise HTTPException(status_code=409, detail="Seat is already locked by another user")
    
    return {"success": True, "message": "Seat locked"}

@router.post("/unlock-seat")
def unlock_seat(
    payload: dict,
    user: User = Depends(authorize(Role.USER)),
    redis_service: RedisService = Depends(get_redis_service),
) -> dict:
    """Unlock a seat locked by the user."""
    show_id = payload.get("show_id")
    seat_id = payload.get("seat_id")
    
    if not show_id or not seat_id:
        raise HTTPException(status_code=400, detail="show_id and seat_id required")
    
    unlocked = redis_service.unlock_seat(show_id=show_id, seat_id=seat_id, user_id=user.id)
    if not unlocked:
        raise HTTPException(status_code=400, detail="Seat is not locked by you")
    
    return {"success": True, "message": "Seat unlocked"}

@router.post("/initiate", response_model=BookingResponse)
def initiate_booking(
    payload: InitiateBookingRequest,
    user: User = Depends(authorize(Role.USER)),
    booking_service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    return booking_service.initiate_booking(user=user, payload=payload)

@router.post("/{booking_id}/confirm", response_model=BookingResponse)
def confirm_booking(
    booking_id: str,
    payload: ConfirmBookingRequest,
    user: User = Depends(authorize(Role.USER)),
    booking_service: BookingService = Depends(get_booking_service),
) -> BookingResponse:
    return booking_service.confirm_booking(user=user, booking_id=booking_id, payload=payload)

@router.get("/me", response_model=list[BookingResponse])
def my_bookings(
    user: User = Depends(authorize(Role.USER)),
    booking_service: BookingService = Depends(get_booking_service),
) -> list[BookingResponse]:
    return booking_service.get_my_bookings(user=user)


@router.get("/show/{show_id}/seats")
def show_seats(
    show_id: str,
    user: User = Depends(authorize(Role.USER, Role.MULTIPLEX_OWNER, Role.ADMIN)),
    booking_service: BookingService = Depends(get_booking_service),
) -> list[dict]:
    return booking_service.get_show_seats(show_id=show_id)
