"""Check source links, release metadata and runnable SDK examples without a network."""

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from statcore_labs import __version__


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


version = read("packages/typescript/package.json")["version"]
assert version.replace("-rc.", "rc") == __version__
assert (
    tomllib.loads(Path("packages/python/pyproject.toml").read_text())["project"]["version"]
    == __version__
)
assert read("apps/playground/package.json")["dependencies"]["@wauprianto/statcore"] == version
assert read("package.json")["version"] == version
assert version in Path("CITATION.cff").read_text()
assert version in Path("CHANGELOG.md").read_text()
assert version == read("apps/playground/package.json")["version"]
for package in ("", "packages/typescript", "apps/playground"):
    assert read("package-lock.json")["packages"][package]["version"] == version
assert f"v{version}" in Path("apps/playground/src/docs.tsx").read_text()
assert f'sdk: "{version}"' in Path("packages/typescript/src/index.ts").read_text()
assert Path("apps/playground/dist/docs/v1/index.html").is_file()
paths = [
    *Path(".").glob("*.md"),
    *Path("docs").rglob("*.md"),
    *Path("packages").glob("*/README.md"),
]
checked = 0
with TemporaryDirectory(dir=".") as out:
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if not target.startswith(("https://", "http://", "#")):
                assert (path.parent / target.split("#")[0]).exists(), (path, target)
        for lang, body in re.findall(
            r"^```(python|ts|typescript)\n(.*?)^```", text, re.M | re.S
        ):
            if lang == "python":
                subprocess.run(
                    [sys.executable, "-c", body], check=True, stdout=subprocess.DEVNULL
                )
            else:
                script = Path(out) / f"example-{checked}.mts"
                script.write_text(body, encoding="utf-8")
                subprocess.run(["node", str(script)], check=True, stdout=subprocess.DEVNULL)
            checked += 1

    # Keep the teaching notebook reproducible without installing Jupyter in CI.
    # Execute only the checked-in code cells, in order, in a disposable script.
    notebook = read("examples/teaching-quickstart.ipynb")
    assert notebook["nbformat"] == 4
    cells = notebook["cells"]
    assert len({cell["id"] for cell in cells}) == len(cells)
    teaching_cells = [cell for cell in cells if cell["cell_type"] == "code"]
    assert teaching_cells
    assert all(
        cell["execution_count"] is None and not cell["outputs"] for cell in teaching_cells
    ), "Commit the teaching notebook without stored outputs"
    teaching_script = Path(out) / "teaching-notebook.py"
    teaching_script.write_text(
        "\n\n".join("".join(cell["source"]) for cell in teaching_cells),
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, str(teaching_script)], check=True, stdout=subprocess.DEVNULL
    )
    checked += 1
assert checked >= 5
print(
    f"Validated local links in {len(paths)} documents and ran {checked} examples for {version}"
)
