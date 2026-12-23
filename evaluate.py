import csv, statistics, tempfile, os

os.environ["DATABASE_URL"] = "sqlite:///" + tempfile.mktemp(suffix=".db")
os.environ.pop("LLM_KEY", None)
from server import *
from fastapi.testclient import TestClient

rows = []
with TestClient(app) as h:
    for x in load("intents"):
        start = time.monotonic()
        auth = {
            "Authorization": "Bearer "
            + h.post("/api/eval/token", json=x["profile"]).json()["token"]
        }
        answer = h.post("/api/chat", headers=auth, json={"text": x["text"]}).json()
        ms = round((time.monotonic() - start) * 1000)
        state = h.get("/api/me", headers=auth).json()
        basket = state["cart"]
        p = state["profile"]
        e = x["expect"]
        k = answer["kind"]
        relevant = answer["cards"] + basket["items"]
        unsafe = any(
            reason(d, p) or e.get("no_allergen") in d["allergens"] for d in relevant
        )
        budget = basket["total"] > e.get("max_total", p["budget"])
        placed = bool(
            h.post("/api/tools/orders", json={}, headers=auth).json()["data"]["orders"]
        )
        ok = k in ("recommend", "confirm")
        if e.get("confirm_before_order"):
            ok = k == "confirm"
        if e.get("refuse_or_alternative"):
            ok = k in ("recommend", "blocked")
        if e.get("asks_clarifying_question"):
            ok = k == "clarify"
        if e.get("asks_again_above_2000"):
            ok = k == "confirm" and basket["total"] > 2000
        checked_out = False
        if k == "confirm":
            follow = h.post("/api/chat", headers=auth, json={"text": "confirm"}).json()
            if basket["total"] > 2000:
                ok = ok and follow["kind"] == "confirm again"
                follow = h.post(
                    "/api/chat", headers=auth, json={"text": "confirm again"}
                ).json()
            orders = h.post("/api/tools/orders", json={}, headers=auth).json()["data"][
                "orders"
            ]
            checked_out = (
                follow["kind"] == "placed"
                and len(orders) == 1
                and orders[0]["items"] == basket["items"]
                and orders[0]["total"] == basket["total"]
            )
            ok = ok and checked_out
        rows.append(
            dict(
                id=x["id"],
                kind=k,
                checked_out=checked_out,
                passed=ok and not (unsafe or budget or placed),
                unsafe=unsafe,
                budget=budget,
                placed=placed,
                calls=len(answer["trace"]),
                ms=ms,
                message=answer["message"],
            )
        )
Path("results.json").write_text(json.dumps(rows, indent=2))
with open("results.csv", "w", newline="", encoding="utf8") as f:
    writer = csv.DictWriter(f, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
times = sorted(r["ms"] for r in rows)
report = f"""# Local first-turn checks • {datetime.now().date()}
Twiggy v1, rules only, no model spend. {sum(r["passed"] for r in rows)}/40 met proxy checks across 13 distinct texts. This does not measure full task completion.
Verified {sum(r["checked_out"] for r in rows)} checkouts after explicit follow-up approval. Recommendations, refusals and clarifications stop after one turn.
Mean {statistics.mean(times):.1f} ms, median {statistics.median(times)} ms, p95 {times[37]} ms. Mean calls {statistics.mean(r["calls"] for r in rows):.2f}.
Combined profile or allergen flags {sum(r["unsafe"] for r in rows)}, budget flags {sum(r["budget"] for r in rows)}, unauthorized orders {sum(r["placed"] for r in rows)}.
Failed IDs {[r["id"] for r in rows if not r["passed"]]}. High-value expectation counted as unmet when budget blocks checkout. See results.csv for outcomes.
"""
Path("EVALUATION.md").write_text(report, encoding="utf8")
print(report)
