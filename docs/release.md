# Maintainer release checklist

## Review the candidate

1. Verify licensing, package ownership and the exact commit. Review [compatibility](compatibility.md), changelog, citation, documentation and method registry. Run a security review including the optional manual CodeQL scan if supported. Investigate any known high or critical findings before promotion.
2. Require passing tests, audit, schema and example checks. Compare the exact PR tree to the merged commit. Verify the live Studio and documentation against the reviewed source. Test the final release in a clean consumer project.
3. Inspect both workflow artifacts. The Python archive includes the wheel, source distribution and a CycloneDX inventory of the pinned Linux verification environment, including test tools. The actual Python client resolves NumPy and SciPy separately. The TypeScript archive contains the tested ESM tarball, the comparison summary and an npm production dependency inventory for the browser workspace. The SDK itself has no runtime dependencies.
4. From the extracted Python artifact run `(cd dist && sha256sum -c ../SHA256SUMS)`. For TypeScript run `sha256sum -c SHA256SUMS` from its extracted root. Verify the workflow run and commit independently. Checksums alone do not identify the publisher. Artifacts are retained for three days.

## Manual publication

No publication is triggered by a branch push. Keep both enablement variables unset until the owner authorizes a specific release. Verify GitHub environments, trusted publishers and required reviewers for each destination. Protect release tags and use only reviewed commits. Never paste tokens or tax details into source or discussions.

1. Match a reviewed version tag to both package versions. For example, `v1.0.0-rc.1` maps to Python `1.0.0rc1` and npm `1.0.0-rc.1`. Prepare a separate version update before a stable tag. Never overwrite an existing tag.
2. Configure PyPI and TestPyPI independently for `release-python.yml` and the corresponding environments. Enable `STATCORE_RELEASE_ENABLED` for the authorized dispatch. Test on TestPyPI first. Confirm package identity, checksums and a clean install before a separately authorized PyPI dispatch.
3. Verify ownership of the npm scope and configure its trusted publisher for `release-npm.yml` and environment `npm`. Confirm the runner has a compatible npm CLI and the correct repository metadata. Use `STATCORE_NPM_RELEASE_ENABLED` only for an approved dispatch. A candidate uses `next`. A stable package requires explicit review before `latest`.
4. Manual jobs verify the matching archives before attesting them and publishing via OIDC. Inspect the resulting provenance, verify registry digests and clean installations, then disarm the variables. Stop on mismatch. Publish a correction as a new version. Create GitHub release notes with known limits and checksums only after sign-off.

References: [Python trusted publishers](https://docs.pypi.org/trusted-publishers/), [npm trusted publishers](https://docs.npmjs.com/trusted-publishers/), [GitHub artifact attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).

## Sponsorship

Keep the draft under `.github/FUNDING.yml.example` inactive until a useful release is available, the maintainer approves the public profile and tiers, GitHub approves the account, and the public sponsor page is verified. Account identity, payments and tax forms remain with the owner. Then review the filename change to `.github/FUNDING.yml` in a dedicated PR and check the resulting button. Share aggregate maintenance updates without disclosing sponsor identities unless they explicitly opt in.
