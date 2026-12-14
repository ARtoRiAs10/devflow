"""Validation, stock-integrity and health-failure tests (Product Service)."""

import pytest
from app.database import get_db
from app.main import app

SAMPLE = {
    "name": "Widget Pro",
    "price": 29.99,
    "stock": 100,
    "sku": "WGT-001",
    "category": "widgets",
}


def test_update_product_negative_price_returns_422(client):
    # Regression: ProductUpdate had no validators — PUT bypassed create rules.
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    assert client.put(f"/api/v1/products/{pid}", json={"price": -1}).status_code == 422


def test_update_product_negative_stock_returns_422(client):
    pid = client.post("/api/v1/products/", json=SAMPLE).json()["id"]
    assert client.put(f"/api/v1/products/{pid}", json={"stock": -5}).status_code == 422


def test_adjust_stock_not_found_returns_404(client):
    assert client.patch("/api/v1/products/99999/stock?delta=1").status_code == 404


def test_adjust_stock_down_to_exactly_zero(client):
    pid = client.post("/api/v1/products/", json={**SAMPLE, "stock": 5}).json()["id"]
    r = client.patch(f"/api/v1/products/{pid}/stock?delta=-5")
    assert r.status_code == 200
    assert r.json()["stock"] == 0


def test_duplicate_sku_is_case_insensitive(client):
    client.post("/api/v1/products/", json={**SAMPLE, "sku": "wgt-001"})
    r = client.post("/api/v1/products/", json={**SAMPLE, "sku": "WGT-001"})
    assert r.status_code == 409


def test_list_in_stock_filter(client):
    client.post("/api/v1/products/", json={**SAMPLE, "stock": 3})
    client.post("/api/v1/products/", json={**SAMPLE, "sku": "OUT-001", "stock": 0})
    body = client.get("/api/v1/products/?in_stock=true").json()
    assert body["total"] == 1
    assert body["products"][0]["stock"] == 3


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


@pytest.mark.parametrize("payload", [{"price": -0.01}, {"stock": -1}])
def test_create_rejects_negative_values(client, payload):
    body = {**SAMPLE, "sku": "NEG-001", **payload}
    assert client.post("/api/v1/products/", json=body).status_code == 422
