"""US-01 — Register an account."""
import pytest
from fastapi.testclient import TestClient


VALID_PAYLOAD = {
    "full_name": "Ada Lovelace",
    "email": "ada@example.com",
    "password": "Password1",
    "confirm_password": "Password1",
    "accept_terms": True,
}


def test_register_success(client: TestClient):
    resp = client.post("/api/v1/auth/register", json=VALID_PAYLOAD)
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "ada@example.com"
    assert data["user"]["full_name"] == "Ada Lovelace"
    assert "id" in data["user"]
    # httpOnly cookie should be set
    assert "refresh_token" in resp.cookies


def test_register_duplicate_email(client: TestClient):
    client.post("/api/v1/auth/register", json=VALID_PAYLOAD)
    resp = client.post("/api/v1/auth/register", json=VALID_PAYLOAD)
    assert resp.status_code == 409
    err = resp.json()["error"]
    assert err["code"] == "EMAIL_TAKEN"
    assert err["message"] == "That email is already registered."


def test_register_weak_password_too_short(client: TestClient):
    payload = {**VALID_PAYLOAD, "password": "short", "confirm_password": "short"}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    details = err["details"]
    pw_errors = [d for d in details if d["field"] == "password"]
    assert any("8 characters" in e["message"] for e in pw_errors)


def test_register_weak_password_no_uppercase(client: TestClient):
    payload = {**VALID_PAYLOAD, "password": "password1", "confirm_password": "password1"}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    pw_errors = [d for d in details if d["field"] == "password"]
    assert any("uppercase" in e["message"] for e in pw_errors)


def test_register_password_mismatch(client: TestClient):
    payload = {**VALID_PAYLOAD, "confirm_password": "Different1"}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    cp_errors = [d for d in details if d["field"] == "confirmPassword"]
    assert any("do not match" in e["message"] for e in cp_errors)


def test_register_terms_not_accepted(client: TestClient):
    payload = {**VALID_PAYLOAD, "accept_terms": False}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    terms_errors = [d for d in details if d["field"] == "acceptTerms"]
    assert any("Terms" in e["message"] for e in terms_errors)


def test_register_missing_full_name(client: TestClient):
    payload = {**VALID_PAYLOAD, "full_name": ""}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    name_errors = [d for d in details if d["field"] == "fullName"]
    assert any("required" in e["message"] for e in name_errors)


def test_register_invalid_email(client: TestClient):
    payload = {**VALID_PAYLOAD, "email": "not-an-email"}
    resp = client.post("/api/v1/auth/register", json=payload)
    assert resp.status_code == 400
    details = resp.json()["error"]["details"]
    email_errors = [d for d in details if d["field"] == "email"]
    assert any("valid email" in e["message"] for e in email_errors)
