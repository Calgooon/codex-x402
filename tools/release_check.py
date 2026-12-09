#!/usr/bin/env python3
"""The one check a maintainer runs before a release. No CI runs on this repository.

  python3 tools/release_check.py

Runs, from this tree, in order, and keeps going after a failure so every result
is printed:

  1. drift      tools/sync_helper.py verify: every carried file is byte-equal to
                the helper commit HELPER_SOURCE.json names
  2. tests      tools/run_tests.py: this skill's tests and the helper's own suite,
                run against the carried files
  3. smoke      tools/smoke.sh --offline: the skill's commands against a stub
                wallet and the reference's door (no real wallet, no payment)

Needs `requests` and `pytest` for the Python running it, and node 22 or later
for the smoke. Exits 0 only when all three pass; the last line says which failed.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("drift", [sys.executable, "tools/sync_helper.py", "verify"]),
    ("tests", [sys.executable, "tools/run_tests.py"]),
    ("smoke", ["sh", "tools/smoke.sh", "--offline"]),
]


def main() -> int:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    version = (ROOT / "VERSION").read_text().strip()
    failed = []
    for name, cmd in STEPS:
        print(f"\n== {name}: {' '.join(cmd)}", flush=True)
        step_env = dict(env, PYTHON=sys.executable) if name == "smoke" else env
        if subprocess.run(cmd, cwd=ROOT, env=step_env).returncode != 0:
            failed.append(name)
    if failed:
        print(f"\nrelease check {version}: FAILED: {', '.join(failed)}")
        return 1
    print(f"\nrelease check {version}: all green (drift, tests, smoke)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
