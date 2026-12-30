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
    allowed = {origin + "/", origin + "/docs/v1/"} | {
        origin + "/" + p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()
    }
    browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    page = browser.new_page()
    page.set_default_timeout(15000)
    expect.set_options(timeout=15000)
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
    widths = [375, 768, 860, 1121, 1440]
    for width in widths:
        page.set_viewport_size({"width": width, "height": 830})
        layout()
        if width < 1121:
            click("Open navigation")
            page.keyboard.press("Escape")
            expect(page.locator("nav")).to_be_hidden()
            click("Import CSV")
            layout()
            page.keyboard.press("Escape")
    expect(page.locator("nav")).to_be_visible()
    page.evaluate("document.fonts.ready")
    buttons = page.locator("nav button")
    method_count = len(json.loads(Path("packages/contracts/methods.json").read_text()))
    assert buttons.count() == method_count
    for i in range(method_count):
        b = buttons.nth(i)
        name = b.inner_text()
        b.click()
        expect(page.locator("h1")).to_have_text(name)
        expect(metrics).to_be_visible()
        layout()
    page.keyboard.press("/")
    search = page.get_by_role("searchbox", name="Search methods")
    expect(search).to_be_focused()
    search.fill("signed rank")
    expect(buttons).to_have_count(1)
    search.press("Enter")
    expect(metrics).to_contain_text("Nonzero pairs")
    expect(metrics.locator("b").last).to_have_text("5")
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
    click("Export")
    with page.expect_download() as exported:
        click("Download Request JSON")
    request = json.loads(exported.value.path().read_text())
    assert request["params"]["group_a"] == [10, None, 16, 12]
    from statcore_labs import run_request

    assert run_request(request)["sampleSizes"]["A"]["omitted"] == 1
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
    click("Multiple linear regression")
    expect(page.get_by_text("Model coefficients")).to_be_visible()
    expect(
        page.get_by_role("img", name="Scatterplot of model residuals against fitted values")
    ).to_be_visible()
    click("Import CSV")
    page.locator("dialog textarea").fill(
        "Y,X1,X2\n5,1,2\n8,2,1\n9,3,4\n12,4,2\n12,5,5\n17,6,3\n17,7,6\n20,8,4"
    )
    click("Preview data")
    page.get_by_role("checkbox", name="X2", exact=True).check()
    click("Use columns")
    click("Run analysis")
    expect(page.get_by_text("Model coefficients")).to_be_visible()
    screenshot_dir = os.getenv("STATCORE_SCREENSHOT_DIR")
    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        page.screenshot(
            path=str(Path(screenshot_dir) / "StatCore-V4-Regression.png"), full_page=True
        )
    click("Export")
    with page.expect_download() as event:
        click("Download Research report")
    report = event.value.path().read_text()
    assert "regression.linear" in report and "Full result and provenance" in report
    click("Beta–Binomial posterior")
    expect(page.locator(".interval")).to_contain_text("credible interval")
    click("Multiple testing correction")
    expect(page.get_by_role("heading", name="Adjusted p-values", exact=True)).to_be_visible()
    click("Change theme")
    click("Recent analyses")
    expect(page.locator("dialog .choice")).to_have_count(5)
    click("Clear history")
    expect(page.locator("dialog .choice")).to_have_count(0)
    page.keyboard.press("Escape")
    assert page.url == origin + "/"
    assert not page.evaluate("localStorage.length || sessionStorage.length")
    assert not errors, errors
    assert not blocked, blocked
    # Candidate research tools: navigate from the design-first guide, inspect
    # the Q–Q plot and bilingual interpretation, and replay a predictor-only import.
    page.locator(".method-selector summary").click()
    click("Check normality")
    expect(metrics).to_be_visible()
    expect(
        page.get_by_role(
            "img", name="Normal Q–Q plot; Theoretical normal quantile by Observed quantile"
        )
    ).to_be_visible()
    page.get_by_role("slider", name="Inspect plotted point").fill("3")
    click("Indonesia")
    expect(page.locator(".insight p")).to_have_attribute("lang", "id")
    expect(page.locator(".insight p")).to_contain_text("normalitas")
    if screenshot_dir:
        page.screenshot(
            path=str(Path(screenshot_dir) / "StatCore-1.1-Normality.png"), full_page=True
        )
    click("Multicollinearity (VIF)")
    expect(page.get_by_text("Variance inflation by predictor", exact=True)).to_be_visible()
    click("Import CSV")
    page.locator("dialog textarea").fill("X1,X2\n1,3\n2,5\n3,6\n4,4\n5,5\n6,4")
    click("Preview data")
    expect(page.get_by_role("checkbox", name="X1", exact=True)).to_be_checked()
    expect(page.get_by_role("checkbox", name="X2", exact=True)).to_be_checked()
    click("Use columns")
    click("Run analysis")
    expect(metrics).to_be_visible()
    click("Export")
    with page.expect_download() as event:
        click("Download Request JSON")
    request = json.loads(event.value.path().read_text())
    assert request["method"] == "diagnostics.vif"
    assert "y" not in request["params"]
    assert run_request(request)["status"] == "ok"
    click("Post-hoc Welch comparisons")
    expect(page.get_by_text("Pairwise Welch comparisons", exact=True)).to_be_visible()
    expect(page.get_by_role("columnheader", name="Adjusted p")).to_be_visible()
    click("Export")
    with page.expect_download() as event:
        click("Download Research report")
    report = event.value.path().read_text()
    assert "anova.posthoc_welch" in report and "pairwise" in report
    assert "Full result and provenance" in report
    if screenshot_dir:
        page.screenshot(
            path=str(Path(screenshot_dir) / "StatCore-1.1-Posthoc.png"), full_page=True
        )
    for width in (375, 768, 1440):
        page.set_viewport_size({"width": width, "height": 830})
        layout()
    assert not errors, errors
    assert not blocked, blocked
    if screenshot_dir:
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("button", name="Open navigation")).to_be_visible()
        click("Open navigation")
        click("Beta–Binomial posterior")
        expect(page.locator(".interval")).to_contain_text("credible interval")
        layout()
        page.screenshot(
            path=str(Path(screenshot_dir) / "StatCore-V4-Mobile.png"), full_page=True
        )
        assert not errors and not blocked
    page.goto(origin + "/docs/v1/")
    expect(page.locator("h1")).to_have_text("StatCore Docs")
    expect(page.locator(".entry")).to_have_count(method_count)
    for width in widths:
        page.set_viewport_size({"width": width, "height": 830})
        layout()
        if screenshot_dir and width in (375, 1440):
            page.screenshot(path=str(Path(screenshot_dir) / f"docs-{width}.png"))
    for method in json.loads(Path("packages/contracts/methods.json").read_text()):
        page.locator(f'nav a[href="#{method}"]').click()
        expect(page.locator(".label code")).to_have_text(method)
        expect(page.locator("pre")).to_contain_text(method)
        expect(page.locator(".summary b").first).to_be_visible()
        layout()
    page.set_viewport_size({"width": 375, "height": 830})
    click("Toggle documentation menu")
    page.get_by_role("searchbox", name="Find a method").fill("ols")
    page.get_by_role("link", name="Multiple linear regression").click()
    click("JSON")
    expect(page.locator("pre")).to_contain_text("regression.linear")
    layout()
    page.get_by_role("link", name="Try in Studio").click()
    expect(page.locator("h1")).to_have_text("Multiple linear regression")
    expect(metrics).to_be_visible()
    layout()
    assert not errors, errors
    assert not blocked, blocked
    browser.close()
    server.shutdown()
    print(
        f"Studio passed: {method_count} methods, 5 widths, CSV, missing values, exports, static GETs only"
    )
