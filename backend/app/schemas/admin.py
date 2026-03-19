"""Pydantic schemas for administrative and analytics APIs."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field

from app.core.enums import BookingStatus, SeatStatus, SeatType
from app.schemas.auth import UserResponse


# ============================================================================
# USER APPROVAL SCHEMAS
# ============================================================================

class ApprovalDecisionRequest(BaseModel):
    """Request schema for approving or rejecting a user."""
    user_id: str = Field(description="ID of the user to approve/reject")


class PendingUsersResponse(BaseModel):
    """Response schema for pending user approvals."""
    users: list[UserResponse]


# ============================================================================
# ADMIN ANALYTICS SCHEMAS
# ============================================================================

class ShowOccupancyRequest(BaseModel):
    """Request schema for show occupancy analytics."""
    show_ids: list[str] = Field(
        min_length=1,
        max_length=100,
        description="List of show IDs to analyze"
    )
    include_revenue: bool = Field(
        default=True,
        description="Include revenue calculations"
    )
    include_seat_breakdown: bool = Field(
        default=False,
        description="Include breakdown by seat type"
    )


class SeatTypeBreakdown(BaseModel):
    """Breakdown of occupancy by seat type."""
    seat_type: SeatType
    total_seats: int
    booked_seats: int
    locked_seats: int
    available_seats: int
    occupancy_percentage: float
    revenue_cents: int


class ShowOccupancyResponse(BaseModel):
    """Response schema for show occupancy statistics."""
    show_id: str
    total_seats: int
    booked_seats: int
    locked_seats: int
    available_seats: int
    occupancy_percentage: float
    revenue_cents: int
    seat_type_breakdown: list[SeatTypeBreakdown] | None = None
    last_updated: datetime


class MultiplexAnalyticsRequest(BaseModel):
    """Request schema for multiplex analytics."""
    multiplex_ids: list[str] = Field(
        min_length=1,
        description="List of multiplex IDs to analyze"
    )
    date_from: datetime
    date_to: datetime
    group_by: str = Field(
        default="day",
        pattern="^(hour|day|week|month)$",
        description="Grouping interval"
    )


class MultiplexPerformanceData(BaseModel):
    """Performance data for a single multiplex."""
    multiplex_id: str
    multiplex_name: str
    total_shows: int
    total_bookings: int
    total_revenue_cents: int
    average_occupancy_percentage: float
    top_performing_screen: str | None = None
    peak_booking_hour: int | None = None


class MultiplexAnalyticsResponse(BaseModel):
    """Response schema for multiplex analytics."""
    multiplexes: list[MultiplexPerformanceData]
    period_start: datetime
    period_end: datetime
    total_revenue_cents: int
    total_bookings: int


class UserBookingPatternRequest(BaseModel):
    """Request schema for user booking pattern analysis."""
    user_ids: list[str] | None = None
    date_from: datetime
    date_to: datetime
    min_bookings: int = Field(
        default=1,
        ge=1,
        description="Minimum number of bookings to include user"
    )


class UserBookingPattern(BaseModel):
    """Booking pattern data for a user."""
    user_id: str
    total_bookings: int
    total_spent_cents: int
    average_booking_size: float
    preferred_seat_types: list[str]
    preferred_show_times: list[str]  # Hour ranges like "18-20"
    booking_frequency_days: float
    last_booking_date: datetime


class UserBookingPatternResponse(BaseModel):
    """Response schema for user booking patterns."""
    users: list[UserBookingPattern]
    total_users_analyzed: int
    period_start: datetime
    period_end: datetime


# ============================================================================
# AUDIT LOG SCHEMAS
# ============================================================================

class AuditLogQueryRequest(BaseModel):
    """Request schema for querying audit logs."""
    show_id: str | None = None
    user_id: str | None = None
    action: str | None = None
    seat_show_id: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=50, ge=1, le=1000)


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
    total_pages: int


class AuditLogsResponse(BaseModel):
    """Response schema for audit logs."""
    logs: list[AuditLogEntry]
    pagination: PaginationInfo
    filters_applied: dict[str, Any]


# ============================================================================
# SYSTEM HEALTH SCHEMAS
# ============================================================================

class SystemHealthRequest(BaseModel):
    """Request schema for system health check."""
    include_database: bool = Field(default=True)
    include_redis: bool = Field(default=True)
    include_websocket: bool = Field(default=True)
    include_background_jobs: bool = Field(default=True)


class ComponentHealth(BaseModel):
    """Health status of a system component."""
    component: str
    status: str  # "healthy", "degraded", "unhealthy"
    response_time_ms: float | None = None
    error_message: str | None = None
    last_check: datetime


class SystemHealthResponse(BaseModel):
    """Response schema for system health."""
    overall_status: str
    components: list[ComponentHealth]
    active_connections: int | None = None
    background_jobs_running: int | None = None
    uptime_seconds: int
    checked_at: datetime


# ============================================================================
# PERFORMANCE MONITORING SCHEMAS
# ============================================================================

class PerformanceMetricsRequest(BaseModel):
    """Request schema for performance metrics."""
    metric_types: list[str] = Field(
        default=["response_time", "throughput", "error_rate"],
        description="Types of metrics to include"
    )
    time_window_minutes: int = Field(
        default=60,
        ge=1,
        le=1440,
        description="Time window for metrics in minutes"
    )


class MetricDataPoint(BaseModel):
    """Single metric data point."""
    timestamp: datetime
    value: float
    unit: str


class PerformanceMetric(BaseModel):
    """Performance metric with data points."""
    metric_type: str
    data_points: list[MetricDataPoint]
    average: float
    min_value: float
    max_value: float
    unit: str


class PerformanceMetricsResponse(BaseModel):
    """Response schema for performance metrics."""
    metrics: list[PerformanceMetric]
    time_window_start: datetime
    time_window_end: datetime
    total_requests: int
    error_count: int


# ============================================================================
# CONFIGURATION MANAGEMENT SCHEMAS
# ============================================================================

class SystemConfigurationRequest(BaseModel):
    """Request schema for system configuration updates."""
    config_updates: dict[str, Any] = Field(
        description="Configuration updates to apply"
    )
    validate_only: bool = Field(
        default=False,
        description="Only validate configuration without applying"
    )


class ConfigurationValidationResult(BaseModel):
    """Result of configuration validation."""
    key: str
    valid: bool
    error_message: str | None = None
    current_value: Any | None = None
    new_value: Any | None = None


class SystemConfigurationResponse(BaseModel):
    """Response schema for system configuration."""
    applied_changes: int
    validation_results: list[ConfigurationValidationResult]
    requires_restart: bool
    success: bool


# ============================================================================
# BULK OPERATIONS SCHEMAS
# ============================================================================

class BulkOperationRequest(BaseModel):
    """Request schema for bulk operations."""
    operation_type: str = Field(
        pattern="^(cancel_bookings|update_seats|release_locks|send_notifications)$",
        description="Type of bulk operation"
    )
    target_ids: list[str] = Field(
        min_length=1,
        max_length=1000,
        description="List of target IDs for the operation"
    )
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Operation-specific parameters"
    )
    dry_run: bool = Field(
        default=False,
        description="Perform validation only without executing"
    )


class BulkOperationResult(BaseModel):
    """Result for a single item in bulk operation."""
    target_id: str
    success: bool
    error_message: str | None = None
    result_data: dict[str, Any] | None = None


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations."""
    operation_id: str
    operation_type: str
    total_items: int
    successful_items: int
    failed_items: int
    results: list[BulkOperationResult]
    execution_time_seconds: float
    dry_run: bool


# ============================================================================
# REPORTING SCHEMAS
# ============================================================================

class ReportGenerationRequest(BaseModel):
    """Request schema for report generation."""
    report_type: str = Field(
        pattern="^(occupancy|revenue|user_activity|system_performance)$",
        description="Type of report to generate"
    )
    date_from: datetime
    date_to: datetime
    format: str = Field(
        default="pdf",
        pattern="^(pdf|csv|json|excel)$",
        description="Report format"
    )
    filters: dict[str, Any] = Field(
        default_factory=dict,
        description="Report-specific filters"
    )
    email_recipients: list[str] = Field(
        default_factory=list,
        description="Email addresses to send report to"
    )


class ReportGenerationResponse(BaseModel):
    """Response schema for report generation."""
    report_id: str
    report_type: str
    status: str  # "generating", "completed", "failed"
    download_url: str | None = None
    expires_at: datetime | None = None
    estimated_completion: datetime | None = None
    created_at: datetime


class ReportStatusResponse(BaseModel):
    """Response schema for report status check."""
    report_id: str
    status: str
    progress_percentage: int
    download_url: str | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None