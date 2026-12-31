"""Regression checks for release validation, with no credentials or network."""

import io
import json
import subprocess
import unittest
from email.parser import BytesParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from check_sarif import review
from registry_check import (
    NEW_METHODS,
    NPM_METADATA_SECONDS,
    NPM_NAME,
    PYTHON_REGISTRY_SECONDS,
    check_new_methods,
    check_npm_registry,
    check_numerics,
    python_download,
    python_files,
    python_metadata,
)
from release_assets import (
    check_parity,
    compare_manifest,
    digest,
    names,
    verify,
    verify_python_metadata,
    version,
)


class RegistryPolling(unittest.TestCase):
    def setUp(self):
        self.v = version()
        self.info = {"name": NPM_NAME, "version": self.v, "dist": {"integrity": "expected"}}
        self.tags = {"dist-tags": {"latest": self.v}}
        self.elapsed = 0
        self.clock = self.enterContext(patch("registry_check.time"))
        self.clock.monotonic.side_effect = lambda: self.elapsed
        self.clock.sleep.side_effect = self.advance
        self.open = self.enterContext(patch("registry_check.urllib.request.urlopen"))
        self.enterContext(patch("registry_check.print"))

    def advance(self, seconds):
        self.assertGreater(seconds, 0)
        self.elapsed += seconds

    @staticmethod
    def response(data):
        return io.BytesIO(json.dumps(data).encode())

    def delayed_registry(self, url, timeout):
        # The 1.1.1 verification started about 145 seconds before npm listed it.
        if url.endswith("/" + self.v):
            if self.elapsed < 145:
                raise HTTPError(url, 404, "Pending", {}, None)
            return self.response(self.info)
        if self.elapsed < self.latest_at:
            return self.response({"dist-tags": {"latest": "1.0.0"}})
        return self.response(self.tags)

    def test_delayed_version_then_stale_latest(self):
        self.latest_at = 180
        self.open.side_effect = self.delayed_registry
        check_npm_registry(self.v, "expected")
        self.assertGreaterEqual(self.elapsed, self.latest_at)
        self.assertLess(self.elapsed, NPM_METADATA_SECONDS)

    def test_transient_errors_and_missing_tag_recover(self):
        self.open.side_effect = [
            HTTPError("url", 429, "Busy", {}, None),
            HTTPError("url", 503, "Busy", {}, None),
            TimeoutError(),
            URLError(TimeoutError()),
            self.response(self.info),
            self.response({"dist-tags": {}}),
            self.response(self.tags),
        ]
        check_npm_registry(self.v, "expected")
        self.assertEqual(self.clock.sleep.call_count, 5)

    def test_persistent_404_stops_at_deadline(self):
        def missing(url, timeout):
            self.assertLessEqual(timeout, min(20, NPM_METADATA_SECONDS - self.elapsed))
            raise HTTPError(url, 404, "Not found", {}, None)

        self.open.side_effect = missing
        with self.assertRaisesRegex(TimeoutError, "HTTP 404"):
            check_npm_registry(self.v, "expected")
        self.assertEqual(self.elapsed, NPM_METADATA_SECONDS)

    def test_latest_cannot_restart_the_deadline(self):
        self.latest_at = NPM_METADATA_SECONDS + 1
        self.open.side_effect = self.delayed_registry
        with self.assertRaisesRegex(TimeoutError, "expected latest="):
            check_npm_registry(self.v, "expected")
        self.assertEqual(self.elapsed, NPM_METADATA_SECONDS)

    def test_permanent_errors_fail_immediately(self):
        for error in (HTTPError("url", 403, "Forbidden", {}, None), URLError("bad TLS")):
            with self.subTest(error=error):
                self.open.side_effect = error
                with self.assertRaises(type(error)):
                    check_npm_registry(self.v, "expected")
        self.clock.sleep.assert_not_called()

    def test_identity_and_integrity_mismatch_are_never_retried(self):
        self.open.side_effect = [
            self.response(dict(self.info, version="0.0.0")),
            self.response(self.info),
        ]
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            check_npm_registry(self.v, "expected")
        with self.assertRaisesRegex(ValueError, "integrity mismatch"):
            check_npm_registry(self.v, "different")
        self.clock.sleep.assert_not_called()
        self.assertEqual(self.open.call_count, 2)

    def test_python_metadata_404_is_bounded(self):
        self.open.side_effect = HTTPError("url", 404, "Not found", {}, None)
        with self.assertRaisesRegex(TimeoutError, "HTTP 404"):
            python_metadata("url")
        self.assertEqual(self.elapsed, PYTHON_REGISTRY_SECONDS)

    def test_python_metadata_then_simple_index_lag(self):
        self.open.side_effect = [
            HTTPError("url", 404, "Not found", {}, None),
            self.response({"urls": []}),
        ]
        deadline = self.elapsed + PYTHON_REGISTRY_SECONDS
        python_metadata("url", deadline)
        wait = subprocess.CompletedProcess(["pip"], 1, "", "No matching distribution found")
        good = subprocess.CompletedProcess(["pip"], 0, "Downloaded", "")
        with patch("registry_check.subprocess.run", side_effect=[wait, wait, good]) as run:
            python_download(["pip", "download"], Path("."), deadline)
            self.assertEqual(run.call_count, 3)
        self.assertEqual(self.elapsed, 20)

    def test_python_download_non_propagation_error_fails_immediately(self):
        denied = subprocess.CompletedProcess(
            ["pip"], 1, "", "403 Client Error: Forbidden\nNo matching distribution found"
        )
        with patch("registry_check.subprocess.run", return_value=denied):
            with self.assertRaises(subprocess.CalledProcessError):
                python_download(
                    ["pip", "download"], Path("."), self.elapsed + PYTHON_REGISTRY_SECONDS
                )
        self.assertEqual(self.elapsed, 0)

    def test_python_download_uses_remaining_deadline(self):
        self.elapsed = PYTHON_REGISTRY_SECONDS - 1
        pending = subprocess.CompletedProcess(["pip"], 1, "", "No matching distribution found")
        with patch("registry_check.subprocess.run", return_value=pending) as run:
            with self.assertRaisesRegex(TimeoutError, "simple index"):
                python_download(["pip", "download"], Path("."), PYTHON_REGISTRY_SECONDS)
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.kwargs["timeout"], 1)
        self.assertEqual(self.elapsed, PYTHON_REGISTRY_SECONDS)


