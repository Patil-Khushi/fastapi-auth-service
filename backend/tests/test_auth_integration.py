"""Integration tests covering the full register → login → refresh → logout flow
and the forgot-password → reset-password flow.

All tests run against an in-memory SQLite DB (see conftest.py).
"""
import pytest
from fastapi.testclient import TestClient


REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"
REFRESH_URL = "/api/v1/auth/refresh"
LOGOUT_URL = "/api/v1/auth/logout"
ME_URL = "/api/v1/auth/me"
FORGOT_URL = "/api/v1/auth/forgot-password"
RESET_URL = "/api/v1/auth/reset-password"

VALID_REGISTER = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


class TestRegister:
    def test_register_success(self, client: TestClient):
        resp = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["user"]["email"] == "ada@example.com"
        assert data["user"]["full_name"] == "Ada Lovelace"
        assert "id" in data["user"]
        assert "refresh_token" in resp.cookies

    def test_register_duplicate_email(self, client: TestClient):
        client.post(REGISTER_URL, json=VALID_REGISTER)
        resp = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert resp.status_code == 409
        err = resp.json()["error"]
        assert err["code"] == "EMAIL_TAKEN"
        assert err["message"] == "That email is already registered."

    def test_register_missing_full_name(self, client: TestClient):
        payload = {**VALID_REGISTER, "full_name": ""}
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "fullName" for d in details)

    def test_register_invalid_email(self, client: TestClient):
        payload = {**VALID_REGISTER, "email": "not-an-email"}
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "email" for d in details)

    def test_register_password_too_short(self, client: TestClient):
        payload = {**VALID_REGISTER, "password": "Short1", "confirm_password": "Short1"}
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "password" and "8 characters" in d["message"] for d in details)

    def test_register_password_no_uppercase(self, client: TestClient):
        payload = {
            **VALID_REGISTER,
            "password": "password1",
            "confirm_password": "password1",
        }
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "password" and "uppercase" in d["message"] for d in details)

    def test_register_password_no_lowercase(self, client: TestClient):
        payload = {
            **VALID_REGISTER,
            "password": "PASSWORD1",
            "confirm_password": "PASSWORD1",
        }
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "password" and "lowercase" in d["message"] for d in details)

    def test_register_password_no_number(self, client: TestClient):
        payload = {
            **VALID_REGISTER,
            "password": "Passworddd",
            "confirm_password": "Passworddd",
        }
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "password" and "number" in d["message"] for d in details)

    def test_register_password_mismatch(self, client: TestClient):
        payload = {**VALID_REGISTER, "confirm_password": "Different1"}
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "confirmPassword" and "do not match" in d["message"] for d in details)

    def test_register_terms_not_accepted(self, client: TestClient):
        payload = {**VALID_REGISTER, "accept_terms": False}
        resp = client.post(REGISTER_URL, json=payload)
        assert resp.status_code == 400
        details = resp.json()["error"]["details"]
        assert any(d["field"] == "acceptTerms" and "Terms" in d["message"] for d in details)


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


class TestLogin:
    def _register(self, client: TestClient) -> None:
        client.post(REGISTER_URL, json=VALID_REGISTER)

    def test_login_success(self, client: TestClient):
        self._register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["user"]["email"] == "ada@example.com"
        assert "refresh_token" in resp.cookies

    def test_login_wrong_password(self, client: TestClient):
        self._register(client)
        resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "WrongPass1"},
        )
        assert resp.status_code == 401
        err = resp.json()["error"]
        assert err["code"] == "INVALID_CREDENTIALS"
        assert err["message"] == "Invalid email or password."

    def test_login_nonexistent_email(self, client: TestClient):
        resp = client.post(
            LOGIN_URL,
            json={"email": "ghost@example.com", "password": "Password1"},
        )
        assert resp.status_code == 401
        err = resp.json()["error"]
        assert err["code"] == "INVALID_CREDENTIALS"

    def test_login_missing_fields(self, client: TestClient):
        resp = client.post(LOGIN_URL, json={"email": "", "password": ""})
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# Me (protected)
# ---------------------------------------------------------------------------


class TestMe:
    def test_me_authenticated(self, client: TestClient):
        resp = client.post(REGISTER_URL, json=VALID_REGISTER)
        token = resp.json()["access_token"]
        me_resp = client.get(ME_URL, headers={"Authorization": f"Bearer {token}"})
        assert me_resp.status_code == 200
        data = me_resp.json()
        assert data["email"] == "ada@example.com"
        assert data["full_name"] == "Ada Lovelace"

    def test_me_unauthenticated(self, client: TestClient):
        resp = client.get(ME_URL)
        assert resp.status_code == 401

    def test_me_invalid_token(self, client: TestClient):
        resp = client.get(ME_URL, headers={"Authorization": "Bearer invalidtoken"})
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Refresh
# ---------------------------------------------------------------------------


