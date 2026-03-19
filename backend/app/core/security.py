from __future__ import annotations

from base64 import urlsafe_b64decode, urlsafe_b64encode
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import secrets

try:
    import bcrypt  # type: ignore
except ImportError:  # pragma: no cover
    bcrypt = None


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    if bcrypt is not None:
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        return f"bcrypt${hashed.decode('utf-8')}"

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120000)
    return "pbkdf2_sha256${iterations}${salt}${digest}".format(
        iterations=120000,
        salt=salt.hex(),
        digest=digest.hex(),
    )


def verify_password(password: str, hashed_value: str) -> bool:
    if hashed_value.startswith("bcrypt$") and bcrypt is not None:
        bcrypt_hash = hashed_value.split("$", 1)[1].encode("utf-8")
        return bcrypt.checkpw(password.encode("utf-8"), bcrypt_hash)

    if not hashed_value.startswith("pbkdf2_sha256$"):
        return False

    _, iterations, salt_hex, digest_hex = hashed_value.split("$", 3)
    computed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        int(iterations),
    )
    return hmac.compare_digest(computed.hex(), digest_hex)


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1000000):06d}"


def _b64encode(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return urlsafe_b64decode((data + padding).encode("ascii"))


def create_access_token(
    *,
    secret_key: str,
    user_id: str,
    role: str,
    approval_status: str,
    expires_in_seconds: int,
) -> tuple[str, datetime]:
    expires_at = utc_now() + timedelta(seconds=expires_in_seconds)
    payload = {
        "sub": user_id,
        "type": "access",
        "role": role,
        "approval_status": approval_status,
        "exp": int(expires_at.timestamp()),
        "nonce": secrets.token_hex(8),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signature = hmac.new(secret_key.encode("utf-8"), payload_bytes, hashlib.sha256).digest()
    token = f"{_b64encode(payload_bytes)}.{_b64encode(signature)}"
    return token, expires_at


def create_refresh_token(
    *,
    secret_key: str,
    user_id: str,
    expires_in_seconds: int,
) -> tuple[str, datetime]:
    expires_at = utc_now() + timedelta(seconds=expires_in_seconds)
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": int(expires_at.timestamp()),
        "nonce": secrets.token_hex(8),
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signature = hmac.new(secret_key.encode("utf-8"), payload_bytes, hashlib.sha256).digest()
    token = f"{_b64encode(payload_bytes)}.{_b64encode(signature)}"
    return token, expires_at


def verify_token(token: str, secret_key: str, expected_type: str = "access") -> dict[str, object]:
    try:
        payload_b64, signature_b64 = token.split(".", 1)
    except ValueError as exc:
        raise ValueError("Malformed token") from exc

    payload_bytes = _b64decode(payload_b64)
    expected_signature = hmac.new(
        secret_key.encode("utf-8"),
        payload_bytes,
        hashlib.sha256,
    ).digest()
    provided_signature = _b64decode(signature_b64)

    if not hmac.compare_digest(expected_signature, provided_signature):
        raise ValueError("Invalid token signature")

    payload = json.loads(payload_bytes.decode("utf-8"))
    exp = int(payload["exp"])
    if exp < int(utc_now().timestamp()):
        raise ValueError("Token expired")
        
    token_type = payload.get("type")
    if token_type != expected_type:
        raise ValueError(f"Invalid token type. Expected {expected_type}")

    return payload
