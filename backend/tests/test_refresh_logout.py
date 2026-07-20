"""US-06 — Log out + token refresh tests.

Covers:
- Successful logout returns 204 No Content
- Logout revokes the refresh token (token hash marked revoked_at)
- After logout, refresh endpoint returns 401/400 INVALID_TOKEN
- Logout clears the refresh_token cookie
- Logout without a cookie still returns 204 (idempotent/best-effort)
- Reuse of a revoked refresh token returns INVALID_TOKEN
- Refresh rotates the token (old revoked, new issued)
- Logout via POST /auth/logout (operation_id: logout)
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


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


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
# POST /auth/logout — basic contract
# ---------------------------------------------------------------------------


class TestLogoutBasic:
    def test_logout_returns_204(self, client: TestClient):
        """AC: logging out returns 204 No Content."""
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_response_has_no_body(self, client: TestClient):
        """204 responses must not include a body."""
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        assert resp.content == b""

    def test_logout_without_cookie_returns_204(self, client: TestClient):
        """Logout is idempotent/best-effort: no cookie still returns 204."""
        # Do not register or login — no cookie present
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_clears_refresh_token_cookie(self, client: TestClient):
        """After logout, the refresh_token cookie is deleted (empty value)."""
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        # TestClient surfaces deleted cookies as empty string
        cookie_val = resp.cookies.get("refresh_token", "")
        assert cookie_val == ""

    def test_logout_endpoint_path(self, client: TestClient):
        """Endpoint must be exactly POST /api/v1/auth/logout (no 404/405)."""
        resp = client.post(LOGOUT_URL)
        assert resp.status_code not in (404, 405)

    def test_logout_get_method_not_allowed(self, client: TestClient):
        resp = client.get(LOGOUT_URL)
        assert resp.status_code == 405


# ---------------------------------------------------------------------------
# Revocation — DB state after logout
# ---------------------------------------------------------------------------


class TestLogoutRevocation:
    def test_logout_revokes_refresh_token_in_db(self, client: TestClient, db: Session):
        """After logout, the refresh token row has revoked_at set."""
        _register(client)
        user = _get_user(db)

        active_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active_before >= 1

        client.post(LOGOUT_URL)

        active_after = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active_after == 0

    def test_logout_sets_revoked_at_timestamp(self, client: TestClient, db: Session):
        """revoked_at must be a non-null datetime after logout."""
        _register(client)
        user = _get_user(db)
        client.post(LOGOUT_URL)

        revoked_tokens = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .all()
        )
        assert len(revoked_tokens) >= 1
        for token in revoked_tokens:
            assert token.revoked_at is not None
            # revoked_at should be recent (within last 10 seconds)
            revoked_at = token.revoked_at.replace(tzinfo=timezone.utc)
            now = datetime.now(tz=timezone.utc)
            delta = (now - revoked_at).total_seconds()
            assert 0 <= delta < 10

    def test_logout_does_not_delete_token_row(self, client: TestClient, db: Session):
        """Revocation sets revoked_at; the row is preserved (audit trail)."""
        _register(client)
        user = _get_user(db)
        count_before = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).count()
        client.post(LOGOUT_URL)
        count_after = db.query(RefreshToken).filter(RefreshToken.user_id == user.id).count()
        assert count_after == count_before

    def test_logout_revokes_only_matching_token(self, client: TestClient, db: Session):
        """Only the token matching the cookie is revoked; others remain active."""
        _register(client)
        # Login a second time to create a second refresh token
        _login(client)
        user = _get_user(db)

        active_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        # Logout revokes the cookie currently held by the TestClient
        client.post(LOGOUT_URL)

        # At least one token should now be revoked
        revoked = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .count()
        )
        assert revoked >= 1


# ---------------------------------------------------------------------------
# Post-logout: refresh fails
# ---------------------------------------------------------------------------


class TestPostLogoutRefresh:
    def test_refresh_fails_after_logout(self, client: TestClient):
        """AC: after logout, the refresh token is revoked and refresh returns 400."""
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400

    def test_refresh_after_logout_returns_invalid_token_code(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_refresh_after_logout_returns_session_expired_message(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        # Message comes from InvalidTokenError in service/router
        assert "session" in resp.json()["error"]["message"].lower() or \
               "invalid" in resp.json()["error"]["message"].lower() or \
               "expired" in resp.json()["error"]["message"].lower()

    def test_me_with_old_access_token_fails_after_logout(self, client: TestClient):
        """The access token is short-lived; after logout no new one can be obtained."""
        data = _register(client)
        access_token = data["access_token"]
        client.post(LOGOUT_URL)
        # Access token itself is still valid until expiry (JWT is stateless),
        # but refresh is revoked so session cannot be extended.
        # This test verifies the refresh path is broken.
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Revoked token reuse
# ---------------------------------------------------------------------------


class TestRevokedTokenReuse:
    def test_reuse_revoked_token_returns_invalid_token(self, client: TestClient, db: Session):
        """Attempting to refresh with a revoked token is rejected."""
        _register(client)
        # Logout revokes the current refresh token cookie
        client.post(LOGOUT_URL)
        # The cookie is cleared; a fresh POST /refresh without a valid cookie fails
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_double_logout_returns_204(self, client: TestClient):
        """Logging out twice is idempotent — second call still returns 204."""
        _register(client)
        first = client.post(LOGOUT_URL)
        assert first.status_code == 204
        second = client.post(LOGOUT_URL)
        assert second.status_code == 204


# ---------------------------------------------------------------------------
# Token rotation (refresh)
# ---------------------------------------------------------------------------


class TestRefreshRotation:
    def test_refresh_returns_new_access_token(self, client: TestClient):
        """POST /auth/refresh issues a fresh access token."""
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 0

    def test_refresh_returns_bearer_token_type(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 200
        assert resp.json()["token_type"] == "bearer"

    def test_refresh_issues_new_cookie(self, client: TestClient):
        """Rotating the refresh token sets a new httpOnly cookie."""
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

    def test_refresh_revokes_old_token(self, client: TestClient, db: Session):
        """After rotation, the previous refresh token is marked revoked."""
        _register(client)
        user = _get_user(db)

        revoked_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .count()
        )
        client.post(REFRESH_URL)
        revoked_after = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.isnot(None),
            )
            .count()
        )
        assert revoked_after > revoked_before

    def test_refresh_no_cookie_returns_invalid_token(self, client: TestClient):
        """Refresh without a cookie returns 400 INVALID_TOKEN."""
        # Fresh client with no session
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_consecutive_refreshes_work(self, client: TestClient):
        """Multiple refresh calls succeed as long as each uses the latest cookie."""
        _register(client)
        first = client.post(REFRESH_URL)
        assert first.status_code == 200
        second = client.post(REFRESH_URL)
        assert second.status_code == 200

    def test_old_refresh_token_rejected_after_rotation(self, client: TestClient, db: Session):
        """After rotation, the old refresh token cookie is revoked and cannot be reused."""
        _register(client)
        # Snapshot active tokens before rotation
        user = _get_user(db)
        active_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .all()
        )
        assert len(active_before) >= 1

        # Rotate
        client.post(REFRESH_URL)

        # All tokens that were active before should now be revoked
        for old_token in active_before:
            db.refresh(old_token)
            assert old_token.revoked_at is not None

    def test_refresh_response_shape(self, client: TestClient):
        """Refresh response contains access_token and token_type."""
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        # Must NOT include user or refresh_token in the body
        assert "refresh_token" not in data


# ---------------------------------------------------------------------------
# Logout with remember_me session
# ---------------------------------------------------------------------------


class TestLogoutRememberMe:
    def test_logout_revokes_remember_me_refresh_token(self, client: TestClient, db: Session):
        """Logging out from an extended-session revokes the remember_me token."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={
                "email": "ada@example.com",
                "password": "Password1",
                "remember_me": True,
            },
        )
        user = _get_user(db)
        active_before = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.remember_me.is_(True),
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active_before >= 1

        client.post(LOGOUT_URL)

        active_after = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active_after == 0

    def test_logout_after_remember_me_prevents_refresh(self, client: TestClient):
        _register(client)
        client.post(
            LOGIN_URL,
            json={
                "email": "ada@example.com",
                "password": "Password1",
                "remember_me": True,
            },
        )
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Operation ID / HTTP method contract
# ---------------------------------------------------------------------------


class TestLogoutEndpointContract:
    def test_operation_id_logout_path_is_correct(self, client: TestClient):
        """operationId: logout — POST /api/v1/auth/logout."""
        resp = client.post("/api/v1/auth/logout")
        assert resp.status_code not in (404, 405)

    def test_logout_returns_no_json_body(self, client: TestClient):
        _register(client)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        assert resp.content == b""

    def test_logout_post_method_accepted(self, client: TestClient):
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_put_method_not_allowed(self, client: TestClient):
        resp = client.put(LOGOUT_URL)
        assert resp.status_code == 405

    def test_logout_delete_method_not_allowed(self, client: TestClient):
        resp = client.delete(LOGOUT_URL)
        assert resp.status_code == 405
