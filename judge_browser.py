"""Fresh Chrome contexts. No microphone access and no shared passwords."""

import uuid, json, os
from pathlib import Path
from playwright.sync_api import sync_playwright

base = os.getenv("BASE_URL", "https://twiggy-genie-one-gilt.vercel.app")
checks = []


def verify(label, condition):
    checks.append(dict(check=label, passed=bool(condition)))
    Path(
        "docs/assets/rehearsal/group.json"
        if base.startswith("http://127.")
        else "docs/browser-results.json"
    ).write_text(json.dumps(checks, indent=2))
    if not condition:
        raise AssertionError(label)


with sync_playwright() as engine:
    browser = engine.chromium.launch(channel="chrome")

    def onboard(link, width):
        ctx = browser.new_context(viewport=dict(width=width, height=880))
        p = ctx.new_page()
        p.set_default_timeout(32000)
        p.goto(link)
        p.locator("#landing .hot").click()
        for k, v in dict(
            person="Demo",
            email=uuid.uuid4().hex + "@example.org",
            password=uuid.uuid4().hex,
            address="Test",
            allergens="groundnut",
            budget="900",
        ).items():
            p.fill("#" + k, v)
        p.select_option("#city", "Mumbai")
        p.click("#authForm button.hot")
        p.wait_for_selector("#workspace")
        verify(
            "Fresh signup " + str(width),
            p.evaluate("document.documentElement.scrollWidth<=innerWidth"),
        )
        return p

    def click(p, text):
        p.get_by_role("button", name=text, exact=True).last.click()

    def chat(p, text):
        p.fill("#promptBox", text)
        with p.expect_response("**/api/stream") as response:
            click(p, "Send ↑")
        p.wait_for_function("!document.querySelector('#compose .hot').disabled")
        parts = response.value.text().splitlines()
        final = json.loads(
            next(
                line[6:]
                for line in parts
                if line.startswith("data: ") and '"final"' in line
            )
        )["final"]
        if final.get("provider", {}).get("status") == "quota":
            raise SystemExit("Quota stop")
        print(final["kind"], final["message"], flush=True)
        return final

    h = onboard(base, 1380)

    h.click("nav [data-page=group]")
    click(h, "Open group")
    link = h.locator("#groupInfo input").input_value()
    verify("Invitation uses fragment only", link.startswith(base + "/#join="))
    g = onboard(link, 390)
    g.wait_for_selector("#groupInfo button")
    g.click("#toggleNav")
    g.click("nav [data-page=genie]")
    verify("Invite scrubbed", "#" not in g.url)

    turn = chat(g, "Bhai kuch teekha veg dikhao 300 ke andar bina peanuts")
    verify(
        "Hinglish safe recommendation",
        turn["cards"]
        and "andar" in turn["message"]
        and all(
            x["price"] <= 300 and "peanut" not in x["allergens"] for x in turn["cards"]
        ),
    )
    transport = "asgi" if base.startswith("http://127.") else "https"
    verify(
        transport + " tool trace",
        any(t["transport"] == transport for t in turn["trace"]),
    )
    verify(
        "Voice support aware",
        g.locator("#voice").is_visible()
        == g.evaluate("!!(window.SpeechRecognition||window.webkitSpeechRecognition)")
        and (
            not g.evaluate("!!window.speechSynthesis")
            or g.get_by_text("Read aloud").count() > 0
        ),
    )
    g.locator("#feed article button").first.click()
    g.wait_for_selector("#cart .row", state="attached")
    verify(
        "Mobile results fit",
        g.evaluate("document.documentElement.scrollWidth<=innerWidth"),
    )
    g.click("#toggleNav")
    g.click("nav [data-page=group]")
    click(g, "Share my cart")
    g.get_by_text("Withdraw cart").wait_for()
    click(h, "Review group")
    h.get_by_text("Confirm group order").wait_for()
    verify(
        "Combined preview before checkout",
        h.locator("#groupInfo b").inner_text().startswith("Combined total"),
    )
    folder = Path(
        "docs/assets/rehearsal" if transport == "asgi" else "docs/assets/service"
    )
    folder.mkdir(parents=True, exist_ok=True)
    h.screenshot(path=str(folder / "group-review.png"))
    click(h, "Confirm group order")
    h.wait_for_selector("#live summary")
    verify(
        "Chat shows live status",
        "Latest order" in h.locator("#chatStatus").inner_text(),
    )
    h.click("#live summary")
    click(h, "Cancel order")
    h.wait_for_selector('summary:has-text("CANCELLED")')
    verify(
        "Tracking cancellation", "CANCELLED" in h.locator("#chatStatus").inner_text()
    )
    h.click("nav [data-page=genie]")
    weather = chat(h, "Suggest food for the weather")
    verify(
        "Weather is attributed or explicitly unavailable",
        "Open-Meteo" in weather["message"]
        or "Weather unavailable" in weather["message"],
    )
    verify(
        "Evaluation dashboard source",
        h.request.get(base + "/live-results").json()["summary"]["live_success"] == 28,
    )
    browser.close()
