"""Reject drift between the version lock and the reference wheel-hash lock."""

import re
from pathlib import Path

PIN = re.compile(r"[A-Za-z0-9_.-]+==[^\s]+")
HASH = re.compile(r"--hash=sha256:[a-f0-9]{64}")


def check(root: Path) -> int:
    pins = (root / "requirements-ci.lock").read_text(encoding="utf-8").splitlines()
    if len(set(pins)) != len(pins) or not all(PIN.fullmatch(pin) for pin in pins):
        raise ValueError("Invalid or duplicate CI version pins")
    found = []
    for line in (root / "requirements-ci-hashes.lock").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        pin, *hashes = line.split()
        if not hashes or not all(HASH.fullmatch(h) for h in hashes):
            raise ValueError(f"Missing or invalid SHA-256 hashes: {pin}")
        if len(set(hashes)) != len(hashes):
            raise ValueError(f"Duplicate SHA-256 hashes: {pin}")
        found.append(pin)
    if found != pins:
        raise ValueError("Reference wheel-hash lock does not match CI version pins")
    return len(found)


if __name__ == "__main__":
    print(f"Verified {check(Path(__file__).resolve().parents[1])} hash-locked CI pins")
