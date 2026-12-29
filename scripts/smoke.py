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
        print("verified", artifact)
