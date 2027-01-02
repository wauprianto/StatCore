# Security policy

The Python SDK accepts local files and arrays. The CLI reads up to 5,000,000 bytes and 100,000 CSV data rows, rejects duplicate JSON keys and ambiguous selected CSV headers, and treats cells as numbers. It never evaluates expressions. Use regular files from trusted sources. The library does not sandbox Python callers. Sensitive statistics, selected scalar inputs, contingency expectations and sample sizes can appear in output. Review exports before sharing. Avoid putting sensitive values in shell arguments.

Report potential vulnerabilities through the repository's private security reporting option if enabled. If unavailable, open a minimal issue asking for a confidential channel without sample data, credentials or exploit details. Use synthetic data for numerical discrepancies.

Testing uses read-only access to source. Attestation, GitHub Release creation, workflow dispatch and registry publishing use separate jobs with narrow permissions. Review third-party pins and registry settings before any release. Security findings require investigation before distribution. Static and dependency checks have limited scope.

## Scope and supported versions

Report issues against the latest 1.x release and include the exact SDK version. Older previews receive no scheduled backports. Review open advisories before release. The maintainer assesses impact, isolates a minimal reproduction, prepares a fix and regression test, and coordinates disclosure. There is no guaranteed resolution window.

- Studio parses CSV and computes in dedicated workers. CSV input is limited to 5 MB, 100,000 rows, 100 columns and one million cells, with a ten-second worker budget. A worker can be cancelled. Workers share the browser's origin and are not isolation for executable plugins.
- The static host serves local assets and configures a restrictive Content Security Policy. No dataset upload or remote plugin loader is configured. A compromised browser, device or host is outside this model.
- Input adapters execute trusted application code with normal process privileges. Never import a script or dependency named by an untrusted dataset.
- Request JSON and Markdown can include raw observations. Even a result can identify people through diagnostics, individual fitted values and small groups. Use synthetic examples in public discussion.
- Build jobs have read-only repository permissions. Registry jobs require dispatch, matching tags and explicit enablement. The [1.2.1 release process](docs/release.md) checks the owner-selected release commit and manifest, with independent verification runs before production. CodeQL checks Python and TypeScript on GitHub runners. The local SARIF review rejects all unreviewed findings; it remains mandatory even when the dashboard has no alerts. The workflow also uploads SARIF for trusted same-repository pull requests and main-branch runs on the upstream repository, including findings from a failing local review. Repository administrators can review these in GitHub code scanning. Fork pull requests retain the local gate without a write-token workaround. Both language jobs completed the reporting step on the [1.2.1 commit](https://github.com/wauprianto/StatCore/actions/runs/53113689984). Check each new commit independently.
