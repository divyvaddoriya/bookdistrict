import pytest
from datetime import datetime, timedelta
from app.core.enums import Role, ApprovalStatus
from app.core.security import utc_now
from app.db.entities import User, ShowRecord, BookingRecord, TicketRecord
from app.repositories.repository import Repository
from app.services.booking_service import BookingService
from app.services.redis_service import RedisService
from app.core.config import Settings
from app.schemas.booking import InitiateBookingRequest, ConfirmBookingRequest
from unittest.mock import Mock, MagicMock, patch
from fastapi import HTTPException


@pytest.fixture
def mock_settings():
    return Settings(
        app_name="Test",
        app_env="test",
        secret_key="test-secret",
        database_url="postgresql://test",
        redis_url="redis://test",
        otp_ttl_seconds=300,
        otp_resend_cooldown_seconds=30,
        otp_max_attempts=5,
        access_token_ttl_seconds=3600,
        refresh_token_ttl_seconds=604800,
        seat_lock_ttl_seconds=300,
        expose_test_otps=True,
        otp_email_enabled=False,
        smtp_host=None,
        smtp_port=587,
        smtp_username=None,
        smtp_password=None,
        smtp_use_tls=True,
        smtp_use_ssl=False,
        email_from_address=None,
        email_from_name="Test",
        admin_identifier=None,
        admin_full_name="Admin",
        admin_password=None,
    )


@pytest.fixture
def mock_repository():
    return Mock(spec=Repository)


@pytest.fixture
def mock_redis_service():
    return Mock(spec=RedisService)


@pytest.fixture
def booking_service(mock_repository, mock_redis_service, mock_settings):
    return BookingService(mock_repository, mock_redis_service, mock_settings)


@pytest.fixture
def test_user():
    return User(
        id="user-1",
        identifier="test@example.com",
        full_name="Test User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=None,
        created_at=utc_now(),
        updated_at=utc_now(),
    )


@pytest.fixture
def test_show():
    now = utc_now()
    return ShowRecord(
        id="show-1",
        movie_id="movie-1",
        screen_id="screen-1",
        start_time=now + timedelta(hours=2),
        end_time=now + timedelta(hours=4),
        base_price_cents=50000,
        created_at=now,
    )


def test_initiate_booking_success(booking_service, mock_repository, mock_redis_service, test_user, test_show):
    """Test successful booking initiation."""
    mock_repository.get_show_by_id.return_value = test_show
    mock_repository.get_show_tickets.return_value = []
    mock_redis_service.get_seat_lock_owner.return_value = None
    mock_redis_service.lock_seat.return_value = True
    
    booking = BookingRecord(
        id="booking-1",
        user_id=test_user.id,
        show_id=test_show.id,
        status="PENDING",
        total_amount_cents=100000,
        created_at=utc_now(),
    )
    mock_repository.create_booking.return_value = booking
    
    payload = InitiateBookingRequest(show_id=test_show.id, seats=["A1", "A2"])
    
    response = booking_service.initiate_booking(user=test_user, payload=payload)
    
    assert response.id == "booking-1"
    assert response.status == "PENDING"
    assert response.total_amount_cents == 100000
    assert response.seats == ["A1", "A2"]
    mock_repository.create_booking.assert_called_once()
    assert mock_redis_service.lock_seat.call_count == 2


def test_initiate_booking_show_not_found(booking_service, mock_repository, test_user):
    """Test booking initiation fails when show not found."""
    mock_repository.get_show_by_id.return_value = None
    
    payload = InitiateBookingRequest(show_id="invalid-show", seats=["A1"])
    
    with pytest.raises(HTTPException) as exc_info:
        booking_service.initiate_booking(user=test_user, payload=payload)
    assert exc_info.value.status_code == 404


def test_initiate_booking_seat_already_locked(booking_service, mock_repository, mock_redis_service, test_user, test_show):
    """Test booking initiation fails when seat is locked by another user."""
    mock_repository.get_show_by_id.return_value = test_show
    mock_repository.get_show_tickets.return_value = []
    mock_redis_service.get_seat_lock_owner.return_value = "other-user"
    
    payload = InitiateBookingRequest(show_id=test_show.id, seats=["A1"])
    
    with pytest.raises(HTTPException) as exc_info:
        booking_service.initiate_booking(user=test_user, payload=payload)
    assert exc_info.value.status_code == 409


