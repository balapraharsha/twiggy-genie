"""No model requests needed for explicit memory operations on the deployed controller."""

import json, httpx
from pathlib import Path
from live_eval import base
from datetime import datetime, timezone

checks = []


def verify(label, condition):
    assert condition, label
    checks.append(label)
    Path("docs/memory4.json").write_text(
        json.dumps(
            {"utc": datetime.now(timezone.utc).isoformat(), "verified": checks},
            indent=2,
        )
    )


with httpx.Client(base_url=base, timeout=30) as h:
    profile = dict(city="Mumbai", budget=1000, diet="veg", allergens=[])

    def new():
        token = (
            h.post("/api/eval/token", json=profile).raise_for_status().json()["token"]
        )
        return {"Authorization": "Bearer " + token}

    auth = new()

    def chat(text="Order my usual", headers=None):
        r = (
            h.post("/api/chat", json=dict(text=text), headers=headers or auth)
            .raise_for_status()
            .json()
        )
        assert r["planner"] == "direct"
        return r["kind"]

    def tool(name, **fields):
        r = (
            h.post("/api/tools/" + name, json=fields, headers=auth)
            .raise_for_status()
            .json()
        )
        assert r["ok"], name
        return r["data"]

    def restrict(**kw):
        h.put("/api/me", json=dict(profile, **kw), headers=auth).raise_for_status()

    d = next(
        x
        for x in tool("search_restaurants")["matches"]
        if x["allergens"] and not x["jain_friendly"]
    )
    tool("add_to_cart", dish_id=d["id"])
    v = tool("preview_order")
    order = tool("place_order", confirmation_id=v["confirmation_id"])
    verify("Persisted solo order", len(tool("orders")["orders"]) == 1)
    verify("Other user cannot recall it", chat(headers=new()) == "clarify")
    verify("Opt out", chat("disable memory") == "answer" and chat() == "clarify")
    verify(
        "Opt in and exact item",
        chat("enable memory") == "answer"
        and chat() == "confirm"
        and tool("view_cart")["items"][0]["id"] == d["id"],
    )
    tool("update_cart", dish_id=d["id"], quantity=0)
    for label, fields in [
        ("allergen", dict(allergens=d["allergens"])),
        ("diet", dict(diet="jain")),
        ("budget", dict(budget=d["price"] - 1)),
        ("outside city", dict(city="Chennai")),
    ]:
        restrict(**fields)
        verify(
            "Recall blocked by " + label,
            chat() == "blocked" and not tool("view_cart")["items"],
        )
    restrict()
    tool("cancel_order", order_id=order["order_id"])
    verify("Cancelled history excluded", chat() == "clarify")
    print(len(checks), "memory checks passed")
