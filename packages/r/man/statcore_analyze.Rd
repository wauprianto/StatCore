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
The implemented method identifiers and parameters are listed by category.
\describe{
  \item{Descriptive statistics}{
    \code{describe}: \code{values}, \code{nan_policy = "raise"}.
  }
  \item{One-sample t test}{
    \code{ttest.one}: \code{values}, \code{mu = 0}, \code{alpha = 0.05}.\cr
    Options: \code{alternative = "two-sided"} and
    \code{nan_policy = "raise"}.
  }
  \item{Two-sample t tests}{
    \code{ttest.welch}, \code{ttest.pooled}, and \code{ttest.paired}.\cr
    Parameters: \code{group_a}, \code{group_b}, \code{alpha = 0.05}.\cr
    Options: \code{alternative = "two-sided"} and
    \code{nan_policy = "raise"}.
  }
  \item{Confidence intervals}{
    \code{ci.mean}: \code{values}, \code{alpha = 0.05},
    \code{nan_policy = "raise"}.\cr
    \code{ci.wilson} and \code{ci.proportion_exact}: parameters
    \code{k}, \code{n}, \code{alpha = 0.05}.\cr
    \code{ci.median_exact}: \code{values}, \code{alpha = 0.05}.
  }
  \item{Correlations}{
    \code{pearson} and \code{spearman}: parameters \code{group_a},
    \code{group_b}, \code{alpha = 0.05}.\cr
    Options: \code{alternative = "two-sided"} and
    \code{nan_policy = "raise"}.
  }
  \item{Contingency tables}{
    \code{chisquare}: \code{table}, a numeric count matrix or list of
    rows; \code{alpha = 0.05}.
  }
  \item{Proportions}{
    \code{ztest.one}: \code{k}, \code{n}, \code{p0};\cr
    \code{ztest.two}: \code{k_a}, \code{n_a}, \code{k_b}, \code{n_b}.\cr
    Both take \code{alpha = 0.05} and \code{alternative = "two-sided"}.
  }
  \item{Group comparisons}{
    \code{anova.oneway}, \code{anova.welch}, and
    \code{anova.posthoc_welch}.\cr
    Also \code{rank.kruskal} and \code{diagnostics.levene}.\cr
    Parameters: \code{groups}, a list of numeric vectors;
    \code{alpha = 0.05}.
  }
  \item{Rank tests}{
    \code{rank.mannwhitney} and \code{rank.mannwhitney_exact}.\cr
    \code{rank.wilcoxon} and \code{rank.wilcoxon_exact}.\cr
    Parameters: \code{group_a}, \code{group_b}, \code{alpha = 0.05}.\cr
    Option: \code{alternative = "two-sided"}.
  }
  \item{Diagnostics}{
    \code{diagnostics.normality}: \code{values}, \code{alpha = 0.05}.\cr
    D'Agostino-Pearson K2 requires at least 20 observations.\cr
    \code{diagnostics.outliers}: \code{values}; Tukey 1.5 IQR rule.\cr
    \code{diagnostics.vif}: \code{x}; numeric matrix or list of rows.
  }
  \item{Effect size}{
    \code{effect.hedges_g}: \code{group_a}, \code{group_b},
    \code{nan_policy = "raise"}.
  }
  \item{Distributions}{
    \code{distribution}: \code{family}, \code{operation}, \code{x};
    optional \code{df}, \code{n}, \code{p}, \code{loc = 0},
    and \code{scale = 1}.\cr
    Families: normal, t, chi2, binomial. Operations: cdf, sf, logsf, ppf,
    pdf for continuous, pmf for binomial.
  }
  \item{Regression}{
    \code{regression.linear}, \code{regression.linear_hc3}.\cr
    \code{regression.logistic}, \code{regression.probit},
    and \code{regression.poisson}.\cr
    Parameters: \code{x}, numeric matrix or list of rows;
    \code{y}, numeric response; \code{alpha = 0.05}. At most 5000 rows
    and 20 predictors. HC3 assumes independent errors. Logit and probit
    require a 0/1 response. Poisson requires nonnegative integer counts
    at most one billion.
  }
  \item{Power planning}{
    \code{power.means}: \code{delta}, \code{sd}.\cr
    \code{power.proportions}: \code{p_a}, \code{p_b}.\cr
    Both take \code{power = 0.8}, \code{alpha = 0.05}, and
    \code{alternative = "two-sided"}.
  }
  \item{Bayesian proportions}{
    \code{bayes.beta_binomial}: \code{k}, \code{n}.\cr
    Options: \code{prior_a = 1}, \code{prior_b = 1}, \code{alpha = 0.05}.
    Prior-only n=0 is allowed.
  }
  \item{Resampling}{
    \code{bootstrap.mean}: \code{values}; percentile bootstrap.\cr
    \code{permutation.mean}: \code{group_a}, \code{group_b},
    \code{alternative = "two-sided"}.\cr
    Both take \code{repetitions = 2000}, \code{seed = 12345},
    and \code{alpha = 0.05}.
  }
  \item{Multiple testing}{
    \code{adjust.pvalues}: \code{values}; \code{alpha = 0.05}.\cr
    Default: \code{correction = "holm"}. Options include \code{"holm"},
    \code{"bonferroni"}, and \code{"bh"}.
  }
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
\seealso{Base R functions \code{stats::t.test()} and \code{stats::cor.test()}.
  Also \code{stats::binom.test()} and \code{stats::p.adjust()}.}
\examples{
statcore_analyze("describe", values = 1:5)$details$mean
r <- statcore_run_request(list(method = "ci.wilson",
                              params = list(k = 15, n = 20)))
r$confidenceInterval
statcore_to_json(r)
statcore_methods()
}
