\name{statcore_analyze}
\alias{statcore_analyze}
\alias{statcore_run_request}
\alias{statcore_methods}
\alias{statcore_to_json}
\title{Analyze local data with the native StatCore SDK}
\description{Dispatches a supported statistical method on local data, using
  native R calculations and the standard \pkg{stats} package. The result
  follows the StatCore structured result contract, with assumptions,
  warnings, and explicit failure codes.}
\usage{
statcore_analyze(method, ...)
statcore_run_request(request)
statcore_methods()
statcore_to_json(result)
}
\arguments{
  \item{method}{A character scalar specifying a supported method identifier.}
  \item{...}{Named arguments for the selected method; see Details.}
  \item{result}{A result list returned by a StatCore analysis.}
  \item{request}{A named list containing exactly \code{method} and
  \code{params}; the latter is a named list of method arguments.}
}
\details{
The implemented method identifiers and parameters are:
\describe{
  \item{\code{describe}}{\code{values}, \code{nan_policy = "raise"}.}
  \item{\code{ttest.one}}{\code{values}, \code{mu = 0},
  \code{alpha = 0.05}, \code{alternative = "two-sided"},
  \code{nan_policy = "raise"}.}
  \item{\code{ttest.welch}, \code{ttest.pooled}, \code{ttest.paired}}{
  \code{group_a}, \code{group_b}, \code{alpha = 0.05},
  \code{alternative = "two-sided"}, \code{nan_policy = "raise"}.}
  \item{\code{ci.mean}}{\code{values}, \code{alpha = 0.05},
  \code{nan_policy = "raise"}.}
  \item{\code{ci.wilson}, \code{ci.proportion_exact}}{
  \code{k}, \code{n}, \code{alpha = 0.05}.}
  \item{\code{ci.median_exact}}{\code{values}, \code{alpha = 0.05}.}
  \item{\code{pearson}, \code{spearman}}{\code{group_a}, \code{group_b},
  \code{alpha = 0.05}, \code{alternative = "two-sided"},
  \code{nan_policy = "raise"}.}
  \item{\code{anova.oneway}, \code{anova.welch}, \code{rank.kruskal}}{
  \code{groups}, an unnamed list of 2 to 30 independent numeric samples of
  at least two finite values each (50000 observations total at most),
  \code{alpha = 0.05}. Classical ANOVA assumes equal population variances.
  Welch requires positive sample variance in each group. Kruskal-Wallis
  uses average ranks, tie correction and an asymptotic chi-squared tail.}
  \item{\code{chisquare}}{\code{table}, a numeric count matrix or list of rows,
  \code{alpha = 0.05}.}
  \item{\code{adjust.pvalues}}{\code{values}, \code{correction = "holm"},
  \code{alpha = 0.05}. Correction options include \code{"holm"},
  \code{"bonferroni"}, and \code{"bh"}.}
}
Numeric vectors and unnamed lists of scalar numbers are accepted. Missing
values are rejected by default; \code{nan_policy = "omit"} applies only
where explicitly supported and uses pairwise omission for matched data.
Alternatives are \code{"two-sided"}, \code{"less"}, or \code{"greater"}.
Counts must be nonnegative whole numbers; the exact proportion interval
allows at most 100000 trials, and exact median interval at most 1000
finite observations. Limits protect local computations and do not establish
that any method is suitable for a given study.

This is an initial native R candidate, not the complete Python or JavaScript
SDK. Unimplemented methods return \code{UNSUPPORTED_METHOD}. The returned
assumption statuses do not establish assumptions that cannot be determined
from data alone, and no output should replace methodological judgment.
}
\value{\code{statcore_methods()} returns a character vector. The other
analysis functions return a named list with structured estimates, intervals,
assumptions, sample sizes, warnings and error information. Inapplicable
fields are \code{NULL}, and numerical failures produce structured errors.
\code{statcore_to_json()} returns a JSON character scalar with round-trip
numeric precision and explicit object, array, and null values.}
\seealso{\code{stats::t.test()}, \code{stats::cor.test()},
  \code{stats::binom.test()}, \code{stats::p.adjust()}}
\examples{
d <- statcore_analyze("describe", values = c(1, 2, 3, 4, 5))
d$details$mean
result <- statcore_analyze("ttest.welch",
  group_a = c(1, 2, 3, 4, 5), group_b = c(2, 3, 4, 5, 6))
result$pValue
request <- list(method = "ci.wilson", params = list(k = 15, n = 20))
statcore_run_request(request)$confidenceInterval
statcore_methods()
statcore_to_json(d)
}
