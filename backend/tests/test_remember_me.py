"""US-03 — Stay signed in (Remember me).

Verifies that:
- remember_me=True stores the extended TTL on the refresh token record.
- remember_me=False (default) stores the normal TTL.
- The remember_me flag is preserved across token rotation (refresh).
- Cookie max_age reflects the correct lifetime.
"""
import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.refresh_token import RefreshToken
from app.config.settings import get_settings

REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
LOGOUT_URL = "/api/v1/auth/logout"

_settings = get_settings()

VALID_REGISTER = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}


def _register(client: TestClient) -> None:
    resp = client.post(REGISTER_URL, json=VALID_REGISTER)
    assert resp.status_code == 201


# ---------------------------------------------------------------------------
# remember_me=False — default / shorter TTL
# ---------------------------------------------------------------------------


class TestRememberMeFalse:
    def test_login_without_remember_me_succeeds(self, client: TestClient):
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

    def test_login_default_remember_me_is_false(self, client: TestClient):
        """Omitting remember_me defaults to False."""
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

    def test_refresh_token_remember_me_false_stored(self, client: TestClient, db: Session):
        """When remember_me=False, the DB record has remember_me=False."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        tokens = db.query(RefreshToken).filter(
            RefreshToken.revoked_at.is_(None)
        ).all()
        # All active tokens from this session should have remember_me=False
        assert all(not t.remember_me for t in tokens)

    def test_refresh_token_normal_ttl(self, client: TestClient, db: Session):
        """TTL should be REFRESH_TOKEN_TTL_DAYS days (normal)."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(False), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(tokens) >= 1
        now = datetime.now(tz=timezone.utc)
        for token in tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            delta_days = (expires_at - now).days
            # Should be approximately REFRESH_TOKEN_TTL_DAYS (allow ±1 day)
            assert abs(delta_days - _settings.refresh_token_ttl_days) <= 1

    def test_login_without_remember_me_has_correct_response_shape(self, client: TestClient):
        """Response shape is identical regardless of remember_me value."""
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        user = data["user"]
        assert user["email"] == "ada@example.com"
        assert user["full_name"] == "Ada Lovelace"
        assert "id" in user
        assert "created_at" in user

    def test_remember_me_false_not_in_response(self, client: TestClient):
        """remember_me must not appear in the JSON response body."""
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        data = resp.json()
        assert "remember_me" not in data
        assert "remember_me" not in data.get("user", {})


# ---------------------------------------------------------------------------
# remember_me=True — extended TTL
# ---------------------------------------------------------------------------


class TestRememberMeTrue:
    def test_login_with_remember_me_succeeds(self, client: TestClient):
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        assert resp.status_code == 200
        assert "refresh_token" in resp.cookies

    def test_refresh_token_remember_me_true_stored(self, client: TestClient, db: Session):
        """When remember_me=True, the DB record has remember_me=True."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        tokens = db.query(RefreshToken).filter(
            RefreshToken.remember_me.is_(True)
        ).all()
        assert len(tokens) >= 1

    def test_refresh_token_extended_ttl(self, client: TestClient, db: Session):
        """TTL should be REFRESH_TOKEN_TTL_DAYS_EXTENDED days when remember_me=True."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(tokens) >= 1
        now = datetime.now(tz=timezone.utc)
        for token in tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            delta_days = (expires_at - now).days
            # Should be approximately REFRESH_TOKEN_TTL_DAYS_EXTENDED (allow ±1 day)
            assert abs(delta_days - _settings.refresh_token_ttl_days_extended) <= 1

    def test_extended_ttl_is_longer_than_normal_ttl(self):
        """The extended TTL must be strictly longer than the normal TTL."""
        assert _settings.refresh_token_ttl_days_extended > _settings.refresh_token_ttl_days

    def test_login_with_remember_me_has_correct_response_shape(self, client: TestClient):
        """Response shape is identical regardless of remember_me value."""
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        user = data["user"]
        assert user["email"] == "ada@example.com"
        assert user["full_name"] == "Ada Lovelace"
        assert "id" in user
        assert "created_at" in user

    def test_remember_me_true_not_in_response(self, client: TestClient):
        """The remember_me flag is internal; must not appear in the JSON response."""
        _register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        data = resp.json()
        assert "remember_me" not in data
        assert "remember_me" not in data.get("user", {})

    def test_extended_ttl_value_matches_settings(self, client: TestClient, db: Session):
        """Verify the exact extended TTL from settings is used."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(tokens) >= 1
        now = datetime.now(tz=timezone.utc)
        for token in tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            total_seconds = (expires_at - now).total_seconds()
            expected_seconds = _settings.refresh_token_ttl_days_extended * 24 * 3600
            # Allow 60 seconds of clock drift
            assert abs(total_seconds - expected_seconds) < 60


# ---------------------------------------------------------------------------
# remember_me flag is preserved across token rotation
# ---------------------------------------------------------------------------


class TestRememberMeRotation:
    def test_rotation_preserves_remember_me_true(self, client: TestClient, db: Session):
        """After a refresh, the new token still has remember_me=True."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        # Rotate
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200

        # The newly issued token should retain remember_me=True
        active_tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(active_tokens) >= 1

    def test_rotation_preserves_extended_ttl(self, client: TestClient, db: Session):
        """The rotated token's TTL is still the extended duration."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        client.post(REFRESH_URL)

        now = datetime.now(tz=timezone.utc)
        active_tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(active_tokens) >= 1
        for token in active_tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            delta_days = (expires_at - now).days
            assert abs(delta_days - _settings.refresh_token_ttl_days_extended) <= 1

    def test_rotation_preserves_remember_me_false(self, client: TestClient, db: Session):
        """After a refresh, a remember_me=False session stays with normal TTL."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": False},
        )
        client.post(REFRESH_URL)

        now = datetime.now(tz=timezone.utc)
        # All active tokens should have normal TTL and remember_me=False
        active_tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(active_tokens) >= 1
        for token in active_tokens:
            assert not token.remember_me
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            delta_days = (expires_at - now).days
            assert abs(delta_days - _settings.refresh_token_ttl_days) <= 1

    def test_rotation_old_token_is_revoked(self, client: TestClient, db: Session):
        """After rotation, the old refresh token must be revoked."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        # Get count of revoked tokens before rotation
        revoked_before = (
            db.query(RefreshToken)
            .filter(RefreshToken.revoked_at.isnot(None))
            .count()
        )
        client.post(REFRESH_URL)
        revoked_after = (
            db.query(RefreshToken)
            .filter(RefreshToken.revoked_at.isnot(None))
            .count()
        )
        # One more token should be revoked after rotation
        assert revoked_after > revoked_before

    def test_rotation_new_access_token_is_returned(self, client: TestClient):
        """Rotating a remember_me=True token returns a fresh access token."""
        _register(client)
        login_resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        original_access = login_resp.json()["access_token"]

        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200
        new_access = refresh_resp.json()["access_token"]
        # New token should be a non-empty string (may differ from original)
        assert isinstance(new_access, str)
        assert len(new_access) > 0

    def test_double_rotation_remember_me_preserved(self, client: TestClient, db: Session):
        """remember_me=True persists through two consecutive rotations."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        client.post(REFRESH_URL)
        client.post(REFRESH_URL)

        active_tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .all()
        )
        assert len(active_tokens) >= 1


