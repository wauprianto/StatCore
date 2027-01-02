# Distribution tail numerical limits

The `distribution` method returns an estimate rather than a hypothesis-test
p-value. For `cdf` and `sf` an accepted result must nevertheless be a finite
probability in [0, 1]. Inspect `status` before using an estimate; unresolved
numerical computations return `INVALID_INPUT_OR_RANGE`.

## Fractional chi-square degrees of freedom

Both SDKs support positive fractional chi-square degrees of freedom within
their numerical range. For the CDF and survival function (and the Python log
survival function), the lower supported limit is `df = 1e-300`. The browser
and TypeScript SDK retain the existing upper bound of `df = 1e6`; Python's
SciPy backend allows larger degrees of freedom when finite results can be
computed. A positive `x` that rounds to zero in `x/2` is rejected rather than
silently treated as a support boundary.

For small shape `a=df/2`, JavaScript evaluates the lower-gamma power series
in log space using the expansion of log Γ(1+a), and evaluates the upper tail
with `-expm1(logP)`. This avoids subtracting two nearly equal numbers to
calculate a tiny survival probability. A continued fraction evaluates the
upper tail for larger arguments. Python evaluates the upper tail independently
with SciPy; when it is smaller than one half, the CDF is reconstructed from
that tail, so an inaccurate lower-gamma intermediate cannot become a CDF
greater than one. The two implementations do not simply clamp invalid
probabilities to zero or one.

For example, at `df=1e-30` and `x=0.1`, a 100-digit reference gives a
survival probability of approximately `1.2339492442549873e-30`. The
binary64 CDF rounds to one; the small nonzero survival probability remains
available through `sf` and must not be reconstructed by the caller as
`1-cdf`.

References: [NIST DLMF §5.7](https://dlmf.nist.gov/5.7) (log-gamma series),
[§8.7](https://dlmf.nist.gov/8.7) (incomplete-gamma series), and [SciPy chi-square
distribution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2.html).
The dedicated test fixture `tests/fixtures/distribution-tails.json` records
separate lower and upper regularized-gamma calculations using mpmath at 100
decimal digits before rounding to binary64. Each SDK must match the reference
at relative tolerance 1e-8, with no absolute tolerance for nonzero tiny tails.

## Remaining limitations

This change is not a claim of uniform accuracy at every finite input. The
normal and Student-t CDF/survival outputs are also required to lie in [0, 1].
TypeScript Student-t tails and quantiles at extremely small positive degrees
of freedom may return explicit invalid results where its finite algorithmic
range is exceeded. The TypeScript df upper bound remains one million.
Underflow and rounded values at support boundaries can still yield zero or
one; a zero CDF/survival estimate carries
`TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION`. Extremely small positive values near
the binary64 subnormal limit have intrinsically reduced relative precision.
If a Python chi-square survival probability underflows, log survival returns
an invalid result rather than fabricating a finite logarithm.
