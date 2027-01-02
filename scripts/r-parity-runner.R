# Development-only wire adapter. jsonlite is not an SDK runtime dependency.
if (!requireNamespace("jsonlite", quietly = TRUE)) stop("Install jsonlite for parity testing.")
text <- paste(readLines(file("stdin"), warn = FALSE), collapse = "\n")
requests <- jsonlite::fromJSON(text, simplifyVector = FALSE)
results <- lapply(requests, statcorelabs::statcore_run_request)
cat("[", paste(vapply(results, statcorelabs::statcore_to_json, character(1L)),
               collapse = ","), "]\n", sep = "")
