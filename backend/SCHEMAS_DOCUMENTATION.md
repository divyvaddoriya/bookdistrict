# Pydantic Schemas Documentation

This document provides an overview of all Pydantic schemas implemented for the Complete Seat Booking System API.

## Overview

The schemas are organized into several modules:

- **seat.py**: Seat configuration, availability, and locking schemas
- **booking.py**: Booking creation, confirmation, and management schemas  
- **errors.py**: Comprehensive error response schemas with error codes
- **admin.py**: Administrative and analytics schemas
- **validation.py**: Data validation and integrity check schemas

## Schema Categories

### 1. Seat Configuration Schemas (`seat.py`)

#### Core Seat Management
- `GenerateSeatsRequest`: Generate seat layout for a screen
- `GenerateSeatsResponse`: Response for seat generation
- `SeatResponse`: Individual seat information
- `ScreenSeatsResponse`: All seats in a screen
- `UpdateSeatTypeRequest`: Update seat type
- `SetScreenPricingRequest`: Configure seat pricing

#### Seat Availability
- `SeatWithStatusResponse`: Seat with availability status
- `ShowSeatsResponse`: All seats for a show with availability
- `AvailabilitySummary`: Seat availability statistics

#### Seat Locking
- `LockSeatsRequest`: Lock seats for booking
- `LockSeatsResponse`: Locked seat information
- `UnlockSeatsRequest`: Unlock seats
- `MyLockedSeatsResponse`: User's locked seats

#### Advanced Seat Operations
- `SeatLayoutValidationRequest`: Validate seat layout before generation
- `BulkSeatUpdateRequest`: Update multiple seats at once
- `SeatAvailabilityStatsRequest`: Get availability statistics
- `SeatLockBatchRequest`: Batch seat locking across shows
- `SeatConfigurationExportRequest`: Export seat configurations
- `SeatConfigurationImportRequest`: Import seat configurations

### 2. Booking Schemas (`booking.py`)

#### Core Booking Operations
- `CreateBookingRequest`: Create a new booking
- `CreateBookingResponse`: Booking creation response
- `ConfirmBookingRequest`: Confirm booking after payment
- `ConfirmBookingResponse`: Booking confirmation response
- `CancelBookingResponse`: Booking cancellation response

#### Booking Information
- `BookingDetailResponse`: Detailed booking information
- `UserBookingsResponse`: User's booking history
- `BookingSummary`: Summary booking information

#### Advanced Booking Operations
- `BookingValidationRequest`: Validate booking before creation
- `BookingSearchRequest`: Search bookings with filters
- `BookingStatsRequest`: Booking statistics
- `BulkBookingCancellationRequest`: Cancel multiple bookings
- `BookingReceiptRequest`: Generate booking receipts
- `BookingReminderRequest`: Send booking reminders

### 3. Error Response Schemas (`errors.py`)

#### Base Error Types
- `BaseErrorResponse`: Standard error response format
- `ValidationErrorResponse`: Validation error details
- `ErrorDetail`: Individual error information

#### Seat-Specific Errors
- `SeatNotAvailableErrorResponse`: Seat unavailability errors
- `SeatAlreadyExistsErrorResponse`: Duplicate seat errors
- `SeatLockExpiredErrorResponse`: Lock expiration errors
- `SeatLayoutErrorResponse`: Layout configuration errors
- `SeatTypeErrorResponse`: Invalid seat type errors

#### Booking-Specific Errors
- `BookingNotFoundErrorResponse`: Booking not found
- `BookingCannotBeCancelledErrorResponse`: Cancellation restrictions
- `PaymentFailedErrorResponse`: Payment processing errors
- `BookingTimeoutErrorResponse`: Booking timeout errors

#### System Errors
- `RateLimitErrorResponse`: Rate limiting errors
- `UnauthorizedErrorResponse`: Authentication errors
- `InternalServerErrorResponse`: System errors
- `WebSocketErrorResponse`: WebSocket connection errors

#### Error Codes
- `ErrorCodes`: Comprehensive error code constants for all error types

### 4. Administrative Schemas (`admin.py`)

#### Analytics and Reporting
- `ShowOccupancyRequest`: Show occupancy analytics
- `MultiplexAnalyticsRequest`: Multiplex performance analytics
- `UserBookingPatternRequest`: User behavior analysis

