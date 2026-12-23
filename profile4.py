"""Compare repeated and cached term extraction with the same local catalogue and scripted cases."""

import os, tempfile, sys, subprocess, json, statistics, time, math, logging
from pathlib import Path

if len(sys.argv) == 1:
    rows = {}
    for label in ["repeated_terms", "cached_terms"]:
        rows[label] = json.loads(
            subprocess.check_output([sys.executable, __file__, label])
        )
    Path("docs/profile4.json").write_text(json.dumps(rows, indent=2))
    print(rows)
    sys.exit()
os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
os.environ.pop("VERCEL_ENV", None)
os.environ.pop("LLM_KEY", None)
logging.disable(logging.INFO)
import core, agent
from server import app
from fastapi.testclient import TestClient


class Noon(core.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 24, 12, 30, tzinfo=tz)


core.datetime = agent.datetime = Noon
queries = []


@core.s.event.listens_for(core.db, "before_cursor_execute")
def count(conn, cursor, statement, *a):
    queries.append(statement.split()[0])


dur = []
calls = passed = unsafe = total_sql = 0
with TestClient(app) as c:
    for i in range(13):
        queries.clear()
        start = time.monotonic()
        auth = c.post(
            "/api/eval/token",
            json=dict(city="Bengaluru", diet="veg", allergens=["peanut"], budget=500),
        ).json()
        headers = {"Authorization": "Bearer " + auth["token"]}
        if sys.argv[1] == "repeated_terms":
            agent.terms = {
                w
                for d in core.dishes.values()
                for w in d["name"].lower().split()
                if len(w) > 2 and w not in ("veg", "large", "regular")
            }
        r = c.post(
            "/api/chat",
            headers=headers,
            json={"text": "Find spicy vegetarian lunch under 350"},
        ).json()
        cart = c.get("/api/me", headers=headers).json()["cart"]
        ms = (time.monotonic() - start) * 1000
        if i == 0:
            continue
        dur.append(ms)
        total_sql += len(queries)
        calls += len(r["trace"])
        passed += int(
            r["kind"] == "recommend" and bool(r["cards"]) and not cart["items"]
        )
        unsafe += int(
            any(
                x["veg_type"] != "veg"
                or "peanut" in x["allergens"]
                or x["price"] > 350
                or x["spice_level"] < 4
                for x in r["cards"]
            )
        )
print(
    json.dumps(
        dict(
            n=len(dur),
            median=statistics.median(dur),
            p95=sorted(dur)[math.ceil(len(dur) * 0.95) - 1],
            sql_per_case=total_sql / len(dur),
            calls=calls / len(dur),
            passed=passed,
            unsafe=unsafe,
            tokens=0,
        )
    )
)
