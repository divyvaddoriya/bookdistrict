from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field

from app.core.enums import BookingStatus, SeatType


# ============================================================================
# BOOKING SCHEMAS
# ============================================================================

class CreateBookingRequest(BaseModel):
    """Request schema for creating a booking."""
    show_id: str
    seat_show_ids: list[str] = Field(
        min_length=1,
        max_length=10,
        description="List of seat_show IDs to book"
    )
    payment_method: str = Field(
        default="CARD",
        description="Payment method identifier"
    )


class BookedSeatInfo(BaseModel):
    """Information about a booked seat."""
    seat_identifier: str
    seat_type: SeatType
    price_cents: int


class CreateBookingResponse(BaseModel):
    """Response schema for booking creation."""
    booking_id: str
    show_id: str
    status: BookingStatus
    seats: list[BookedSeatInfo]
    total_amount_cents: int
    payment_required: bool = True
    payment_deadline: datetime | None = None
    created_at: datetime


class ConfirmBookingRequest(BaseModel):
    """Request schema for confirming a booking."""
    payment_reference: str = Field(
        min_length=1,
        description="Payment gateway reference"
    )


class ConfirmBookingResponse(BaseModel):
    """Response schema for booking confirmation."""
    booking_id: str
    status: BookingStatus
    confirmation_code: str
    seats: list[str]  # seat identifiers
    total_amount_cents: int
    confirmed_at: datetime


class ShowDetails(BaseModel):
    """Show information for booking details."""
    movie_title: str
    screen_name: str
    start_time: datetime


class BookingDetailResponse(BaseModel):
    """Detailed response schema for booking information."""
    id: str
    user_id: str
    show_id: str
    status: BookingStatus
    total_amount_cents: int
    payment_reference: str | None
    seats: list[BookedSeatInfo]
    show_details: ShowDetails
    created_at: datetime


class BookingSummary(BaseModel):
    """Summary information for booking list."""
    id: str
    show_id: str
    status: BookingStatus
    total_amount_cents: int
    seat_count: int
    show_details: ShowDetails
    created_at: datetime


class PaginationInfo(BaseModel):
    """Pagination information."""
    page: int
    per_page: int
    total: int


class UserBookingsResponse(BaseModel):
    """Response schema for user's booking history."""
    bookings: list[BookingSummary]
    pagination: PaginationInfo


class CancelBookingResponse(BaseModel):
    """Response schema for booking cancellation."""
    booking_id: str
    status: BookingStatus
    refund_amount_cents: int
    refund_reference: str | None
    cancelled_at: datetime


# ============================================================================
# ADDITIONAL BOOKING SCHEMAS FOR TASK 2.2
# ============================================================================

class BookingValidationRequest(BaseModel):
    """Request schema for validating booking before creation."""
    show_id: str
    seat_show_ids: list[str] = Field(
        min_length=1,
        max_length=10,
        description="List of seat_show IDs to validate"
    )


class BookingValidationResponse(BaseModel):
    """Response schema for booking validation."""
    valid: bool
    total_amount_cents: int
    seat_details: list[BookedSeatInfo]
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class BookingSearchRequest(BaseModel):
    """Request schema for searching bookings."""
    user_id: str | None = None
    show_id: str | None = None
    status: BookingStatus | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=20, ge=1, le=100)


class BookingSearchResponse(BaseModel):
    """Response schema for booking search results."""
    bookings: list[BookingSummary]
    pagination: PaginationInfo
    total_amount_cents: int
    filters_applied: dict[str, Any]


class BookingStatsRequest(BaseModel):
    """Request schema for booking statistics."""
    date_from: datetime
    date_to: datetime
    group_by: str = Field(
        default="day",
        pattern="^(hour|day|week|month)$",
        description="Grouping interval for statistics"
    )
    show_ids: list[str] | None = None
    user_ids: list[str] | None = None


class BookingStatsDataPoint(BaseModel):
    """Single data point in booking statistics."""
    period: str  # ISO date string
    booking_count: int
    total_revenue_cents: int
    unique_users: int
    average_booking_size: float


class BookingStatsResponse(BaseModel):
    """Response schema for booking statistics."""
    data_points: list[BookingStatsDataPoint]
    summary: dict[str, Any]
    period_start: datetime
    period_end: datetime
    group_by: str


class BulkBookingCancellationRequest(BaseModel):
    """Request schema for bulk booking cancellation."""
    booking_ids: list[str] = Field(
        min_length=1,
        max_length=50,
        description="List of booking IDs to cancel"
    )
    reason: str = Field(
        min_length=1,
        max_length=500,
        description="Reason for cancellation"
    )
    refund_method: str = Field(
        default="original",
        pattern="^(original|credit|manual)$",
        description="Refund method"
    )


class BulkCancellationResult(BaseModel):
    """Result for a single booking in bulk cancellation."""
    booking_id: str
    success: bool
    refund_amount_cents: int | None = None
    error_message: str | None = None


class BulkBookingCancellationResponse(BaseModel):
    """Response schema for bulk booking cancellation."""
    results: list[BulkCancellationResult]
    total_bookings: int
    successful_cancellations: int
    failed_cancellations: int
    total_refund_amount_cents: int


class BookingReceiptRequest(BaseModel):
    """Request schema for generating booking receipt."""
    booking_id: str
    format: str = Field(
        default="pdf",
        pattern="^(pdf|html|json)$",
        description="Receipt format"
    )
    include_qr_code: bool = Field(
        default=True,
        description="Include QR code for ticket validation"
    )


class BookingReceiptResponse(BaseModel):
    """Response schema for booking receipt."""
    receipt_id: str
    download_url: str
    format: str
    expires_at: datetime
    qr_code_included: bool


class BookingReminderRequest(BaseModel):
    """Request schema for sending booking reminders."""
    booking_ids: list[str] = Field(
        min_length=1,
        description="List of booking IDs to send reminders for"
    )
    reminder_type: str = Field(
        pattern="^(email|sms|push)$",
        description="Type of reminder to send"
    )
    custom_message: str | None = Field(
        default=None,
        max_length=500,
        description="Custom message to include in reminder"
    )


class ReminderResult(BaseModel):
    """Result for a single booking reminder."""
    booking_id: str
    success: bool
    delivery_method: str
    error_message: str | None = None


class BookingReminderResponse(BaseModel):
    """Response schema for booking reminders."""
    results: list[ReminderResult]
    total_reminders: int
    successful_deliveries: int
    failed_deliveries: int


# ============================================================================
# LEGACY SCHEMAS (for backward compatibility)
# ============================================================================

class InitiateBookingRequest(BaseModel):
    """Legacy booking request schema."""
    show_id: str
    seats: list[str] = Field(min_length=1)


class BookingResponse(BaseModel):
    """Legacy booking response schema."""
    id: str
    show_id: str
    status: str
    total_amount_cents: int
    created_at: datetime
    seats: list[str]
