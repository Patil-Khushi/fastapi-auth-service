import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class RefreshToken(Base):
    """
    Maps to the `refresh_tokens` table defined in schema.sql.

    Columns
    -------
    id           UUID v4 primary key
    user_id      FK -> users.id ON DELETE CASCADE
    token_hash   VARCHAR(64) — SHA-256 hex of the opaque refresh token
    expires_at   TIMESTAMPTZ — TTL determined by remember_me flag:
                   remember_me=False -> REFRESH_TOKEN_TTL_DAYS
                   remember_me=True  -> REFRESH_TOKEN_TTL_DAYS_EXTENDED
    revoked_at   TIMESTAMPTZ — NULL while active; set on logout/rotation
    remember_me  BOOLEAN DEFAULT false — drives extended session lifetime
    created_at   TIMESTAMPTZ DEFAULT now()
    """

    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    remember_me: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="When True the token was issued with extended TTL (login.remember_me=true)",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationship
    user: Mapped["User"] = relationship(  # noqa: F821
        "User",
        back_populates="refresh_tokens",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<RefreshToken id={self.id} user_id={self.user_id} "
            f"remember_me={self.remember_me} revoked={self.revoked_at is not None}>"
        )
