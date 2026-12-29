"""Install both distributions separately and exercise the installed SDK and CLI."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

for suffix in ("*.whl", "*.tar.gz"):
    (artifact,) = Path("dist").glob(suffix)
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
        print("verified", artifact)
