# Changelog

## 0.6.1

- Fix: a restart that worked was logged as `Failed to call
  homeassistant.restart; apply manually in HA`, because Home Assistant
  shuts down before it replies. Real failures are still reported, now with
  the reason.
- The app has an icon and a logo.
- Docs: set `run_at_start: true` for the first run. Without it the app
  waits `interval_hours` before it does anything.

## 0.6.0

- Feature: `apply_after_pull: auto` restarts Home Assistant when a merge
  touches `configuration.yaml`, `custom_components/` or `packages/`, and
  reloads otherwise. The default stays `reload`.
- Both `auto` and `restart` now run Home Assistant's config check first. If
  it fails, nothing is restarted, the reason is logged, and the restart is
  retried on every run until the config is valid.
- Fix: a damaged GitHub App key is rejected with a clear message instead of
  failing later at signing.
- Fix: scanning a file with a very long run of blank lines for secrets no
  longer stalls a backup.
- Image: the app now installs a prebuilt image from GHCR
  (`ghcr.io/askb/{arch}-ha-gitops`) instead of building on your box, so
  installs and updates on a Pi take seconds rather than minutes.
- Supply chain: every release image is gated on a Trivy scan, signed with
  cosign (keyless, Sigstore), and carries SLSA build provenance and an SPDX
  SBOM as registry attestations; the same Sigstore bundles are attached to
  the GitHub release. See SECURITY.md to verify them.
- Image: base images are pinned by digest and the installed packages
  (git, bash, python3, openssl) to their minor series; Renovate proposes
  the bumps.
- Platforms: armv7 is no longer offered. Home Assistant publishes no
  Alpine 3.24 base image for armv7 (installs have failed since 0.5.2), and
  Home Assistant itself has dropped 32-bit ARM.
- CI gate: the template is now a thin caller of a reusable workflow in this
  repository, pinned by commit SHA, so fixes reach you as a one-line pin
  bump. Its checks are now named *Validate / HA Config Validation
  (pinned)* and *Validate / HA Smoke Boot*: update your branch protection
  (see DOCS, "Add the CI gate"). The gate pins Home Assistant 2026.12 by
  digest and blocks or audits network egress.
- Security: a failed authenticated git command (e.g. a rejected push)
  printed the base64-encoded token header to the app log. The header now
  reaches git through its `GIT_CONFIG_*` environment, so it is neither in
  the log nor in the process arguments. Rotate the token if your log ever
  showed `git -c http.extraheader=… failed`.
- Auth: optional GitHub App instead of a PAT (`github_app_id`,
  `github_app_private_key`). Each run mints a 1-hour installation token
  scoped to the backup repository with Contents and Pull requests write
  only; the JWT is signed by the openssl CLI with the key on stdin, never
  on disk. The PAT path is unchanged.

## 0.5.3

- Fix: a merged dashboard change now reaches browsers that already have
  the dashboard open. Home Assistant re-reads a YAML dashboard only when a
  client asks for it, and `homeassistant.reload_all` does not, so open
  tabs kept showing the old cards until reloaded by hand. After a pull
  that changes YAML, the app now fetches each YAML dashboard once over the
  WebSocket API, which makes Home Assistant notify every open session.
  Only with `apply_after_pull: reload`; failures are logged, never fatal.
- Status: a run that pulled and applied a merged PR with nothing to back
  up now reads `success:no_changes:applied <sha>` instead of a bare
  `success:no_changes:`.
- Docs: UI-managed dashboards are out of scope, and `interval_hours`
  bounds how long a merged PR takes to reach Home Assistant.
- Docs: checklist for verifying the full-backup layer (encryption,
  failed uploads, archive size, duplicate jobs).

## 0.5.2

- Security: staged files are scanned for secret-like **content** (private
  key blocks, GitHub/AWS/Slack/Google tokens, JWTs, inline
  `password: literal`) and held back from the backup commit; held files are
  listed in the PR body, and a run with only such files ends
  `warning:secrets_held`. Complements the path-based exclusions.
- Image: base bumped to Home Assistant base `3.24` (Alpine 3.24) and
  `apk upgrade` runs at build time, so published images carry current
  Alpine security fixes. No functional change.
- CI: harden-runner on every job, Trivy image scan (CRITICAL/HIGH,
  fixed-only) gates the build, zizmor + CodeQL + Scorecard workflows,
  Dependabot for action pins. See `SECURITY.md`.

## 0.5.1

- Security: exclude `esphome/.device-builder*` (ESPHome Device Builder
  state incl. the 32-byte `.device-builder-peer-link-key.bin`) and
  `*-key.bin`. Found on the first 0.5.0 run on a real box: the key landed
  in a backup PR. Existing installs: the pattern is enforced via
  `.git/info/exclude` on the next run; a PR already containing the file
  must be closed by hand.
- Fix: "N changed file(s)" in the PR body counted an untracked directory
  as one entry; it now counts files (`git status --porcelain -uall`),
  matching the listed files.

## 0.5.0

- Rewrite: the backup script is now Python (`gitops_backup.py`, stdlib
  only) instead of bash. Behaviour, options, status file and log format are
  unchanged; `tests/self_check.sh` (the parity gate) runs unmodified against
  the new implementation. `jq` and `curl` are no longer installed in the
  image.
