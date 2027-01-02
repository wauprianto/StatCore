"""Fail closed for the explicit, version-scoped StatCore 1.2.3 release."""

import os
import re
import sys

from release_assets import require

REPOSITORY = "wauprianto/StatCore"
OWNER = "wauprianto"
TAG = "v1.2.3"
DESTINATIONS = {"testpypi", "pypi", "npm"}


def authorize(mode, commit, manifest, context, destination=""):
    require(mode in {"github", "registry"}, "Unknown release mode")
    require(context.get("GITHUB_REPOSITORY") == REPOSITORY, "Wrong repository")
    require(context.get("GITHUB_ACTOR") == OWNER, "Wrong workflow actor")
    require(context.get("GITHUB_TRIGGERING_ACTOR") == OWNER, "Wrong triggering actor")
    require(
        context.get("GITHUB_EVENT_NAME") == "workflow_dispatch", "Explicit dispatch required"
    )
    require(
        re.fullmatch(r"[0-9a-f]{40}", commit) and commit == context.get("GITHUB_SHA"),
        "Wrong approved commit",
    )
    require(re.fullmatch(r"[0-9a-f]{64}", manifest), "Wrong approved manifest")
    expected_ref = "refs/heads/main" if mode == "github" else f"refs/tags/{TAG}"
    require(context.get("GITHUB_REF") == expected_ref, "Wrong release ref")
    require(
        destination == "" if mode == "github" else destination in DESTINATIONS,
        "Wrong publication destination",
    )


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit("Usage: release_gate.py github|registry COMMIT MANIFEST [DESTINATION]")
    authorize(*sys.argv[1:4], os.environ, *sys.argv[4:])
    print("Verified explicitly approved release context")
