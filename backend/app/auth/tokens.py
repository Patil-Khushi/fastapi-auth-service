"""Token issuance, rotation, and revocation helpers."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.auth.repository import RefreshTokenRepository
from app.auth.schemas import TokenPair, UserResponse
from app.config.settings import get_settings
from app.core.security import create_access_token, generate_opaque_token, sha256_hash
from app.models.refresh_token import RefreshToken
from app.models.user import User

_settings = get_settings()


def _refresh_ttl(remember_me: bool) -> timedelta:
    days = (
        _settings.refresh_token_ttl_days_extended
        if remember_me
        else _settings.refresh_token_ttl_days
    )
    return timedelta(days=days)


def issue_token_pair(db: Session, user: User, remember_me: bool = False) -> TokenPair:
    """Create a new access + refresh token pair for *user*."""
    access_token = create_access_token(str(user.id))

    raw_refresh = generate_opaque_token()
    token_hash = sha256_hash(raw_refresh)
    expires_at = datetime.now(tz=timezone.utc) + _refresh_ttl(remember_me)

    repo = RefreshTokenRepository(db)
    repo.create(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
        remember_me=remember_me,
    )

    db.commit()

    user_resp = UserResponse.model_validate({
        "id": str(user.id),
        "full_name": user.full_name,
        "email": user.email,
        "created_at": user.created_at,
    })
    pair = TokenPair(access_token=access_token, user=user_resp)
    # Attach raw refresh token so router can set cookie
    pair.__dict__["_raw_refresh"] = raw_refresh
    return pair


def rotate_refresh_token(
    db: Session, old_token: RefreshToken, remember_me: bool = False
) -> tuple[str, str, datetime]:
    """Revoke *old_token* and issue a new raw refresh token.

    Inherits the remember_me flag from the old token so that session lifetime
    is preserved across rotations.
    Returns (new_raw, new_hash, expires_at).
    """
    # Inherit remember_me from the existing token so the TTL is preserved
    effective_remember_me = old_token.remember_me or remember_me

    repo = RefreshTokenRepository(db)
    repo.revoke(old_token)

    raw = generate_opaque_token()
    h = sha256_hash(raw)
    expires_at = datetime.now(tz=timezone.utc) + _refresh_ttl(effective_remember_me)
    repo.create(
        user_id=old_token.user_id,
        token_hash=h,
        expires_at=expires_at,
        remember_me=effective_remember_me,
    )
    db.commit()
    return raw, h, expires_at