def test_confirm_booking_success(booking_service, mock_repository, mock_redis_service, test_user, test_show):
    """Test successful booking confirmation."""
    booking = BookingRecord(
        id="booking-1",
        user_id=test_user.id,
        show_id=test_show.id,
        status="PENDING",
        total_amount_cents=100000,
        created_at=utc_now(),
    )
    
    ticket1 = TicketRecord(
        id="ticket-1",
        booking_id="booking-1",
        show_id=test_show.id,
        seat_identifier="A1",
        status="PENDING",
        created_at=utc_now(),
    )
    ticket2 = TicketRecord(
        id="ticket-2",
        booking_id="booking-1",
        show_id=test_show.id,
        seat_identifier="A2",
        status="PENDING",
        created_at=utc_now(),
    )
    
    mock_repository.get_booking_by_id.side_effect = [booking, booking]
    mock_repository.get_show_tickets.return_value = [ticket1, ticket2]
    mock_repository.update_booking_status.return_value = None
    mock_redis_service.unlock_seat.return_value = True
    
    payload = ConfirmBookingRequest(payment_reference="MOCK-123")
    
    response = booking_service.confirm_booking(user=test_user, booking_id="booking-1", payload=payload)
    
    assert response.id == "booking-1"
    assert response.status == "PENDING"  # Status not updated in mock
    assert response.seats == ["A1", "A2"]
    mock_repository.update_booking_status.assert_called_once_with("booking-1", "CONFIRMED")
    assert mock_redis_service.unlock_seat.call_count == 2


def test_confirm_booking_not_found(booking_service, mock_repository, test_user):
    """Test confirmation fails when booking not found."""
    mock_repository.get_booking_by_id.return_value = None
    
    payload = ConfirmBookingRequest(payment_reference="MOCK-123")
    
    with pytest.raises(HTTPException) as exc_info:
        booking_service.confirm_booking(user=test_user, booking_id="invalid", payload=payload)
    assert exc_info.value.status_code == 404


def test_confirm_booking_not_owner(booking_service, mock_repository, test_user):
    """Test confirmation fails when user doesn't own the booking."""
    other_user = User(
        id="other-user",
        identifier="other@example.com",
        full_name="Other User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=None,
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    
    booking = BookingRecord(
        id="booking-1",
        user_id="different-user",
        show_id="show-1",
        status="PENDING",
        total_amount_cents=100000,
        created_at=utc_now(),
    )
    
    mock_repository.get_booking_by_id.return_value = booking
    
    payload = ConfirmBookingRequest(payment_reference="MOCK-123")
    
    with pytest.raises(HTTPException) as exc_info:
        booking_service.confirm_booking(user=test_user, booking_id="booking-1", payload=payload)
    assert exc_info.value.status_code == 403


def test_get_show_seats(booking_service, mock_repository, mock_redis_service, test_show):
    """Test retrieving seat status for a show."""
    ticket1 = TicketRecord(
        id="ticket-1",
        booking_id="booking-1",
        show_id=test_show.id,
        seat_identifier="A1",
        status="CONFIRMED",
        created_at=utc_now(),
    )
    ticket2 = TicketRecord(
        id="ticket-2",
        booking_id="booking-2",
        show_id=test_show.id,
        seat_identifier="A2",
        status="PENDING",
        created_at=utc_now(),
    )
    
    mock_repository.get_show_tickets.return_value = [ticket1, ticket2]
    mock_redis_service.get_all_locked_seats.return_value = {"A2": "user-1"}
    
    seats = booking_service.get_show_seats(show_id=test_show.id)
    
    assert len(seats) == 2
    assert seats[0]["seat_identifier"] == "A1"
    assert seats[0]["status"] == "CONFIRMED"
    assert seats[1]["seat_identifier"] == "A2"
    assert seats[1]["status"] == "LOCKED"
