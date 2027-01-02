library(statcorelabs)

near <- function(x, y, tol = 1e-10) {
    stopifnot(isTRUE(all.equal(x, y, tolerance = tol, check.attributes = FALSE)))
}
ok <- function(method, ...) {
    r <- statcore_analyze(method, ...)
    stopifnot(identical(r$status, "ok"), is.null(r$error),
              identical(r$provenance$runtime, "r"),
              identical(r$provenance$sdk, "0.1.0"))
    r
}
invalid <- function(method, code, ...) {
    r <- statcore_analyze(method, ...)
    stopifnot(identical(r$status, "invalid"), identical(r$error$code, code))
}

stopifnot(length(statcore_methods()) == 16L, !anyDuplicated(statcore_methods()))
a <- c(1, 2, 3, 4, 5)
b <- c(2, 2, 4, 8, 10)
d <- ok("describe", values = a)
near(d$details$mean, 3)
near(d$details$variance, 2)
near(d$details$sampleVariance, 2.5)
near(d$details$excessKurtosis, -1.2)
near(ok("describe", values = c(1, NA, 3), nan_policy = "omit")$details$mean, 2)

for (alt in c("two-sided", "less", "greater")) {
    r_alt <- if (alt == "two-sided") "two.sided" else alt
    for (method in c("ttest.one", "ttest.welch", "ttest.pooled", "ttest.paired")) {
        if (method == "ttest.one") {
            actual <- ok(method, values = a, mu = 1, alternative = alt)
            ref <- stats::t.test(a, mu = 1, alternative = r_alt)
        } else {
            actual <- ok(method, group_a = a, group_b = b, alternative = alt)
            ref <- stats::t.test(a, b, paired = method == "ttest.paired",
                                 var.equal = method == "ttest.pooled", alternative = r_alt)
        }
        near(actual$statistic, unname(ref$statistic))
        near(actual$pValue, ref$p.value)
        near(actual$df, unname(ref$parameter))
        near(if (is.null(actual$confidenceInterval$low)) -Inf else actual$confidenceInterval$low,
             ref$conf.int[1])
        near(if (is.null(actual$confidenceInterval$high)) Inf else actual$confidenceInterval$high,
             ref$conf.int[2])
    }
}
# Split-origin contrasts survive large offsets without subtracting rounded means.
aa <- c(0, 2, 4, 6, 10)
bb <- c(2, 6, 8, 12, 14)
near(ok("ttest.welch", group_a = aa + 1e16, group_b = bb + 1e16)$pValue,
     ok("ttest.welch", group_a = aa, group_b = bb)$pValue)
invalid("describe", "INVALID_INPUT_OR_RANGE", values = c(0, 1e-170))
invalid("ttest.one", "DEGENERATE_VARIANCE", values = rep(1, 4))
invalid("ttest.paired", "LENGTH_MISMATCH", group_a = 1:3, group_b = 1:4)
invalid("describe", "NONFINITE_VALUE", values = c(1, Inf), nan_policy = "omit")
invalid("describe", "NONFINITE_VALUE", values = c(1, NA))
invalid("describe", "INVALID_INPUT_OR_RANGE", bogus = TRUE)
invalid("ttest.one", "INVALID_ALPHA", values = a, alpha = 0)
invalid("ttest.one", "INVALID_ALTERNATIVE", values = a, alternative = "bad")
stopifnot(statcore_analyze("regression.poisson", x = 1:4, y = 1:4)$status == "unsupported")
stopifnot(statcore_run_request(list(method = "ttest.one", params = list(method = "x")))$status == "invalid")

ci <- ok("ci.mean", values = a)
near(c(ci$confidenceInterval$low, ci$confidenceInterval$high),
     unname(stats::t.test(a)$conf.int))
