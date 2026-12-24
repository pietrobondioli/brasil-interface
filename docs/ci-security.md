# CI security model

The repo is public and will use self-hosted runners. The rule: **code from a pull request never runs on a self-hosted runner and never sees a secret.** This page says how that is enforced, what is already set, and what Pietro must set up on the runner host.

## 1. Who runs where

| Event | Runner | Token | Secrets |
|---|---|---|---|
| `pull_request` from a fork | GitHub-hosted only | read-only (`contents: read`) | none |
| `pull_request` from a branch in this repo | GitHub-hosted only | read-only | none |
| `push` to `main` | self-hosted when `vars.TRUSTED_RUNNER_LABEL` is set, else GitHub-hosted | `contents: read` | none |
| `schedule`, `workflow_dispatch` on `main` (mutation) | self-hosted when the label is set | `contents: read` | none |
| mutation issue job (`mutation.yml`, `issue`, main only, after the ratchet) | GitHub-hosted (`ubuntu-latest`) | `contents: read`; only this job adds `issues: write` | none |
| `pull_request` touching the CLI build (`cli-build.yml`) | GitHub-hosted only (Linux, macOS, Windows) | read-only | none |
| `workflow_dispatch` on another branch (mutation) | GitHub-hosted only | `contents: read`; a `full` run reports the scores, but no issue job and no baseline change | none |
| release (`release.yml`, tags `<id>-v<version>`) | GitHub-hosted only | widened per job | only in the `release` or `release-apis` environment, after a required review |

Same-repo pull requests stay on GitHub-hosted runners on purpose. The runner group can only allow or deny by workflow ref, and a fork pull request and a same-repo pull request share the same ref shape (`refs/pull/N/merge`). Allowing one would allow the other. Members lose nothing: the same checks run on GitHub-hosted runners.

No workflow uses `pull_request_target` or `workflow_run`. zizmor fails CI if one is added in a dangerous way.

## 2. The layers

A fork can edit any workflow file in its pull request, so no single line in a workflow is a guarantee. The layers below are independent; each one alone stops a fork from reaching a self-hosted runner.

1. **Runner group restriction (the real wall, set on the runner side).** The self-hosted runners live in a runner group that allows only this repo and only named workflows on `refs/heads/main`: `brasil-interface/brasil-interface/.github/workflows/ci.yml@refs/heads/main` and `.../mutation.yml@refs/heads/main`. The release jobs never run there. A pull request runs its workflow from `refs/pull/N/merge`, which the group rejects, whatever `runs-on` says.
2. **Approval for outside contributors (repo setting).** Actions runs from every outside contributor wait for a maintainer to approve them (`fork-pr-contributor-approval: all_external_contributors`). Read the workflow diff before approving.
3. **Job-level runner choice.** Every job picks `vars.TRUSTED_RUNNER_LABEL` only for `push` to `main` (or scheduled and manual runs on `main`), and `ubuntu-latest` otherwise. Until the variable is set, everything runs on GitHub-hosted runners.
4. **Guard step.** The first step of every job that may run self-hosted fails when `runner.environment == 'self-hosted'` and the event is not trusted. It catches a misconfigured runner group.
5. **Least privilege.** Every workflow starts with `permissions: contents: read`; a job widens only what it needs (`security-events: write` for CodeQL upload, `issues: write` for the mutation issue job, main only). Checkout uses `persist-credentials: false`.
6. **No secrets in pull request workflows.** None of `ci.yml`, `codeql.yml`, `spec.yml` reads a secret. Fork pull requests get no secrets from GitHub anyway; the rule keeps same-repo pull requests the same.
7. **Release credentials behind a reviewer.** Only the publish jobs of `release.yml` hold a publishing credential, and only in the `release` or `release-apis` environment, after Pietro approves. Every registry but Maven Central and the PHP mirror uses OIDC trusted publishing, so there is no long-lived secret for it at all. Section 6 has the details.

