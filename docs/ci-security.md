# CI security model

The repo is public and will use self-hosted runners. The rule: **code from a pull request never runs on a self-hosted runner and never sees a secret.** This page says how that is enforced, what is already set, and what Pietro must set up on the runner host.

## 1. Who runs where

| Event | Runner | Token | Secrets |
|---|---|---|---|
| `pull_request` from a fork | GitHub-hosted only | read-only (`contents: read`) | none |
| `pull_request` from a branch in this repo | GitHub-hosted only | read-only | none |
| `push` to `main` | self-hosted when `vars.TRUSTED_RUNNER_LABEL` is set, else GitHub-hosted | `contents: read` | none |
| `schedule`, `workflow_dispatch` on `main` (mutation) | self-hosted when the label is set | `contents: read`; the issue job adds `issues: write` | none |
| release (`release.yml`, tags `<id>-v<version>`) | GitHub-hosted only | widened per job | only in the `release` or `release-apis` environment, after a required review |

Same-repo pull requests stay on GitHub-hosted runners on purpose. The runner group can only allow or deny by workflow ref, and a fork pull request and a same-repo pull request share the same ref shape (`refs/pull/N/merge`). Allowing one would allow the other. Members lose nothing: the same checks run on GitHub-hosted runners.

No workflow uses `pull_request_target` or `workflow_run`. zizmor fails CI if one is added in a dangerous way.

## 2. The layers

A fork can edit any workflow file in its pull request, so no single line in a workflow is a guarantee. The layers below are independent; each one alone stops a fork from reaching a self-hosted runner.

1. **Runner group restriction (the real wall, set on the runner side).** The self-hosted runners live in a runner group that allows only this repo and only named workflows on `refs/heads/main`: `pietrobondioli/brasil-interface/.github/workflows/ci.yml@refs/heads/main` and `.../mutation.yml@refs/heads/main` (add `release.yml@refs/tags/*` when a release workflow exists). A pull request runs its workflow from `refs/pull/N/merge`, which the group rejects, whatever `runs-on` says.
2. **Approval for outside contributors (repo setting).** Actions runs from every outside contributor wait for a maintainer to approve them (`fork-pr-contributor-approval: all_external_contributors`). Read the workflow diff before approving.
3. **Job-level runner choice.** Every job picks `vars.TRUSTED_RUNNER_LABEL` only for `push` to `main` (or scheduled and manual runs on `main`), and `ubuntu-latest` otherwise. Until the variable is set, everything runs on GitHub-hosted runners.
4. **Guard step.** The first step of every job that may run self-hosted fails when `runner.environment == 'self-hosted'` and the event is not trusted. It catches a misconfigured runner group.
5. **Least privilege.** Every workflow starts with `permissions: contents: read`; a job widens only what it needs (`security-events: write` for CodeQL upload, `issues: write` for the mutation issue). Checkout uses `persist-credentials: false`.
6. **No secrets in pull request workflows.** None of `ci.yml`, `codeql.yml`, `spec.yml` reads a secret. Fork pull requests get no secrets from GitHub anyway; the rule keeps same-repo pull requests the same.
7. **Release secrets behind a reviewer.** Publishing credentials (npm, crates.io, PyPI, Maven Central, NuGet, Packagist, RubyGems, pub.dev, Hex) will live only in the `release` environment, which requires Pietro's review and deploys only from tags. Prefer OIDC trusted publishing where the registry supports it (npm, PyPI, crates.io, RubyGems, NuGet), so there is no long-lived secret at all.

`release.yml` runs the release. Its guard job (`scripts/release_guard.py`) refuses a tag unless its id is in `release/allowed.json` and the manifest guard below is gone. Until then every package manifest refuses to publish: `private` (npm), `publish = false` (Cargo), `Private :: Do Not Upload` (PyPI), `maven.deploy.skip`, `IsPackable` false (NuGet), an `allowed_push_host` that is not a URL (RubyGems), `publish_to: none` (pub.dev), and no description or licence (Hex). `composer.json` has no such field, because Packagist reads the public repository: **do not register the PHP packages on Packagist before a release decision.** Go has no manifest field either: a version tag is the release.

## 3. Supply chain

