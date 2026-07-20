import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class PasswordReset(Base):
    """
    Maps to the `password_resets` table defined in schema.sql.

    Columns
    -------
    id          UUID v4 primary key
    user_id     FK -> users.id ON DELETE CASCADE
    token_hash  VARCHAR(64) — SHA-256 hex of the emailed token (NFR-04)
    expires_at  TIMESTAMPTZ — now() + RESET_TOKEN_TTL_MINUTES at issue time (BR-10)
    used_at     TIMESTAMPTZ — NULL until consumed (single-use, BR-10)
    created_at  TIMESTAMPTZ DEFAULT now()

    Constraints (mirrored from schema.sql)
    ----------------------------------------
    password_resets_pkey               PRIMARY KEY (id)
    password_resets_token_unique       UNIQUE (token_hash)
    password_resets_user_fk            FK users(id) ON DELETE CASCADE
    password_resets_expiry_after_creation  CHECK (expires_at > created_at)

    Indexes
    -------
    idx_password_resets_user    (user_id)
    idx_password_resets_expires (expires_at)
    idx_password_resets_hash    (token_hash)
    """

    __tablename__ = "password_resets"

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
        comment="SHA-256 hex digest of the raw emailed token — raw token is never stored",
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        comment="BR-10: set to now() + RESET_TOKEN_TTL_MINUTES at issuance",
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
        comment="NULL until the token is consumed; non-NULL means single-use exhausted",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationship — back-populates User.password_resets
    user: Mapped["User"] = relationship(  # noqa: F821
        "User",
        back_populates="password_resets",
    )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @property
    def is_expired(self) -> bool:
        """True when the token has passed its expiry timestamp."""
        from datetime import timezone
        now = datetime.now(tz=timezone.utc)
        expires = (
            self.expires_at
            if self.expires_at.tzinfo is not None
            else self.expires_at.replace(tzinfo=timezone.utc)
        )
        return expires < now

    @property
    def is_used(self) -> bool:
        """True when the token has already been consumed."""
        return self.used_at is not None

    @property
    def is_valid(self) -> bool:
        """True only when the token is neither expired nor already used."""
        return not self.is_expired and not self.is_used

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<PasswordReset id={self.id} user_id={self.user_id} "
            f"used={self.is_used} expired={self.is_expired}>"
        )
