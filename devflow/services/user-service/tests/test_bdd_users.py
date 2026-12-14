"""BDD steps for tests/users.feature (pytest-bdd)."""

import pytest
from pytest_bdd import given, scenario, then, when


@pytest.fixture
def ctx():
    return {}


@scenario("users.feature", "Register then fetch a user")
def test_bdd_register_fetch():
    pass


@scenario("users.feature", "Duplicate email is rejected")
def test_bdd_duplicate():
    pass


@scenario("users.feature", "Soft-deleted users disappear from the active list")
def test_bdd_soft_delete():
    pass


@given('a new user "alice" with email "alice@example.com"')
def _alice(ctx):
    ctx["payload"] = {"email": "alice@example.com", "username": "alice", "full_name": "Alice"}


@given('a registered user with email "bob@example.com"')
def _bob(ctx, client):
    r = client.post("/api/v1/users/", json={"email": "bob@example.com", "username": "bob"})
    assert r.status_code == 201
    ctx["payload"] = {"email": "bob@example.com", "username": "bob2"}


@given('a registered user "carol"')
def _carol(ctx, client):
    r = client.post("/api/v1/users/", json={"email": "carol@example.com", "username": "carol"})
    assert r.status_code == 201
    ctx["user_id"] = r.json()["id"]


@when("I register the user")
def _register(ctx, client):
    ctx["resp"] = client.post("/api/v1/users/", json=ctx["payload"])


@when("I register another user with the same email")
def _register_again(ctx, client):
    ctx["resp"] = client.post("/api/v1/users/", json=ctx["payload"])


@when("I delete the user")
def _delete(ctx, client):
    assert client.delete(f"/api/v1/users/{ctx['user_id']}").status_code == 204


@then("the response is 201 with an id")
def _created(ctx):
    assert ctx["resp"].status_code == 201
    ctx["user_id"] = ctx["resp"].json()["id"]


@then("fetching the user returns the same email")
def _fetched(ctx, client):
    r = client.get(f"/api/v1/users/{ctx['user_id']}")
    assert r.json()["email"] == "alice@example.com"


@then("the response is 409")
def _conflict(ctx):
    assert ctx["resp"].status_code == 409


@then("the user is absent from the active list")
def _absent(ctx, client):
    users = client.get("/api/v1/users/").json()["users"]
    assert all(u["id"] != ctx["user_id"] for u in users)


@then("fetching by id shows is_active false")
def _inactive(ctx, client):
    assert client.get(f"/api/v1/users/{ctx['user_id']}").json()["is_active"] is False
