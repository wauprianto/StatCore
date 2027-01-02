# Read requests from a temporary file and use the installed R library, not
# source files. jsonlite is a development-only dependency for wire conversion.
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1L)
requests <- jsonlite::fromJSON(args[1L], simplifyVector = FALSE)
results <- lapply(requests, statcorelabs::statcore_run_request)
cat("[", paste(vapply(results, statcorelabs::statcore_to_json, character(1)),
               collapse = ","), "]\n", sep = "")
