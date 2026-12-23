from playwright.sync_api import sync_playwright
import os, uuid, subprocess, time, tempfile, httpx

base = os.getenv("BASE_URL", "http://127.0.0.1:8111")
process = None
if "BASE_URL" not in os.environ:
    import sys

    process = subprocess.Popen(
        [sys._base_executable, "-m", "uvicorn", "server:app", "--port", "8111"],
        env=dict(
            os.environ,
            PYTHONPATH=os.pathsep.join(sys.path),
            DATABASE_URL="sqlite:///" + tempfile.mktemp(suffix=".db"),
        ),
    )
try:
    for _ in range(30):
        try:
            if httpx.get(base + "/health").is_success:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.3)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_default_timeout(25000)
        page.on("response", lambda r: print(r.status, r.url.split("?")[0], flush=True))
        page.on("pageerror", lambda e: print(e))
        page.goto(base)
        page.get_by_text("Create account", exact=True).first.click()
        for field, value in dict(
            email=uuid.uuid4().hex + "@example.org",
            password=uuid.uuid4().hex,
            person="QA",
            address="Centre",
        ).items():
            page.fill("#" + field, value)
        page.select_option("#city", os.getenv("DEMO_CITY", "Chennai"))
        page.click("#authForm button.hot")

        def send(t):
            page.fill("#promptBox", t)
            page.click("#compose button.hot")

        send("order something vegetarian under 500")
        page.get_by_text("Confirm order", exact=True).wait_for()
        assert "Open at search" in page.locator("#feed").inner_text()
        if not os.getenv("BASE_URL"):
            page.screenshot(path="demo.png")
        page.get_by_text("Confirm order", exact=True).click()
        page.wait_for_selector("#live summary")
        page.click("#live summary")
        page.get_by_text("Cancel order", exact=True).click()
        page.wait_for_selector('summary:has-text("CANCELLED")')
        page.set_viewport_size(dict(width=375, height=810))
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        browser.close()
        print("Browser flow passed")
finally:
    if process:
        process.terminate()
        process.wait()
