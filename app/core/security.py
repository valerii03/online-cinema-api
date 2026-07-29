import base64
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from secrets import token_bytes, token_urlsafe

from app.core.config import settings


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def hash_password(password: str) -> str:
    salt = token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return f"pbkdf2_sha256${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        algorithm, salt_encoded, digest_encoded = hashed_password.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        salt = _b64decode(salt_encoded)
        expected = _b64decode(digest_encoded)
        actual = hashlib.pbkdf2_hmac("sha256", plain_password.encode(), salt, 200_000)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_token(subject: str, token_type: str, expires_delta: timedelta) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": subject,
        "type": token_type,
        "exp": int((datetime.now(timezone.utc) + expires_delta).timestamp()),
    }
    unsigned = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(settings.secret_key.encode(), unsigned.encode(), hashlib.sha256).digest()
    return f"{unsigned}.{_b64encode(signature)}"


def create_access_token(subject: str) -> str:
    return create_token(subject, "access", timedelta(minutes=settings.access_token_expire_minutes))


def create_refresh_token(subject: str) -> str:
    return create_token(subject, "refresh", timedelta(days=settings.refresh_token_expire_days))


def decode_token(token: str, expected_type: str) -> str:
    try:
        header_part, payload_part, signature_part = token.split(".")
        unsigned = f"{header_part}.{payload_part}"
        expected_signature = hmac.new(
            settings.secret_key.encode(), unsigned.encode(), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected_signature, _b64decode(signature_part)):
            raise ValueError("Invalid token signature")
        payload = json.loads(_b64decode(payload_part))
        if int(payload["exp"]) < int(datetime.now(timezone.utc).timestamp()):
            raise ValueError("Token expired")
        if payload.get("type") != expected_type or not payload.get("sub"):
            raise ValueError("Invalid token type")
        return str(payload["sub"])
    except (ValueError, KeyError, json.JSONDecodeError, TypeError) as exc:
        raise ValueError("Invalid or expired token") from exc


def generate_activation_token() -> str:
    return token_urlsafe(32)
