# Native R SDK 0.1.0 candidate verification

Review date: 2027-01-02. The R source package is **not published**. Python and
TypeScript remain at stable release 1.2.3. Native R 0.1.0 covers 13 of the 39
shared method IDs; unsupported methods return an explicit error.

**Historical record:** this page preserves the phase-1 local test evidence.
[PR #33](https://github.com/wauprianto/StatCore/pull/33) subsequently merged to
`main` at `505bd77f106e988f71c37032793a2d0b021bc9e2`; all 19 CI jobs passed,
including the [hosted R platform matrix](https://github.com/wauprianto/StatCore/actions/runs/53285255237).
For the current phase-2 candidate and its still-pending hosted checks, see
[0.2.0 validation](r-sdk-phase2-validation.md).

## Exact candidate and test environments

The source tarball was built with R 4.6.2 from the candidate's package directory
using `R CMD build packages/r`. This particular build has SHA-256
`b918361e881dbcd9809024eb9f15c9e3b2c3855b06398cd305031a3a018fe6f5`. It was
installed independently into clean, separate libraries under Linux R 4.6.2
and R 4.5.0. A separately built tarball differed only in the generated
DESCRIPTION Packaged timestamp; all source paths and other file bytes matched.
The candidate uses the standard R statistical library and has no Python or
JavaScript run-time dependency. The test tools use jsonlite only to decode
shared JSON requests.

| Check | Observed locally |
|---|---|
| R source build and clean install | R 4.6.2 and 4.5.0 passed |
| Native R reference/edge tests | 98 numeric `near` assertions, 64 successful-result helper checks, 16 invalid-result helper checks, plus direct assertions |
| Three-language deterministic parity | 233 requests: 196 successful and 37 invalid, passed on both R versions |
| Independent holdout | 48 requests: 44 successful and 4 invalid, passed on both R versions |
| Result schema | 699 + 144 validations per R version (3 SDK outputs per case) |
| Python regression | 549/549 |
| TypeScript regression | 263/263 |
| Existing Python/TypeScript parity | 583 cases across 39 methods |
| Existing reference/API checks | 203, 0 failures |
| Ruff | check and format passed |
| Local Markdown link check | no broken local links |
| Ordinary R CMD check --no-manual | Status: OK, Linux R 4.6.2 |
| Offline R CMD check --as-cran --no-manual | Status: OK, Linux R 4.6.2; remote/incoming checks disabled |

The common comparator checks complete result fields excluding independently
verified runtime provenance. It uses relative tolerance 1e-8 and absolute
tolerance 1e-12, with no absolute fallback for p-values, adjusted p-values,
variance and sample SD. Categorical decisions, errors, warnings and field
shapes are compared exactly. The R serializer preserves binary64 round-trip
precision, including the interval level at alpha 1e-16, and tests escaped
control characters, Unicode, nulls and empty objects/arrays. Historical Python/
TypeScript contract digests remain intact after projecting out the exact
additive R provenance variant.

## Public-data holdout example

The repository's [Palmer Penguins teaching snapshot](../examples/research-penguins.csv)
retains 342 complete measurement records; the Adelie subset has 151.
For body mass (g), the common 97.5% mean interval is approximately
[3616.170578, 3785.153925], with mean 3700.662252. A one-sided Spearman
correlation between flipper length and body mass within Adelie penguins gives
rho 0.475492956 and p approximately 3.422846e-10 in all three SDKs.
These examples demonstrate reproduction from the same observations, not a
general causal conclusion or universal proof of numerical correctness.

## Reproduce

From the repository root, install the Python SDK and build TypeScript using
the documented locked development dependencies. Install the native R candidate
from source (or the built source tarball) into a fresh R library. Install
jsonlite for the development comparisons only.

```sh
R CMD build packages/r
R CMD INSTALL statcorelabs_0.1.0.tar.gz
python scripts/r_parity.py
python scripts/r_holdout.py
```

See [R SDK documentation](../packages/r/README.md) and the
[CRAN readiness plan](cran-submission.md).

## Remaining gates

The ordinary Linux check used `--no-manual` and external package-index requests
were not accessible in this environment. The offline CRAN-mode check used
empty repositories and disabled incoming and remote checks; it passed the
remaining checks with Status: OK. Full online incoming checks,
PDF manual generation, R-devel, declared minimum R 4.2, and Windows/macOS
checks are not yet independently verified. The new GitHub workflow is prepared
for these R-version/platform checks but has not run remotely on this candidate.
A working, explicitly approved public human-maintainer email must replace the
draft placeholder in DESCRIPTION before CRAN submission.
