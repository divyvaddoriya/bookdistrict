from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException, status

from app.core.config import Settings
from app.core.enums import ApprovalStatus, OtpPurpose, Role
from app.core.security import create_access_token, create_refresh_token, generate_otp_code, hash_password, utc_now, verify_token, verify_password
from app.db.entities import User
from app.repositories.repository import Repository
from app.schemas.auth import AuthResponse, PasswordLoginRequest, PasswordRegisterRequest, RefreshTokenRequest, SendOtpRequest, SendOtpResponse, UserResponse, VerifyOtpRequest, SendOtpForRegistrationRequest
from app.services.email_service import EmailService


def approval_for_role(role: Role) -> ApprovalStatus:
    if role in {Role.HOST, Role.MULTIPLEX_OWNER}:
        return ApprovalStatus.PENDING
    return ApprovalStatus.APPROVED


def assert_allowed_signup_role(role: Role) -> None:
    if role is Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin registration is not allowed",
        )


def assert_email_identifier(identifier: str) -> None:
    candidate = identifier.strip()
    if "@" not in candidate or candidate.startswith("@") or candidate.endswith("@"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="identifier must be a valid email address for OTP delivery",
        )


class AuthService:
    def __init__(self, repository: Repository, settings: Settings, email_service: EmailService) -> None:
        self.repository = repository
        self.settings = settings
        self.email_service = email_service

    def send_otp(self, payload: SendOtpRequest) -> SendOtpResponse:
        now = utc_now()
        print(f"DEBUG: sending OTP for {payload.identifier} (purpose: {payload.purpose.value})")
        assert_email_identifier(payload.identifier)
        existing_user = self.repository.get_user_by_identifier(payload.identifier)

        if payload.purpose is OtpPurpose.REGISTER:
            if existing_user is not None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")
            if payload.role is None or payload.full_name is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="role and full_name are required for registration OTP",
                )
            assert_allowed_signup_role(payload.role)

        if payload.purpose is OtpPurpose.LOGIN and existing_user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User does not exist")

        challenge = self.repository.get_otp_challenge(identifier=payload.identifier, purpose=payload.purpose)
        if challenge is not None and challenge.resend_available_at > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="OTP resend cooldown is active",
            )

        expires_at = now + timedelta(seconds=self.settings.otp_ttl_seconds)
        resend_at = now + timedelta(seconds=self.settings.otp_resend_cooldown_seconds)
        code = generate_otp_code()

        self.repository.upsert_otp_challenge(
            identifier=payload.identifier,
            purpose=payload.purpose,
            code=code,
            full_name=payload.full_name,
            role=payload.role,
            password_hash=hash_password(payload.password) if payload.password else None,
            attempts=0,
            expires_at=expires_at,
            resend_available_at=resend_at,
            created_at=now,
        )
        self.email_service.send_otp_email(
            recipient=payload.identifier,
            code=code,
            purpose=payload.purpose,
            expires_in_seconds=self.settings.otp_ttl_seconds,
        )
        return SendOtpResponse(
            message="OTP sent to email" if self.settings.otp_email_enabled else "OTP generated",
            purpose=payload.purpose,
            expires_at=expires_at,
            resend_available_at=resend_at,
            otp_code=code if self.settings.expose_test_otps else None,
        )

    def send_otp_for_registration(self, payload: SendOtpForRegistrationRequest) -> SendOtpResponse:
        """Send OTP for registration with password included."""
        now = utc_now()
        print(f"🔥 DEBUG: sending registration OTP for {payload.identifier}")
        print(f"🔥 DEBUG: email enabled = {self.settings.otp_email_enabled}")
        print(f"🔥 DEBUG: expose test otps = {self.settings.expose_test_otps}")
        assert_email_identifier(payload.identifier)
        existing_user = self.repository.get_user_by_identifier(payload.identifier)

        if existing_user is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")
        
        assert_allowed_signup_role(payload.role)

        challenge = self.repository.get_otp_challenge(identifier=payload.identifier, purpose=OtpPurpose.REGISTER)
        if challenge is not None and challenge.resend_available_at > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="OTP resend cooldown is active",
            )

        expires_at = now + timedelta(seconds=self.settings.otp_ttl_seconds)
        resend_at = now + timedelta(seconds=self.settings.otp_resend_cooldown_seconds)
        code = generate_otp_code()
        print(f"🔥 DEBUG: Generated OTP code: {code}")

        self.repository.upsert_otp_challenge(
            identifier=payload.identifier,
            purpose=OtpPurpose.REGISTER,
            code=code,
            full_name=payload.full_name,
            role=payload.role,
            password_hash=hash_password(payload.password),
            attempts=0,
            expires_at=expires_at,
            resend_available_at=resend_at,
            created_at=now,
        )
        print(f"🔥 DEBUG: About to call email service")
        self.email_service.send_otp_email(
            recipient=payload.identifier,
            code=code,
            purpose=OtpPurpose.REGISTER,
            expires_in_seconds=self.settings.otp_ttl_seconds,
        )
        print(f"🔥 DEBUG: Email service call completed")
        return SendOtpResponse(
            message="OTP sent to email" if self.settings.otp_email_enabled else "OTP generated",
            purpose=OtpPurpose.REGISTER,
            expires_at=expires_at,
            resend_available_at=resend_at,
            otp_code=code if self.settings.expose_test_otps else None,
        )

    def verify_otp(self, payload: VerifyOtpRequest) -> AuthResponse:
        now = utc_now()
        print(f"DEBUG: verifying OTP for {payload.identifier} (purpose: {payload.purpose.value}) with code {payload.code}")
        challenge = self.repository.get_otp_challenge(identifier=payload.identifier, purpose=payload.purpose)
        if challenge is None:
            print(f"DEBUG: challenge NOT FOUND for {payload.identifier} / {payload.purpose.value}")
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OTP challenge not found")
        if challenge.expires_at <= now:
            self.repository.delete_otp_challenge(identifier=payload.identifier, purpose=payload.purpose)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP expired")
        if challenge.attempts >= self.settings.otp_max_attempts:
            self.repository.delete_otp_challenge(identifier=payload.identifier, purpose=payload.purpose)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP attempts exhausted")
        if challenge.code != payload.code:
            self.repository.increment_otp_attempts(identifier=payload.identifier, purpose=payload.purpose)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid OTP")

        self.repository.delete_otp_challenge(identifier=payload.identifier, purpose=payload.purpose)

        if payload.purpose is OtpPurpose.REGISTER:
            if challenge.role is None or challenge.full_name is None:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Registration metadata missing")
            assert_allowed_signup_role(challenge.role)
            user = self.repository.create_user(
                identifier=payload.identifier,
                full_name=challenge.full_name,
                role=challenge.role,
                approval_status=approval_for_role(challenge.role),
                password_hash=challenge.password_hash,
                now=now,
            )
            return self._issue_auth_response(user)

        user = self.repository.get_user_by_identifier(payload.identifier)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User does not exist")
        return self._issue_auth_response(user)

    def register_with_password(self, payload: PasswordRegisterRequest) -> AuthResponse:
        if self.repository.get_user_by_identifier(payload.identifier) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already exists")
        assert_allowed_signup_role(payload.role)

        now = utc_now()
        user = self.repository.create_user(
            identifier=payload.identifier,
            full_name=payload.full_name,
            role=payload.role,
            approval_status=approval_for_role(payload.role),
            password_hash=hash_password(payload.password),
            now=now,
        )
        return self._issue_auth_response(user)

    def login_with_password(self, payload: PasswordLoginRequest) -> AuthResponse:
        user = self.repository.get_user_by_identifier(payload.identifier)
        if user is None or user.password_hash is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        if not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
        return self._issue_auth_response(user)

    def get_current_user(self, token: str) -> User:
        try:
            payload = verify_token(token, self.settings.secret_key, expected_type="access")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

        user = self.repository.get_user_by_id(str(payload["sub"]))
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        return user

    def refresh_session(self, payload: RefreshTokenRequest) -> AuthResponse:
        try:
            token_payload = verify_token(payload.refresh_token, self.settings.secret_key, expected_type="refresh")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

        user = self.repository.get_user_by_id(str(token_payload["sub"]))
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        
        return self._issue_auth_response(user)

    def ensure_admin_user(self) -> User | None:
        if not self.settings.admin_identifier or not self.settings.admin_password:
            return None

        existing = self.repository.get_user_by_identifier(self.settings.admin_identifier)
        if existing is not None:
            return existing

        now = utc_now()
        return self.repository.create_user(
            identifier=self.settings.admin_identifier,
            full_name=self.settings.admin_full_name,
            role=Role.ADMIN,
            approval_status=ApprovalStatus.APPROVED,
            password_hash=hash_password(self.settings.admin_password),
            now=now,
        )

    def _issue_auth_response(self, user: User) -> AuthResponse:
        token, expires_at = create_access_token(
            secret_key=self.settings.secret_key,
            user_id=user.id,
            role=user.role.value,
            approval_status=user.approval_status.value,
            expires_in_seconds=self.settings.access_token_ttl_seconds,
        )
        refresh_token, refresh_expires_at = create_refresh_token(
            secret_key=self.settings.secret_key,
            user_id=user.id,
            expires_in_seconds=self.settings.refresh_token_ttl_seconds,
        )
        return AuthResponse(
            access_token=token,
            expires_at=expires_at,
            refresh_token=refresh_token,
            refresh_expires_at=refresh_expires_at,
            user=UserResponse(
                id=user.id,
                identifier=user.identifier,
                full_name=user.full_name,
                role=user.role,
                approval_status=user.approval_status,
                created_at=user.created_at,
            ),
        )
