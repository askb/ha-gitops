<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- SPDX-FileCopyrightText: 2026 Anil Belur -->
# Security policy

## Supported versions

Only the latest release in the App store is supported. Update via
Settings → Apps → HA GitOps.

## Reporting a vulnerability

Use GitHub's private reporting:
<https://github.com/askb/ha-gitops/security/advisories/new>. Please do
not open a public issue for anything that could expose a user's GitHub
token or `secrets.yaml`. You should hear back within 7 days.

## What the app protects

- The GitHub token is read from the app options (Supervisor app data, not
  `/config`) and passed per git/API call via `http.extraheader`; it is
  never written to `.git/config` or the log. App options are included in
  HA backups, so encrypt them.
- Optional GitHub App auth: each run mints an installation token that
  expires after 1 hour and is scoped to the one repository with Contents
  and Pull requests write only. The JWT is signed by the openssl CLI with
  the key on stdin, never on disk.
- Staged files are scanned for secret-like content (private keys, tokens,
  inline passwords) and held back from the backup commit.
- `secrets.yaml` (and copies), `.storage/`, `.cloud/`, keys, tokens and
  the ESPHome Device Builder state are excluded through
  `.git/info/exclude` on every run and untracked if already committed.
  See `gitops_backup/DOCS.md` for the full list.

## Verifying release images

Each release image is gated on a Trivy scan, signed with cosign (keyless,
Sigstore), and has SLSA build provenance and an SPDX SBOM attached as
attestations, all produced by `.github/workflows/release.yaml`. With cosign
3.x and the GitHub CLI:

```sh
IMG=ghcr.io/askb/aarch64-ha-gitops:0.6.0   # your arch and version
cosign verify "$IMG" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  --certificate-identity-regexp '^https://github.com/askb/ha-gitops/\.github/workflows/release\.yaml@refs/tags/v'
WF=askb/ha-gitops/.github/workflows/release.yaml
gh attestation verify "oci://$IMG" --repo askb/ha-gitops --signer-workflow "$WF"
gh attestation verify "oci://$IMG" --repo askb/ha-gitops --signer-workflow "$WF" \
  --predicate-type https://spdx.dev/Document/v2.3
```

The release page carries the same attestations as files
(`*.intoto.jsonl` for provenance, `*.spdx.sigstore.json` for the SBOM,
plus the plain `*.spdx.json`), for offline checks with
`gh attestation verify --bundle`.

## Automated checks

Every CI job runs under harden-runner with egress blocked to a per-job
allow-list and SHA-pinned actions (Dependabot and Renovate keep pins
current). zizmor audits the workflows on every PR, CodeQL scans the Python
and workflow code, Trivy gates the built image on fixed CRITICAL/HIGH
findings, and OpenSSF Scorecard runs weekly. Results are in the
repository's Security tab.

The config gate users call (`.github/workflows/validate-ha-config.yaml`)
never receives secrets: it checks out the caller's repo read-only and
writes stub values for `!secret` keys.
