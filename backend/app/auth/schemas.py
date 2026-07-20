"""Pydantic request/response models — mirror openapi.yaml component schemas."""
from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


# ---------------------------------------------------------------------------
# Shared / response models
# ---------------------------------------------------------------------------


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str
    created_at: datetime

    @classmethod
    def from_user(cls, user: Any) -> "UserResponse":
        return cls(
            id=str(user.id),
            full_name=user.full_name,
            email=user.email,
            created_at=user.created_at,
        )


class TokenPair(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    full_name: str
    email: str
    password: str
    confirm_password: str
    accept_terms: bool


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    email: str
    password: str
    remember_me: bool = False


# ---------------------------------------------------------------------------
# Forgot password
# ---------------------------------------------------------------------------


class ForgotPasswordRequest(BaseModel):
    email: str


# ---------------------------------------------------------------------------
# Reset password
# ---------------------------------------------------------------------------


class ResetPasswordRequest(BaseModel):
    """Request body for POST /auth/reset-password.

    Fields
    ------
    token           The raw (unhashed) reset token from the email link query string.
    password        The new password — must satisfy policy P1–P4.
    confirm_password Must equal password (BR-07).
    """

    token: str
    password: str
    confirm_password: str
