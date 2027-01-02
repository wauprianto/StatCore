# StatCore native R SDK (0.1.0 review candidate)

This candidate implements a **16-method subset** of the established StatCore
1.2.3 common contract. It runs entirely in R with its standard statistical
library; neither Python, JavaScript, a network service, nor a remote
execution engine is required. It is not published on CRAN and its version
does not imply parity with every StatCore Python or TypeScript method.

> Development candidate only. A working public maintainer email, R-devel
> review, broader validation, and separate owner approval are still required
> before any CRAN submission. The placeholder email in DESCRIPTION is not
> a valid submission contact.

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
(e.g. short-decimal JSON formatting) can alter the contract's boundary values. Provenance distinguishes native R SDK 0.1.0 from the 1.2.3
reference contract; version metadata must not be interpreted as identical
release coverage.

## Coverage

| Category | Native method identifiers |
|---|---|
| Descriptive | describe |
| Inference | ttest.one, ttest.welch, ttest.pooled, ttest.paired |
| Intervals | ci.mean, ci.wilson, ci.proportion_exact, ci.median_exact |
| Correlation | pearson, spearman |
| Independent groups | anova.oneway, anova.welch, rank.kruskal |
| Association | chisquare |
| Multiple comparisons | adjust.pvalues |

Use an unnamed list of 2–30 independent samples with at least two finite
observations per sample and up to 50,000 in total. Welch requires a positive
variance in every group. Kruskal–Wallis adjusts for ties and warns when any
sample has fewer than five observations. A significant omnibus result alone
does not identify which groups differ.

```r
groups <- list(c(3, 4, 6, 9, 9), c(8, 9, 10, 12, 17), c(4, 4, 5, 7, 8))
statcore_analyze("anova.welch", groups = groups)
statcore_analyze("rank.kruskal", groups = groups)
```

Other methods return `UNSUPPORTED_METHOD` and are not approximated with
unreviewed substitutes. The exact median interval uses integer binomial
counts represented with bounded radix limbs, so threshold comparisons
avoid loss of precision with large integer counts. Clopper-Pearson and
t-based intervals use base R quantile functions.

All tests must distinguish availability of an implementation, numerical
agreement under tested inputs and scientific validity under actual study
design/assumptions. Do not treat a green CI matrix as universal accuracy.
See the [CRAN review checklist](../../docs/cran-submission.md) and the
[common method reference](../../docs/methods.md).

## Bahasa Indonesia

Kandidat SDK R 0.1.0 menyediakan **16 dari 39 metode** dari kontrak StatCore
1.2.3. Perhitungan berjalan langsung dengan R dan pustaka standar
`stats`, tanpa Python, JavaScript, ataupun layanan jaringan. Gunakan
`R CMD INSTALL packages/r` dari root repositori untuk mencoba kandidat
sumber ini. Belum dipublikasikan di CRAN.

Untuk membandingkan kelompok independen, masukkan 2–30 kelompok dalam
`groups` tanpa nama, masing-masing minimal dua angka hingga total 50.000
observasi. Gunakan ANOVA klasik untuk asumsi varians sama. ANOVA Welch
memerlukan varians positif pada tiap kelompok. Kruskal–Wallis mengoreksi
peringkat yang sama. Hasil uji global belum menentukan pasangan yang berbeda.

Statistik, interval, asumsi, peringatan, kode kesalahan dan versi disertakan
pada hasil. Metode yang belum tersedia menampilkan
`UNSUPPORTED_METHOD`, bukan perhitungan perkiraan. Hasil teruji
tidak berarti semua desain penelitian atau kondisi data telah divalidasi.
