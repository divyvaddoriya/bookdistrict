"""Pydantic schemas for validation and data integrity checks."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator

from app.core.enums import SeatStatus, SeatType, BookingStatus


# ============================================================================
# SEAT VALIDATION SCHEMAS
# ============================================================================

class SeatLayoutValidationRequest(BaseModel):
    """Request schema for validating seat layout before generation."""
    screen_id: str
    row_labels: list[str] = Field(
        min_length=1,
        max_length=20,
        description="Row identifiers to validate"
    )
    column_count: int = Field(
        ge=1,
        le=50,
        description="Number of columns per row"
    )
    seat_type_distribution: dict[str, int] | None = Field(
        default=None,
        description="Optional distribution of seat types"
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
            if not clean_label.replace(" ", "").replace("-", "").isalnum():
                raise ValueError("Row labels must contain only alphanumeric characters and hyphens")
            if clean_label in seen:
                raise ValueError(f"Duplicate row label: {label}")
            
            seen.add(clean_label)
            validated_labels.append(clean_label)
        
        return validated_labels

    @field_validator("seat_type_distribution")
    @classmethod
    def validate_seat_type_distribution(cls, v: dict[str, int] | None) -> dict[str, int] | None:
        """Validate seat type distribution if provided."""
        if v is None:
            return v
        
        valid_types = {t.value for t in SeatType}
        for seat_type in v.keys():
            if seat_type not in valid_types:
                raise ValueError(f"Invalid seat type: {seat_type}")
        
        if any(count < 0 for count in v.values()):
            raise ValueError("Seat type counts must be non-negative")
        
        return v


class SeatLayoutValidationResponse(BaseModel):
    """Response schema for seat layout validation."""
    valid: bool
    total_seats: int
    estimated_rows: int
    estimated_columns: int
    seat_type_breakdown: dict[str, int]
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class SeatIntegrityCheckRequest(BaseModel):
    """Request schema for seat data integrity check."""
    screen_ids: list[str] = Field(
        min_length=1,
        description="Screen IDs to check"
    )
    check_types: list[str] = Field(
        default=["duplicates", "gaps", "orphans", "pricing"],
        description="Types of integrity checks to perform"
    )
    fix_issues: bool = Field(
        default=False,
        description="Automatically fix detected issues"
    )


class SeatIntegrityIssue(BaseModel):
    """Individual seat integrity issue."""
    issue_type: str
    severity: str  # "error", "warning", "info"
    description: str
    affected_seats: list[str]
    suggested_fix: str | None = None
    auto_fixable: bool = False


class SeatIntegrityCheckResponse(BaseModel):
    """Response schema for seat integrity check."""
    screen_id: str
    total_seats_checked: int
    issues_found: list[SeatIntegrityIssue]
    issues_fixed: int
    overall_status: str  # "healthy", "issues_found", "critical_issues"
    checked_at: datetime


# ============================================================================
# BOOKING VALIDATION SCHEMAS
# ============================================================================

class BookingValidationRequest(BaseModel):
    """Request schema for comprehensive booking validation."""
    show_id: str
    seat_show_ids: list[str] = Field(
        min_length=1,
        max_length=10,
        description="Seat show IDs to validate for booking"
    )
    user_id: str
    payment_method: str | None = None
    promo_code: str | None = None

    @field_validator("seat_show_ids")
    @classmethod
    def validate_seat_show_ids(cls, v: list[str]) -> list[str]:
        """Validate seat show IDs format."""
        if len(set(v)) != len(v):
            raise ValueError("Duplicate seat_show_ids are not allowed")
        return v


class BookingValidationIssue(BaseModel):
    """Individual booking validation issue."""
    issue_type: str
    severity: str
    message: str
    affected_seats: list[str] | None = None
    blocking: bool = True


class BookingValidationResponse(BaseModel):
    """Response schema for booking validation."""
    valid: bool
    total_amount_cents: int
    seat_details: list[dict[str, Any]]
    issues: list[BookingValidationIssue]
    warnings: list[str] = Field(default_factory=list)
    estimated_completion_time: datetime | None = None
    payment_required: bool = True


class BookingConsistencyCheckRequest(BaseModel):
    """Request schema for booking data consistency check."""
    booking_ids: list[str] | None = None
    show_ids: list[str] | None = None
    user_ids: list[str] | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    check_types: list[str] = Field(
        default=["seat_status", "payment_status", "totals", "timestamps"],
        description="Types of consistency checks"
    )


class BookingConsistencyIssue(BaseModel):
    """Booking consistency issue."""
    booking_id: str
    issue_type: str
    description: str
    expected_value: Any | None = None
    actual_value: Any | None = None
    severity: str
    auto_fixable: bool = False


class BookingConsistencyCheckResponse(BaseModel):
    """Response schema for booking consistency check."""
    total_bookings_checked: int
    issues_found: list[BookingConsistencyIssue]
    summary: dict[str, int]  # issue_type -> count
    checked_at: datetime


# ============================================================================
# SHOW VALIDATION SCHEMAS
# ============================================================================

class ShowValidationRequest(BaseModel):
    """Request schema for show validation."""
    show_id: str
    validation_types: list[str] = Field(
        default=["timing", "capacity", "pricing", "seat_availability"],
        description="Types of validation to perform"
    )


class ShowValidationIssue(BaseModel):
    """Show validation issue."""
    issue_type: str
    severity: str
    description: str
    recommendation: str | None = None


class ShowValidationResponse(BaseModel):
    """Response schema for show validation."""
    show_id: str
    valid: bool
    issues: list[ShowValidationIssue]
    capacity_utilization: float
    pricing_consistency: bool
    seat_availability_status: str
    validated_at: datetime


# ============================================================================
# SYSTEM VALIDATION SCHEMAS
# ============================================================================

class SystemValidationRequest(BaseModel):
    """Request schema for system-wide validation."""
    validation_scope: list[str] = Field(
        default=["data_integrity", "business_rules", "performance"],
        description="Scope of system validation"
    )
    include_recommendations: bool = Field(
        default=True,
        description="Include optimization recommendations"
    )
    max_issues_per_type: int = Field(
        default=100,
        ge=1,
        le=1000,
        description="Maximum issues to report per type"
    )


class SystemValidationIssue(BaseModel):
    """System-wide validation issue."""
    category: str
    issue_type: str
    severity: str
    description: str
    affected_resources: list[str]
    impact_assessment: str
    recommended_action: str | None = None
    priority: int = Field(ge=1, le=5)


class SystemValidationResponse(BaseModel):
    """Response schema for system validation."""
    overall_health_score: float  # 0-100
    critical_issues: int
    warning_issues: int
    info_issues: int
    issues: list[SystemValidationIssue]
    recommendations: list[str]
    validation_duration_seconds: float
    validated_at: datetime


# ============================================================================
# BUSINESS RULE VALIDATION SCHEMAS
# ============================================================================

class BusinessRuleValidationRequest(BaseModel):
    """Request schema for business rule validation."""
    rule_categories: list[str] = Field(
        default=["booking_limits", "pricing_rules", "time_constraints", "capacity_rules"],
        description="Categories of business rules to validate"
    )
    entity_type: str | None = Field(
        default=None,
        pattern="^(user|show|booking|seat|multiplex)$",
        description="Specific entity type to validate"
    )
    entity_ids: list[str] | None = None


class BusinessRuleViolation(BaseModel):
    """Business rule violation."""
    rule_name: str
    rule_description: str
    violation_type: str
    affected_entities: list[dict[str, str]]  # entity_type, entity_id
    violation_details: str
    severity: str
    auto_correctable: bool = False


class BusinessRuleValidationResponse(BaseModel):
    """Response schema for business rule validation."""
    rules_checked: int
    violations_found: list[BusinessRuleViolation]
    compliance_score: float  # 0-100
    summary: dict[str, int]  # rule_category -> violation_count
    validated_at: datetime


# ============================================================================
# DATA MIGRATION VALIDATION SCHEMAS
# ============================================================================

class DataMigrationValidationRequest(BaseModel):
    """Request schema for data migration validation."""
    migration_type: str
    source_data_sample: dict[str, Any] | None = None
    validation_rules: list[str] = Field(
        default=["schema_compliance", "data_integrity", "referential_integrity"],
        description="Validation rules to apply"
    )
    batch_size: int = Field(
        default=1000,
        ge=1,
        le=10000,
        description="Batch size for validation"
    )


class DataMigrationValidationIssue(BaseModel):
    """Data migration validation issue."""
    record_id: str | None = None
    field_name: str | None = None
    issue_type: str
    description: str
    expected_format: str | None = None
    actual_value: Any | None = None
    severity: str


class DataMigrationValidationResponse(BaseModel):
    """Response schema for data migration validation."""
    total_records_validated: int
    valid_records: int
    invalid_records: int
    issues: list[DataMigrationValidationIssue]
    validation_summary: dict[str, int]
    migration_ready: bool
    validated_at: datetime


# ============================================================================
# PERFORMANCE VALIDATION SCHEMAS
# ============================================================================

class PerformanceValidationRequest(BaseModel):
    """Request schema for performance validation."""
    test_scenarios: list[str] = Field(
        default=["concurrent_booking", "seat_locking", "websocket_broadcast"],
        description="Performance test scenarios to run"
    )
    load_parameters: dict[str, int] = Field(
        default_factory=lambda: {
            "concurrent_users": 100,
            "test_duration_seconds": 60,
            "ramp_up_seconds": 10
        },
        description="Load test parameters"
    )


class PerformanceTestResult(BaseModel):
    """Performance test result."""
    scenario: str
    average_response_time_ms: float
    max_response_time_ms: float
    min_response_time_ms: float
    throughput_per_second: float
    error_rate_percentage: float
    success_rate_percentage: float


class PerformanceValidationResponse(BaseModel):
    """Response schema for performance validation."""
    test_results: list[PerformanceTestResult]
    overall_performance_score: float  # 0-100
    bottlenecks_identified: list[str]
    recommendations: list[str]
    test_duration_seconds: float
    tested_at: datetime