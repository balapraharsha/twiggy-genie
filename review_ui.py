"""Capture genuine public screens using empty, disposable identities."""

from playwright.sync_api import sync_playwright
import json, sys, time, uuid, os
from pathlib import Path

base = os.getenv("BASE_URL", "https://twiggy-genie-one-gilt.vercel.app")
prefix = sys.argv[1]
folder = Path("docs/assets") / prefix
folder.mkdir(exist_ok=True, parents=True)
measure = {}
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    p = b.new_page()
    p.on("pageerror", lambda e: print("browser error", str(e)[:140]))

    def shot(label, width=1440, height=940):
        p.set_viewport_size(dict(width=width, height=height))
        p.wait_for_timeout(400)
        p.screenshot(path=str(folder / (label + ".png")))
        measure[label] = p.evaluate(
            """()=>({width:innerWidth,overflow:document.documentElement.scrollWidth-innerWidth,domMs:Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd),bytes:performance.getEntriesByType('navigation')[0].decodedBodySize})"""
        )

    p.goto(base, wait_until="networkidle")
    shot("welcome")
    shot("phone", 390, 844)
    shot("tablet", 820, 1100)
    p.locator("#landing .hot").first.click()
    shot("signup")
    for k, v in dict(
        email=uuid.uuid4().hex + "@example.org",
        password=uuid.uuid4().hex,
        person="Demo",
        address="Centre",
        allergens="peanut",
    ).items():
        p.fill("#" + k, v)
    p.select_option("#city", "Mumbai")
    p.click("#authForm .hot")
    p.wait_for_selector("#workspace")
    shot("genie")
    shot("mobile", 390, 844)
    shot("mid", 820, 1100)
    if prefix != "before":
        p.set_viewport_size(dict(width=1440, height=940))
        for key in ["discover", "orders", "group", "settings", "genie"]:
            p.locator(f'nav [data-page="{key}"]').click()
            shot(key + "-view")
        p.locator("#promptBox").fill(
            "Find spicy vegetarian food under 300 without peanuts"
        )
        with p.expect_response("**/api/stream", timeout=40000) as response:
            p.locator("#promptBox").press("Enter")
        answer = next(
            json.loads(x[6:])["final"]
            for x in response.value.text().splitlines()
            if x.startswith("data: ") and '"final"' in x
        )
        measure["request"] = {
            k: answer.get(k) for k in ["model", "planner", "kind", "provider", "trace"]
        }
        if answer.get("provider", {}).get("status") == "quota":
            raise SystemExit("Quota stop")
        p.wait_for_selector("#trace summary")
        p.wait_for_function("!document.querySelector('#compose .hot').disabled")
        p.locator("#trace summary").first.click()
        shot("trace")
        for w in [360, 390, 430, 768, 1024, 1440, 1920]:
            p.set_viewport_size(dict(width=w, height=900))
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        p.set_viewport_size(dict(width=1440, height=940))
        p.locator(".toolbar [aria-label='Change theme']").click()
        shot("night")
        p.locator(".toolbar [aria-label='Change theme']").click()
    p.goto(base + "/evaluation", wait_until="networkidle")
    shot("evaluation")
    shot("evaluation-mobile", 390, 844)
    (folder / "measure.json").write_text(json.dumps(measure, indent=2))
    b.close()
