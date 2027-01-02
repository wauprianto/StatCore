"""Exercise the built Studio under its production headers with synthetic data."""

import json
import os
import re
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
    browser_name = os.getenv("STATCORE_BROWSER", "chromium")
    assert browser_name in ("chromium", "firefox", "webkit")
    browser_type = getattr(driver, browser_name)
    browser = browser_type.launch(
        executable_path=os.getenv("CHROMIUM_PATH") if browser_name == "chromium" else None
    )
    page = browser.new_page(reduced_motion="reduce")
    page.set_default_timeout(30000)
    expect.set_options(timeout=30000)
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

    def reveal_method(button):
        if not button.is_visible():
            button.locator("xpath=../../h4/button").click()
            expect(button).to_be_visible()

    def click(name):
        method_button = page.locator("nav button[data-method]").filter(
            has_text=re.compile("^" + re.escape(name) + "$")
        )
        if method_button.count() == 1:
            reveal_method(method_button)
        page.get_by_role("button", name=name, exact=True).click()

    def layout():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate("""() => {
          const w = document.querySelector('.workspace');
          const d = document.querySelector('.mobile-dock');
          if (!w) return true;
          if (w.scrollWidth > w.clientWidth + 1) return false;
          if (innerWidth < 860 && d && getComputedStyle(d).display !== 'none') {
            return w.getBoundingClientRect().bottom <= d.getBoundingClientRect().top + 1;
          }
          return true;
        }""")

    metrics = page.locator(".metrics")
    page.goto(origin)
    expect(metrics).to_contain_text("0.03377")
    # First keyboard stop bypasses the long method navigation.
    skip_link = page.get_by_role("link", name="Skip to analysis workspace")
    page.keyboard.press("Tab")
    expect(skip_link).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("h1")).to_be_focused()
    expect(page.get_by_role("group", name="Alternative")).to_be_visible()
    assert page.evaluate(
        """() => getComputedStyle(document.querySelector('.btn.primary')).transitionDuration === '0s'"""
    )
    expect(page.locator(".desktop-masthead")).to_contain_text("v1.2.2")
    expect(page.get_by_role("button", name="Hypothesis tests", exact=True)).to_have_attribute(
        "aria-expanded", "true"
    )
    diagnostics = page.get_by_role("button", name="Statistical diagnostics", exact=True)
    expect(diagnostics).to_have_attribute("aria-expanded", "false")
    diagnostics.click()
    expect(
        page.get_by_role("button", name="Multicollinearity (VIF)", exact=True)
    ).to_be_visible()
    diagnostics.click()
    expect(page.locator('button[data-method="diagnostics.vif"]')).to_be_hidden()
    screenshot_dir = os.getenv("STATCORE_SCREENSHOT_DIR")
    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        page.set_viewport_size({"width": 1586, "height": 992})
        page.evaluate("document.fonts.ready")
        page.screenshot(
            path=str(Path(screenshot_dir) / "Scientific-Glass-Desktop.png"), full_page=True
        )
        page.set_viewport_size({"width": 390, "height": 844})
        page.screenshot(
            path=str(Path(screenshot_dir) / "Scientific-Glass-Mobile.png"), full_page=True
        )
    widths = [320, 375, 768, 860, 1121, 1440]
    for width in widths:
        page.set_viewport_size({"width": width, "height": 830})
        layout()
        if width < 1121:
            if width < 860:
                click("Show results")
                expect(metrics).to_be_visible()
                click("Show interpretation")
                expect(page.locator(".interpretation-rail")).to_be_visible()
                expect(metrics).to_be_hidden()
                click("Show input")
                expect(page.locator(".inputs")).to_be_visible()
            opener = page.get_by_role("button", name="Open navigation")
            opener.click()
            drawer = page.get_by_role("dialog", name="Method menu")
            expect(drawer).to_have_attribute("aria-modal", "true")
            expect(page.locator("main")).to_have_attribute("inert", "")
            close_menu = drawer.get_by_role("button", name="Close menu")
            last = drawer.get_by_role("button", name="Recent analyses")
            expect(close_menu).to_be_focused()
            page.keyboard.press("Shift+Tab")
            expect(last).to_be_focused()
            page.keyboard.press("Tab")
            expect(close_menu).to_be_focused()
            page.keyboard.press("Escape")
            expect(page.locator("nav")).to_be_hidden()
            expect(opener).to_be_focused()
            importer = page.get_by_role("button", name="Import CSV")
            importer.click()
            expect(page.get_by_role("dialog", name="Import CSV")).to_be_visible()
            layout()
            page.keyboard.press("Escape")
            expect(importer).to_be_focused()
    expect(page.locator("nav")).to_be_visible()
    page.evaluate("document.fonts.ready")
    buttons = page.locator("nav button[data-method]")
    method_count = len(json.loads(Path("packages/contracts/methods.json").read_text()))
    assert buttons.count() == method_count == 39
    for i in range(method_count):
        b = buttons.nth(i)
        reveal_method(b)
        name = b.inner_text()
        b.click()
        expect(page.locator("h1")).to_have_text(name)
        expect(metrics).to_be_visible()
        layout()
    print(f"All {method_count} method navigation checks passed", flush=True)

    # 1.2 adds exact rank tests/intervals and generalized linear models.
    # Verify their actual Studio result labels, assumptions, export/replay,
    # and avoid displaying approximative legacy statistics for exact methods.
    version_12_cases = [
        ("Exact Mann–Whitney U", "rank.mannwhitney_exact", "U statistic"),
        ("Exact Wilcoxon signed-rank", "rank.wilcoxon_exact", "W+ statistic"),
        ("Exact median interval", "ci.median_exact", "5.5"),
        ("Exact binomial proportion interval", "ci.proportion_exact", "0.3"),
        ("Binary probit regression", "regression.probit", "Likelihood-ratio χ²"),
        ("Poisson regression", "regression.poisson", "Likelihood-ratio χ²"),
    ]
    from statcore_labs import run_request

    for name, method_id, expected_label in version_12_cases:
        click(name)
        expect(metrics).to_contain_text(expected_label)
        if method_id.startswith("rank."):
            expect(page.get_by_role("region", name="Exact null distribution")).to_be_visible()
            expect(metrics).not_to_contain_text("t-statistic")
            expect(page.locator(".exact-context")).to_contain_text("Allocations counted")
            expect(metrics.locator(".metric-primary b")).to_have_text(
                "0.6" if method_id == "rank.mannwhitney_exact" else "1"
            )
        if method_id == "rank.wilcoxon_exact":
            expect(metrics).to_contain_text("Nonzero pairs")
            expect(page.locator(".exact-context")).to_contain_text("Zero differences omitted")
        if method_id == "ci.median_exact":
            expect(page.locator(".ci-card")).to_contain_text("97.85156%")
            expect(page.locator(".ci-card")).to_contain_text("[2, 9]")
        if method_id == "ci.proportion_exact":
            expect(page.locator(".ci-card")).to_contain_text("Clopper")
        if method_id.startswith("regression."):
            expect(page.get_by_role("heading", name="Model coefficients")).to_be_visible()
            expect(
                page.get_by_role("region", name="Generalized linear model diagnostics")
            ).to_be_visible()
            expect(
                page.get_by_role("img", name=re.compile("Pearson residuals vs fitted"))
            ).to_be_visible()
            expect(page.locator(".glm-context")).to_contain_text(
                "Brier score" if method_id.endswith("probit") else "Pearson dispersion"
            )
            expect(
                page.get_by_role(
                    "textbox",
                    name=re.compile(
                        "^Binary outcomes"
                        if method_id.endswith("probit")
                        else "^Outcome counts"
                    ),
                )
            ).to_be_visible()
        click("Export")
        with page.expect_download() as event:
            click("Download Request JSON")
        request = json.loads(event.value.path().read_text())
        assert request["method"] == method_id
        replayed = run_request(request)
        assert replayed["status"] == "ok"
        click("Indonesia")
        expect(page.locator(".insight p")).to_have_attribute("lang", "id")
        layout()
        if screenshot_dir:
            page.screenshot(path=str(Path(screenshot_dir) / (method_id + "-desktop.png")))

    # Test new methods at the smallest supported layout using the same
    # keyboard-focus restoration path as the original methods.
    page.set_viewport_size({"width": 320, "height": 820})
    for name, method_id, expected_label in version_12_cases:
        click("Open methods")
        click(name)
        expect(page.locator(".inputs")).to_be_visible()
        layout()
        click("Run analysis")
        expect(metrics).to_contain_text(expected_label)
        expect(page.get_by_role("region", name="Analysis output")).to_be_focused()
        layout()
        if screenshot_dir:
            page.screenshot(path=str(Path(screenshot_dir) / (method_id + "-mobile320.png")))
    page.set_viewport_size({"width": 1440, "height": 830})
    # Invalid new-method data must not reuse a previous valid result.
    for name, label, invalid in (
        ("Binary probit regression", "^Binary outcomes", "0,1,0,1,1,0,0,1,0,2"),
        ("Poisson regression", "^Outcome counts", "0,1,3,2,4,5,2,1,7,-1"),
        ("Exact median interval", "^Sample values", "1,2"),
    ):
        click(name)
        expect(metrics).to_be_visible()
        page.get_by_role("textbox", name=re.compile(label)).fill(invalid)
        click("Run analysis")
        expect(page.get_by_role("alert")).to_be_visible()
        expect(metrics).to_be_hidden()
        click("Reset")
        expect(metrics).to_be_visible()
    print("All six new methods passed desktop and 320px mobile with request replay", flush=True)
    click("Pearson correlation")
    page.get_by_role("textbox", name="Group A").fill("1,2,3,4,5,6")
    page.get_by_role("textbox", name="Group B").fill("1,2,3,4,5,6.000001")
    click("Run analysis")
    expect(metrics).to_contain_text("2.777e-28")
    expect(metrics).to_contain_text("≈ 1")
    expect(metrics).to_contain_text("Pairs")
    expect(metrics.locator("b").last).to_have_text("6")
    click("Spearman correlation")
    expect(metrics).to_contain_text("Degrees of freedom")
    expect(metrics.locator("b").last).to_have_text("df = 6")
    page.keyboard.press("/")
    search = page.get_by_role("searchbox", name="Search methods")
    expect(search).to_be_focused()
    search.fill("signed rank")
    expect(buttons).to_have_count(2)
    search.press("Enter")
    expect(metrics).to_contain_text("Nonzero pairs")
    expect(metrics.locator("b").last).to_have_text("5")
    click("Welch’s t-test")
    # Reject oversize manual input before native paste or vector parsing; do
    # not silently truncate observations when the other input already uses
    # some of the shared budget. Normal edits and calculation still work.
    manual = page.locator(".inputs textarea").first
    expect(manual).to_be_enabled()
    previous = manual.input_value()
    assert manual.evaluate(
        """field => {
          // Synthetic ClipboardEvent.clipboardData is not initialized
          // consistently across browser engines. Deliver the exact payload
          // on a cancelable paste event, and verify that the handler read it.
          const oversized = "1,".repeat(2500001);
          let read = false;
          const event = new Event("paste", {bubbles: true, cancelable: true});
          Object.defineProperty(event, "clipboardData", {value: {
            getData(type) {
              if (type !== "text/plain") return "";
              read = true;
              return oversized;
            }
          }});
          field.setSelectionRange(0, field.value.length);
          const accepted = field.dispatchEvent(event);
          return read && !accepted && event.defaultPrevented;
        }"""
    )
    expect(page.get_by_role("alert")).to_contain_text("Paste was not applied")
    assert manual.input_value() == previous
    manual.fill("1, 2, invalid")
    click("Run analysis")
    expect(page.get_by_role("alert")).to_contain_text("Use finite numbers")
    manual.fill(previous)
    click("Run analysis")
    expect(metrics).to_be_visible()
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
    assert run_request(request)["sampleSizes"]["A"]["omitted"] == 1
    click("Details")
    expect(page.locator(".results")).to_contain_text("Assumptions")
    click("Code")
    expect(page.locator("pre")).to_contain_text("None")
    page.get_by_label("Language", exact=True).select_option("TypeScript")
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
        click("Show results")
        expect(page.locator(".interval")).to_contain_text("credible interval")
        layout()
        page.screenshot(
            path=str(Path(screenshot_dir) / "StatCore-V4-Mobile.png"), full_page=True
        )
        assert not errors and not blocked
    page.set_viewport_size({"width": 390, "height": 844})
    dock_opener = page.get_by_role("button", name="Open methods")
    dock_opener.click()
    expect(page.get_by_role("searchbox", name="Search methods")).to_be_focused()
    page.keyboard.press("Escape")
    expect(dock_opener).to_be_focused()
    dock_opener.click()
    click("Welch’s t-test")
    expect(page.locator(".inputs")).to_be_visible()
    expect(metrics).to_be_hidden()
    click("Run analysis")
    expect(metrics).to_contain_text("0.03377")
    expect(page.get_by_role("region", name="Analysis output")).to_be_focused()
    expect(page.locator(".inputs")).to_be_hidden()
    click("Show interpretation")
    expect(page.locator(".interpretation-rail")).to_be_visible()
    click("Indonesia")
    expect(page.locator(".insight p")).to_have_attribute("lang", "id")
    click("Open report")
    with page.expect_download() as event:
        click("Download Research report")
    assert "ttest.welch" in event.value.path().read_text()
    click("Open data")
    expect(page.locator(".inputs")).to_be_visible()
    page.get_by_role("textbox", name=re.compile("^Group A")).fill("1")
    click("Run analysis")
    expect(page.get_by_role("alert")).to_be_visible()
    expect(metrics).to_be_hidden()
    expect(page.locator(".inputs")).to_be_visible()
    click("Reset")
    click("Show results")
    expect(metrics).to_contain_text("0.03377")
    layout()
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
    opener = page.get_by_role("button", name="Toggle documentation menu")
    opener.click()
    expect(page.get_by_role("searchbox", name="Find a method")).to_be_focused()
    page.keyboard.press("Escape")
    expect(opener).to_be_focused()
    opener.click()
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
        f"Studio passed ({browser_name}): {method_count} methods, {len(widths)} widths, "
        "keyboard, reduced motion, CSV, missing values, exports, static GETs only"
    )
