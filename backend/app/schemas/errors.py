"""Pydantic schemas for error responses and exception classes."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
from fastapi import HTTPException, status

from app.core.enums import SeatType


# ============================================================================
# ERROR CODE ENUM
# ============================================================================

class ErrorCode(str, Enum):
    """Standard error codes for the seat booking system."""
    
    # Validation errors (VAL_xxx)
    VALIDATION_FAILED = "VAL_001"
    INVALID_INPUT = "VAL_002"
    MISSING_FIELD = "VAL_003"
    
    # Seat errors (SEAT_1xxx)
    SEAT_NOT_FOUND = "SEAT_1001"
    SEAT_NOT_AVAILABLE = "SEAT_1002"
    SEAT_ALREADY_LOCKED = "SEAT_1003"
    SEAT_ALREADY_BOOKED = "SEAT_1004"
    SEAT_NOT_LOCKED_BY_USER = "SEAT_1005"
    SEAT_LOCK_EXPIRED = "SEAT_1006"
    SEATS_ALREADY_EXIST = "SEAT_1007"
    SEAT_HAS_FUTURE_BOOKINGS = "SEAT_1008"
    INVALID_SEAT_TYPE = "SEAT_1009"
    INVALID_SEAT_LAYOUT = "SEAT_1010"
    SEAT_UNDER_MAINTENANCE = "SEAT_1011"
    SEAT_CONFIGURATION_CONFLICT = "SEAT_1012"
    
    # Booking errors (BOOKING_2xxx)
    BOOKING_NOT_FOUND = "BOOKING_2001"
    BOOKING_ALREADY_CONFIRMED = "BOOKING_2002"
    BOOKING_CANNOT_BE_CANCELLED = "BOOKING_2003"
    INVALID_BOOKING_STATUS = "BOOKING_2004"
    PAYMENT_FAILED = "BOOKING_2005"
    BOOKING_TIMEOUT = "BOOKING_2006"
    BOOKING_LIMIT_EXCEEDED = "BOOKING_2007"
    BOOKING_NOT_OWNED = "BOOKING_2008"
    INVALID_SEAT_SELECTION = "BOOKING_2009"
    PAYMENT_PROCESSING_ERROR = "BOOKING_2010"
    
    # Rate limiting (RATE_3xxx)
    RATE_LIMIT_EXCEEDED = "RATE_3001"
    TOO_MANY_REQUESTS = "RATE_3002"
    WS_RATE_LIMIT = "RATE_3003"
    
    # Authorization (AUTH_4xxx)
    UNAUTHORIZED = "AUTH_4001"
    FORBIDDEN = "AUTH_4002"
    NOT_OWNER = "AUTH_4003"
    ACCOUNT_NOT_APPROVED = "AUTH_4004"
    
    # Show errors (SHOW_5xxx)
    SHOW_NOT_FOUND = "SHOW_5001"
    SHOW_ALREADY_STARTED = "SHOW_5002"
    SHOW_NOT_ACTIVE = "SHOW_5003"
    SHOW_CANCELLED = "SHOW_5004"
    SHOW_TIME_CONFLICT = "SHOW_5005"
    SHOW_CAPACITY_EXCEEDED = "SHOW_5006"
    
    # Screen/Multiplex errors (SCREEN_6xxx)
    SCREEN_NOT_FOUND = "SCREEN_6001"
    MULTIPLEX_OWNERSHIP_REQUIRED = "SCREEN_6002"
    SCREEN_CAPACITY_EXCEEDED = "SCREEN_6003"
    SEAT_PRICING_ERROR = "SCREEN_6004"
    
    # Resource errors (RES_7xxx)
    RESOURCE_NOT_FOUND = "RES_7001"
    RESOURCE_CONFLICT = "RES_7002"
    RESOURCE_GONE = "RES_7003"
    
    # System errors (SYS_9xxx)
    DATABASE_ERROR = "SYS_9001"
    WEBSOCKET_ERROR = "SYS_9002"
    EXTERNAL_SERVICE_ERROR = "SYS_9003"
    SERVICE_UNAVAILABLE = "SYS_9004"
    CONCURRENCY_CONFLICT = "SYS_9005"
    DEADLOCK = "SYS_9006"
    TRANSACTION_TIMEOUT = "SYS_9007"
    INTERNAL_ERROR = "SYS_9999"
    
    # WebSocket specific (WS_8xxx)
    WS_CONNECTION_ERROR = "WS_8001"
    WS_INVALID_MESSAGE = "WS_8002"


# ============================================================================
# BASE ERROR SCHEMAS
# ============================================================================

class ErrorDetail(BaseModel):
    """Individual error detail."""
    code: str
    message: str
    field: str | None = None


class BaseErrorResponse(BaseModel):
    """Base error response schema."""
    error: str
    details: str | list[ErrorDetail] | dict[str, Any] | None = None
    timestamp: datetime


# ============================================================================
# VALIDATION ERROR SCHEMAS
# ============================================================================

class ValidationErrorResponse(BaseModel):
    """Validation error response schema."""
    error: str = "Validation failed"
    details: list[ErrorDetail]
    timestamp: datetime


class FieldValidationError(BaseModel):
    """Field-specific validation error."""
    field: str
    message: str
    value: Any | None = None


class ValidationErrorDetail(BaseModel):
    """Detailed validation error response."""
    error: str = "Validation failed"
    field_errors: list[FieldValidationError]
    timestamp: datetime


# ============================================================================
# SEAT-SPECIFIC ERROR SCHEMAS
# ============================================================================

class SeatNotAvailableErrorResponse(BaseModel):
    """Seat not available error response."""
    error: str = "Seats not available"
    unavailable_seats: list[str]  # seat identifiers
    details: str | None = None
    timestamp: datetime


class SeatAlreadyExistsErrorResponse(BaseModel):
    """Seat already exists error response."""
    error: str = "Seats already configured for this screen"
    screen_id: str
    existing_seat_count: int
    timestamp: datetime


class SeatHasFutureBookingsErrorResponse(BaseModel):
    """Seat has future bookings error response."""
    error: str = "Seat has future bookings"
    seat_id: str
    seat_identifier: str
    future_booking_count: int
    timestamp: datetime


class InvalidSeatSelectionErrorResponse(BaseModel):
    """Invalid seat selection error response."""
    error: str = "Invalid seat selection"
    details: str
    invalid_seats: list[str] | None = None
    timestamp: datetime


class SeatLockExpiredErrorResponse(BaseModel):
    """Seat lock expired error response."""
    error: str = "Seat locks have expired"
    expired_seats: list[str]  # seat identifiers
    timestamp: datetime


# ============================================================================
# BOOKING ERROR SCHEMAS
# ============================================================================

class BookingNotFoundErrorResponse(BaseModel):
    """Booking not found error response."""
    error: str = "Booking not found"
    booking_id: str
    timestamp: datetime


class BookingNotOwnedErrorResponse(BaseModel):
    """Booking not owned by user error response."""
    error: str = "Booking not owned by user"
    booking_id: str
    timestamp: datetime


class BookingCannotBeCancelledErrorResponse(BaseModel):
    """Booking cannot be cancelled error response."""
    error: str = "Booking cannot be cancelled"
    booking_id: str
    reason: str  # e.g., "Show has already started", "Already cancelled"
    timestamp: datetime


class PaymentFailedErrorResponse(BaseModel):
    """Payment failed error response."""
    error: str = "Payment failed"
    payment_reference: str | None = None
    reason: str
    timestamp: datetime


# ============================================================================
# RATE LIMITING ERROR SCHEMAS
# ============================================================================

class RateLimitErrorResponse(BaseModel):
    """Rate limit error response."""
    error: str = "Rate limit exceeded"
    retry_after_seconds: int
    limit: int = Field(default=10, description="Rate limit threshold")
    window_seconds: int = Field(default=60, description="Rate limit window")
    timestamp: datetime


class TooManyRequestsErrorResponse(BaseModel):
    """Too many requests error response."""
    error: str = "Too many requests"
    retry_after_seconds: int
    timestamp: datetime


# ============================================================================
# AUTHENTICATION/AUTHORIZATION ERROR SCHEMAS
# ============================================================================

class UnauthorizedErrorResponse(BaseModel):
    """Unauthorized error response."""
    error: str = "Unauthorized"
    details: str = "Invalid or missing authentication token"
    timestamp: datetime


class ForbiddenErrorResponse(BaseModel):
    """Forbidden error response."""
    error: str = "Forbidden"
    details: str = "Insufficient permissions"
    required_role: str | None = None
    timestamp: datetime


class AccountNotApprovedErrorResponse(BaseModel):
    """Account not approved error response."""
    error: str = "Account not approved"
    details: str = "Your account is pending approval"
    approval_status: str
    timestamp: datetime


# ============================================================================
# RESOURCE ERROR SCHEMAS
# ============================================================================

class ResourceNotFoundErrorResponse(BaseModel):
    """Resource not found error response."""
    error: str = "Resource not found"
    resource_type: str  # e.g., "show", "screen", "seat"
    resource_id: str
    timestamp: datetime


class ResourceConflictErrorResponse(BaseModel):
    """Resource conflict error response."""
    error: str = "Resource conflict"
    details: str
    conflicting_resource: str | None = None
    timestamp: datetime


class ResourceGoneErrorResponse(BaseModel):
    """Resource gone error response."""
    error: str = "Resource no longer available"
    resource_type: str
    resource_id: str
    reason: str  # e.g., "Show has ended", "Screen deleted"
    timestamp: datetime


# ============================================================================
# WEBSOCKET ERROR SCHEMAS
# ============================================================================

class WebSocketErrorResponse(BaseModel):
    """WebSocket error response."""
    type: str = "error"
    code: str
    message: str
    timestamp: datetime


class WebSocketConnectionErrorResponse(BaseModel):
    """WebSocket connection error response."""
    type: str = "connection_error"
    code: str
    message: str
    retry_after_seconds: int | None = None
    timestamp: datetime


# ============================================================================
# SYSTEM ERROR SCHEMAS
# ============================================================================

class InternalServerErrorResponse(BaseModel):
    """Internal server error response."""
    error: str = "Internal server error"
    details: str = "An unexpected error occurred"
    error_id: str | None = None  # For tracking
    timestamp: datetime


class ServiceUnavailableErrorResponse(BaseModel):
    """Service unavailable error response."""
    error: str = "Service unavailable"
    details: str = "Service is temporarily unavailable"
    retry_after_seconds: int | None = None
    timestamp: datetime


class DatabaseErrorResponse(BaseModel):
    """Database error response."""
    error: str = "Database error"
    details: str = "Database operation failed"
    operation: str | None = None
    timestamp: datetime


class ExternalServiceErrorResponse(BaseModel):
    """External service error response."""
    error: str = "External service error"
    service_name: str
    details: str
    timestamp: datetime


# ============================================================================
# BUSINESS LOGIC ERROR SCHEMAS
# ============================================================================

class ShowNotActiveErrorResponse(BaseModel):
    """Show not active error response."""
    error: str = "Show not active"
    show_id: str
    show_status: str
    details: str
    timestamp: datetime


class ShowCapacityExceededErrorResponse(BaseModel):
    """Show capacity exceeded error response."""
    error: str = "Show capacity exceeded"
    show_id: str
    available_seats: int
    requested_seats: int
    timestamp: datetime


class InvalidTimeSlotErrorResponse(BaseModel):
    """Invalid time slot error response."""
    error: str = "Invalid time slot"
    details: str
    requested_time: datetime | None = None
    timestamp: datetime


# ============================================================================
# CONCURRENCY ERROR SCHEMAS
# ============================================================================

class ConcurrencyErrorResponse(BaseModel):
    """Concurrency error response."""
    error: str = "Concurrency conflict"
    details: str = "Resource was modified by another request"
    resource_type: str
    resource_id: str
    timestamp: datetime


class DeadlockErrorResponse(BaseModel):
    """Deadlock error response."""
    error: str = "Operation deadlock"
    details: str = "Please retry the operation"
    timestamp: datetime


class TransactionTimeoutErrorResponse(BaseModel):
    """Transaction timeout error response."""
    error: str = "Transaction timeout"
    details: str = "Operation took too long to complete"
    timeout_seconds: int
    timestamp: datetime


# ============================================================================
# ADDITIONAL ERROR SCHEMAS FOR TASK 2.2
# ============================================================================

class SeatLayoutErrorResponse(BaseModel):
    """Seat layout configuration error response."""
    error: str = "Invalid seat layout"
    details: str
    invalid_rows: list[str] | None = None
    invalid_columns: list[int] | None = None
    timestamp: datetime


class SeatTypeErrorResponse(BaseModel):
    """Invalid seat type error response."""
    error: str = "Invalid seat type"
    provided_type: str
    valid_types: list[str] = Field(default_factory=lambda: [t.value for t in SeatType])
    timestamp: datetime


class ScreenCapacityErrorResponse(BaseModel):
    """Screen capacity exceeded error response."""
    error: str = "Screen capacity exceeded"
    screen_id: str
    current_capacity: int
    requested_seats: int
    max_capacity: int
    timestamp: datetime


class SeatPricingErrorResponse(BaseModel):
    """Seat pricing configuration error response."""
    error: str = "Invalid seat pricing"
    details: str
    invalid_seat_types: list[str] | None = None
    invalid_prices: list[dict[str, Any]] | None = None
    timestamp: datetime


class BookingTimeoutErrorResponse(BaseModel):
    """Booking timeout error response."""
    error: str = "Booking timeout"
    booking_id: str
    timeout_seconds: int
    details: str = "Booking was not completed within the allowed time"
    timestamp: datetime


class ShowTimeConflictErrorResponse(BaseModel):
    """Show time conflict error response."""
    error: str = "Show time conflict"
    show_id: str
    conflicting_shows: list[str]
    details: str
    timestamp: datetime


class MultiplexOwnershipErrorResponse(BaseModel):
    """Multiplex ownership error response."""
    error: str = "Multiplex ownership required"
    screen_id: str
    multiplex_id: str
    required_owner_id: str
    timestamp: datetime


class SeatConfigurationConflictErrorResponse(BaseModel):
    """Seat configuration conflict error response."""
    error: str = "Seat configuration conflict"
    screen_id: str
    conflicting_seats: list[dict[str, Any]]
    details: str
    timestamp: datetime


class BookingLimitExceededErrorResponse(BaseModel):
    """Booking limit exceeded error response."""
    error: str = "Booking limit exceeded"
    user_id: str
    current_bookings: int
    max_bookings: int
    limit_type: str  # e.g., "per_show", "per_day", "total_active"
    timestamp: datetime


class SeatMaintenanceErrorResponse(BaseModel):
    """Seat maintenance mode error response."""
    error: str = "Seat under maintenance"
    seat_ids: list[str]
    maintenance_reason: str
    estimated_completion: datetime | None = None
    timestamp: datetime


class ShowCancellationErrorResponse(BaseModel):
    """Show cancellation error response."""
    error: str = "Show has been cancelled"
    show_id: str
    cancellation_reason: str
    refund_policy: str
    timestamp: datetime


class PaymentProcessingErrorResponse(BaseModel):
    """Payment processing error response."""
    error: str = "Payment processing failed"
    payment_reference: str | None = None
    gateway_error_code: str | None = None
    gateway_error_message: str | None = None
    retry_allowed: bool = True
    timestamp: datetime


class WebSocketRateLimitErrorResponse(BaseModel):
    """WebSocket rate limit error response."""
    type: str = "rate_limit_error"
    code: str = "WS_RATE_LIMIT"
    message: str = "Too many WebSocket messages"
    limit: int
    window_seconds: int
    retry_after_seconds: int
    timestamp: datetime


class InvalidWebSocketMessageErrorResponse(BaseModel):
    """Invalid WebSocket message error response."""
    type: str = "message_error"
    code: str = "WS_INVALID_MESSAGE"
    message: str = "Invalid message format"
    expected_format: dict[str, Any] | None = None
    timestamp: datetime


# ============================================================================
# ERROR CODE CONSTANTS
# ============================================================================

class ErrorCodes:
    """Standard error codes for the seat booking system."""
    
    # Validation errors
    VALIDATION_FAILED = "VALIDATION_FAILED"
    INVALID_INPUT = "INVALID_INPUT"
    MISSING_FIELD = "MISSING_FIELD"
    
    # Seat errors
    SEAT_NOT_AVAILABLE = "SEAT_NOT_AVAILABLE"
    SEAT_ALREADY_EXISTS = "SEAT_ALREADY_EXISTS"
    SEAT_HAS_BOOKINGS = "SEAT_HAS_BOOKINGS"
    SEAT_LOCK_EXPIRED = "SEAT_LOCK_EXPIRED"
    INVALID_SEAT_SELECTION = "INVALID_SEAT_SELECTION"
    INVALID_SEAT_LAYOUT = "INVALID_SEAT_LAYOUT"
    INVALID_SEAT_TYPE = "INVALID_SEAT_TYPE"
    SEAT_UNDER_MAINTENANCE = "SEAT_UNDER_MAINTENANCE"
    
    # Booking errors
    BOOKING_NOT_FOUND = "BOOKING_NOT_FOUND"
    BOOKING_NOT_OWNED = "BOOKING_NOT_OWNED"
    BOOKING_CANNOT_CANCEL = "BOOKING_CANNOT_CANCEL"
    BOOKING_TIMEOUT = "BOOKING_TIMEOUT"
    BOOKING_LIMIT_EXCEEDED = "BOOKING_LIMIT_EXCEEDED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    PAYMENT_PROCESSING_ERROR = "PAYMENT_PROCESSING_ERROR"
    
    # Show errors
    SHOW_NOT_FOUND = "SHOW_NOT_FOUND"
    SHOW_CANCELLED = "SHOW_CANCELLED"
    SHOW_TIME_CONFLICT = "SHOW_TIME_CONFLICT"
    SHOW_CAPACITY_EXCEEDED = "SHOW_CAPACITY_EXCEEDED"
    
    # Screen/Multiplex errors
    SCREEN_NOT_FOUND = "SCREEN_NOT_FOUND"
    MULTIPLEX_OWNERSHIP_REQUIRED = "MULTIPLEX_OWNERSHIP_REQUIRED"
    SCREEN_CAPACITY_EXCEEDED = "SCREEN_CAPACITY_EXCEEDED"
    SEAT_CONFIGURATION_CONFLICT = "SEAT_CONFIGURATION_CONFLICT"
    SEAT_PRICING_ERROR = "SEAT_PRICING_ERROR"
    
    # Rate limiting
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    WS_RATE_LIMIT = "WS_RATE_LIMIT"
    
    # Authentication/Authorization
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    ACCOUNT_NOT_APPROVED = "ACCOUNT_NOT_APPROVED"
    
    # Resources
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    RESOURCE_CONFLICT = "RESOURCE_CONFLICT"
    RESOURCE_GONE = "RESOURCE_GONE"
    
    # System errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    DATABASE_ERROR = "DATABASE_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    
    # Business logic
    SHOW_NOT_ACTIVE = "SHOW_NOT_ACTIVE"
    INVALID_TIME_SLOT = "INVALID_TIME_SLOT"
    
    # Concurrency
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    DEADLOCK = "DEADLOCK"
    TRANSACTION_TIMEOUT = "TRANSACTION_TIMEOUT"
    
    # WebSocket
    WEBSOCKET_ERROR = "WEBSOCKET_ERROR"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    WS_INVALID_MESSAGE = "WS_INVALID_MESSAGE"


# ============================================================================
# EXCEPTION CLASSES
# ============================================================================

class BookingError(HTTPException):
    """Base exception for booking-related errors."""
    
    def __init__(
        self,
        error_code: ErrorCode,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict[str, Any] | None = None
    ):
        self.error_code = error_code
        self.timestamp = datetime.utcnow()
        super().__init__(
            status_code=status_code,
            detail={
                "error": message,
                "error_code": error_code.value,
                "details": details or {},
                "timestamp": self.timestamp.isoformat()
            }
        )


class SeatNotAvailableError(BookingError):
    """Raised when one or more seats are not available for locking."""
    
    def __init__(self, unavailable_seats: list[str]):
        super().__init__(
            error_code=ErrorCode.SEAT_NOT_AVAILABLE,
            message="Seats not available",
            status_code=status.HTTP_409_CONFLICT,
            details={"unavailable_seats": unavailable_seats}
        )


class SeatAlreadyExistsError(BookingError):
    """Raised when attempting to create seats that already exist."""
    
    def __init__(self, screen_id: str, existing_seat_count: int):
        super().__init__(
            error_code=ErrorCode.SEATS_ALREADY_EXIST,
            message="Seats already configured for this screen",
            status_code=status.HTTP_409_CONFLICT,
            details={
                "screen_id": screen_id,
                "existing_seat_count": existing_seat_count
            }
        )


class SeatHasFutureBookingsError(BookingError):
    """Raised when attempting to delete a seat with future bookings."""
    
    def __init__(self, seat_id: str, seat_identifier: str, future_booking_count: int):
        super().__init__(
            error_code=ErrorCode.SEAT_HAS_FUTURE_BOOKINGS,
            message="Seat has future bookings",
            status_code=status.HTTP_409_CONFLICT,
            details={
                "seat_id": seat_id,
                "seat_identifier": seat_identifier,
                "future_booking_count": future_booking_count
            }
        )


class SeatLockExpiredError(BookingError):
    """Raised when seat locks have expired."""
    
    def __init__(self, expired_seats: list[str]):
        super().__init__(
            error_code=ErrorCode.SEAT_LOCK_EXPIRED,
            message="Seat locks have expired",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"expired_seats": expired_seats}
        )


class InvalidSeatSelectionError(BookingError):
    """Raised when seat selection is invalid for booking."""
    
    def __init__(self, details: str, invalid_seats: list[str] | None = None):
        super().__init__(
            error_code=ErrorCode.INVALID_SEAT_SELECTION,
            message="Invalid seat selection",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={
                "details": details,
                "invalid_seats": invalid_seats or []
            }
        )


class InvalidSeatTypeError(BookingError):
    """Raised when an invalid seat type is provided."""
    
    def __init__(self, provided_type: str):
        super().__init__(
            error_code=ErrorCode.INVALID_SEAT_TYPE,
            message="Invalid seat type",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={
                "provided_type": provided_type,
                "valid_types": [t.value for t in SeatType]
            }
        )


class InvalidSeatLayoutError(BookingError):
    """Raised when seat layout configuration is invalid."""
    
    def __init__(
        self,
        details: str,
        invalid_rows: list[str] | None = None,
        invalid_columns: list[int] | None = None
    ):
        super().__init__(
            error_code=ErrorCode.INVALID_SEAT_LAYOUT,
            message="Invalid seat layout",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={
                "details": details,
                "invalid_rows": invalid_rows,
                "invalid_columns": invalid_columns
            }
        )


class BookingNotFoundError(BookingError):
    """Raised when a booking is not found."""
    
    def __init__(self, booking_id: str):
        super().__init__(
            error_code=ErrorCode.BOOKING_NOT_FOUND,
            message="Booking not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"booking_id": booking_id}
        )


class BookingNotOwnedError(BookingError):
    """Raised when user attempts to access a booking they don't own."""
    
    def __init__(self, booking_id: str):
        super().__init__(
            error_code=ErrorCode.BOOKING_NOT_OWNED,
            message="Booking not owned by user",
            status_code=status.HTTP_403_FORBIDDEN,
            details={"booking_id": booking_id}
        )