Every package manifest refuses to publish until its release: `private` (npm), `publish = false` (Cargo), `Private :: Do Not Upload` (PyPI), `maven.deploy.skip` (Maven), `IsPackable` false (NuGet), an `allowed_push_host` that is not a URL (RubyGems), `publish_to: none` (pub.dev). Hex and `composer.json` have no such field, so `release/allowed.json` is their only gate, and Packagist reads the public repository: **do not register the PHP packages on Packagist before a release decision.** Go has no manifest field either: a version tag is the release.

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
2. A small supervisor loop asks GitHub for a just-in-time runner config (`POST /repos/brasil-interface/brasil-interface/actions/runners/generate-jitconfig` with the runner group id and the label), boots a fresh VM, starts `./run.sh --jitconfig <config>` inside it, and destroys the VM when the runner exits. A JIT runner takes exactly one job.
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
- Environment `release` with Pietro as required reviewer, deployments from tags only. Section 6 lists what the release needs on top.

Still to do by Pietro (needs his account): install the Renovate GitHub App on this repo, set up the runner host above, set `TRUSTED_RUNNER_LABEL`.

## 6. Releases

### How a release runs

1. Pietro opens a PR that bumps the version, removes the package's manifest guard (section 2) and adds its id to `release/allowed.json`. For Rust, the PR also bumps the `brasil_interface` and `brasil_interface_apis` version pins in `packages/rust/cli/Cargo.toml`. For Maven, deleting `<maven.deploy.skip>true</maven.deploy.skip>` from `packages/java/parent/pom.xml` lifts the guard for both `java` and `java-apis`; the allowlist still gates each one. Tags are plain `X.Y.Z`: no pre-release, no build part, no leading zero. The guard refuses a tag whose version differs from any version that `MANIFEST_VERSIONS` in `scripts/release_guard.py` names for the package (its manifest and the pins to its sibling packages), so the PR bumps all of them. Packages in `TAG_ONLY` (PHP) have no version in their manifest; Packagist takes the tag's version.
2. After it merges, he tags the merge commit and pushes the tag: `git tag <id>-v<version> <sha> && git push origin <id>-v<version>`. The ids are the keys of `PACKAGES` in `scripts/release_guard.py`.
3. `release.yml` runs the jobs below. The publish job waits until he approves the deployment.

| Job | Runs | Token | Credential | Package code it runs |
|---|---|---|---|---|
| guard | `scripts/release_guard.py` on the tag | `contents: read` | none | none |
| build | the package build, with the toolchain from `flake.lock` (`nix develop .#<unit>`) | `contents: read` | none, no environment, no OIDC | yes: dependencies, build scripts |
| attest | a build provenance attestation for the build's files (not for pub.dev or the PHP mirror) | `contents: read`, `id-token`, `attestations: write` | Sigstore only | none |
| cli (`rust-cli` only, `cli-build.yml`) | builds `brasili` for five targets, the `.deb`, `.rpm`, `SHA256SUMS`, npm packages, Homebrew formula and WinGet manifests, then installs them from localhost on Linux, macOS and Windows | `contents: read` | none, no environment, no OIDC | yes |
| attest-cli | an attestation for every file `cli` made | as attest | Sigstore only | none |
| publish-&lt;registry&gt; | waits for attest where there is one, then uploads | `contents: read`, plus `id-token` where the registry uses OIDC | that one registry's, in `release` (PyPI apis: `release-apis`) | none |

