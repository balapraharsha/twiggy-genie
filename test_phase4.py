import test_app, core, agent
from test_app import dinner
from fastapi.testclient import TestClient
from server import app, token
import pytest


@pytest.fixture
def chat(dinner, monkeypatch):
    monkeypatch.delenv("LLM_KEY", raising=False)
    u = core.create(core.Profile(city="Bengaluru", diet="nonveg", budget=2000))
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    @asynccontextmanager
    async def local(*args):
        async def call(name, fields):
            return SimpleNamespace(
                structuredContent=test_app.run(u, name, fields).model_dump()
            )

        yield SimpleNamespace(call_tool=call)

    monkeypatch.setattr(agent, "connect", local)
    c = TestClient(app, headers={"Authorization": "Bearer " + token(u)["token"]})
    try:

        def send(text):
            r = c.post("/api/chat", json={"text": text}).json()
            with core.locked(u) as (_, st):
                return r, core.policy(st)

        yield send
    finally:
        c.close()


def test_strictest(chat):
    chat("Jain lunch")
    assert chat("vegetarian dinner")[1]["diet"] == "jain"


def test_list(chat):
    assert {"peanut", "dairy", "soy"} <= set(
        chat("veg lunch without peanuts, milk and soy")[1]["allergens"]
    )


def test_ambiguous_quantity(chat):
    assert len(chat("veg lunch")[0]["cards"]) > 1
    assert chat("change the quantity to two")[0]["kind"] == "clarify"


def test_conflicting_limits(chat):
    assert chat("Order dosa under 500 but budget 250")[0]["kind"] == "clarify"


def test_provider_timeout_never_retries_add(chat, monkeypatch):
    async def timeout(*args):
        raise TimeoutError()

    monkeypatch.setattr(agent, "hint", timeout)
    r, _ = chat("order dosa")
    assert r["planner"] == "fallback" and r["provider"]["status"] == "timeout"
    assert [x["tool"] for x in r["trace"]].count("add_to_cart") == 1
    assert r["kind"] == "confirm", r["trace"]
    assert "1 ×" in r["message"]


def test_stale_add(dinner):
    u, d = test_app.basket()
    v = core.execute(u, "view_cart")["version"]
    core.execute(u, "update_cart", dish_id=d["id"], quantity=2)
    with pytest.raises(ValueError, match="Cart changed"):
        core.execute(u, "add_to_cart", dish_id=d["id"], quantity=1, expected_version=v)
    assert core.execute(u, "view_cart")["items"][0]["quantity"] == 2


def test_superseded_turn(chat, monkeypatch):
    import threading, concurrent.futures

    entered = threading.Event()
    done = threading.Event()

    async def delayed(text, *args):
        if text == "order dosa":
            entered.set()
            assert done.wait(5)

    monkeypatch.setattr(agent, "hint", delayed)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        first = pool.submit(chat, "order dosa")
        assert entered.wait(5)
        try:
            assert chat("stop")[0]["kind"] == "paused"
        finally:
            done.set()
        assert first.result()[0]["kind"] == "error"
    assert "₹0" in chat("view cart")[0]["message"]


def test_explicit_commands_do_not_require_provider(chat, monkeypatch):
    async def unavailable(*a):
        raise AssertionError("Direct commands must work without the provider")

    monkeypatch.setattr(agent, "hint", unavailable)
    for text, tool in [
        ("mera order cancel karo", "cancel_order"),
        ("pehla hatao", None),
        ("cart dikhao", "view_cart"),
        ("order kahan hai", "track_order"),
    ]:
        r, _ = chat(text)
        assert r["planner"] == "direct"
        if tool:
            assert r["trace"][0]["tool"] == tool


def test_closure_after_review(dinner, monkeypatch):
    u, d = test_app.basket()
    review = core.execute(u, "preview_order")
    monkeypatch.setitem(core.restaurants[d["restaurant_id"]], "is_open", False)
    with pytest.raises(ValueError, match="closed"):
        core.execute(u, "place_order", confirmation_id=review["confirmation_id"])
    assert not core.execute(u, "orders")["orders"]


