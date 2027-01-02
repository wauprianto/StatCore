# Independent groups follow the same bounds as the Python/TypeScript contract.
.sc_groups <- function(groups) {
    if (!is.list(groups) || is.object(groups) || !is.null(dim(groups)) ||
        !is.null(names(groups)) || length(groups) < 2L) .sc_invalid("INVALID_SHAPE")
    if (length(groups) > 30L || sum(lengths(groups)) > 50000L)
        .sc_invalid("RESOURCE_LIMIT")
    lapply(groups, function(x) {
        if (is.null(x) || !is.null(dim(x)) || is.object(x) ||
            (is.list(x) && any(vapply(x, function(v) is.list(v) || length(v) > 1L,
                                       logical(1L))))) .sc_invalid("INVALID_SHAPE")
        if (length(x) < 2L) .sc_invalid("INSUFFICIENT_SAMPLE")
        .sc_vector(x, cap = 50000L, exact = TRUE)
    })
}

.sc_group_sizes <- function(ns) {
    sizes <- lapply(ns, .sc_sizes)
    names(sizes) <- paste0("G", seq_along(ns))
    sizes
}

.sc_oneway <- function(groups, alpha = .05) .sc_anova(groups, alpha, FALSE)
.sc_oneway_welch <- function(groups, alpha = .05) .sc_anova(groups, alpha, TRUE)

.sc_anova <- function(groups, alpha, welch) {
    x <- .sc_groups(groups)
    ns <- as.double(lengths(x))
    k <- length(x)
    d1 <- k - 1
    centers <- lapply(x, .sc_center)
    # Compare means relative to a common origin before adding any large offset.
    anchor <- centers[[1L]]
    relative <- vapply(centers, .sc_contrast, numeric(1L), b = anchor)
    vars <- vapply(seq_along(x), function(i) {
        .sc_var(.sc_sd(centers[[i]]$dev, ns[i] - 1))
    }, numeric(1L))
    summary <- lapply(seq_along(x), function(i) {
        list(n = ns[i], mean = .sc_mean(centers[[i]]), variance = vars[i])
    })
    out <- list(alpha = alpha, sampleSizes = .sc_group_sizes(ns),
                hypothesis = list(H0 = "all group means equal",
                                  H1 = "at least one group mean differs",
                                  alternative = "greater"))
    if (welch) {
        if (any(vars <= 0)) .sc_invalid("DEGENERATE_VARIANCE")
        w <- ns / vars
        total <- sum(w)
        if (!is.finite(total) || total <= 0) .sc_invalid("INVALID_INPUT_OR_RANGE")
        shares <- w / total
        m <- sum(shares * relative)
        term <- sum((1 - shares)^2 / (ns - 1))
        d2 <- (k^2 - 1) / (3 * term)
        numerator <- sum(w * (relative - m)^2) / d1
        f <- numerator / (1 + 2 * (k - 2) * term / (k^2 - 1))
        out$assumptions <- list(independentUnits = "unknown", normalMeans = "unknown",
                                equalVariance = "not_applicable")
        out$options <- list(method = "Welch")
        out$details <- list(dfBetween = d1, dfWithin = d2, groups = summary,
                             weightedMean = sum(c(anchor$origin, anchor$offset, m)))
    } else {
        d2 <- sum(ns) - k
        m <- sum(ns * relative) / sum(ns)
        between <- sum(ns * (relative - m)^2)
        within <- sum((ns - 1) * vars)
        if (within <= 0) .sc_invalid("DEGENERATE_VARIANCE")
        if (!is.finite(between + within)) .sc_invalid("INVALID_INPUT_OR_RANGE")
        f <- (between / d1) / (within / d2)
        out$assumptions <- .sc_assumptions("independentUnits", "normalResiduals",
                                           "equalVariance")
        out$options <- list(method = "classical")
        out$details <- list(dfBetween = d1, dfWithin = d2, groups = summary,
                            ssBetween = between, ssWithin = within)
        out$effectSize <- list(name = "eta squared", value = between / (between + within),
                               definition = "SS between / SS total")
    }
    out$statistic <- f
    out$df <- d2
    out$pValue <- stats::pf(f, d1, d2, lower.tail = FALSE)
    out
}

.sc_kruskal <- function(groups, alpha = .05) {
    x <- .sc_groups(groups)
    ns <- as.double(lengths(x))
    n <- sum(ns)
    k <- length(x)
    values <- unlist(x, use.names = FALSE)
    counts <- as.double(rle(sort(values))$lengths)
    correction <- 1 - sum(counts^3 - counts) / (n^3 - n)
    if (correction <= 0) .sc_invalid("DEGENERATE_VARIANCE")
    ranks <- rank(values, ties.method = "average")
    totals <- as.vector(rowsum(ranks, rep(seq_along(x), ns), reorder = FALSE))
    h <- max(0, (12 * sum(totals^2 / ns) / (n * (n + 1)) - 3 * (n + 1)) / correction)
    list(alpha = alpha, sampleSizes = .sc_group_sizes(ns),
         hypothesis = list(H0 = "all group rank distributions equal",
                           H1 = "at least one group differs", alternative = "greater"),
         statistic = h, df = k - 1, pValue = stats::pchisq(h, k - 1, lower.tail = FALSE),
         assumptions = .sc_assumptions("independentUnits", "similarShapeForLocation"),
         warnings = if (min(ns) < 5) list("SMALL_SAMPLE_ASYMPTOTIC") else list(),
         effectSize = list(name = "epsilon squared", value = max(0, (h - k + 1) / (n - k)),
                           definition = "max(0,(H-k+1)/(N-k))"),
         options = list(method = "tie-corrected asymptotic"),
         details = list(meanRanks = .sc_array(totals / ns), tieCorrection = correction))
}
