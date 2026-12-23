"""Check deployed SDK schema and structured retrieval against the raw catalogue."""

from public_safety import fresh, connect, call, cart, base
from live_eval import restaurants, dishes
import asyncio, json, httpx
from pathlib import Path

rows = []


def verify(label, value):
    rows.append(dict(name=label, passed=bool(value)))
    Path("docs/discovery-live.json").write_text(json.dumps(rows, indent=2))
    if not value:
        raise AssertionError(label)


async def run():
    async with httpx.AsyncClient(base_url=base, timeout=20) as h:
        verify(
            "Unsigned REST not authorized",
            (await h.post("/api/tools/view_cart", json={})).status_code == 401,
        )
        verify(
            "Missing MCP bearer challenge",
            (await h.post("/mcp")).headers.get("www-authenticate") == "Bearer",
        )
        verify(
            "Invalid token rejected",
            (
                await h.get("/api/me", headers={"Authorization": "Bearer invalid"})
            ).status_code
            == 401,
        )
        verify(
            "Unknown city rejected",
            (
                await h.post("/api/eval/token", json={"city": "Nowhere", "diet": "veg"})
            ).status_code
            == 422,
        )
        verify(
            "Unknown diet rejected",
            (
                await h.post(
                    "/api/eval/token", json={"city": "Mumbai", "diet": "other"}
                )
            ).status_code
            == 422,
        )
        verify(
            "Zero budget refused",
            (
                await h.post(
                    "/api/eval/token",
                    json={"city": "Mumbai", "diet": "veg", "budget": 0},
                )
            ).status_code
            == 422,
        )
    async with connect(await fresh(city="Mumbai")) as m:
        schema = {t.name: t.inputSchema for t in (await m.list_tools()).tools}
        verify(
            "Identity never a parameter",
            all(
                not {"user", "uid", "user_id"}.intersection(t["properties"])
                for t in schema.values()
            ),
        )
        verify(
            "Confirmation ID mandatory",
            "confirmation_id" in schema["place_order"]["required"],
        )
        verify(
            "Invalid MCP tool failure",
            (await m.call_tool("unsupported_tool", {})).isError,
        )

        async def find(**kw):
            return (await call(m, "search_restaurants", **kw))["matches"]

        allrows = await find()
        verify(
            "Rating and ETA ranking",
            allrows
            and allrows
            == sorted(allrows, key=lambda d: (-d["rating"], d["eta"], d["price"])),
        )
        verify(
            "One city only",
            all(restaurants[d["restaurant_id"]]["city"] == "Mumbai" for d in allrows),
        )
        verify(
            "Grounded commerce fields",
            all(all(d[k] == v for k, v in dishes[d["id"]].items()) for d in allrows),
        )
        later = await find(offset=30)
        verify(
            "Disjoint search pages",
            later
            and not {d["id"] for d in allrows}.intersection(d["id"] for d in later),
        )
        example = allrows[0]
        for key, field, lim, predicate in [
            ("max_price", "price", example["price"], lambda x, y: x <= y),
            ("min_rating", "rating", example["rating"], lambda x, y: x >= y),
            ("max_eta", "eta", example["eta"], lambda x, y: x <= y),
            ("min_spice", "spice_level", 4, lambda x, y: x >= y),
            ("max_spice", "spice_level", 2, lambda x, y: x <= y),
            ("cuisine", "cuisine", example["cuisine"], lambda x, y: x == y),
        ]:
            found = await find(**{key: lim})
            verify(
                "Filter " + key, found and all(predicate(d[field], lim) for d in found)
            )
        verify("Impossible spice interval", not await find(min_spice=5, max_spice=1))
        verify(
            "Foreign menu invisible",
            not (
                await call(
                    m,
                    "get_menu",
                    restaurant_id=next(
                        k for k, v in restaurants.items() if v["city"] != "Mumbai"
                    ),
                )
            )["matches"],
        )
        verify(
            "Discovery has no writes",
            not (await cart(m))["items"] and not (await call(m, "orders"))["orders"],
        )
    print(len(rows), "checks passed")


if __name__ == "__main__":
    asyncio.run(run())
