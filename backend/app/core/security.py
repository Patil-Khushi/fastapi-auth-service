import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config.settings import get_settings

_settings = get_settings()

_pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=_settings.bcrypt_rounds,
)


# ---------------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------------


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# SHA-256 hashing for refresh/reset tokens
# ---------------------------------------------------------------------------


def sha256_hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def generate_opaque_token() -> str:
    """Generates a cryptographically secure URL-safe token."""
    return secrets.token_urlsafe(48)


# ---------------------------------------------------------------------------
# JWT
# ---------------------------------------------------------------------------


def create_access_token(subject: str, extra_claims: dict | None = None) -> str:
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(minutes=_settings.access_token_ttl_minutes)
    payload: dict = {
        "sub": subject,
        "iat": now,
        "exp": expire,
        **(extra_claims or {}),
    }
    return jwt.encode(payload, _settings.jwt_secret, algorithm=_settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT. Raises JWTError on failure."""
    return jwt.decode(token, _settings.jwt_secret, algorithms=[_settings.jwt_algorithm])


# Re-export JWTError so callers can import from here
__all__ = [
    "hash_password",
    "verify_password",
    "sha256_hash",
    "generate_opaque_token",
    "create_access_token",
    "decode_access_token",
    "JWTError",
]
