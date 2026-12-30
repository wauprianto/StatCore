"""Run an exploratory, fully local analysis against a fixed CC0 dataset."""

import csv
import hashlib
import json
from pathlib import Path

from statcore_labs import analyze

path = Path(__file__).with_name("research-penguins.csv")
digest = hashlib.sha256(path.read_bytes()).hexdigest()
expected = "f204db2c753b0937caac3cb35258562c14f073e4bbc76be24b4c51ce22767a93"  # pragma: allowlist secret
if digest != expected:
    raise ValueError("Unexpected dataset checksum; inspect changes before analysis")

with path.open(encoding="utf-8", newline="") as stream:
    raw = list(csv.DictReader(stream))

columns = ("bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g")
# Explicit listwise deletion for these four variables only, across all species.
rows = [row for row in raw if all(row[col] not in ("", "NA") for col in columns)]
names = ("Adelie", "Chinstrap", "Gentoo")
groups = [
    [float(row["body_mass_g"]) for row in rows if row["species"] == name] for name in names
]
adelie = [row for row in rows if row["species"] == "Adelie"]
x = [[float(row[col]) for col in columns[:3]] for row in adelie]
y = [float(row["body_mass_g"]) for row in adelie]

cases = {
    "normality_adelie_mass": ("diagnostics.normality", {"values": y}),
    "variance_by_species": ("diagnostics.levene", {"groups": groups}),
    "outlier_adelie_mass": ("diagnostics.outliers", {"values": y}),
    "vif_adelie_predictors": ("diagnostics.vif", {"x": x}),
    "rank_flipper_and_mass": ("spearman", {"group_a": [row[2] for row in x], "group_b": y}),
    "effect_adelie_vs_chinstrap": (
        "effect.hedges_g",
        {"group_a": groups[0], "group_b": groups[1]},
    ),
    "omnibus_welch": ("anova.welch", {"groups": groups}),
    "pairwise_welch_holm": ("anova.posthoc_welch", {"groups": groups}),
    "hc3_adelie_mass": ("regression.linear_hc3", {"x": x, "y": y}),
}

results = {}
for label, (method, params) in cases.items():
    result = analyze(method, **params)
    if result["status"] != "ok":
        raise RuntimeError(f"{label}: {result['error']}")
    results[label] = {"method": method, "parameters": params, "result": result}

print(
    json.dumps(
        {
            "dataset": path.name,
            "sha256": digest,
            "license": "CC0-1.0",
            "observations_original": len(raw),
            "observations_included": len(rows),
            "observations_excluded": len(raw) - len(rows),
            "complete_case_columns": columns,
            "group_order": names,
            "group_sizes": [len(g) for g in groups],
            "alpha": 0.05,
            "purpose": "Exploratory observational analysis; no causal conclusion",
            "analyses": results,
        },
        indent=2,
        allow_nan=False,
    )
)
