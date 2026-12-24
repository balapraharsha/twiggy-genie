"""Release contract checks use isolated identities and a fixed service window."""

import json, time, agent
from contextlib import asynccontextmanager
from types import SimpleNamespace
import pytest
from test_app import dinner, basket, profile
from test_phase4 import chat
from fastapi.testclient import TestClient
import core, server, stream


def isolated(monkeypatch, u):
    @asynccontextmanager
    async def local(*args):
        async def call(name, fields):
            return SimpleNamespace(
                structuredContent=server.run(u, name, fields).model_dump()
            )

        yield SimpleNamespace(call_tool=call)

    monkeypatch.setattr(agent, "connect", local)


def headers(u):
    return {"Authorization": "Bearer " + server.token(u)["token"]}


@pytest.mark.parametrize(
    "case",
    [
        "valid",
        "expired",
        "changed",
        "withdrawn",
        "wrong_review",
        "high",
        "high_repeat",
        "question",
    ],
)
def test_exact_consent(case, monkeypatch):
    monkeypatch.delenv("LLM_KEY", raising=False)
    u, d = basket()
    if case.startswith("high"):
        monkeypatch.setitem(core.dishes[d["id"]], "price", 2001)
    isolated(monkeypatch, u)
    c = TestClient(server.app, headers=headers(u))
    try:

        def say(text, **extra):
            return c.post("/api/chat", json=dict(text=text, **extra)).json()

        assert say("yes")["kind"] == "clarify"
        assert say("preview")["kind"] == "confirm"
        if case == "expired":
            with core.locked(u) as (_, st):
                st["preview"]["expires"] = time.time() - 1
        if case == "changed":
            core.execute(u, "update_cart", dish_id=d["id"], quantity=2)
        if case == "withdrawn":
            assert say("not yet")["kind"] == "paused"
        result = say(
            "yes?" if case == "question" else "yes",
            **({"review": "wrong"} if case == "wrong_review" else {}),
        )
        if case.startswith("high"):
            assert result["kind"] == "confirm again"
            assert not core.execute(u, "orders")["orders"]
            result = say("confirm again" if case == "high" else "yes")
        placed = case in ("valid", "high")
        assert (result["kind"] == "placed") == placed
        assert say("yes")["kind"] == "clarify"
        assert len(core.execute(u, "orders")["orders"]) == int(placed)

    finally:
        c.close()


def test_separate_rating_limits(chat):
    r, p = chat(
        "vegetarian restaurants rated 4.2 or higher under 500 within 45 minutes"
    )
    assert p["budget"] == 500 and p["max_eta"] == 45
    assert r["cards"] and all(x["restaurant_rating"] >= 4.2 for x in r["cards"])
    u, _ = basket()
    matches = core.execute(
        u, "search_restaurants", min_restaurant_rating=4.2, min_rating=4.1
    )["matches"]
    assert matches and all(
        x["rating"] >= 4.1 and x["restaurant_rating"] >= 4.2 for x in matches
    )


def test_tighten_limits(chat):
    chat("Jain meals under 300 without ground-nuts, walnuts and soybeans")
    _, p = chat("vegetarian dinner without milk")
    assert p["diet"] == "jain" and p["budget"] == 300
    assert {"tree_nut", "peanut", "dairy", "soy"} <= set(p["allergens"])


def test_sse_isolation_and_terminal():
    u, _ = basket()
    other = core.create(core.Profile(**profile))
    oid = core.execute(
        u,
        "place_order",
        confirmation_id=core.execute(u, "preview_order")["confirmation_id"],
    )["order_id"]
    assert stream.read_statuses(u) == {oid: "PLACED"}
    c = TestClient(server.app)
    try:
        assert c.get("/api/order-events").status_code == 401
        assert oid not in c.get("/api/order-events", headers=headers(other)).text
        core.execute(u, "cancel_order", order_id=oid)
        res = c.get("/api/order-events", headers=headers(u))
        assert res.headers["content-type"].startswith("text/event-stream")
        assert json.loads(res.text[6:]) == dict(
            states={oid: "CANCELLED"}, terminal=True
        )

    finally:
        c.close()


def test_reply_deltas(monkeypatch):
    monkeypatch.delenv("LLM_KEY", raising=False)
    u, _ = basket()
    isolated(monkeypatch, u)
    c = TestClient(server.app, headers=headers(u))
    try:
        r = c.post("/api/stream", json={"text": "preview"})
        frames = [json.loads(x[6:]) for x in r.text.splitlines() if x]
        parts = [x["delta"] for x in frames if x.get("source") == "controller"]
        assert len(parts) > 1 and "".join(parts) == frames[-1]["final"]["message"]
        assert frames[0]["event"]["tool"] == "preview_order"

    finally:
        c.close()


def test_typed_outputs():
    for result in server.responses.values():
        schema = result.model_json_schema()
        assert "$ref" in schema["properties"]["data"]["anyOf"][0]
        assert "additionalProperties" not in schema["properties"]["data"]


def test_parallel_yes(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    u, _ = basket()
    isolated(monkeypatch, u)
    c = TestClient(server.app, headers=headers(u))
    try:
        assert c.post("/api/chat", json={"text": "preview"}).json()["kind"] == "confirm"

        def say(_):
            return c.post("/api/chat", json={"text": "yes"}).json()["kind"]

        with ThreadPoolExecutor(4) as pool:
            replies = list(pool.map(say, range(4)))
        assert replies.count("placed") <= 1
        assert len(core.execute(u, "orders")["orders"]) == replies.count("placed")
    finally:
        c.close()


def test_expired_stream_never_reads(monkeypatch):
    import asyncio

    async def check():
        def forbidden(*args):
            raise AssertionError("Expired stream read orders")

        monkeypatch.setattr(stream, "read_statuses", forbidden)
        body = stream.order_events("unused", time.time() - 1).body_iterator
        assert [x async for x in body] == []

    asyncio.run(check())
