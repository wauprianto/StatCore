\name{statcorelabs-package}
\alias{statcorelabs-package}
\alias{statcorelabs}
\docType{package}
\title{Structured statistical inference in R}
\description{
A local R interface to 39 documented statistical method identifiers from the
StatCore cross-language statistical computing contract. Analysis returns a
structured result with statistical quantities, assumptions, warnings, errors
and version provenance.
}
\details{
The package exports four functions:
\itemize{
  \item \code{statcore_analyze()} for named-method analysis.
  \item \code{statcore_run_request()} for structured requests.
  \item \code{statcore_methods()} for the method catalog.
  \item \code{statcore_to_json()} for interoperable result encoding.
}
See \link{statcore_analyze} for the method-parameter table, applicable
numerical limits and examples.

The package uses only standard R statistical functions and local computation.
It does not require Python or Node.js. Distribution-operation availability
differs between the corresponding runtime interfaces. Agreement on tested
inputs does not establish validity of every statistical analysis.

For citations, use \code{citation("statcorelabs")} to identify the installed
R package version. Earlier version-specific archives of other runtime
implementations are not a DOI for this R package.
}
\references{
Welch, B. L. (1947).
The generalization of Student's problem when several different population
variances are involved. \emph{Biometrika}, 34, 28--35.
\doi{10.1093/biomet/34.1-2.28}.

MacKinnon, J. G. and White, H. (1985).
Some heteroskedasticity-consistent covariance matrix estimators with
improved finite sample properties. \emph{Journal of Econometrics},
29, 305--325. \doi{10.1016/0304-4076(85)90158-7}.
}
\seealso{\link{statcore_analyze}}
\keyword{package}
