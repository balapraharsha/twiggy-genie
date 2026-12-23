"""Production, 3 synthetic diners. Keep credentials and order IDs in memory."""

from live_eval import base
import uuid, httpx, time, json
from pathlib import Path
from playwright.sync_api import sync_playwright

events = []


def record(name):
    events.append(
        dict(event=name, utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    )
    Path("docs/lifecycle4.json").write_text(json.dumps(events, indent=2))
    print(name, flush=True)


with httpx.Client(base_url=base, timeout=25) as h:
    credentials = dict(
        email=uuid.uuid4().hex + "@example.org", password=uuid.uuid4().hex
    )

    def post(who, path, **data):
        return (
            h.post(
                "/api/" + path,
                headers={"Authorization": "Bearer " + who} if who else {},
                json=data,
            )
            .raise_for_status()
            .json()
        )

    def tool(who, name, **kw):
        result = post(who, "tools/" + name, **kw)
        assert result["ok"], name
        return result["data"]

    profile = dict(city="Chennai", budget=1900, diet="veg", allergens=["peanut"])
    host = post(None, "signup", profile=profile, **credentials)["token"]
    key = post(host, "group", action="create")["invite"]
    total = 0
    guests = []
    for allergy in ["dairy", "soy"]:
        guest = post(
            None, "eval/token", **dict(profile, allergens=["peanut", allergy])
        )["token"]
        guests.append(guest)
        d = tool(guest, "search_restaurants", max_price=400)["matches"][0]
        assert allergy not in d["allergens"] and d["veg_type"] == "veg"
        total += d["price"]
        tool(guest, "add_to_cart", dish_id=d["id"])
        post(guest, "group", action="join", invite=key)
    v = post(host, "group", action="review", invite=key)
    assert v["total"] == total and len(v["items"]) == 2
    record("Two guests shared compatible carts with exact host total")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        p = browser.new_page()
        p.goto(base)
        p.get_by_text("Sign in", exact=True).first.click()
        for k, val in credentials.items():
            p.fill("#" + k, val)
        p.click("#authForm button.hot")
        p.wait_for_selector("#workspace")
        record("Host login")
        order = post(
            host, "group", action="approve", invite=key, confirmation=v["confirmation"]
        )
        assert order["total"] == total
        assert all(not tool(g, "view_cart")["items"] for g in guests)
        p.reload()
        for stage in (
            "PLACED",
            "ACCEPTED",
            "PREPARING",
            "OUT_FOR_DELIVERY",
            "DELIVERED",
        ):
            p.locator("#chatStatus").filter(has_text=stage.replace("_", " ")).wait_for(
                timeout=700000
            )
            actual = tool(host, "track_order", order_id=order["order_id"])
            assert actual["status"] == stage
            record(stage)
            if stage == "PREPARING":
                assert not post(host, "tools/cancel_order", order_id=order["order_id"])[
                    "ok"
                ]
                record("Late cancellation rejected")
                p.reload()
        browser.close()
