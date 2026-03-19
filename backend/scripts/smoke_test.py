from __future__ import annotations

import importlib.util

from app.core.config import Settings, load_settings
from app.core.enums import ApprovalStatus, OtpPurpose, Role
from app.db.database import Database
from app.repositories.repository import Repository
from app.schemas.auth import PasswordLoginRequest, PasswordRegisterRequest, SendOtpRequest, VerifyOtpRequest
from app.schemas.catalog import EventCreateRequest, MultiplexCreateRequest
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.email_service import EmailService


def main() -> None:
    if importlib.util.find_spec("psycopg") is None:
        print("Smoke test skipped: psycopg is not installed")
        return

    loaded = load_settings()
    settings = Settings(
        app_name=loaded.app_name,
        app_env=loaded.app_env,
        secret_key=loaded.secret_key,
        database_url=loaded.database_url,
        otp_ttl_seconds=loaded.otp_ttl_seconds,
        otp_resend_cooldown_seconds=1,
        otp_max_attempts=loaded.otp_max_attempts,
        access_token_ttl_seconds=loaded.access_token_ttl_seconds,
        expose_test_otps=True,
        otp_email_enabled=False,
        smtp_host=loaded.smtp_host,
        smtp_port=loaded.smtp_port,
        smtp_username=loaded.smtp_username,
        smtp_password=loaded.smtp_password,
        smtp_use_tls=loaded.smtp_use_tls,
        smtp_use_ssl=loaded.smtp_use_ssl,
        email_from_address=loaded.email_from_address,
        email_from_name=loaded.email_from_name,
        admin_identifier=loaded.admin_identifier,
        admin_full_name=loaded.admin_full_name,
        admin_password=loaded.admin_password,
    )
    database = Database(settings.database_url)
    database.init_schema()
    repository = Repository(database)
    auth_service = AuthService(repository, settings, EmailService(settings))
    admin_service = AdminService(repository)
    catalog_service = CatalogService(repository)

    admin = auth_service.ensure_admin_user()
    assert admin is not None and admin.role is Role.ADMIN

    otp_response = auth_service.send_otp(
        SendOtpRequest(
            identifier="host@example.com",
            purpose=OtpPurpose.REGISTER,
            role=Role.HOST,
            full_name="Host User",
            password="HostPass123",
        )
    )
    host_auth = auth_service.verify_otp(
        VerifyOtpRequest(
            identifier="host@example.com",
            purpose=OtpPurpose.REGISTER,
            code=otp_response.otp_code or "",
        )
    )
    assert host_auth.user.approval_status is ApprovalStatus.PENDING

    approved_host = admin_service.update_approval(
        user_id=host_auth.user.id,
        status_value=ApprovalStatus.APPROVED,
    )
    host_user = repository.get_user_by_id(approved_host.id)
    assert host_user is not None

    event = catalog_service.create_event(
        user=host_user,
        payload=EventCreateRequest(
            title="Launch Night",
            description="A test event",
            event_date="2030-01-01T18:00:00+00:00",
        ),
    )
    assert event.title == "Launch Night"

    owner_auth = auth_service.register_with_password(
        PasswordRegisterRequest(
            identifier="owner@example.com",
            full_name="Owner User",
            role=Role.MULTIPLEX_OWNER,
            password="OwnerPass123",
        )
    )
    admin_service.update_approval(
        user_id=owner_auth.user.id,
        status_value=ApprovalStatus.APPROVED,
    )
    owner = repository.get_user_by_id(owner_auth.user.id)
    assert owner is not None

    multiplex = catalog_service.create_multiplex(
        user=owner,
        payload=MultiplexCreateRequest(name="Downtown Screens", city="Mumbai"),
    )
    assert multiplex.name == "Downtown Screens"

    login = auth_service.login_with_password(
        PasswordLoginRequest(identifier="owner@example.com", password="OwnerPass123")
    )
    assert login.access_token

    print("Smoke test passed")


if __name__ == "__main__":
    main()
