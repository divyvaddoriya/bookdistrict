from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


def _load_env_file(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    secret_key: str
    database_url: str
    redis_url: str
    otp_ttl_seconds: int
    otp_resend_cooldown_seconds: int
    otp_max_attempts: int
    access_token_ttl_seconds: int
    refresh_token_ttl_seconds: int
    seat_lock_ttl_seconds: int
    expose_test_otps: bool
    otp_email_enabled: bool
    smtp_host: str | None
    smtp_port: int
    smtp_username: str | None
    smtp_password: str | None
    smtp_use_tls: bool
    smtp_use_ssl: bool
    email_from_address: str | None
    email_from_name: str
    admin_identifier: str | None
    admin_full_name: str
    admin_password: str | None

    @property
    def is_development(self) -> bool:
        return self.app_env.lower() == "development"


def load_settings() -> Settings:
    backend_dir = Path(__file__).resolve().parents[2]
    _load_env_file(backend_dir / ".env")

    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/bookdistrict",
    )
    secret_key = os.getenv("SECRET_KEY", "dev-only-secret-change-me")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    return Settings(
        app_name=os.getenv("APP_NAME", "BOOKDISTRICT API"),
        app_env=os.getenv("APP_ENV", "development"),
        secret_key=secret_key,
        database_url=database_url,
        redis_url=redis_url,
        otp_ttl_seconds=int(os.getenv("OTP_TTL_SECONDS", "300")),
        otp_resend_cooldown_seconds=int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "30")),
        otp_max_attempts=int(os.getenv("OTP_MAX_ATTEMPTS", "5")),
        access_token_ttl_seconds=int(os.getenv("ACCESS_TOKEN_TTL_SECONDS", str(60 * 60 * 24))),
        refresh_token_ttl_seconds=int(os.getenv("REFRESH_TOKEN_TTL_SECONDS", str(60 * 60 * 24 * 7))),
        seat_lock_ttl_seconds=int(os.getenv("SEAT_LOCK_TTL_SECONDS", "300")),
        expose_test_otps=os.getenv("EXPOSE_TEST_OTPS", "true").lower() == "true",
        otp_email_enabled=os.getenv("OTP_EMAIL_ENABLED", "true").lower() == "true",
        smtp_host=os.getenv("SMTP_HOST") or None,
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME") or None,
        smtp_password=os.getenv("SMTP_PASSWORD") or None,
        smtp_use_tls=os.getenv("SMTP_USE_TLS", "true").lower() == "true",
        smtp_use_ssl=os.getenv("SMTP_USE_SSL", "false").lower() == "true",
        email_from_address=os.getenv("EMAIL_FROM_ADDRESS") or None,
        email_from_name=os.getenv("EMAIL_FROM_NAME", "BOOKDISTRICT"),
        admin_identifier=os.getenv("ADMIN_IDENTIFIER") or None,
        admin_full_name=os.getenv("ADMIN_FULL_NAME", "Platform Admin"),
        admin_password=os.getenv("ADMIN_PASSWORD") or None,
    )
