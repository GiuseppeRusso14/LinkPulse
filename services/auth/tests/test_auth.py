from datetime import datetime, timedelta, timezone

import jwt
import pytest
from linkpulse_common import db

USER = {"email": "mario@example.com", "password": "password-di-prova"}


def register(client, **changes):
    return client.post("/api/auth/register", json=USER | changes)


def login(client, **changes):
    return client.post("/api/auth/login", json=USER | changes)


def me(client, token):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def test_register_login_me(client):
    response = register(client)
    assert response.status_code == 201
    assert response.json["user"]["email"] == USER["email"]
    assert "password_hash" not in response.json["user"]

    response = login(client)
    assert response.status_code == 200
    response = me(client, response.json["token"])
    assert response.status_code == 200
    assert response.json["user"]["email"] == USER["email"]


def test_password_is_stored_hashed(app, client):
    register(client)
    with app.app_context(), db.connection() as conn:
        stored = conn.execute("SELECT password_hash FROM auth.users").fetchone()["password_hash"]
    assert stored.startswith("scrypt:")
    assert USER["password"] not in stored


def test_email_is_unique_and_case_insensitive(client):
    register(client)
    assert register(client, email=" MARIO@Example.com ").status_code == 409
    assert login(client, email="Mario@example.com").status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "non-una-email"},
        {"email": "a\x00@example.com"},
        {"email": "a" * 250 + "@example.com"},
        {"email": None},
        {"password": "corta"},
        {"password": "x" * 129},
        {"password": 12345678},
    ],
)
def test_register_rejects_invalid_data(client, changes):
    response = register(client, **changes)
    assert response.status_code == 400
    assert response.json["error"]


@pytest.mark.parametrize("body", ["", "non json", "[]", "null"])
def test_body_must_be_a_json_object(client, body):
    response = client.post("/api/auth/login", data=body, content_type="application/json")
    assert response.status_code == 400


def test_malformed_unicode_is_rejected(client):
    body = b'{"email": "mario@example.com", "password": "\\ud800aaaaaaaa"}'
    for path in ("login", "register"):
        response = client.post(f"/api/auth/{path}", data=body, content_type="application/json")
        assert response.status_code == 400


def test_too_large_body_is_rejected(client):
    assert login(client, password="x" * 70_000).status_code == 413


def test_login_errors_do_not_reveal_registered_emails(client):
    register(client)
    wrong_password = login(client, password="password-sbagliata")
    unknown_email = login(client, email="altro@example.com")
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json == unknown_email.json
    assert login(client, email="a\x00@example.com").status_code == 401


def test_me_requires_a_valid_token(app, client):
    user_id = register(client).json["user"]["id"]
    now = datetime.now(timezone.utc)
    secret = app.config["JWT_SECRET"]
    valid = {"sub": str(user_id), "exp": now + timedelta(minutes=5)}

    assert client.get("/api/auth/me").status_code == 401
    assert me(client, "abc").status_code == 401
    assert me(client, jwt.encode(valid, "x" * 32, algorithm="HS256")).status_code == 401
    assert me(client, jwt.encode(valid, None, algorithm="none")).status_code == 401
    expired = valid | {"exp": now - timedelta(minutes=1)}
    assert me(client, jwt.encode(expired, secret, algorithm="HS256")).status_code == 401
    without_expiry = {"sub": str(user_id)}
    assert me(client, jwt.encode(without_expiry, secret, algorithm="HS256")).status_code == 401
    assert me(client, jwt.encode(valid, secret, algorithm="HS256")).status_code == 200


def test_me_after_user_is_deleted(app, client):
    token = register(client).json["token"]
    with app.app_context(), db.connection() as conn:
        conn.execute("DELETE FROM auth.users")
    assert me(client, token).status_code == 401


def test_unknown_path_returns_json(client):
    response = client.get("/api/auth/inesistente")
    assert response.status_code == 404
    assert response.json["error"]
