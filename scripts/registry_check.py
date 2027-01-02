"""Verify an uploaded version by digest and replay the reference in a clean project."""

import base64
import hashlib
import json
import math
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

from release_assets import digest, names, require, verify
from release_numerics import check_122_numerics

REFERENCE = 0.03376928288476102
NPM_NAME = "@wauprianto/statcore"
NPM_METADATA_SECONDS = 300
PYTHON_REGISTRY_SECONDS = 300
NEW_METHODS = {
    "diagnostics.normality",
    "diagnostics.levene",
    "diagnostics.outliers",
    "diagnostics.vif",
    "spearman",
    "effect.hedges_g",
    "anova.posthoc_welch",
    "regression.linear_hc3",
    "regression.probit",
    "regression.poisson",
    "rank.mannwhitney_exact",
    "rank.wilcoxon_exact",
    "ci.median_exact",
    "ci.proportion_exact",
}


def check_new_methods(run_request, v):
    cases = json.loads(Path("tests/fixtures/reference.json").read_text(encoding="utf-8"))
    checked = set()
    for method, params, expected in cases:
        if method not in NEW_METHODS:
            continue
        result = run_request({"method": method, "params": params})
        require(result["status"] == "ok", f"{method}: result status")
        require(result["provenance"]["sdk"] == v, f"{method}: version")
        for path, target in expected.items():
            actual = result
            for component in path.split("."):
                actual = (
                    actual[int(component)] if isinstance(actual, list) else actual[component]
                )
            require(
                math.isclose(actual, target, rel_tol=1e-8, abs_tol=1e-10),
                f"{method}: {path} differs",
            )
        checked.add(method)
    require(checked == NEW_METHODS, "Missing new method verification")
    print(f"Replayed {len(checked)} new methods with numerical reference checks")


def check_numerics(run_request, v):
    constant = run_request({"method": "describe", "params": {"values": [0.1] * 6}})
    require(constant["status"] == "ok" and constant["provenance"]["sdk"] == v, "describe")
    details = constant["details"]
    require(details["variance"] == details["sampleSd"] == 0, "Constant sample variance")
    require(details["skew"] is details["excessKurtosis"] is None, "Constant sample shape")

    eps = 1e-7
    params = {"group_a": [-1, 0, 1], "group_b": [-1, eps, 1]}
    pearson = run_request({"method": "pearson", "params": params})
    require(pearson["status"] == "ok" and pearson["provenance"]["sdk"] == v, "pearson")
    expected = 2 * math.atan(eps / math.sqrt(3)) / math.pi
    require(math.isclose(pearson["pValue"], expected, rel_tol=1e-8), "Pearson tail")
    print("Verified zero variance and a nonzero Pearson tail")
    if tuple(map(int, v.split("."))) >= (1, 1, 3):
        offset = 10**16
        translated = run_request(
            {
                "method": "ttest.welch",
                "params": {
                    "group_a": [offset + x for x in (6, 4, 4, 2, 0, 2)],
                    "group_b": [offset + x for x in (8, 4, 4, 8, 6, 8)],
                },
            }
        )
        require(
            translated["status"] == "ok" and translated["provenance"]["sdk"] == v,
            "Welch translated status",
        )
        require(
            math.isclose(translated["estimate"]["value"], -10 / 3, rel_tol=1e-8),
            "Welch translated contrast",
        )
        require(
            translated["decision"] == "reject"
            and math.isclose(translated["pValue"], 0.017622417457291973, rel_tol=1e-8),
            "Welch translated decision",
        )
        tiny = run_request(
            {"method": "ci.mean", "params": {"values": [1e-170, 2e-170, 3e-170]}}
        )
        require(tiny["status"] == "ok" and tiny["provenance"]["sdk"] == v, "Tiny CI status")
        require(
            math.isclose(
                tiny["confidenceInterval"]["low"] / 1e-170, -0.484137711719546, rel_tol=1e-8
            )
            and math.isclose(
                tiny["confidenceInterval"]["high"] / 1e-170, 4.484137711719546, rel_tol=1e-8
            ),
            "Tiny CI bounds",
        )
        print("Verified translated Welch decision and scaled mean interval")
    if tuple(map(int, v.split("."))) >= (1, 2, 1):
        probit = run_request(
            {
                "method": "regression.probit",
                "params": {
                    "x": [[i] for i in range(-10, 11)],
                    "y": [0] * 10 + [1, 0] + [1] * 9,
                },
            }
        )
        require(
            probit["status"] == "ok" and probit["provenance"]["sdk"] == v,
            "Finite near-separated probit status",
        )
        residuals = probit["details"]["devianceResiduals"]
        for i, expected in (
            (0, -1.5095717425332857e-8),
            (10, 1.4530055145290581),
            (11, -1.4530055145290575),
            (20, 3.3600934645459555e-7),
        ):
            require(
                math.isclose(residuals[i], expected, rel_tol=1e-8, abs_tol=0),
                "Stable probit deviance residual",
            )
        print("Verified finite probit deviance residuals against independent score roots")


