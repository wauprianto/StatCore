import hashlib
import json
from pathlib import Path

import pytest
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


def test_wire_v1_frozen():
    # Compare with canonical JSON from V3, independent of indentation or line endings.
    root = ROOT / "packages/contracts"
    for file, expected in {
        "schemas/input-v1.json": "527b83ab2348ee87d368e03c1d51fdacdc757a8b38d3e0cde6934524568c9379",  # pragma: allowlist secret (public contract digest)
        "schemas/result-v1.json": "6ecaa0040397b6c5e18c8786ba3efad5453f98493415405839b54a164106bd5c",  # pragma: allowlist secret (public contract digest)
        "methods.json": "95985b64c9b85315c0ff7cfb8b85d24cd4f4a6ec2fcc358e51b8cbf90be458bf",  # pragma: allowlist secret (public contract digest)
    }.items():
        body = json.dumps(json.loads((root / file).read_text()), sort_keys=True).encode()
        assert hashlib.sha256(body).hexdigest() == expected, file