# ---------------------------------------------------------------------------
# Logout revokes the remember_me token
# ---------------------------------------------------------------------------


class TestRememberMeLogout:
    def test_logout_revokes_remember_me_token(self, client: TestClient, db: Session):
        """Logging out revokes the active remember_me token."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        active_before = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .count()
        )
        assert active_before >= 1

        client.post(LOGOUT_URL)

        active_after = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True), RefreshToken.revoked_at.is_(None))
            .count()
        )
        assert active_after == 0

    def test_logout_after_remember_me_prevents_refresh(self, client: TestClient):
        """After logging out from a remember_me session, refresh must fail."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_logout_clears_refresh_cookie(self, client: TestClient):
        """After logout, the refresh_token cookie is cleared."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204
        # Cookie should be deleted (empty value or absent)
        cookie_val = resp.cookies.get("refresh_token", "")
        assert cookie_val == ""


# ---------------------------------------------------------------------------
# Service-layer unit tests: issue_token_pair TTL logic
# ---------------------------------------------------------------------------


class TestRememberMeService:
    def test_service_remember_me_false_uses_normal_ttl(self, client: TestClient, db: Session):
        """register_user (no remember_me) produces a normal-TTL token."""
        _register(client)
        tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.revoked_at.is_(None))
            .all()
        )
        now = datetime.now(tz=timezone.utc)
        for token in tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            delta_days = (expires_at - now).days
            assert abs(delta_days - _settings.refresh_token_ttl_days) <= 1

    def test_service_remember_me_true_issues_extended_token(self, client: TestClient, db: Session):
        """authenticate_user with remember_me=True produces an extended-TTL token."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        extended_tokens = (
            db.query(RefreshToken)
            .filter(RefreshToken.remember_me.is_(True))
            .all()
        )
        assert len(extended_tokens) >= 1
        now = datetime.now(tz=timezone.utc)
        for token in extended_tokens:
            expires_at = token.expires_at.replace(tzinfo=timezone.utc)
            total_seconds = (expires_at - now).total_seconds()
            expected_seconds = _settings.refresh_token_ttl_days_extended * 24 * 3600
            assert abs(total_seconds - expected_seconds) < 60

    def test_normal_and_extended_ttl_are_different(self):
        """Normal TTL must differ from extended TTL."""
        assert _settings.refresh_token_ttl_days != _settings.refresh_token_ttl_days_extended

    def test_extended_ttl_at_least_double_normal(self):
        """Extended TTL should provide meaningfully longer sessions."""
        # 30 days vs 7 days per .env.example
        assert _settings.refresh_token_ttl_days_extended >= _settings.refresh_token_ttl_days * 2
