"""BDD steps for tests/products.feature (pytest-bdd)."""

import pytest
from pytest_bdd import given, scenario, then, when


@pytest.fixture
def ctx():
    return {}


@scenario("products.feature", "Create then adjust stock within bounds")
def test_bdd_stock_ok():
    pass


@scenario("products.feature", "Stock cannot be driven negative")
def test_bdd_stock_guard():
    pass


@scenario("products.feature", "Invalid pricing is rejected on update as on create")
def test_bdd_price_update():
    pass


def _create(client, sku, stock):
    r = client.post(
        "/api/v1/products/",
        json={"name": "Widget", "price": 9.99, "stock": stock, "sku": sku},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


@given('a product with stock 10 and sku "WGT-100"')
def _p1(ctx, client):
    ctx["pid"] = _create(client, "WGT-100", 10)


@given('a product with stock 3 and sku "WGT-200"')
def _p2(ctx, client):
    ctx["pid"] = _create(client, "WGT-200", 3)


@given('a product with sku "WGT-300"')
def _p3(ctx, client):
    ctx["pid"] = _create(client, "WGT-300", 1)


@when("I add 5 units of stock")
def _add(ctx, client):
    ctx["resp"] = client.patch(f"/api/v1/products/{ctx['pid']}/stock?delta=5")


@when("I remove 10 units of stock")
def _remove(ctx, client):
    ctx["resp"] = client.patch(f"/api/v1/products/{ctx['pid']}/stock?delta=-10")


@when("I update its price to -4.99")
def _bad_price(ctx, client):
    ctx["resp"] = client.put(f"/api/v1/products/{ctx['pid']}", json={"price": -4.99})


@then("the product stock is 15")
def _stock15(ctx):
    assert ctx["resp"].json()["stock"] == 15


@then("the response is 400")
def _r400(ctx):
    assert ctx["resp"].status_code == 400


@then("the response is 422")
def _r422(ctx):
    assert ctx["resp"].status_code == 422


@then("the product stock is unchanged")
def _unchanged(ctx, client):
    assert client.get(f"/api/v1/products/{ctx['pid']}").json()["stock"] == 3
