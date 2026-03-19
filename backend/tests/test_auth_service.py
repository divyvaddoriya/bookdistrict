import pytest
from datetime import datetime, timedelta
from app.core.enums import Role, ApprovalStatus, OtpPurpose
from app.core.security import utc_now, hash_password, verify_password
from app.db.entities import User, OtpChallenge
from app.repositories.repository import Repository
from app.services.auth_service import AuthService
from app.services.email_service import EmailService
from app.core.config import Settings
from unittest.mock import Mock, MagicMock, patch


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
def mock_email_service():
    return Mock(spec=EmailService)


@pytest.fixture
def auth_service(mock_repository, mock_settings, mock_email_service):
    return AuthService(mock_repository, mock_settings, mock_email_service)


def test_password_hashing():
    """Test password hashing and verification."""
    password = "test_password_123"
    hashed = hash_password(password)
    assert verify_password(password, hashed)
    assert not verify_password("wrong_password", hashed)


def test_send_otp_for_registration(auth_service, mock_repository):
    """Test OTP sending for registration."""
    mock_repository.get_user_by_identifier.return_value = None
    mock_repository.get_otp_challenge.return_value = None
    
    from app.schemas.auth import SendOtpRequest
    payload = SendOtpRequest(
        identifier="test@example.com",
        purpose=OtpPurpose.REGISTER,
        role=Role.USER,
        full_name="Test User",
        password="password123"
    )
    
    response = auth_service.send_otp(payload)
    
    assert response.purpose == OtpPurpose.REGISTER
    assert response.otp_code is not None  # expose_test_otps=True
    mock_repository.upsert_otp_challenge.assert_called_once()


def test_send_otp_user_already_exists(auth_service, mock_repository):
    """Test OTP sending fails when user already exists."""
    existing_user = User(
        id="user-1",
        identifier="test@example.com",
        full_name="Existing User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=None,
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    mock_repository.get_user_by_identifier.return_value = existing_user
    
    from app.schemas.auth import SendOtpRequest
    from fastapi import HTTPException
    
    payload = SendOtpRequest(
        identifier="test@example.com",
        purpose=OtpPurpose.REGISTER,
        role=Role.USER,
        full_name="Test User",
        password="password123"
    )
    
    with pytest.raises(HTTPException) as exc_info:
        auth_service.send_otp(payload)
    assert exc_info.value.status_code == 409


def test_verify_otp_registration(auth_service, mock_repository):
    """Test OTP verification for registration."""
    now = utc_now()
    otp_challenge = OtpChallenge(
        identifier="test@example.com",
        purpose=OtpPurpose.REGISTER,
        code="123456",
        full_name="Test User",
        role=Role.USER,
        password_hash=hash_password("password123"),
        attempts=0,
        expires_at=now + timedelta(minutes=5),
        resend_available_at=now,
        created_at=now,
    )
    
    mock_repository.get_otp_challenge.return_value = otp_challenge
    mock_repository.delete_otp_challenge.return_value = None
    
    new_user = User(
        id="user-1",
        identifier="test@example.com",
        full_name="Test User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=otp_challenge.password_hash,
        created_at=now,
        updated_at=now,
    )
    mock_repository.create_user.return_value = new_user
    
    from app.schemas.auth import VerifyOtpRequest
    payload = VerifyOtpRequest(
        identifier="test@example.com",
        purpose=OtpPurpose.REGISTER,
        code="123456"
    )
    
    response = auth_service.verify_otp(payload)
    
    assert response.user.id == "user-1"
    assert response.user.role == Role.USER
    mock_repository.create_user.assert_called_once()


def test_login_with_password(auth_service, mock_repository):
    """Test password-based login."""
    password = "password123"
    hashed = hash_password(password)
    
    user = User(
        id="user-1",
        identifier="test@example.com",
        full_name="Test User",
        role=Role.USER,
        approval_status=ApprovalStatus.APPROVED,
        password_hash=hashed,
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    
    mock_repository.get_user_by_identifier.return_value = user
    
    from app.schemas.auth import PasswordLoginRequest
    payload = PasswordLoginRequest(
        identifier="test@example.com",
        password=password
    )
    
    response = auth_service.login_with_password(payload)
    
    assert response.user.id == "user-1"
    assert response.access_token is not None
    assert response.refresh_token is not None


def test_send_otp_for_registration_new_endpoint(auth_service, mock_repository):
    """Test new OTP sending endpoint for registration with password."""
    mock_repository.get_user_by_identifier.return_value = None
    mock_repository.get_otp_challenge.return_value = None
    
    from app.schemas.auth import SendOtpForRegistrationRequest
    payload = SendOtpForRegistrationRequest(
        identifier="test@example.com",
        full_name="Test User",
        role=Role.USER,
        password="password123"
    )
    
    response = auth_service.send_otp_for_registration(payload)
    
    assert response.purpose == OtpPurpose.REGISTER
    assert response.otp_code is not None  # expose_test_otps=True
    mock_repository.upsert_otp_challenge.assert_called_once()


def test_login_invalid_credentials(auth_service, mock_repository):
    """Test login fails with invalid credentials."""
    mock_repository.get_user_by_identifier.return_value = None
    
    from app.schemas.auth import PasswordLoginRequest
    from fastapi import HTTPException
    
    payload = PasswordLoginRequest(
        identifier="test@example.com",
        password="wrong_password"
    )
    
    with pytest.raises(HTTPException) as exc_info:
        auth_service.login_with_password(payload)
    assert exc_info.value.status_code == 401
