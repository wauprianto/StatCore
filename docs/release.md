# Maintainer release checklist

## Review a release

1. Review the API, [compatibility policy](compatibility.md), licensing, package ownership, citation, changelog, method registry and versioned notes. Authorize each publication destination before acting.
2. Require successful Python, Studio, security and CodeQL runs for the pull request and the final merge commit. Investigate every security finding. Compare the exact Git tree, the release files and live Studio with the reviewed source.
3. Inspect both CI archives. The Python archive includes a wheel, source distribution and CycloneDX inventory of the pinned Linux verification environment, including development tools. Consumers resolve NumPy and SciPy separately. The other archive includes the ESM package, a comparison summary and a production dependency inventory for the browser workspace. The TypeScript SDK has no runtime dependencies.
4. Verify the workflow run, commit and file origin. Extract the Python CI artifact into `verified/py` and the Studio artifact into `verified/js`. Run `python scripts/release_assets.py verified bundle vX.Y.Z` with the exact approved version from the matching source checkout. CI artifacts are retained for three days. The public release contains the seven files in `bundle`.

## 1.2.3 release gate (completed)

[Release notes and verification record](releases/v1.2.3.md) describe the completed registry release and reviewed scope. Do not repeat this publication; the following steps document its process. The source version is `1.2.3`. Preparing or merging the version-specific release gate does not create a tag or publish anything. The previous release remains immutable. Obtain separate maintainer approval before the GitHub release, TestPyPI, production PyPI, npm, and Studio decisions. Do not change publication variables or environments.

1. Review and merge the version-specific launch changes; record the **final** main commit SHA. Verify all four successful **push** workflows (`ci`, `studio`, `security`, `codeql`) on that exact commit. The launch changes themselves advance main, so earlier CI/manifest evidence cannot authorize the new SHA.
2. Retrieve `statcore-dist` and `statcore-typescript` from the successful push runs for that final commit. Extract into `verified/py` and `verified/js`, respectively, and run `python scripts/release_assets.py verified bundle v1.2.3` from the same checkout. The script validates both CI manifests, package identity and source and the parity report, then assembles seven files (including `bundle/SHA256SUMS`). Record `sha256sum bundle/SHA256SUMS` as the exact approved manifest digest. Do not regenerate artifacts to match a digest or reuse a manifest from another SHA.
3. Explicitly dispatch **GitHub release 1.2.3**, on `main`, with the reviewed `commit`, `manifest` and `mode=verify`. This downloads and checks the exact same CI-derived artifacts, uses the Linux x86_64 CPython 3.12 wheel-hash lock and an offline npm consumer, replays reference and new 1.2.3 boundary cases and uploads only the evidence artifact. There is no tag, GitHub release, or signed attestation in verify mode. Successful assemble and skipped attest/publish are the expected outcome. If main moves or CI artifacts change, stop and obtain updated review.
4. Only after separate release authorization, dispatch the same workflow on the same SHA and manifest with `mode=release`. It repeats verification, attests all seven files and verifies each signed source/signer commit, then creates a new tag and draft, compares the downloaded bytes and publishes the GitHub stable release. A pre-existing tag, skipped gate or changed manifest fails closed; do not move tags, replace files, or blindly retry a partial publication.
5. Separately authorize manual TestPyPI dispatch on `v1.2.3` with the same commit and manifest. The registry gate requires the published immutable GitHub release, all signed attestations and exact archive checksums; production PyPI and npm remain gated by verified TestPyPI bytes and clean install. Production registry workflows use the existing OIDC publishers, replay the corrected boundary cases and verify public bytes/installation. Studio remains separately authorized.

Existing 1.2.1 and 1.2.2 tags, assets and release runs are historical evidence and remain untouched. The 1.2.1 Zenodo DOI is unchanged. The 1.2.2 TestPyPI publication is not a production release. New workflows target `v1.2.3` only; never dispatch them for an earlier tag.

## Zenodo archive after registry verification