class LaunchChecks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.version = version()

    def test_manifest_requires_exact_paths_and_digests(self):
        path = self.root / "test.whl"
        path.write_bytes(b"verified")
        file = self.root / "SHA256SUMS"
        entry = f"{digest(path)}  test.whl\n"
        expected = {path.name: path}
        file.write_text(entry)
        compare_manifest(file, expected)
        for invalid in ("", entry + entry, entry.replace("test.whl", "other.whl")):
            file.write_text(invalid)
            with self.assertRaises(ValueError):
                compare_manifest(file, expected)
        file.write_text(entry)
        path.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            compare_manifest(file, expected)

    def test_python_metadata_requires_exact_readme_and_markdown(self):
        raw = (
            f"Name: statcore-labs\nVersion: {self.version}\n"
            "Description-Content-Type: text/markdown\n\n# Example\n"
        )
        verify_python_metadata(
            BytesParser().parsebytes(raw.encode()), self.version, "# Example"
        )
        for broken in (
            raw.replace("text/markdown", "text/plain"),
            raw.replace("statcore-labs", "other"),
            raw.replace("# Example", "# Stale documentation"),
        ):
            with self.assertRaises(ValueError):
                verify_python_metadata(
                    BytesParser().parsebytes(broken.encode()), self.version, "# Example"
                )

    def test_tag_and_file_set(self):
        with self.assertRaisesRegex(ValueError, "Tag"):
            verify(self.root, "v0.0.0")
        with self.assertRaisesRegex(ValueError, "files"):
            verify(self.root, "v" + self.version)

    def test_parity_requires_full_counts_and_method_coverage(self):
        def report(n):
            return {
                "python": self.version,
                "typescript": self.version,
                "schema": "1.0",
                "cases": n,
                "byMethod": {"describe": n - 1, "pearson": 1},
                "status": {"ok": n},
            }

        methods = {"describe", "pearson"}
        check_parity(report(567), methods, self.version)
        with self.assertRaisesRegex(ValueError, "Incomplete comparisons"):
            check_parity(report(566), methods, self.version)
        for n, reason in [(0, "method coverage"), (2, "Method totals")]:
            results = report(567)
            results["byMethod"]["pearson"] = n
            with self.assertRaisesRegex(ValueError, reason):
                check_parity(results, methods, self.version)

    def test_both_python_archives_must_match(self):
        data = {"urls": []}
        for name in names(self.version)[:2]:
            path = self.root / name
            path.write_bytes(name.encode())
            data["urls"].append(
                {"filename": name, "digests": {"sha256": digest(path)}, "yanked": False}
            )
        python_files(data, self.root, self.version)
        data["urls"][0]["yanked"] = True
        with self.assertRaises(ValueError):
            python_files(data, self.root, self.version)
        data["urls"][0]["yanked"] = False
        data["urls"].pop()
        with self.assertRaises(ValueError):
            python_files(data, self.root, self.version)

    def test_registry_checks_all_new_methods_and_rejects_wrong_result(self):
        cases = json.loads(Path("tests/fixtures/reference.json").read_text())
        expected = {method: values for method, _, values in cases if method in NEW_METHODS}

        def simulated(request):
            result = {"status": "ok", "provenance": {"sdk": self.version}}
            for key, value in expected[request["method"]].items():
                current = result
                parts = key.split(".")
                for part in parts[:-1]:
                    current = current.setdefault(part, {})
                current[parts[-1]] = value
            return result

        check_new_methods(simulated, self.version)

        def broken(request):
            result = simulated(request)
            if request["method"] == "spearman":
                result["pValue"] = 0.99
            return result

        with self.assertRaisesRegex(ValueError, "spearman: pValue differs"):
            check_new_methods(broken, self.version)

    def test_registry_rejects_rounding_regressions(self):
        details = {"variance": 0, "sampleSd": 0, "skew": None, "excessKurtosis": None}
        pearson = {"pValue": 3.67552596947861e-8}

        def run(request):
            fields = {
                "describe": {"details": details},
                "pearson": pearson,
                "ttest.welch": {
                    "estimate": {"value": -10 / 3},
                    "decision": "reject",
                    "pValue": 0.017622417457291973,
                },
                "ci.mean": {
                    "confidenceInterval": {
                        "low": -0.484137711719546e-170,
                        "high": 4.484137711719546e-170,
                    }
                },
            }[request["method"]]
            return {"status": "ok", "provenance": {"sdk": self.version}, **fields}

        check_numerics(run, self.version)
        details["variance"] = 1.93e-34
        with self.assertRaisesRegex(ValueError, "Constant sample variance"):
            check_numerics(run, self.version)
        details["variance"] = 0
        pearson["pValue"] = 0
        with self.assertRaisesRegex(ValueError, "Pearson tail"):
            check_numerics(run, self.version)

    def test_sarif_must_be_complete_and_reviewed(self):
        with self.assertRaises(ValueError):
            review(self.root)
        report = self.root / "report.sarif"
        for run in ({"results": [{}]}, {"invocations": [{"executionSuccessful": False}]}):
            report.write_text(json.dumps({"runs": [run]}))
            with self.assertRaises(ValueError):
                review(self.root)
        report.write_text(json.dumps({"runs": [{"results": []}]}))
        review(self.root)


if __name__ == "__main__":
    unittest.main()
