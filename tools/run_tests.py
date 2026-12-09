#!/usr/bin/env python3
"""Run every check against the carried helper code, from this tree.

  python3 tools/run_tests.py               drift check + this skill's tests + the helper's own suite
  python3 tools/run_tests.py --reference   also the helper's reference check (node 22: the
                                           reference's auth and payment middleware, locally)

The helper's tests expect the helper's layout (`skills/x402/lib`, `tests/`,
`README.md` at the root). They are run, unchanged, in a scratch copy laid out
that way and built from the carried files listed in HELPER_SOURCE.json, so what
they test is the very bytes this skill runs. Needs `requests` and `pytest`.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_mirror() -> Path:
    """A scratch tree in the helper's own layout, from the carried files."""
    manifest = json.loads((ROOT / "HELPER_SOURCE.json").read_text())
    mirror = Path(tempfile.mkdtemp(prefix="codex-x402-mirror-"))
    for carried, entry in manifest["files"].items():
        dst = mirror / entry["from"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / carried, dst)
    # The helper's tests read its file list from git (tests/test_python_floor.py).
    git = ["git", "-c", "init.defaultBranch=main", "-C", str(mirror)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    return mirror


def run(cmd: list[str], cwd: Path) -> int:
    print(f"\n$ {' '.join(cmd)}   (in {cwd.name})", flush=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(cmd, cwd=cwd, env=env).returncode


def main() -> int:
    failed = []
    if run([sys.executable, "tools/sync_helper.py", "verify"], ROOT):
        failed.append("drift")
    if run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"], ROOT):
        failed.append("skill tests")
    mirror = build_mirror()
    try:
        if run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], mirror):
            failed.append("helper suite")
        if "--reference" in sys.argv[1:]:
            if run(["sh", "scripts/reference-check/run.sh"], mirror):
                failed.append("reference check")
    finally:
        shutil.rmtree(mirror, ignore_errors=True)
    print("\nfailed: " + ", ".join(failed) if failed else "\nall green")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
