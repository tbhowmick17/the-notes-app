"""Token verification, signup and login."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from tests.test_helper import ALICE, BOB, SECRET, auth, create_note, login, signup


# ---------- Token verification ----------

def test_me_returns_identity_from_token(client):
    assert client.get("/auth/me", headers=auth(ALICE)).json() == {"user_id": "user-1"}
    assert client.get("/auth/me", headers=auth(BOB)).json() == {"user_id": "user-2"}


@pytest.mark.parametrize(
    "headers",
    [
        {},                                              # no header
        {"Authorization": "Bearer not-a-jwt"},           # garbage
        {"Authorization": f"Bearer {ALICE[:-2]}xx"},     # tampered signature
        {"Authorization": ALICE},                        # missing "Bearer " prefix
    ],
)
def test_invalid_auth_returns_401(client, headers):
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_token_signed_with_wrong_secret_is_rejected(client):
    forged = jwt.encode({"sub": "user-1"}, "wrong-secret-that-is-long-enough-123", algorithm="HS256")
    assert client.get("/auth/me", headers=auth(forged)).status_code == 401


def test_alg_none_token_is_rejected(client):
    forged = jwt.encode({"sub": "user-1"}, None, algorithm="none")
    assert client.get("/auth/me", headers=auth(forged)).status_code == 401


def test_expired_token_is_rejected(client):
    expired = jwt.encode(
        {"sub": "user-1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        SECRET,
        algorithm="HS256",
    )
    assert client.get("/auth/me", headers=auth(expired)).status_code == 401


def test_token_without_sub_is_rejected(client):
    no_sub = jwt.encode({"email": "x@example.com"}, SECRET, algorithm="HS256")
    assert client.get("/auth/me", headers=auth(no_sub)).status_code == 401


# ---------- Signup / login ----------

def test_signup_and_login_issue_working_token(client):
    r = signup(client)
    assert r.status_code == 201
    user_id = r.json()["id"]
    assert "password" not in str(r.json())  # hash never returned

    r = login(client)
    assert r.status_code == 200
    token = r.json()["access_token"]

    assert client.get("/auth/me", headers=auth(token)).json() == {"user_id": user_id}
    note = create_note(client, token, "Carol's note")
    assert client.get(f"/notes/{note['id']}", headers=auth(token)).status_code == 200


def test_new_user_is_isolated_from_static_users(client):
    signup(client)
    carol = login(client).json()["access_token"]
    note_id = create_note(client, ALICE)["id"]
    assert client.get("/notes", headers=auth(carol)).json() == []
    assert client.get(f"/notes/{note_id}", headers=auth(carol)).status_code == 404


def test_duplicate_email_is_rejected(client):
    assert signup(client).status_code == 201
    assert signup(client, email="CAROL@example.com").status_code == 409  # case-insensitive


@pytest.mark.parametrize(
    "email,password",
    [("carol@example.com", "wrong-password"), ("nobody@example.com", "correct-horse")],
)
def test_bad_login_returns_same_401(client, email, password):
    signup(client)
    r = login(client, email, password)
    assert r.status_code == 401
    assert r.json()["detail"] == "Invalid email or password"


def test_signup_validation(client):
    assert signup(client, email="not-an-email").status_code == 422
    assert signup(client, password="short").status_code == 422