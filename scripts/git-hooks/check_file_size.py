#!/usr/bin/env python3
"""Block commits that add or update files >= 5 MiB (allows smaller assets)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MAX_BYTES = 5 * 1024 * 1024  # 5 MiB
REPO_ROOT = Path(__file__).resolve().parents[2]


def _staged_paths() -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMRT"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main() -> int:
    oversized: list[tuple[str, int]] = []
    for rel in _staged_paths():
        path = REPO_ROOT / rel
        if not path.is_file():
            continue
        try:
            size = path.stat().st_size
        except OSError:
            continue
        if size >= MAX_BYTES:
            oversized.append((rel, size))

    if not oversized:
        return 0

    print("pre-commit: files must be smaller than 5 MiB:", file=sys.stderr)
    for rel, size in sorted(oversized, key=lambda x: -x[1]):
        mib = size / (1024 * 1024)
        print(f"  {mib:.2f} MiB  {rel}", file=sys.stderr)
    print(
        "\nAdd path patterns to .gitignore or store large data outside the repo.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