stopifnot(identical(ok("ci.mean", values = rep(2, 4))$warnings, list("CONSTANT_SAMPLE")))
for (n in c(10, 25, 50, 100)) {
    for (k in c(0, floor(n/2), n)) {
        ci <- ok("ci.proportion_exact", k = k, n = n)
        near(c(ci$confidenceInterval$low, ci$confidenceInterval$high),
             unname(stats::binom.test(k, n)$conf.int))
        wilson <- ok("ci.wilson", k = k, n = n)
        stopifnot(0 <= wilson$confidenceInterval$low,
                  wilson$confidenceInterval$high <= 1)
    }
}
invalid("ci.proportion_exact", "RESOURCE_LIMIT", k = 1, n = 100001)
invalid("ci.wilson", "INVALID_COUNTS", k = 2.2, n = 10)

# Independent binomial tail/order-statistic oracle at small and large n.
for (n in c(6, 7, 12, 52, 53, 100, 1000)) {
    m <- ok("ci.median_exact", values = seq_len(n))
    lower <- m$details$lowerOrder
    stopifnot(2 * stats::pbinom(lower - 1, n, 0.5) <= 0.05 + 1e-14,
              2 * stats::pbinom(lower, n, 0.5) > 0.05 - 1e-14,
              m$confidenceInterval$low == lower,
              m$confidenceInterval$high == n - lower + 1)
    near(m$details$attainedCoverage, 1 - 2 * stats::pbinom(lower - 1, n, .5))
}
# Exact dyadic threshold selects k=1 at equality.
med <- ok("ci.median_exact", values = 1:4, alpha = 0.125)
stopifnot(med$details$lowerOrder == 1)
invalid("ci.median_exact", "INSUFFICIENT_SAMPLE", values = 1:4)
invalid("ci.median_exact", "RESOURCE_LIMIT", values = 1:1001)

pearson <- ok("pearson", group_a = a, group_b = b)
ref <- stats::cor.test(a, b, method = "pearson")
near(pearson$statistic, unname(ref$estimate))
near(pearson$pValue, ref$p.value)
spearman <- ok("spearman", group_a = a, group_b = b)
ref <- stats::cor.test(a, b, method = "spearman", exact = FALSE)
near(spearman$statistic, unname(ref$estimate))
near(spearman$pValue, ref$p.value)
invalid("pearson", "DEGENERATE_VARIANCE", group_a = rep(1, 3), group_b = 1:3)
invalid("spearman", "DEGENERATE_VARIANCE", group_a = rep(1, 3), group_b = 1:3)
perfect <- ok("pearson", group_a = 1:4, group_b = 4:1)
stopifnot(perfect$pValue == 0,
          "P_ZERO_CHECK_PRECISION_OR_BOUNDARY" %in% unlist(perfect$warnings))

tbl <- matrix(c(10, 20, 30, 40), 2, byrow = TRUE)
chi <- ok("chisquare", table = tbl)
ref <- stats::chisq.test(tbl, correct = FALSE)
near(chi$statistic, unname(ref$statistic))
near(chi$pValue, ref$p.value)
near(do.call(rbind, lapply(chi$details$expected, unlist)), ref$expected)
invalid("chisquare", "INVALID_COUNTS", table = matrix(c(0, 0, 1, 2), 2, byrow = TRUE))
for (correction in c("holm", "bonferroni", "bh", "benjamini-hochberg", "fdr_bh")) {
    p <- c(0.01, 0.04, 0.99, 0.01, 0)
    adj <- ok("adjust.pvalues", values = p, correction = correction)
    method <- if (correction %in% c("bh", "benjamini-hochberg", "fdr_bh")) "BH" else correction
    near(unlist(adj$details$adjustedPValues), stats::p.adjust(p, method))
}
stopifnot(ok("adjust.pvalues", values = 0.01)$details$rejectedCount == 1)
invalid("adjust.pvalues", "INVALID_PROBABILITY", values = c(-.5, .2))
stopifnot(statcore_run_request(list(method = "describe",
                                  params = list(values = list(1, NULL, 3),
                                                nan_policy = "omit")))$details$mean == 2)
