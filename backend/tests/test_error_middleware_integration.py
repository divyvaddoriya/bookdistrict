"""Integration tests for error handler middleware."""

from __future__ import annotations

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from app.middleware.error_handler import register_exception_handlers, error_handler_middleware
from app.schemas.errors import (
    ErrorCode,
    SeatNotAvailableError,
    BookingNotFoundError,
    RateLimitExceededError,
)


@pytest.fixture
def test_app():
    """Create a test FastAPI app with error handlers."""
    app = FastAPI()
    
    # Register exception handlers
    register_exception_handlers(app)
    
    # Add error handler middleware
    app.middleware("http")(error_handler_middleware)
    
    # Add test routes
    @app.get("/test/seat-not-available")
    def test_seat_not_available():
        raise SeatNotAvailableError(["A1", "A2"])
    
    @app.get("/test/booking-not-found")
    def test_booking_not_found():
        raise BookingNotFoundError("booking-123")
    
    @app.get("/test/rate-limit")
    def test_rate_limit():
        raise RateLimitExceededError(retry_after_seconds=45)
    
    @app.get("/test/unhandled-exception")
    def test_unhandled_exception():
        raise ValueError("Unexpected error")
    
    @app.get("/test/success")
    def test_success():
        return {"message": "success"}
    
    return app


@pytest.fixture
def client(test_app):
    """Create a test client."""
    return TestClient(test_app)


class TestErrorMiddleware:
    """Test error handler middleware integration."""
    
    def test_seat_not_available_error_response(self, client):
        """Test SeatNotAvailableError returns correct response."""
        response = client.get("/test/seat-not-available")
        
        assert response.status_code == status.HTTP_409_CONFLICT
        data = response.json()
        
        assert "error" in data
        assert "error_code" in data
        assert "details" in data
        assert "timestamp" in data
        
        assert data["error_code"] == ErrorCode.SEAT_NOT_AVAILABLE.value
        assert data["details"]["unavailable_seats"] == ["A1", "A2"]
    
    def test_booking_not_found_error_response(self, client):
        """Test BookingNotFoundError returns correct response."""
        response = client.get("/test/booking-not-found")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        data = response.json()
        
        assert data["error_code"] == ErrorCode.BOOKING_NOT_FOUND.value
        assert data["details"]["booking_id"] == "booking-123"
    
    def test_rate_limit_error_response(self, client):
        """Test RateLimitExceededError returns correct response."""
        response = client.get("/test/rate-limit")
        
        assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS
        data = response.json()
        
        assert data["error_code"] == ErrorCode.RATE_LIMIT_EXCEEDED.value
        assert data["details"]["retry_after_seconds"] == 45
    
    def test_unhandled_exception_response(self, client):
        """Test unhandled exceptions return 500 with error_id."""
        response = client.get("/test/unhandled-exception")
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        data = response.json()
        
        assert data["error_code"] == ErrorCode.INTERNAL_ERROR.value
        assert "error_id" in data["details"]
        assert data["details"]["details"] == "An unexpected error occurred"
    
    def test_successful_request(self, client):
        """Test that successful requests are not affected."""
        response = client.get("/test/success")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["message"] == "success"
    
    def test_error_response_structure(self, client):
        """Test that all error responses follow consistent structure."""
        response = client.get("/test/seat-not-available")
        data = response.json()
        
        # All errors should have these fields
        required_fields = ["error", "error_code", "details", "timestamp"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
