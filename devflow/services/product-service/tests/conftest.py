"""Shared test setup: in-memory SQLite + dependency override + per-test reset.

Previously each test module built its own engine/override, so modules
interfered (tables dropped by one module's fixture broke another's).
One conftest for the whole service fixes that.
"""

import os

os.environ.setdefault("JWT_SECRET", "test-secret-that-is-at-least-32-chars-long")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest
from app.database import get_db
from app.main import app
from app.models import Base
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

test_engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def client():
    """Authenticated client (stateless JWT minted directly — no DB user needed)."""
    from app.auth import create_access_token

    token = create_access_token(1, "test-user")
    return TestClient(app, headers={"Authorization": f"Bearer {token}"})


@pytest.fixture()
def anon_client():
    return TestClient(app, raise_server_exceptions=False)
