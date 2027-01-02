# HA GitOps — Home Assistant App

**PR-gated GitHub backup for your Home Assistant config.** Nothing force-pushes,
every change is a reviewable pull request, and CI validates your config against
pinned Home Assistant versions *before* it can merge.

[![Add repository to my Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Faskb%2Fha-gitops)
[![Open HA GitOps in my Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=9ad11a53_gitops_backup&repository_url=https%3A%2F%2Fgithub.com%2Faskb%2Fha-gitops)

The first button adds this repository to your App store. The second opens the
HA GitOps page directly and needs Home Assistant 2026.2 or later.

[![GitHub Release](https://img.shields.io/github/v/release/askb/ha-gitops?label=release)](https://github.com/askb/ha-gitops/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/askb/ha-gitops/total?label=downloads)](https://github.com/askb/ha-gitops/releases)
[![CI](https://github.com/askb/ha-gitops/actions/workflows/ci.yaml/badge.svg?branch=main)](https://github.com/askb/ha-gitops/actions/workflows/ci.yaml?query=branch%3Amain)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/askb/ha-gitops/badge)](https://scorecard.dev/viewer/?uri=github.com/askb/ha-gitops)
[![Coverage](https://img.shields.io/badge/coverage-%E2%89%A585%25%20(CI--enforced)-brightgreen)](pyproject.toml)
[![License](https://img.shields.io/github/license/askb/ha-gitops)](LICENSE)

## Why not GithubConfigSync or Git pull?

Both are good at what they do; they solve a different problem. Git pull
deploys a repo onto the box, GithubConfigSync uploads the box into a repo.
HA GitOps does both directions, but nothing lands on `main` until you have
reviewed it and CI has booted Home Assistant with it.

| | [Git pull](https://github.com/home-assistant/addons/tree/master/git_pull) (official) | [GithubConfigSync](https://github.com/MJP-76/GithubConfigSync) | **HA GitOps** |
|---|---|---|---|
| Direction | GitHub → box | Box → GitHub | **Both, every run** (pull merged PRs, then push drift) |
| Where your UI edits go | Never pushed; `reset` mode overwrites them | Committed to the repo on the next sync | **A pull request** on a dated branch |
| Review before it counts | No: whatever is on the branch is deployed | No: the sync commits directly | **Yes**: diff, comment, merge or close |
| CI before merge | — | — | **yamllint + HA config check** (pinned + `stable`) **+ smoke boot** of HA with your config |
| Applying merged changes | Restart when the config changed and passes the check | — | `reload` (no restart, refreshes open dashboards) or `restart` |
| Secrets | Whatever is in the repo lands on the box | Default ignore list; sensitive files block the upload | Path exclusions enforced on every run **+ content scan** holds back files with key/token-like content; CI uses stubs |
| GitHub auth | Deploy key or user/password | OAuth device flow | Fine-grained PAT or **your own GitHub App** (1-hour tokens) |
| UI | App options | Web UI: sync button, schedules, dated releases | App options + status sensor; review happens on GitHub |
| Install | Prebuilt image | Built on your box | **Prebuilt image, cosign-signed, with SLSA provenance + SBOM** ([verify](SECURITY.md#verifying-release-images)) |

Pick Git pull if the repo is the only place you edit. Pick GithubConfigSync
if you want a one-click copy with a UI. Pick HA GitOps if you edit in the
HA UI **and** want every change reviewed and boot-tested before it is
accepted.

## How it works

```mermaid
flowchart LR
    subgraph HA["🏠 Home Assistant box"]
        CFG[("/config")]
        ADDON["HA GitOps app<br/>two-way sync, every run:<br/>⬇ pull merged → ⬆ push drift"]
        CFG -- "① local edits<br/>(UI, HA upgrades)" --> ADDON
        ADDON -- "⑤ merged changes<br/>applied to /config" --> CFG
    end

    subgraph GH["☁️ GitHub"]
        BR["auto-backup/… branch"]
        PR{{"Pull Request"}}
        subgraph CI["CI gate — must pass"]
            LINT["yamllint"]
            CHECK["HA config check<br/>pinned + stable matrix"]
            BOOT["HA smoke boot<br/>container must start"]
        end
        MAIN[("main")]
    end

    YOU(("👤 You / dev<br/>author & review"))

    ADDON -- "② drift → branch + PR" --> BR
    BR --> PR
    YOU -- "② or: submit config<br/>change PR yourself" --> PR
    PR --> LINT & CHECK & BOOT
    LINT & CHECK & BOOT --> YOU
    YOU -- "③ merge" --> MAIN
    MAIN -- "④ pull --rebase<br/>on the next run" --> ADDON

    classDef box fill:#1c3a5e,stroke:#7fb3ff,color:#ffffff
    classDef addon fill:#0d7a5f,stroke:#34c39a,color:#ffffff
    classDef gate fill:#7a3b0d,stroke:#ffb066,color:#ffffff
    classDef human fill:#5e1c4a,stroke:#ff7fd4,color:#ffffff
    classDef store fill:#333d3a,stroke:#9aa5a1,color:#ffffff
    class ADDON addon
    class LINT,CHECK,BOOT gate
    class YOU human
    class CFG,MAIN,BR,PR store
```

**The loop, numbered:** ① you edit via the HA UI (or an upgrade changes files) →
② the app turns that drift into a PR — or you open a config PR yourself →
③ CI gates it, you merge → ④ the app's next run pulls merged `main` →
⑤ and applies it to `/config`. Both directions go through the same run:
it **pulls first, then pushes drift**, so box and repo converge on `main`.

1. **Daily (configurable) run** on your Home Assistant box:
   stash local drift → `pull --rebase` from `origin/main` (picks up PRs you
   merged) → re-apply → if the live config changed, commit to a dated
   `auto-backup/…` branch and **open a PR** via the GitHub API.
2. **CI on the PR** (template workflow included): yamllint + full
   `frenck/action-home-assistant` validation against a pinned HA version (with
   a `stable` early-warning leg) **+ a smoke boot** — the pinned HA Core
   container starts with your config and must answer HTTP with no
   `Invalid config` — upgrade breakage surfaces in CI, not on your Pi.
3. **You merge** (from your phone, if you like). The next app run rebases the
   merged state back onto the box.

## Quick start

Every step below is exercised by CI on each change to this repo; the right
column says where.

| Step | What to do | Tested by |
|---|---|---|
| 1 | Add this repository to the App store (first button above, or Settings → Apps → App store → ⋮ → **Repositories** and paste `https://github.com/askb/ha-gitops`) and install **HA GitOps** | `Add-on Lint` (manifest), `Build (amd64 smoke)` and `Build (aarch64 smoke)` (image builds, Trivy clean); the installed image is the signed release build |
| 2 | Create a GitHub repo (private recommended) and a fine-grained PAT with *Contents* and *Pull requests* read/write on it, or your own [GitHub App](gitops_backup/DOCS.md#use-a-github-app-instead-of-a-pat) for 1-hour tokens | `test_app_auth_mints_scoped_token_and_uses_it` |
| 3 | Configure the app with `dry_run: true` and `run_at_start: true`, start it, read `gitops_backup.log` in your config folder | `self_check.sh` §1 (dry-run bootstrap: `.gitignore` seeded, status `success:dry_run:bootstrap`) |
| 4 | Set `dry_run: false`, restart: the first run pushes the initial import | `self_check.sh` §2 (import pushed, `secrets.yaml` and the token stay off git) |
| 5 | Edit something in the HA UI; the next run opens a PR | `self_check.sh` §3, `test_drift_opens_pr`, `test_open_pr_is_reused_not_duplicated` |
| 6 | Copy [`template/workflows/validate-ha-config.yaml`](template/workflows/validate-ha-config.yaml) into `.github/workflows/` of your config repo and add a stub line per `!secret` key | `Template gate (fixture)`: the same reusable workflow, run against [`tests/fixtures/ha-config`](tests/fixtures/ha-config) |
| 7 | Protect `main`: require *Validate / HA Config Validation (pinned)* and *Validate / HA Smoke Boot* | — |
| 8 | Merge the PR; the next run pulls it and reloads HA | `self_check.sh` §3b (merged PR pulled, live files intact), §3c (conflict keeps the live file), `test_merged_dashboard_change_is_pushed_to_open_sessions` |

App configuration:

```yaml
github_repo: you/your-ha-config
github_token: github_pat_…
base_branch: main
branch_prefix: auto-backup
interval_hours: 24
run_at_start: true   # otherwise the first run waits interval_hours
dry_run: true        # start with a dry run, check the log, then set false
signoff: true
```

First run bootstraps the git repo in `/config` (seeding a Home Assistant
`.gitignore` covering `secrets.yaml`, `.storage/`, databases, logs) and pushes
the initial import; every run after that only ever opens PRs.

The template calls the gate in this repository at a pinned commit, so its
action pins and the Home Assistant version stay current here (Dependabot,
Renovate) and you pick them up by bumping one SHA; Dependabot or Renovate
in your config repo can do that for you. Inputs: `secret-stubs`,
`config-path`, `ha-version`, `stable-leg`, `smoke-boot`, `egress-policy`,
`allowed-endpoints` (see the template's comments).

## Status sensor (optional)

The app writes `.gitops_backup_status` (`status:detail:extra`) to your config
dir. Expose it in HA:

```yaml
command_line:
  - sensor:
      name: GitOps Backup Status
      command: "cat /config/.gitops_backup_status 2>/dev/null || echo 'unknown'"
      scan_interval: 3600
```

## Deploying merged changes back to the box

Merged PRs are pulled into `/config` on the next scheduled run and applied
to the running Home Assistant according to `apply_after_pull` (`reload`
by default, `restart` for `configuration.yaml` / `custom_components/`
changes, `auto` to pick per merge). A restart only happens if Home
Assistant's config check passes; a blocked restart is retried every run. To apply immediately, restart the app with `run_at_start: true`.

Do **not** `git reset --hard` in `/config` by hand: any UI edit made since
the last backup is uncommitted drift and would be wiped.

## Options

| Option | Default | Description |
|--------|---------|-------------|
| `github_repo` | — | `owner/repo` to back up into (required) |
| `github_token` | — | Fine-grained PAT (required unless a GitHub App is set) |
| `github_app_id` / `github_app_private_key` | — | Optional GitHub App: each run mints a 1-hour token scoped to the one repo ([setup](gitops_backup/DOCS.md#use-a-github-app-instead-of-a-pat)) |
| `base_branch` | `main` | Branch PRs target |
| `branch_prefix` | `auto-backup` | Prefix for backup branches |
| `interval_hours` | `24` | Hours between runs (1–168) |
| `run_at_start` | `false` | Also run when the app starts; when `false`, the first run happens `interval_hours` after the start |
| `dry_run` | `false` | Log what would change; push nothing |
| `commit_name` / `commit_email` | see config | Commit author |
| `signoff` | `true` | Add `Signed-off-by` (DCO) to commits |
| `apply_after_pull` | `reload` | Apply merged PRs to the running HA: `auto` / `reload` / `restart` / `off` |

## Security notes

- The token lives in the app options (kept in the Supervisor's app data,
  masked in the UI), never in `/config`, git or `.git/config`: it is passed
  per network call only, so other apps with config access never see it.
  App options are part of HA backups, so encrypt your backups. With a
  [GitHub App](gitops_backup/DOCS.md#use-a-github-app-instead-of-a-pat) the
  box holds the app key and 1-hour tokens instead of a long-lived PAT.
- `secrets.yaml` **and any copy of it** (`secrets.yaml.bak-*`, `*.orig`,
  `*.bak`, `zigbee2mqtt/secret.yaml`), `.storage/`, `.cloud/`, keys/tokens,
  databases, logs, and the app's own status/log files are excluded on
  every run via `.git/info/exclude` — not just the seeded `.gitignore` — and
  anything a previous run already committed is untracked automatically.
  (Committing status files creates a PR-per-day feedback loop — learned the
  hard way.)
- While a backup PR is open, new drift is pushed onto that same PR instead of
  opening another one each day.
- CI validates with **stub** secrets; your real `secrets.yaml` never leaves the box.
- Nothing in this app ever force-pushes or writes to your base branch after
  the initial bootstrap import.
- Supply chain: every CI job runs under
  [harden-runner](https://github.com/step-security/harden-runner) with
  egress **blocked** to a per-job allow-list, all actions are SHA-pinned
  (Dependabot and Renovate keep them current), workflows are audited by
  [zizmor](https://docs.zizmor.sh) on every PR, the Python and workflow code
  by CodeQL, the built image by Trivy (CRITICAL/HIGH, fixed only), and the
  repo by [OpenSSF Scorecard](https://scorecard.dev/viewer/?uri=github.com/askb/ha-gitops)
  weekly. The image you install is built by the release workflow, not on
  your box: Trivy-gated, cosign-signed, with SLSA build provenance and an
  SPDX SBOM ([verify it](SECURITY.md#verifying-release-images)). Report
  vulnerabilities per [SECURITY.md](SECURITY.md).
- **This is change tracking, not disaster recovery** — pair it with HA's
  native encrypted backups + the Google Drive Backup app for full system
  state (`secrets.yaml`, `.storage/`, databases, apps). See the app
  DOCS for the full "what is backed up where" table and where secrets belong.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): DCO sign-off, conventional commits,
the local checks CI runs, and how dependencies are kept current. The
backup logic is one stdlib-only Python file
(`gitops_backup/rootfs/app/gitops_backup.py`) with a behavioural contract
in `tests/self_check.sh`, API-level tests in `tests/test_gitops_backup.py`
(coverage gate: 85%) and an atheris fuzz harness in `tests/fuzz/`.

## License

Apache-2.0
