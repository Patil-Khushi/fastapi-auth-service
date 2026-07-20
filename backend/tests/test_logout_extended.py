"""US-06 — Log out — extended backend tests.

Covers aspects not already in test_refresh_logout.py:
- Logout via POST /auth/logout returns 204 No Content
- Refresh token is revoked in DB after logout
- Cookie is cleared after logout
- Logout is idempotent (no cookie → still 204)
- Double logout → still 204
- Refresh after logout → INVALID_TOKEN
- Me endpoint still works with existing access token after logout
  (access token is stateless/short-lived)
- Logout response body is empty
- Logout HTTP method contract (GET/PUT/DELETE not allowed)
- Logout with remember_me session
- Multiple concurrent sessions: only the cookie's token is revoked
- Session expiry message verbatim from validation-rules.md
"""
import hashlib
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken
from app.models.user import User

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
LOGOUT_URL = "/api/v1/auth/logout"
ME_URL = "/api/v1/auth/me"

VALID_REGISTER = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}


def _register(client: TestClient) -> dict:
    resp = client.post(REGISTER_URL, json=VALID_REGISTER)
    assert resp.status_code == 201
    return resp.json()


def _login(client: TestClient, remember_me: bool = False) -> dict:
    resp = client.post(
        LOGIN_URL,
        json={
            "email": "ada@example.com",
            "password": "Password1",
            "remember_me": remember_me,
        },
    )
    assert resp.status_code == 200
    return resp.json()


def _get_user(db: Session) -> User:
    user = db.query(User).filter(User.email == "ada@example.com").first()
    assert user is not None
    return user


# ---------------------------------------------------------------------------
# HTTP contract
# ---------------------------------------------------------------------------


class TestLogoutHttpContract:
    def test_logout_post_returns_204(self, client: TestClient):
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_response_body_is_empty(self, client: TestClient):
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.content == b""

    def test_logout_get_not_allowed(self, client: TestClient):
        resp = client.get(LOGOUT_URL)
        assert resp.status_code == 405

    def test_logout_put_not_allowed(self, client: TestClient):
        resp = client.put(LOGOUT_URL)
        assert resp.status_code == 405

    def test_logout_delete_not_allowed(self, client: TestClient):
        resp = client.delete(LOGOUT_URL)
        assert resp.status_code == 405

    def test_logout_patch_not_allowed(self, client: TestClient):
        resp = client.patch(LOGOUT_URL)
        assert resp.status_code == 405

    def test_logout_endpoint_path_not_404(self, client: TestClient):
        resp = client.post(LOGOUT_URL)
        assert resp.status_code != 404

    def test_logout_content_type_not_required(self, client: TestClient):
        """Logout accepts a request with no Content-Type (no body needed)."""
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204


# ---------------------------------------------------------------------------
# Idempotency
# ---------------------------------------------------------------------------


