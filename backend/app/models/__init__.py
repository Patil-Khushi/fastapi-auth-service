"""SQLAlchemy model package.

Importing this package ensures that Base.metadata knows about every mapped
table, which is required by:
  - Base.metadata.create_all()  (tests / initial setup)
  - Alembic autogenerate
  - Any code that inspects the ORM registry

Do NOT remove any import — each one registers the model's __tablename__
with the shared DeclarativeBase.
"""
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.models.password_reset import PasswordReset

__all__ = ["User", "RefreshToken", "PasswordReset"]
