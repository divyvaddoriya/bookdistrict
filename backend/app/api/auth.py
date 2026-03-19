from fastapi import APIRouter, Depends

from app.api.deps import get_auth_service, get_current_user
from app.db.entities import User
from app.schemas.auth import AuthResponse, PasswordLoginRequest, PasswordRegisterRequest, RefreshTokenRequest, SendOtpRequest, SendOtpResponse, UserResponse, VerifyOtpRequest, SendOtpForRegistrationRequest
from app.services.auth_service import AuthService


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/send-otp", response_model=SendOtpResponse)
def send_otp(payload: SendOtpRequest, auth_service: AuthService = Depends(get_auth_service)) -> SendOtpResponse:
    return auth_service.send_otp(payload)


@router.post("/send-otp-register", response_model=SendOtpResponse)
def send_otp_register(payload: SendOtpForRegistrationRequest, auth_service: AuthService = Depends(get_auth_service)) -> SendOtpResponse:
    return auth_service.send_otp_for_registration(payload)


@router.post("/verify-otp", response_model=AuthResponse)
def verify_otp(payload: VerifyOtpRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthResponse:
    return auth_service.verify_otp(payload)


@router.post("/register", response_model=AuthResponse)
def register(payload: PasswordRegisterRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthResponse:
    return auth_service.register_with_password(payload)


@router.post("/login", response_model=AuthResponse)
def login(payload: PasswordLoginRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthResponse:
    return auth_service.login_with_password(payload)


@router.post("/refresh", response_model=AuthResponse)
def refresh(payload: RefreshTokenRequest, auth_service: AuthService = Depends(get_auth_service)) -> AuthResponse:
    return auth_service.refresh_session(payload)


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(
        id=user.id,
        identifier=user.identifier,
        full_name=user.full_name,
        role=user.role,
        approval_status=user.approval_status,
        created_at=user.created_at,
    )
