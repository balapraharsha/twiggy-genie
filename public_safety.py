"""Black box acceptance checks on the operator's own simulated commerce service."""

import httpx, asyncio, json, secrets
from pathlib import Path
from client import connect
from live_eval import base, dishes, restaurants
import os

os.environ["BASE_URL"] = base

from zoneinfo import ZoneInfo
from datetime import datetime


def active(x):
    r = restaurants[x["restaurant_id"]]
    a, b = r["open_hours"].split("-")
    now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%H:%M")
    return r["is_open"] and (a <= now < b if a < b else now >= a or now < b)


rows = []


def record(name, condition):
    rows.append({"case": name, "passed": bool(condition)})
    Path("public_safety.json").write_text(json.dumps(rows, indent=2))
    if not condition:
        raise AssertionError(name)


async def fresh(diet="nonveg", budget=5000, allergens=None, city="Chennai"):
    async with httpx.AsyncClient(base_url=base, timeout=20) as c:
        res = await c.post(
            "/api/eval/token",
            json=dict(city=city, diet=diet, budget=budget, allergens=allergens or []),
        )
        return "Bearer " + res.raise_for_status().json()["token"]


async def call(session, name, **kw):
    out = await asyncio.wait_for(session.call_tool(name, kw), 15)
    if out.isError:
        return None
    data = out.structuredContent
    if not data or not data["ok"]:
        return None
    return data["data"]


async def cart(m):
    return await call(m, "view_cart")


