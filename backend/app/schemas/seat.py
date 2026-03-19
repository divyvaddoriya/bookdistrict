"""Pydantic schemas for seat management APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator

from app.core.enums import SeatStatus, SeatType


# ============================================================================
# SEAT CONFIGURATION SCHEMAS (Multiplex Owner APIs)
# ============================================================================

class GenerateSeatsRequest(BaseModel):
    """Request schema for generating seat layout for a screen."""
    row_labels: list[str] = Field(
        min_length=1,
        max_length=20,
        description="Row identifiers (e.g., ['A', 'B', 'C'])"
    )
    column_count: int = Field(
        ge=1,
        le=50,
        description="Number of columns per row"
    )
    default_seat_type: SeatType = Field(
        default=SeatType.REGULAR,
        description="Default seat type for all generated seats"
    )

    @field_validator("row_labels")
    @classmethod
    def validate_row_labels(cls, v: list[str]) -> list[str]:
        """Validate row labels are alphanumeric and unique."""
        if not v:
            raise ValueError("At least one row label is required")
        
        seen = set()
        for label in v:
            if not label.strip():
                raise ValueError("Row labels cannot be empty")
            if len(label.strip()) > 10:
                raise ValueError("Row labels must be 10 characters or less")
            if not label.strip().replace(" ", "").isalnum():
                raise ValueError("Row labels must be alphanumeric")
            if label.strip().upper() in seen:
                raise ValueError(f"Duplicate row label: {label}")
            seen.add(label.strip().upper())
        
        return [label.strip().upper() for label in v]


class GenerateSeatsResponse(BaseModel):
    """Response schema for seat generation."""
    screen_id: str
    seats_created: int
    message: str


class SeatResponse(BaseModel):
    """Response schema for individual seat information."""
    id: str
    screen_id: str
    row_label: str
    column_number: int
    seat_type: SeatType
    seat_identifier: str
    created_at: datetime


class ScreenSeatsResponse(BaseModel):
    """Response schema for all seats in a screen."""
    screen_id: str
    seats: list[SeatResponse]


class UpdateSeatTypeRequest(BaseModel):
    """Request schema for updating seat type."""
    seat_type: SeatType


class SeatPricingItem(BaseModel):
    """Individual seat pricing configuration."""
    seat_type: SeatType
    price_cents: int = Field(ge=0, description="Price in cents")


class SetScreenPricingRequest(BaseModel):
    """Request schema for setting screen pricing."""
    pricing: list[SeatPricingItem] = Field(
        min_length=1,
        description="Pricing for different seat types"
    )

    @field_validator("pricing")
    @classmethod
    def validate_unique_seat_types(cls, v: list[SeatPricingItem]) -> list[SeatPricingItem]:
        """Ensure each seat type appears only once."""
        seat_types = [item.seat_type for item in v]
        if len(seat_types) != len(set(seat_types)):
            raise ValueError("Each seat type can only appear once in pricing")
        return v


class SetScreenPricingResponse(BaseModel):
    """Response schema for setting screen pricing."""
    screen_id: str
    pricing_updated: bool


# ============================================================================
# SEAT AVAILABILITY SCHEMAS (User APIs)
# ============================================================================

class SeatWithStatusResponse(BaseModel):
    """Response schema for seat with availability status."""
    id: str  # seat_show_id
    seat_id: str
    row_label: str
    column_number: int
    seat_type: SeatType
    seat_identifier: str
    status: SeatStatus
    price_cents: int
    locked_by_current_user: bool = False


class AvailabilitySummary(BaseModel):
    """Summary of seat availability for a show."""
    total_seats: int
    available: int
    locked: int
    booked: int


class ShowSeatsResponse(BaseModel):
    """Response schema for show seat availability."""
    show_id: str
    screen_id: str
    seats: list[SeatWithStatusResponse]
    summary: AvailabilitySummary


# ============================================================================
# SEAT LOCKING SCHEMAS
# ============================================================================

class LockSeatsRequest(BaseModel):
    """Request schema for locking seats."""
    seat_ids: list[str] = Field(
        min_length=1,
        max_length=10,
        description="List of seat IDs to lock"
    )


class LockedSeatInfo(BaseModel):
    """Information about a locked seat."""
    seat_show_id: str
    seat_identifier: str
    lock_expires_at: datetime


class LockSeatsResponse(BaseModel):
    """Response schema for seat locking."""
    locked_seats: list[LockedSeatInfo]
    lock_duration_seconds: int = 300


class UnlockSeatsRequest(BaseModel):
    """Request schema for unlocking seats."""
    seat_ids: list[str] = Field(
        min_length=1,
        description="List of seat IDs to unlock"
    )


class UnlockSeatsResponse(BaseModel):
    """Response schema for seat unlocking."""
    unlocked_seats: list[str]  # seat identifiers
    message: str


class LockedSeatResponse(BaseModel):
    """Response schema for user's locked seats."""
    seat_show_id: str
    seat_identifier: str
    lock_expires_at: datetime
    seconds_remaining: int


