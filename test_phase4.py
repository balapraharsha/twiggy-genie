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