The build job hands the files over as an artifact. `actions/download-artifact` (v8.0.2) checks each download against the digest recorded at upload and fails the job on a mismatch (`digest-mismatch` defaults to `error`). A publish job never runs a package's build script. Its tools are pinned: by `flake.lock` (`nix develop .#<unit>`), by commit SHA (actions), or by exact version where neither applies: Dart 3.14.3 through `setup-dart` for pub.dev, Hex 2.8.0 through `mix local.hex`. pub.dev and the PHP mirror have no build artifact and no attestation: pub.dev packs the tagged source itself, and the PHP job pushes a git tree. Three registry tools pack from source and cannot upload a prebuilt file, so those publish jobs pack the tagged checkout again: `cargo publish --no-verify` (no compile, no build script) and `mix hex.publish package` with `MIX_ENV=prod` and no dependencies fetched (it evaluates our `mix.exs` and compiles nothing). Both first compare their pack with the build's file. `dart pub publish` packs and resolves the tagged source; pub runs no package code on resolve or publish. The PHP job runs only git.

`rust-cli` also ships prebuilt binaries. After attest-cli, three jobs in `release` ship them: publish-github creates the GitHub release (`contents: write`, the only job that widens `contents`) with the archives, packages, `SHA256SUMS`, install scripts and the attestation bundle; publish-npm-cli publishes `@brasil-interface/brasili-<os>-<cpu>` and then the wrapper `@brasil-interface/brasili` (OIDC); publish-homebrew, after the GitHub release, pushes `Formula/brasili.rb` to `brasil-interface/homebrew-tap` with the deploy key `HOMEBREW_TAP_DEPLOY_KEY`, over ssh that trusts only GitHub's published host key. publish-github makes the release as a draft, checks its files by name and SHA-256, and only then publishes it. A rerun replaces a leftover draft. A published release is never changed: publish-github ends green only if it already holds exactly this run's files (same names, same SHA-256), and fails otherwise. publish-npm-cli skips a version only when npm's `dist.integrity` equals this run's tarball, and fails otherwise. publish-homebrew never replaces the formula with an older version. "Re-run all jobs" rebuilds different bytes, so it fails there and changes nothing; "Re-run failed jobs" reuses the run's files. `cli-build.yml` also runs alone on a pull request that touches it, as a dry run with nothing published. `release.yml` calls it with `./`, so the file runs from the tagged commit; zizmor's `self-repository` rule is ignored on that one line because actionlint rejects the `$/` form it suggests.

