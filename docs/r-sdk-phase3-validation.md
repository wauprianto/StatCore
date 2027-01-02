# Native R SDK 0.3.0 candidate verification

Status: local source candidate, not a CRAN release. Native R implements all
39 method IDs in the stable StatCore 1.2.3 method catalog, using only local
R standard statistical routines at runtime. Python and TypeScript remain 1.2.3.
Their existing DOI does not describe this unpublished R artifact. Historical
[phase-1](r-sdk-validation.md) and [phase-2](r-sdk-phase2-validation.md)
verification records are retained, with the verified hosted CI history noted.

## Exact local verification

The Linux source tarball build of `statcorelabs_0.3.0.tar.gz` has SHA-256
`8a3b4f6c4be137344d77092386949eb73d36f052beca2ca1c3868595c0282502`.
Independent clean-library installations of this exact source archive passed on
actual R 4.6.2 and R 4.5.0, including the 376-case independent phase-3 audit
with 6,596 numerical/invalid-reference quantities and zero discrepancies per
runtime. The audit uses original-unit score roots, direct covariance
computations, independent integer PRNG and rational permutation arithmetic.
The full 808-request parity and 74-request holdout suites were independently
rerun on R 4.5.0 and also passed; the table reports per-runtime counts, not
their sum.

| Check | Observed |
|---|---:|
| Strict common Python/TypeScript/R full envelopes | 749 pass |
| Extended distribution Python/R; TypeScript explicitly rejects | 57 pass |
| Known inherited subnormal divergences (all other fields compared) | 2 pass |
| Total parity requests | 808 (639 R success, 169 invalid) |
| Independent public/synthetic holdout | 74 (70 success, 4 invalid) |
| Result schema validations | 2,424 parity + 222 holdout |
| Independent phase-2 reference regression | 543 cases / 1,263 quantities, 0 failures |
| Independent phase-3 references on R 4.6.2 and 4.5.0 | 376 cases / 6,596 quantities, 0 failures each |
| Native phase-3 numeric / valid / invalid helpers | 40 / 18 / 13 |

The parity corpus includes the exact maximum 2-million-draw budget for each
resampling method, cancellation at 1e150, and extremal unsigned seeds. The
new holdout cases use public Palmer Penguins measurements, plus a clearly
synthetic Poisson count response, power assumptions and seeded examples.
Phase-1 and phase-2 native checks and the phase-3 direct assertions also pass.

On Linux R 4.6.2 ordinary `R CMD check --no-manual` and offline
`R CMD check --as-cran --no-manual` each returned **Status: OK** (all three
native scripts, Rd, examples, dependencies). Remote package indexes were
unavailable; repositories were empty and incoming/remote checks disabled.
Full online CRAN checks, PDF manual, hosted OS/version matrix for 0.3.0 and
approval of a working public maintainer email remain required. No package
was submitted, accepted or published to CRAN.

## Phase-3 implementation

- Centered/scaled full-rank OLS and HC3, original-unit coefficients and
  in-sample diagnostics. HC3 uses a covariance square-root factor, rank test,
  and approximate t/Wald F inference; it is not clustered standard error.
- Binary logistic/probit and Poisson log-link maximum-likelihood fits with
  bounded rank, conditioning and convergence gates; line search and stable
  objective evaluation. Probit observed information and expected leverage.
  No regularization or imputed estimates for failed/separated fits.
- Equal-arm normal-approximation sample planning and Beta conjugate posterior
  with credible interval, including prior-only n=0.
- Deterministic bootstrap and permutation methods: unsigned xorshift32
  implemented through two 16-bit limbs, because R reserves the signed
  integer bit pattern 0x80000000 for NA. No global R RNG used. Draws are
  capped at 2,000,000 and compensated sums guard severe signed cancellation.

## Scope and limitations

The documented existing Python/R-only distribution operations remain
outside the smaller TypeScript distribution interface: binomial, log survival,
and chi-square PDF/PPF. The two inherited SciPy subnormal-tail underflows
described in the phase-2 audit remain explicitly tested rather than hidden.
Method-ID coverage is not equivalent to proof of accuracy for every input
or across untested runtime versions. Models require valid study design and
independent assumptions; reported fit diagnostics are not out-of-sample
evaluation. No existing Python/TypeScript release artifact is changed.

## Reproduce

```sh
R CMD build packages/r
R CMD INSTALL statcorelabs_0.3.0.tar.gz
python scripts/r_parity.py
python scripts/r_holdout.py
python scripts/r_phase2_reference.py
python scripts/r_phase3_reference.py
```

See the [CRAN gates](cran-submission.md) and [native package guide](../packages/r/README.md).
