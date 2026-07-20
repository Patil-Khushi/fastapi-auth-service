from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# Error codes (from validation-rules.md §4)
# ---------------------------------------------------------------------------

VALIDATION_ERROR = "VALIDATION_ERROR"
INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
EMAIL_TAKEN = "EMAIL_TAKEN"
INVALID_TOKEN = "INVALID_TOKEN"
UNAUTHORIZED = "UNAUTHORIZED"
RATE_LIMITED = "RATE_LIMITED"
INTERNAL_ERROR = "INTERNAL_ERROR"


# ---------------------------------------------------------------------------
# Application exception types
# ---------------------------------------------------------------------------


@dataclass
class AppError(Exception):
    """Base application error."""
    code: str
    message: str
    status_code: int
    details: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        super().__init__(self.message)


class ValidationAppError(AppError):
    def __init__(self, details: list[dict[str, Any]]) -> None:
        super().__init__(
            code=VALIDATION_ERROR,
            message="One or more fields are invalid.",
            status_code=400,
            details=details,
        )


class InvalidCredentialsError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code=INVALID_CREDENTIALS,
            message="Invalid email or password.",
            status_code=401,
        )


class EmailTakenError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code=EMAIL_TAKEN,
            message="That email is already registered.",
            status_code=409,
        )


class InvalidTokenError(AppError):
    def __init__(self, message: str = "This reset link is invalid or has expired.") -> None:
        super().__init__(
            code=INVALID_TOKEN,
            message=message,
            status_code=400,
        )


class UnauthorizedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code=UNAUTHORIZED,
            message="You must be signed in to do that.",
            status_code=401,
        )


class RateLimitedError(AppError):
    def __init__(self) -> None:
        super().__init__(
            code=RATE_LIMITED,
            message="Too many attempts. Please try again later.",
            status_code=429,
        )
