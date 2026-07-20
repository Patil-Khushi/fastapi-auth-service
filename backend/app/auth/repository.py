"""Data-access layer — mirrors schema.sql exactly."""
from datetime import datetime, timezone
from typing import Any
import uuid

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.password_reset import PasswordReset
from app.models.refresh_token import RefreshToken
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_email(self, email: str) -> User | None:
        return self._db.query(User).filter(User.email == email.lower().strip()).first()

    def get_by_id(self, user_id: str | uuid.UUID) -> User | None:
        return self._db.query(User).filter(User.id == user_id).first()

    def create(self, full_name: str, email: str, password_hash: str) -> User:
        user = User(
            full_name=full_name.strip(),
            email=email.lower().strip(),
            password_hash=password_hash,
        )
        self._db.add(user)
        self._db.flush()  # obtain id before commit
        return user

    def update_password(self, user_id: uuid.UUID, password_hash: str) -> None:
        self._db.execute(
            update(User)
            .where(User.id == user_id)
            .values(password_hash=password_hash, updated_at=datetime.now(tz=timezone.utc))
        )


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
        remember_me: bool = False,
    ) -> RefreshToken:
        rt = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            remember_me=remember_me,
        )
        self._db.add(rt)
        self._db.flush()
        return rt

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return (
            self._db.query(RefreshToken)
            .filter(RefreshToken.token_hash == token_hash)
            .first()
        )

    def revoke(self, refresh_token: RefreshToken) -> None:
        refresh_token.revoked_at = datetime.now(tz=timezone.utc)
        self._db.flush()

    def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        now = datetime.now(tz=timezone.utc)
        self._db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )


class PasswordResetRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self, user_id: uuid.UUID, token_hash: str, expires_at: datetime
    ) -> PasswordReset:
        pr = PasswordReset(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self._db.add(pr)
        self._db.flush()
        return pr

    def get_by_hash(self, token_hash: str) -> PasswordReset | None:
        return (
            self._db.query(PasswordReset)
            .filter(PasswordReset.token_hash == token_hash)
            .first()
        )

    def mark_used(self, reset: PasswordReset) -> None:
        reset.used_at = datetime.now(tz=timezone.utc)
        self._db.flush()
