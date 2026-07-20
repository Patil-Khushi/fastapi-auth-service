import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    """
    Maps to the `users` table defined in schema.sql.

    Columns
    -------
    id            UUID v4 primary key
    full_name     VARCHAR(120) — 1-120 chars (stripped); BR-08
    email         CITEXT unique — lower-cased by the repository layer; BR-01
    password_hash VARCHAR(255) — bcrypt hash; plaintext never stored; NFR-04
    is_active     BOOLEAN DEFAULT true
    created_at    TIMESTAMPTZ DEFAULT now()
    updated_at    TIMESTAMPTZ DEFAULT now() — maintained by DB trigger

    Constraints (mirrored from schema.sql)
    ----------------------------------------
    users_pkey             PRIMARY KEY (id)
    users_email_unique     UNIQUE (email)         — BR-01
    users_email_format     CHECK email regex       — BR-01
    users_full_name_length CHECK 1-120 chars       — BR-08

    Relationships
    -------------
    refresh_tokens  — User 1—* RefreshToken  (cascade delete)
    password_resets — User 1—* PasswordReset (cascade delete)
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    full_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
        unique=True,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(  # noqa: F821
        "RefreshToken",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    password_resets: Mapped[list["PasswordReset"]] = relationship(  # noqa: F821
        "PasswordReset",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="PasswordReset.created_at.desc()",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User id={self.id} email={self.email!r} active={self.is_active}>"
