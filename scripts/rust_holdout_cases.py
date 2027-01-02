"""Independent held-out reference: Decimal 180-digit arithmetic on binary64 inputs."""

import argparse
import decimal
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "packages/rust/tests/independent_holdout.txt"


def generate():
    decimal.getcontext().prec = 180
    rand = random.Random(901788)
    out = []

    def summarize(xs):
        x = [decimal.Decimal.from_float(v) for v in xs]
        mean = sum(x) / len(x)
        ss = sum((v - mean) ** 2 for v in x)
        return x, mean, ss

    for k in range(120):
        n = 7 + k % 43
        s = 10.0 ** [-140, -100, -10, 0, 10, 100, 140][k % 7]
        origin = s * (10 ** (k % 5) if k % 3 == 0 else 0)
        a = [origin + s * rand.randint(-1000, 1000) for _ in range(n)]
        b = [origin + s * (rand.randint(-1000, 1000) + 137) for _ in range(n)]
        x, mean, ss = summarize(a)
        y, mb, ssb = summarize(b)
        v, vb = ss / (n - 1), ssb / (n - 1)
        cov = sum((u - mean) * (z - mb) for u, z in zip(x, y, strict=True))
        r = cov / (ss * ssb).sqrt()
        u, vv = v / n, vb / n
        se = (u + vv).sqrt()
        diff = mean - mb
        df = (u + vv) ** 2 / ((u**2 + vv**2) / (n - 1))
        expected = [mean, ss / n, v, r, diff, se, diff / se, df]
        out.append(
            ",".join(map(repr, a))
            + "|"
            + ",".join(map(repr, b))
            + "|"
            + ",".join(repr(float(value)) for value in expected)
        )
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace frozen fixture")
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    args = parser.parse_args()
    text = generate()
    if args.write:
        args.fixture.write_text(text)
    elif args.fixture.read_text() != text:
        raise SystemExit("independent holdout fixture differs")
    print("120 independent holdout rows verified")


if __name__ == "__main__":
    main()