def query(url, timeout=20):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.load(response)


def _wait_registry(deadline, delay, reason):
    wait = min(delay, deadline - time.monotonic())
    if wait <= 0:
        raise TimeoutError(f"Python registry deadline reached: {reason}")
    print(f"Waiting {wait:g}s for Python registry ({reason})", flush=True)
    time.sleep(wait)
    return min(20, delay * 2)


def python_metadata(url, deadline=None):
    if deadline is None:
        deadline = time.monotonic() + PYTHON_REGISTRY_SECONDS
    delay, reason = 5, "metadata unavailable"
    while (remaining := deadline - time.monotonic()) > 0:
        try:
            return query(url, timeout=min(20, remaining))
        except urllib.error.HTTPError as error:
            if error.code not in (404, 429, 500, 502, 503, 504):
                raise
            reason = f"HTTP {error.code}"
            error.close()
        except (TimeoutError, urllib.error.URLError) as error:
            if not isinstance(getattr(error, "reason", error), TimeoutError):
                raise
            reason = "metadata request timed out"
        delay = _wait_registry(deadline, delay, reason)
    raise TimeoutError(f"Python registry deadline reached: {reason}")


def python_download(command, cwd, deadline):
    # Metadata can be visible before the simple index reflects the upload.
    # Retry only explicit version-not-found messages; never retry a digest
    # mismatch, authorization failure or arbitrary command failure.
    delay = 5
    while (remaining := deadline - time.monotonic()) > 0:
        proc = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, timeout=min(45, remaining)
        )
        print(proc.stdout, end="", flush=True)
        print(proc.stderr, end="", flush=True)
        if proc.returncode == 0:
            return
        permanent = any(
            pattern in proc.stderr.lower()
            for pattern in (
                "401 client error",
                "403 client error",
                "certificate verify failed",
                "sslerror",
            )
        )
        if permanent or not any(
            pattern in proc.stderr
            for pattern in (
                "No matching distribution found",
                "Could not find a version that satisfies",
            )
        ):
            proc.check_returncode()
        delay = _wait_registry(deadline, delay, "simple index has not listed the version")
    raise TimeoutError("Python registry deadline reached: simple index")


def npm_metadata(url, deadline, *, latest=None):
    """Wait for npm processing and tag propagation within one shared deadline."""
    delay = 5
    reason = "no time left for this request"
    while (remaining := deadline - time.monotonic()) > 0:
        try:
            data = query(url, timeout=min(20, remaining))
        except urllib.error.HTTPError as error:
            if error.code not in (404, 429, 500, 502, 503, 504):
                raise
            reason = f"HTTP {error.code}"
            error.close()
        except (TimeoutError, urllib.error.URLError) as error:
            if not isinstance(getattr(error, "reason", error), TimeoutError):
                raise
            reason = "request timed out"
        else:
            if latest is None:
                return data
            current = data.get("dist-tags", {}).get("latest")
            if current == latest:
                return data
            reason = f"expected latest={latest}, got {current!r}"

        wait = min(delay, deadline - time.monotonic())
        if wait <= 0:
            break
        print(f"Waiting {wait:g}s for {url} ({reason})", flush=True)
        time.sleep(wait)
        delay = min(20, delay * 2)
    raise TimeoutError(f"npm metadata deadline reached for {url}: {reason}")


def python_files(data, folder, v):
    files = names(v)[:2]
    actual = {p["filename"]: p["digests"]["sha256"] for p in data["urls"]}
    require(not any(p["yanked"] for p in data["urls"]), "Yanked file")
    require(actual == {f: digest(folder / f) for f in files}, "Registry files differ")


