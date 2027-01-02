# StatCore for R: CRAN candidate gates

Status: preparation only; not submitted, accepted or published. The existing
Python/TypeScript 1.2.3 release and its Zenodo DOI remain unchanged. The first
native R package uses a separate version series, starting at 0.1.0, and must not
claim all 39 methods until the corresponding tests pass.

## Identity and contribution

- Proposed package name: `statcorelabs` (lowercase, R-compatible).
- License: MIT, following StatCore with the R-standard MIT + file LICENSE
  metadata and appropriate copyright/author credits.
- Source: <https://github.com/wauprianto/StatCore>, R package subdirectory.
- Unique contribution: a common named statistical-method vocabulary and
  interoperable result semantics across R, Python and TypeScript; explicit
  numerical limits and reproducible cross-language benchmarks. R's public
  statistical functions may be used as numerical primitives. This is not a
  claim that existing R methods are novel or that every SDK is fully equivalent.
- The existing software citation DOI, <https://doi.org/10.5281/zenodo.25894081>,
  identifies the Python/TypeScript 1.2.3 archive, **not** the unpublished R
  candidate. A later R-containing archive can be versioned in the existing
  Zenodo concept series after an approved release. Cite the actual tested
  version; do not label the earlier DOI as an R release DOI.

## Name availability (refreshed 2027-01-02)

Case-insensitive comparison of both `statcore` and `statcorelabs` found zero
matches in the following successful indexes:

| Repository | Entries checked |
|---|---:|
| CRAN current source PACKAGES.gz | 26,233 |
| CRAN source Archive directory | 28,877 |
| Bioconductor 3.24 software | 2,489 |
| Bioconductor 3.24 annotation | 929 |
| Bioconductor 3.24 experiment | 436 |
| Bioconductor 3.24 workflows | 26 |

