import hashlib
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from statcore_labs import analyze, create_adapter, run_request
from statcore_labs.cli import main

ROOT = Path(__file__).resolve().parents[3]


def test_cli_replay(capsys, tmp_path):
    assert main(["run", "--input", str(ROOT / "examples/request.json")]) == 0
    assert json.loads(capsys.readouterr().out)["pValue"] == pytest.approx(0.03376928288476102)
    f = tmp_path / "params.json"
    f.write_text('{"method":"describe","params":{"values":[1],"values":[2]}}')
    assert main(["run", "--input", str(f)]) == 2
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "DUPLICATE_FIELD"


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        {"method": "describe", "params": None},
        {"method": "describe", "params": {"method": "describe"}},
        {"method": 42, "params": {}},
        {"method": "describe", "params": {}, "extra": 0},
    ],
)
def test_bad_request(data):
    assert run_request(data)["error"]["code"] == "INVALID_INPUT_OR_RANGE"


def test_local_adapter():
    mean = create_adapter(
        lambda rows: {"method": "describe", "params": {"values": [x["v"] for x in rows]}}
    )
    assert mean([{"v": 2}, {"v": 4}]) == analyze("describe", values=[2, 4])
    with pytest.raises(KeyError):
        mean([{"secret": 42}])
    with pytest.raises(TypeError):
        create_adapter(None)
    assert run_request({"method": "local.unknown", "params": {}})["status"] == "unsupported"


# Frozen 1.0 and 1.1.3 schemas are both preserved for older consumers.
V11_ADDITIONS = {
    "anova.posthoc_welch",
    "diagnostics.levene",
    "diagnostics.normality",
    "diagnostics.outliers",
    "diagnostics.vif",
    "effect.hedges_g",
    "regression.linear_hc3",
    "spearman",
}
V12_ADDITIONS = {
    "rank.mannwhitney_exact",
    "rank.wilcoxon_exact",
    "ci.median_exact",
    "ci.proportion_exact",
    "regression.probit",
    "regression.poisson",
}


# The R candidate is an additive provenance variant. Its exact structure is
# asserted before projecting it out for the historical digest tests below.
R_PROVENANCE = {
    "additionalProperties": False,
    "properties": {
        "sdk": {"type": "string"},
        "runtime": {"const": "r"},
        "rVersion": {"type": "string"},
        "contractSdk": {"type": "string"},
        "reference": {"type": "string"},
    },
    "required": ["sdk", "runtime", "rVersion", "contractSdk", "reference"],
    "type": "object",
}


def test_r_provenance_additive_and_strict():
    schema = json.loads((ROOT / "packages/contracts/schemas/result-v1.json").read_text())
    variants = schema["properties"]["provenance"]["oneOf"]
    assert len(variants) == 3 and variants[-1] == R_PROVENANCE
    validator = Draft202012Validator(schema)
    result = analyze("describe", values=[1, 2, 3, 4])
    validator.validate(result)  # Existing Python result remains accepted.
    provenance = dict(
        sdk="0.1.0",
        runtime="r",
        rVersion="4.6.2",
        contractSdk="1.2.3",
        reference="docs/methods.md",
    )
    validator.validate(dict(result, provenance=provenance))
    for key in provenance:
        assert not validator.is_valid(
            dict(result, provenance={k: v for k, v in provenance.items() if k != key})
        )
    for invalid in (
        dict(provenance, runtime="unknown"),
        dict(provenance, rVersion=4.6),
        dict(provenance, extra="unexpected"),
    ):
        assert not validator.is_valid(dict(result, provenance=invalid))


@pytest.mark.parametrize(
    "additions,digests",
    [
        (
            V11_ADDITIONS | V12_ADDITIONS,
            [
                "527b83ab2348ee87d368e03c1d51fdacdc757a8b38d3e0cde6934524568c9379",  # pragma: allowlist secret (public contract digest)
                "6ecaa0040397b6c5e18c8786ba3efad5453f98493415405839b54a164106bd5c",  # pragma: allowlist secret (public contract digest)
                "95985b64c9b85315c0ff7cfb8b85d24cd4f4a6ec2fcc358e51b8cbf90be458bf",  # pragma: allowlist secret (public contract digest)
            ],
        ),
        (
            V12_ADDITIONS,
            [
                "a8bf2da0f31b1ee8714d36eb86ca86b98fb47bba2a735b61c7753d7ae722f436",  # pragma: allowlist secret (public contract digest)
                "5c5b2c0100f8066e5b96dd963098067e47a581f19c3ddc5670e698b8f8f625ca",  # pragma: allowlist secret (public contract digest)
                "f8cc8cf5846aac8e7258d99962145d86b45602c0fdfbf6bfd3678ef9fe49295a",  # pragma: allowlist secret (public contract digest)
            ],
        ),
    ],
)
def test_wire_v1_frozen(additions, digests):
    root = ROOT / "packages/contracts"
    for file, expected in zip(
        ("schemas/input-v1.json", "schemas/result-v1.json", "methods.json"),
        digests,
        strict=True,
    ):
        data = json.loads((root / file).read_text())
        if file == "schemas/input-v1.json":
            assert additions <= {v["properties"]["method"]["const"] for v in data["oneOf"]}
            data["oneOf"] = [
                v for v in data["oneOf"] if v["properties"]["method"]["const"] not in additions
            ]
        elif file == "schemas/result-v1.json":
            enum = data["then"]["properties"]["method"]["enum"]
            assert additions <= set(enum)
            data["then"]["properties"]["method"]["enum"] = [
                m for m in enum if m not in additions
            ]
            # Remove only the exact new R variant. No prior contract
            # fields or digests are modified by this projection.
            variants = data["properties"]["provenance"]["oneOf"]
            assert len(variants) == 3 and variants[-1] == R_PROVENANCE
            variants.pop()
        else:
            assert additions <= set(data)
            data = {m: v for m, v in data.items() if m not in additions}
        body = json.dumps(data, sort_keys=True).encode()
        assert hashlib.sha256(body).hexdigest() == expected, file