- Fix (#17): default `commit_email` is now
  `gitops-backup@users.noreply.github.com` — the old `@localhost` default
  was rejected by the DCO GitHub App. Existing installs keep whatever value
  is saved in their options.
- Dev: `pyproject.toml` with ruff/mypy/pytest; new `tests/test_gitops_backup.py`
  drives PR creation / de-duplication against a fake GitHub API; ruff
  pre-commit hooks; new "Python Lint & Tests" CI job.
- Docs: "add-on" → "app" in all user-facing text, following Home
  Assistant's rename. Platform identifiers (`io.hass.type=addon`, linter
  action, badge URLs, CI job/check names) are unchanged.

## 0.4.1

- Fix: `secrets.yaml.*` in 0.4.0 also matched committed templates such as
  `secrets.yaml.example`, untracking them and putting their deletion into
  the backup PR. `secrets.yaml.{example,sample,template,dist}` are now
  explicitly allowed; `*.bak.*` (e.g. `entity_registry.bak.<ts>` registry
  dumps) is excluded. The untracker now uses git's own matcher so negations
  behave exactly as in `.gitignore`.

## 0.4.0

- Security: backup/editor copies of `secrets.yaml` (`secrets.yaml.*`, `*.bak`,
  `*.bak-*`, `*.orig`, `*.secret`) and `zigbee2mqtt/secret.yaml` are now on the
  never-commit list. A `secrets.yaml.bak-<date>` left by a manual edit was
  enough to put every real secret into a backup PR.
- Security: the GitHub token is no longer stored in `/config/.git/config`
  (readable by any app with config access and included in HA full
  backups). The remote is token-less; auth is passed per network call via
  `http.extraheader`. Existing installs are scrubbed on the next run.
- Fix: one open backup PR at a time. While a PR is unmerged, new drift is
  pushed onto its branch (`pr_updated`) and unchanged drift is a no-op
  (`pr_open_unchanged`) instead of opening a near-identical PR every run
  (a consequence of 0.3.1 keeping drift on disk until merged).
- Change: the backup commit is built from the index (`write-tree` /
  `commit-tree`) — the app never switches branches in `/config` any more.
- Change: commit and PR bodies list the changed files.
- Change: `GITHUB_API_URL` is honoured (GitHub Enterprise / tests).
- Template: required HA gate bumped from 2026.3 to 2026.10.

## 0.3.1

- Fix: after pushing a backup branch the app no longer rolls the live
  config back. Returning to the base branch used `git checkout`, which
  rewrote `/config` to the pre-backup base branch: every backed-up change
  (UI edits, HACS updates) vanished from disk until the next run pulled the
  merged PR, edits made in that window hit stale files (the source of
  `stash_conflict` / `pull_rebase_failed`), and if the PR was never merged
  the drift was lost for good. HEAD now moves back without touching the
  working tree, so the drift stays uncommitted and is reconciled on the next
  run.
- Fix: after a `stash_conflict` the app kept the live files but left the
  conflict in the git index, so every later run failed with `needs merge` /
  `could not write index` and no backup or upstream sync happened again
  until someone ran `git reset` by hand. The index is now cleared right after
  the conflict, and a repo already stuck that way heals on the next run.
  The working tree (the live config) is never touched.

## 0.3.0

- Feature: `apply_after_pull` — after a merged PR is pulled into `/config`, the
  app now applies it to the running Home Assistant instead of leaving files
  on disk unloaded. Default `reload` calls `homeassistant.reload_all` (no
  restart); `restart` restarts HA (for `configuration.yaml` integration or
  `custom_components/` changes); `off` keeps the previous behaviour. Only fires
  when the sync actually advanced `HEAD`, never in `dry_run`. Requires the
  app's Home Assistant API access (now enabled via `homeassistant_api`).

## 0.2.1

- Security: the never-commit guarantee (secrets, credentials, `.storage/`,
  app runtime files) now holds for **migrated** repos too, not just fresh
  ones. Patterns are enforced via `.git/info/exclude` on every run, and any
  secret a prior run already committed is untracked (the removal flows out
  through the next backup PR). Previously a repo that arrived with its own
  `.gitignore` lacking these entries could leak an OAuth token or key.

## 0.2.0

- Docs: make the two-pillar backup model explicit — config repo (this app)
  + encrypted HA full backup (e.g. Google Drive Backup) = 100% restorable;
  neither alone is enough. Sharpened the "what is backed up where" table
  (names exactly what `.storage/` holds and what lives outside `/config`).
- Security: seed `.gitignore` now also excludes `*.token` / `.google.token`
  so OAuth tokens (e.g. Google Calendar) never land in the repo.
- First bootstrap now logs a disaster-recovery warning: this app versions
  declarative config only; run HA full backups for a complete restore.

## 0.1.1

- Fix: keep the app's own runtime files (`.gitops_backup_status`,
  `gitops_backup.log`) out of backups when migrating a repo that already has a
  `.gitignore` — they were previously swept into backup PRs and risked a
  status-file PR feedback loop. Now excluded via `.git/info/exclude` on every
  run, and untracked if a prior run committed them.

## 0.1.0

- Initial release: PR-gated backup (stash → rebase → drift → branch → PR),
  dry-run mode, DCO sign-off, seeded HA `.gitignore`, status file for a
  `command_line` sensor, template CI workflow for the config repo.
