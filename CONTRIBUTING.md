# Contributing | Panduan kontribusi

[Community quick start (EN/ID)](docs/community.md) · [Bahasa Indonesia](#panduan-bahasa-indonesia)

## Before your first contribution

- Check the [issue tracker](https://github.com/wauprianto/StatCore/issues) and the [starter-task suggestions](docs/community.md#find-a-first-contribution).
- You can contribute one reproducible numerical example, a translation or an accessibility fix without implementing a new statistical method.
- Discuss larger changes first. Fork the repository (or create a topic branch if you have write access), then submit a focused pull request. Do not publish packages or releases from a contributor branch.

## Development environment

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

The Ubuntu x86-64 CPython 3.12 reference and verification-build CI jobs additionally
verify every pinned wheel against `requirements-ci-hashes.lock` and disable
build isolation so the pinned build tools are used. Python and pip itself
are supplied by the environment. To reproduce this specific setup, run:

    python scripts/check_ci_hashes.py
    python -m pip install --require-hashes --only-binary=:all: -r requirements-ci-hashes.lock
    python -m pip install --no-build-isolation --no-deps -e packages/python
    pip-audit --disable-pip --require-hashes -r requirements-ci-hashes.lock
    python -m build --no-isolation packages/python --outdir dist

For pin changes, update both locks using the SHA-256 digests published in the
official PyPI version JSON; only compatible, non-yanked wheels are accepted
by the reference lock. Do not use the reference hash lock on other platforms.
Other supported interpreters use requirements-dev.txt and allow pip to resolve compatible backend versions. Use an empty dist directory for each build.

Submit a focused PR with a synthetic reproduction, mathematical reference, code provenance and limitations. New methods need registry and contract updates, a valid fixture and an invalid input test, numerical verification and documentation. Review generated files alongside source. Treat contributors respectfully. The maintainer reviews changes and handles release decisions. Use private reporting for security issues.

## Studio, documentation and cross-runtime tests

Use Node 24 and npm 11. Activate your Python environment, install Playwright 1.62.0 and its Chromium build, then run the following from the root.

    npm ci
    node scripts/request-types.mjs
    npm test
    npm run build
    npm run smoke
    npm run parity
    python scripts/check_docs.py
    npm run e2e

Create a short topic branch and write an imperative commit summary. Run Ruff for Python and the pinned Prettier for handwritten TypeScript. The generated inputs.ts file is maintained by scripts/request-types.mjs. For a method change, review the checked-in schemas, examples and error codes, generate contract metadata first, then regenerate the SDK inputs. Review any compatibility snapshot change explicitly. Keep release archives outside source control.

Contribute original material under MIT. Identify borrowed material, its source and its license. Check [governance](GOVERNANCE.md) and [conduct](CODE_OF_CONDUCT.md) before submitting.


## Panduan Bahasa Indonesia

1. Baca [mulai bersama komunitas](docs/community.md#bahasa-indonesia), [metode](docs/methods.md), dan [validasi](docs/validation.md).
2. Periksa issue terbuka. Pilih kontribusi yang kecil dan terukur: contoh analisis sintetis bilingual, koreksi dokumentasi, tes regresi numerik, atau perbaikan aksesibilitas.
3. Lakukan fork atau buat branch khusus jika mempunyai izin tulis. Ikuti persiapan Python dan Node pada bagian di atas, termasuk regenerasi kontrak bila relevan.
4. Sertakan request sintetis, hasil yang diharapkan, rujukan atau perhitungan independen, versi SDK, hasil tes, serta alasan toleransi numerik bila diperlukan.
5. Ajukan pull request tanpa data pribadi, kredensial atau arsip build. Perubahan rilis dan publikasi paket sepenuhnya menjadi tanggung jawab maintainer.

Gunakan [pelaporan keamanan privat](SECURITY.md), [kode etik](CODE_OF_CONDUCT.md), dan [tata kelola](GOVERNANCE.md). Partisipasi dan dukungan finansial tidak memengaruhi kesimpulan ilmiah maupun kriteria review.
