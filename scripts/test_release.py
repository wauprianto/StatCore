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
from cli_contract import run_cli_json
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
from release_gate import authorize
from release_numerics import candidate_cases, check_122_numerics


class CLIExitContract(unittest.TestCase):
    def test_expected_invalid_results_are_not_process_failures(self):
        for code, status in ((0, "ok"), (2, "invalid")):
            with (
                self.subTest(code=code, status=status),
                patch("cli_contract.subprocess.run") as run,
            ):
                run.return_value = subprocess.CompletedProcess(
                    [], code, json.dumps({"status": status}), ""
                )
                self.assertEqual(
                    run_cli_json("statcore", "request.json", "."), {"status": status}
                )

    def test_exit_status_mismatch_or_malformed_response_fails_closed(self):
        for code, payload, error in (
            (0, '{"status":"invalid"}', ValueError),
            (2, '{"status":"ok"}', ValueError),
            (2, "invalid json", ValueError),
            (2, "[]", ValueError),
            (2, '{"status":"error"}', ValueError),
            (1, '{"status":"invalid"}', subprocess.CalledProcessError),
            (-9, '{"status":"invalid"}', subprocess.CalledProcessError),
        ):
            with (
                self.subTest(code=code, payload=payload),
                patch("cli_contract.subprocess.run") as run,
            ):
                run.return_value = subprocess.CompletedProcess([], code, payload, "")
                with self.assertRaises(error):
                    run_cli_json("statcore", "request.json", ".")


