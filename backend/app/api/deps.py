from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.enums import ApprovalStatus, Role
from app.db.entities import User
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.booking_service import BookingService
from app.services.stats_service import StatsService


from app.services.redis_service import RedisService
from app.services.seat_service import SeatService
from app.services.seat_availability_service import SeatAvailabilityService
from app.services.seat_lock_service import SeatLockService
from app.services.seat_booking_service import SeatBookingService
from app.services.websocket_manager import ConnectionManager


bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service


def get_redis_service(request: Request) -> RedisService:
    return request.app.state.redis_service


def get_admin_service(request: Request) -> AdminService:
    return request.app.state.admin_service


def get_catalog_service(request: Request) -> CatalogService:
    return request.app.state.catalog_service


def get_booking_service(request: Request) -> BookingService:
    return request.app.state.booking_service


def get_stats_service(request: Request) -> StatsService:
    return request.app.state.stats_service


def get_seat_service(request: Request) -> SeatService:
    return request.app.state.seat_service


def get_seat_availability_service(request: Request) -> SeatAvailabilityService:
    return request.app.state.seat_availability_service


def get_seat_lock_service(request: Request) -> SeatLockService:
    return request.app.state.seat_lock_service


def get_seat_booking_service(request: Request) -> SeatBookingService:
    return request.app.state.seat_booking_service


def get_websocket_manager(request: Request) -> ConnectionManager:
    return request.app.state.websocket_manager


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    return auth_service.get_current_user(credentials.credentials)


def authorize(*required_roles: Role):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in required_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized")
        return user

    return dependency


def require_approval(user: User = Depends(get_current_user)) -> User:
    if user.role in {Role.HOST, Role.MULTIPLEX_OWNER} and user.approval_status is not ApprovalStatus.APPROVED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account not approved")
    return user
