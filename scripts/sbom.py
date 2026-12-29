"""CycloneDX 1.5 inventory for the locked Python verification environment."""

import json
import tomllib
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

project = tomllib.loads(Path("packages/python/pyproject.toml").read_text())["project"]
origin = f"pkg:pypi/{project['name']}@{project['version']}"
components = []
installed = {}
for line in Path("requirements-ci.lock").read_text().splitlines():
    req = Requirement(line)
    dist = distribution(req.name)
    name = canonicalize_name(req.name)
    if dist.version not in req.specifier:
        raise RuntimeError(f"Package drift for {name}")
    ref = f"pkg:pypi/{name}@{dist.version}"
    installed[name] = ref
    entry = {
        "type": "library",
        "name": name,
        "version": dist.version,
        "purl": ref,
        "bom-ref": ref,
    }
    license_expression = dist.metadata.get("License-Expression")
    if license_expression:
        entry["licenses"] = [{"expression": license_expression}]
    components.append(entry)
direct = [installed[canonicalize_name(Requirement(d).name)] for d in project["dependencies"]]
report = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.5",
    "version": 1,
    "metadata": {
        "component": {
            "type": "library",
            "name": project["name"],
            "version": project["version"],
            "purl": origin,
            "bom-ref": origin,
            "licenses": [{"license": {"id": "MIT"}}],
        }
    },
    "components": components,
    "dependencies": [{"ref": origin, "dependsOn": direct}],
}
print(json.dumps(report, indent=2))
