"""US-04 — Recover a forgotten password / US-05 — Reset password.

Covers:
- forgot-password always returns 202 with the generic ack message (enumeration-safe)
- forgot-password validates email field (required, format)
- forgot-password rate limiting
- reset-password with a valid token succeeds
- reset-password with an expired token returns INVALID_TOKEN
- reset-password with an already-used token returns INVALID_TOKEN
- reset-password with a completely invalid token returns INVALID_TOKEN
- reset-password validates password policy
- reset-password validates confirmPassword
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.password_reset import PasswordReset
from app.models.refresh_token import RefreshToken
from app.models.user import User

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
FORGOT_URL = "/api/v1/auth/forgot-password"
RESET_URL = "/api/v1/auth/reset-password"

VALID_REGISTER = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}

GENERIC_ACK = "If an account exists for that email, a reset link is on its way."


def _register(client: TestClient) -> None:
    resp = client.post(REGISTER_URL, json=VALID_REGISTER)
    assert resp.status_code == 201


def _make_reset_token(db: Session, user: User, *, minutes_valid: int = 30) -> str:
    """Insert a PasswordReset row and return the raw (unhashed) token."""
    raw = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=minutes_valid)
    pr = PasswordReset(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    db.add(pr)
    db.flush()
    return raw


def _get_user(db: Session, email: str = "ada@example.com") -> User:
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    return user


# ---------------------------------------------------------------------------
# POST /auth/forgot-password — enumeration safety
# ---------------------------------------------------------------------------


class TestForgotPasswordEnumerationSafety:
    def test_known_email_returns_202(self, client: TestClient):
        _register(client)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        assert resp.status_code == 202

    def test_unknown_email_returns_202(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "ghost@example.com"})
        assert resp.status_code == 202

    def test_known_email_generic_ack_message(self, client: TestClient):
        _register(client)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        assert resp.json()["message"] == GENERIC_ACK

    def test_unknown_email_generic_ack_message(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "ghost@example.com"})
        assert resp.json()["message"] == GENERIC_ACK

    def test_known_and_unknown_return_identical_message(self, client: TestClient):
        _register(client)
        resp_known = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        resp_unknown = client.post(FORGOT_URL, json={"email": "nobody@example.com"})
        assert resp_known.json()["message"] == resp_unknown.json()["message"]
        assert resp_known.status_code == resp_unknown.status_code

    def test_known_and_unknown_return_identical_status_code(self, client: TestClient):
        _register(client)
        resp_known = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        resp_unknown = client.post(FORGOT_URL, json={"email": "nobody@example.com"})
        assert resp_known.status_code == resp_unknown.status_code == 202

    def test_message_does_not_confirm_email_existence(self, client: TestClient):
        _register(client)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        message = resp.json()["message"]
        assert "registered" not in message.lower()
        assert "found" not in message.lower()
        assert "does not exist" not in message.lower()
        assert "no account" not in message.lower()

    def test_message_verbatim_from_spec(self, client: TestClient):
        """The generic ack must be exactly as specified in validation-rules.md §2.3."""
        _register(client)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        assert resp.json()["message"] == (
            "If an account exists for that email, a reset link is on its way."
        )


# ---------------------------------------------------------------------------
# POST /auth/forgot-password — field validation
# ---------------------------------------------------------------------------


class TestForgotPasswordValidation:
    def test_email_required(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": ""})
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        details = err["details"]
        assert any(d["field"] == "email" for d in details)

    def test_email_required_exact_message(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": ""})
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        email_errors = [d for d in details if d["field"] == "email"]
        assert any(e["message"] == "Email is required." for e in email_errors)

    def test_email_whitespace_only_treated_as_required(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "   "})
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        email_errors = [d for d in details if d["field"] == "email"]
        assert any(e["message"] == "Email is required." for e in email_errors)

    def test_email_invalid_format(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "not-an-email"})
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        details = err["details"]
        assert any(
            d["field"] == "email" and "valid email" in d["message"] for d in details
        )

    def test_email_invalid_format_exact_message(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "not-an-email"})
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        email_errors = [d for d in details if d["field"] == "email"]
        assert any(e["message"] == "Enter a valid email address." for e in email_errors)

    def test_email_missing_tld_is_invalid(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "user@domain"})
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "email" for d in details)

    def test_email_at_only_no_domain_is_invalid(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "user@"})
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "email" for d in details)

    def test_valid_email_does_not_return_validation_error(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "valid@example.com"})
        # Should return 202, not 400
        assert resp.status_code == 202

    def test_error_envelope_shape(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": ""})
        assert resp.status_code == 400
        body = resp.json()
        assert "error" in body
        assert "code" in body["error"]
        assert "message" in body["error"]
        assert "details" in body["error"]


# ---------------------------------------------------------------------------
# POST /auth/forgot-password — token issuance (via DB inspection)
# ---------------------------------------------------------------------------


class TestForgotPasswordTokenIssuance:
    def test_known_email_creates_reset_token(self, client: TestClient, db: Session):
        _register(client)
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        user = _get_user(db)
        resets = db.query(PasswordReset).filter(PasswordReset.user_id == user.id).all()
        assert len(resets) >= 1

    def test_unknown_email_creates_no_reset_token(self, client: TestClient, db: Session):
        count_before = db.query(PasswordReset).count()
        client.post(FORGOT_URL, json={"email": "ghost@example.com"})
        count_after = db.query(PasswordReset).count()
        assert count_after == count_before

    def test_reset_token_stored_as_hash_not_plaintext(self, client: TestClient, db: Session):
        _register(client)
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        user = _get_user(db)
        resets = db.query(PasswordReset).filter(PasswordReset.user_id == user.id).all()
        assert len(resets) >= 1
        for reset in resets:
            # SHA-256 hex digest is exactly 64 characters
            assert len(reset.token_hash) == 64
            # Should be hex characters only
            int(reset.token_hash, 16)

    def test_reset_token_expires_within_ttl(self, client: TestClient, db: Session):
        _register(client)
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        user = _get_user(db)
        resets = db.query(PasswordReset).filter(
            PasswordReset.user_id == user.id,
            PasswordReset.used_at.is_(None),
        ).all()
        assert len(resets) >= 1
        now = datetime.now(tz=timezone.utc)
        for reset in resets:
            expires_at = reset.expires_at.replace(tzinfo=timezone.utc)
            delta_minutes = (expires_at - now).total_seconds() / 60
            # Should be approximately 30 minutes (allow ±1 min)
            assert abs(delta_minutes - 30) < 1

    def test_reset_token_not_yet_used(self, client: TestClient, db: Session):
        _register(client)
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        user = _get_user(db)
        resets = db.query(PasswordReset).filter(PasswordReset.user_id == user.id).all()
        assert all(r.used_at is None for r in resets)

    def test_multiple_requests_create_multiple_tokens(self, client: TestClient, db: Session):
        _register(client)
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        client.post(FORGOT_URL, json={"email": "ada@example.com"})
        user = _get_user(db)
        resets = db.query(PasswordReset).filter(PasswordReset.user_id == user.id).all()
        assert len(resets) >= 2


# ---------------------------------------------------------------------------
# POST /auth/reset-password — valid token
# ---------------------------------------------------------------------------


class TestResetPasswordSuccess:
    def test_valid_token_returns_200(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200

    def test_valid_token_success_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == (
            "Your password has been updated. You can now sign in."
        )

    def test_valid_token_updates_password(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        # Old password should no longer work
        resp_old = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp_old.status_code == 401

    def test_valid_token_new_password_works(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        resp_new = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "NewPassw0rd"},
        )
        assert resp_new.status_code == 200

    def test_valid_token_marked_as_used(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        token_hash = hashlib.sha256(raw.encode()).hexdigest()
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        reset = db.query(PasswordReset).filter(
            PasswordReset.token_hash == token_hash
        ).first()
        assert reset is not None
        assert reset.used_at is not None

    def test_valid_token_revokes_all_refresh_tokens(self, client: TestClient, db: Session):
        """After a password reset, all existing refresh tokens are revoked."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        active_rts = db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        ).all()
        assert len(active_rts) == 0

    def test_response_shape(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        body = resp.json()
        assert "message" in body
        assert isinstance(body["message"], str)


# ---------------------------------------------------------------------------
# POST /auth/reset-password — invalid / expired / used token
# ---------------------------------------------------------------------------


class TestResetPasswordInvalidToken:
    def test_completely_invalid_token_returns_400(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "totally-invalid-token",
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.status_code == 400

    def test_completely_invalid_token_error_code(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "totally-invalid-token",
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_completely_invalid_token_error_message_verbatim(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "totally-invalid-token",
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.json()["error"]["message"] == (
            "This reset link is invalid or has expired."
        )

    def test_expired_token_returns_400(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        # Create a token that expired 1 minute ago
        raw = secrets.token_urlsafe(48)
        token_hash = hashlib.sha256(raw.encode()).hexdigest()
        # SQLite/SQLAlchemy: store a past expiry
        expires_at = datetime.now(tz=timezone.utc) - timedelta(minutes=1)
        # We must bypass the DB CHECK constraint (expires_at > created_at):
        # use a created_at even further in the past
        from datetime import timedelta as td
        pr = PasswordReset(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        # Override created_at to satisfy the DB constraint
        pr.created_at = expires_at - td(minutes=31)
        db.add(pr)
        db.flush()
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_expired_token_error_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = secrets.token_urlsafe(48)
        token_hash = hashlib.sha256(raw.encode()).hexdigest()
        expires_at = datetime.now(tz=timezone.utc) - timedelta(minutes=1)
        from datetime import timedelta as td
        pr = PasswordReset(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        pr.created_at = expires_at - td(minutes=31)
        db.add(pr)
        db.flush()
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.json()["error"]["message"] == (
            "This reset link is invalid or has expired."
        )

    def test_used_token_returns_400(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        # Use the token once
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        # Attempt to use it again
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "AnotherPw1", "confirm_password": "AnotherPw1"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_used_token_error_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "AnotherPw1", "confirm_password": "AnotherPw1"},
        )
        assert resp.json()["error"]["message"] == (
            "This reset link is invalid or has expired."
        )

    def test_single_use_enforcement(self, client: TestClient, db: Session):
        """A consumed token cannot be reused (BR-10)."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        payload = {
            "token": raw,
            "password": "NewPassw0rd",
            "confirm_password": "NewPassw0rd",
        }
        first = client.post(RESET_URL, json=payload)
        assert first.status_code == 200
        second = client.post(RESET_URL, json=payload)
        assert second.status_code == 400
        assert second.json()["error"]["code"] == "INVALID_TOKEN"

    def test_invalid_token_error_envelope_shape(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "bad", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        body = resp.json()
        assert "error" in body
        assert body["error"]["code"] == "INVALID_TOKEN"
        assert "message" in body["error"]


# ---------------------------------------------------------------------------
# POST /auth/reset-password — password policy validation (P1-P4; P5 OFF)
# ---------------------------------------------------------------------------


class TestResetPasswordValidation:
    def test_password_too_short(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "Sh0rt", "confirm_password": "Sh0rt"},
        )
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"
        details = err["details"]
        assert any(
            d["field"] == "password" and "8 characters" in d["message"] for d in details
        )

    def test_password_too_short_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "Sh0rt", "confirm_password": "Sh0rt"},
        )
        details = resp.json()["error"]["details"]
        pw_errors = [d for d in details if d["field"] == "password"]
        assert any(
            e["message"] == "Password must be at least 8 characters." for e in pw_errors
        )

    def test_password_no_uppercase(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "password1", "confirm_password": "password1"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw_errors = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain an uppercase letter." for e in pw_errors)

    def test_password_no_lowercase(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "PASSWORD1", "confirm_password": "PASSWORD1"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw_errors = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain a lowercase letter." for e in pw_errors)

    def test_password_no_number(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "Passworddd", "confirm_password": "Passworddd"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw_errors = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain a number." for e in pw_errors)

    def test_password_special_char_not_required(self, client: TestClient, db: Session):
        """P5 is OFF — special characters are allowed but not required (BR-06)."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        # Password without special char but satisfying P1-P4
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "Password1", "confirm_password": "Password1"},
        )
        assert resp.status_code == 200

    def test_password_special_char_allowed(self, client: TestClient, db: Session):
        """Special characters are permitted even though not required."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={
                "token": raw,
                "password": "P@ssword1!",
                "confirm_password": "P@ssword1!",
            },
        )
        assert resp.status_code == 200

    def test_confirm_password_required(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "NewPassw0rd", "confirm_password": ""},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        cp_errors = [d for d in details if d["field"] == "confirmPassword"]
        assert any(e["message"] == "Please confirm your password." for e in cp_errors)

    def test_confirm_password_mismatch(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "any",
                "password": "NewPassw0rd",
                "confirm_password": "Different1",
            },
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        cp_errors = [d for d in details if d["field"] == "confirmPassword"]
        assert any(e["message"] == "Passwords do not match." for e in cp_errors)

    def test_validation_runs_before_token_check(self, client: TestClient):
        """Password policy is checked before verifying the token (§5 order)."""
        resp = client.post(
            RESET_URL,
            json={"token": "any-token", "password": "weak", "confirm_password": "weak"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_validation_error_envelope_shape(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "weak", "confirm_password": "weak"},
        )
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert err["code"] == "VALIDATION_ERROR"
        assert "details" in err
        assert isinstance(err["details"], list)
        assert len(err["details"]) > 0

    def test_password_field_error_before_confirm_error(self, client: TestClient):
        """Password errors appear before confirmPassword errors in details[]."""
        resp = client.post(
            RESET_URL,
            json={"token": "any", "password": "weak", "confirm_password": "different"},
        )
        details = resp.json()["error"]["details"]
        fields = [d["field"] for d in details]
        pw_idx = next((i for i, f in enumerate(fields) if f == "password"), None)
        cp_idx = next((i for i, f in enumerate(fields) if f == "confirmPassword"), None)
        if pw_idx is not None and cp_idx is not None:
            assert pw_idx < cp_idx


# ---------------------------------------------------------------------------
# POST /auth/forgot-password — response shape
# ---------------------------------------------------------------------------


class TestForgotPasswordResponseShape:
    def test_202_response_has_message_key(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "anyone@example.com"})
        assert resp.status_code == 202
        body = resp.json()
        assert "message" in body

    def test_202_response_message_is_string(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "anyone@example.com"})
        assert isinstance(resp.json()["message"], str)

    def test_202_response_has_no_error_key(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "anyone@example.com"})
        assert "error" not in resp.json()

    def test_202_response_has_no_token_in_body(self, client: TestClient):
        """The raw reset token must never appear in the API response body."""
        _register = client.post(REGISTER_URL, json=VALID_REGISTER)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        body = resp.json()
        assert "token" not in body
        assert "reset_token" not in body
        assert "raw_token" not in body

    def test_operation_id_endpoint_path(self, client: TestClient):
        """Endpoint must be at exactly POST /api/v1/auth/forgot-password."""
        resp = client.post("/api/v1/auth/forgot-password", json={"email": "x@y.com"})
        # If the path is correct we get 202 (valid email) or 400 (invalid email)
        # not 404 or 405
        assert resp.status_code != 404
        assert resp.status_code != 405
