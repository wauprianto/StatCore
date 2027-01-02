# Core result contract for the native R candidate. R uses its own package version;
# contractSdk identifies the reference SDK without implying version equivalence.
.sc_invalid <- function(code) {
    stop(structure(list(message = code, call = NULL),
                   class = c("statcore_error", "error", "condition")))
}

.sc_object <- function(...) {
    x <- list(...)
    if (length(x) == 0L) names(x) <- character()
    x
}

.sc_array <- function(x = character()) unname(as.list(x))

.sc_envelope <- function(method, code = NULL, fields = list()) {
    out <- list(
        schemaVersion = "1.0", method = method, status = "ok",
        hypothesis = NULL, statistic = NULL, pValue = NULL, df = NULL,
        estimate = NULL, confidenceInterval = NULL, effectSize = NULL,
        alpha = NULL, decision = "not_applicable", sampleSizes = .sc_object(),
        assumptions = .sc_object(), warnings = list(), options = .sc_object(),
        details = .sc_object(), error = NULL,
        provenance = list(sdk = "0.1.0", runtime = "r",
                          rVersion = as.character(getRversion()),
                          contractSdk = "1.2.3", reference = "docs/methods.md")
    )
    if (!is.null(code)) {
        out$status <- if (code == "UNSUPPORTED_METHOD") "unsupported" else "invalid"
        out$error <- list(code = code, message = tolower(gsub("_", " ", code, fixed = TRUE)))
        return(out)
    }
    out[names(fields)] <- fields
    if (!is.null(out$pValue)) {
        if (!is.finite(out$pValue) || out$pValue < 0 || out$pValue > 1)
            .sc_invalid("INVALID_INPUT_OR_RANGE")
        out$decision <- if (out$pValue <= out$alpha) "reject" else "fail_to_reject"
        if (out$pValue == 0)
            out$warnings <- c(out$warnings, list("P_ZERO_CHECK_PRECISION_OR_BOUNDARY"))
    }
    .sc_finite(out)
    out
}

.sc_finite <- function(x) {
    if (is.list(x)) {
        invisible(lapply(x, .sc_finite))
    } else if (is.numeric(x) && any(!is.finite(x))) {
        .sc_invalid("INVALID_INPUT_OR_RANGE")
    }
    invisible(NULL)
}

.sc_is_real <- function(x) {
    is.numeric(x) && !is.complex(x) && length(x) == 1L &&
        is.null(dim(x)) && !is.object(x)
}
.sc_real <- function(x) {
    if (!.sc_is_real(x) || !is.finite(x)) .sc_invalid("NONFINITE_VALUE")
    as.double(x)
}
.sc_alpha <- function(x) {
    a <- .sc_real(x)
    if (a <= 0 || a >= 1 || 1 - a == 1) .sc_invalid("INVALID_ALPHA")
    a
}
.sc_choice <- function(x, choices, code) {
    if (!is.character(x) || length(x) != 1L || is.na(x) || !(x %in% choices))
        .sc_invalid(code)
    x
}
.sc_alt <- function(x) .sc_choice(x, c("two-sided", "less", "greater"),
                                "INVALID_ALTERNATIVE")
.sc_count <- function(k, n) {
    valid <- function(x) .sc_is_real(x) && is.finite(x) && x == floor(x)
    if (!valid(k) || !valid(n) || k < 0 || n < 1 || k > n || n > 2^53 - 1)
        .sc_invalid("INVALID_COUNTS")
    c(as.double(k), as.double(n))
}
.sc_sizes <- function(n, m = n) list(original = n, included = m, omitted = n - m)

.sc_vector <- function(x, policy = "raise", cap = 1000000L, exact = FALSE) {
    # Accept R numeric vectors and decoded JSON arrays of scalar numbers/nulls.
    if (!is.null(dim(x)) || is.object(x) ||
        (!is.numeric(x) && !is.list(x) && !(is.logical(x) && all(is.na(x)))))
        .sc_invalid("INVALID_SHAPE")
    if (is.list(x) && length(x) && !is.null(names(x))) .sc_invalid("INVALID_SHAPE")
    if (length(x) > cap) .sc_invalid("RESOURCE_LIMIT")
    if (is.complex(x)) .sc_invalid(if (exact) "NONFINITE_VALUE" else "INVALID_INPUT_OR_RANGE")
    if (is.list(x)) {
        numeric_scalar <- function(v) {
            if (is.null(v) || (is.logical(v) && length(v) == 1L && is.na(v))) return(NA_real_)
            if (!.sc_is_real(v))
                .sc_invalid(if (exact) "NONFINITE_VALUE" else "INVALID_INPUT_OR_RANGE")
            as.double(v)
        }
        x <- vapply(x, numeric_scalar, numeric(1L))
    } else {
        x <- as.double(x)
    }
    if (any(is.infinite(x)) || (policy == "raise" && anyNA(x)))
        .sc_invalid("NONFINITE_VALUE")
    x
}

