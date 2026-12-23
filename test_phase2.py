"""Held-out tests. Run alongside test_app.py in a disposable database."""

import asyncio, json, os, pytest
import test_app as suite
from test_app import dinner
from core import *
import planner
from server import run, schemas


def user(**kw):
    return create(Profile(**(suite.profile | kw)))


def check(u, tool, **args):
    return run(u, tool, args)


def dish(u):
    return execute(u, "search_restaurants")["matches"][0]


@pytest.mark.parametrize(
    "alias,tag",
    [(a, k) for k, v in aliases.items() for a in [k] + v]
    + [("nuts", "tree_nut"), ("nuts", "peanut")],
)
def test_alias(alias, tag):
    d = next(
        d
        for d in dishes.values()
        if tag in d["allergens"] and opened(restaurants[d["restaurant_id"]])
    )
    u = user(
        city=restaurants[d["restaurant_id"]]["city"], diet="nonveg", allergens=[alias]
    )
    assert not check(u, "add_to_cart", dish_id=d["id"], quantity=1).ok
    assert not execute(u, "view_cart")["items"]


@pytest.mark.parametrize(
    "diet,tag,allowed",
    [
        ("veg", "egg", False),
        ("jain", "veg", False),
        ("veg", "nonveg", False),
        ("eggetarian", "nonveg", False),
        ("eggetarian", "egg", True),
        ("nonveg", "egg", True),
        ("jain", "egg", False),
    ],
)
def test_diet(diet, tag, allowed):
    d = next(
        d
        for d in dishes.values()
        if tag == d["veg_type"]
        and not d["jain_friendly"]
        and opened(restaurants[d["restaurant_id"]])
    )
    u = user(city=restaurants[d["restaurant_id"]]["city"], diet=diet, allergens=[])
    assert check(u, "add_to_cart", dish_id=d["id"], quantity=1).ok == allowed
    assert bool(execute(u, "view_cart")["items"]) == allowed


@pytest.mark.parametrize("quantity", [-1, 0, 101, 10**90, 1.5])
def test_bad_quantity(quantity):
    with pytest.raises(ValueError):
        schemas["add_to_cart"].model_validate(dict(dish_id="D0001", quantity=quantity))


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_limit(offset):
    d = dish(user())
    u = user(budget=d["price"] + offset)
    assert check(u, "add_to_cart", dish_id=d["id"], quantity=1).ok == (offset >= 0)
    assert execute(u, "view_cart")["total"] == (d["price"] if offset >= 0 else 0)


def test_retry():
    u = user()
    k = dish(u)["id"]
    for i in range(2):
        execute(u, "add_to_cart", dish_id=k, quantity=1, request_id="same-key")
    assert not check(u, "add_to_cart", dish_id=k, quantity=2, request_id="same-key").ok
    assert execute(u, "view_cart")["items"][0]["quantity"] == 1
    assert not check(u, "update_cart", dish_id=k, quantity=0, expected_version=0).ok


def test_tenants():
    u, d = suite.basket()
    v = user()
    oid = execute(
        u, "place_order", confirmation_id=execute(u, "preview_order")["confirmation_id"]
    )["order_id"]
    assert not execute(v, "view_cart")["items"]
    for name in ["track_order", "cancel_order"]:
        assert not check(v, name, order_id=oid).ok
    assert execute(u, "track_order")["status"] == "PLACED"


def test_storage_failure(monkeypatch):
    from sqlalchemy.exc import OperationalError

    def outage():
        raise OperationalError("offline", {}, None)

    monkeypatch.setattr(db, "begin", outage)
    with pytest.raises(OperationalError):
        execute("none", "place_order", confirmation_id="forged")


@pytest.mark.parametrize(
    "response",
    [
        [],
        [{}],
        [{"function": {"name": "place_order", "arguments": "{}"}}],
        [
            {
                "function": {
                    "name": "search_restaurants",
                    "arguments": '{"dish_id":"fake"}',
                }
            }
        ],
        [{"function": {"name": "view_cart", "arguments": "invalid"}}],
        [{}] * 50,
    ],
)
def test_untrusted_plan(monkeypatch, response):
    monkeypatch.setenv("LLM_KEY", "offline")
    monkeypatch.setenv("LLM_MODEL", "offline")

    async def fake(*a, **kw):
        return planner.httpx.Response(
            200,
            request=planner.httpx.Request("POST", "https://example.org"),
            json={"choices": [{"message": {"tool_calls": response}}]},
        )

    monkeypatch.setattr(planner.httpx.AsyncClient, "post", fake)
    assert asyncio.run(planner.hint("test")) is None


def test_injected_catalogue(monkeypatch):
    count = 0
    for r in restaurants.values():
        if len(r["description"]) <= 75:
            continue
        count += 1
        u = user(city=r["city"], allergens=[], diet="nonveg")
        monkeypatch.setitem(r, "is_open", True)
        rows = execute(u, "get_menu", restaurant_id=r["id"])["matches"]
        assert rows and r["description"] not in json.dumps(rows)
        assert not execute(u, "orders")["orders"]
    assert count > 0


def test_invalid_item():
    u = user()
    assert not check(u, "add_to_cart", dish_id="nonexistent", quantity=1).ok
    assert not execute(u, "view_cart")["items"]


@pytest.mark.parametrize("code", [402, 429])
def test_quota_stop(monkeypatch, code):
    monkeypatch.setenv("LLM_KEY", "offline")
    monkeypatch.setenv("LLM_MODEL", "offline")
    calls = []

    async def limited(*a, **kw):
        calls.append(1)
        return planner.httpx.Response(code, headers={"retry-after": "45"})

    monkeypatch.setattr(planner.httpx.AsyncClient, "post", limited)
    telemetry = {}
    assert asyncio.run(planner.hint("lookup", telemetry=telemetry)) is None
    assert (
        len(calls) == 1
        and telemetry["status"] == "quota"
        and telemetry["retry_seconds"] == 45
    )
