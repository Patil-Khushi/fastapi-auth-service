"""Orchestration layer — business logic for each auth operation."""
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.auth.emailer import send_reset_email
from app.auth.repository import (
    PasswordResetRepository,
    RefreshTokenRepository,
    UserRepository,
)
from app.auth.schemas import TokenPair, UserResponse
from app.auth.tokens import issue_token_pair, rotate_refresh_token
from app.auth.validators import (
    validate_forgot_password,
    validate_login,
    validate_register,
    validate_reset_password,
)
from app.common.errors import (
    EmailTakenError,
    InvalidCredentialsError,
    InvalidTokenError,
    ValidationAppError,
)
from app.config.settings import get_settings
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    sha256_hash,
    verify_password,
)
from app.models.user import User

_settings = get_settings()


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


def register_user(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    accept_terms: bool,
) -> tuple[TokenPair, str]:
    """
    Validate, create the user, issue token pair.
    Returns (TokenPair, raw_refresh_token).
    """
    errors = validate_register(full_name, email, password, confirm_password, accept_terms)
    if errors:
        raise ValidationAppError(errors)

    user_repo = UserRepository(db)
    if user_repo.get_by_email(email):
        raise EmailTakenError()

    pw_hash = hash_password(password)
    user = user_repo.create(full_name=full_name, email=email, password_hash=pw_hash)

    pair = issue_token_pair(db, user, remember_me=False)
    raw_refresh: str = pair.__dict__.pop("_raw_refresh")
    return pair, raw_refresh


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    remember_me: bool = False,
) -> tuple[TokenPair, str]:
    """
    Validate fields, verify credentials, issue token pair.
    Returns (TokenPair, raw_refresh_token).

    Enumeration-safe: same error regardless of whether email exists.
    """
    errors = validate_login(email, password)
    if errors:
        raise ValidationAppError(errors)

    user_repo = UserRepository(db)
    user = user_repo.get_by_email(email)
    if user is None or not verify_password(password, user.password_hash):
        raise InvalidCredentialsError()

    pair = issue_token_pair(db, user, remember_me=remember_me)
    raw_refresh: str = pair.__dict__.pop("_raw_refresh")
    return pair, raw_refresh


# ---------------------------------------------------------------------------
# Refresh
# ---------------------------------------------------------------------------


def refresh_access_token(
    db: Session,
    raw_refresh_token: str,
) -> tuple[str, str, str, datetime]:
    """
    Rotate the refresh token.
    Returns (new_access_token, new_raw_refresh, user_id, new_expires_at).
    """
    token_hash = sha256_hash(raw_refresh_token)
    repo = RefreshTokenRepository(db)
    stored = repo.get_by_hash(token_hash)

    if stored is None or stored.revoked_at is not None:
        raise InvalidTokenError("Your session has expired. Please sign in again.")

    if stored.expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc):
        raise InvalidTokenError("Your session has expired. Please sign in again.")

    new_raw, _new_hash, new_expires = rotate_refresh_token(
        db, stored, remember_me=stored.remember_me
    )

    user_repo = UserRepository(db)
    user = user_repo.get_by_id(stored.user_id)
    if user is None:
        raise InvalidTokenError("Your session has expired. Please sign in again.")

    new_access = create_access_token(str(user.id))
    return new_access, new_raw, str(user.id), new_expires


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


def logout_user(db: Session, raw_refresh_token: str) -> None:
    """Revoke the refresh token. Best-effort (no error if already gone)."""
    token_hash = sha256_hash(raw_refresh_token)
    repo = RefreshTokenRepository(db)
    stored = repo.get_by_hash(token_hash)
    if stored and stored.revoked_at is None:
        repo.revoke(stored)
        db.commit()


# ---------------------------------------------------------------------------
# Forgot password (enumeration-safe)
# ---------------------------------------------------------------------------


def forgot_password(db: Session, email: str) -> None:
    """
    Always returns without error regardless of whether the email exists.
    If it does exist, issue a reset token and email the link.

    NFR-03: enumeration-safe — no distinction between known/unknown emails.
    BR-10: token valid for RESET_TOKEN_TTL_MINUTES, single-use.
    NFR-04: only the SHA-256 hash of the raw token is stored.
    """
    errors = validate_forgot_password(email)
    if errors:
        raise ValidationAppError(errors)

    user_repo = UserRepository(db)
    user = user_repo.get_by_email(email)
    if user is None:
        # Enumeration-safe: silently succeed for unknown emails
        return

    raw_token = generate_opaque_token()
    token_hash = sha256_hash(raw_token)
    expires_at = datetime.now(tz=timezone.utc) + timedelta(
        minutes=_settings.reset_token_ttl_minutes
    )

    pr_repo = PasswordResetRepository(db)
    pr_repo.create(user_id=user.id, token_hash=token_hash, expires_at=expires_at)
    db.commit()

    # Send the email (falls back to logging when SMTP is not configured)
    send_reset_email(user.email, raw_token)


# ---------------------------------------------------------------------------
# Reset password
# ---------------------------------------------------------------------------


def reset_password(db: Session, raw_token: str, password: str, confirm_password: str) -> None:
    """
    Validate the password fields, verify the token, update the password.

    Validation runs before token verification so that weak-password errors
    are returned even when the token itself would be invalid (§5 order).
    """
    errors = validate_reset_password(password, confirm_password)
    if errors:
        raise ValidationAppError(errors)

    token_hash = sha256_hash(raw_token)
    pr_repo = PasswordResetRepository(db)
    reset = pr_repo.get_by_hash(token_hash)

    if reset is None or reset.used_at is not None:
        raise InvalidTokenError()

    if reset.expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc):
        raise InvalidTokenError()

    user_repo = UserRepository(db)
    user_repo.update_password(reset.user_id, hash_password(password))
    pr_repo.mark_used(reset)

    # Revoke all active refresh tokens for this user (security: force re-login)
    rt_repo = RefreshTokenRepository(db)
    rt_repo.revoke_all_for_user(reset.user_id)

    db.commit()