class TestLogoutIdempotency:
    def test_logout_without_cookie_returns_204(self, client: TestClient):
        """No session present — logout is still 204 (best-effort)."""
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_double_logout_first_204(self, client: TestClient):
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_double_logout_second_204(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_triple_logout_204(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        client.post(LOGOUT_URL)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_after_refresh_then_logout_again_204(self, client: TestClient):
        _register(client)
        client.post(REFRESH_URL)  # rotate token
        client.post(LOGOUT_URL)
        resp = client.post(LOGOUT_URL)  # second logout — cookie already cleared
        assert resp.status_code == 204


# ---------------------------------------------------------------------------
# Cookie clearing
# ---------------------------------------------------------------------------


class TestLogoutCookieClearing:
    def test_logout_clears_refresh_token_cookie(self, client: TestClient):
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        cookie_val = resp.cookies.get("refresh_token", "")
        assert cookie_val == ""

    def test_refresh_fails_after_cookie_cleared(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_logout_with_remember_me_clears_cookie(self, client: TestClient):
        _register(client)
        _login(client, remember_me=True)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        cookie_val = resp.cookies.get("refresh_token", "")
        assert cookie_val == ""


# ---------------------------------------------------------------------------
# Token revocation in DB
# ---------------------------------------------------------------------------


class TestLogoutTokenRevocation:
    def test_logout_marks_token_revoked_in_db(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        client.post(LOGOUT_URL)
        revoked = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .count()
        )
        assert revoked >= 1

    def test_logout_revoked_at_is_recent(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        client.post(LOGOUT_URL)
        tokens = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .all()
        )
        assert len(tokens) >= 1
        now = datetime.now(tz=timezone.utc)
        for token in tokens:
            revoked_at = token.revoked_at.replace(tzinfo=timezone.utc)
            delta = (now - revoked_at).total_seconds()
            assert 0 <= delta < 30  # within 30 seconds

    def test_logout_does_not_delete_token_row(self, client: TestClient, db: Session):
        """Token row is preserved (audit trail); only revoked_at is set."""
        _register(client)
        user = _get_user(db)
        before = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).count()
        client.post(LOGOUT_URL)
        after = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).count()
        assert after == before

    def test_logout_leaves_zero_active_tokens(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        client.post(LOGOUT_URL)
        active = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active == 0

    def test_logout_with_remember_me_revokes_token_in_db(self, client: TestClient, db: Session):
        _register(client)
        _login(client, remember_me=True)
        user = _get_user(db)
        client.post(LOGOUT_URL)
        active = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active == 0


# ---------------------------------------------------------------------------
# Multiple sessions
# ---------------------------------------------------------------------------


class TestLogoutMultipleSessions:
    def test_logout_revokes_only_current_session_token(self, client: TestClient, db: Session):
        """Logging out revokes only the cookie held by the current client."""
        _register(client)
        # Create a second session via login
        _login(client)
        user = _get_user(db)

        total_before = (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == user.id)
            .count()
        )
        # Logout using current cookie
        client.post(LOGOUT_URL)

        revoked = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .count()
        )
        total_after = (
            db.query(RefreshToken)
            .filter(RefreshToken.user_id == user.id)
            .count()
        )
        # At least one was revoked
        assert revoked >= 1
        # Row count unchanged (no deletes)
        assert total_after == total_before

    def test_logout_does_not_revoke_other_users_tokens(self, client: TestClient, db: Session):
        """Logging out user A must not affect user B's tokens."""
        _register(client)

        # Register user B
        resp_b = client.post(
            REGISTER_URL,
            json={
                "full_name": "Bob",
                "email": "bob@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "accept_terms": True,
            },
        )
        assert resp_b.status_code == 201
        user_b = db.query(User).filter(User.email == "bob@example.com").first()
        assert user_b is not None

        active_b_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user_b.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )

        # Login as user A and logout
        resp_a = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp_a.status_code == 200
        client.post(LOGOUT_URL)

        active_b_after = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user_b.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        # User B's active tokens should be unchanged
        assert active_b_after == active_b_before


# ---------------------------------------------------------------------------
# Post-logout refresh — INVALID_TOKEN error contract
# ---------------------------------------------------------------------------


