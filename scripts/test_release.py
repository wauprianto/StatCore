"""Regression checks for release validation, with no credentials or network."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from check_sarif import review
from registry_check import NEW_METHODS, check_new_methods, python_files
from release_assets import compare_manifest, digest, names, verify, version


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

    def test_tag_and_file_set(self):
        with self.assertRaisesRegex(ValueError, "Tag"):
            verify(self.root, "v0.0.0")
        with self.assertRaisesRegex(ValueError, "files"):
            verify(self.root, "v" + self.version)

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
            result = {"status": "ok", "provenance": {"sdk": "1.1.0"}}
            for key, value in expected[request["method"]].items():
                current = result
                parts = key.split(".")
                for part in parts[:-1]:
                    current = current.setdefault(part, {})
                current[parts[-1]] = value
            return result

        check_new_methods(simulated, "1.1.0")

        def broken(request):
            result = simulated(request)
            if request["method"] == "spearman":
                result["pValue"] = 0.99
            return result

        with self.assertRaisesRegex(ValueError, "spearman: pValue differs"):
            check_new_methods(broken, "1.1.0")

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
