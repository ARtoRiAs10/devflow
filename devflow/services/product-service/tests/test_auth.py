"""Authentication + rate-limit tests (Product Service)."""

from datetime import UTC, datetime, timedelta

import jwt
from app.auth import create_access_token
from app.database import settings
from app.ratelimit import limiter

SAMPLE = {"name": "Widget", "price": 9.99, "stock": 5, "sku": "WGT-1"}


def test_anonymous_list_is_401(anon_client):
    assert anon_client.get("/api/v1/products/").status_code == 401


def test_anonymous_create_is_401(anon_client):
    assert anon_client.post("/api/v1/products/", json=SAMPLE).status_code == 401


def test_valid_token_from_shared_secret_works(client):
    r = client.post("/api/v1/products/", json=SAMPLE)
    assert r.status_code == 201


def test_expired_token_is_401(anon_client):
    import os

    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(UTC) - timedelta(minutes=1)},
        os.environ["JWT_SECRET"],
        algorithm="HS256",
    )
    r = anon_client.get("/api/v1/products/", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401


def test_token_helper_roundtrip():
    token = create_access_token(7, "seven")
    payload = jwt.decode(token, options={"verify_signature": False})
    assert payload["sub"] == "7" and payload["username"] == "seven"


def test_global_rate_limit_returns_429(anon_client):
    limiter.enabled = True
    try:
        statuses = [anon_client.get("/api/v1/products/").status_code for _ in range(125)]
        assert 429 in statuses, statuses[-5:]
    finally:
        limiter.enabled = settings.RATE_LIMIT_ENABLED
