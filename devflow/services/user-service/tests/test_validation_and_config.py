"""Validation, pagination-bound and health-failure tests (User Service)."""

import pytest
from app.database import get_db
from app.main import app


def test_create_user_invalid_email_returns_422(client):
    r = client.post("/api/v1/users/", json={"email": "not-an-email", "username": "valid1"})
    assert r.status_code == 422


def test_create_user_username_with_space_returns_422(client):
    # Regression: old validator stripped _/- then isalnum() — "a b" slipped through.
    r = client.post("/api/v1/users/", json={"email": "ab@example.com", "username": "a b"})
    assert r.status_code == 422


def test_create_user_duplicate_username_returns_409(client):
    client.post("/api/v1/users/", json={"email": "one@example.com", "username": "samename"})
    r = client.post("/api/v1/users/", json={"email": "two@example.com", "username": "samename"})
    assert r.status_code == 409


def test_list_users_limit_above_100_returns_422(client):
    assert client.get("/api/v1/users/?limit=101").status_code == 422


def test_list_users_negative_skip_returns_422(client):
    assert client.get("/api/v1/users/?skip=-1").status_code == 422


def test_update_user_not_found_returns_404(client):
    assert client.put("/api/v1/users/99999", json={"full_name": "Ghost"}).status_code == 404


def test_root_endpoint_identifies_service(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["service"] == "user-service"


def test_health_returns_503_when_db_down(client):
    class BrokenDB:
        def execute(self, *a, **k):
            raise RuntimeError("connection refused")

        def close(self):
            pass

    def broken_db():
        yield BrokenDB()

    original = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = broken_db
    try:
        assert client.get("/health").status_code == 503
    finally:
        if original is not None:
            app.dependency_overrides[get_db] = original


@pytest.mark.parametrize("username", ["ab", "has space", "bad!name", "ünïcode"])
def test_bad_usernames_rejected(client, username):
    r = client.post("/api/v1/users/", json={"email": "x@example.com", "username": username})
    assert r.status_code == 422
