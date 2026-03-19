from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.enums import ApprovalStatus, OtpPurpose, Role


def normalize_identifier(value: str) -> str:
    return value.strip().lower()


class SendOtpRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    purpose: OtpPurpose
    role: Role | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("identifier")
    @classmethod
    def _normalize_identifier(cls, value: str) -> str:
        return normalize_identifier(value)


class SendOtpForRegistrationRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    role: Role
    password: str = Field(min_length=8, max_length=128)

    @field_validator("identifier")
    @classmethod
    def _normalize_identifier(cls, value: str) -> str:
        return normalize_identifier(value)


class VerifyOtpRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    purpose: OtpPurpose
    code: str = Field(min_length=6, max_length=6)

    @field_validator("identifier")
    @classmethod
    def _normalize_identifier(cls, value: str) -> str:
        return normalize_identifier(value)


class PasswordRegisterRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    role: Role
    password: str = Field(min_length=8, max_length=128)

    @field_validator("identifier")
    @classmethod
    def _normalize_identifier(cls, value: str) -> str:
        return normalize_identifier(value)


class PasswordLoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("identifier")
    @classmethod
    def _normalize_identifier(cls, value: str) -> str:
        return normalize_identifier(value)


class UserResponse(BaseModel):
    id: str
    identifier: str
    full_name: str
    role: Role
    approval_status: ApprovalStatus
    created_at: datetime


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: datetime
    refresh_token: str
    refresh_expires_at: datetime
    user: UserResponse


class SendOtpResponse(BaseModel):
    message: str
    purpose: OtpPurpose
    expires_at: datetime
    resend_available_at: datetime
    otp_code: str | None = None
