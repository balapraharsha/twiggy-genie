import httpx, os, asyncio
from contextlib import asynccontextmanager
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect(auth, app=None):
    # Pin the self-call to the deployment domain. Never forward a bearer to a request-provided URL.
    remote = app is not None and os.getenv("VERCEL_ENV") == "production"
    base = (
        "http://127.0.0.1:8000"
        if app is not None
        else os.getenv("BASE_URL", "http://127.0.0.1:8000")
    )
    if remote:
        base = "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"]
        app = None
    async with httpx.AsyncClient(
        headers={"Authorization": auth},
        transport=httpx.ASGITransport(app=app) if app else None,
        timeout=8,
        trust_env=False,
    ) as http:
        async with streamable_http_client(base + "/mcp", http_client=http) as (
            read,
            write,
            _,
        ):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield session