[StatCore 1.2.3](https://doi.org/10.5281/zenodo.25894081) is archived under the [existing concept DOI](https://doi.org/10.5281/zenodo.25890499). Create future versions from that same record only after the immutable release is verified; inspect the exact source ZIP, check the downloaded SHA-256 and confirm DataCite relationships before updating citation metadata. See [archive workflow](zenodo.md). Do not rearchive a version with an existing DOI or create a duplicate series.

## 1.2.1 GitHub-only release gate (completed)

The [1.2.1 distribution record](releases/v1.2.1.md) links the completed GitHub, TestPyPI, PyPI and npm runs. The following steps describe the reviewed process for this immutable tag. Do not repeat publication. No branch creation, push, pull request, merge, or tag event publishes a release.

1. Review and merge the scoped workflows, then require all four push workflows on the exact reviewed main SHA. Read and hash the two CI ZIPs, assemble the seven-file bundle and calculate the SHA-256 of its SHA256SUMS. Review the matching release notes. The artifact lifetime is three days.
2. Explicitly dispatch **GitHub release 1.2.1** on main with the reviewed commit and manifest digest. Use mode `verify` first to verify the exact CI artifacts and replay all reference checks (only the workflow's evidence artifact is uploaded; no tag, release or attestation).
3. After the verified result and separate release authorization, dispatch mode `release` with the same commit and manifest. The workflow rechecks all main CI evidence and tag absence. It attests all seven files via a separate job, cryptographically verifies those attestations against the exact source and signer workflow, creates the lightweight tag at the approved commit and downloads the draft to compare the uploaded bytes. Only then does it make the GitHub release stable. There is no automatic registry dispatch or deployment.
4. Check the resulting tag SHA, stable release and seven file hashes. A failed or interrupted release must be investigated; do not overwrite an existing tag or change its target. If a tag/draft was already created, obtain specific authorization for a verified recovery rather than rerunning blindly.
5. TestPyPI, PyPI and npm each need separate explicit authorization and a manual workflow dispatch on the exact v1.2.1 tag with its commit and manifest. The specific Python destination or npm stable channel is selected at dispatch. The workflows require the stable GitHub release, original source, checksum and all seven signed attestations. They use only existing registry environments and OIDC trusted publishing; the publication step receives the approved files only. Verify TestPyPI digest and clean install before either production registry. Post-publication verification checks exact bytes and the installed numerical API, including the corrected probit residuals. No environment, variable or token is enabled by this workflow change.
6. Studio production remains independent. Verify and deploy it only with separate approval after production SDK versions are confirmed.

The release gate checks repository, owner, triggering actor, dispatch event, exact branch or tag, reviewed commit SHA, and manifest format. Only an actual successful verify/assemble or publication job establishes completion; a skipped gate is not a release. Existing GitHub tag rulesets and registry environment protections remain in force.

## One-time 1.2.0 launch (completed)

The maintainer approved publication after all four PR and main CI workflows passed on the reviewed code. On 2026-12-31, the fixed `release/v1.2.0` branch and tag pointed to main commit `54eb0a7597968bec5ae07e4423d3cbc2a63d2dd9`. The release gate verified 567 parity cases, all 39 methods and exact archives, including the 184 reference/API checks. TestPyPI, PyPI and npm publication and installation verification succeeded. Python index metadata and simple-index discovery share a bounded retry budget; digest mismatches remain hard failures. Do not recreate the branch, overwrite the tag, or republish 1.2.0.

## One-time 1.1.3 launch (historical)

After all four PR and main workflows pass on the reviewed commit, obtain explicit release authorization and create `release/v1.1.3` at the reviewed main SHA. Do not create a release branch while preparing a candidate. The version-specific workflow repeats the 488-case parity gate and independent reference replay on the exact staged archives, including the large-offset Welch decision and very small mean intervals. The draft, tag, checksum manifest, TestPyPI, production PyPI and npm gates remain separated. Keep all historical tags and general publishing variables unchanged.

## One-time 1.1.2 launch (historical)

After all four pull request and main workflows pass, the maintainer authorizes this version by creating `release/v1.1.2` at the exact reviewed head of main. Keep that branch fixed and leave previous tags, releases, environments and general publishing variables unchanged.

The version-specific launch collects the reviewed main CI archives, requires 472 or more parity cases across all declared methods, checks the PyPI README embedded in both Python distributions, verifies source identity and replays numerical references in fresh consumers. It attests seven unchanged-from-CI release files, creates the immutable tag and verified draft release, then dispatches TestPyPI. Both Python digests and a fresh clean installation must pass before the draft is published and the independently gated PyPI and npm workflows run. Each uses the exact reviewed commit and approved checksum manifest. Check registry metadata, installation and Studio version independently. No numerical method or dependency version changes in this patch.

## One-time 1.1.1 launch (historical)

1. After all four PR and main workflows pass, create `release/v1.1.1` at the exact reviewed head of `main` as the maintainer. Keep the branch fixed. Leave previous tags, release branches, environments and general publishing variables unchanged.
2. The launch checks the 472-case minimum, method coverage and both CI manifests. It installs the CI wheel and npm tarball in a fresh consumer project and runs the [reference suite](validation.md#cross-runtime-reference-checks) before attestation or tag creation.
3. The workflow creates `v1.1.1` and a draft with the [release notes](releases/v1.1.1.md) and verified files. TestPyPI must match both Python digests and pass a fresh installation, including the Welch example, the eight 1.1 methods, a constant sample and a near-perfect Pearson correlation.
4. Only then publish the draft and dispatch PyPI and npm `latest`. Each job rechecks the tag, release branch, SHA-256 manifest and TestPyPI installation. Confirm each production digest and installation independently. Follow the recovery procedure below if any step fails.

## One-time 1.0.0 launch

The maintainer approves the release by creating `release/v1.0.0` at the reviewed, successful head of `main`. Keep this branch fixed. Routine pushes, pull requests and the merge to main cannot publish. The launch workflow checks four successful main jobs, the absence of the tag, SDK versions, filenames, checksums, Python source and parity evidence. A separate job attests the bundle. Only the publication job can create the GitHub Release. It downloads the published assets again to verify them.

The release workflow dispatches `release-python.yml` on tag `v1.0.0` with the reviewed commit and the SHA-256 of `SHA256SUMS`. This narrowly scoped launch does not enable the general publishing variables. GitHub environments and registry trust settings still apply.

1. **TestPyPI** receives the exact wheel and source archive. Check both digest values and download the wheel from the test index without dependencies. Install in a new virtual environment using PyPI for dependencies and reproduce the Welch example.
2. **PyPI and npm** get separate dispatches only after successful staging. Each verifies the tag, launch branch, release, manifest and TestPyPI installation again. An isolated OIDC job receives only the verified bundle and publishes to its designated environment.
3. **After publication**, verify registry integrity, install into clean consumer projects and replay the same request. Confirm `latest` for the stable npm package. Only advertise registry commands once the corresponding publication and installation succeed.

If a job fails, inspect the first failed step and public registry state. If no package was uploaded, correct the provider configuration and rerun only the failed job. If a package is already present, compare its digests and complete the verification separately. Never overwrite a tag or substitute a different binary. Correct shipped code in a new version.

## One-time 1.1.0 launch

The maintainer-approved 1.1.0 launch uses the same immutable reviewed-main, release branch, tag and manifest gates as 1.0.0. The old tag and release branch remain unchanged. The launch requires all four push workflows for the final main commit, 472 parity cases, checksums and verified fresh installations. A draft GitHub release holds the verified bundle, and its immutable tag is created first. TestPyPI must pass before the draft is published or the production registry workflows run. Both general publication variables remain disabled; neither v1.0.0 nor v1.1.0 use the generic path. See [1.1.0 release notes](releases/v1.1.0.md).

## Other versions

Keep `STATCORE_RELEASE_ENABLED` and `STATCORE_NPM_RELEASE_ENABLED` unset. The main release workflows are scoped to v1.2.3 only. Historical versions have immutable tags and must not be dispatched again. Future versions require separately reviewed launch workflow changes and successful CI, exact version, commit and signed manifest bindings. Verify TestPyPI before production and reserve `latest` for approved stable npm versions. Do not dispatch historical workflows or recreate historical tags.

References include [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/), [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) and [GitHub attestations](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations).

## Sponsorship

[FUNDING.yml](../.github/FUNDING.yml) points to the public [GitHub Sponsors profile](https://github.com/sponsors/wauprianto). Check the destination and [support page](../SUPPORT.md) when reviewing documentation. Software releases do not authorize changes to funding links, tiers or benefits. The owner manages account identity, payments and tax forms. Never share participant data or grant access to private repositories as a sponsor benefit.


## npm trusted publishing for the next approved release

The [1.2.1 npm run](https://github.com/wauprianto/StatCore/actions/runs/53119197655) published and verified the approved package. For a future approved release, verify the trusted publisher against GitHub owner `wauprianto`, repository `StatCore`, workflow `release-npm.yml` and environment `npm`. Check the [npm guidance](https://docs.npmjs.com/trusted-publishers/) and the current workflow before changing any settings. Do not create a long-lived token, move a published tag or rerun an earlier release.
