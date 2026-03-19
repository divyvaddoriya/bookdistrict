"""
Integration test script for booking repository methods (Task 3.4).

This script tests the following methods:
- create_booking()
- create_booking_seats()
- update_booking_status()
- get_booking()
- get_booking_with_details()
- get_user_bookings()
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from datetime import datetime, timezone
from app.repositories.repository import Repository
from app.db.database import Database
from app.core.config import Settings
from app.core.enums import BookingStatus, Role, ApprovalStatus


def test_booking_methods():
    """Test all booking repository methods."""
    print("=" * 80)
    print("Testing Booking Repository Methods (Task 3.4)")
    print("=" * 80)
    
    # Initialize database and repository
    from app.core.config import load_settings
    
    settings = load_settings()
    db = Database(settings.database_url)
    repository = Repository(db)
    
    try:
        # Generate unique identifiers for this test run
        import time
        test_id = str(int(time.time() * 1000))
        
        # Setup: Create test user
        print("\n1. Creating test user...")
        user = repository.create_user(
            identifier=f"test_booking_user_{test_id}@example.com",
            full_name="Test Booking User",
            role=Role.USER,
            approval_status=ApprovalStatus.APPROVED,
            password_hash=None,
            now=datetime.now(timezone.utc),
        )
        print(f"   ✓ Created user: {user.id}")
        
        # Setup: Create multiplex owner
        print("\n2. Creating multiplex owner...")
        owner = repository.create_user(
            identifier=f"owner_booking_{test_id}@example.com",
            full_name="Test Owner",
            role=Role.MULTIPLEX_OWNER,
            approval_status=ApprovalStatus.APPROVED,
            password_hash=None,
            now=datetime.now(timezone.utc),
        )
        print(f"   ✓ Created owner: {owner.id}")
        
        # Setup: Create multiplex, screen, seats, movie, and show
        print("\n3. Setting up test show with seats...")
        now = datetime.now(timezone.utc)
        
        multiplex = repository.create_multiplex(
            name="Test Multiplex Booking",
            city="Test City",
            owner_user_id=owner.id,
            now=now,
        )
        print(f"   ✓ Created multiplex: {multiplex.id}")
        
        screen = repository.create_screen(
            multiplex_id=multiplex.id,
            name="Screen 1",
            capacity=50,
            now=now,
        )
        print(f"   ✓ Created screen: {screen.id}")
        
        # Create seats
        seats_data = []
        for row_label in ["A", "B"]:
            for column_number in range(1, 6):
                seats_data.append({
                    "row_label": row_label,
                    "column_number": column_number,
                    "seat_type": "REGULAR"
                })
        
        seats = repository.create_seats(
            screen_id=screen.id,
            seats=seats_data,
        )
        print(f"   ✓ Created {len(seats)} seats")
        
        repository.upsert_seat_pricing(
            screen_id=screen.id,
            seat_type="REGULAR",
            price_cents=20000,
        )
        print(f"   ✓ Set pricing: REGULAR = 20000 cents")
        
        movie = repository.create_movie(
            title="Test Movie Booking",
            description="Test Description",
            duration_minutes=120,
            language="English",
            now=now,
        )
        print(f"   ✓ Created movie: {movie.id}")
        
        show = repository.create_show(
            movie_id=movie.id,
            screen_id=screen.id,
            start_time=now,
            end_time=now,
            base_price_cents=20000,
            now=now,
        )
        print(f"   ✓ Created show: {show.id}")
        
        repository.initialize_seat_shows(show_id=show.id, screen_id=screen.id)
        print(f"   ✓ Initialized seat_shows")
        
        # Test 1: create_booking()
        print("\n4. Testing create_booking()...")
        booking = repository.create_booking(
            user_id=user.id,
            show_id=show.id,
            total_amount_cents=40000,
            status="PENDING",
        )
        assert booking.id is not None
        assert booking.user_id == user.id
        assert booking.show_id == show.id
        assert booking.status == BookingStatus.PENDING
        assert booking.total_amount_cents == 40000
        assert booking.payment_reference is None
        print(f"   ✓ Created booking: {booking.id}")
        print(f"   ✓ Status: {booking.status}")
        print(f"   ✓ Total: {booking.total_amount_cents} cents")
        
        # Test 2: create_booking_seats()
        print("\n5. Testing create_booking_seats()...")
        seat_shows = repository.get_show_seat_shows(show_id=show.id)
        seat_show_ids = [ss.id for ss in seat_shows[:2]]
        prices = {seat_show_ids[0]: 20000, seat_show_ids[1]: 20000}
        
        booking_seats = repository.create_booking_seats(
            booking_id=booking.id,
            seat_show_ids=seat_show_ids,
            prices=prices,
        )
        assert len(booking_seats) == 2
        assert all(bs.booking_id == booking.id for bs in booking_seats)
        assert all(bs.price_cents == 20000 for bs in booking_seats)
        print(f"   ✓ Created {len(booking_seats)} booking_seats")
        print(f"   ✓ Prices: {[bs.price_cents for bs in booking_seats]}")
        
        # Test 3: update_booking_status()
        print("\n6. Testing update_booking_status()...")
        updated_booking = repository.update_booking_status(
            booking_id=booking.id,
            status="CONFIRMED",
            payment_reference="stripe_pi_test123",
        )
        assert updated_booking.status == BookingStatus.CONFIRMED
        assert updated_booking.payment_reference == "stripe_pi_test123"
        print(f"   ✓ Updated status to: {updated_booking.status}")
        print(f"   ✓ Payment reference: {updated_booking.payment_reference}")
        
        # Test 4: get_booking()
        print("\n7. Testing get_booking()...")
        retrieved_booking = repository.get_booking(booking_id=booking.id)
        assert retrieved_booking is not None
        assert retrieved_booking.id == booking.id
        assert retrieved_booking.status == BookingStatus.CONFIRMED
        print(f"   ✓ Retrieved booking: {retrieved_booking.id}")
        print(f"   ✓ Status: {retrieved_booking.status}")
        
        # Test 5: get_booking_with_details()
        print("\n8. Testing get_booking_with_details()...")
        booking_details = repository.get_booking_with_details(booking_id=booking.id)
        assert booking_details is not None
        assert booking_details.id == booking.id
        assert booking_details.movie_title == "Test Movie Booking"
        assert booking_details.screen_name == "Screen 1"
        assert len(booking_details.seats) == 2
        print(f"   ✓ Retrieved booking with details")
        print(f"   ✓ Movie: {booking_details.movie_title}")
        print(f"   ✓ Screen: {booking_details.screen_name}")
        print(f"   ✓ Seats: {len(booking_details.seats)}")
        for seat in booking_details.seats:
            print(f"      - {seat.seat_identifier} ({seat.seat_type}) - {seat.price_cents} cents")
        
        # Test 6: get_user_bookings()
        print("\n9. Testing get_user_bookings()...")
        
        # Create a second booking
        booking2 = repository.create_booking(
            user_id=user.id,
            show_id=show.id,
            total_amount_cents=60000,
            status="PENDING",
        )
        seat_show_ids_2 = [ss.id for ss in seat_shows[2:5]]
        prices_2 = {sid: 20000 for sid in seat_show_ids_2}
        repository.create_booking_seats(
            booking_id=booking2.id,
            seat_show_ids=seat_show_ids_2,
            prices=prices_2,
        )
        print(f"   ✓ Created second booking: {booking2.id}")
        
        # Get all user bookings
        user_bookings = repository.get_user_bookings(
            user_id=user.id,
            limit=20,
            offset=0,
        )
        assert len(user_bookings) == 2
        print(f"   ✓ Retrieved {len(user_bookings)} bookings for user")
        for i, b in enumerate(user_bookings, 1):
            print(f"      {i}. Booking {b.id[:8]}... - {b.status} - {len(b.seats)} seats")
        
        # Test with status filter
        confirmed_bookings = repository.get_user_bookings(
            user_id=user.id,
            status="CONFIRMED",
            limit=20,
            offset=0,
        )
        assert len(confirmed_bookings) == 1
        assert confirmed_bookings[0].status == BookingStatus.CONFIRMED
        print(f"   ✓ Filtered by status CONFIRMED: {len(confirmed_bookings)} bookings")
        
        # Test pagination
        page1 = repository.get_user_bookings(
            user_id=user.id,
            limit=1,
            offset=0,
        )
        page2 = repository.get_user_bookings(
            user_id=user.id,
            limit=1,
            offset=1,
        )
        assert len(page1) == 1
        assert len(page2) == 1
        assert page1[0].id != page2[0].id
        print(f"   ✓ Pagination works correctly")
        
        print("\n" + "=" * 80)
        print("✓ ALL TESTS PASSED!")
        print("=" * 80)
        print("\nTask 3.4 Implementation Summary:")
        print("  ✓ create_booking() - Creates booking records")
        print("  ✓ create_booking_seats() - Creates booking_seats junction records")
        print("  ✓ update_booking_status() - Updates status and payment reference")
        print("  ✓ get_booking() - Retrieves booking by ID")
        print("  ✓ get_booking_with_details() - Retrieves booking with seats and show info")
        print("  ✓ get_user_bookings() - Retrieves user bookings with pagination and filtering")
        print("\nAll requirements 5.1-5.8 and 18.1-18.5 are satisfied.")
        print("=" * 80)
        
        return True
        
    except Exception as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_booking_methods()
    sys.exit(0 if success else 1)