#### System Management
- `SystemHealthRequest`: System health checks
- `PerformanceMetricsRequest`: Performance monitoring
- `SystemConfigurationRequest`: Configuration management

#### Audit and Logging
- `AuditLogQueryRequest`: Query audit logs
- `AuditLogEntry`: Audit log information

#### Bulk Operations
- `BulkOperationRequest`: Bulk administrative operations
- `ReportGenerationRequest`: Generate system reports

### 5. Validation Schemas (`validation.py`)

#### Data Integrity
- `SeatIntegrityCheckRequest`: Check seat data integrity
- `BookingConsistencyCheckRequest`: Validate booking consistency
- `SystemValidationRequest`: System-wide validation

#### Business Rules
- `BusinessRuleValidationRequest`: Validate business rules
- `BusinessRuleViolation`: Business rule violations

#### Performance Validation
- `PerformanceValidationRequest`: Performance testing
- `DataMigrationValidationRequest`: Data migration validation

## Key Features

### 1. Comprehensive Validation
- Field-level validation with custom validators
- Cross-field validation for complex business rules
- Format validation for identifiers and codes
- Range validation for numeric fields

### 2. Error Handling
- Structured error responses with error codes
- Detailed error messages for user feedback
- Categorized errors by domain (seat, booking, system)
- Internationalization-ready error structure

### 3. Extensibility
- Modular schema organization
- Optional fields for backward compatibility
- Flexible validation rules
- Support for future enhancements

### 4. Performance Optimization
- Efficient serialization with Pydantic v2
- Minimal memory footprint with slots=True
- Fast validation with compiled validators
- Optimized for high-throughput APIs

## Usage Examples

### Seat Generation
```python
request = GenerateSeatsRequest(
    row_labels=["A", "B", "C", "D", "E"],
    column_count=10,
    default_seat_type=SeatType.REGULAR
)
```

### Booking Creation
```python
request = CreateBookingRequest(
    show_id="show-123",
    seat_show_ids=["ss-1", "ss-2", "ss-3"],
    payment_method="CARD"
)
```

### Error Response
```python
error = SeatNotAvailableErrorResponse(
    unavailable_seats=["A1", "A2"],
    timestamp=datetime.now()
)
```

### Validation
```python
validation = BookingValidationRequest(
    show_id="show-123",
    seat_show_ids=["ss-1", "ss-2"],
    user_id="user-456"
)
```

## Schema Validation Rules

### Seat Schemas
- Row labels: 1-10 alphanumeric characters, unique
- Column count: 1-50 columns
- Seat IDs: UUID format validation
- Seat types: Must be REGULAR, PREMIUM, or VIP

### Booking Schemas
- Seat limits: 1-10 seats per booking
- Payment methods: Validated against allowed methods
- Booking IDs: UUID format validation
- Timestamps: ISO 8601 format

### Error Schemas
- Error codes: Standardized format (CATEGORY_NUMBER)
- Timestamps: Always included for tracking
- Details: Structured for programmatic handling

## Integration with FastAPI

All schemas are designed for seamless integration with FastAPI:

```python
@app.post("/api/seats/generate", response_model=GenerateSeatsResponse)
async def generate_seats(
    request: GenerateSeatsRequest,
    current_user: User = Depends(get_current_user)
):
    # Implementation
    pass
```

## Testing

The schemas include comprehensive validation that can be tested:

```python
def test_seat_generation():
    # Valid request
    request = GenerateSeatsRequest(
        row_labels=["A", "B"],
        column_count=10
    )
    assert request.row_labels == ["A", "B"]
    
    # Invalid request (should raise ValidationError)
    with pytest.raises(ValidationError):
        GenerateSeatsRequest(
            row_labels=[],  # Empty list not allowed
            column_count=10
        )
```

## Future Enhancements

The schema structure supports future enhancements:

1. **Internationalization**: Error messages can be localized
2. **Versioning**: Schema versioning for API evolution
3. **Custom Validators**: Domain-specific validation rules
4. **Performance Metrics**: Built-in performance tracking
5. **Audit Trails**: Comprehensive change tracking

## Conclusion

The Pydantic schemas provide a robust foundation for the Complete Seat Booking System API, ensuring data integrity, comprehensive error handling, and excellent developer experience through clear validation and documentation.