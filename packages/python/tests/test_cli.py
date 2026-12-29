import json

import pytest
from statcore_labs.cli import main


def test_cli(tmp_path, capsys):
    p = tmp_path / "private.csv"
    p.write_text("value\n1\n2\n3\n")
    args = ["describe", "--csv", str(p), "--column", "value"]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["details"]["mean"] == 2
    p.write_text("value\n1\n2,3\n")
    assert main(args) == 2
    assert "INVALID_SHAPE" in capsys.readouterr().out
    p.write_text("value\n" + "1\n" * 100001)
    assert main(args) == 2
    p.write_text("other\n4")
    assert main(args) == 2
    p.write_text('{"group_a":[1,2,3],"group_b":[1,2,3]}')
    assert (
        main(
            [
                "test",
                "welch",
                "--input",
                str(p),
                "--format",
                "text",
                "--locale",
                "id",
                "--alpha",
                ".1",
            ]
        )
        == 0
    )
    assert "Gagal menolak H0" in capsys.readouterr().out


@pytest.mark.parametrize(
    "content",
    ["[]", "{", "SECRET", "x" * 5000001, '{"x":1,"x":2}', '{"method":"other"}'],
    ids=["array", "syntax", "redact", "limit", "duplicate", "collision"],
)
def test_invalid(tmp_path, capsys, content):
    p = tmp_path / "confidential"
    p.write_text(content)
    assert main(["test", "welch", "--input", str(p)]) == 2
    msg = capsys.readouterr().out
    assert "confidential" not in msg and "SECRET" not in msg
    assert json.loads(msg)["status"] == "invalid"
