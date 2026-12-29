# Contributing

Use a fresh environment with Python 3.12. Run these commands at the repository root.

    python -m pip install -r requirements-ci.lock
    python -m pip install -e packages/python
    ruff check .
    ruff format --check .
    mypy packages/python/src
    python scripts/contracts.py
    python -m pytest -q --cov=statcore_labs --cov-branch --cov-report=json
    python scripts/check_coverage.py
    bandit -qr packages/python/src
    pip-audit --disable-pip --no-deps -r requirements-ci.lock
    python -m build packages/python --outdir dist
    python scripts/smoke.py

For other supported interpreters use requirements-dev.txt and allow pip to resolve compatible backend versions. Use an empty dist directory for each build.

Submit a focused PR with a synthetic reproduction, mathematical reference, code provenance and limitations. New methods need registry and contract updates, a valid fixture and an invalid input test, numerical verification and documentation. Review generated files alongside source. Treat contributors respectfully. The maintainer reviews changes and handles release decisions. Use private reporting for security issues.