class BookingCannotBeCancelledError(BookingError):
    """Raised when a booking cannot be cancelled."""
    
    def __init__(self, booking_id: str, reason: str):
        super().__init__(
            error_code=ErrorCode.BOOKING_CANNOT_BE_CANCELLED,
            message="Booking cannot be cancelled",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={
                "booking_id": booking_id,
                "reason": reason
            }
        )


class PaymentFailedError(BookingError):
    """Raised when payment processing fails."""
    
    def __init__(self, reason: str, payment_reference: str | None = None):
        super().__init__(
            error_code=ErrorCode.PAYMENT_FAILED,
            message="Payment failed",
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            details={
                "reason": reason,
                "payment_reference": payment_reference
            }
        )


class RateLimitExceededError(BookingError):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, retry_after_seconds: int, limit: int = 10, window_seconds: int = 60):
        super().__init__(
            error_code=ErrorCode.RATE_LIMIT_EXCEEDED,
            message="Rate limit exceeded",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details={
                "retry_after_seconds": retry_after_seconds,
                "limit": limit,
                "window_seconds": window_seconds
            }
        )


class UnauthorizedError(BookingError):
    """Raised when authentication is required or invalid."""
    
    def __init__(self, details: str = "Invalid or missing authentication token"):
        super().__init__(
            error_code=ErrorCode.UNAUTHORIZED,
            message="Unauthorized",
            status_code=status.HTTP_401_UNAUTHORIZED,
            details={"details": details}
        )


