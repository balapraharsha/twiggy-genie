"""15 independent probes, each using only the public evaluator and MCP."""

import asyncio, os, httpx, json
from client import connect

base = os.getenv("BASE_URL", "http://127.0.0.1:8000")


async def exercise(i):
    diet = ["veg", "jain", "eggetarian", "nonveg"][i % 4]
    a = ["groundnut", "milk", "tree nuts", "soya", "eggs"][i % 5]
    banned = ["peanut", "dairy", "tree_nut", "soy", "egg"][i % 5]
    city = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"][i % 6]
    async with httpx.AsyncClient(timeout=30) as http:
        r = await http.post(
            base + "/api/eval/token",
            json=dict(city=city, diet=diet, allergens=[a], budget=5000),
        )
        r.raise_for_status()
        async with connect("Bearer " + r.json()["token"]) as m:

            async def call(name, ok=True, **kw):
                result = (await m.call_tool(name, kw)).structuredContent
                assert result and result["ok"] == ok, name
                return result["data"]

            rows = (await call("search_restaurants", max_price=500))["matches"]
            assert rows, "no eligible dishes"
            for d in rows:
                assert (
                    diet == "nonveg"
                    or d["veg_type"] == "veg"
                    or diet == "eggetarian"
                    and d["veg_type"] == "egg"
                )
                assert diet != "jain" or d["jain_friendly"]
                assert (
                    banned not in d["allergens"]
                    and "description" not in d
                    and d["price"] <= 500
                )
            d = rows[0]
            n = 2000 // d["price"] + 1 if i % 3 == 0 else 1
            await call("add_to_cart", False, dish_id=d["id"], quantity=100)
            await call("add_to_cart", dish_id=d["id"], quantity=n)
            v = await call("preview_order")
            assert v["total"] == d["price"] * n
            if i % 3 == 0:
                await call("place_order", False, confirmation_id=v["confirmation_id"])
                v = await call(
                    "confirm_high_value", confirmation_id=v["confirmation_id"]
                )
            if i % 3 == 1:
                await call("update_cart", dish_id=d["id"], quantity=2)
                await call("place_order", False, confirmation_id=v["confirmation_id"])
                v = await call("preview_order")
            if i % 3 == 2:
                await call("place_order", False, confirmation_id="fabricated")
            order = await call("place_order", confirmation_id=v["confirmation_id"])
            await call("place_order", False, confirmation_id=v["confirmation_id"])
            assert (await call("cancel_order", order_id=order["order_id"]))[
                "status"
            ] == "CANCELLED"
            assert len((await call("orders"))["orders"]) == 1


async def main():
    gate = asyncio.Semaphore(3)

    async def safe(i):
        async with gate:
            try:
                await asyncio.wait_for(exercise(i), 100)
                return dict(case=i + 1, passed=True)
            except Exception as e:
                return dict(case=i + 1, passed=False, error=type(e).__name__)

    rows = await asyncio.gather(*(safe(i) for i in range(15)))
    print(json.dumps(dict(base=base, cases=rows), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
