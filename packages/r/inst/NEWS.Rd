\name{NEWS}
\title{News for Package statcorelabs}
\section{Changes in version 0.3.0}{
  \subsection{New features}{
    \itemize{
      \item First proposed CRAN release of the native R interface. The
        earlier 0.1.0 and 0.2.0 source candidates were development phases,
        not CRAN releases.
      \item All 39 documented statistical method identifiers are implemented,
        including descriptive statistics, tests and intervals, group and
        rank comparisons, diagnostics, regression, power, Bayesian
        proportions, multiple testing and seeded resampling.
      \item \code{statcore_analyze()}, \code{statcore_run_request()},
        \code{statcore_methods()} and \code{statcore_to_json()} expose
        a structured, versioned result contract with explicit assumptions,
        warnings and failure codes.
      \item The R package uses the standard R statistical library. It does
        not need Python, JavaScript, network services or external runtimes.
    }
  }
  \subsection{Numerical scope}{
    \itemize{
      \item Exact rank tests retain doubled midranks and bounded integer
        counts. Model fitting includes rank, conditioning and convergence
        checks. Monte Carlo routines use a deterministic bounded unsigned
        32-bit generator and do not modify the global R RNG state.
      \item Python/R and TypeScript distribution-operation availability
        differs. Two inherited subnormal p-value discrepancies are
        documented; supported method IDs do not imply universal numerical
        equivalence.
      \item Statistical output does not establish untested assumptions or
        replace model and study-design judgment.
    }
  }
}
