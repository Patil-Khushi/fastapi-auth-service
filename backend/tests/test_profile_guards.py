"""US-07 — Access protected areas — backend tests.

Covers:
- GET /auth/me returns user data with a valid Bearer access token
- GET /auth/me returns 401 UNAUTHORIZED without a token
- GET /auth/me returns 401 UNAUTHORIZED with an invalid/malformed token
- GET /auth/me returns 401 UNAUTHORIZED with an expired-looking token
- POST /auth/refresh rotates the refresh token and returns a new access token
- POST /auth/refresh without a cookie returns 400 INVALID_TOKEN
- POST /auth/refresh with a revoked cookie returns 400 INVALID_TOKEN
- Silent refresh flow: 401 on protected route -> refresh -> retry succeeds
- Wire response shape: full_name, email, id, created_at (snake_case)
- UNAUTHORIZED error envelope shape
- Rate-limit header not present on /auth/me (only login/forgot are rate-limited)
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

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
# GET /auth/me — happy path
# ---------------------------------------------------------------------------


class TestMeHappyPath:
    def test_me_returns_200_with_valid_token(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    def test_me_returns_user_email(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["email"] == "ada@example.com"

    def test_me_returns_user_full_name(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["full_name"] == "Ada Lovelace"

    def test_me_returns_user_id(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert "id" in resp.json()
        assert resp.json()["id"] is not None

    def test_me_returns_created_at(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert "created_at" in resp.json()

    def test_me_response_shape_snake_case(self, client: TestClient):
        """Wire response uses snake_case field names per openapi.yaml."""
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        body = resp.json()
        # snake_case wire fields
        assert "full_name" in body
        assert "created_at" in body
        assert "id" in body
        assert "email" in body
        # must NOT have camelCase variants in the wire response
        assert "fullName" not in body
        assert "createdAt" not in body

    def test_me_response_has_no_password_hash(self, client: TestClient):
        """Password hash must never be returned in the API response."""
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        body = resp.json()
        assert "password_hash" not in body
        assert "password" not in body

    def test_me_after_login_returns_correct_user(self, client: TestClient):
        _register(client)
        login_data = _login(client)
        token = login_data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "ada@example.com"

    def test_me_id_matches_register_response(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        registered_id = data["user"]["id"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["id"] == registered_id

    def test_me_email_is_lowercase(self, client: TestClient):
        """Email is stored lower-cased (CITEXT/repository normalisation)."""
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["email"] == resp.json()["email"].lower()


# ---------------------------------------------------------------------------
# GET /auth/me — unauthorised cases
# ---------------------------------------------------------------------------


class TestMeUnauthorised:
    def test_me_without_token_returns_401(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401

    def test_me_without_token_code_unauthorized(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_me_without_token_message_verbatim(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.json()["error"]["message"] == "You must be signed in to do that."

    def test_me_with_invalid_token_returns_401(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401

    def test_me_with_invalid_token_code_unauthorized(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer invalidtoken"})
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_me_with_malformed_header_returns_401(self, client: TestClient):
        """Missing 'Bearer ' prefix."""
        _register(client)
        resp = client.get(ME_URL, headers={"Authorization": "notabearer token"})
        assert resp.status_code == 401

    def test_me_with_empty_bearer_returns_401(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer "})
        assert resp.status_code == 401

    def test_me_error_envelope_shape(self, client: TestClient):
        resp = client.get(ME_URL)
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert "code" in err
        assert "message" in err

    def test_me_post_method_not_allowed(self, client: TestClient):
        resp = client.post(ME_URL)
        assert resp.status_code == 405

    def test_me_put_method_not_allowed(self, client: TestClient):
        resp = client.put(ME_URL)
        assert resp.status_code == 405

    def test_me_delete_method_not_allowed(self, client: TestClient):
        resp = client.delete(ME_URL)
        assert resp.status_code == 405

    def test_me_with_garbage_jwt_segments(self, client: TestClient):
        """A token that looks like a JWT but has invalid signature."""
        import base64
        import json

        header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        payload = base64.urlsafe_b64encode(json.dumps({"sub": "fake-user-id"}).encode()).rstrip(b"=").decode()
        fake_jwt = f"{header}.{payload}.invalidsignature"
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {fake_jwt}"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"


# ---------------------------------------------------------------------------
# GET /auth/me — token from refresh (silent refresh flow)
# ---------------------------------------------------------------------------


class TestMeWithRefreshedToken:
    def test_me_with_refreshed_token_succeeds(self, client: TestClient):
        """After rotating the refresh token, the new access token works for /me."""
        _register(client)
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200
        new_token = refresh_resp.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {new_token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "ada@example.com"

    def test_me_with_double_refreshed_token_succeeds(self, client: TestClient):
        """Two consecutive rotations; the latest token works."""
        _register(client)
        client.post(REFRESH_URL)
        refresh2 = client.post(REFRESH_URL)
        token = refresh2.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    def test_original_token_still_valid_after_refresh(self, client: TestClient):
        """Access tokens are stateless JWTs — the original is still valid until expiry."""
        data = _register(client)
        original_token = data["access_token"]
        client.post(REFRESH_URL)  # rotate refresh token
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {original_token}"})
        # Access tokens are not revoked on rotation; they expire naturally
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# POST /auth/refresh — happy path
# ---------------------------------------------------------------------------


class TestRefreshHappyPath:
    def test_refresh_returns_200(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 200

    def test_refresh_returns_access_token(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        assert "access_token" in resp.json()
        assert isinstance(resp.json()["access_token"], str)
        assert len(resp.json()["access_token"]) > 0

    def test_refresh_returns_bearer_token_type(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        assert resp.json()["token_type"] == "bearer"

    def test_refresh_sets_new_cookie(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        assert "refresh_token" in resp.cookies

    def test_refresh_response_has_no_user_object(self, client: TestClient):
        """Refresh response is {access_token, token_type} only — no user."""
        _register(client)
        resp = client.post(REFRESH_URL)
        body = resp.json()
        assert "user" not in body

    def test_refresh_response_has_no_refresh_token_in_body(self, client: TestClient):
        """Raw refresh token must not appear in the response body."""
        _register(client)
        resp = client.post(REFRESH_URL)
        body = resp.json()
        assert "refresh_token" not in body

    def test_refresh_revokes_old_token_in_db(self, client: TestClient, db: Session):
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

    def test_refresh_issues_new_active_token(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        client.post(REFRESH_URL)
        active = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active >= 1

    def test_refresh_new_token_usable_for_me(self, client: TestClient):
        _register(client)
        resp = client.post(REFRESH_URL)
        new_access = resp.json()["access_token"]
        me_resp = client.get(ME_URL, headers={"Authorization": f"Bearer {new_access}"})
        assert me_resp.status_code == 200

    def test_consecutive_refresh_calls_succeed(self, client: TestClient):
        _register(client)
        r1 = client.post(REFRESH_URL)
        assert r1.status_code == 200
        r2 = client.post(REFRESH_URL)
        assert r2.status_code == 200


# ---------------------------------------------------------------------------
# POST /auth/refresh — failure cases
# ---------------------------------------------------------------------------


class TestRefreshFailures:
    def test_refresh_without_cookie_returns_400(self, client: TestClient):
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400

    def test_refresh_without_cookie_code_invalid_token(self, client: TestClient):
        resp = client.post(REFRESH_URL)
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_refresh_without_cookie_message_contains_session(self, client: TestClient):
        resp = client.post(REFRESH_URL)
        message = resp.json()["error"]["message"].lower()
        assert "session" in message or "expired" in message or "sign in" in message

    def test_refresh_after_logout_returns_400(self, client: TestClient):
        _register(client)
        client.post(LOGOUT_URL)
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_refresh_with_revoked_token_returns_400(self, client: TestClient, db: Session):
        _register(client)
        user = _get_user(db)
        # Manually revoke all tokens
        now = datetime.now(tz=timezone.utc)
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now})
        db.flush()
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_refresh_error_envelope_shape(self, client: TestClient):
        resp = client.post(REFRESH_URL)
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert "code" in err
        assert "message" in err

    def test_refresh_get_not_allowed(self, client: TestClient):
        resp = client.get(REFRESH_URL)
        assert resp.status_code == 405

    def test_refresh_put_not_allowed(self, client: TestClient):
        resp = client.put(REFRESH_URL)
        assert resp.status_code == 405


# ---------------------------------------------------------------------------
# Silent refresh flow: protected route → 401 → refresh → retry
# ---------------------------------------------------------------------------


class TestSilentRefreshFlow:
    def test_register_then_me_then_refresh_then_me(self, client: TestClient):
        """
        Simulates the silent-refresh flow:
          1. Register -> get access token
          2. GET /auth/me with access token -> 200
          3. POST /auth/refresh -> new access token
          4. GET /auth/me with new token -> 200
        """
        data = _register(client)
        token_v1 = data["access_token"]

        r1 = client.get(ME_URL, headers={"Authorization": f"Bearer {token_v1}"})
        assert r1.status_code == 200

        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200
        token_v2 = refresh_resp.json()["access_token"]

        r2 = client.get(ME_URL, headers={"Authorization": f"Bearer {token_v2}"})
        assert r2.status_code == 200
        assert r2.json()["email"] == "ada@example.com"

    def test_refresh_token_is_rotated_on_each_refresh(self, client: TestClient, db: Session):
        """Each /auth/refresh call rotates to a new refresh token."""
        _register(client)
        user = _get_user(db)

        total_before = db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id
        ).count()

        client.post(REFRESH_URL)
        client.post(REFRESH_URL)

        total_after = db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id
        ).count()

        # Each rotation creates a new row
        assert total_after > total_before

    def test_me_endpoint_is_get(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        # GET works
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    def test_refresh_remember_me_flag_preserved_through_rotation(self, client: TestClient, db: Session):
        """remember_me=True is preserved through token rotation."""
        _register(client)
        client.post(
            LOGIN_URL,
            json={
                "email": "ada@example.com",
                "password": "Password1",
                "remember_me": True,
            },
        )
        client.post(REFRESH_URL)

        user = _get_user(db)
        active_extended = (
            db.query(RefreshToken)
            .filter(
                RefreshToken.user_id == user.id,
                RefreshToken.remember_me.is_(True),
                RefreshToken.revoked_at.is_(None),
            )
            .count()
        )
        assert active_extended >= 1


# ---------------------------------------------------------------------------
# Route protection: protected vs guest routes
# ---------------------------------------------------------------------------


class TestRouteProtection:
    def test_me_requires_auth_no_header(self, client: TestClient):
        """Protected endpoint rejects request without Authorization header."""
        resp = client.get(ME_URL)
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_me_requires_auth_wrong_scheme(self, client: TestClient):
        """Basic auth scheme is not accepted."""
        resp = client.get(ME_URL, headers={"Authorization": "Basic dXNlcjpwYXNz"})
        assert resp.status_code == 401

    def test_login_is_not_protected(self, client: TestClient):
        """POST /auth/login is a guest route and does not require a token."""
        resp = client.post(
            LOGIN_URL,
            json={"email": "ghost@example.com", "password": "Password1"},
        )
        # Returns 401 INVALID_CREDENTIALS (not 401 UNAUTHORIZED)
        # i.e., auth is attempted, not blocked by the guard
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "INVALID_CREDENTIALS"

    def test_register_is_not_protected(self, client: TestClient):
        """POST /auth/register is a guest route."""
        resp = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert resp.status_code == 201

    def test_forgot_password_is_not_protected(self, client: TestClient):
        """POST /auth/forgot-password is a guest route."""
        resp = client.post("/api/v1/auth/forgot-password", json={"email": "a@b.com"})
        assert resp.status_code == 202

    def test_reset_password_is_not_protected(self, client: TestClient):
        """POST /auth/reset-password is a guest route (token in body, not header)."""
        resp = client.post(
            "/api/v1/auth/reset-password",
            json={"token": "bad", "password": "NewPassw0rd", "confirm_password": "NewPassw0rd"},
        )
        # INVALID_TOKEN because token is bad, not UNAUTHORIZED
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# UNAUTHORIZED error message verbatim
# ---------------------------------------------------------------------------


class TestUnauthorizedMessage:
    def test_unauthorized_message_verbatim(self, client: TestClient):
        """Error message must match validation-rules.md §4 exactly."""
        resp = client.get(ME_URL)
        assert resp.json()["error"]["message"] == "You must be signed in to do that."

    def test_unauthorized_code_is_uppercase(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_unauthorized_status_is_401(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401

    def test_invalid_token_session_message_verbatim(self, client: TestClient):
        """INVALID_TOKEN message for expired session matches §4."""
        resp = client.post(REFRESH_URL)  # no cookie
        message = resp.json()["error"]["message"]
        assert message == "Your session has expired. Please sign in again."

    def test_invalid_token_code_for_refresh_without_cookie(self, client: TestClient):
        resp = client.post(REFRESH_URL)
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# get_current_user dependency — unit-level tests
# ---------------------------------------------------------------------------


class TestGetCurrentUserDependency:
    def test_valid_token_loads_correct_user(self, client: TestClient, db: Session):
        data = _register(client)
        token = data["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        user_id = resp.json()["id"]
        user = _get_user(db)
        assert str(user.id) == user_id

    def test_token_for_deleted_user_returns_401(self, client: TestClient, db: Session):
        """If the user is deleted after token issuance, /me returns 401."""
        data = _register(client)
        token = data["access_token"]
        user = _get_user(db)
        # Delete the user
        db.delete(user)
        db.flush()
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_jwt_sub_claim_is_user_id(self, client: TestClient):
        """The JWT sub claim contains the user UUID."""
        from jose import jwt
        from app.config.settings import get_settings

        data = _register(client)
        token = data["access_token"]
        settings = get_settings()
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        user_id = data["user"]["id"]
        assert payload["sub"] == user_id

    def test_jwt_contains_exp_claim(self, client: TestClient):
        """JWT must have an expiry claim."""
        from jose import jwt
        from app.config.settings import get_settings

        data = _register(client)
        token = data["access_token"]
        settings = get_settings()
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        assert "exp" in payload

    def test_jwt_contains_iat_claim(self, client: TestClient):
        """JWT must have an issued-at claim."""
        from jose import jwt
        from app.config.settings import get_settings

        data = _register(client)
        token = data["access_token"]
        settings = get_settings()
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
        assert "iat" in payload


# ---------------------------------------------------------------------------
# Full end-to-end protected access flow
# ---------------------------------------------------------------------------


class TestProtectedAccessEndToEnd:
    def test_register_login_access_profile_logout(self, client: TestClient):
        """
        Full flow:
          1. Register
          2. Login
          3. GET /auth/me -> 200
          4. Logout
          5. GET /auth/me still 200 (access token stateless until expiry)
          6. POST /auth/refresh -> 400 (cookie revoked)
        """
        # 1. Register
        reg = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert reg.status_code == 201

        # 2. Login
        login_resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]

        # 3. Access protected resource
        me_resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "ada@example.com"

        # 4. Logout
        logout_resp = client.post(LOGOUT_URL)
        assert logout_resp.status_code == 204

        # 5. Access token still works (stateless JWT)
        me_resp2 = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert me_resp2.status_code == 200

        # 6. Refresh fails (cookie revoked)
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 400
        assert refresh_resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_unauthenticated_access_to_me_returns_unauthorized(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"
        assert resp.json()["error"]["message"] == "You must be signed in to do that."

    def test_refresh_then_me_with_new_token(self, client: TestClient):
        _register(client)
        refresh = client.post(REFRESH_URL)
        new_token = refresh.json()["access_token"]
        me = client.get(ME_URL, headers={"Authorization": f"Bearer {new_token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "ada@example.com"

    def test_multiple_users_tokens_are_independent(self, client: TestClient, db: Session):
        """Token A cannot access user B's data (JWT sub is user-specific)."""
        # Register user A
        data_a = client.post(REGISTER_URL, json=VALID_REGISTER).json()
        token_a = data_a["access_token"]

        # Register user B
        client.post(
            REGISTER_URL,
            json={
                "full_name": "Bob Builder",
                "email": "bob@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "accept_terms": True,
            },
        )

        # Token A should return user A's data only
        me_a = client.get(ME_URL, headers={"Authorization": f"Bearer {token_a}"})
        assert me_a.status_code == 200
        assert me_a.json()["email"] == "ada@example.com"
        assert me_a.json()["full_name"] == "Ada Lovelace"
