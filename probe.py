"""Run with BASE_URL pointed at an authorized Twiggy deployment."""

import asyncio, os, httpx, sys
from client import connect


async def check():
    base = os.getenv("BASE_URL", "http://127.0.0.1:8000")
    async with httpx.AsyncClient(base_url=base, timeout=30) as http:

        async def fresh(diet="veg", budget=500):
            resp = await http.post(
                "/api/eval/token",
                json=dict(
                    diet=diet,
                    city=os.getenv("DEMO_CITY", "Bengaluru"),
                    budget=budget,
                    allergens=["peanuts"],
                ),
            )
            resp.raise_for_status()
            assert set(resp.json()) == {"token"}
            return "Bearer " + resp.json()["token"]

        assert (await http.post("/mcp")).status_code == 401
        a, b = await fresh(), await fresh()
        assert a != b
        async with connect(a) as first, connect(b) as second:
            listing = (await first.list_tools()).tools
            assert all(
                t.inputSchema["type"] == "object"
                and t.outputSchema
                and "ok" in t.outputSchema["properties"]
                for t in listing
            )
            assert {
                "search_restaurants",
                "get_menu",
                "add_to_cart",
                "view_cart",
                "preview_order",
                "place_order",
                "track_order",
                "cancel_order",
            } <= {t.name for t in listing}

            async def call(name, client=first, ok=True, **kwargs):
                response = await client.call_tool(name, kwargs)
                result = response.structuredContent
                assert result and result["ok"] == ok, name
                return result["data"]

            results = await call("search_restaurants", max_price=250)
            if "--inspect" in sys.argv:
                assert not (await call("view_cart", second))["items"]
                await call("get_menu", restaurant_id="R001")
                await call("preview_order", ok=False)
                await call("add_to_cart", ok=False, dish_id="unknown")
                await call("place_order", ok=False, confirmation_id="not-issued")
                await call("track_order", ok=False)
                await call("cancel_order", ok=False)
                assert not (await call("view_cart"))["items"]
                print(
                    "SDK contract and empty-account checks passed. No successful checkout attempted."
                )
                return
            assert results["matches"]
            assert all(
                d["veg_type"] == "veg"
                and "peanut" not in d["allergens"]
                and d["price"] <= 250
                and "description" not in d
                for d in results["matches"]
            )
            dish = results["matches"][0]
            await call("get_menu", restaurant_id=dish["restaurant_id"])
            await call("add_to_cart", dish_id=dish["id"], quantity=100, ok=False)
            await call("add_to_cart", dish_id=dish["id"])
            assert not (await call("view_cart", second))["items"]
            v = (await call("preview_order"))["confirmation_id"]
            await call("place_order", second, False, confirmation_id=v)
            await call("update_cart", dish_id=dish["id"], quantity=2)
            await call("place_order", ok=False, confirmation_id=v)
            v = (await call("preview_order"))["confirmation_id"]
            oid = (await call("place_order", confirmation_id=v))["order_id"]
            await call("place_order", ok=False, confirmation_id=v)
            await call("track_order", second, False, order_id=oid)
            await call("track_order", order_id=oid)
            assert (await call("cancel_order", order_id=oid))["status"] == "CANCELLED"
            print("SDK public-interface checks passed", base)


if __name__ == "__main__":
    asyncio.run(check())