.sc_samples <- function(a, b = NULL, two = FALSE, paired = FALSE, policy = "raise",
                        minimum = 2L, cap_total = Inf) {
    policy <- .sc_choice(policy, c("raise", "omit"), "INVALID_POLICY")
    if (two && length(a) + length(b) > cap_total) .sc_invalid("RESOURCE_LIMIT")
    x <- .sc_vector(a, policy)
    if (two) {
        y <- .sc_vector(b, policy)
        if (paired && length(x) != length(y)) .sc_invalid("LENGTH_MISMATCH")
        if (paired) {
            keep <- is.finite(x) & is.finite(y)
            aa <- x[keep]
            bb <- y[keep]
        } else {
            aa <- x[is.finite(x)]
            bb <- y[is.finite(y)]
        }
        if (min(length(aa), length(bb)) < minimum) .sc_invalid("INSUFFICIENT_SAMPLE")
        return(list(a = aa, b = bb,
                    ns = list(A = .sc_sizes(length(x), length(aa)),
                              B = .sc_sizes(length(y), length(bb)))))
    }
    aa <- x[is.finite(x)]
    if (length(aa) < minimum) .sc_invalid("INSUFFICIENT_SAMPLE")
    list(a = aa, ns = list(A = .sc_sizes(length(x), length(aa))))
}

.sc_near_origin <- function(a) {
    origin <- a[1L]
    if (max(abs(min(a) - origin), abs(max(a) - origin)) > abs(origin) / 2) 0 else origin
}
.sc_center <- function(a) {
    origin <- .sc_near_origin(a)
    shifted <- a - origin
    offset <- mean(shifted)
    dev <- shifted - offset
    .sc_finite(list(origin, offset, dev))
    list(origin = origin, offset = offset, dev = dev)
}
.sc_mean <- function(x) sum(c(x$origin, x$offset))
.sc_contrast <- function(a, b) sum(c(a$origin, -b$origin, a$offset, -b$offset))
.sc_sd <- function(dev, df) {
    scale <- max(abs(dev))
    if (scale == 0) return(0)
    sd <- scale * sqrt(sum((dev / scale)^2) / df)
    if (!is.finite(sd) || sd == 0) .sc_invalid("INVALID_INPUT_OR_RANGE")
    sd
}
.sc_var <- function(sd) {
    v <- sd * sd
    if (sd != 0 && (!is.finite(v) || v < .Machine$double.xmin))
        .sc_invalid("INVALID_INPUT_OR_RANGE")
    v
}
.sc_hypot <- function(x, y) {
    scale <- max(abs(x), abs(y))
    if (scale == 0) 0 else scale * sqrt((x / scale)^2 + (y / scale)^2)
}
.sc_estimate <- function(name, value, unit = "data")
    list(estimand = name, value = value, unit = unit)

.sc_interval <- function(name, low, high, alpha, method) {
    list(estimand = name, low = low, high = high, level = 1 - alpha,
         method = method, bound = if (is.null(low)) "upper" else
             if (is.null(high)) "lower" else "both")
}

.sc_assumptions <- function(...) {
    labels <- c(...)
    stats::setNames(as.list(rep("unknown", length(labels))), labels)
}

.sc_numeric_literal <- function(x, force_float = FALSE) {
    # Python/JS format the one-sample null as a binary64 floating-point literal.
    if (!force_float) return(as.character(x))
    if (x == 0) return(if (is.infinite(1 / x) && 1 / x < 0) "-0.0" else "0.0")
    for (i in seq_len(17L)) {
        literal <- sprintf("%.*g", i, x)
        if (as.numeric(literal) == x) break
    }
    absx <- abs(x)
    if (absx >= 1e-4 && absx < 1e16) {
        if (grepl("e", literal, fixed = TRUE))
            literal <- format(x, scientific = FALSE, digits = i, trim = TRUE)
        if (!grepl(".", literal, fixed = TRUE)) literal <- paste0(literal, ".0")
    } else if (!grepl("e", literal, fixed = TRUE)) {
        literal <- sprintf("%.*e", i - 1L, x)
    }
    literal
}