def python_smoke(index, folder, v, cwd):
    domain = {"testpypi": "test.pypi.org", "pypi": "pypi.org"}[index]
    deadline = time.monotonic() + PYTHON_REGISTRY_SECONDS
    data = python_metadata(f"https://{domain}/pypi/statcore-labs/{v}/json", deadline)
    python_files(data, folder, v)
    subprocess.run([sys.executable, "-m", "venv", "env"], cwd=cwd, check=True)
    bin_dir = cwd / "env/bin"
    pip = [str(bin_dir / "python"), "-m", "pip", "--isolated"]
    python_download(
        [
            *pip,
            "download",
            f"statcore-labs=={v}",
            "--index-url",
            f"https://{domain}/simple/",
            "--no-deps",
            "--no-cache-dir",
            "--only-binary=:all:",
            "--retries",
            "3",
        ],
        cwd,
        deadline,
    )
    wheel = names(v)[0]
    require(digest(cwd / wheel) == digest(folder / wheel), "Wheel mismatch")
    if v == "1.2.2":
        # The release workflow uses Ubuntu x86_64 CPython 3.12, the scope of
        # the reviewed wheel-hash lock. Do not fall back to unpinned wheels.
        subprocess.run([sys.executable, "scripts/check_ci_hashes.py"], check=True)
        subprocess.run(
            [
                *pip,
                "install",
                "--index-url",
                "https://pypi.org/simple/",
                "--require-hashes",
                "--only-binary=:all:",
                "-r",
                str(Path("requirements-ci-hashes.lock").resolve()),
            ],
            cwd=cwd,
            check=True,
        )
        subprocess.run([*pip, "install", "--no-index", "--no-deps", wheel], cwd=cwd, check=True)
    else:
        subprocess.run(
            [
                *pip,
                "install",
                "--index-url",
                "https://pypi.org/simple/",
                "--only-binary=:all:",
                wheel,
            ],
            cwd=cwd,
            check=True,
        )
    subprocess.run([*pip, "check"], cwd=cwd, check=True)
    raw = subprocess.check_output(
        [
            str(bin_dir / "statcore"),
            "run",
            "--input",
            str(Path("examples/request.json").resolve()),
        ],
        cwd=cwd,
    )

    def run_request(request):
        path = cwd / "request.json"
        path.write_text(json.dumps(request), encoding="utf-8")
        return json.loads(
            subprocess.check_output(
                [str(bin_dir / "statcore"), "run", "--input", str(path)], cwd=cwd
            )
        )

    check_new_methods(run_request, v)
    check_numerics(run_request, v)
    if v == "1.2.2":
        check_122_numerics(run_request, v)
    return json.loads(raw)


def check_npm_registry(v, sri):
    url = "https://registry.npmjs.org/" + NPM_NAME.replace("/", "%2f")
    # Leave the rest of the ten-minute job for installation and numerical tests.
    deadline = time.monotonic() + NPM_METADATA_SECONDS
    info = npm_metadata(f"{url}/{v}", deadline)
    require(info["name"] == NPM_NAME and info["version"] == v, "npm package identity mismatch")
    require(info["dist"]["integrity"] == sri, "npm integrity mismatch")
    npm_metadata(url, deadline, latest=v)


def js_smoke(folder, v, cwd):
    package = folder / names(v)[3]
    sri = "sha512-" + base64.b64encode(hashlib.sha512(package.read_bytes()).digest()).decode()
    check_npm_registry(v, sri)
    (cwd / "package.json").write_text('{"private":true,"type":"module"}', encoding="utf-8")
    subprocess.run(
        [
            "npm",
            "install",
            "--ignore-scripts",
            "--save-exact",
            "--cache",
            str(cwd / "npm-cache"),
            "--no-audit",
            "--no-fund",
            "--registry=https://registry.npmjs.org",
            f"{NPM_NAME}@{v}",
        ],
        cwd=cwd,
        check=True,
    )
    recorded = json.loads((cwd / "package-lock.json").read_text())["packages"][
        "node_modules/" + NPM_NAME
    ]
    require(recorded["version"] == v, "Installed version mismatch")
    require(recorded["integrity"] == sri, "Installed tarball mismatch")
    code = (
        'import {runRequest} from "@wauprianto/statcore";'
        'import {readFileSync} from "node:fs";'
        'console.log(JSON.stringify(runRequest(JSON.parse(readFileSync(0,"utf8")))))'
    )

    def run_request(request):
        return json.loads(
            subprocess.check_output(
                ["node", "--input-type=module", "-e", code],
                input=json.dumps(request).encode("utf-8"),
                cwd=cwd,
            )
        )

    check_new_methods(run_request, v)
    check_numerics(run_request, v)
    if v == "1.2.2":
        check_122_numerics(run_request, v)
    return run_request(json.loads(Path("examples/request.json").read_text(encoding="utf-8")))


def smoke(index, folder, tag):
    verify(folder, tag)
    v = tag[1:]
    with TemporaryDirectory() as work:
        if index == "npm":
            result = js_smoke(folder, v, Path(work))
        else:
            result = python_smoke(index, folder, v, Path(work))
        require(result["status"] == "ok" and result["decision"] == "reject", "Welch decision")
        require(result["provenance"]["sdk"] == v, "Installed SDK version")
        require(abs(result["pValue"] - REFERENCE) < 1e-10, "Welch p-value")
        print(index, v, "verified by digest and clean install", result["pValue"])


if __name__ == "__main__":
    smoke(sys.argv[1], Path(sys.argv[2]).resolve(), sys.argv[3])
