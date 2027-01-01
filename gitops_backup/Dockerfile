# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Anil Belur
#
# Supervisor installs the prebuilt release image (`image` in config.json);
# it never builds this file. The base is Home Assistant's multi-arch base
# image, pinned by the digest of its index: `--platform` selects the
# amd64 or arm64 manifest under it. CI and the release build use this
# default; Renovate bumps tag and digest together.
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.25@sha256:819f73d679a1b47a63b600c367c9c7c811326b0fc40e45aceafbc177b8ea39cd
FROM ${BUILD_FROM}

# Top-level packages are pinned to a minor series (`~`), not an exact
# revision: an Alpine stable branch only ships its latest revision, so an
# exact pin would break the build at the next security fix. `apk upgrade`
# keeps the base's own packages patched; the Trivy gate fails the build if
# it does not. Exact releases are reproducible from the published, signed
# image digest and its SBOM. The repology depNames track the base's Alpine
# branch (3.24): move them together with the base image.
# renovate: datasource=repology depName=alpine_3_24/git versioning=loose
ARG GIT_VERSION=2.54
# renovate: datasource=repology depName=alpine_3_24/bash versioning=loose
ARG BASH_VERSION=5.3
# renovate: datasource=repology depName=alpine_3_24/python3 versioning=loose
ARG PYTHON3_VERSION=3.14
# renovate: datasource=repology depName=alpine_3_24/openssl versioning=loose
ARG OPENSSL_VERSION=3.5

RUN apk upgrade --no-cache \
  && apk add --no-cache \
    "git~${GIT_VERSION}" \
    "bash~${BASH_VERSION}" \
    "python3~${PYTHON3_VERSION}" \
    "openssl~${OPENSSL_VERSION}"

COPY rootfs /
RUN chmod a+x /app/gitops_backup.py /etc/services.d/gitops/run

LABEL \
  io.hass.type="addon" \
  org.opencontainers.image.source="https://github.com/askb/ha-gitops" \
  org.opencontainers.image.licenses="Apache-2.0"
