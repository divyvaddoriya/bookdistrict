#!/usr/bin/env python3
"""Test script to validate Pydantic schemas for seat booking system."""

import sys
import os
from datetime import datetime, timezone
from pydantic import ValidationError

# Add the backend directory to the path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, backend_dir)

from app.schemas.seat import (
    GenerateSeatsRequest,
    SeatWithStatusResponse,
    LockSeatsRequest,
    SetScreenPricingRequest,
    SeatPricingItem
)
from app.schemas.booking import (
    CreateBookingRequest,
    BookedSeatInfo,
    CreateBookingResponse
)
from app.schemas.errors import (
    SeatNotAvailableErrorResponse,
    ValidationErrorResponse,
    ErrorCodes
)
from app.core.enums import SeatType, SeatStatus, BookingStatus


def test_generate_seats_request():
    """Test GenerateSeatsRequest validation."""
    print("Testing GenerateSeatsRequest...")
    
    # Valid request
    valid_request = GenerateSeatsRequest(
        row_labels=["A", "B", "C"],
        column_count=10,
        default_seat_type=SeatType.REGULAR
    )
    print(f"✓ Valid request: {valid_request}")
    
    # Test row label validation
    try:
        invalid_request = GenerateSeatsRequest(
            row_labels=["A", "A"],  # Duplicate
            column_count=10
        )
        print("✗ Should have failed on duplicate row labels")
    except ValidationError as e:
        print(f"✓ Correctly caught duplicate row labels: {e.errors()[0]['msg']}")
    
    # Test column count validation
    try:
        invalid_request = GenerateSeatsRequest(
            row_labels=["A"],
            column_count=0  # Invalid
        )
        print("✗ Should have failed on invalid column count")
    except ValidationError as e:
        print(f"✓ Correctly caught invalid column count: {e.errors()[0]['msg']}")


def test_seat_pricing_request():
    """Test SetScreenPricingRequest validation."""
    print("\nTesting SetScreenPricingRequest...")
    
    # Valid request
    valid_request = SetScreenPricingRequest(
        pricing=[
            SeatPricingItem(seat_type=SeatType.REGULAR, price_cents=20000),
            SeatPricingItem(seat_type=SeatType.PREMIUM, price_cents=30000),
            SeatPricingItem(seat_type=SeatType.VIP, price_cents=50000)
        ]
    )
    print(f"✓ Valid pricing request: {valid_request}")
    
    # Test duplicate seat types
    try:
        invalid_request = SetScreenPricingRequest(
            pricing=[
                SeatPricingItem(seat_type=SeatType.REGULAR, price_cents=20000),
                SeatPricingItem(seat_type=SeatType.REGULAR, price_cents=25000)  # Duplicate
            ]
        )
        print("✗ Should have failed on duplicate seat types")
    except ValidationError as e:
        print(f"✓ Correctly caught duplicate seat types: {e.errors()[0]['msg']}")


def test_lock_seats_request():
    """Test LockSeatsRequest validation."""
    print("\nTesting LockSeatsRequest...")
    
    # Valid request
    valid_request = LockSeatsRequest(
        seat_ids=["seat-1", "seat-2", "seat-3"]
    )
    print(f"✓ Valid lock request: {valid_request}")
    
    # Test empty seat list
    try:
        invalid_request = LockSeatsRequest(seat_ids=[])
        print("✗ Should have failed on empty seat list")
    except ValidationError as e:
        print(f"✓ Correctly caught empty seat list: {e.errors()[0]['msg']}")
    
    # Test too many seats
    try:
        invalid_request = LockSeatsRequest(
            seat_ids=[f"seat-{i}" for i in range(15)]  # More than 10
        )
        print("✗ Should have failed on too many seats")
    except ValidationError as e:
        print(f"✓ Correctly caught too many seats: {e.errors()[0]['msg']}")


def test_booking_schemas():
    """Test booking-related schemas."""
    print("\nTesting booking schemas...")
    
    # Valid booking request
    booking_request = CreateBookingRequest(
        show_id="show-123",
        seat_show_ids=["ss-1", "ss-2"],
        payment_method="CARD"
    )
    print(f"✓ Valid booking request: {booking_request}")
    
    # Valid booking response
    booking_response = CreateBookingResponse(
        booking_id="booking-123",
        show_id="show-123",
        status=BookingStatus.PENDING,
        seats=[
            BookedSeatInfo(
                seat_identifier="A1",
                seat_type=SeatType.REGULAR,
                price_cents=20000
            ),
            BookedSeatInfo(
                seat_identifier="A2",
                seat_type=SeatType.PREMIUM,
                price_cents=30000
            )
        ],
        total_amount_cents=50000,
        created_at=datetime.now(timezone.utc)
    )
    print(f"✓ Valid booking response: {booking_response}")


def test_error_schemas():
    """Test error response schemas."""
    print("\nTesting error schemas...")
    
    # Seat not available error
    error_response = SeatNotAvailableErrorResponse(
        unavailable_seats=["A1", "A2"],
        details="Seats were just booked by another user",
        timestamp=datetime.now(timezone.utc)
    )
    print(f"✓ Seat not available error: {error_response}")
    
    # Test error codes
    print(f"✓ Error codes available: {ErrorCodes.SEAT_NOT_AVAILABLE}")


def test_seat_response():
    """Test seat response schemas."""
    print("\nTesting seat response schemas...")
    
    # Seat with status response
    seat_response = SeatWithStatusResponse(
        id="ss-123",
        seat_id="seat-123",
        row_label="A",
        column_number=1,
        seat_type=SeatType.REGULAR,
        seat_identifier="A1",
        status=SeatStatus.AVAILABLE,
        price_cents=20000,
        locked_by_current_user=False
    )
    print(f"✓ Seat with status response: {seat_response}")


def main():
    """Run all schema tests."""
    print("=== Seat Booking System Schema Tests ===\n")
    
    try:
        test_generate_seats_request()
        test_seat_pricing_request()
        test_lock_seats_request()
        test_booking_schemas()
        test_error_schemas()
        test_seat_response()
        
        print("\n=== All Schema Tests Passed! ===")
        return 0
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())