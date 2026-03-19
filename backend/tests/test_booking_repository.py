"""
Tests for booking repository methods (Task 3.4).

Tests the following methods:
- create_booking()
- create_booking_seats()
- update_booking_status()
- get_booking()
- get_booking_with_details()
- get_user_bookings()
"""

import pytest
from datetime import datetime, timezone
from app.repositories.repository import Repository
from app.db.database import Database
from app.core.enums import BookingStatus, SeatStatus, SeatType
from app.core.config import Settings


@pytest.fixture
def repository(db: Database) -> Repository:
    """Create a repository instance."""
    return Repository(db)


@pytest.fixture
def test_user(repository: Repository):
    """Create a test user."""
    user = repository.create_user(
        identifier="test_booking_user@example.com",
        role="USER",
        approval_status="APPROVED",
        now=datetime.now(timezone.utc),
    )
    return user


@pytest.fixture
def test_multiplex_owner(repository: Repository):
    """Create a test multiplex owner."""
    owner = repository.create_user(
        identifier="owner_booking@example.com",
        role="MULTIPLEX_OWNER",
        approval_status="APPROVED",
        now=datetime.now(timezone.utc),
    )
    return owner


@pytest.fixture
def test_show(repository: Repository, test_multiplex_owner):
    """Create a test show with seats."""
    now = datetime.now(timezone.utc)
    
    # Create multiplex
    multiplex = repository.create_multiplex(
        name="Test Multiplex Booking",
        location="Test Location",
        owner_user_id=test_multiplex_owner.id,
        now=now,
    )
    
    # Create screen
    screen = repository.create_screen(
        multiplex_id=multiplex.id,
        name="Screen 1",
        capacity=50,
        now=now,
    )
    
    # Create seats
    seats = repository.create_seats(
        screen_id=screen.id,
        row_labels=["A", "B"],
        column_count=5,
        default_seat_type="REGULAR",
    )
    
    # Set pricing
    repository.upsert_seat_pricing(
        screen_id=screen.id,
        seat_type="REGULAR",
        price_cents=20000,
    )
    
    # Create movie
    movie = repository.create_movie(
        title="Test Movie Booking",
        description="Test Description",
        duration_minutes=120,
        genre="Action",
        language="English",
        release_date=now.date(),
        poster_url="https://example.com/poster.jpg",
        now=now,
    )
    
    # Create show
    show = repository.create_show(
        movie_id=movie.id,
        screen_id=screen.id,
        start_time=now,
        end_time=now,
        base_price_cents=20000,
        now=now,
    )
    
    # Initialize seat_shows
    repository.initialize_seat_shows(show_id=show.id, screen_id=screen.id)
    
    return {
        "show": show,
        "screen": screen,
        "seats": seats,
        "movie": movie,
    }


def test_create_booking(repository: Repository, test_user, test_show):
    """Test creating a booking."""
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    assert booking.id is not None
    assert booking.user_id == test_user.id
    assert booking.show_id == test_show["show"].id
    assert booking.status == BookingStatus.PENDING
    assert booking.total_amount_cents == 40000
    assert booking.payment_reference is None
    assert booking.created_at is not None
    assert booking.updated_at is not None


def test_create_booking_seats(repository: Repository, test_user, test_show):
    """Test creating booking_seats records."""
    # Create booking
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    # Get seat_shows
    seat_shows = repository.get_show_seat_shows(show_id=test_show["show"].id)
    seat_show_ids = [ss.id for ss in seat_shows[:2]]
    
    # Create booking_seats
    prices = {seat_show_ids[0]: 20000, seat_show_ids[1]: 20000}
    booking_seats = repository.create_booking_seats(
        booking_id=booking.id,
        seat_show_ids=seat_show_ids,
        prices=prices,
    )
    
    assert len(booking_seats) == 2
    assert all(bs.booking_id == booking.id for bs in booking_seats)
    assert all(bs.price_cents == 20000 for bs in booking_seats)


def test_update_booking_status(repository: Repository, test_user, test_show):
    """Test updating booking status."""
    # Create booking
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    # Update status
    updated_booking = repository.update_booking_status(
        booking_id=booking.id,
        status="CONFIRMED",
        payment_reference="stripe_pi_test123",
    )
    
    assert updated_booking.status == BookingStatus.CONFIRMED
    assert updated_booking.payment_reference == "stripe_pi_test123"
    assert updated_booking.updated_at > booking.updated_at


def test_get_booking(repository: Repository, test_user, test_show):
    """Test getting a booking by ID."""
    # Create booking
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    # Get booking
    retrieved_booking = repository.get_booking(booking_id=booking.id)
    
    assert retrieved_booking is not None
    assert retrieved_booking.id == booking.id
    assert retrieved_booking.user_id == test_user.id
    assert retrieved_booking.show_id == test_show["show"].id
    assert retrieved_booking.status == BookingStatus.PENDING


