"""Enforce the masterplan's separate line and branch thresholds."""

import json
from pathlib import Path

totals = json.loads(Path("coverage.json").read_text())["totals"]
for label, hit, total, target in (
    ("line", "covered_lines", "num_statements", 0.9),
    ("branch", "covered_branches", "num_branches", 0.85),
):
    fraction = totals[hit] / totals[total]
    print(f"{label} coverage: {fraction:.2%}")
    if fraction < target:
        raise SystemExit("Coverage below threshold")