def test_lost_ack_after_add(dinner, monkeypatch):
    from contextlib import asynccontextmanager
    import asyncio
    from types import SimpleNamespace

    u = core.create(core.Profile(city="Bengaluru", diet="veg", budget=1000))
    calls = []

    @asynccontextmanager
    async def fault(*a):
        async def call(name, fields):
            calls.append(name)
            result = test_app.run(u, name, fields)
            if name == "add_to_cart":
                raise TimeoutError()
            return SimpleNamespace(structuredContent=result.model_dump())

        yield SimpleNamespace(call_tool=call)

    monkeypatch.setattr(agent, "connect", fault)
    monkeypatch.delenv("LLM_KEY", raising=False)
    r = asyncio.run(agent.converse(app, u, "", "order dosa"))
    assert r["kind"] == "error" and calls.count("add_to_cart") == 1
    assert core.execute(u, "view_cart")["items"][0]["quantity"] == 1
    assert not core.execute(u, "orders")["orders"]


def test_stream_disconnect_cancels_worker(monkeypatch):
    import stream, asyncio

    async def exercise():
        stopped = asyncio.Event()

        async def slow(a, u, auth, text, q, review):
            try:
                await q.put({"event": {"tool": "view_cart"}})
                await asyncio.Event().wait()
            finally:
                stopped.set()

        monkeypatch.setattr(stream, "converse", slow)
        body = stream.stream(app, "fake", "", "test").body_iterator
        assert "view_cart" in await anext(body)
        await body.aclose()
        assert stopped.is_set()

    asyncio.run(exercise())


def test_hinglish_cannot_exceed_budget(chat):
    r, _ = chat("order dosa")
    total = r["trace"][-1]["response"]["total"]
    chat(f"keep under {total}")
    assert chat("do kar do")[0]["kind"] == "blocked"
    assert chat("abhi nahi")[0]["kind"] == "paused"
    assert chat("cart dikhao")[0]["trace"][0]["response"]["total"] == total


@pytest.mark.parametrize("variant", ["stale", "offline", "missing", "invalid"])
def test_weather_unusable_omitted(monkeypatch, variant):
    import asyncio

    monkeypatch.setattr(agent, "_weather", {})

    async def get(*args, **kwargs):
        if variant == "offline":
            raise agent.httpx.ConnectTimeout("offline fixture")
        current = {
            "temperature_2m": 22.0,
            "precipitation": 0.0,
            "time": core.datetime.now(core.ZoneInfo("UTC")).isoformat(),
        }
        if variant == "missing":
            del current["time"]
        if variant == "stale":
            current["time"] = "2000-01-01T09:00"
        if variant == "invalid":
            current["temperature_2m"] = 150
        return agent.httpx.Response(
            200,
            request=agent.httpx.Request("GET", "https://example.org"),
            json={"current": current},
        )

    monkeypatch.setattr(agent.httpx.AsyncClient, "get", get)
    assert asyncio.run(agent.weather("Mumbai")) is None
    assert not agent._weather


def test_missing_favorite_not_added(dinner, monkeypatch):
    import asyncio
    from contextlib import asynccontextmanager
    from types import SimpleNamespace

    u, d = test_app.basket()
    v = core.execute(u, "preview_order")
    core.execute(u, "place_order", confirmation_id=v["confirmation_id"])
    monkeypatch.delitem(core.dishes, d["id"])

    @asynccontextmanager
    async def local(*args):
        async def call(name, fields):
            return SimpleNamespace(
                structuredContent=test_app.run(u, name, fields).model_dump()
            )

        yield SimpleNamespace(call_tool=call)

    monkeypatch.setattr(agent, "connect", local)
    r = asyncio.run(agent.converse(app, u, "", "Order my usual"))
    assert r["kind"] == "blocked"
    assert not core.execute(u, "view_cart")["items"]


def test_rate_window_does_not_block_another_user(monkeypatch):
    import server
    from collections import Counter

    monkeypatch.setattr(server, "limits", Counter())
    from types import SimpleNamespace

    fixed = server.time.time()
    monkeypatch.setattr(server, "time", SimpleNamespace(time=lambda: fixed))
    a, b = [
        token(core.create(core.Profile(**test_app.profile)))["token"] for _ in range(2)
    ]
    c = TestClient(app)

    def invalid(t):
        return c.post(
            "/api/chat", headers={"Authorization": "Bearer " + t}, json={"text": ""}
        ).status_code

    assert [invalid(a) for _ in range(40)] == [422] * 40
    assert invalid(a) == 429
    assert invalid(b) == 422