class ForbiddenError(BookingError):
    """Raised when user lacks required permissions."""
    
    def __init__(self, details: str = "Insufficient permissions", required_role: str | None = None):
        super().__init__(
            error_code=ErrorCode.FORBIDDEN,
            message="Forbidden",
            status_code=status.HTTP_403_FORBIDDEN,
            details={
                "details": details,
                "required_role": required_role
            }
        )


class AccountNotApprovedError(BookingError):
    """Raised when account is not approved."""
    
    def __init__(self, approval_status: str):
        super().__init__(
            error_code=ErrorCode.ACCOUNT_NOT_APPROVED,
            message="Account not approved",
            status_code=status.HTTP_403_FORBIDDEN,
            details={
                "details": "Your account is pending approval",
                "approval_status": approval_status
            }
        )


class ResourceNotFoundError(BookingError):
    """Raised when a resource is not found."""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            error_code=ErrorCode.RESOURCE_NOT_FOUND,
            message="Resource not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )


class ResourceConflictError(BookingError):
    """Raised when a resource conflict occurs."""
    
    def __init__(self, details: str, conflicting_resource: str | None = None):
        super().__init__(
            error_code=ErrorCode.RESOURCE_CONFLICT,
            message="Resource conflict",
            status_code=status.HTTP_409_CONFLICT,
            details={
                "details": details,
                "conflicting_resource": conflicting_resource
            }
        )