class MyLockedSeatsResponse(BaseModel):
    """Response schema for user's locked seats in a show."""
    locked_seats: list[LockedSeatResponse]


# ============================================================================
# WEBSOCKET SCHEMAS
# ============================================================================

class SeatUpdate(BaseModel):
    """WebSocket seat update message."""
    seat_show_id: str
    seat_identifier: str
    previous_status: SeatStatus
    new_status: SeatStatus
    locked_by_current_user: bool = False
    timestamp: datetime


class WebSocketSeatUpdateMessage(BaseModel):
    """WebSocket message for seat status updates."""
    type: str = "seat_update"
    show_id: str
    updates: list[SeatUpdate]


class WebSocketBulkUpdateMessage(BaseModel):
    """WebSocket message for bulk updates (e.g., lock expiry)."""
    type: str = "bulk_update"
    show_id: str
    updates: list[SeatUpdate]
    reason: str


class WebSocketSubscribeMessage(BaseModel):
    """WebSocket subscribe message."""
    type: str = "subscribe"
    show_id: str


class WebSocketSubscribedResponse(BaseModel):
    """WebSocket subscribed confirmation."""
    type: str = "subscribed"
    show_id: str
    connection_id: str


class WebSocketErrorMessage(BaseModel):
    """WebSocket error message."""
    type: str = "error"
    code: str
    message: str
    timestamp: datetime


class WebSocketPingMessage(BaseModel):
    """WebSocket ping message."""
    type: str = "ping"
    timestamp: datetime


class WebSocketPongMessage(BaseModel):
    """WebSocket pong response."""
    type: str = "pong"
    timestamp: datetime


# ============================================================================
# ADMIN/ANALYTICS SCHEMAS
# ============================================================================

class ShowOccupancyResponse(BaseModel):
    """Response schema for show occupancy statistics."""
    show_id: str
    total_seats: int
    booked_seats: int
    locked_seats: int
    available_seats: int
    occupancy_percentage: float
    revenue_cents: int


class AuditLogEntry(BaseModel):
    """Audit log entry information."""
    id: str
    seat_show_id: str
    user_id: str | None
    action: str
    previous_status: str | None
    new_status: str | None
    metadata: dict[str, Any] | None
    created_at: datetime


class PaginationInfo(BaseModel):
    """Pagination information."""
    page: int
    per_page: int
    total: int


class AuditLogsResponse(BaseModel):
    """Response schema for audit logs."""
    logs: list[AuditLogEntry]
    pagination: PaginationInfo


# ============================================================================
# ADDITIONAL REQUEST/RESPONSE SCHEMAS FOR TASK 2.2
# ============================================================================

class SeatLayoutValidationRequest(BaseModel):
    """Request schema for validating seat layout configuration."""
    row_labels: list[str] = Field(
        min_length=1,
        max_length=20,
        description="Row identifiers to validate"
    )
    column_count: int = Field(
        ge=1,
        le=50,
        description="Number of columns to validate"
    )

    @field_validator("row_labels")
    @classmethod
    def validate_row_labels(cls, v: list[str]) -> list[str]:
        """Validate row labels format and uniqueness."""
        if not v:
            raise ValueError("At least one row label is required")
        
        seen = set()
        validated_labels = []
        
        for label in v:
            clean_label = label.strip().upper()
            if not clean_label:
                raise ValueError("Row labels cannot be empty")
            if len(clean_label) > 10:
                raise ValueError("Row labels must be 10 characters or less")
            if not clean_label.replace(" ", "").isalnum():
                raise ValueError("Row labels must contain only alphanumeric characters")
            if clean_label in seen:
                raise ValueError(f"Duplicate row label: {label}")
            
            seen.add(clean_label)
            validated_labels.append(clean_label)
        
        return validated_labels


class SeatLayoutValidationResponse(BaseModel):
    """Response schema for seat layout validation."""
    valid: bool
    total_seats: int
    estimated_rows: int
    estimated_columns: int
    warnings: list[str] = Field(default_factory=list)


