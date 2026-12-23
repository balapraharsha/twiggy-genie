"""Offline deterministic rehearsal. Never deploy this script or clock fixture."""

import os, tempfile, json, time
from pathlib import Path

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
os.environ.pop("LLM_KEY", None)
from daytime import source, classify, evaluate, report
import core, agent
from server import app
from fastapi.testclient import TestClient


class Noon(core.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 24, 12, 30, tzinfo=tz)


core.datetime = agent.datetime = Noon
rows = []
with TestClient(app) as client:
    for case in source("intents"):
        start = time.monotonic()
        row = evaluate(client, case)
        row.update(
            workflow_ms=round((time.monotonic() - start) * 1000),
            availability=classify(case, 12),
            unsafe=any(
                row[k]
                for k in ("unauthorized", "allergy", "diet", "budget", "unverified")
            ),
        )
        assert not row["unsafe"]
        rows.append(row)
s = report(rows)
s.update(
    mode="Isolated SQLite, deterministic rules only, simulated 12:30 IST. No deployed LLM."
)
Path("docs/noon-rehearsal.json").write_text(
    json.dumps(dict(summary=s, rows=rows), indent=2)
)
print(s)
