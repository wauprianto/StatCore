"""Install both distributions separately and exercise the installed SDK and CLI."""

import json
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

from cli_contract import run_cli_json
from release_assets import require, verify_python_metadata
from release_numerics import check_122_numerics

release_version = tomllib.loads(Path("packages/python/pyproject.toml").read_text())["project"][
    "version"
]
readme = Path("packages/python/README.md").read_text(encoding="utf-8")

for suffix in ("*.whl", "*.tar.gz"):
    (artifact,) = Path("dist").glob(suffix)
    if suffix == "*.whl":
        with ZipFile(artifact) as wheel:
            raw = wheel.read(f"statcore_labs-{release_version}.dist-info/METADATA")
    else:
        with tarfile.open(artifact) as source:
            entry = source.extractfile(f"statcore_labs-{release_version}/PKG-INFO")
            require(entry is not None, "Source package metadata")
            raw = entry.read()
    verify_python_metadata(BytesParser().parsebytes(raw), release_version, readme)
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "smoke"
        subprocess.run([sys.executable, "-m", "venv", str(dest)], check=True)
        bindir = dest / ("Scripts" if sys.platform == "win32" else "bin")
        python = str(bindir / "python")
        subprocess.run(
            [python, "-m", "pip", "install", str(artifact.resolve())], check=True, cwd=temp
        )
        subprocess.run([python, "-m", "pip", "check"], check=True, cwd=temp)
        output = subprocess.check_output(
            [
                str(bindir / "statcore"),
                "test",
                "welch",
                "--input",
                str(Path("examples/welch.json").resolve()),
            ],
            cwd=temp,
        )
        result = json.loads(output)
        if abs(result["pValue"] - 0.03376928288476102) > 1e-10:
            raise SystemExit("Installed CLI failed reference test")
        bayes = Path(temp) / "bayes.json"
        bayes.write_text('{"k":3,"n":10}', encoding="utf-8")
        posterior = json.loads(
            subprocess.check_output(
                [
                    str(bindir / "statcore"),
                    "test",
                    "bayes.beta_binomial",
                    "--input",
                    str(bayes),
                ],
                cwd=temp,
            )
        )
        if posterior["status"] != "ok" or abs(posterior["estimate"]["value"] - 1 / 3) > 1e-10:
            raise SystemExit("Installed V3 CLI failed posterior reference test")
        subprocess.run(
            [python, str(Path("examples/adapter.py").resolve())], cwd=temp, check=True
        )
        replay = json.loads(
            subprocess.check_output(
                [
                    str(bindir / "statcore"),
                    "run",
                    "--input",
                    str(Path("examples/request.json").resolve()),
                ],
                cwd=temp,
            )
        )
        if replay != result:
            raise SystemExit("Replay changed the reference analysis")

        def run_installed(request):
            request_file = Path(temp) / "boundary.json"
            request_file.write_text(json.dumps(request, allow_nan=False), encoding="utf-8")
            return run_cli_json(bindir / "statcore", request_file, Path(temp))

        if release_version == "1.2.3":
            check_122_numerics(run_installed, release_version)
        print("verified", artifact)
