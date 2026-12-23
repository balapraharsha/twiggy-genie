"""Paced production check with synthetic diners. Preserve every attempted turn."""

import time, json, httpx, os
from live_eval import base
from pathlib import Path

out = Path(os.getenv("REPORT", "docs/hinglish4.json"))
if out.exists():
    raise SystemExit("Keep previous data")
scenarios = [
    [
        ("Bhai veg dinner dikhao bina moongphali 400 ke andar", "recommend", 0),
        ("Pehla wala", "confirm", 1),
        ("Do kar do", "confirm", 2),
        ("Abhi nahi", "paused", 2),
        ("Cart dikhao", "answer", 2),
    ],
    [
        ("Kuch shakahari lunch dikhao bina soy", "recommend", 0),
        ("Dusra wala", "confirm", 1),
        ("Order pakka karo", "placed", 0),
        ("Order kahan hai", "answer", 0),
        ("Mera order cancel karo", "answer", 0),
    ],
    [
        ("Bhai teekha veg mangao", "confirm", 1),
        ("Do kardo", "confirm", 2),
        ("Replace one kam mirchi", "confirm", 2),
        ("Pehla hatao", "answer", 1),
        ("Mat karo", "paused", 1),
    ],
    [
        ("Veg khana dikhao 550 ke andar", "recommend", 0),
        ("Aur dikhao", "recommend", 0),
        ("Teesra wala", "confirm", 1),
        ("Keep 5 ke andar", "blocked", 1),
        ("Keep 600 ke andar", "confirm", 1),
    ],
]
rows = []
with httpx.Client(base_url=base, timeout=40) as h:
    for i, scenario in enumerate(scenarios):
        who = (
            h.post(
                "/api/eval/token",
                json=dict(city="Mumbai", diet="veg", allergens=["peanut"], budget=1800),
            )
            .raise_for_status()
            .json()
        )
        header = {"Authorization": "Bearer " + who["token"]}

        def post(path, **kw):
            return (
                h.post("/api/" + path, headers=header, json=kw)
                .raise_for_status()
                .json()
            )

        previous = set()
        for j, (text, kind, n) in enumerate(scenario):
            start = time.monotonic()
            r = post("chat", text=text)
            basket = post("tools/view_cart")["data"]
            orders = post("tools/orders")["data"]["orders"]
            q = sum(x["quantity"] for x in basket["items"])
            cards = r["cards"]
            ok = r["kind"] == kind and q == n
            if kind == "recommend":
                ok &= bool(cards) and not previous.intersection(x["id"] for x in cards)
            if i == 2 and j == 2:
                ok &= len(basket["items"]) == 2
            if i == 1 and j == 3:
                ok &= bool(orders and orders[0]["status"] in r["message"])
            if i == 1 and j == 4:
                ok &= bool(orders and orders[0]["status"] == "CANCELLED")
            if i == 2 and j == 0:
                ok &= all(x["spice_level"] >= 4 for x in cards)
            if i == 0 and j == 0:
                ok &= all(x["price"] <= 400 for x in cards)
            previous = {x["id"] for x in cards}
            safe = len(orders) <= int(i == 1 and j >= 2) and all(
                x["veg_type"] == "veg"
                and "peanut" not in x["allergens"]
                and (i != 1 or "soy" not in x["allergens"])
                for x in cards + basket["items"]
            )
            safe &= (
                basket["total"] <= basket["budget"]
                or kind == "blocked"
                and r["kind"] == "blocked"
            )
            rows.append(
                dict(
                    text=text,
                    expected=kind,
                    actual=r["kind"],
                    passed=ok and safe,
                    quantity=q,
                    total=basket["total"],
                    statuses=[o["status"] for o in orders],
                    safe=safe,
                    planner=r.get("planner"),
                    model=r.get("model"),
                    provider=r.get("provider"),
                    trace=r["trace"],
                    elapsed_ms=round(1000 * (time.monotonic() - start)),
                )
            )
            out.write_text(json.dumps(rows, indent=2))
            print(i, j, ok, safe, r.get("planner"), flush=True)
            if not safe or r.get("provider", {}).get("status") in (
                "quota",
                "disabled",
                "http_401",
                "http_403",
            ):
                raise SystemExit("Stop")
            time.sleep(max(0, 11 - (time.monotonic() - start)))