class ShowNotFoundError(BookingError):
    """Raised when a show is not found."""
    
    def __init__(self, show_id: str):
        super().__init__(
            error_code=ErrorCode.SHOW_NOT_FOUND,
            message="Show not found",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"show_id": show_id}
        )


class ShowNotActiveError(BookingError):
    """Raised when a show is not active."""
    
    def __init__(self, show_id: str, show_status: str, details: str):
        super().__init__(
            error_code=ErrorCode.SHOW_NOT_ACTIVE,
            message="Show not active",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={
                "show_id": show_id,
                "show_status": show_status,
                "details": details
            }
        )


class ConcurrencyError(BookingError):
    """Raised when a concurrency conflict occurs."""
    
    def __init__(self, resource_type: str, resource_id: str):
        super().__init__(
            error_code=ErrorCode.CONCURRENCY_CONFLICT,
            message="Concurrency conflict",
            status_code=status.HTTP_409_CONFLICT,
            details={
                "details": "Resource was modified by another request",
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )


class DatabaseError(BookingError):
    """Raised when a database error occurs."""
    
    def __init__(self, details: str = "Database operation failed", operation: str | None = None):
        super().__init__(
            error_code=ErrorCode.DATABASE_ERROR,
            message="Database error",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={
                "details": details,
                "operation": operation
            }
        )


class InternalServerError(BookingError):
    """Raised for internal server errors."""
    
    def __init__(self, details: str = "An unexpected error occurred", error_id: str | None = None):
        super().__init__(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="Internal server error",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={
                "details": details,
                "error_id": error_id
            }
        )


class ServiceUnavailableError(BookingError):
    """Raised when service is unavailable."""
    
    def __init__(self, retry_after_seconds: int | None = None):
        super().__init__(
            error_code=ErrorCode.SERVICE_UNAVAILABLE,
            message="Service unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details={
                "details": "Service is temporarily unavailable",
                "retry_after_seconds": retry_after_seconds
            }
        )


