# StatCore R 0.3.0: CRAN preparation review

Status: local approval candidate, **not submitted, accepted, or published**.
The exact software version remains R 0.3.0; Python and TypeScript 1.2.3 and
their existing DOI remain unchanged. The source base is [PR #37](https://github.com/wauprianto/StatCore/pull/37),
commit [37d53a14](https://github.com/wauprianto/StatCore/commit/37d53a1402f0b7f9b5eca941b173605ac8b5f900).
No R runtime source, native tests, or NAMESPACE entry was modified in the CRAN
preparation: changes concern metadata, README, NEWS, CITATION and help.

## Governing requirements

Reviewed official [CRAN repository policies](https://cran.r-project.org/web/packages/policies.html)
(revision 7036 at review), [submission checklist](https://cran.r-project.org/web/packages/submission_checklist.html),
and [Writing R Extensions](https://cran.r-project.org/doc/manuals/R-exts.html)
for R 4.6.2 on 2027-01-02. A submitted package must have a working designated
human-maintainer address, clear redistribution rights, portable source, meaningful
documentation and clean checks. A current R-devel check is recommended.
Submission and maintainer email confirmation are separate from local checks.
No upload to CRAN or external build services has been performed or approved here.

The dedicated public maintainer mailbox has been approved and its Google account
identity verified by the owner and assistant. The exact contact appears in
DESCRIPTION; no personal/private account or credentials were included. The
packaged CITATION derives its version and author from DESCRIPTION, without
assigning the old Python/TypeScript archive DOI to R. The library version,
maintainer, all 39 IDs, seven NEWS entries and the analysis/JSON public
entry points were verified in a clean install. Two methodological references
(Welch 1947 and MacKinnon/White 1985) were verified from their publishers and
are distinct from the package citation.

## Exact frozen approval artifact

- Filename: `statcorelabs_0.3.0.tar.gz`
- SHA-256: `21415a6dee020aa905a1cf2c7aaa89c38d1967e83675c5ce8850e1e06f624687`
- Archive: 19 ordinary files (113,670 uncompressed bytes), pure R source and
  documentation, including R-generated help index metadata.
- Licensing: existing MIT + file LICENSE, consistent with the repository's
  MIT grant. No third-party code or private/real user data bundled. Native
  tests are synthetic; public-data verification fixtures remain in the
  repository, not the submitted package.
- Audit: no unapproved email, credential artifacts, binary executable,
  data files or network/runtime download code. R source and native
  regression tests byte-for-byte unchanged from the merged source.
- GitHub source, issues URL and the three canonical README documentation URLs
  resolved with HTTP 200. Current/archived CRAN and all four current
  Bioconductor indexes returned zero case-insensitive matches for
  statcorelabs (and statcore). The 2027-01-02 snapshot was refreshed:
  26,233 current CRAN entries, 28,877 archived names, 2,489 Bioc software,
  929 annotation, 436 experiment, 26 workflows. Availability is not a
  reservation and must be rechecked immediately before a submission.

## Validation environment and gates

The exact archive installed successfully on R 4.6.2/Linux and independently on
R 4.5.0/Linux in fresh local libraries. Runtime source is identical to the
[phase-3 verification record](r-sdk-phase3-validation.md); do not confuse
that historical tarball hash with this new metadata-bearing archive. The
package is still not on CRAN.

For full online checks, trusted local CA certificates were configured for R's
TLS verification; TLS checking was not disabled. CRAN and Bioconductor indexes
use official repositories. The PDF manual uses R's supported alternative
font configuration `R_RD4PDF=times,hyper` because the environment lacks
optional Inconsolata; local TeX format and map files were prepared without
system-wide installation. HTML Tidy 5.8.0 was installed in an isolated
workspace from Debian packages after SHA-256 verification. No paid service,
production setting or system-wide environment was changed.

### Observed exact-archive results

| Check | Result |
|---|---|
| Linux R 4.6.2 full online `R CMD check --as-cran` | **0 errors, 0 warnings, 1 NOTE** |
| CRAN incoming feasibility, online remote checks | ran; NOTE: New submission |
| PDF manual | OK; 5 pages, visually inspected |
| HTML manual (Tidy 5.8.0) | OK |
| Syntax, dependencies, namespace, metadata, Rd, examples and three native test files | OK |
| Clean installation (R 4.6.2 and R 4.5.0) | passed, public entry points exercised |
| Exact final artifact, three-SDK common result requests | 749 passed |
| Extended distribution Python/R, TS rejects documented out-of-scope operations | 57 passed |
| Existing subnormal disparity regression | 2 passed |
| Entire parity corpus | 808 requests; 639 successful, 169 explicit invalid results |
| Public / synthetic holdout | 74 requests; 70 successes, 4 explicit invalid results |
| Re-run of phase-2 independent reference checks | 543 cases / 1,263 quantities, zero failures |
| Re-run of phase-3 independent reference checks | 376 cases / 6,596 quantities, zero failures |

The complete local online check retained incoming/remote and PDF/HTML checks.
The sole NOTE identifies the new package and approved maintainer; it is not a
numerical or code warning. Local source archive and check-generated manual are
kept separately; the manual PDF SHA-256 is
`ec92ac9bb0874de194fbc77e3b1bd48e4d55f25bbdbfdcabda8af12baf43fecc`.
The manual was generated from and checked with the exact frozen tarball.
The original phase-3 source candidate's [main CI run](https://github.com/wauprianto/StatCore/actions/runs/53290488121)
at commit 37d53a14 had 5 workflows, 19/19 jobs passing. Native matrix included
Linux, macOS, Windows, R-devel and R 4.2.3, and parity. That is evidence for
the merged runtime, **not** a hosted check of these final metadata changes.
A separate exact candidate R-devel full CRAN-mode check and hosted current
Windows/macOS check are still not independently run. Do not conflate these
historical and final-artifact gates. The PR workflow includes an additional
R-devel full CRAN-mode readiness job with online incoming, PDF and HTML checks;
it has not run on this candidate yet and never submits to CRAN.

## Before submission (not yet authorized)

1. Review this exact source archive and its hash, then obtain approval to
   proceed. The maintainer account identity has been verified; actual CRAN
   correspondence confirmation occurs only after an authorized submission.
2. Prefer a full current R-devel check of the metadata-bearing artifact; the
   current local full check used R 4.6.2. Do not send the source tarball to
   Win-builder, R-hub or another external service without authorization.
3. Recheck name availability, policy and pending submission history. CRAN's
   policy limits authors/maintainers to two new package submissions in any
   30-day period. Preserve license and attribution.
4. Use the official CRAN submission form once, and have the designated
   maintainer complete the email confirmation. Do not duplicate a pending
   submission. Observe the outcome and respond to review feedback only within
   approved scope.
5. Only after CRAN accepts and a clean installation from the official index
   is verified may this package be described as published. Any separate
   R-inclusive Zenodo DOI requires its own versioned artifact and approval.

## Draft submission comment (not sent)

> This is a first submission of statcorelabs, version 0.3.0. It implements
> 39 named statistical methods with structured, versioned results and
> numerical safeguards using standard R statistics, without requiring
> Python or JavaScript. Runtime-specific distribution operation availability
> and two inherited subnormal-tail discrepancies are documented.
>
> The exact source tarball was checked using R 4.6.2 on Linux with
> R CMD check --as-cran: 0 errors, 0 warnings and 1 NOTE (new submission).
> Incoming feasibility, PDF manual, HTML manual, examples and package tests
> ran. Clean installation also passed on R 4.5.0. The identical statistical
> runtime code previously passed hosted Linux, Windows and macOS checks,
> including R-devel and R 4.2.3; that prior check did not include these
> final metadata changes. The final R-devel full check is not claimed.
>
> The package includes MIT license metadata, a version-specific CITATION,
> NEWS, and documented assumptions, warnings and resource limits. Tests
> compare numerical results with independent references and the existing
> StatCore Python/TypeScript interfaces.