# Independent references for unequal group sizes, variances and tied ranks.
g <- list(c(1, 1, 2, 3, 4), c(3, 4, 7, 8, 12, 20), c(1, 3, 3, 8))
y <- unlist(g)
id <- factor(rep(seq_along(g), lengths(g)))
for (method in c("anova.oneway", "anova.welch")) {
    ref <- stats::oneway.test(y ~ id, var.equal = method == "anova.oneway")
    result <- ok(method, groups = g)
    near(result$statistic, unname(ref$statistic))
    near(result$pValue, ref$p.value)
    near(result$df, ref$parameter[[2L]])
    near(result$statistic, ok(method, groups = lapply(g, function(x) x + 1e12))$statistic)
}
kw <- ok("rank.kruskal", groups = g)
reference <- stats::kruskal.test(g)
near(kw$statistic, unname(reference$statistic))
near(kw$pValue, reference$p.value)
near(unlist(kw$details$meanRanks), as.numeric(tapply(rank(y), id, mean)))
stopifnot(identical(kw$warnings, list("SMALL_SAMPLE_ASYMPTOTIC")))
large <- list(rep(0:4, 5000), rep(2:6, 5000))
near(ok("rank.kruskal", groups = large)$statistic, unname(stats::kruskal.test(large)$statistic))
for (method in c("anova.oneway", "anova.welch", "rank.kruskal")) {
    invalid(method, "INVALID_SHAPE", groups = list(1:3))
    invalid(method, "INVALID_SHAPE", groups = list(1:3, list(1, 2:4)))
    invalid(method, "INSUFFICIENT_SAMPLE", groups = list(1:3, 1))
    invalid(method, "NONFINITE_VALUE", groups = list(1:3, c(1, NA_real_)))
    invalid(method, "DEGENERATE_VARIANCE", groups = list(c(2, 2), c(2, 2)))
    invalid(method, "RESOURCE_LIMIT", groups = rep(list(1:3), 31))
    invalid(method, "RESOURCE_LIMIT", groups = list(1:25000, 1:25001))
}
invalid("anova.welch", "DEGENERATE_VARIANCE", groups = list(c(1, 1), 2:6))
stopifnot(ok("anova.oneway", groups = list(c(1, 1), 2:6))$statistic > 0)

cat("Native R SDK: 16 method coverage, independent R references and edge tests passed.\n")
wire <- statcore_to_json(ok("ci.wilson", k = 1, n = 2^53 - 1, alpha = 1e-16))
stopifnot(grepl('"level":0.99999999999999989', wire, fixed = TRUE),
          grepl('"warnings":[]', wire, fixed = TRUE))
wire2 <- statcore_to_json(ok("describe", values = c(1, 2)))
stopifnot(grepl('"assumptions":{}', wire2, fixed = TRUE),
          grepl('"warnings":["UNDEFINED_MOMENTS_ARE_NULL"]', wire2, fixed = TRUE),
          grepl('"hypothesis":null', wire2, fixed = TRUE))
escaped <- ok("describe", values = 1:4)
escaped$details$fixture <- paste0('quote', intToUtf8(34L), 'slash', intToUtf8(92L),
                                  intToUtf8(1L), intToUtf8(10L), intToUtf8(8800L))
escaped_json <- statcore_to_json(escaped)
stopifnot(grepl(paste0('quote', intToUtf8(92L), intToUtf8(34L), 'slash',
                       intToUtf8(92L), intToUtf8(92L), intToUtf8(92L), 'u0001',
                       intToUtf8(92L), 'u000a', intToUtf8(8800L)),
                escaped_json, fixed = TRUE))
fails_json <- function(x) inherits(try(statcore_to_json(x), silent = TRUE), "try-error")
malformed <- ok("describe", values = 1:4)
malformed$details$fixture <- Inf
stopifnot(fails_json(malformed))
malformed$details$fixture <- c(1, 2)
stopifnot(fails_json(malformed))
malformed$details <- structure(list(1, 2), names = c("same", "same"))
stopifnot(fails_json(malformed))
cat("Native R JSON: precision, list shapes and escaping regressions passed.\n")
