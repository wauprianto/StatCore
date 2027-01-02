# StatCore native R SDK (0.3.0 review candidate)

This candidate implements a **complete 39-method catalog** of the established StatCore
1.2.3 common contract. It runs entirely in R with its standard statistical
library; neither Python, JavaScript, a network service, nor a remote
execution engine is required. It is not published on CRAN and its version
does not imply identical distribution operation support or universal numerical equivalence.

> Development candidate only. The designated public maintainer contact is
> recorded in DESCRIPTION. Mailbox verification, completed pre-submission
> checks, and separate owner approval are still required before any CRAN
> submission.

## Install source and use

From the repository root:

```sh
R CMD INSTALL packages/r
```

```r
library(statcorelabs)
r <- statcore_analyze(
  "ttest.welch", group_a = c(70, 75, 80, 72, 78),
  group_b = c(85, 88, 90, 82, 87)
)
r$pValue
r$confidenceInterval
r$warnings
statcore_methods()
# Cite the installed R package (no DOI is assigned to this candidate):
citation("statcorelabs")
```

The local request format matches the Python/TypeScript method identifiers and
snake_case parameter names:

```r
req <- list(method = "describe", params = list(values = c(1, 2, 3, 4, 5)))
statcore_run_request(req)
```

Result lists use explicit `NULL` values for inapplicable fields, named lists
for objects, and unnamed lists for arrays. For interoperable JSON use the native `statcore_to_json(result)`.
It retains round-trip numeric precision, including very small tails and
interval levels near one. Generic serializers that round numeric values
(e.g. short-decimal JSON formatting) can alter the contract's boundary values. Provenance distinguishes native R SDK 0.3.0 from the 1.2.3
reference contract; version metadata must not be interpreted as identical
release coverage.

## Coverage

| Category | Native method identifiers |
|---|---|
| Descriptive | describe |
| Inference | ttest.one, ttest.welch, ttest.pooled, ttest.paired, ztest.one, ztest.two |
| Group comparison | anova.oneway, anova.welch, anova.posthoc_welch |
| Rank inference | rank.kruskal, rank.mannwhitney, rank.mannwhitney_exact, rank.wilcoxon, rank.wilcoxon_exact |
| Diagnostics | diagnostics.levene, diagnostics.normality, diagnostics.outliers, diagnostics.vif |
| Effect size | effect.hedges_g |
| Distributions | distribution |
| Intervals | ci.mean, ci.wilson, ci.proportion_exact, ci.median_exact |
| Correlation | pearson, spearman |
| Association | chisquare |
| Multiple comparisons | adjust.pvalues |
| Regression | regression.linear, regression.linear_hc3, regression.logistic, regression.probit, regression.poisson |
| Power planning | power.means, power.proportions |
| Bayesian | bayes.beta_binomial |
| Resampling | permutation.mean, bootstrap.mean |

The five regression methods use a centered/scaled full-rank design (maximum
5,000 rows and 20 predictors), transform estimates to original units and expose
in-sample diagnostics. HC3 is not cluster-robust. Binary logit and probit reject
unreliable separated/nonconvergent solutions; Poisson is a log-link count model,
with overdispersion warning rather than automatic model selection. Probit
standard errors use observed information, with expected-information leverage.
Seeded bootstrap/permutation methods share xorshift32 state transitions with
Python and TypeScript, including the entire nonzero unsigned 32-bit seed range.
Repetitions 100–20,000 and total draws <=2,000,000 bound execution cost; the
generator is not for cryptography. Bayesian intervals describe posterior
credibility, not frequentist coverage. Power planning uses the equal-arm
normal approximation.

The exact rank methods retain tied doubled-midrank counts in bounded integer
limbs; permutation totals are exact decimal strings (pooled size/pairs <=64).
Asymptotic rank tests use no continuity correction. The distribution method
implements the Python surface; binomial, log survival, and chi-square PDF/PPF
are not available in the TypeScript 1.2.3 surface. Two known legacy SciPy
subnormal p-value underflows are not silently reproduced in R; see the
[phase-3 validation record](https://github.com/wauprianto/StatCore/blob/main/docs/r-sdk-phase3-validation.md).

Unknown method IDs return `UNSUPPORTED_METHOD` and are not approximated with
unreviewed substitutes. The exact median interval uses integer binomial
counts represented with bounded radix limbs, so threshold comparisons
avoid loss of precision with large integer counts. Clopper-Pearson and
t-based intervals use base R quantile functions.

All tests must distinguish availability of an implementation, numerical
agreement under tested inputs and scientific validity under actual study
design/assumptions. Do not treat a green CI matrix as universal accuracy.
See the [CRAN review checklist](https://github.com/wauprianto/StatCore/blob/main/docs/cran-submission.md) and the
[common method reference](https://github.com/wauprianto/StatCore/blob/main/docs/methods.md).

## Bahasa Indonesia

Kandidat SDK R 0.3.0 menyediakan **39 dari 39 metode** dari kontrak StatCore
1.2.3. Perhitungan berjalan langsung dengan R dan pustaka standar
`stats`, tanpa Python, JavaScript, ataupun layanan jaringan. Gunakan
`R CMD INSTALL packages/r` dari root repositori untuk mencoba kandidat
sumber ini. Belum dipublikasikan di CRAN.

Statistik, interval, asumsi, peringatan, kode kesalahan dan versi disertakan
pada hasil. ID metode yang tidak dikenal menampilkan
`UNSUPPORTED_METHOD`, bukan perhitungan perkiraan. Hasil teruji
tidak berarti semua desain penelitian atau kondisi data telah divalidasi.
