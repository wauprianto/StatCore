"""Generate 97 synthetic high-precision Rust kernel reference cases.

Use mpmath==1.3.0 at 100 decimal digits. The finite input float is converted
exactly to mp.mpf before computing each statistic; only reported values
are rounded to binary64. This script does not import the Rust kernels.
"""

import argparse
import random
from pathlib import Path

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "packages/rust/tests/reference.txt"


def csv(a):
    return ",".join(repr(float(x)) for x in a)


def vals(a):
    return [mp.mpf(float(v)) for v in a]


def summary(a):
    x = vals(a)
    n = len(x)
    mu = mp.fsum(x) / n
    v = mp.fsum((z - mu) ** 2 for z in x) / n
    return [mu, min(x), max(x), v, mp.sqrt(v), v * n / (n - 1), mp.sqrt(v * n / (n - 1))]


def pearson(a, b):
    x, y = vals(a), vals(b)
    mx, my = mp.fsum(x) / len(x), mp.fsum(y) / len(y)
    u, v = [z - mx for z in x], [z - my for z in y]
    return [
        mp.fsum(p * q for p, q in zip(u, v, strict=True))
        / mp.sqrt(mp.fsum(p * p for p in u) * mp.fsum(q * q for q in v))
    ]


def welch(a, b):
    x, y = vals(a), vals(b)
    n, m = len(x), len(y)
    mx, my = mp.fsum(x) / n, mp.fsum(y) / m
    u = mp.fsum((z - mx) ** 2 for z in x) / ((n - 1) * n)
    v = mp.fsum((z - my) ** 2 for z in y) / ((m - 1) * m)
    se = mp.sqrt(u + v)
    return [mx - my, se, (mx - my) / se, (u + v) ** 2 / (u * u / (n - 1) + v * v / (m - 1))]


def generate():
    mp.mp.dps = 100
    rng = random.Random(20270102)
    rows = []

    def record(name, a, b, expected):
        rows.append("|".join((name, csv(a), csv(b), csv(expected))))

    for i in range(20):
        n = 4 + i
        a = [rng.gauss(3, 2) for _ in range(n)]
        b = [rng.gauss(-2, 5) for _ in range(n)]
        c = [rng.gauss(-1, 4) for _ in range(n + 3)]
        record("moments", a, [], summary(a))
        record("pearson", a, b, pearson(a, b))
        record("welch", a, c, welch(a, c))
    for scale in [1e-150, 1e-140, 1e140, 1e150]:
        a = [v * scale for v in [1.0, 3.0, 6.0, 8.0]]
        b = [v * scale for v in [0.0, 1.0, 3.0, 5.0]]
        record("moments", a, [], summary(a))
        record("pearson", a, b, pearson(a, b))
        record("welch", a, b, welch(a, b))
    for scale in [1e-170, 1e170, 1e-300]:
        a = [v * scale for v in [1.0, 3.0, 6.0, 8.0]]
        b = [v * scale for v in [0.0, 1.0, 3.0, 5.0]]
        record("pearson", a, b, pearson(a, b))
        record("welch", a, b, welch(a, b))
    for offset in [0, 1e12, 1e16, -1e16]:
        a = [offset + v for v in [6.0, 4.0, 4.0, 2.0, 0.0, 2.0]]
        b = [offset + v for v in [8.0, 4.0, 4.0, 8.0, 6.0, 8.0]]
        record("moments", a, [], summary(a))
        record("welch", a, b, welch(a, b))
    for a in [[1e16, 1.0, -1e16], [1e16 + 2.0, -1e16, -2.0], [1.0, 2.0], [0.1, 0.1, 0.1]]:
        record("moments", a, [], summary(a))
    a, b = [81, 85, 90, 87, 92], [76, 79, 83, 80, 85]
    record("moments", a, [], summary(a))
    record("pearson", a, b, pearson(a, b))
    record("welch", a, b, welch(a, b))
    a, b = [2, 2, 2], [1, 2, 4, 7]
    record("welch", a, b, welch(a, b))
    a, b = [1.0, 2.0, 3.0], [3.0, 2.0, 1.0]
    record("pearson", a, b, pearson(a, b))
    a, b = [1e308, 0.0, -1e308], [1.0, 3.0, 2.0]
    record("pearson", a, b, pearson(a, b))
    a, b = [1.0, 2.0, 3.0], [2.0, 1.0, 2.0]
    record("pearson", a, b, pearson(a, b))
    assert len(rows) == 97
    header = (
        "# mpmath 100 decimal digits; exact represented input floats; moments (7 fields), "
        "Pearson (1), Welch components (4). Seed Python random.Random(20270102).\n"
    )
    return header + "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write", action="store_true", help="replace fixture with regenerated values"
    )
    args = parser.parse_args()
    text = generate()
    if args.write:
        FIXTURE.write_text(text)
    elif FIXTURE.read_text() != text:
        raise SystemExit("reference fixture differs")
    print("97 generated independent reference cases verified")


if __name__ == "__main__":
    main()
