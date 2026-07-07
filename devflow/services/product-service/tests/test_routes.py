"""Integration tests for the Product Service (in-memory SQLite)."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import get_db
from app.models import Base

TEST_DB_URL = "sqlite://"

test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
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


client = TestClient(app)

SAMPLE = {"name": "Widget Pro", "price": 29.99, "stock": 100, "sku": "WGT-001", "category": "widgets"}


def test_health():
    assert client.get("/health").status_code == 200


def test_create_product():
    r = client.post("/api/v1/products/", json=SAMPLE)
    assert r.status_code == 201
    body = r.json()
    assert body["sku"] == "WGT-001"
    assert body["price"] == 29.99
    assert body["stock"] == 100


def test_create_duplicate_sku_returns_409():
    client.post("/api/v1/products/", json=SAMPLE)
    r = client.post("/api/v1/products/", json=SAMPLE)
    assert r.status_code == 409


def test_negative_price_returns_422():
    bad = {**SAMPLE, "price": -5, "sku": "BAD-001"}
    r = client.post("/api/v1/products/", json=bad)
    assert r.status_code == 422


def test_list_products_with_category_filter():
    client.post("/api/v1/products/", json=SAMPLE)
    client.post("/api/v1/products/", json={**SAMPLE, "sku": "OTH-001", "category": "other"})
    r = client.get("/api/v1/products/?category=widgets")
    assert r.json()["total"] == 1


def test_get_product():
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    assert client.get(f"/api/v1/products/{pid}").status_code == 200


def test_get_product_not_found():
    assert client.get("/api/v1/products/99999").status_code == 404


def test_update_product_price():
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    r = client.put(f"/api/v1/products/{pid}", json={"price": 39.99})
    assert r.status_code == 200
    assert r.json()["price"] == 39.99


def test_adjust_stock_add():
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    r = client.patch(f"/api/v1/products/{pid}/stock?delta=50")
    assert r.status_code == 200
    assert r.json()["stock"] == 150


def test_adjust_stock_insufficient():
    pid = client.post("/api/v1/products/", json={**SAMPLE, "stock": 5}).json()["id"]
    r = client.patch(f"/api/v1/products/{pid}/stock?delta=-10")
    assert r.status_code == 400


def test_soft_delete():
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    assert client.delete(f"/api/v1/products/{pid}").status_code == 204
    assert client.get(f"/api/v1/products/{pid}").json()["is_active"] is False
    assert client.get("/api/v1/products/").json()["total"] == 0
