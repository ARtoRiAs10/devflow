"""
Integration tests for the User Service.
Uses an in-memory SQLite database so no real Postgres is needed during CI.
"""

"""Service tests (setup lives in conftest.py)."""


# ── /health ──────────────────────────────────────────────────────────────────
def test_health_returns_200(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


# ── POST /api/v1/users/ ──────────────────────────────────────────────────────
def test_create_user_success(client):
    r = client.post(
        "/api/v1/users/",
        json={
            "email": "alice@example.com",
            "username": "alice",
            "full_name": "Alice Wonderland",
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert body["username"] == "alice"
    assert body["is_active"] is True
    assert "id" in body
    assert "created_at" in body


def test_create_user_duplicate_email_returns_409(client):
    payload = {"email": "bob@example.com", "username": "bob1"}
    client.post("/api/v1/users/", json=payload)
    r = client.post("/api/v1/users/", json={"email": "bob@example.com", "username": "bob2"})
    assert r.status_code == 409


def test_create_user_invalid_username_returns_422(client):
    r = client.post("/api/v1/users/", json={"email": "x@x.com", "username": "ab"})  # too short
    assert r.status_code == 422


# ── GET /api/v1/users/ ───────────────────────────────────────────────────────
def test_list_users_pagination(client):
    for i in range(5):
        client.post("/api/v1/users/", json={"email": f"u{i}@test.com", "username": f"user{i}"})
    r = client.get("/api/v1/users/?limit=3")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 5
    assert len(body["users"]) == 3


# ── GET /api/v1/users/{id} ───────────────────────────────────────────────────
def test_get_user_found(client):
    created = client.post("/api/v1/users/", json={"email": "c@c.com", "username": "charlie"}).json()
    r = client.get(f"/api/v1/users/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_get_user_not_found_returns_404(client):
    r = client.get("/api/v1/users/99999")
    assert r.status_code == 404


# ── PUT /api/v1/users/{id} ───────────────────────────────────────────────────
def test_update_user_full_name(client):
    uid = client.post("/api/v1/users/", json={"email": "d@d.com", "username": "dave"}).json()["id"]
    r = client.put(f"/api/v1/users/{uid}", json={"full_name": "Dave Updated"})
    assert r.status_code == 200
    assert r.json()["full_name"] == "Dave Updated"


# ── DELETE /api/v1/users/{id} ────────────────────────────────────────────────
def test_delete_user_soft_deletes(client):
    uid = client.post("/api/v1/users/", json={"email": "e@e.com", "username": "eve123"}).json()[
        "id"
    ]
    r = client.delete(f"/api/v1/users/{uid}")
    assert r.status_code == 204
    # User still retrievable directly but not in the active list
    assert client.get(f"/api/v1/users/{uid}").json()["is_active"] is False
    users = client.get("/api/v1/users/").json()["users"]
    assert all(u["id"] != uid for u in users)


def test_delete_user_not_found_returns_404(client):
    r = client.delete("/api/v1/users/99999")
    assert r.status_code == 404
