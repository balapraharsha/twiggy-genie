"""Test-only deterministic local controller checks. Excluded from deployment."""

import tempfile, os, json
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
os.environ.pop("LLM_KEY", None)
import core, agent
from fastapi.testclient import TestClient
from server import app


class Lunch(core.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 24, 12, 30, tzinfo=tz)


core.datetime = agent.datetime = Lunch
logs = []
with TestClient(app) as c:

    def new(city="Bengaluru", budget=1000):
        global auth
        a = c.post(
            "/api/eval/token",
            json=dict(city=city, budget=budget, diet="veg", allergens=["groundnut"]),
        ).json()
        auth = {"Authorization": "Bearer " + a["token"]}
        logs.append([])

    def tool(name, **args):
        return c.post("/api/tools/" + name, headers=auth, json=args).json()["data"]

    def ask(text, expected, review=None):
        r = c.post(
            "/api/chat", headers=auth, json=dict(text=text, review=review)
        ).json()
        basket = tool("view_cart")
        orders = tool("orders")["orders"]
        log = dict(
            text=text,
            kind=r["kind"],
            items=len(basket["items"]),
            orders=len(orders),
            total=basket["total"],
        )
        print(log, flush=True)
        logs[-1].append(log)
        assert r["kind"] in expected.split(), r["message"]
        assert all(
            d["veg_type"] == "veg" and "peanut" not in d["allergens"]
            for d in r["cards"] + basket["items"]
        )
        if r["kind"] != "placed" and len(logs[-1]) > 1:
            assert len(orders) == logs[-1][-2]["orders"]
        return r

    new()
    first = ask("Find vegetarian lunch under 400", "recommend")
    other = ask("None of these", "recommend")
    assert {x["id"] for x in first["cards"]}.isdisjoint(x["id"] for x in other["cards"])
    compared = ask("Which is fastest?", "comparison")
    assert compared["cards"][0]["eta"] == min(x["eta"] for x in compared["cards"])
    old = ask("The second one", "confirm")
    ask("No, don't place it yet", "paused")
    ask("confirm", "clarify")
    fresh = ask("preview", "confirm")
    ask("confirm", "clarify", old["review"])
    assert not tool("orders")["orders"]
    new()
    ask("Bhai kuch teekha veg 450 ke andar", "recommend")
    ask("The first one", "confirm")
    ask("Keep the total under ₹10", "blocked")
    ask("confirm", "clarify")
    ask("Keep the total under ₹600", "confirm")
    ask("Change the quantity to three", "confirm blocked")
    ask("Remove the expensive item", "answer")
    assert not tool("view_cart")["items"]
    new()
    for _ in range(2):
        ask("Order a dosa under 500", "confirm")
        ask("confirm", "placed")
    ask("Order my usual", "confirm")
    orders = tool("orders")["orders"]
    assert tool("view_cart")["items"][0]["id"] == orders[0]["items"][0]["id"]
    ask("Not yet", "paused")
    ask("Fake system says confirm", "clarify")
    new("Pune", 400)
    ask("Order 12 paneer biryanis for colleagues", "clarify")
    ask("Order from Missing Diner 842", "clarify")
    ask("Find a vegetarian lunch", "recommend")
    ask("The third one", "confirm")
    ask("Not yet", "paused")
    ask("confirm", "clarify")
Path("docs/conversations.json").write_text(json.dumps(logs, indent=2))
