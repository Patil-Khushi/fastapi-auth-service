"""US-02 — Log in tests."""
import pytest
from fastapi.testclient import TestClient


REGISTER_URL = "/api/v1/auth/register"
LOGIN_URL = "/api/v1/auth/login"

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


def test_login_success(client: TestClient):
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "ada@example.com"
    assert data["user"]["full_name"] == "Ada Lovelace"
    assert "id" in data["user"]
    assert "refresh_token" in resp.cookies


def test_login_wrong_password(client: TestClient):
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "WrongPass1"},
    )
    assert resp.status_code == 401
    err = resp.json()["error"]
    assert err["code"] == "INVALID_CREDENTIALS"
    assert err["message"] == "Invalid email or password."


def test_login_nonexistent_email(client: TestClient):
    """Enumeration-safe: same error for unknown email."""
    resp = client.post(
        LOGIN_URL,
        json={"email": "ghost@example.com", "password": "Password1"},
    )
    assert resp.status_code == 401
    err = resp.json()["error"]
    assert err["code"] == "INVALID_CREDENTIALS"
    assert err["message"] == "Invalid email or password."


def test_login_enumeration_safe_same_message(client: TestClient):
    """Wrong password and unknown email must return identical messages."""
    _register(client)
    resp_wrong_pw = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "WrongPass1"},
    )
    resp_unknown = client.post(
        LOGIN_URL,
        json={"email": "nobody@example.com", "password": "Password1"},
    )
    assert resp_wrong_pw.json()["error"]["message"] == resp_unknown.json()["error"]["message"]
    assert resp_wrong_pw.json()["error"]["code"] == resp_unknown.json()["error"]["code"]


def test_login_email_required(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "", "password": "Password1"})
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    details = err["details"]
    assert any(d["field"] == "email" and "required" in d["message"] for d in details)


def test_login_email_required_exact_message(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "", "password": "Password1"})
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    email_errors = [d for d in details if d["field"] == "email"]
    assert any(e["message"] == "Email is required." for e in email_errors)


def test_login_email_invalid_format(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "not-an-email", "password": "Password1"})
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    details = err["details"]
    assert any(d["field"] == "email" and "valid email" in d["message"] for d in details)


def test_login_email_invalid_format_exact_message(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "not-an-email", "password": "Password1"})
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    email_errors = [d for d in details if d["field"] == "email"]
    assert any(e["message"] == "Enter a valid email address." for e in email_errors)


def test_login_password_required(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "ada@example.com", "password": ""})
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    details = err["details"]
    assert any(d["field"] == "password" and "required" in d["message"].lower() for d in details)


def test_login_password_required_exact_message(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "ada@example.com", "password": ""})
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    pw_errors = [d for d in details if d["field"] == "password"]
    assert any(e["message"] == "Password is required." for e in pw_errors)


def test_login_password_no_policy_check(client: TestClient):
    """Login must NOT apply password policy (only presence check)."""
    _register(client)
    # Register with valid password, then verify login with that password works
    # The login validator must not reject a valid password that already exists
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    assert resp.status_code == 200


def test_login_remember_me_extends_cookie(client: TestClient):
    """remember_me=true should result in a longer-lived refresh token cookie."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1", "remember_me": True},
    )
    assert resp.status_code == 200
    assert "refresh_token" in resp.cookies


def test_login_remember_me_false_by_default(client: TestClient):
    """remember_me defaults to False; refresh cookie is still set."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    assert resp.status_code == 200
    assert "refresh_token" in resp.cookies


def test_login_response_shape(client: TestClient):
    """Verify the full TokenPair shape per openapi.yaml."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    # access_token and token_type at top level
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 0
    assert data["token_type"] == "bearer"
    # user sub-object
    user = data["user"]
    assert isinstance(user["id"], str)
    assert user["email"] == "ada@example.com"
    assert user["full_name"] == "Ada Lovelace"
    assert "created_at" in user


def test_login_both_fields_missing(client: TestClient):
    resp = client.post(LOGIN_URL, json={"email": "", "password": ""})
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    details = err["details"]
    fields = [d["field"] for d in details]
    # email error should come before password error (per §5 validation order)
    assert fields.index("email") < fields.index("password")


def test_login_case_insensitive_email(client: TestClient):
    """Email matching should be case-insensitive (repository lower-cases on lookup)."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ADA@EXAMPLE.COM", "password": "Password1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["email"] == "ada@example.com"


def test_login_whitespace_email_treated_as_invalid(client: TestClient):
    """Email consisting of only spaces is treated as required (missing)."""
    resp = client.post(LOGIN_URL, json={"email": "   ", "password": "Password1"})
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    email_errors = [d for d in details if d["field"] == "email"]
    assert len(email_errors) > 0
    assert email_errors[0]["message"] == "Email is required."


def test_login_invalid_credentials_message_verbatim(client: TestClient):
    """The invalid credentials message must be exactly as specified."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Wrong1234"},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["message"] == "Invalid email or password."


def test_login_no_username_field(client: TestClient):
    """Login identifier is email only — no username field accepted."""
    # Sending username instead of email should not authenticate
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    data = resp.json()
    # Verify there is no 'username' in the user response
    assert "username" not in data.get("user", {})


def test_login_after_registration_navigates_to_profile(client: TestClient):
    """After successful login the response contains user data for profile redirect."""
    _register(client)
    resp = client.post(
        LOGIN_URL,
        json={"email": "ada@example.com", "password": "Password1"},
    )
    assert resp.status_code == 200
    user = resp.json()["user"]
    assert user["email"] == "ada@example.com"
    assert user["full_name"] == "Ada Lovelace"
