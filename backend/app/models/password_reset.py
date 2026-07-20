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
    token_hash  VARCHAR(64) — SHA-256 hex of the emailed token
    expires_at  TIMESTAMPTZ — now() + RESET_TOKEN_TTL_MINUTES at issue time
    used_at     TIMESTAMPTZ — NULL until consumed (single-use)
    created_at  TIMESTAMPTZ DEFAULT now()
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
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    # Relationship
    user: Mapped["User"] = relationship(  # noqa: F821
        "User",
        back_populates="password_resets",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<PasswordReset id={self.id} user_id={self.user_id} "
            f"used={self.used_at is not None}>"
        )
