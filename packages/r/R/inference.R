.sc_describe <- function(values, nan_policy = "raise") {
    g <- .sc_samples(values, policy = nan_policy, minimum = 1L)
    a <- g$a
    n <- length(a)
    c <- .sc_center(a)
    q <- stats::quantile(a - c$origin, probs = c(.25, .5, .75),
                        type = 7, names = FALSE)
    sd <- .sc_sd(c$dev, n)
    ssd <- if (n > 1L) .sc_sd(c$dev, n - 1L) else NULL
    variance <- .sc_var(sd)
    sample <- if (is.null(ssd)) NULL else .sc_var(ssd)
    z <- if (sd > 0) c$dev / sd else c$dev
    u3 <- if (sd > 0 && n > 2L) sqrt(n * (n - 1)) / (n - 2) * mean(z^3) else NULL
    u4 <- if (sd > 0 && n > 3L) {
        # Bias-corrected Fisher excess kurtosis, not Pearson kurtosis.
        ((n^2 - 1) * mean(z^4) - 3 * (n - 1)^2) / ((n - 2) * (n - 3))
    } else NULL
    list(sampleSizes = g$ns, options = list(nanPolicy = nan_policy, quantile = "type7"),
         details = list(count = n, missing = g$ns$A$omitted, mean = .sc_mean(c),
                        median = c$origin + q[2], min = min(a), max = max(a),
                        q1 = c$origin + q[1], q3 = c$origin + q[3],
                        iqr = q[3] - q[1], variance = variance, sd = sd,
                        sampleVariance = sample, sampleSd = ssd,
                        skew = u3, excessKurtosis = u4),
         warnings = if (sd > 0 && n > 3L) list() else list("UNDEFINED_MOMENTS_ARE_NULL"))
}

