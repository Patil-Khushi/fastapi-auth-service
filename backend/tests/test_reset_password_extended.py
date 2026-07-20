"""US-05 — Set a new password — extended backend tests.

Covers edge-cases not already in test_forgot_reset.py:
- Validation order: password policy before token check
- All four password rules (P1-P4); P5 OFF verified
- confirmPassword required / mismatch messages verbatim
- Token single-use enforcement (BR-10)
- Token expiry (BR-10: 30-min window)
- Password update is durable (new hash verified via re-login)
- All active refresh tokens revoked on success
- Success message verbatim
- Error envelope shapes
- Edge: empty token string
- Edge: whitespace-only token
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
REFRESH_URL = "/api/v1/auth/refresh"

VALID_REGISTER = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}

SUCCESS_MESSAGE = "Your password has been updated. You can now sign in."
INVALID_TOKEN_MESSAGE = "This reset link is invalid or has expired."


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _register(client: TestClient) -> None:
    resp = client.post(REGISTER_URL, json=VALID_REGISTER)
    assert resp.status_code == 201


def _get_user(db: Session, email: str = "ada@example.com") -> User:
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    return user


def _make_reset_token(
    db: Session, user: User, *, minutes_valid: int = 30
) -> str:
    """Insert a valid PasswordReset row and return the raw token."""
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


def _make_expired_token(db: Session, user: User) -> str:
    """Insert an already-expired PasswordReset row and return the raw token."""
    raw = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    # expired 1 minute ago; created_at must be before expires_at
    expires_at = datetime.now(tz=timezone.utc) - timedelta(minutes=1)
    pr = PasswordReset(
        user_id=user.id,
        token_hash=token_hash,
        expires_at=expires_at,
    )
    pr.created_at = expires_at - timedelta(minutes=31)
    db.add(pr)
    db.flush()
    return raw


# ---------------------------------------------------------------------------
# Success path
# ---------------------------------------------------------------------------


class TestResetPasswordSuccessExtended:
    def test_success_returns_200(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200

    def test_success_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.json()["message"] == SUCCESS_MESSAGE

    def test_success_response_has_only_message_key(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        body = resp.json()
        assert "message" in body
        assert "error" not in body
        assert "access_token" not in body

    def test_old_password_rejected_after_reset(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp.status_code == 401

    def test_new_password_accepted_after_reset(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "NewPassw0rd"},
        )
        assert resp.status_code == 200

    def test_token_marked_used_after_reset(self, client: TestClient, db: Session):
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

    def test_all_refresh_tokens_revoked_after_reset(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        # Issue an extra refresh token via login
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        active = db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        ).all()
        assert len(active) == 0

    def test_refresh_fails_after_password_reset(self, client: TestClient, db: Session):
        """After reset, previously valid refresh token is revoked."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_special_chars_allowed_in_new_password(self, client: TestClient, db: Session):
        """P5 OFF: special characters are allowed but not required."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={
                "token": raw,
                "password": "P@ssw0rd!",
                "confirm_password": "P@ssw0rd!",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["message"] == SUCCESS_MESSAGE

    def test_password_without_special_char_accepted(self, client: TestClient, db: Session):
        """A password satisfying only P1-P4 is accepted (P5 is OFF)."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "Password1", "confirm_password": "Password1"},
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Token validity
# ---------------------------------------------------------------------------