- Every action is pinned to a full commit SHA with the version in a comment. Renovate (`.github/renovate.json`, `config:best-practices`) opens grouped weekly PRs that update the SHAs, the lockfiles and the Nix flake, after a 3-day minimum release age.
- `make workflows` runs actionlint and zizmor (offline, all severities) on every workflow in CI.
- `make deps-audit` runs OSV-Scanner over every lockfile in CI.
- `make secrets` runs gitleaks over the branch's commits in CI; `.githooks/pre-commit` runs it on staged files locally and refuses to commit without it.
- CodeQL (`codeql.yml`) scans every supported language in the tree with `security-extended`, on pull requests, on `main` and weekly. It skips the saved pages in `spec/evidence/*.html` (`.github/codeql/codeql-config.yml`): third-party sources, not our code.
- harden-runner runs first in every job with `egress-policy: audit`. After two weeks of clean runs, read the StepSecurity insights for each job, write the allowed endpoints into `allowed-endpoints`, and switch to `egress-policy: block`.

## 4. What Pietro sets up on the runner host

Goal: every job gets a fresh machine that exists for that one job and is destroyed after it (ephemeral, just-in-time). A job must never see files, caches or processes from an earlier job.

### Option A (recommended): actions-runner-controller on a small Kubernetes

1. Install k3s (or any Kubernetes) on the host, plus the ARC controller (`gha-runner-scale-set-controller` Helm chart).
2. Create a GitHub App owned by Pietro with only **Self-hosted runners: read and write** on this repo. Store its key in a Kubernetes secret, never in the repo.
3. Install one runner scale set (`gha-runner-scale-set` chart) named after the label you will put in `TRUSTED_RUNNER_LABEL`, e.g. `brasil-interface-trusted`, with `minRunners: 0`, `maxRunners: 4`, container mode `dind` off, and a pod template that runs as non-root with no host mounts. Each job gets a new pod; ARC registers it just in time and deletes it after one job.
4. For egress control on ARC, install StepSecurity's ARC harden-runner daemonset (audit mode first), or a Kubernetes `NetworkPolicy` that allows only the endpoints from section 3.

### Option B: one VM per job

1. Use a hypervisor that boots a VM from a clean image in seconds (Incus, Firecracker, Proxmox linked clones).
2. A small supervisor loop asks GitHub for a just-in-time runner config (`POST /repos/pietrobondioli/brasil-interface/actions/runners/generate-jitconfig` with the runner group id and the label), boots a fresh VM, starts `./run.sh --jitconfig <config>` inside it, and destroys the VM when the runner exits. A JIT runner takes exactly one job.
3. Give the VMs no route to the host's LAN, and an egress proxy that logs (audit) and later allows only the listed endpoints.

### Either way

- **Runner group:** Settings > Actions > Runner groups (org) or the repo's runner settings: a group with **only this repository**, **Allow public repositories** on (needed for a public repo), and **Selected workflows** set to the `@refs/heads/main` entries listed in section 2.
- **Label:** set the repo variable `TRUSTED_RUNNER_LABEL` to the scale set or label name. Unset it to send everything back to GitHub-hosted runners at once.
- **No secrets on the host** beyond the GitHub App key the controller needs. Nothing in a job should read host files.
- **Nix cache:** keep using `cache-nix-action` (GitHub's cache) rather than a host-shared `/nix/store`, so jobs stay isolated.
- **Updates:** ARC and the runner image update through Renovate-style PRs or a monthly manual bump; JIT runners refuse to start when too old, which is a feature.

## 5. Repo settings (applied with `gh`)

The exact changes and their date are recorded in the PR that introduced this file. In short:

- Branch protection on `main`: required status check **CI ok** (strict, up to date), 1 approving review, code owner review, dismiss stale reviews, last-push approval, signed commits, linear history, conversation resolution, **force pushes and deletions blocked**, **admins included**.
- Actions: approval required for runs from all outside contributors; default workflow token read-only; Actions cannot approve pull requests.
- Code scanning: default setup off (replaced by `codeql.yml`).
- Secret scanning push protection on; Dependabot alerts on (Renovate reads them; no Dependabot PRs).
- Environment `release` with Pietro as required reviewer, deployments from tags only.

Still to do by Pietro (needs his account): install the Renovate GitHub App on this repo, set up the runner host above, set `TRUSTED_RUNNER_LABEL`.
