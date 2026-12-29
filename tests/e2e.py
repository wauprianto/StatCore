"""Exercise the built Studio under its production headers with synthetic data."""

import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

root = Path("apps/playground/dist")
headers = json.loads(Path("vercel.json").read_text())["headers"][0]["headers"]


class Static(SimpleHTTPRequestHandler):
    def end_headers(self):
        for h in headers:
            self.send_header(h["key"], h["value"])
        super().end_headers()

    def log_message(self, *args):
        pass


with (
    ThreadingHTTPServer(("127.0.0.1", 0), partial(Static, directory=str(root))) as server,
    sync_playwright() as driver,
):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    allowed = {origin + "/"} | {
        origin + "/" + p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
    }
    browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page = browser.new_page()
    page.set_default_timeout(5000)
    errors = []
    blocked = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

    def guard(route):
        r = route.request
        if r.method == "GET" and not r.post_data and r.url in allowed:
            route.continue_()
        else:
            blocked.append(r.resource_type)
            route.abort()

    page.context.route("**/*", guard)

    def click(name):
        page.get_by_role("button", name=name, exact=True).click()

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    metrics = page.locator(".metrics")
    page.goto(origin)
    expect(metrics).to_contain_text("0.03377")
    for width in [375, 768, 860, 1121, 1440]:
        page.set_viewport_size({"width": width, "height": 830})
        layout()
        if width < 1121:
            click("Open navigation")
            page.keyboard.press("Escape")
            expect(page.locator("nav")).to_be_hidden()
            click("Import CSV")
            layout()
            page.keyboard.press("Escape")
    buttons = page.locator("nav button")
    assert buttons.count() == 14
    for i in range(14):
        b = buttons.nth(i)
        name = b.inner_text()
        b.click()
        expect(page.locator("h1")).to_have_text(name)
        expect(metrics).to_be_visible()
        layout()
    click("Welch’s t-test")
    click("Import CSV")
    paste = page.locator("dialog textarea")
    paste.fill("x,x\n1,2")
    click("Preview data")
    expect(page.get_by_role("alert")).to_contain_text("unique")
    paste.fill("A,B\n10,4\nNA,7\n16,5\n12,3")
    click("Preview data")
    click("Use columns")
    expect(metrics).to_be_hidden()
    click("Run analysis")
    expect(page.get_by_role("alert")).to_be_visible()
    page.get_by_label("Omit missing values").check()
    click("Run analysis")
    expect(metrics).to_be_visible()
    click("Details")
    expect(page.locator(".results")).to_contain_text("Assumptions")
    click("Code")
    expect(page.locator("pre")).to_contain_text("None")
    page.get_by_label("Language").select_option("TypeScript")
    expect(page.locator("pre")).to_contain_text("@wauprianto/statcore")
    for ext in ("JSON", "CSV"):
        click("Export")
        with page.expect_download() as event:
            click("Download " + ext)
        content = event.value.path().read_text()
        if ext == "JSON":
            assert json.loads(content)["sampleSizes"]["A"]["omitted"] == 1
        else:
            assert content.startswith('"field","value"')
    click("Summary statistics")
    click("Import CSV")
    page.get_by_label("Choose CSV").set_input_files(
        {"name": "example.csv", "mimeType": "text/csv", "buffer": b"X,Y\n3,12345\n6,12347"}
    )
    page.locator("dialog select").select_option("1")
    click("Use columns")
    click("Run analysis")
    expect(metrics).to_contain_text("12346")
    click("Change theme")
    click("Recent analyses")
    expect(page.locator("dialog .choice")).to_have_count(5)
    page.keyboard.press("Escape")
    assert page.url == origin + "/"
    assert not page.evaluate("localStorage.length || sessionStorage.length")
    assert not errors, errors
    assert not blocked, blocked
    browser.close()
    server.shutdown()
    print("Studio passed: 14 methods, 5 widths, CSV, missing values, exports, static GETs only")