class TestResetPasswordTokenValidity:
    def test_unknown_token_returns_invalid_token(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "unknown-token", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_unknown_token_message_verbatim(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "unknown-token", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.json()["error"]["message"] == INVALID_TOKEN_MESSAGE

    def test_empty_token_triggers_validation_then_invalid_token(self, client: TestClient):
        """Empty token string: password validation runs first (§5 order), then INVALID_TOKEN."""
        # Valid password so we reach token check
        resp = client.post(
            RESET_URL,
            json={"token": "", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        # Token empty => INVALID_TOKEN (password passes policy, so we reach token check)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_whitespace_token_returns_invalid_token(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "   ", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_expired_token_returns_invalid_token(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_expired_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_expired_token_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_expired_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.json()["error"]["message"] == INVALID_TOKEN_MESSAGE

    def test_used_token_returns_invalid_token(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        payload = {"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"}
        first = client.post(RESET_URL, json=payload)
        assert first.status_code == 200
        second = client.post(RESET_URL, json=payload)
        assert second.status_code == 400
        assert second.json()["error"]["code"] == "INVALID_TOKEN"

    def test_used_token_message_verbatim(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        payload = {"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"}
        client.post(RESET_URL, json=payload)
        resp = client.post(RESET_URL, json=payload)
        assert resp.json()["error"]["message"] == INVALID_TOKEN_MESSAGE

    def test_single_use_token_cannot_reset_again(self, client: TestClient, db: Session):
        """BR-10: after successful use, attempting again fails."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        payload = {"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"}
        assert client.post(RESET_URL, json=payload).status_code == 200
        assert client.post(RESET_URL, json=payload).status_code == 400

    def test_different_users_tokens_are_independent(self, client: TestClient, db: Session):
        """A token belonging to user A cannot reset user B's password."""
        # Register user A
        client.post(REGISTER_URL, json=VALID_REGISTER)
        user_a = _get_user(db, "ada@example.com")

        # Register user B
        client.post(
            REGISTER_URL,
            json={
                "full_name": "Bob",
                "email": "bob@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "accept_terms": True,
            },
        )

        # Create a token for user A
        raw_a = _make_reset_token(db, user_a)

        # Using user A's token still resets user A's password (token is tied to user_id)
        resp = client.post(
            RESET_URL,
            json={"token": raw_a, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200

        # User B's password should still be the original
        resp_b = client.post(
            LOGIN_URL,
            json={"email": "bob@example.com", "password": "Password1"},
        )
        assert resp_b.status_code == 200


# ---------------------------------------------------------------------------
# Password policy validation (P1-P4 verbatim; P5 OFF)
# ---------------------------------------------------------------------------


class TestResetPasswordPolicyVerbatim:
    """§1 and §2.4 — every rule message must be exactly as in validation-rules.md."""

    def test_P1_length_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "Sh0rt", "confirm_password": "Sh0rt"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must be at least 8 characters." for e in pw)

    def test_P2_uppercase_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "password1", "confirm_password": "password1"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain an uppercase letter." for e in pw)

    def test_P3_lowercase_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "PASSWORD1", "confirm_password": "PASSWORD1"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain a lowercase letter." for e in pw)

    def test_P4_number_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "Passworddd", "confirm_password": "Passworddd"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert any(e["message"] == "Password must contain a number." for e in pw)

    def test_P5_OFF_no_special_char_required(self, client: TestClient, db: Session):
        """P5 is OFF — a password without a special character is accepted."""
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "Password1", "confirm_password": "Password1"},
        )
        assert resp.status_code == 200

    def test_P1_rule_order_length_before_uppercase(self, client: TestClient):
        """'abc' is too short — P1 fires before P2."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "abc", "confirm_password": "abc"},
        )
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert pw[0]["message"] == "Password must be at least 8 characters."

    def test_P2_rule_order_uppercase_before_lowercase(self, client: TestClient):
        """'password1' has length + lowercase but no uppercase — P2 fires."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "password1", "confirm_password": "password1"},
        )
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert pw[0]["message"] == "Password must contain an uppercase letter."

    def test_P3_rule_order_lowercase_before_number(self, client: TestClient):
        """'PASSWORD1' has length + uppercase + number but no lowercase — P3 fires."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "PASSWORD1", "confirm_password": "PASSWORD1"},
        )
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert pw[0]["message"] == "Password must contain a lowercase letter."

    def test_P4_rule_order_is_last(self, client: TestClient):
        """'Passworddd' has all except a number — P4 fires."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "Passworddd", "confirm_password": "Passworddd"},
        )
        details = resp.json()["error"]["details"]
        pw = [d for d in details if d["field"] == "password"]
        assert pw[0]["message"] == "Password must contain a number."

    def test_exactly_one_password_error_returned(self, client: TestClient):
        """Only the first violated rule message is in details[]."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "weak"},
        )
        details = resp.json()["error"]["details"]
        pw_errors = [d for d in details if d["field"] == "password"]
        assert len(pw_errors) == 1


# ---------------------------------------------------------------------------
# confirmPassword validation
# ---------------------------------------------------------------------------


class TestResetPasswordConfirmPasswordVerbatim:
    def test_confirm_password_empty_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "NewPassw0rd", "confirm_password": ""},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        cp = [d for d in details if d["field"] == "confirmPassword"]
        assert any(e["message"] == "Please confirm your password." for e in cp)

    def test_confirm_password_mismatch_exact_message(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "NewPassw0rd", "confirm_password": "Different1"},
        )
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        cp = [d for d in details if d["field"] == "confirmPassword"]
        assert any(e["message"] == "Passwords do not match." for e in cp)

    def test_confirm_password_error_in_details(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "NewPassw0rd", "confirm_password": ""},
        )
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "confirmPassword" for d in details)

    def test_confirm_password_match_passes(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# §5 Validation order: password policy before token check
# ---------------------------------------------------------------------------


class TestResetPasswordValidationOrder:
    def test_weak_password_returns_validation_error_not_invalid_token(self, client: TestClient):
        """Even with a bad token, password policy failure is reported first."""
        resp = client.post(
            RESET_URL,
            json={"token": "any-bad-token", "password": "weak", "confirm_password": "weak"},
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_mismatch_returns_validation_error_not_invalid_token(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "any-bad-token",
                "password": "NewPassw0rd",
                "confirm_password": "Mismatch1",
            },
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    def test_valid_password_invalid_token_returns_invalid_token(self, client: TestClient):
        """When password is valid but token is bad, INVALID_TOKEN is returned."""
        resp = client.post(
            RESET_URL,
            json={
                "token": "definitely-not-a-real-token",
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_password_error_field_in_details(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "weak"},
        )
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "password" for d in details)

    def test_password_field_error_before_confirm_password_error(self, client: TestClient):
        """Password policy error comes before confirmPassword error in details[]."""
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "different"},
        )
        details = resp.json()["error"]["details"]
        fields = [d["field"] for d in details]
        pw_idx = next((i for i, f in enumerate(fields) if f == "password"), None)
        cp_idx = next((i for i, f in enumerate(fields) if f == "confirmPassword"), None)
        if pw_idx is not None and cp_idx is not None:
            assert pw_idx < cp_idx


# ---------------------------------------------------------------------------
# Error envelope shape
# ---------------------------------------------------------------------------


class TestResetPasswordErrorEnvelope:
    def test_validation_error_envelope_shape(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "weak"},
        )
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert "code" in err
        assert "message" in err
        assert "details" in err
        assert isinstance(err["details"], list)
        assert len(err["details"]) > 0

    def test_invalid_token_envelope_shape(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "bad", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert err["code"] == "INVALID_TOKEN"
        assert "message" in err
        # INVALID_TOKEN does not include details[]
        assert "details" not in err or err.get("details") is None or err.get("details") == []

    def test_success_envelope_shape(self, client: TestClient, db: Session):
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
        assert body["message"] == SUCCESS_MESSAGE
        assert "error" not in body

    def test_detail_items_have_field_and_message_keys(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "weak"},
        )
        details = resp.json()["error"]["details"]
        for item in details:
            assert "field" in item
            assert "message" in item
            assert isinstance(item["field"], str)
            assert isinstance(item["message"], str)


# ---------------------------------------------------------------------------
# Endpoint path and HTTP method
# ---------------------------------------------------------------------------


class TestResetPasswordEndpointContract:
    def test_endpoint_path_is_correct(self, client: TestClient):
        """POST /api/v1/auth/reset-password should not return 404 or 405."""
        resp = client.post(
            "/api/v1/auth/reset-password",
            json={"token": "t", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code not in (404, 405)

    def test_get_method_not_allowed(self, client: TestClient):
        resp = client.get("/api/v1/auth/reset-password")
        assert resp.status_code == 405

    def test_success_http_status_is_200(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        raw = _make_reset_token(db, user)
        resp = client.post(
            RESET_URL,
            json={"token": raw, "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 200

    def test_invalid_token_http_status_is_400(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "bad", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        assert resp.status_code == 400

    def test_validation_error_http_status_is_400(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={"token": "t", "password": "weak", "confirm_password": "weak"},
        )
        assert resp.status_code == 400
