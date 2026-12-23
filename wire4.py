"""Minimal independent JSON-RPC client for the published stateless HTTP endpoint."""

import httpx
from live_eval import base
import json
from pathlib import Path

with httpx.Client(base_url=base, timeout=25, trust_env=False) as client:

    def mint():
        r = (
            client.post(
                "/api/eval/token",
                json=dict(
                    city="Chennai", diet="veg", allergens=["peanuts"], budget=500
                ),
            )
            .raise_for_status()
            .json()
        )
        assert set(r) == {"token"}
        return "Bearer " + r["token"]

    a, b = mint(), mint()
    assert a != b
    events = []

    def rpc(method, params, who=a, notification=False):
        body = dict(jsonrpc="2.0", method=method, params=params)
        if not notification:
            body["id"] = len(events) + 1
        r = client.post(
            "/mcp",
            headers={
                "Authorization": who,
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": "2025-06-18",
            },
            json=body,
        )
        events.append([method, params.get("name", ""), r.status_code])
        r.raise_for_status()
        if notification:
            return
        m = r.json()
        assert m["id"] == body["id"] and m["jsonrpc"] == "2.0"
        return m["result"]

    for who in [a, b]:
        handshake = rpc(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="twiggy-wire", version="1"),
            ),
            who,
        )
        assert "tools" in handshake["capabilities"]
        rpc("notifications/initialized", {}, who, True)
    listing = rpc("tools/list", {})["tools"]
    assert {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    } <= {t["name"] for t in listing}
    assert all(
        t["inputSchema"]["type"] == "object" and "ok" in t["outputSchema"]["properties"]
        for t in listing
    )

    def call(name, who=a, ok=True, **args):
        result = rpc("tools/call", dict(name=name, arguments=args), who)[
            "structuredContent"
        ]
        assert result["ok"] == ok
        return result.get("data")

    d = call("search_restaurants", max_price=450)["matches"][0]
    assert d["id"] in [
        x["id"] for x in call("get_menu", restaurant_id=d["restaurant_id"])["matches"]
    ]
    call("add_to_cart", dish_id=d["id"])
    assert not call("view_cart", b)["items"]
    v = call("preview_order")["confirmation_id"]
    call("place_order", b, False, confirmation_id=v)
    oid = call("place_order", confirmation_id=v)["order_id"]
    call("place_order", ok=False, confirmation_id=v)
    assert call("track_order", order_id=oid)["total"] == d["price"]
    assert call("cancel_order", order_id=oid)["status"] == "CANCELLED"
    Path("docs/wire4.json").write_text(
        json.dumps(
            dict(
                protocol=handshake["protocolVersion"], tools=len(listing), events=events
            ),
            indent=2,
        )
    )
    print("Wire client passed")