def test_get_booking_not_found(repository: Repository):
    """Test getting a non-existent booking."""
    booking = repository.get_booking(booking_id="non-existent-id")
    assert booking is None


def test_get_booking_with_details(repository: Repository, test_user, test_show):
    """Test getting a booking with full details."""
    # Create booking
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    # Get seat_shows and create booking_seats
    seat_shows = repository.get_show_seat_shows(show_id=test_show["show"].id)
    seat_show_ids = [ss.id for ss in seat_shows[:2]]
    prices = {seat_show_ids[0]: 20000, seat_show_ids[1]: 20000}
    repository.create_booking_seats(
        booking_id=booking.id,
        seat_show_ids=seat_show_ids,
        prices=prices,
    )
    
    # Get booking with details
    booking_details = repository.get_booking_with_details(booking_id=booking.id)
    
    assert booking_details is not None
    assert booking_details.id == booking.id
    assert booking_details.user_id == test_user.id
    assert booking_details.show_id == test_show["show"].id
    assert booking_details.movie_title == "Test Movie Booking"
    assert booking_details.screen_name == "Screen 1"
    assert len(booking_details.seats) == 2
    assert all(seat.price_cents == 20000 for seat in booking_details.seats)
    assert all(seat.seat_type == SeatType.REGULAR for seat in booking_details.seats)


def test_get_user_bookings(repository: Repository, test_user, test_show):
    """Test getting user's bookings with pagination."""
    # Create multiple bookings
    booking1 = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    booking2 = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=60000,
        status="CONFIRMED",
    )
    
    # Get seat_shows and create booking_seats for both
    seat_shows = repository.get_show_seat_shows(show_id=test_show["show"].id)
    
    # Booking 1 - 2 seats
    seat_show_ids_1 = [ss.id for ss in seat_shows[:2]]
    prices_1 = {seat_show_ids_1[0]: 20000, seat_show_ids_1[1]: 20000}
    repository.create_booking_seats(
        booking_id=booking1.id,
        seat_show_ids=seat_show_ids_1,
        prices=prices_1,
    )
    
    # Booking 2 - 3 seats
    seat_show_ids_2 = [ss.id for ss in seat_shows[2:5]]
    prices_2 = {sid: 20000 for sid in seat_show_ids_2}
    repository.create_booking_seats(
        booking_id=booking2.id,
        seat_show_ids=seat_show_ids_2,
        prices=prices_2,
    )
    
    # Get all user bookings
    bookings = repository.get_user_bookings(
        user_id=test_user.id,
        limit=20,
        offset=0,
    )
    
    assert len(bookings) == 2
    # Should be ordered by created_at DESC
    assert bookings[0].id == booking2.id
    assert bookings[1].id == booking1.id
    assert len(bookings[0].seats) == 3
    assert len(bookings[1].seats) == 2


def test_get_user_bookings_with_status_filter(repository: Repository, test_user, test_show):
    """Test getting user's bookings filtered by status."""
    # Create bookings with different statuses
    booking1 = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=40000,
        status="PENDING",
    )
    
    booking2 = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=60000,
        status="CONFIRMED",
    )
    
    # Get only CONFIRMED bookings
    confirmed_bookings = repository.get_user_bookings(
        user_id=test_user.id,
        status="CONFIRMED",
        limit=20,
        offset=0,
    )
    
    assert len(confirmed_bookings) == 1
    assert confirmed_bookings[0].id == booking2.id
    assert confirmed_bookings[0].status == BookingStatus.CONFIRMED


def test_get_user_bookings_pagination(repository: Repository, test_user, test_show):
    """Test pagination in get_user_bookings."""
    # Create 3 bookings
    for i in range(3):
        repository.create_booking(
            user_id=test_user.id,
            show_id=test_show["show"].id,
            total_amount_cents=20000 * (i + 1),
            status="PENDING",
        )
    
    # Get first page (limit 2)
    page1 = repository.get_user_bookings(
        user_id=test_user.id,
        limit=2,
        offset=0,
    )
    
    assert len(page1) == 2
    
    # Get second page
    page2 = repository.get_user_bookings(
        user_id=test_user.id,
        limit=2,
        offset=2,
    )
    
    assert len(page2) == 1
    
    # Ensure no overlap
    page1_ids = {b.id for b in page1}
    page2_ids = {b.id for b in page2}
    assert len(page1_ids & page2_ids) == 0


def test_booking_with_details_empty_seats(repository: Repository, test_user, test_show):
    """Test getting booking with details when no seats are booked."""
    # Create booking without booking_seats
    booking = repository.create_booking(
        user_id=test_user.id,
        show_id=test_show["show"].id,
        total_amount_cents=0,
        status="PENDING",
    )
    
    # Get booking with details
    booking_details = repository.get_booking_with_details(booking_id=booking.id)
    
    assert booking_details is not None
    assert len(booking_details.seats) == 0
