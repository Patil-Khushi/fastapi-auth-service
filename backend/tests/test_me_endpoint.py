"""US-07 — Access protected areas — dedicated GET /auth/me tests.

Covers aspects complementary to test_profile_guards.py:
- Response shape (snake_case wire fields)
- UNAUTHORIZED error envelope verbatim
- Method restrictions
- Token from various issuance paths (register, login, refresh)
- Password hash is never exposed
- User data integrity (id matches, email lowercase)
- JWT claims (sub, exp, iat)
- Token from deleted user returns 401
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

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


def _get_user(db: Session, email: str = "ada@example.com") -> User:
    user = db.query(User).filter(User.email == email).first()
    assert user is not None
    return user


# ---------------------------------------------------------------------------
# Response shape
# ---------------------------------------------------------------------------


class TestMeResponseShape:
    def test_me_has_id_field(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert resp.status_code == 200
        assert "id" in resp.json()

    def test_me_has_full_name_snake_case(self, client: TestClient):
        """Wire uses snake_case: full_name not fullName."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        body = resp.json()
        assert "full_name" in body
        assert "fullName" not in body

    def test_me_has_email_field(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert "email" in resp.json()

    def test_me_has_created_at_snake_case(self, client: TestClient):
        """Wire uses snake_case: created_at not createdAt."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        body = resp.json()
        assert "created_at" in body
        assert "createdAt" not in body

    def test_me_full_name_value(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert resp.json()["full_name"] == "Ada Lovelace"

    def test_me_email_value(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert resp.json()["email"] == "ada@example.com"

    def test_me_email_is_lowercase(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        email = resp.json()["email"]
        assert email == email.lower()

    def test_me_no_password_hash_in_response(self, client: TestClient):
        """Password hash must never appear in the API response (NFR-04)."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        body = resp.json()
        assert "password_hash" not in body
        assert "password" not in body

    def test_me_no_is_active_in_response(self, client: TestClient):
        """Internal flag is_active is not exposed."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert "is_active" not in resp.json()

    def test_me_no_updated_at_in_response(self, client: TestClient):
        """Internal field updated_at is not in the UserResponse schema."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert "updated_at" not in resp.json()

    def test_me_id_matches_register_user_id(self, client: TestClient):
        data = _register(client)
        token = data["access_token"]
        registered_id = data["user"]["id"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["id"] == registered_id

    def test_me_response_has_exactly_four_keys(self, client: TestClient):
        """UserResponse: id, full_name, email, created_at — exactly 4 keys."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        body = resp.json()
        assert set(body.keys()) == {"id", "full_name", "email", "created_at"}


# ---------------------------------------------------------------------------
# UNAUTHORIZED error — verbatim messages
# ---------------------------------------------------------------------------


class TestMeUnauthorizedVerbatim:
    def test_no_token_returns_401(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401

    def test_no_token_code_unauthorized(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_no_token_message_verbatim(self, client: TestClient):
        """Exact message from validation-rules.md §4."""
        resp = client.get(ME_URL)
        assert resp.json()["error"]["message"] == "You must be signed in to do that."

    def test_invalid_token_returns_401(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer bad.token.here"})
        assert resp.status_code == 401

    def test_invalid_token_code_unauthorized(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer bad.token.here"})
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_invalid_token_message_verbatim(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer bad.token.here"})
        assert resp.json()["error"]["message"] == "You must be signed in to do that."

    def test_no_authorization_header_returns_401(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401
        body = resp.json()
        assert "error" in body
        assert body["error"]["code"] == "UNAUTHORIZED"

    def test_error_envelope_shape(self, client: TestClient):
        """Error follows the ErrorResponse envelope: {error: {code, message}}."""
        resp = client.get(ME_URL)
        body = resp.json()
        assert "error" in body
        err = body["error"]
        assert "code" in err
        assert "message" in err
        assert "details" not in err  # UNAUTHORIZED has no details

    def test_bearer_scheme_required(self, client: TestClient):
        """Basic auth is not accepted."""
        resp = client.get(ME_URL, headers={"Authorization": "Basic dXNlcjpwYXNz"})
        assert resp.status_code == 401

    def test_empty_bearer_value_returns_401(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer "})
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# HTTP method contract
# ---------------------------------------------------------------------------


class TestMeHttpMethods:
    def test_get_is_allowed(self, client: TestClient):
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert resp.status_code == 200

    def test_post_not_allowed(self, client: TestClient):
        resp = client.post(ME_URL)
        assert resp.status_code == 405

    def test_put_not_allowed(self, client: TestClient):
        resp = client.put(ME_URL)
        assert resp.status_code == 405

    def test_delete_not_allowed(self, client: TestClient):
        resp = client.delete(ME_URL)
        assert resp.status_code == 405

    def test_patch_not_allowed(self, client: TestClient):
        resp = client.patch(ME_URL)
        assert resp.status_code == 405

    def test_endpoint_not_404(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code != 404


# ---------------------------------------------------------------------------
# Token issuance paths
# ---------------------------------------------------------------------------


class TestMeTokenIssuancePaths:
    def test_me_with_register_token(self, client: TestClient):
        """Token from POST /auth/register works for /auth/me."""
        data = _register(client)
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {data['access_token']}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "ada@example.com"

    def test_me_with_login_token(self, client: TestClient):
        """Token from POST /auth/login works for /auth/me."""
        _register(client)
        login = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        token = login.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "ada@example.com"

    def test_me_with_refresh_token(self, client: TestClient):
        """Token from POST /auth/refresh works for /auth/me."""
        _register(client)
        refresh = client.post(REFRESH_URL)
        token = refresh.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "ada@example.com"

    def test_me_with_double_refresh_token(self, client: TestClient):
        """Token from second rotation works."""
        _register(client)
        client.post(REFRESH_URL)
        refresh2 = client.post(REFRESH_URL)
        token = refresh2.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    def test_me_with_remember_me_login_token(self, client: TestClient):
        """Token issued with remember_me=True works for /auth/me."""
        _register(client)
        login = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
        )
        token = login.json()["access_token"]
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200

    def test_me_access_token_is_stateless_after_logout(self, client: TestClient):
        """Access token remains valid after logout (JWT is stateless)."""
        data = _register(client)
        token = data["access_token"]
        client.post(LOGOUT_URL)
        # Access token not yet expired; still works
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# JWT claims
# ---------------------------------------------------------------------------


class TestMeJwtClaims:
    def test_jwt_sub_claim_is_user_id(self, client: TestClient, db: Session):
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
        assert payload["sub"] == data["user"]["id"]

    def test_jwt_exp_claim_present(self, client: TestClient):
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

    def test_jwt_iat_claim_present(self, client: TestClient):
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

    def test_jwt_exp_is_in_future(self, client: TestClient):
        from datetime import datetime, timezone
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
        now = datetime.now(tz=timezone.utc).timestamp()
        assert payload["exp"] > now

    def test_jwt_ttl_matches_settings(self, client: TestClient):
        from datetime import datetime, timezone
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
        expected_ttl_seconds = settings.access_token_ttl_minutes * 60
        actual_ttl = payload["exp"] - payload["iat"]
        # Allow 5 seconds of clock drift
        assert abs(actual_ttl - expected_ttl_seconds) < 5


# ---------------------------------------------------------------------------
# Token for deleted user
# ---------------------------------------------------------------------------


class TestMeDeletedUser:
    def test_token_for_deleted_user_returns_401(self, client: TestClient, db: Session):
        """If the user is deleted after token issuance, /me must return 401."""
        data = _register(client)
        token = data["access_token"]
        user = _get_user(db)
        db.delete(user)
        db.flush()
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 401
        assert resp.json()["error"]["code"] == "UNAUTHORIZED"

    def test_token_for_deleted_user_message_verbatim(self, client: TestClient, db: Session):
        data = _register(client)
        token = data["access_token"]
        user = _get_user(db)
        db.delete(user)
        db.flush()
        resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert resp.json()["error"]["message"] == "You must be signed in to do that."


# ---------------------------------------------------------------------------
# Multiple users isolation
# ---------------------------------------------------------------------------


class TestMeMultipleUsers:
    def test_each_user_gets_their_own_data(self, client: TestClient):
        """Token A returns user A data; token B returns user B data."""
        data_a = _register(client)
        token_a = data_a["access_token"]

        resp_b_register = client.post(
            REGISTER_URL,
            json={
                "full_name": "Bob Builder",
                "email": "bob@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "accept_terms": True,
            },
        )
        assert resp_b_register.status_code == 201
        token_b = resp_b_register.json()["access_token"]

        me_a = client.get(ME_URL, headers={"Authorization": f"Bearer {token_a}"})
        assert me_a.json()["email"] == "ada@example.com"
        assert me_a.json()["full_name"] == "Ada Lovelace"

        me_b = client.get(ME_URL, headers={"Authorization": f"Bearer {token_b}"})
        assert me_b.json()["email"] == "bob@example.com"
        assert me_b.json()["full_name"] == "Bob Builder"

    def test_user_ids_are_different(self, client: TestClient):
        """Two users have different UUIDs."""
        data_a = _register(client)
        data_b = client.post(
            REGISTER_URL,
            json={
                "full_name": "Bob",
                "email": "bob@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "accept_terms": True,
            },
        ).json()
        assert data_a["user"]["id"] != data_b["user"]["id"]


# ---------------------------------------------------------------------------
# Silent refresh integration with /auth/me
# ---------------------------------------------------------------------------


class TestMeSilentRefreshIntegration:
    def test_refresh_then_me_succeeds(self, client: TestClient):
        """POST /auth/refresh → use new access token → GET /auth/me succeeds."""
        _register(client)
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200
        new_token = refresh_resp.json()["access_token"]
        me_resp = client.get(ME_URL, headers={"Authorization": f"Bearer {new_token}"})
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == "ada@example.com"

    def test_refresh_after_logout_prevents_me(self, client: TestClient):
        """After logout, no valid refresh token; cannot get new access token."""
        _register(client)
        client.post(LOGOUT_URL)
        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 400
        assert refresh_resp.json()["error"]["code"] == "INVALID_TOKEN"

    def test_consecutive_refresh_and_me(self, client: TestClient):
        """Multiple rotation cycles; each new token works for /me."""
        _register(client)
        for _ in range(3):
            r = client.post(REFRESH_URL)
            assert r.status_code == 200
            token = r.json()["access_token"]
            me = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
            assert me.status_code == 200

    def test_session_expired_message_verbatim(self, client: TestClient):
        """INVALID_TOKEN message for expired/missing refresh token matches §4 verbatim."""
        resp = client.post(REFRESH_URL)  # no cookie
        assert resp.json()["error"]["message"] == (
            "Your session has expired. Please sign in again."
        )
