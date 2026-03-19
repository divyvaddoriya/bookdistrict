"""Tests for error handling system."""

from __future__ import annotations

import pytest
from fastapi import status
from datetime import datetime

from app.schemas.errors import (
    ErrorCode,
    BookingError,
    SeatNotAvailableError,
    SeatAlreadyExistsError,
    SeatLockExpiredError,
    InvalidSeatSelectionError,
    BookingNotFoundError,
    RateLimitExceededError,
    UnauthorizedError,
    ForbiddenError,
)


class TestErrorCodeEnum:
    """Test ErrorCode enum."""
    
    def test_error_code_values(self):
        """Test that error codes have expected values."""
        assert ErrorCode.SEAT_NOT_AVAILABLE == "SEAT_1002"
        assert ErrorCode.BOOKING_NOT_FOUND == "BOOKING_2001"
        assert ErrorCode.RATE_LIMIT_EXCEEDED == "RATE_3001"
        assert ErrorCode.UNAUTHORIZED == "AUTH_4001"
        assert ErrorCode.INTERNAL_ERROR == "SYS_9999"
    
    def test_error_code_is_string(self):
        """Test that error codes are strings."""
        assert isinstance(ErrorCode.SEAT_NOT_AVAILABLE.value, str)


class TestBookingErrorBase:
    """Test BookingError base exception class."""
    
    def test_booking_error_structure(self):
        """Test that BookingError has correct structure."""
        error = BookingError(
            error_code=ErrorCode.INTERNAL_ERROR,
            message="Test error",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={"key": "value"}
        )
        
        assert error.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert error.error_code == ErrorCode.INTERNAL_ERROR
        assert isinstance(error.timestamp, datetime)
        assert "error" in error.detail
        assert "error_code" in error.detail
        assert "details" in error.detail
        assert "timestamp" in error.detail
    
    def test_booking_error_default_status_code(self):
        """Test that BookingError defaults to 400."""
        error = BookingError(
            error_code=ErrorCode.VALIDATION_FAILED,
            message="Validation failed"
        )
        
        assert error.status_code == status.HTTP_400_BAD_REQUEST


class TestSeatErrors:
    """Test seat-related error classes."""
    
    def test_seat_not_available_error(self):
        """Test SeatNotAvailableError."""
        unavailable = ["A1", "A2", "B3"]
        error = SeatNotAvailableError(unavailable)
        
        assert error.status_code == status.HTTP_409_CONFLICT
        assert error.error_code == ErrorCode.SEAT_NOT_AVAILABLE
        assert error.detail["details"]["unavailable_seats"] == unavailable
    
    def test_seat_already_exists_error(self):
        """Test SeatAlreadyExistsError."""
        screen_id = "screen-123"
        count = 50
        error = SeatAlreadyExistsError(screen_id, count)
        
        assert error.status_code == status.HTTP_409_CONFLICT
        assert error.error_code == ErrorCode.SEATS_ALREADY_EXIST
        assert error.detail["details"]["screen_id"] == screen_id
        assert error.detail["details"]["existing_seat_count"] == count
    
    def test_seat_lock_expired_error(self):
        """Test SeatLockExpiredError."""
        expired = ["A1", "B2"]
        error = SeatLockExpiredError(expired)
        
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.error_code == ErrorCode.SEAT_LOCK_EXPIRED
        assert error.detail["details"]["expired_seats"] == expired
    
    def test_invalid_seat_selection_error(self):
        """Test InvalidSeatSelectionError."""
        details = "Seats must be locked by you"
        invalid = ["A1"]
        error = InvalidSeatSelectionError(details, invalid)
        
        assert error.status_code == status.HTTP_400_BAD_REQUEST
        assert error.error_code == ErrorCode.INVALID_SEAT_SELECTION
        assert error.detail["details"]["details"] == details
        assert error.detail["details"]["invalid_seats"] == invalid


class TestBookingErrors:
    """Test booking-related error classes."""
    
    def test_booking_not_found_error(self):
        """Test BookingNotFoundError."""
        booking_id = "booking-123"
        error = BookingNotFoundError(booking_id)
        
        assert error.status_code == status.HTTP_404_NOT_FOUND
        assert error.error_code == ErrorCode.BOOKING_NOT_FOUND
        assert error.detail["details"]["booking_id"] == booking_id


class TestRateLimitError:
    """Test rate limiting error."""
    
    def test_rate_limit_exceeded_error(self):
        """Test RateLimitExceededError."""
        retry_after = 45
        error = RateLimitExceededError(retry_after)
        
        assert error.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        assert error.error_code == ErrorCode.RATE_LIMIT_EXCEEDED
        assert error.detail["details"]["retry_after_seconds"] == retry_after
        assert error.detail["details"]["limit"] == 10
        assert error.detail["details"]["window_seconds"] == 60


class TestAuthErrors:
    """Test authentication/authorization errors."""
    
    def test_unauthorized_error(self):
        """Test UnauthorizedError."""
        error = UnauthorizedError()
        
        assert error.status_code == status.HTTP_401_UNAUTHORIZED
        assert error.error_code == ErrorCode.UNAUTHORIZED
    
    def test_unauthorized_error_custom_details(self):
        """Test UnauthorizedError with custom details."""
        details = "Token expired"
        error = UnauthorizedError(details)
        
        assert error.detail["details"]["details"] == details
    
    def test_forbidden_error(self):
        """Test ForbiddenError."""
        error = ForbiddenError()
        
        assert error.status_code == status.HTTP_403_FORBIDDEN
        assert error.error_code == ErrorCode.FORBIDDEN
    
    def test_forbidden_error_with_role(self):
        """Test ForbiddenError with required role."""
        role = "ADMIN"
        error = ForbiddenError(required_role=role)
        
        assert error.detail["details"]["required_role"] == role


class TestErrorResponseFormat:
    """Test that all errors follow consistent response format."""
    
    def test_error_response_has_required_fields(self):
        """Test that error responses have all required fields."""
        error = SeatNotAvailableError(["A1"])
        
        assert "error" in error.detail
        assert "error_code" in error.detail
        assert "details" in error.detail
        assert "timestamp" in error.detail
    
    def test_error_timestamp_is_iso_format(self):
        """Test that timestamp is in ISO format."""
        error = BookingNotFoundError("booking-123")
        timestamp = error.detail["timestamp"]
        
        # Should be parseable as ISO format
        datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
