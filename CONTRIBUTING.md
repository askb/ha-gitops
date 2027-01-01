<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Anil Belur -->
# Contributing

Bug reports, fixes and docs are welcome. For anything that could expose a
user's token or `secrets.yaml`, use private reporting instead (see
[SECURITY.md](SECURITY.md)).

## Ground rules

- **DCO**: sign off every commit (`git commit -s`). The DCO check blocks
  PRs without a `Signed-off-by` matching the author.
- **Conventional commits**: `feat:`, `fix:`, `docs:`, `ci:`, `test:`,
  `chore:`; subject ≤ 50 characters, body wrapped at 72.
- One topic per PR. PRs are squash-merged, so the PR title becomes the
  commit subject.
- Behaviour changes need a test and a `gitops_backup/CHANGELOG.md` entry.

## Layout

| Path | What it is |
|------|------------|
| `gitops_backup/rootfs/app/gitops_backup.py` | The whole app: one stdlib-only Python file |
| `gitops_backup/{config.json,Dockerfile}` | App manifest and image (built only by the release workflow; Supervisor pulls it) |
| `tests/self_check.sh` | Behavioural contract: bootstrap, drift, upstream sync, conflict recovery, secrets hygiene (local git only) |
| `tests/test_gitops_backup.py` | PR flow, GitHub App auth and HA apply paths against fake GitHub/HA APIs |
| `tests/fuzz/` | Atheris fuzz harness for the PEM parser and the secret scanner, with seeds and a dictionary |
| `.github/workflows/validate-ha-config.yaml` | Reusable config gate users call from their config repo |
| `template/workflows/validate-ha-config.yaml` | The thin caller users copy |
| `.github/workflows/release.yaml` | Builds, signs and attests the images Supervisor installs, on a `vX.Y.Z` tag |
| `tests/fixtures/ha-config/` | Minimal HA config CI runs the gate against |

## Run the checks locally

The same checks CI runs:

```bash
pip install pre-commit && pre-commit install   # once
pre-commit run --all-files                     # lint, format, zizmor, codespell
bash tests/self_check.sh                       # behavioural contract
uv run --no-project --with pytest --with coverage \
  coverage run -m pytest && uv run --no-project --with coverage \
  sh -c 'coverage combine -q && coverage report'   # tests + 85% gate
mkdir -p /tmp/corpus && uv run --no-project --python 3.12 --with atheris \
  python tests/fuzz/fuzz_gitops_backup.py -dict=tests/fuzz/gitops_backup.dict \
  -max_total_time=60 -timeout=10 /tmp/corpus tests/fuzz/seeds   # fuzz, 60 s
```

`openssl` must be on `PATH` for the GitHub App tests.

## CI

Every job runs under [harden-runner](https://github.com/step-security/harden-runner)
with `egress-policy: block` and a per-job allow-list, so a job can only
reach the hosts listed in its workflow. If a change needs a new host (a new
action, a new download), CI fails with the connection blocked; add the host
to that job's `allowed-endpoints` and say why in the PR. The harden-runner
post step logs every domain a job resolved, which is the evidence to use.

The `Template gate (fixture)` job calls the reusable gate exactly as a user's
repo would, with egress blocked, against `tests/fixtures/ha-config`.

## Dependencies

- **Dependabot** updates the SHA-pinned actions under `.github/workflows/`.
- **Renovate** updates everything else: the template's pins, the Home
  Assistant gate version and digest, base image digests, Alpine package
  versions, pre-commit hooks and tool versions. A value is tracked when the
  line above it carries a `# renovate: datasource=… depName=…` comment; see
  `.github/renovate.json5`.

Both wait 7 days after a release before proposing it, where the registry
reports release dates.

## Releasing

Supervisor offers an update as soon as `version` in
`gitops_backup/config.json` changes on `main`, and then pulls
`ghcr.io/askb/{arch}-ha-gitops:<version>`. So the images are published
from the release PR **before** it is merged:

1. Open a release PR that bumps `version` in `gitops_backup/config.json`
   and `pyproject.toml` and adds a `## X.Y.Z` section to
   `gitops_backup/CHANGELOG.md`. If `.github/workflows/validate-ha-config.yaml`
   changed since the commit the template pins, land that change first and
   point the pin in `template/workflows/validate-ha-config.yaml` at a
   `main` commit that has it; the release refuses to run otherwise.
2. Bring the PR up to date with `main` and wait for CI, including
   `Build (aarch64 smoke)`.
3. Tag the PR's head commit and push the tag:
   `git tag -s vX.Y.Z <head-sha> -m vX.Y.Z && git push origin vX.Y.Z`.
4. Watch the Release workflow. It checks the tag against `config.json`,
   the CHANGELOG and the template pin, then per arch builds, scans
   (Trivy, before anything is pushed), pushes, signs and attests, and
   only then publishes the GitHub release. If one arch fails (for example
   an Alpine mirror lagging behind on one arch), fix or wait, then
   `gh run rerun <run-id> --failed`.
5. First release only: check that both GHCR packages (`amd64-ha-gitops`,
   `aarch64-ha-gitops`) are public. Packages the workflow creates from
   this public repository should start public; if not, change it under
   Package settings → Change visibility. Supervisor pulls anonymously.
6. Check an anonymous pull (`docker logout ghcr.io`, then
   `docker pull ghcr.io/askb/aarch64-ha-gitops:X.Y.Z`) and the commands in
   [SECURITY.md](SECURITY.md#verifying-release-images).
7. Merge the release PR. Merge nothing else between tagging and this
   step, so `main` gets exactly the tree that was released.