class TestRefresh:
    def test_refresh_success(self, client: TestClient):
        reg = client.post(REGISTER_URL, json=VALID_REGISTER)
        assert "refresh_token" in reg.cookies

        refresh_resp = client.post(REFRESH_URL)
        assert refresh_resp.status_code == 200
        data = refresh_resp.json()
        assert "access_token" in data
        assert "refresh_token" in refresh_resp.cookies

    def test_refresh_no_cookie(self, client: TestClient):
        # Clear cookies then attempt refresh
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


class TestLogout:
    def test_logout_success(self, client: TestClient):
        client.post(REGISTER_URL, json=VALID_REGISTER)
        resp = client.post(LOGOUT_URL)
        assert resp.status_code == 204

    def test_logout_revokes_refresh_token(self, client: TestClient):
        client.post(REGISTER_URL, json=VALID_REGISTER)
        client.post(LOGOUT_URL)
        # After logout, refresh should fail
        resp = client.post(REFRESH_URL)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_TOKEN"


# ---------------------------------------------------------------------------
# Forgot password
# ---------------------------------------------------------------------------


class TestForgotPassword:
    def test_forgot_password_existing_email(self, client: TestClient):
        client.post(REGISTER_URL, json=VALID_REGISTER)
        resp = client.post(FORGOT_URL, json={"email": "ada@example.com"})
        assert resp.status_code == 202
        data = resp.json()
        assert "reset link" in data["message"]

    def test_forgot_password_nonexistent_email(self, client: TestClient):
        # Must return 202 regardless (enumeration-safe)
        resp = client.post(FORGOT_URL, json={"email": "ghost@example.com"})
        assert resp.status_code == 202
        data = resp.json()
        assert "reset link" in data["message"]

    def test_forgot_password_invalid_email(self, client: TestClient):
        resp = client.post(FORGOT_URL, json={"email": "not-an-email"})
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"


# ---------------------------------------------------------------------------
# Reset password (end-to-end using the DB directly to obtain the raw token)
# ---------------------------------------------------------------------------


class TestResetPassword:
    def test_reset_password_invalid_token(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "totally-invalid-token",
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "INVALID_TOKEN"

    def test_reset_password_weak_password(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "any-token",
                "password": "weak",
                "confirm_password": "weak",
            },
        )
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"

    def test_reset_password_mismatch(self, client: TestClient):
        resp = client.post(
            RESET_URL,
            json={
                "token": "any-token",
                "password": "NewPassw0rd",
                "confirm_password": "Different1",
            },
        )
        assert resp.status_code == 400
        err = resp.json()["error"]
        assert err["code"] == "VALIDATION_ERROR"

    def test_reset_password_end_to_end(self, client: TestClient, db):
        """Register a user, create a reset token directly in the DB, then reset."""
        import hashlib
        import secrets
        from datetime import datetime, timedelta, timezone
        from app.models.password_reset import PasswordReset
        from app.models.user import User

        # Register
        client.post(REGISTER_URL, json=VALID_REGISTER)

        # Fetch user from DB
        user = db.query(User).filter(User.email == "ada@example.com").first()
        assert user is not None

        # Create a raw token and store its hash in the DB
        raw_token = secrets.token_urlsafe(48)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=30)
        pr = PasswordReset(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        db.add(pr)
        db.flush()

        # Now call the reset endpoint
        resp = client.post(
            RESET_URL,
            json={
                "token": raw_token,
                "password": "NewPassw0rd",
                "confirm_password": "NewPassw0rd",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "updated" in data["message"]

        # Old password should no longer work
        login_resp = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "Password1"},
        )
        assert login_resp.status_code == 401

        # New password should work
        login_resp2 = client.post(
            LOGIN_URL,
            json={"email": "ada@example.com", "password": "NewPassw0rd"},
        )
        assert login_resp2.status_code == 200

    def test_reset_password_token_single_use(self, client: TestClient, db):
        """A used token cannot be reused."""
        import hashlib
        import secrets
        from datetime import datetime, timedelta, timezone
        from app.models.password_reset import PasswordReset
        from app.models.user import User

        client.post(REGISTER_URL, json=VALID_REGISTER)
        user = db.query(User).filter(User.email == "ada@example.com").first()

        raw_token = secrets.token_urlsafe(48)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=30)
        pr = PasswordReset(user_id=user.id, token_hash=token_hash, expires_at=expires_at)
        db.add(pr)
        db.flush()

        payload = {
            "token": raw_token,
            "password": "NewPassw0rd",
            "confirm_password": "NewPassw0rd",
        }
        first = client.post(RESET_URL, json=payload)
        assert first.status_code == 200

        second = client.post(RESET_URL, json=payload)
        assert second.status_code == 400
        assert second.json()["error"]["code"] == "INVALID_TOKEN"
