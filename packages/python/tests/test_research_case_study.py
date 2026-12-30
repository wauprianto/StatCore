"""Replay the public CC0 case study against frozen independent base R numbers."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


def test_penguins_reference():
    report = json.loads(
        subprocess.check_output(
            [sys.executable, str(ROOT / "examples/research-penguins.py")],
            cwd=ROOT,
            text=True,
        )
    )
    reference = json.loads(
        (ROOT / "tests/fixtures/penguins-r-reference.json").read_text(encoding="utf8")
    )
    assert report["dataset"] == reference["dataset"]
    # The case-study runner verifies the snapshot digest before analysis.
    assert report["observations_original"] == 344
    assert report["observations_included"] == 342
    assert report["group_sizes"] == [151, 68, 123]
    results = {key: value["result"] for key, value in report["analyses"].items()}
    assert len(results) == 9
    assert all(r["status"] == "ok" for r in results.values())
    pairs = results["pairwise_welch_holm"]["details"]["pairwise"]
    outliers = results["outlier_adelie_mass"]["details"]
    spearman = results["rank_flipper_and_mass"]
    coefficients = results["hc3_adelie_mass"]["details"]["coefficients"]
    predictors = results["vif_adelie_predictors"]["details"]["predictors"]
    values = [
        results["variance_by_species"]["statistic"],
        results["omnibus_welch"]["statistic"],
        *(pair["pValue"] for pair in pairs),
        *(pair["adjustedPValue"] for pair in pairs),
        outliers["lowerFence"],
        outliers["upperFence"],
        spearman["statistic"],
        spearman["pValue"],
        *(predictor["vif"] for predictor in predictors),
        *(coefficient["estimate"] for coefficient in coefficients),
        *(coefficient["se"] for coefficient in coefficients),
    ]
    # Use a small absolute floor so extreme-tail probabilities are checked too.
    assert values == pytest.approx(reference["values"], rel=1e-8, abs=1e-100)
