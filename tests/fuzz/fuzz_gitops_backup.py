#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Anil Belur
"""Atheris fuzz targets for the two parsers that see untrusted input.

- ``normalize_pem``: the GitHub App key, however it was pasted into the
  app options. It must either reject the input with ValueError or return a
  canonical PEM that it maps to itself.
- ``find_credential``: the content scanner that holds secrets back from a
  backup commit. It runs over every staged file, so it must not crash or
  backtrack catastrophically (libFuzzer ``-timeout``), and a token on its
  own line must be caught whatever surrounds it.

Run (CI does the same for 60 s; the first directory collects new inputs):
    mkdir -p /tmp/corpus && uv run --no-project --python 3.12 --with atheris \
      python tests/fuzz/fuzz_gitops_backup.py -dict=tests/fuzz/gitops_backup.dict \
      -max_total_time=60 -timeout=10 -max_len=65536 /tmp/corpus tests/fuzz/seeds
"""

from __future__ import annotations

import importlib.util
import string
import sys
from pathlib import Path
from typing import Any

import atheris

APP = Path(__file__).resolve().parents[2] / "gitops_backup" / "rootfs" / "app" / "gitops_backup.py"
_spec = importlib.util.spec_from_file_location("gitops_backup", APP)
assert _spec and _spec.loader
gb: Any = importlib.util.module_from_spec(_spec)
sys.modules["gitops_backup"] = gb
_spec.loader.exec_module(gb)

TOKEN_CHARS = (string.ascii_letters + string.digits).encode()


def check_pem(raw: str) -> None:
    try:
        out = gb.normalize_pem(raw)
    except ValueError:
        return
    lines = out.split("\n")
    assert lines[0].startswith("-----BEGIN ") and lines[0].endswith("-----"), out
    assert lines[-2].startswith("-----END ") and lines[-1] == "", out
    assert all(len(line) <= 64 for line in lines[1:-2]), out
    assert gb.normalize_pem(out) == out, "normalize_pem is not idempotent"


def check_scanner(prefix: bytes, token: bytes, suffix: bytes) -> None:
    gb.find_credential(prefix + suffix)  # unplanted, so every rule gets to run
    data = prefix + b"\n" + token + b"\n" + suffix
    assert gb.find_credential(data) is not None, "planted GitHub token not detected"


def test_one_input(data: bytes) -> None:
    # Byte 0 picks the target (odd: PEM, even: scanner) and, for the scanner,
    # where in the rest of the input the token is planted, so the seeds in
    # tests/fuzz/seeds map to a known target.
    if not data:
        return
    selector, payload = data[0], data[1:]
    if selector & 1:
        check_pem(payload.decode("utf-8", "replace"))
        return
    split = len(payload) * (selector >> 1) // 128
    body = bytes(TOKEN_CHARS[b % len(TOKEN_CHARS)] for b in payload[:80].ljust(36, b"a"))
    check_scanner(payload[:split], b"ghp_" + body, payload[split:])


def main() -> None:
    atheris.instrument_all()
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