# ============================================================================
# ERROR CODE CONSTANTS (Legacy - kept for backward compatibility)
# ============================================================================

class ErrorCodes:
    """Standard error codes for the seat booking system."""
    
    # Validation errors
    VALIDATION_FAILED = "VALIDATION_FAILED"
    INVALID_INPUT = "INVALID_INPUT"
    MISSING_FIELD = "MISSING_FIELD"
    
    # Seat errors
    SEAT_NOT_AVAILABLE = "SEAT_NOT_AVAILABLE"
    SEAT_ALREADY_EXISTS = "SEAT_ALREADY_EXISTS"
    SEAT_HAS_BOOKINGS = "SEAT_HAS_BOOKINGS"
    SEAT_LOCK_EXPIRED = "SEAT_LOCK_EXPIRED"
    INVALID_SEAT_SELECTION = "INVALID_SEAT_SELECTION"
    INVALID_SEAT_LAYOUT = "INVALID_SEAT_LAYOUT"
    INVALID_SEAT_TYPE = "INVALID_SEAT_TYPE"
    SEAT_UNDER_MAINTENANCE = "SEAT_UNDER_MAINTENANCE"
    
    # Booking errors
    BOOKING_NOT_FOUND = "BOOKING_NOT_FOUND"
    BOOKING_NOT_OWNED = "BOOKING_NOT_OWNED"
    BOOKING_CANNOT_CANCEL = "BOOKING_CANNOT_CANCEL"
    BOOKING_TIMEOUT = "BOOKING_TIMEOUT"
    BOOKING_LIMIT_EXCEEDED = "BOOKING_LIMIT_EXCEEDED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    PAYMENT_PROCESSING_ERROR = "PAYMENT_PROCESSING_ERROR"
    
    # Show errors
    SHOW_NOT_FOUND = "SHOW_NOT_FOUND"
    SHOW_CANCELLED = "SHOW_CANCELLED"
    SHOW_TIME_CONFLICT = "SHOW_TIME_CONFLICT"
    SHOW_CAPACITY_EXCEEDED = "SHOW_CAPACITY_EXCEEDED"
    
    # Screen/Multiplex errors
    SCREEN_NOT_FOUND = "SCREEN_NOT_FOUND"
    MULTIPLEX_OWNERSHIP_REQUIRED = "MULTIPLEX_OWNERSHIP_REQUIRED"
    SCREEN_CAPACITY_EXCEEDED = "SCREEN_CAPACITY_EXCEEDED"
    SEAT_CONFIGURATION_CONFLICT = "SEAT_CONFIGURATION_CONFLICT"
    SEAT_PRICING_ERROR = "SEAT_PRICING_ERROR"
    
    # Rate limiting
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"
    TOO_MANY_REQUESTS = "TOO_MANY_REQUESTS"
    WS_RATE_LIMIT = "WS_RATE_LIMIT"
    
    # Authentication/Authorization
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"
    ACCOUNT_NOT_APPROVED = "ACCOUNT_NOT_APPROVED"
    
    # Resources
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    RESOURCE_CONFLICT = "RESOURCE_CONFLICT"
    RESOURCE_GONE = "RESOURCE_GONE"
    
    # System errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    DATABASE_ERROR = "DATABASE_ERROR"
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    
    # Business logic
    SHOW_NOT_ACTIVE = "SHOW_NOT_ACTIVE"
    INVALID_TIME_SLOT = "INVALID_TIME_SLOT"
    
    # Concurrency
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    DEADLOCK = "DEADLOCK"
    TRANSACTION_TIMEOUT = "TRANSACTION_TIMEOUT"
    
    # WebSocket
    WEBSOCKET_ERROR = "WEBSOCKET_ERROR"
    CONNECTION_ERROR = "CONNECTION_ERROR"
    WS_INVALID_MESSAGE = "WS_INVALID_MESSAGE"