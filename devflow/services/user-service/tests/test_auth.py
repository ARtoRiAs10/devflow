"""Authentication + rate-limit tests (User Service)."""

import os
from datetime import UTC, datetime, timedelta

import jwt
from app.database import settings
from app.ratelimit import limiter

SECRET = os.environ["JWT_SECRET"]


def _register(client, username="alice", password="password123"):
    return client.post(
        "/api/v1/users/",
        json={"email": f"{username}@example.com", "username": username, "password": password},
    )


def test_anonymous_list_users_is_401(anon_client):
    assert anon_client.get("/api/v1/users/").status_code == 401


def test_anonymous_get_user_is_401(anon_client):
    assert anon_client.get("/api/v1/users/1").status_code == 401


def test_garbage_bearer_token_is_401(anon_client):
    r = anon_client.get("/api/v1/users/", headers={"Authorization": "Bearer junk"})
    assert r.status_code == 401


def test_expired_token_is_401(client):
    expired = jwt.encode(
        {"sub": "1", "username": "alice", "exp": datetime.now(UTC) - timedelta(minutes=5)},
        SECRET,
        algorithm="HS256",
    )
    r = client.get("/api/v1/users/", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_register_then_login_then_me(anon_client):
    assert _register(anon_client).status_code == 201
    login = anon_client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "password123"}
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    me = anon_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "alice"
    assert "password_hash" not in me.json()


def test_login_wrong_password_is_401(anon_client):
    _register(anon_client)
    r = anon_client.post(
        "/api/v1/auth/login", json={"username": "alice", "password": "wrong-password"}
    )
    assert r.status_code == 401


def test_login_unknown_user_is_401(anon_client):
    r = anon_client.post(
        "/api/v1/auth/login", json={"username": "ghost", "password": "whatever123"}
    )
    assert r.status_code == 401


def test_register_weak_password_is_422(anon_client):
    r = _register(anon_client, username="weakuser", password="short")
    assert r.status_code == 422


def test_login_is_rate_limited(anon_client):
    limiter.enabled = True
    try:
        statuses = [
            anon_client.post(
                "/api/v1/auth/login", json={"username": "x", "password": "bad-password"}
            ).status_code
            for _ in range(12)
        ]
        assert 429 in statuses, statuses
    finally:
        limiter.enabled = settings.RATE_LIMIT_ENABLED
