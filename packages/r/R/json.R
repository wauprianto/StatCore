# Native JSON encoding is deliberately narrow: the structured result contains
# named lists (objects), unnamed lists (arrays), NULL and atomic scalars.
# Round-trip numeric formatting is necessary for near-boundary probabilities
# and interval levels. A generic short-decimal serializer can change their meaning.

.sc_json_string <- function(value) {
    if (is.na(value)) stop("Missing string cannot be encoded as result JSON.", call. = FALSE)
    codepoints <- utf8ToInt(enc2utf8(value))
    if (anyNA(codepoints)) stop("Invalid UTF-8 string.", call. = FALSE)
    slash <- intToUtf8(92L)
    quote <- intToUtf8(34L)
    chars <- vapply(codepoints, function(cp) {
        if (cp == 34L || cp == 92L) return(paste0(slash, intToUtf8(cp)))
        if (cp < 32L) return(paste0(slash, sprintf("u%04x", cp)))
        intToUtf8(cp)
    }, character(1L), USE.NAMES = FALSE)
    paste0(quote, paste0(chars, collapse = ""), quote)
}

.sc_json_value <- function(x) {
    if (is.null(x)) return("null")
    if (is.list(x)) {
        values <- vapply(x, .sc_json_value, character(1L), USE.NAMES = FALSE)
        keys <- names(x)
        if (!length(x)) return(if (is.null(keys)) "[]" else "{}")
        if (is.null(keys)) return(paste0("[", paste(values, collapse = ","), "]"))
        if (anyNA(keys) || anyDuplicated(keys))
            stop("Invalid or duplicate JSON object key.", call. = FALSE)
        encoded <- vapply(keys, .sc_json_string, character(1L), USE.NAMES = FALSE)
        return(paste0("{", paste(paste0(encoded, ":", values), collapse = ","), "}"))
    }
    if (length(x) != 1L || is.object(x) || !is.null(dim(x)) || is.na(x))
        stop("Result JSON requires finite atomic scalars or structured lists.", call. = FALSE)
    if (is.character(x)) return(.sc_json_string(x))
    if (is.logical(x)) return(if (x) "true" else "false")
    if (is.numeric(x) && !is.complex(x) && is.finite(x))
        return(trimws(formatC(as.double(x), digits = 17, format = "g", decimal.mark = ".")))
    stop("Result JSON cannot encode this value.", call. = FALSE)
}

#' Serialize a StatCore result as interoperable JSON
#' @param result The result list from a native StatCore analysis.
#' @return A character scalar containing a JSON object.
statcore_to_json <- function(result) {
    if (!is.list(result) || !identical(result$schemaVersion, "1.0") ||
        is.null(result$method) || is.null(result$provenance))
        stop("Expected a StatCore version 1.0 result list.", call. = FALSE)
    .sc_json_value(result)
}
