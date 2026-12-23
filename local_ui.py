"""Disposable UI rehearsal. This file is excluded from the production allowlist."""

import os, tempfile, uvicorn

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
os.environ.pop("VERCEL_ENV", None)
os.environ.pop("LLM_KEY", None)
import agent, core
from server import app


class Fixture(core.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 24, 12, 30, tzinfo=tz)


core.datetime = agent.datetime = Fixture
uvicorn.run(app, host="127.0.0.1", port=8165, log_level="warning")
