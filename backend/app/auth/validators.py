"""Server-side validators.

Messages are copied VERBATIM from validation-rules.md.
Rule order is identical to the spec.
"""
import re
from typing import Any

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


# ---------------------------------------------------------------------------
# §1 — Password policy  (P1–P4; P5 is OFF)
# ---------------------------------------------------------------------------


def validate_password(password: str) -> str | None:
    """Return the first violated rule message, or None if compliant."""
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return "Password must contain an uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must contain a lowercase letter."
    if not re.search(r"[0-9]", password):
        return "Password must contain a number."
    return None


# ---------------------------------------------------------------------------
# §2.1 — Register
# ---------------------------------------------------------------------------


def validate_register(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    accept_terms: bool,
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []

    # fullName
    if not full_name or not full_name.strip():
        errors.append({"field": "fullName", "message": "Full name is required."})
    elif len(full_name.strip()) > 120:
        errors.append({"field": "fullName", "message": "Full name must be 120 characters or fewer."})

    # email
    if not email or not email.strip():
        errors.append({"field": "email", "message": "Email is required."})
    elif not EMAIL_REGEX.match(email.strip()):
        errors.append({"field": "email", "message": "Enter a valid email address."})

    # password
    pw_error = validate_password(password)
    if pw_error:
        errors.append({"field": "password", "message": pw_error})

    # confirmPassword
    if not confirm_password:
        errors.append({"field": "confirmPassword", "message": "Please confirm your password."})
    elif confirm_password != password:
        errors.append({"field": "confirmPassword", "message": "Passwords do not match."})

    # acceptTerms
    if not accept_terms:
        errors.append({"field": "acceptTerms", "message": "You must accept the Terms to continue."})

    return errors


# ---------------------------------------------------------------------------
# §2.2 — Login
# ---------------------------------------------------------------------------


def validate_login(email: str, password: str) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []

    if not email or not email.strip():
        errors.append({"field": "email", "message": "Email is required."})
    elif not EMAIL_REGEX.match(email.strip()):
        errors.append({"field": "email", "message": "Enter a valid email address."})

    if not password:
        errors.append({"field": "password", "message": "Password is required."})

    return errors


# ---------------------------------------------------------------------------
# §2.3 — Forgot password
# ---------------------------------------------------------------------------


def validate_forgot_password(email: str) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []

    if not email or not email.strip():
        errors.append({"field": "email", "message": "Email is required."})
    elif not EMAIL_REGEX.match(email.strip()):
        errors.append({"field": "email", "message": "Enter a valid email address."})

    return errors


# ---------------------------------------------------------------------------
# §2.4 — Reset password
# ---------------------------------------------------------------------------


def validate_reset_password(
    password: str,
    confirm_password: str,
) -> list[dict[str, Any]]:
    """
    Validate the new password and its confirmation.

    Rule order (per §1 and §2.4):
      P1: length >= 8
      P2: uppercase letter
      P3: lowercase letter
      P4: number
      P5: special character (OFF — not enforced)
      confirmPassword: required, then must equal password
    """
    errors: list[dict[str, Any]] = []

    # Password policy (P1–P4)
    pw_error = validate_password(password)
    if pw_error:
        errors.append({"field": "password", "message": pw_error})

    # confirmPassword
    if not confirm_password:
        errors.append({"field": "confirmPassword", "message": "Please confirm your password."})
    elif confirm_password != password:
        errors.append({"field": "confirmPassword", "message": "Passwords do not match."})

    return errors
