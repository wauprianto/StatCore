# Conda-forge distribution

The proposed package `statcore-labs` version 1.2.3 is under upstream review. [conda-forge/staged-recipes PR #36488](https://github.com/conda-forge/staged-recipes/pull/36488) was submitted on 2 January 2027. This is a **submission**, not a channel publication: do not advertise the package as installable from conda-forge until the feedstock and exact version are publicly verified.

The proposed noarch Python recipe uses the same published [PyPI source distribution](https://pypi.org/project/statcore-labs/1.2.3/) with SHA-256 `bde3190262c4c7031b0b92486494c6b90069240fc0a0351585a87414109144fa`, the MIT license and declared NumPy/SciPy dependencies. A local isolated rattler-build run built the package and passed import, dependency checks, installed CLI replay and numerical mean/Welch smoke tests. This does not establish a full platform/support matrix; upstream checks and maintainer review are still required.

Until the upstream recipe is accepted, use the verified PyPI package in a virtual environment:

```sh
python -m pip install statcore-labs==1.2.3
```

The import remains `statcore_labs`, and the CLI is `statcore`. See [Python documentation](../packages/python/README.md) for examples, [release verification](releases/v1.2.3.md) for the signed artifacts and evidence, and [Zenodo](zenodo.md) for citations.
