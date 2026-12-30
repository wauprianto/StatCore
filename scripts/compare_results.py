"""Shared result checks. Only backend-specific provenance fields can differ."""

import math


def compare(a, b, path):
    if isinstance(a, dict):
        assert isinstance(b, dict) and a.keys() == b.keys(), (path, a.keys(), b)
        for k in a:
            if k == "provenance":
                for field in ("sdk", "reference"):
                    assert a[k][field] == b[k][field], (path, field, a[k], b[k])
            else:
                compare(a[k], b[k], path + "." + k)
    elif isinstance(a, list):
        assert isinstance(b, list) and len(a) == len(b), (path, a, b)
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            compare(x, y, f"{path}.{i}")
    elif type(a) in (float, int):
        assert type(b) in (float, int), (path, a, b)
        strict = path.endswith((".pValue", ".adjustedPValue", ".variance", ".sampleSd"))
        tiny = path.endswith("distribution.estimate.value") and min(abs(a), abs(b)) < 1e-10
        tol = 0 if strict or tiny else 1e-12
        assert math.isclose(a, b, rel_tol=1e-8, abs_tol=tol), (path, a, b)
    else:
        assert type(a) is type(b) and a == b, (path, a, b)
