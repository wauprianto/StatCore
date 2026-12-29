"""Local input only. Errors never include file contents."""

import argparse
import csv
import io
import json
from pathlib import Path

from .core import METHODS, Invalid, analyze, envelope
from .requests import run_request


def read(path):
    with Path(path).open("rb") as stream:
        buf = stream.read(5_000_001)
    if len(buf) > 5_000_000:
        raise Invalid("RESOURCE_LIMIT")
    return buf.decode("utf-8-sig")


def column(path, name):
    rows = csv.reader(io.StringIO(read(path)), strict=True)
    headers = next(rows, [])
    if headers.count(name) != 1:
        raise Invalid("INVALID_COLUMN")
    index = headers.index(name)
    values: list[float | None] = []
    for row in rows:
        if len(row) != len(headers):
            raise Invalid("INVALID_SHAPE")
        if len(values) >= 100_000:
            raise Invalid("RESOURCE_LIMIT")
        cell = row[index].strip()
        values.append(float(cell) if cell else None)
    return values


def unique(pairs):
    if len(pairs) != len(dict(pairs)):
        raise Invalid("DUPLICATE_FIELD")
    return dict(pairs)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="statcore")
    commands = parser.add_subparsers(dest="command", required=True)
    desc = commands.add_parser("describe")
    desc.add_argument("--csv", required=True)
    desc.add_argument("--column", required=True)
    desc.add_argument("--nan-policy", choices=["raise", "omit"], default="raise")
    test = commands.add_parser("test")
    test.add_argument("method", help="welch or one of " + ", ".join(sorted(METHODS)))
    test.add_argument("--input", required=True)
    test.add_argument("--alpha", type=float)
    replay = commands.add_parser("run", help="Replay a local {method, params} JSON request")
    replay.add_argument("--input", required=True)
    for sub in (test, desc, replay):
        sub.add_argument("--format", choices=["text", "json"], default="json")
        sub.add_argument("--locale", choices=["en", "id"], default="en")
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            result = run_request(json.loads(read(args.input), object_pairs_hook=unique))
        elif args.command == "describe":
            result = analyze(
                "describe", values=column(args.csv, args.column), nan_policy=args.nan_policy
            )
        else:
            params = json.loads(read(args.input), object_pairs_hook=unique)
            if not isinstance(params, dict) or "method" in params:
                raise Invalid("INVALID_INPUT_OR_RANGE")
            if args.alpha is not None:
                params["alpha"] = args.alpha
            method = "ttest.welch" if args.method == "welch" else args.method
            result = analyze(method, **params)
    except Invalid as exc:
        result = envelope("cli", str(exc))
    except (csv.Error, ValueError, RecursionError, OSError, OverflowError):
        result = envelope("cli", "INPUT_ERROR")
    print(result.to_json() if args.format == "json" else result.summary(args.locale))
    return 0 if result["status"] == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