.sc_inference <- function(name, null, alt, alpha, assumptions, ...,
                          float_null = FALSE) {
    sign <- switch(alt, "two-sided" = "\\u2260", less = "<", greater = ">")
    # Use Unicode through an escape so package source is ASCII.
    sign <- if (alt == "two-sided") intToUtf8(8800L) else sign
    literal <- .sc_numeric_literal(null, float_null)
    c(list(hypothesis = list(H0 = paste(name, "=", literal),
                             H1 = paste(name, sign, literal), alternative = alt),
           alpha = alpha, assumptions = assumptions), list(...))
}

.sc_ttail <- function(t, df, alt) {
    switch(alt, "two-sided" = 2 * stats::pt(abs(t), df, lower.tail = FALSE),
           less = stats::pt(t, df), greater = stats::pt(t, df, lower.tail = FALSE))
}

.sc_tbounds <- function(label, value, se, df, alpha, alt, parts = NULL) {
    width <- stats::qt(alpha / if (alt == "two-sided") 2 else 1,
                       df, lower.tail = FALSE) * se
    if (!is.finite(width)) .sc_invalid("INVALID_INPUT_OR_RANGE")
    if (is.null(parts)) parts <- list(origin = 0, offset = value)
    .sc_interval(label,
                 if (alt == "less") NULL else sum(c(parts$origin, parts$offset, -width)),
                 if (alt == "greater") NULL else sum(c(parts$origin, parts$offset, width)),
                 alpha, "Student t")
}

#' List the methods implemented by the native R SDK
#' @return Character vector of implemented StatCore method identifiers.
statcore_methods <- function() names(.sc_methods())

#' Dispatch a native R StatCore analysis
#' @param method Character scalar identifying a supported method.
#' @param ... Named method parameters.
#' @return A named list following the StatCore schema version 1.0 contract.
statcore_analyze <- function(method, ...) {
    methods <- .sc_methods()
    if (!is.character(method) || length(method) != 1L ||
        is.na(method) || !(method %in% names(methods)))
        return(.sc_envelope("unknown", "UNSUPPORTED_METHOD"))
    args <- list(...)
    fn <- methods[[method]]
    tryCatch({
        if (length(args) && (is.null(names(args)) || any(!nzchar(names(args))) ||
                             anyDuplicated(names(args)) ||
                             !all(names(args) %in% names(formals(fn)))))
            .sc_invalid("INVALID_INPUT_OR_RANGE")
        defaults <- formals(fn)
        required <- names(defaults)[vapply(defaults, identical, logical(1L), quote(expr = ))]
        if (!all(required %in% names(args))) .sc_invalid("INVALID_INPUT_OR_RANGE")
        if ("alpha" %in% names(args)) args$alpha <- .sc_alpha(args$alpha)
        if ("alternative" %in% names(args)) args$alternative <- .sc_alt(args$alternative)
        fields <- do.call(fn, args)
        .sc_envelope(method, fields = fields)
    }, statcore_error = function(e) .sc_envelope(method, conditionMessage(e)),
    error = function(e) .sc_envelope(method, "INVALID_INPUT_OR_RANGE"),
    warning = function(w) .sc_envelope(method, "INVALID_INPUT_OR_RANGE"))
}

#' Replay a local StatCore request
#' @param request Named list with exactly method and params.
#' @return A StatCore result list; malformed requests return an explicit error.
statcore_run_request <- function(request) {
    if (!is.list(request) || length(request) != 2L ||
        !setequal(names(request), c("method", "params")) ||
        !is.character(request$method) || length(request$method) != 1L ||
        is.na(request$method) || !is.list(request$params) ||
        (length(request$params) && (is.null(names(request$params)) ||
          any(!nzchar(names(request$params))) || anyDuplicated(names(request$params)))) ||
        "method" %in% names(request$params))
        return(.sc_envelope("unknown", "INVALID_INPUT_OR_RANGE"))
    do.call(statcore_analyze, c(list(method = request$method), request$params))
}