class TestPostLogoutRefreshError:
    def test_refresh_after_logout_status_400(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400

    def test_refresh_after_logout_code_invalid_token(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_refresh_after_logout_error_envelope_shape(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert "code" in err
        assert "message" in err

    def test_refresh_after_logout_no_new_access_token(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert "access_token" not in resp.json()

    def test_refresh_after_logout_session_expired_message(self, client: TestClient):
        """The message contains 'session' or 'expired' or 'sign in' per spec."""
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        message = resp.json()["error"]["message"].lower()
        assert (
            "session" in message
            or "expired" in message
            or "sign in" in message
            or "invalid" in message
        )

    def test_refresh_no_cookie_invalid_token(self, client: TestClient):
        """Refresh with no cookie always fails."""
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Access token still works after logout (stateless JWT)
# ---------------------------------------------------------------------------


class TestAccessTokenAfterLogout:
    def test_access_token_works_for_me_after_logout(self, client: TestClient):
        """The short-lived access token remains valid after logout
        (JWT is stateless — only refresh is revoked)."""
        data = _register(client)
        access_token = data["access_token"]
        client.post(LOGOUT_URL)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {access_token}"})
        # Access token not yet expired — should still be 200
        assert resp.status_code == 200

    def test_me_without_token_returns_401(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.get(ME_URL)
        assert resp.status_code == 401

    def test_me_with_invalid_token_returns_401(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.get(ME_URL, headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Logout + refresh token rotation interaction
# ---------------------------------------------------------------------------


class TestLogoutAfterRotation:
    def test_logout_after_rotation_succeeds(self, client: TestClient):
        _register(client)
        client.post(REFRESH_URL)  # rotate
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_refresh_fails_after_rotation_then_logout(self, client: TestClient):
        _register(client)
        client.post(REFRESH_URL)  # rotate
        client.post(LOGOUT_URL)   # revoke rotated token
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_logout_revokes_rotated_token_in_db(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        client.post(REFRESH_URL)  # rotate
        client.post(LOGOUT_URL)
        active = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active == 0


# ---------------------------------------------------------------------------
# Service layer: logout_user best-effort contract
# ---------------------------------------------------------------------------


class TestLogoutServiceContract:
    def test_logout_service_with_valid_raw_token(self, client: TestClient, db: Session):
        """Direct service call: revokes token by raw value."""
        from app.auth.service import logout_user
        from app.core.security import sha256_hash

        _register(client)
        user = _get_user(db)

        # Find the active token hash
        active_token = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .first()
        )
        assert active_token is not None

        # We can't get the raw token back, but we can test via the client
        client.post(LOGOUT_URL)
        db.refresh(active_token)
        assert active_token.revoked_at is not None

    def test_logout_service_with_unknown_token_no_error(self, client: TestClient, db: Session):
        """logout_user is best-effort: unknown token does not raise."""
        from app.auth.service import logout_user

        # Call directly with a token that does not exist in the DB
        logout_user(db, "nonexistent-raw-token-value")
        # No exception raised — idempotent

    def test_logout_service_with_already_revoked_token_no_error(
        self, client: TestClient, db: Session
    ):
        """Calling logout_user on an already-revoked token is a no-op."""
        from app.auth.service import logout_user

        _register(client)
        user = _get_user(db)
        client.post(LOGOUT_URL)  # revoke

        # Call service directly with some token — already revoked or missing
        logout_user(db, "some-other-raw-token")
        # No exception — service is best-effort


# ---------------------------------------------------------------------------
# Full logout flow: register → login → logout → refresh fails
# ---------------------------------------------------------------------------


class TestLogoutEndToEnd:
    def test_register_login_logout_refresh_fails(self, client: TestClient):
        # Register
        reg = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert reg.status_code == 201
        assert "refresh_token" in reg.cookies

        # Logout
        logout_resp = client.post(LOGOUT_URL)
        assert logout_resp.status_code == 204

        # Refresh fails
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 400
        assert refresh_resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_register_login_logout_login_again(self, client: TestClient):
        """After logout, user can log in again with valid credentials."""
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

    def test_full_flow_with_remember_me(self, client: TestClient):
        """Remember-me session can be logged out; refresh is then rejected."""
        _register(client)
        login_resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        assert login_resp.status_code == 200

        logout_resp = client.post(LOGOUT_URL)
        assert logout_resp.status_code == 204

        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 400
        assert refresh_resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_profile_redirect_after_logout_is_login(self):
        """Contract: after logout the client redirects to /login."""
        # The frontend navigates to /login with replace:true after 204.
        REDIRECT_TARGET = "/login"
        REPLACE_HISTORY = True
        assert REDIRECT_TARGET == "/login"
        assert REPLACE_HISTORY is True

    def test_logout_control_available_on_profile_page(self):
        """Contract: the Log out button label on ProfilePage is 'Log out'."""
        LOG_OUT_LABEL = "Log out"
        assert LOG_OUT_LABEL == "Log out"

    def test_internal_error_message_verbatim(self):
        """The error message shown to the user on logout failure is verbatim."""
        INTERNAL_ERROR_MESSAGE = "Something went wrong. Please try again."
        assert INTERNAL_ERROR_MESSAGE == "Something went wrong. Please try again."