WinGet takes a manual pull request. After the GitHub release: fork `microsoft/winget-pkgs`, copy the `winget/manifests/` folder from the run's `cli-dist` artifact (or run `python3 -I scripts/cli_dist.py --version <v> --dist <folder with the release's SHA256SUMS and archives> --out out`) into the fork's root, check it with `winget validate --manifest <folder>` on Windows, and open the pull request. The first one gets a human review, so allow days.

Order matters in two places. Rust: `rust-core`, then `rust-apis`, then `rust-cli`, each after the previous is on crates.io. Maven: `java` ships the parent pom and `core` in one Central deployment, so `java-apis` needs `java` released first at the same parent version.

The first release is manual for npm (`@brasil-interface/core`, `@brasil-interface/apis`), crates.io, pub.dev and Hex: trusted publishing there needs the package to exist. Publish that one version by hand from the same commit and do not push its tag, or the tag run fails at upload because the version exists. Push the tag only from the second version on. PyPI and RubyGems have pending publishers, so their first release can come from the tag. NuGet trusted publishing works from the first version.

The CLI's six npm packages cannot work that way: without the `rust-cli-v1.0.0` tag, 1.0.0 gets no GitHub release, no formula and no install-script target. So they start at a placeholder version, which creates them without blocking the tag:

1. Logged in to npm as an owner of the `brasil-interface` org, publish `0.0.0-bootstrap.0` of each under the dist-tag `bootstrap` and deprecate it:

   ```sh
   d=$(mktemp -d)
   for p in brasili brasili-linux-x64 brasili-linux-arm64 brasili-darwin-arm64 brasili-darwin-x64 brasili-win32-x64; do
     mkdir "$d/$p"
     printf '{"name":"@brasil-interface/%s","version":"0.0.0-bootstrap.0","description":"Placeholder; install 1.0.0 or later.","license":"MIT","repository":{"type":"git","url":"git+https://github.com/brasil-interface/brasil-interface.git"}}\n' "$p" > "$d/$p/package.json"
     npm publish "$d/$p" --tag bootstrap --access public
     npm deprecate "@brasil-interface/$p@0.0.0-bootstrap.0" "Placeholder; install 1.0.0 or later."
   done
   rm -rf "$d"
   ```

2. On npmjs.com, add a trusted publisher to each of the six: GitHub Actions, owner `brasil-interface`, repository `brasil-interface`, workflow `release.yml`, environment `release`.
3. Push `rust-cli-v1.0.0`. Its npm publish takes the `latest` dist-tag, which may point at the placeholder until then. Afterwards, `npm dist-tag rm @brasil-interface/<p> bootstrap` for each.

What stays visible forever: the deprecated `0.0.0-bootstrap.0` in each package's version list. Unpublishing it is not an option, because it would delete a package whose only version it is, trusted publisher included.

The `brasili` crate still follows the crates.io rule above. If `brasili 1.0.0` is published by hand, the tag run's publish-crates fails at upload; the CLI jobs do not depend on it and still ship.

Whether the same placeholder fits the other first manual releases (steps unchanged here):

| Registry | Fits | What stays visible forever |
|---|---|---|
| npm (`core`, `apis`) | yes, the same commands with those names | the deprecated `0.0.0-bootstrap.0` in the version list |
| crates.io (`brasil_interface`, `brasil_interface_apis`, `brasili`) | yes: a stub crate with the real name at `0.0.0-bootstrap.0`, then `cargo yank` | the yanked version and its page; crates.io never deletes a version |
| pub.dev | yes: a pre-release placeholder, which pub.dev does not show as the current version, retracted within its 7-day window | the retracted version; pub.dev deletes nothing |
| Hex | yes: `0.0.0-bootstrap.0`, then `mix hex.retire` | the retired version; reverting it would delete a package whose only version it is |

### Who can start one

Only Pietro. A tag matching `*-v*` starts `release.yml`, and the ruleset below lets only the repository admin role create, move or delete such a tag. No other collaborator has access to the repository. The workflow, guard script and allowlist that run are the ones in the tagged commit, so **the guard file is a safety catch against mistakes, not protection from someone with write access**: anyone who can push a tag can also change `release/allowed.json` or `release.yml` in the commit they tag. What stops a release is outside the repo files: the tag ruleset, the environment's required reviewer and tag rule, and trusted publishers bound to the environment. When he approves, Pietro checks that the run is for a tag he pushed.

### Settings the release needs

In place (checked through the API on 2026-12-22):

- **Tag ruleset "Release tags: owner only"**, active, target tags, include `refs/tags/*-v*`, `refs/tags/v*` and `refs/tags/packages/go/**` (Go releases). Rules: creation, update, deletion, non-fast-forward. Bypass: the repository admin role only.
- **Environment `release-apis`**: required reviewer Pietro, admin bypass off, the single tag rule `python-apis-v*`, no branch rule, no secrets.
- **Environment `release`**: required reviewer Pietro, tag rule `*-v*` with no branch rule, admin bypass off (checked with `gh api` on 2026-12-24).
- **Collaborators**: only Pietro (admin).
- **Trusted publishers on PyPI, RubyGems and NuGet**: re-registered by Pietro under owner `brasil-interface`, as he reported (the registries have no API to check this from here).

Still to do before the first tag:

- **Environment `release` secrets**: `GPG_PRIVATE_KEY`, `MAVEN_GPG_PASSPHRASE`, `MAVEN_CENTRAL_USERNAME`, `MAVEN_CENTRAL_PASSWORD` (Central Portal user token).
- **Deploy keys, as `release` environment secrets**: `HOMEBREW_TAP_DEPLOY_KEY` (write on `brasil-interface/homebrew-tap`, read by publish-homebrew), `PHP_MIRROR_DEPLOY_KEY` (write on `brasil-interface/php`) and `PHP_APIS_MIRROR_DEPLOY_KEY` (write on `brasil-interface/php-apis`), both read by publish-packagist. Each key reaches one repository, belongs to no person and does not expire. The jobs pin GitHub's ed25519 host key from `api.github.com/meta`; if GitHub rotates it, update the two `known_hosts` lines in `release.yml`. Create each one without printing the private key:

  ```sh
  add_key() {  # <repository> <secret name>
    d=$(mktemp -d)
    ssh-keygen -q -t ed25519 -N '' -C release.yml -f "$d/key"
    gh repo deploy-key add "$d/key.pub" --repo "brasil-interface/$1" --allow-write --title "release.yml in brasil-interface/brasil-interface"
    gh secret set "$2" --repo brasil-interface/brasil-interface --env release < "$d/key"
    rm -rf "$d"
  }
  add_key homebrew-tap HOMEBREW_TAP_DEPLOY_KEY
  add_key php PHP_MIRROR_DEPLOY_KEY
  add_key php-apis PHP_APIS_MIRROR_DEPLOY_KEY
  ```

  If `PHP_MIRROR_TOKEN` was already set, delete it (`gh secret delete PHP_MIRROR_TOKEN --repo brasil-interface/brasil-interface --env release`) and revoke the token.
- **Repository variables**: `NUGET_USER` (the nuget.org account of the trusted publishing policy) and `RUBYGEMS_OWNER_ID` (the RubyGems account ID from the pending publishers page; needed only for a gem's first push, delete it after).
- **Trusted publishers on npm, crates.io, pub.dev and Hex**, after each first manual release. Every trusted publisher names repository owner `brasil-interface`, repository `brasil-interface`, workflow `release.yml` and an environment. Without the environment, any workflow named `release.yml` on any branch gets a token the registry accepts. A publisher registered before the move to the organization names `pietrobondioli` and no longer matches: GitHub's OIDC token carries the new owner and its IDs.
- **Organization `brasil-interface`**: if the organization restricts actions (Settings > Actions > General), allow the actions `release.yml` pins: `actions/*`, `step-security/harden-runner`, `cachix/install-nix-action`, `pypa/gh-action-pypi-publish`, `rust-lang/crates-io-auth-action`, `rubygems/configure-rubygems-credentials`, `NuGet/login`, `dart-lang/setup-dart`. Keep the organization's default workflow token read-only, so `permissions:` in each job stays the only widening.

| Registry | Package | Environment | Also |
|---|---|---|---|
| npm | `@brasil-interface/core`, `@brasil-interface/apis` | `release` | |
| npm | `@brasil-interface/brasili` and `@brasil-interface/brasili-{linux-x64,linux-arm64,darwin-arm64,darwin-x64,win32-x64}` | `release` | publisher workflow `release.yml` for all six |
| PyPI | `brasil-interface` | `release` | pending publisher |
| PyPI | `brasil-interface-apis` | `release-apis` | pending publisher |
| crates.io | `brasil_interface`, `brasil_interface_apis`, `brasili` | `release` | |
| RubyGems | `brasil_interface`, `brasil_interface-apis` | `release` | pending publisher |
| NuGet | `BrasilInterface`, `BrasilInterface.Apis` | `release` | policy owner is `NUGET_USER` |
| pub.dev | `brasil_interface`, `brasil_interface_apis` | `release` | tag patterns `dart-v{{version}}` and `dart-apis-v{{version}}` |
| Hex | `brasil_interface`, `brasil_interface_apis` | `release` | workload identity, after the first manual release; no `HEX_API_KEY` |

Maven Central has no trusted publishing: it uses the user token and GPG key in `release`, and only the Maven publish job reads them. Packagist reads the mirrors `brasil-interface/php` and `brasil-interface/php-apis`, which exist, public and empty. Packages are not registered on Packagist yet. A rerun of publish-packagist ends green only when the mirror's `v<version>` tag already holds this run's tree; otherwise it fails, since Packagist versions are final.
