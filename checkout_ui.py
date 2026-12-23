"""Capture an actual checkout. Use the fixture server for isolated UI regression only."""

import os, json, time, uuid
from pathlib import Path
from playwright.sync_api import sync_playwright

base = os.getenv("BASE_URL", "https://twiggy-genie-one-gilt.vercel.app")
local = base.startswith("http://127.0.0.1:")
folder = Path("docs/assets") / ("rehearsal" if local else "service")
folder.mkdir(parents=True, exist_ok=True)
checks = []


def check(name, ok):
    print(name, ok, flush=True)
    checks.append(dict(name=name, passed=bool(ok)))
    (folder / "checks.json").write_text(json.dumps(checks, indent=2))
    assert ok, name


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    p = b.new_page(viewport=dict(width=1440, height=960))
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)[:120]))
    p.set_default_timeout(15000)
    p.goto(base, wait_until="networkidle")

    def shot(name):
        p.wait_for_timeout(420)
        p.screenshot(path=str(folder / (name + ".png")))

    def click(label):
        p.get_by_role("button", name=label, exact=True).last.click()

    def send(text):
        p.fill("#promptBox", text)
        with p.expect_response("**/api/stream", timeout=36000) as res:
            p.press("#promptBox", "Enter")
        p.wait_for_function(
            "!document.querySelector('#compose .hot').disabled", timeout=36000
        )
        r = next(
            json.loads(x[6:])["final"]
            for x in res.value.text().splitlines()
            if x.startswith("data: ") and '"final"' in x
        )
        if r.get("provider", {}).get("status") == "quota":
            raise SystemExit("Stop on quota")
        return r

    available = p.request.get(base + "/availability").json()
    city = max(available, key=available.get)
    if not available[city]:
        raise SystemExit("All cities closed. No inference attempted.")
    email = uuid.uuid4().hex + "@example.org"
    password = uuid.uuid4().hex
    p.locator("#landing .hot").first.click()
    for k, v in dict(
        email=email, password=password, budget="1200", allergens="groundnut"
    ).items():
        p.fill("#" + k, v)
    p.select_option("#city", city)
    p.click("#authForm .hot")
    p.wait_for_selector("#workspace")
    for w in [360, 390, 430, 768, 1024, 1440, 1920]:
        p.set_viewport_size(dict(width=w, height=900))
        check(
            "Workspace " + str(w),
            p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
        )
    p.set_viewport_size(dict(width=1440, height=960))
    with p.expect_navigation(wait_until="networkidle"):
        click("Sign out")
    click("Sign in")
    p.wait_for_selector("#modal[open]")
    p.fill("#email", email)
    p.fill("#password", password)
    p.click("#authForm .hot")
    p.wait_for_selector("#workspace")
    check("Fresh login", p.locator("#where").inner_text() == city)
    r = send("Find spicy vegetarian food under 600 without peanuts")
    check("Model or isolated rules", r["planner"] == ("fallback" if local else "model"))
    check(
        "Matching dishes",
        len(r["cards"]) > 0
        and all(
            x["price"] <= 600
            and x["veg_type"] == "veg"
            and "peanut" not in x["allergens"]
            for x in r["cards"]
        ),
    )
    p.locator("#trace summary").first.click()
    shot("recommendations")
    p.locator("#feed article button").first.click()
    p.wait_for_selector("#cart .row")
    shot("cart")
    p.set_viewport_size(dict(width=390, height=844))
    p.click("#basket")
    p.wait_for_selector("#cart .row")
    shot("cart-phone")
    click("Close cart")
    p.set_viewport_size(dict(width=1440, height=960))
    if local:
        p.click("#cart .row button:last-of-type")
        p.wait_for_function("document.querySelector('#count').textContent==='2'")
        r = send("Replace one with something less spicy")
        check(
            "Atomic substitution",
            r["kind"] == "confirm" and p.locator("#cart .row").count() == 2,
        )
        click("Not yet")
        p.wait_for_function("!document.querySelector('#compose .hot').disabled")
        check("Withdrawn consent", send("confirm")["kind"] == "clarify")
        check("Budget", send("Keep under 5")["kind"] == "blocked")
        send("Keep under 900")
    else:
        click("Review order")
    p.wait_for_selector("#checkout[open]")
    shot("checkout")
    click("Confirm order")
    p.wait_for_selector("#live summary", timeout=35000)
    p.click("#live summary")
    check("Placed", "PLACED" in p.locator("#live summary").first.inner_text())
    shot("tracking")
    click("Cancel order")
    p.wait_for_selector('summary:has-text("CANCELLED")')
    check("Cancelled", "CANCELLED" in p.locator("#chatStatus").inner_text())
    p.click("nav [data-page=discover]")
    p.select_option("#heat", "mild")
    p.click("#filters button")
    p.wait_for_selector("#matches article")
    shot("discover")
    p.click("nav [data-page=group]")
    click("Open group")
    p.wait_for_selector("#groupInfo input")
    click("Close invite")
    p.get_by_text("Invite closed.", exact=True).wait_for()
    p.click("nav [data-page=settings]")
    click("Disable memory")
    p.wait_for_function("!document.querySelector('#compose .hot').disabled")
    check("Memory disabled", p.locator("#memory").text_content() == "Enable memory")
    p.goto(base + "/evaluation", wait_until="networkidle")
    p.select_option("#filter", "miss")
    check("Twelve misses", p.locator("main details").count() == 12)
    p.select_option("#cohort", "local")
    check("Local filter", p.locator("main details").count() == 6)
    for w in [360, 390, 430, 768, 1024, 1440, 1920]:
        p.set_viewport_size(dict(width=w, height=900))
        check(
            "Report " + str(w),
            p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
        )
    print(errors)
    check("No uncaught client errors", not errors)
    b.close()