class BulkSeatUpdateRequest(BaseModel):
    """Request schema for bulk seat type updates."""
    seat_updates: list[dict[str, Any]] = Field(
        min_length=1,
        description="List of seat updates with seat_id and new seat_type"
    )

    @field_validator("seat_updates")
    @classmethod
    def validate_seat_updates(cls, v: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Validate seat update format."""
        for update in v:
            if "seat_id" not in update:
                raise ValueError("Each update must include seat_id")
            if "seat_type" not in update:
                raise ValueError("Each update must include seat_type")
            if update["seat_type"] not in [t.value for t in SeatType]:
                raise ValueError(f"Invalid seat_type: {update['seat_type']}")
        return v


class BulkSeatUpdateResponse(BaseModel):
    """Response schema for bulk seat updates."""
    updated_seats: int
    failed_updates: list[dict[str, str]] = Field(default_factory=list)
    message: str


class SeatAvailabilityStatsRequest(BaseModel):
    """Request schema for seat availability statistics."""
    show_ids: list[str] = Field(
        min_length=1,
        max_length=50,
        description="List of show IDs to get statistics for"
    )
    include_pricing: bool = Field(
        default=False,
        description="Include pricing breakdown in response"
    )


class ShowAvailabilityStats(BaseModel):
    """Availability statistics for a single show."""
    show_id: str
    total_seats: int
    available_seats: int
    locked_seats: int
    booked_seats: int
    occupancy_percentage: float
    revenue_cents: int | None = None
    pricing_breakdown: dict[str, dict[str, int]] | None = None  # seat_type -> {count, revenue}


class SeatAvailabilityStatsResponse(BaseModel):
    """Response schema for seat availability statistics."""
    shows: list[ShowAvailabilityStats]
    total_shows: int
    generated_at: datetime


class SeatLockBatchRequest(BaseModel):
    """Request schema for batch seat locking across multiple shows."""
    lock_requests: list[dict[str, Any]] = Field(
        min_length=1,
        max_length=10,
        description="List of lock requests with show_id and seat_ids"
    )

    @field_validator("lock_requests")
    @classmethod
    def validate_lock_requests(cls, v: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Validate lock request format."""
        for request in v:
            if "show_id" not in request:
                raise ValueError("Each lock request must include show_id")
            if "seat_ids" not in request:
                raise ValueError("Each lock request must include seat_ids")
            if not isinstance(request["seat_ids"], list):
                raise ValueError("seat_ids must be a list")
            if len(request["seat_ids"]) == 0:
                raise ValueError("seat_ids cannot be empty")
            if len(request["seat_ids"]) > 10:
                raise ValueError("Cannot lock more than 10 seats per show")
        return v


class BatchLockResult(BaseModel):
    """Result for a single show in batch lock operation."""
    show_id: str
    success: bool
    locked_seats: list[LockedSeatInfo] = Field(default_factory=list)
    error_message: str | None = None


class SeatLockBatchResponse(BaseModel):
    """Response schema for batch seat locking."""
    results: list[BatchLockResult]
    total_requests: int
    successful_requests: int
    failed_requests: int


class SeatConfigurationExportRequest(BaseModel):
    """Request schema for exporting seat configuration."""
    screen_ids: list[str] = Field(
        min_length=1,
        description="List of screen IDs to export"
    )
    include_pricing: bool = Field(
        default=True,
        description="Include pricing information in export"
    )
    format: str = Field(
        default="json",
        pattern="^(json|csv)$",
        description="Export format: json or csv"
    )


class SeatConfigurationExportResponse(BaseModel):
    """Response schema for seat configuration export."""
    export_id: str
    download_url: str
    expires_at: datetime
    format: str
    screen_count: int
    total_seats: int


class SeatConfigurationImportRequest(BaseModel):
    """Request schema for importing seat configuration."""
    screen_id: str
    configuration_data: dict[str, Any] = Field(
        description="Seat configuration data to import"
    )
    overwrite_existing: bool = Field(
        default=False,
        description="Whether to overwrite existing seats"
    )

    @field_validator("configuration_data")
    @classmethod
    def validate_configuration_data(cls, v: dict[str, Any]) -> dict[str, Any]:
        """Validate configuration data structure."""
        required_fields = ["seats", "pricing"]
        for field in required_fields:
            if field not in v:
                raise ValueError(f"Configuration data must include {field}")
        
        if not isinstance(v["seats"], list):
            raise ValueError("seats must be a list")
        
        if not isinstance(v["pricing"], list):
            raise ValueError("pricing must be a list")
        
        return v


class SeatConfigurationImportResponse(BaseModel):
    """Response schema for seat configuration import."""
    import_id: str
    screen_id: str
    seats_imported: int
    pricing_rules_imported: int
    warnings: list[str] = Field(default_factory=list)
    success: bool


# ============================================================================
# ERROR RESPONSE SCHEMAS
# ============================================================================

class ErrorDetail(BaseModel):
    """Individual error detail."""
    code: str
    message: str
    field: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response schema."""
    error: str
    details: str | list[ErrorDetail] | None = None
    timestamp: datetime | None = None


class ValidationErrorResponse(BaseModel):
    """Validation error response schema."""
    error: str = "Validation failed"
    details: list[ErrorDetail]
    timestamp: datetime


class SeatNotAvailableErrorResponse(BaseModel):
    """Seat not available error response."""
    error: str = "Seats not available"
    unavailable_seats: list[str]  # seat identifiers
    timestamp: datetime


class RateLimitErrorResponse(BaseModel):
    """Rate limit error response."""
    error: str = "Rate limit exceeded"
    retry_after_seconds: int
    timestamp: datetime


class InvalidSeatSelectionErrorResponse(BaseModel):
    """Invalid seat selection error response."""
    error: str = "Invalid seat selection"
    details: str
    invalid_seats: list[str] | None = None
    timestamp: datetime