Sources: <https://cran.r-project.org/src/contrib/PACKAGES.gz>,
<https://cran.r-project.org/src/contrib/Archive/>, Bioconductor's listed
[Swedish mirror](https://mirror.accum.se/mirror/bioconductor.org/) release 3.24
source PACKAGES.gz indexes. This is an availability snapshot, not a reservation;
repeat immediately before submitting.

## Development roadmap and acceptance evidence

1. Foundation: installable native R package; documented inputs, errors,
   explicit method IDs, package-level version/provenance, help examples and
   offline runtime. Start with deterministic descriptive statistics and common
   inference (mean/proportion intervals, t tests, correlations, basic
   categorical tests).
2. Proportion z tests, group comparison, rank procedures, diagnostics/effect sizes,
   multiple comparisons and distribution operations. Validate tie handling, rank
   orientation, missing values, tails, degenerate input, and limits; do not
   assume R default statistics have the same semantics as other SDKs.
3. Regression (linear/HC3, logistic/probit/Poisson), power and resampling:
   document convergence, singularity, separation, dispersion, pseudorandom
   algorithm/seed and finite arithmetic. Compare exact numerical fields where
   defined; where algorithms inherently differ, document and validate the
   distinct semantics instead of silently broadening tolerances.
4. For each supported method compare the same synthetic request against the
   existing released Python and TypeScript SDKs. Include known independent
   numerical references, one- and two-sided cases, extreme values and explicit
   errors where applicable. Record counts and field-wise tolerances, not
   merely whether examples execute. No unsupported method masquerades as a
   successful result.
5. Document method-specific numerical limits and the distinction between
   tested agreement over cases and universal statistical correctness. Maintain
   a supported-method matrix. Build an actual R source tarball and smoke-test
   installing from that tarball into a clean library.
6. Check cross-platform Linux, Windows and macOS using current release R plus
   R-devel and minimum supported R as appropriate. Use `R CMD check --as-cran`
   on the exact tarball; address errors, warnings and significant notes.
   Record toolchain/version, job URLs and SHA-256. An environmental note (e.g.
   unavailable internet/PDF tools) must be reported, never counted as success.

### Planned method matrix

The phases partition the 39 IDs in the existing SDK registry. Their completion
is evaluated by implementation evidence, not by this plan.

| Phase | Planned method IDs | Count |
|---|---|---:|
| 1 -- inference foundation | `describe`, `ttest.one`, `ttest.paired`, `ttest.pooled`, `ttest.welch`, `ci.mean`, `ci.wilson`, `ci.proportion_exact`, `ci.median_exact`, `pearson`, `spearman`, `chisquare`, `adjust.pvalues` | 13 |
| 2 -- group, rank, diagnostics and distributions | `ztest.one`, `ztest.two`, `anova.oneway`, `anova.welch`, `anova.posthoc_welch`, `rank.kruskal`, `rank.mannwhitney`, `rank.mannwhitney_exact`, `rank.wilcoxon`, `rank.wilcoxon_exact`, `diagnostics.levene`, `diagnostics.normality`, `diagnostics.outliers`, `diagnostics.vif`, `effect.hedges_g`, `distribution` | 16 |
| 3 -- regression, Bayesian, power and resampling | `regression.linear`, `regression.linear_hc3`, `regression.logistic`, `regression.poisson`, `regression.probit`, `power.means`, `power.proportions`, `bayes.beta_binomial`, `permutation.mean`, `bootstrap.mean` | 10 |

Phase 1 and phase 2 were merged as source candidates 0.1.0 and 0.2.0. Phase 3 was merged in [PR #37](https://github.com/wauprianto/StatCore/pull/37) covering all 39 method IDs. The subsequent CRAN preparation candidate 0.3.0 adds submission metadata and help documentation without changing the statistical runtime. See [phase-3 validation](r-sdk-phase3-validation.md) for exact evidence and known discrepancies. No phases imply CRAN acceptance. The candidate can qualify with a documented
subset if it is robust and useful on its own. Do not submit repeatedly at each
minor internal development step.

## Submission procedure (not authorization to submit)

Based on [CRAN Repository Policy](https://cran.r-project.org/web/packages/policies.html),
[Checklist](https://cran.r-project.org/web/packages/submission_checklist.html)
and [Writing R Extensions](https://cran.r-project.org/doc/manuals/R-exts.html),
reviewed 2027-01-02.

- Verify Authors@R correctly identifies the copyright holders, authors and one
  responsible human maintainer. The maintainer's public email must be working
  and accept CRAN notifications. A private personal address may not be
  exposed, and an invalid or noreply address is not submission-ready. The owner approved a dedicated public Gmail account, recorded in DESCRIPTION;
  the matching Google account was verified in its account settings.
  Do not publish credentials, private personal email, or mailbox content.
- Ensure source is minimal, no unnecessary dependencies, no external software
  downloads or telemetry during install/load/tests, and no changes to the
  user's files/global workspace. Examples should run quickly. Confirm legal
  attribution of copied/adapted materials; avoid bundled third-party code
  where native R public APIs suffice.
- Review DESCRIPTION, NAMESPACE, LICENSE, manual pages, examples, tests,
  NEWS, citation guidance and URL checks. Source distribution contains no
  binaries or credentials. Do not include private or real user datasets.
- Build with current R release/R-patched. Check with R-devel when possible;
  otherwise accurately explain the actual runtime used in submission comments.
  Supplement using [Win-builder](https://win-builder.r-project.org/) and if
  appropriate macOS checks only after approval to send the candidate externally.
- Request explicit approval of the exact tarball, public maintainer contact,
  and submission details. Submit once through
  <https://cran.r-project.org/submit.html> and have the maintainer confirm
  via email. Follow CRAN feedback; do not send duplicate pending uploads.
- A submission is not a published package. Report availability only after
  acceptance, official CRAN record and verified clean installation from CRAN.

## Suggested first-submission comment (draft, not sent)

This is the initial release of a native R interface for the StatCore project.
It provides a documented cross-language method vocabulary, structured outputs
and reproducible checks against the Python and TypeScript implementations.
The R 0.3.0 candidate implements all 39 documented method identifiers in the existing
StatCore method catalog. Distribution operation availability differs by runtime
and two inherited subnormal-tail discrepancies are documented; method coverage
does not imply universal numerical equivalence. It operates locally with no need to install Python or
Node.js for ordinary use. See the [exact source artifact review](r-sdk-cran-preparation.md) for verified
checks, pending approval, and a submission comment draft. Do not submit until
the owner approves that exact archive.
