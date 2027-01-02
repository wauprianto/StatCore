"""Verify the installed CLI exit/status contract without allowing unexpected failures."""

import json
import subprocess

from release_assets import require


def run_cli_json(cli, path, cwd):
    completed = subprocess.run(
        [str(cli), "run", "--input", str(path)],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    if completed.returncode not in (0, 2):
        completed.check_returncode()
    result = json.loads(completed.stdout)
    require(isinstance(result, dict), "CLI result is not a JSON object")
    status = result.get("status")
    require(status in ("ok", "invalid"), "Unexpected CLI result status")
    require(completed.returncode == (0 if status == "ok" else 2), "CLI exit/status mismatch")
    return result
