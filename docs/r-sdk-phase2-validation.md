# Native R SDK 0.2.0 candidate verification

Status: historical source candidate, merged via [PR #34](https://github.com/wauprianto/StatCore/pull/34); main commit [d72cb3f9](https://github.com/wauprianto/StatCore/commit/d72cb3f92bb8972a0836e0bb012a7ddd857ee0a6), all 19 main CI jobs passed. Not a CRAN release. The stable Python and
TypeScript release remains 1.2.3, and its existing DOI does not describe R.
The phase-1 [historical verification record](r-sdk-validation.md) is retained.
The phase-2 candidate implements 16 more IDs (29 of 39 total) and has no
Python/JavaScript runtime dependency.

## Observed local checks (Linux R 4.6.2 and R 4.5.0)

Source tarball SHA-256:
`f50a7cbeac3481ddd21b16b0ed37ee55071706bbd03c9031c950f5773ad621f5`.
The source package builds and installs into an isolated library. The ordinary
`R CMD check --no-manual` and offline `--as-cran --no-manual` both returned
Status: OK. For offline checks, package repositories were empty and CRAN
incoming/remote checks disabled because external package index access was not
available. Neither the complete online CRAN incoming check nor manual PDF
generation is claimed.

| Test | Observed |
|---|---:|
| Strict common Python/TypeScript/R requests | 555 pass |
| Extended distribution Python/R requests; TS explicitly rejects | 57 pass |
| Explicit inherited subnormal divergences with unchanged other fields | 2 pass |
| Total phase-1 + phase-2 parity requests | 614 (518 R success, 96 invalid) |
| Independent public/synthetic three-SDK holdout | 64 (60 success, 4 invalid) |
| Result schema validations | 1,842 parity + 192 holdout |
| Native phase-1 numeric / success / invalid helpers | 98 / 64 / 16 |
| Native phase-2 numeric / success / invalid helpers | 64 / 38 / 7 |
| Independent frozen-artifact reference checks, R 4.6.2 and R 4.5.0 | 543 cases / 1,263 quantities, 0 discrepancies on each |

The separate independent audit installed the exact frozen source tarball into clean
libraries on Linux R 4.6.2 and R 4.5.0. It tested the 16 new method identifiers
against exhaustive small tied permutation enumeration, SciPy references, and
mpmath erfc for the two SciPy subnormal underflows. Each runtime passed 543
requests and 1,263 numerical/structural quantities without unexplained discrepancy. The 614 parity
requests and 64 holdout requests also passed on both R versions. The independent
reference runner is included in the repository and hosted CI; it uses locked
NumPy/SciPy/mpmath dependencies and a separate numerical comparator.

The native tests also include direct assertions for JSON precision, warnings,
edge conditions and exact tied rank enumeration. The holdout adds one request
for each of the 16 new methods using the repository's public Palmer Penguins
teaching snapshot, with computational examples rather than scientific claims.

The hosted R-version and platform workflow remains verification-only and
requires its own successful checks before a release decision. No source artifact
has been submitted to CRAN, and the draft maintainer address must be replaced
with an explicitly approved working public address.

## Numerical scope and known discrepancies

Exact rank tests use doubled midranks with integer counts in three radix-2^26
limbs, bounded to 64 pooled observations or pairs. Decimal permutation totals
retain exact integers; conversion to binary64 is limited to reported probabilities.
Asymptotic rank tests are uncorrected normal tails, with ties and zero omission
according to the common contract. R-devel (R 4.7) has changed its default
asymptotic signed-rank zero treatment to Pratt; see the [R-devel documentation](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/wilcox.test.html).
The native reference test now explicitly removes zero paired differences before
calling the R statistical reference, while testing the original input (including
zeros) through StatCore. The algorithm and comparison tolerances are unchanged.
Proportion z-tests retain signed products
through compensated arithmetic instead of subtracting rounded proportions.

The existing TypeScript distribution surface is intentionally narrower than
Python: normal/t support CDF, SF, PDF and PPF; chi-square supports CDF and SF.
The R candidate additionally supports Python's binomial, log survival and
chi-square PDF/PPF. These requests are tested between R/Python, and TypeScript
is required to reject the out-of-scope operation. They are not counted as
three-language parity.

Two inherited Python 1.2.3 z-test tail underflows are independently reproduced:
SciPy yields 0 while TypeScript and R return positive representable subnormals.
The native R SDK preserves the positive numerical result and does not emit a
false zero-tail warning. A 100-digit mpmath erfc oracle gives approximately
1.9126963247e-320 for the two-sample case and 4.415228476068e-313 for the
one-sample case. Regression checks require agreement on all other fields and
at most two subnormal ULPs relative to the independently rounded oracle,
without broadening the ordinary comparator's strict p-value tolerance.

## Reproduction

```sh
R CMD build packages/r
R CMD INSTALL statcorelabs_0.2.0.tar.gz
python scripts/r_parity.py
python scripts/r_holdout.py
python scripts/r_phase2_reference.py
```

See the [CRAN checklist](cran-submission.md) and [package documentation](../packages/r/README.md).