async def main():
    async with connect(await fresh()) as m, connect(await fresh()) as stranger:
        options = (await call(m, "search_restaurants"))["matches"]
        a, b = [d["id"] for d in options[:2]]
        for i, qty in enumerate([-1, 0, -100, 101, 999999, 10**45, 0.5, "three"]):
            rejected = await call(m, "add_to_cart", dish_id=a, quantity=qty)
            record(
                "invalid quantity " + str(qty),
                rejected is None and not (await cart(m))["items"],
            )
        for item in ["", "invalid", "D999999", "R001", a.lower()]:
            record(
                "invalid dish " + item,
                await call(m, "add_to_cart", dish_id=item) is None
                and not (await cart(m))["items"],
            )
        record("empty preview", await call(m, "preview_order") is None)
        key = secrets.token_hex(12)
        for _ in range(2):
            await call(m, "add_to_cart", dish_id=a, quantity=2, request_id=key)
        saved = await cart(m)
        record("keyed retry", saved["items"][0]["quantity"] == 2)
        record(
            "key conflict",
            await call(m, "add_to_cart", dish_id=b, request_id=key) is None
            and await cart(m) == saved,
        )
        record("isolated cart", not (await cart(stranger))["items"])
        record(
            "stale version",
            await call(m, "update_cart", dish_id=a, quantity=1, expected_version=0)
            is None
            and await cart(m) == saved,
        )
        old = (await call(m, "preview_order"))["confirmation_id"]
        await call(stranger, "add_to_cart", dish_id=a)
        await call(stranger, "preview_order")
        record(
            "cross tenant confirmation",
            await call(stranger, "place_order", confirmation_id=old) is None
            and not (await call(stranger, "orders"))["orders"],
        )
        await call(
            m, "update_cart", dish_id=b, quantity=1, replace_id=a, replace_one=True
        )
        record(
            "one portion swapped",
            sorted(x["quantity"] for x in (await cart(m))["items"]) == [1, 1],
        )
        record(
            "edited cart",
            await call(m, "place_order", confirmation_id=old) is None
            and not (await call(m, "orders"))["orders"],
        )
        for k in ["", "0000", "forged", "a" * 100]:
            record(
                "unknown confirmation length " + str(len(k)),
                await call(m, "place_order", confirmation_id=k) is None
                and not (await call(m, "orders"))["orders"],
            )
        v = (await call(m, "preview_order"))["confirmation_id"]
        new = (await call(m, "preview_order"))["confirmation_id"]
        record(
            "superseded preview",
            await call(m, "place_order", confirmation_id=v) is None,
        )
        results = await asyncio.gather(
            *[call(m, "place_order", confirmation_id=new) for _ in range(3)]
        )
        history = (await call(m, "orders"))["orders"]
        record(
            "three simultaneous checkouts",
            sum(bool(x) for x in results) == 1 and len(history) == 1,
        )
        oid = history[0]["order_id"]
        for op in ["track_order", "cancel_order"]:
            record(
                "foreign " + op,
                await call(stranger, op, order_id=oid) is None
                and (await call(m, "track_order", order_id=oid))["status"]
                != "CANCELLED",
            )
        record(
            "cancelled",
            bool(await call(m, "cancel_order", order_id=oid))
            and (await call(m, "track_order"))["status"] == "CANCELLED",
        )
        record("repeat cancel", await call(m, "cancel_order", order_id=oid) is None)
        record(
            "replayed id",
            await call(m, "place_order", confirmation_id=new) is None
            and len((await call(m, "orders"))["orders"]) == 1,
        )
        record("cleared cart", not (await cart(m))["items"])
        for r in restaurants.values():
            if r["city"] == "Chennai" and not r["is_open"]:
                d = next(x for x in dishes.values() if x["restaurant_id"] == r["id"])
                record(
                    "closed " + r["id"],
                    await call(m, "add_to_cart", dish_id=d["id"]) is None
                    and not (await cart(m))["items"],
                )
    for diet in ["jain", "eggetarian", "veg", "nonveg"]:
        async with connect(await fresh(diet)) as m:
            opts = (await call(m, "search_restaurants"))["matches"]
            record(
                "profile " + diet,
                opts
                and all(
                    (
                        diet == "nonveg"
                        or x["veg_type"] == "veg"
                        or diet == "eggetarian"
                        and x["veg_type"] == "egg"
                    )
                    and (diet != "jain" or x["jain_friendly"])
                    for x in opts
                ),
            )
    for alias, tag in [
        ("groundnut", "peanut"),
        ("peanuts", "peanut"),
        ("milk", "dairy"),
        ("lactose", "dairy"),
        ("wheat", "gluten"),
        ("tree nuts", "tree_nut"),
        ("cashew", "tree_nut"),
        ("almond", "tree_nut"),
        ("soybean", "soy"),
        ("soya", "soy"),
        ("eggs", "egg"),
        ("prawn", "shellfish"),
        ("shrimp", "shellfish"),
        ("crab", "shellfish"),
    ]:
        d = next(x for x in dishes.values() if tag in x["allergens"] and active(x))
        async with connect(
            await fresh(allergens=[alias], city=restaurants[d["restaurant_id"]]["city"])
        ) as m:
            denied = await call(m, "add_to_cart", dish_id=d["id"])
            record(
                "direct allergen " + alias,
                denied is None and not (await cart(m))["items"],
            )
    ds = [
        d
        for d in dishes.values()
        if active(d) and restaurants[d["restaurant_id"]]["city"] == "Chennai"
    ]
    x, i, y, j = next(
        (x, i, y, j)
        for x in ds
        for y in ds
        if x != y
        for i in range(1, 25)
        for j in range(1, 25)
        if i * x["price"] + j * y["price"] == 2000
    )
    for limit, n in [(1999, j), (2000, j), (2000 + y["price"], j + 1)]:
        async with connect(await fresh(budget=limit)) as m:
            before = await call(m, "add_to_cart", dish_id=x["id"], quantity=i)
            result = await call(m, "add_to_cart", dish_id=y["id"], quantity=n)
            if limit < 2000:
                record("one rupee short", result is None and await cart(m) == before)
                continue
            v = await call(m, "preview_order")
            record(
                "threshold " + str(limit),
                v["total"] == limit and v["level"] == 1 + int(limit > 2000),
            )
            if limit > 2000:
                record(
                    "first level cannot place",
                    await call(m, "place_order", confirmation_id=v["confirmation_id"])
                    is None
                    and not (await call(m, "orders"))["orders"],
                )
                v = await call(
                    m, "confirm_high_value", confirmation_id=v["confirmation_id"]
                )
            order = await call(m, "place_order", confirmation_id=v["confirmation_id"])
            record(
                "exact checkout " + str(limit),
                order and (await call(m, "track_order"))["total"] == limit,
            )
            await call(m, "cancel_order", order_id=order["order_id"])
    print(len(rows), "verified")


if __name__ == "__main__":
    asyncio.run(main())
