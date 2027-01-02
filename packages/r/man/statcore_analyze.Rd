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
  \item{\code{chisquare}}{\code{table}, a numeric count matrix or list of rows,
  \code{alpha = 0.05}.}
  \item{\code{ztest.one}}{\code{k}, \code{n}, \code{p0}, \code{alpha = 0.05},
  \code{alternative = "two-sided"}.}
  \item{\code{ztest.two}}{\code{k_a}, \code{n_a}, \code{k_b}, \code{n_b},
  \code{alpha = 0.05}, \code{alternative = "two-sided"}.}
  \item{\code{anova.oneway}, \code{anova.welch}, \code{anova.posthoc_welch},
  \code{rank.kruskal}, \code{diagnostics.levene}}{\code{groups},
  a list of numeric vectors, \code{alpha = 0.05}.}
  \item{\code{rank.mannwhitney}, \code{rank.mannwhitney_exact},
  \code{rank.wilcoxon}, \code{rank.wilcoxon_exact}}{\code{group_a},
  \code{group_b}, \code{alpha = 0.05}, \code{alternative = "two-sided"}.}
  \item{\code{diagnostics.normality}}{\code{values}, \code{alpha = 0.05};
  D'Agostino-Pearson omnibus K2, at least 20 observations.}
  \item{\code{diagnostics.outliers}}{\code{values}; Tukey 1.5 IQR rule.}
  \item{\code{diagnostics.vif}}{\code{x}; numeric matrix or list of rows.}
  \item{\code{effect.hedges_g}}{\code{group_a}, \code{group_b},
  \code{nan_policy = "raise"}.}
  \item{\code{distribution}}{\code{family}, \code{operation}, \code{x},
  optional \code{df}, \code{n}, \code{p}, \code{loc = 0}, \code{scale = 1}.
  Families normal, t, chi2, binomial; operation cdf, sf, logsf, ppf,
  pdf for continuous, pmf for binomial.}
  \item{\code{regression.linear}, \code{regression.linear_hc3},
  \code{regression.logistic}, \code{regression.probit}, \code{regression.poisson}}{
  \code{x}, numeric matrix or list of rows, \code{y}, numeric response,
  \code{alpha = 0.05}; at most 5000 rows and 20 predictors.
  HC3 assumes independent errors. Logit and probit require 0/1 response,
  Poisson requires nonnegative integer counts at most one billion.}
  \item{\code{power.means}}{\code{delta}, \code{sd}, \code{power = 0.8},
  \code{alpha = 0.05}, \code{alternative = "two-sided"}.}
  \item{\code{power.proportions}}{\code{p_a}, \code{p_b}, \code{power = 0.8},
  \code{alpha = 0.05}, \code{alternative = "two-sided"}.}
  \item{\code{bayes.beta_binomial}}{\code{k}, \code{n}, \code{prior_a = 1},
  \code{prior_b = 1}, \code{alpha = 0.05}. Prior-only n=0 is allowed.}
  \item{\code{bootstrap.mean}}{\code{values}, \code{repetitions = 2000},
  \code{seed = 12345}, \code{alpha = 0.05}; percentile bootstrap.}
  \item{\code{permutation.mean}}{\code{group_a}, \code{group_b},
  \code{repetitions = 2000}, \code{seed = 12345}, \code{alpha = 0.05},
  \code{alternative = "two-sided"}.}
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
For Monte Carlo methods, repetitions are 100 through 20000, seed is a
nonzero unsigned 32-bit integer, and total draws may not exceed 2000000.
Regression uses an intercept; numerically singular or nonconvergent fits
return a structured invalid result. Diagnostic output is in-sample.
Outputs do not automatically establish an adequate model or study design.

This candidate implements all 39 StatCore method identifiers, with a documented
distribution-operation scope and numerical limits. Unknown method IDs return \code{UNSUPPORTED_METHOD}. The returned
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