class DispatchAuthorization(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.manifest = "b" * 64
        self.context = {
            "GITHUB_REPOSITORY": "wauprianto/StatCore",
            "GITHUB_ACTOR": "wauprianto",
            "GITHUB_TRIGGERING_ACTOR": "wauprianto",
            "GITHUB_EVENT_NAME": "workflow_dispatch",
            "GITHUB_REF": "refs/heads/main",
            "GITHUB_SHA": self.sha,
        }

    def test_github_requires_exact_commit_manifest_and_owner_dispatch(self):
        authorize("github", self.sha, self.manifest, self.context)
        invalid = {
            "GITHUB_REPOSITORY": "fork/StatCore",
            "GITHUB_ACTOR": "github-actions[bot]",
            "GITHUB_TRIGGERING_ACTOR": "someone-else",
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_REF": "refs/heads/codex/release",
            "GITHUB_SHA": "c" * 40,
        }
        for key, value in invalid.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                authorize("github", self.sha, self.manifest, dict(self.context, **{key: value}))
        for commit, manifest in (
            ("main", self.manifest),
            (self.sha, ""),
            (self.sha, "g" * 64),
            (self.sha, "b" * 63),
        ):
            with self.assertRaises(ValueError):
                authorize("github", commit, manifest, self.context)
        with self.assertRaises(ValueError):
            authorize("github", self.sha, self.manifest, self.context, "pypi")

    def test_registry_only_accepts_approved_exact_tag_and_destinations(self):
        tagged = dict(self.context, GITHUB_REF="refs/tags/v1.2.3")
        for destination in ("testpypi", "pypi", "npm"):
            authorize("registry", self.sha, self.manifest, tagged, destination)
        for ref in (
            "refs/heads/main",
            "refs/tags/v1.2.0",
            "refs/tags/v1.2.1",
            "refs/tags/v1.2.2",
            "refs/tags/v1.2.4",
        ):
            with self.assertRaises(ValueError):
                authorize(
                    "registry", self.sha, self.manifest, dict(tagged, GITHUB_REF=ref), "pypi"
                )
        for destination in ("", "studio", "https://other.example/"):
            with self.assertRaises(ValueError):
                authorize("registry", self.sha, self.manifest, tagged, destination)
        with self.assertRaises(ValueError):
            authorize("registry", "c" * 40, self.manifest, tagged, "pypi")


class WorkflowSeparation(unittest.TestCase):
    def test_release_workflows_are_explicit_and_never_auto_dispatch(self):
        paths = Path(".github/workflows")
        release = (paths / "release-github.yml").read_text(encoding="utf-8")
        self.assertIn("default: verify", release)
        self.assertEqual(release.count("if: inputs.mode == 'release'"), 2)
        self.assertIn("needs: [assemble, attest]", release)
        self.assertIn("gh attestation verify", release)
        self.assertIn("create-storage-record: false", release)
        self.assertNotIn("npm publish", release)
        self.assertNotIn("gh-action-pypi-publish@", release)
        for name in ("release-github.yml", "release-python.yml", "release-npm.yml"):
            text = (paths / name).read_text(encoding="utf-8")
            events = text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
            self.assertTrue(events.startswith("  workflow_dispatch:"))
            self.assertEqual(
                [
                    line
                    for line in events.splitlines()
                    if line.startswith("  ") and not line.startswith("    ")
                ],
                ["  workflow_dispatch:"],
            )
            self.assertNotIn("gh workflow run", text)
            self.assertNotIn("actions: write", text)
        for name in ("release-python.yml", "release-npm.yml"):
            text = (paths / name).read_text(encoding="utf-8")
            self.assertIn("refs/tags/v1.2.3", text)
            self.assertIn("needs: release_files", text)
            self.assertIn("./.github/workflows/verify-bundle.yml", text)
            self.assertIn("./.github/workflows/verify-registry.yml", text)
            self.assertIn("environment:", text)
            self.assertNotIn("contents: write", text)
        verify = (paths / "verify-bundle.yml").read_text(encoding="utf-8")
        self.assertIn("gh attestation verify", verify)
        self.assertIn("python scripts/registry_check.py testpypi bundle v1.2.3", verify)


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
        residuals = [0] * 21
        for i, expected in (
            (0, -1.5095717425332857e-8),
            (10, 1.4530055145290581),
            (11, -1.4530055145290575),
            (20, 3.3600934645459555e-7),
        ):
            residuals[i] = expected

        def run(request):
            fields = {
                "describe": {"details": details},
                "pearson": pearson,
                "regression.probit": {"details": {"devianceResiduals": residuals}},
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
        if tuple(map(int, self.version.split("."))) >= (1, 2, 1):
            old_value = residuals[0]
            residuals[0] = -1.4901161193847656e-8
            with self.assertRaisesRegex(ValueError, "Stable probit"):
                check_numerics(run, self.version)
            residuals[0] = old_value
        details["variance"] = 1.93e-34
        with self.assertRaisesRegex(ValueError, "Constant sample variance"):
            check_numerics(run, self.version)
        details["variance"] = 0
        pearson["pValue"] = 0
        with self.assertRaisesRegex(ValueError, "Pearson tail"):
            check_numerics(run, self.version)

    def test_candidate_boundary_replay_rejects_old_defect_outputs(self):
        expected = {
            json.dumps({"method": method, "params": params}, sort_keys=True): values
            for method, params, values in candidate_cases()
        }

        def simulated(request):
            values = expected[json.dumps(request, sort_keys=True)]
            result = {
                "status": "invalid" if "error.code" in values else "ok",
                "provenance": {"sdk": "1.2.3"},
            }
            for key, value in values.items():
                current = result
                parts = key.split(".")
                for part in parts[:-1]:
                    current = current.setdefault(part, {})
                current[parts[-1]] = value
            return result

        check_122_numerics(simulated, "1.2.3")
        for method, field, bad_value in (
            ("ztest.one", "decision", "fail_to_reject"),
            ("ztest.two", "pValue", 0.07),
            ("ci.wilson", "confidenceInterval.low", 0),
            ("distribution", "estimate.value", 0),
            ("rank.wilcoxon", "status", "ok"),
        ):

            def broken(request):
                result = simulated(request)
                if request["method"] == method and (
                    result["status"] == "ok" or field == "status"
                ):
                    current = result
                    parts = field.split(".")
                    for part in parts[:-1]:
                        current = current[part]
                    current[parts[-1]] = bad_value
                return result

            with self.subTest(method=method, field=field), self.assertRaises(ValueError):
                check_122_numerics(broken, "1.2.3")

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
