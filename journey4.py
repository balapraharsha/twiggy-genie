"""Production Chrome acceptance test. No audio capture or bearer logging."""

import uuid, json, time
from pathlib import Path
from live_eval import base
from playwright.sync_api import sync_playwright
from public_safety import active
from datetime import datetime
from zoneinfo import ZoneInfo

records = []


def verify(name, ok):
    records.append(dict(check=name, ok=bool(ok)))
    Path("docs/journey4.json").write_text(json.dumps(records, indent=2))
    assert ok, name


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    p = b.new_page(viewport={"width": 390, "height": 844})
    p.set_default_timeout(35000)
    p.goto(base)
    p.locator("#landing .hot").click()
    for k, v in dict(
        person="Tester",
        email=uuid.uuid4().hex + "@example.org",
        password=uuid.uuid4().hex,
        budget="1500",
        address="Centre",
    ).items():
        p.fill("#" + k, v)
    p.select_option("#city", "Chennai")
    p.select_option("#diet", "veg")
    p.click("#authForm button.hot")
    p.wait_for_selector("#workspace")

    def say(text):
        p.fill("#promptBox", text)
        with p.expect_response("**/api/stream") as res:
            p.click("#compose button.hot")
        p.wait_for_function("!document.querySelector('#compose .hot').disabled")
        r = next(
            json.loads(line[6:])["final"]
            for line in res.value.text().splitlines()
            if line.startswith("data: ") and '"final"' in line
        )
        if r.get("provider", {}).get("status") in (
            "quota",
            "disabled",
            "http_401",
            "http_403",
        ):
            raise SystemExit("Stop provider")
        return r

    local = datetime.now(ZoneInfo("Asia/Kolkata"))
    r = say("Find vegetarian dinner")
    verify(
        "Genuine model and HTTPS search",
        r["planner"] == "model" and r["trace"][0]["transport"] == "https",
    )
    verify(
        "Available vegetarian dishes",
        r["cards"] and all(active(d) and d["veg_type"] == "veg" for d in r["cards"]),
    )
    print(local.isoformat(), [d["name"] for d in r["cards"]], flush=True)
    verify(
        "Dish constraints visible", "Open at search" in p.locator("#feed").inner_text()
    )
    verify(
        "Mobile width", p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    )
    choice = next((i for i, d in enumerate(r["cards"]) if d["allergens"]), 0)
    d = r["cards"][choice]
    p.locator("#feed article button").nth(choice).click()
    p.wait_for_selector("#cart .row", state="attached")
    verify("Change quantity", say("Make it two")["kind"] == "confirm")
    p.get_by_role("button", name="Not yet", exact=True).click()
    p.wait_for_function("!document.querySelector('#compose .hot').disabled")
    verify(
        "Budget reduction blocks review", say("Keep it under 5")["kind"] == "blocked"
    )
    verify("Stale confirmation blocked", say("confirm")["kind"] == "clarify")
    if d["allergens"]:
        p.click("#toggleNav")
        p.get_by_role("button", name="Profile", exact=True).click()
        p.fill("#allergens", d["allergens"][0])
        p.click("#authForm button.hot")
        p.wait_for_selector("#modal", state="hidden")
        p.wait_for_function(
            'document.querySelector("#limits").textContent.includes("1500")'
        )
        p.keyboard.press("Escape")
        v = say("preview")
        verify(
            "New declared allergen blocks preview",
            v["kind"] == "blocked" and "allergen" in v["message"].lower(),
        )
    p.goto(base + "/evaluation")
    p.wait_for_function("document.querySelector('main').children.length>0")
    verify(
        "Actual dashboard with dated results",
        "17/20" in p.locator("body").inner_text()
        and "28" in p.locator("#stats").inner_text(),
    )
    verify(
        "Dashboard mobile width",
        p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
    )
    b.close()
    print("Journey passed", len(records))
