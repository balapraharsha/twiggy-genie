import asyncio, os, tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
from server import *
from client import connect
from fastapi.testclient import TestClient
from concurrent.futures import ThreadPoolExecutor

profile = dict(city="Bengaluru", diet="veg", budget=10000, allergens=["peanuts"])


def test_protocol():
    async def check():
        async with app.router.lifespan_context(app):
            async with connect(
                "Bearer " + token(create(Profile(**profile)))["token"], app
            ) as m:
                assert len((await m.list_tools()).tools) == 11

                async def call(name, **args):
                    out = await m.call_tool(name, args)
                    assert out.structuredContent and out.structuredContent["ok"], (
                        out.content
                    )
                    return out.structuredContent["data"]

                d = (await call("search_restaurants"))["matches"][0]
                await call("get_menu", restaurant_id=d["restaurant_id"])
                await call("add_to_cart", dish_id=d["id"])
                await call("view_cart")
                v = await call("preview_order")
                await call("place_order", confirmation_id=v["confirmation_id"])
                await call("track_order")
                await call("cancel_order")

    asyncio.run(check())


def test_auth():
    h = TestClient(app)
    if h:
        assert h.post("/mcp").status_code == 401
        data = dict(email="qa@example.org", password="test-password-234")
        assert h.post("/api/signup", json=dict(**data, profile=profile)).is_success
        assert h.post("/api/login", json=data).is_success
        assert (
            h.post("/api/eval/token", json=profile).json()
            != h.post("/api/eval/token", json=profile).json()
        )
        assert h.get("/ready").is_success
