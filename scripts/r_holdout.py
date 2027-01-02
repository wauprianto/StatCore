"""Compare independent public-data/synthetic holdout requests in three SDKs."""

import json
import subprocess
import tempfile
from pathlib import Path

from compare_results import compare
from jsonschema import Draft202012Validator
from r_holdout_cases import build_cases
from statcore_labs import __version__, run_request

root = Path(__file__).resolve().parents[1]
requests = build_cases(root)
assert len(requests) == 74
schema = json.loads((root / "packages/contracts/schemas/result-v1.json").read_text())
validator = Draft202012Validator(schema)
payload = json.dumps(requests, allow_nan=False)

python = [dict(run_request(x)) for x in requests]
js = json.loads(
    subprocess.check_output(
        ["node", "scripts/reference_runner.mjs"], input=payload, text=True, cwd=root
    )
)["results"]
with tempfile.TemporaryDirectory() as directory:
    request_path = Path(directory) / "holdout.json"
    request_path.write_text(payload, encoding="utf-8")
    r = json.loads(
        subprocess.check_output(
            ["Rscript", "--vanilla", "scripts/r-holdout.R", str(request_path)],
            text=True,
            cwd=root,
        )
    )

assert len(python) == len(js) == len(r) == len(requests)
successful = 0
for i, (x, y, z) in enumerate(zip(python, js, r, strict=True)):
    for obj in (x, y, z):
        validator.validate(obj)
    assert x["provenance"]["sdk"] == y["provenance"]["sdk"] == __version__
    assert z["provenance"]["runtime"] == "r"
    assert z["provenance"]["contractSdk"] == __version__
    assert z["provenance"]["reference"] == x["provenance"]["reference"]
    assert z["provenance"]["sdk"] == "0.3.0"

    def fields(obj):
        return {k: v for k, v in obj.items() if k != "provenance"}

    compare(fields(x), fields(y), f"holdout.{i}.{x['method']}")
    compare(fields(x), fields(z), f"holdout.{i}.{x['method']}")
    successful += x["status"] == "ok"

print(
    f"Three-SDK holdout passed: {len(requests)} requests, "
    f"{successful} successful results, {len(requests) - successful} explicit errors; "
    f"{len(requests) * 3} schema validations; "
    f"R {r[0]['provenance']['rVersion']}, Python/TypeScript {__version__}."
)