.sc_t <- function(g, mu, alpha, alt, policy, pooled = FALSE, paired = FALSE,
                  one = FALSE) {
    a <- g$a
    b <- g$b
    assumptions <- c("independentUnits", "normalMeans")
    label <- if (is.null(b)) "mean" else "mean(A)-mean(B)"
    if (paired) {
        a <- a - b
        .sc_finite(a)
        b <- NULL
        assumptions <- c(assumptions, "matchedPairs")
    }
    n <- length(a)
    ac <- .sc_center(a)
    value <- .sc_mean(ac)
    contrast <- .sc_contrast(ac, list(origin = mu, offset = 0))
    df <- n - 1
    denom <- .sc_sd(ac$dev, df)
    se <- denom / sqrt(n)
    definition <- if (paired) "sample SD of differences" else "sample SD"
    if (!is.null(b)) {
        bc <- .sc_center(b)
        value <- contrast <- .sc_contrast(ac, bc)
        m <- length(b)
        df <- n + m - 2
        sa <- denom
        sb <- .sc_sd(bc$dev, m - 1)
        denom <- .sc_hypot(sa * sqrt((n - 1) / df), sb * sqrt((m - 1) / df))
        definition <- "pooled within-group SD"
        if (pooled) {
            assumptions <- c(assumptions, "equalVariance")
            se <- denom * sqrt(1 / n + 1 / m)
        } else {
            x <- sa / sqrt(n)
            y <- sb / sqrt(m)
            se <- .sc_hypot(x, y)
            if (se == 0) .sc_invalid(if (sa == 0 && sb == 0) "DEGENERATE_VARIANCE" else
                                      "INVALID_INPUT_OR_RANGE")
            df <- 1 / ((x / se)^4 / (n - 1) + (y / se)^4 / (m - 1))
        }
    }
    if (denom == 0) .sc_invalid("DEGENERATE_VARIANCE")
    if (se == 0 || !is.finite(se)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    t <- contrast / se
    ci <- .sc_tbounds(label, value, se, df, alpha, alt, if (is.null(b)) ac else NULL)
    warnings <- if (value %in% c(ci$low, ci$high)) list("INTERVAL_ROUNDED_TO_ESTIMATE") else list()
    .sc_inference(
        label, mu, alt, alpha, do.call(.sc_assumptions, as.list(assumptions)),
        statistic = t, pValue = .sc_ttail(t, df, alt), df = df, sampleSizes = g$ns,
        estimate = .sc_estimate(label, value), confidenceInterval = ci, warnings = warnings,
        effectSize = list(name = "Cohen d", value = contrast / denom, definition = definition),
        options = list(nanPolicy = policy, alternative = alt, null = mu,
                       equalVar = if (is.null(b)) NULL else pooled),
        details = list(standardError = se), float_null = one)
}

.sc_t_one <- function(values, mu = 0, alpha = .05, alternative = "two-sided",
                      nan_policy = "raise") {
    g <- .sc_samples(values, policy = nan_policy)
    .sc_t(g, .sc_real(mu), alpha, alternative, nan_policy, one = TRUE)
}
.sc_t_welch <- function(group_a, group_b, alpha = .05, alternative = "two-sided",
                        nan_policy = "raise") {
    g <- .sc_samples(group_a, group_b, two = TRUE, policy = nan_policy)
    .sc_t(g, 0, alpha, alternative, nan_policy)
}
.sc_t_pooled <- function(group_a, group_b, alpha = .05, alternative = "two-sided",
                         nan_policy = "raise") {
    g <- .sc_samples(group_a, group_b, two = TRUE, policy = nan_policy)
    .sc_t(g, 0, alpha, alternative, nan_policy, pooled = TRUE)
}
.sc_t_paired <- function(group_a, group_b, alpha = .05, alternative = "two-sided",
                         nan_policy = "raise") {
    g <- .sc_samples(group_a, group_b, two = TRUE, paired = TRUE, policy = nan_policy)
    .sc_t(g, 0, alpha, alternative, nan_policy, paired = TRUE)
}

.sc_ci_mean <- function(values, alpha = .05, nan_policy = "raise") {
    g <- .sc_samples(values, policy = nan_policy)
    c <- .sc_center(g$a)
    n <- length(g$a)
    avg <- .sc_mean(c)
    s <- .sc_sd(c$dev, n - 1)
    se <- s / sqrt(n)
    if (s != 0 && se == 0) .sc_invalid("INVALID_INPUT_OR_RANGE")
    ci <- .sc_tbounds("mean", avg, se, n - 1, alpha, "two-sided", c)
    warnings <- if (s == 0) list("CONSTANT_SAMPLE") else list()
    if (s != 0 && avg %in% c(ci$low, ci$high))
        warnings <- c(warnings, list("INTERVAL_ROUNDED_TO_ESTIMATE"))
    list(estimate = .sc_estimate("mean", avg), df = n - 1, sampleSizes = g$ns,
         alpha = alpha, confidenceInterval = ci, warnings = warnings,
         options = list(nanPolicy = nan_policy),
         assumptions = .sc_assumptions("independent", "normalMeans"))
}

.sc_ci_wilson <- function(k, n, alpha = .05) .sc_score_wilson(k,n,alpha,"two-sided")

.sc_score_wilson <- function(k, n, alpha = .05, alternative = "two-sided") {
    kn <- .sc_count(k, n)
    k <- kn[1]
    n <- kn[2]
    successes <- min(k, n - k)
    p <- successes / n
    q <- (n - successes) / n
    z <- stats::qnorm(alpha / if (alternative=="two-sided") 2 else 1, lower.tail = FALSE)
    d <- 1 + z^2 / n
    center <- (p + z^2 / (2 * n)) / d
    h <- z * sqrt((p * q + z^2 / (4 * n)) / n) / d
    lo <- center - h
    hi <- center + h
    if (k > n - k) {
        old <- lo
        lo <- 1 - hi
        hi <- 1 - old
    }
    lo <- if (k == 0 || alternative=="less") 0 else max(0, min(1, lo))
    hi <- if (k == n || alternative=="greater") 1 else max(0, min(1, hi))
    list(estimate = .sc_estimate("proportion", k / n, "proportion"), alpha = alpha,
         sampleSizes = list(A = .sc_sizes(n)),
         confidenceInterval = .sc_interval("proportion", lo, hi, alpha, "Wilson"),
         assumptions = .sc_assumptions("independentBernoulli"))
}

.sc_ci_proportion_exact <- function(k, n, alpha = .05) {
    kn <- .sc_count(k, n)
    k <- kn[1]
    n <- kn[2]
    if (n > 100000) .sc_invalid("RESOURCE_LIMIT")
    lo <- if (k == 0) 0 else stats::qbeta(alpha / 2, k, n - k + 1)
    hi <- if (k == n) 1 else 1 - stats::qbeta(alpha / 2, n - k, k + 1)
    list(alpha = alpha, estimate = .sc_estimate("proportion", k / n, "proportion"),
         sampleSizes = list(A = .sc_sizes(n)),
         confidenceInterval = .sc_interval("proportion", lo, hi, alpha, "Clopper-Pearson"),
         assumptions = .sc_assumptions("independentBernoulli", "constantProbability"),
         warnings = list("CONSERVATIVE_DISCRETE_COVERAGE"))
}

# For the exact median interval, retain integer binomial coefficients in base
# 2^26 limbs. Small-integer multiplication/division stays below 2^53.
.sc_big_base <- 2^26
.sc_big_trim <- function(x) {
    while (length(x) > 1L && x[length(x)] == 0) x <- x[-length(x)]
    x
}
.sc_big_add <- function(a, b) {
    n <- max(length(a), length(b))
    length(a) <- n
    length(b) <- n
    a[is.na(a)] <- 0
    b[is.na(b)] <- 0
    out <- numeric(n)
    carry <- 0
    for (i in seq_len(n)) {
        t <- a[i] + b[i] + carry
        carry <- floor(t / .sc_big_base)
        out[i] <- t - carry * .sc_big_base
    }
    if (carry) out <- c(out, carry)
    out
}
.sc_big_mul <- function(a, k) {
    out <- numeric(length(a))
    carry <- 0
    for (i in seq_along(a)) {
        t <- a[i] * k + carry
        carry <- floor(t / .sc_big_base)
        out[i] <- t - carry * .sc_big_base
    }
    if (carry) out <- c(out, carry)
    .sc_big_trim(out)
}
.sc_big_div <- function(a, k) {
    out <- numeric(length(a))
    rem <- 0
    for (i in rev(seq_along(a))) {
        t <- rem * .sc_big_base + a[i]
        q <- floor(t / k)
        rem <- t - q * k
        out[i] <- q
    }
    if (rem != 0) .sc_invalid("INVALID_INPUT_OR_RANGE")
    .sc_big_trim(out)
}
.sc_big_from_double <- function(x) {
    x <- floor(x)
    limbs <- numeric()
    repeat {
        q <- floor(x / .sc_big_base)
        limbs <- c(limbs, x - q * .sc_big_base)
        if (q == 0) break
        x <- q
    }
    limbs
}
.sc_big_le <- function(a, b) {
    if (length(a) != length(b)) return(length(a) < length(b))
    for (i in rev(seq_along(a))) {
        if (a[i] != b[i]) return(a[i] < b[i])
    }
    TRUE
}
.sc_ci_median_exact <- function(values, alpha = .05) {
    if (is.list(values) && any(vapply(values, function(v) is.list(v) || length(v) > 1L,
                                      logical(1L))))
        .sc_invalid("INVALID_SHAPE")
    a <- .sc_vector(values, cap = 1000, exact = TRUE)
    if (!length(a)) .sc_invalid("INSUFFICIENT_SAMPLE")
    x <- sort(a)
    n <- length(x)
    # 2 * cumulative / 2^n <= alpha iff cumulative <= floor(alpha*2^(n-1)).
    limit <- .sc_big_from_double(alpha * 2^(n - 1))
    cumulative <- 0
    term <- 1
    k <- 0
    for (j in seq_len(floor((n + 1) / 2)) - 1L) {
        candidate <- .sc_big_add(cumulative, term)
        if (!.sc_big_le(candidate, limit)) break
        cumulative <- candidate
        k <- j + 1L
        term <- .sc_big_div(.sc_big_mul(term, n - j), j + 1)
    }
    if (!k) .sc_invalid("INSUFFICIENT_SAMPLE")
    if (n %% 2) {
        mid <- x[(n + 1) / 2]
    } else {
        left <- x[n / 2]
        right <- x[n / 2 + 1]
        mid <- if (is.finite(left + right)) (left + right) / 2 else left / 2 + right / 2
    }
    coverage <- 1 - sum(cumulative * 2^(26 * (seq_along(cumulative) - 1) - n + 1))
    warnings <- list("CONSERVATIVE_DISCRETE_COVERAGE")
    if (anyDuplicated(x)) warnings <- c(warnings, list("TIES_COVERAGE_AT_LEAST_NOMINAL"))
    list(alpha = alpha, estimate = .sc_estimate("median", mid),
         sampleSizes = list(A = .sc_sizes(n)),
         confidenceInterval = .sc_interval("median", x[k], x[n - k + 1], alpha,
                                           "exact order statistics"),
         assumptions = .sc_assumptions("independent", "commonDistribution", "continuousAtMedian"),
         details = list(attainedCoverage = coverage, lowerOrder = k, upperOrder = n - k + 1),
         warnings = warnings)
}

.sc_unit <- function(values) {
    origin <- values[1L]
    span <- max(abs(min(values) - origin), abs(max(values) - origin))
    if (is.infinite(span)) {
        origin <- 0
        span <- max(abs(values))
    }
    scaled <- (values - origin) / span
    avg <- mean(scaled)
    dev <- scaled - avg
    norm <- sqrt(sum(dev * dev))
    if (norm < 1e-12 * abs(origin / span + avg)) .sc_invalid("NEAR_CONSTANT")
    dev / norm
}

.sc_pearson <- function(group_a, group_b, alpha = .05, alternative = "two-sided",
                        nan_policy = "raise") {
    g <- .sc_samples(group_a, group_b, two = TRUE, paired = TRUE, minimum = 3,
                     policy = nan_policy)
    if (min(g$a) == max(g$a) || min(g$b) == max(g$b))
        .sc_invalid("DEGENERATE_VARIANCE")
    x <- .sc_unit(g$a)
    y <- .sc_unit(g$b)
    r <- max(-1, min(1, sum(x * y)))
    sine <- sqrt(sum((x - y)^2) * sum((x + y)^2)) / 2
    if (sine == 0) r <- if (r > 0) 1 else -1
    df <- length(x) - 2
    t <- if (sine == 0) r * Inf else r * sqrt(df) / sine
    .sc_inference("rho", 0, alternative, alpha,
                  .sc_assumptions("independentPairs", "bivariateNormal"),
                  statistic = r, pValue = .sc_ttail(t, df, alternative),
                  estimate = .sc_estimate("Pearson r", r, "correlation"),
                  sampleSizes = g$ns, options = list(alternative = alternative, nanPolicy = nan_policy))
}

.sc_spearman <- function(group_a, group_b, alpha = .05, alternative = "two-sided",
                         nan_policy = "raise") {
    g <- .sc_samples(group_a, group_b, two = TRUE, paired = TRUE, minimum = 3,
                     policy = nan_policy, cap_total = 50000)
    if (min(g$a) == max(g$a) || min(g$b) == max(g$b))
        .sc_invalid("DEGENERATE_VARIANCE")
    n <- length(g$a)
    x <- rank(g$a, ties.method = "average") - (n + 1) / 2
    y <- rank(g$b, ties.method = "average") - (n + 1) / 2
    rho <- min(1, max(-1, sum(x * y) / sqrt(sum(x * x) * sum(y * y))))
    df <- n - 2
    if (abs(rho) >= 1 - 2 * .Machine$double.eps) {
        rho <- sign(rho)
        t <- NULL
        p <- if ((rho > 0 && alternative == "less") ||
                  (rho < 0 && alternative == "greater")) 1 else 0
    } else {
        t <- rho * sqrt(df / ((1 - rho) * (1 + rho)))
        p <- .sc_ttail(t, df, alternative)
    }
    .sc_inference("Spearman rho", 0, alternative, alpha,
                  .sc_assumptions("independentPairs"), statistic = rho, df = df,
                  pValue = p, estimate = .sc_estimate("Spearman rho", rho, "correlation"),
                  sampleSizes = g$ns,
                  warnings = if (n < 500) list("ASYMPTOTIC_SPEARMAN_P_SMALL_SAMPLE_USE_PERMUTATION") else list(),
                  options = list(nanPolicy = nan_policy, alternative = alternative,
                                 pMethod = "asymptotic_student_t"),
                  details = list(tStatistic = t))
}

.sc_chisquare <- function(table, alpha = .05) {
    if (is.matrix(table)) {
        if (!is.numeric(table) || is.complex(table)) .sc_invalid("INVALID_COUNTS")
        x <- table
    } else if (is.list(table) && length(table) >= 2L) {
        if (any(!vapply(table, function(v) is.numeric(v) || is.list(v), logical(1L))) ||
            length(unique(lengths(table))) != 1L) .sc_invalid("INVALID_SHAPE")
        if (sum(lengths(table)) > 1000000) .sc_invalid("RESOURCE_LIMIT")
        x <- do.call(rbind, lapply(table, function(row) {
            vals <- if (is.list(row)) row else as.list(row)
            vapply(vals, function(v) .sc_count(v, 2^53 - 1)[1], numeric(1L))
        }))
    } else {
        .sc_invalid("INVALID_SHAPE")
    }
    if (min(dim(x)) < 2L) .sc_invalid("INVALID_SHAPE")
    if (length(x) > 1000000) .sc_invalid("RESOURCE_LIMIT")
    if (any(!is.finite(x)) || any(x < 0) || any(x != floor(x)) || sum(x) > 2^53 - 1)
        .sc_invalid("INVALID_COUNTS")
    rows <- rowSums(x)
    cols <- colSums(x)
    total <- sum(x)
    if (min(rows) == 0 || min(cols) == 0) .sc_invalid("INVALID_COUNTS")
    expected <- outer(rows, cols) / total
    stat <- sum((x - expected)^2 / expected)
    df <- (nrow(x) - 1) * (ncol(x) - 1)
    small <- min(expected) < 5
    list(statistic = stat, pValue = stats::pchisq(stat, df, lower.tail = FALSE),
         df = df, alpha = alpha, hypothesis = list(H0 = "independent", H1 = "associated",
                                                   alternative = "greater"),
         sampleSizes = list(A = .sc_sizes(total)),
         assumptions = list(independentUnits = "unknown",
                            expectedCountsAtLeast5 = if (small) "violated" else "supported"),
         warnings = if (small) list("SMALL_EXPECTED_COUNT") else list(),
         options = list(correction = FALSE),
         details = list(expected = lapply(seq_len(nrow(expected)),
                                          function(i) .sc_array(expected[i, ]))),
         effectSize = list(name = "Cramer V", value = sqrt(stat / (total * (min(dim(x)) - 1))),
                           definition = "unadjusted"))
}

.sc_adjust <- function(values, correction = "holm", alpha = .05) {
    if (is.list(values) && any(vapply(values, function(v) is.list(v) || length(v) > 1,
                                      logical(1L)))) .sc_invalid("INVALID_SHAPE")
    p <- .sc_vector(values, exact = TRUE, cap = 100000)
    if (!length(p)) .sc_invalid("INSUFFICIENT_SAMPLE")
    if (any(abs(p) > 1e150)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    if (any(p < 0 | p > 1)) .sc_invalid("INVALID_PROBABILITY")
    correction <- .sc_choice(correction, c("holm", "bonferroni", "bh",
                                           "benjamini-hochberg", "fdr_bh"),
                             "INVALID_PARAMETERS")
    if (correction %in% c("benjamini-hochberg", "fdr_bh")) correction <- "bh"
    adjusted <- stats::p.adjust(p, method = if (correction == "bh") "BH" else correction)
    rejected <- adjusted <= alpha
    count <- sum(rejected)
    assumptions <- .sc_assumptions("validPValues")
    warnings <- list()
    if (correction == "bh") {
        assumptions$independenceOrPositiveDependence <- "unknown"
        warnings <- list("BH_DEPENDENCE_ASSUMPTION")
    }
    list(estimate = .sc_estimate("rejections", count, "tests"), alpha = alpha,
         assumptions = assumptions, warnings = warnings, sampleSizes = list(A = .sc_sizes(length(p))),
         options = list(correction = correction),
         details = list(adjustedPValues = .sc_array(adjusted), rejected = .sc_array(rejected),
                        rejectedCount = count))
}

.sc_methods <- function() list(
    "adjust.pvalues" = .sc_adjust, "chisquare" = .sc_chisquare,
    "ci.mean" = .sc_ci_mean, "ci.median_exact" = .sc_ci_median_exact,
    "ci.proportion_exact" = .sc_ci_proportion_exact, "ci.wilson" = .sc_ci_wilson,
    "describe" = .sc_describe, "pearson" = .sc_pearson, "spearman" = .sc_spearman,
    "ttest.one" = .sc_t_one, "ttest.paired" = .sc_t_paired,
    "ttest.pooled" = .sc_t_pooled, "ttest.welch" = .sc_t_welch,
    "ztest.one" = .sc_z_one, "ztest.two" = .sc_z_two,
    "anova.oneway" = .sc_anova_oneway, "anova.welch" = .sc_anova_welch,
    "anova.posthoc_welch" = .sc_posthoc_welch, "rank.kruskal" = .sc_rank_kruskal,
    "rank.mannwhitney" = .sc_rank_mann, "rank.mannwhitney_exact" = .sc_rank_mann_exact,
    "rank.wilcoxon" = .sc_rank_wilcoxon, "rank.wilcoxon_exact" = .sc_rank_wilcoxon_exact,
    "diagnostics.levene" = .sc_levene, "diagnostics.normality" = .sc_normality,
    "diagnostics.outliers" = .sc_outliers, "diagnostics.vif" = .sc_vif,
    "effect.hedges_g" = .sc_hedges, "distribution" = .sc_distribution,
    "regression.linear" = .sc_linear, "regression.linear_hc3" = .sc_linear_hc3,
    "regression.logistic" = .sc_logistic, "regression.poisson" = .sc_poisson,
    "regression.probit" = .sc_probit, "power.means" = .sc_power_means,
    "power.proportions" = .sc_power_prop, "bayes.beta_binomial" = .sc_beta_binomial,
    "permutation.mean" = .sc_permutation, "bootstrap.mean" = .sc_bootstrap
)
