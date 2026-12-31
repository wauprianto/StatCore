"""Assemble the tested SDKs and verify all files before promotion. No rebuilds."""

import hashlib
import json
import re
import shutil
import sys
import tarfile
import tomllib
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata(path):
    return json.loads(path.read_text(encoding="utf-8"))


def version():
    py = tomllib.loads(Path("packages/python/pyproject.toml").read_text())["project"]
    js = metadata(Path("packages/typescript/package.json"))
    v = py["version"]
    require(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", v), "Expected stable version")
    require(py["name"] == "statcore-labs", "Wrong Python distribution")
    require(js["name"] == "@wauprianto/statcore" and js["version"] == v, "Wrong npm SDK")
    return v


def names(v):
    return [
        f"statcore_labs-{v}-py3-none-any.whl",
        f"statcore_labs-{v}.tar.gz",
        "python.cdx.json",
        f"wauprianto-statcore-{v}.tgz",
        "parity.json",
        "studio.cdx.json",
    ]


def compare_manifest(path, expected):
    entries = path.read_text(encoding="ascii").splitlines()
    require(len(entries) == len(expected), "Wrong checksum count")
    require(
        set(entries) == {f"{digest(file)}  {key}" for key, file in expected.items()},
        "Unexpected filename or digest",
    )


def check_parity(results, methods, v):
    require(results["python"] == results["typescript"] == v, "Parity version mismatch")
    parsed_version = tuple(map(int, v.split(".")))
    minimum = (
        567 if parsed_version >= (1, 2, 0) else 488 if parsed_version >= (1, 1, 3) else 472
    )
    require(
        results["schema"] == "1.0" and results["cases"] >= minimum, "Incomplete comparisons"
    )
    counts = results["byMethod"]
    require(all(counts.get(method, 0) > 0 for method in methods), "Incomplete method coverage")
    require(sum(counts.values()) == results["cases"], "Method totals")
    require(sum(results["status"].values()) == results["cases"], "Case totals")


def verify_python_metadata(meta, v, readme):
    require(meta["Name"] == "statcore-labs" and meta["Version"] == v, "Python identity")
    require(meta["Description-Content-Type"] == "text/markdown", "Python README content type")
    payload = meta.get_payload(decode=True)
    require(
        payload is not None and payload.decode("utf-8").strip() == readme.strip(),
        "Python README contents differ",
    )


def verify(folder, tag):
    v = version()
    require(tag == "v" + v, "Tag and packages disagree")
    assets = names(v)
    contents = list(folder.iterdir())
    require(all(p.is_file() and not p.is_symlink() for p in contents), "Unexpected path")
    require({p.name for p in contents} == {*assets, "SHA256SUMS"}, "Wrong release files")
    compare_manifest(folder / "SHA256SUMS", {n: folder / n for n in assets})
    wheel, sdist, py_bom, npm, report, js_bom = [folder / n for n in assets]
    with ZipFile(wheel) as wh:
        data = wh.read(f"statcore_labs-{v}.dist-info/METADATA")
        meta = BytesParser().parsebytes(data)
        readme = Path("packages/python/README.md").read_text(encoding="utf-8")
        verify_python_metadata(meta, v, readme)
        with tarfile.open(sdist) as source:
            package_info = source.extractfile(f"statcore_labs-{v}/PKG-INFO")
            require(package_info is not None, "Source package metadata")
            verify_python_metadata(BytesParser().parsebytes(package_info.read()), v, readme)
            package = Path("packages/python/src/statcore_labs")
            modules = {f"statcore_labs/{p.name}": p.read_bytes() for p in package.glob("*.py")}
            require(
                {p for p in wh.namelist() if p.endswith(".py")} == modules.keys(), "Modules"
            )
            for key, raw in modules.items():
                entry = source.extractfile(f"statcore_labs-{v}/src/{key}")
                require(wh.read(key) == raw and entry and entry.read() == raw, "Python sources")
    with tarfile.open(npm) as archive:
        item = archive.extractfile("package/package.json")
        require(
            item and json.load(item) == metadata(Path("packages/typescript/package.json")),
            "npm identity",
        )
        require("package/dist/index.d.ts" in archive.getnames(), "No declarations")
    results = metadata(report)
    methods = metadata(Path("packages/contracts/methods.json"))
    check_parity(results, methods, v)
    for path in (py_bom, js_bom):
        bom = metadata(path)
        require(bom["bomFormat"] == "CycloneDX" and bom["components"], "Empty inventory")
    print(f"Verified {tag} with {len(assets)} assets, {results['cases']} parity cases")


def assemble(source, dest, tag):
    py, js = source / "py", source / "js"
    files = names(version())
    python = {name: py / "dist" / name for name in files[:2]}
    python["../python.cdx.json"] = py / "python.cdx.json"
    node = {name: js / name for name in files[3:]}
    compare_manifest(py / "SHA256SUMS", python)
    compare_manifest(js / "SHA256SUMS", node)
    dest.mkdir()
    for p in [*python.values(), *node.values()]:
        require(p.is_file() and not p.is_symlink(), "Unexpected CI path")
        shutil.copyfile(p, dest / p.name)
    (dest / "SHA256SUMS").write_text(
        "".join(f"{digest(dest / n)}  {n}\n" for n in sorted(files)), encoding="ascii"
    )
    verify(dest, tag)


if __name__ == "__main__":
    if len(sys.argv) == 4:
        assemble(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) == 3:
        verify(Path(sys.argv[1]), sys.argv[2])
    else:
        raise SystemExit("Usage: release_assets.py [CI_DIRECTORY] RELEASE_DIRECTORY TAG")
