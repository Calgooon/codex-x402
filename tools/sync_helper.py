#!/usr/bin/env python3
"""Keep this skill's copy of the x402 helper byte-equal to one helper commit.

The Codex skill carries the x402 helper's own library and scripts unchanged
(https://github.com/Calgooon/x402, `skills/x402/`), plus the helper's tests and
the documents those tests read. HELPER_SOURCE.json names the helper commit the
files were taken from and the SHA-256 of every carried file.

  python3 tools/sync_helper.py verify            offline: every carried file matches HELPER_SOURCE.json
  python3 tools/sync_helper.py check             online: the recorded commit's bytes equal the carried bytes,
                                                 and says whether the helper's main has moved on
  python3 tools/sync_helper.py refresh [REF]     take the files from REF (a commit, tag or branch; default main)
        [--from PATH]                            ... from a local clone of the helper instead of GitHub

`refresh` rewrites the carried files, HELPER_SOURCE.json and VERSION. Codex's own
files (SKILL.md, README.md, CHANGELOG.md, agents/, tools/, tests/) are never
touched: read the helper's CHANGELOG and bring SKILL.md and README.md into step
by hand, then run `python3 tools/run_tests.py`.

Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "HELPER_SOURCE.json"
REPOSITORY = "https://github.com/Calgooon/x402"

# Helper path prefix -> carried path prefix. First match wins. A helper file no
# rule maps and no IGNORE entry names stops `refresh`: a new upstream file is a
# decision, not a silent copy.
RULES = [
    ("skills/x402/SKILL.md", "upstream/helper-SKILL.md"),  # never a second SKILL.md in the tree
    ("skills/x402/lib/", "lib/"),
    ("skills/x402/scripts/", "scripts/"),
    ("skills/x402/cli.py", "cli.py"),
    ("skills/x402/requirements.txt", "requirements.txt"),
    ("tests/", "upstream/tests/"),
    ("scripts/", "upstream/scripts/"),
    ("README.md", "upstream/README.md"),
    ("CHANGELOG.md", "upstream/CHANGELOG.md"),
    ("LICENSE", "upstream/LICENSE"),
]
IGNORE_PREFIXES = (".claude-plugin/", ".github/", ".claude-docs-logs/", ".gitignore",
                   "NORTH-STAR.md")  # the helper's own; this repository has its own
# Carried directories that hold nothing but carried files.
CARRIED_DIRS = ("lib", "scripts", "upstream")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def carried_path(helper_path: str) -> str | None:
    for src, dst in RULES:
        if helper_path == src or (src.endswith("/") and helper_path.startswith(src)):
            return dst + helper_path[len(src):]
    return None


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text())


def tracked_files(clone: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(clone), "ls-files"], check=True,
                         capture_output=True, text=True).stdout
    return sorted(line for line in out.splitlines() if line)


def carried_on_disk() -> set[str]:
    found = set()
    for d in CARRIED_DIRS:
        for p in (ROOT / d).rglob("*"):
            if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                found.add(p.relative_to(ROOT).as_posix())
    for f in ("cli.py", "requirements.txt"):
        if (ROOT / f).exists():
            found.add(f)
    return found


def verify() -> list[str]:
    """Offline: the carried files are exactly the manifest's, byte for byte."""
    m = load_manifest()
    problems = []
    for carried, entry in m["files"].items():
        p = ROOT / carried
        if not p.is_file():
            problems.append(f"missing: {carried} (helper {entry['from']})")
        elif sha256(p) != entry["sha256"]:
            problems.append(f"changed: {carried} differs from helper {entry['from']} at {m['commit'][:12]}")
    for extra in sorted(carried_on_disk() - set(m["files"])):
        problems.append(f"not from the helper: {extra} (carried folders hold helper files only)")
    version = (ROOT / "VERSION").read_text().strip()
    if version != m["version"]:
        problems.append(f"VERSION says {version}, the carried helper is {m['version']}")
    return problems


def clone(ref: str | None, local: str | None) -> tuple[Path, Path]:
    tmp = Path(tempfile.mkdtemp(prefix="x402-helper-"))
    dest = tmp / "x402"
    source = local or REPOSITORY
    subprocess.run(["git", "clone", "-q", source, str(dest)], check=True)
    if ref:
        subprocess.run(["git", "-C", str(dest), "checkout", "-q", "--detach", ref], check=True)
    return tmp, dest


def helper_version(clone_dir: Path) -> str:
    text = (clone_dir / "skills/x402/SKILL.md").read_text()
    m = re.search(r"^version:\s*([0-9][^\s]*)\s*$", text, re.M)
    if not m:
        sys.exit("the helper's SKILL.md names no version")
    return m.group(1)


def mapping(clone_dir: Path) -> dict[str, str]:
    files, unmapped = {}, []
    for f in tracked_files(clone_dir):
        if f.startswith(IGNORE_PREFIXES):
            continue
        dst = carried_path(f)
        if dst is None:
            unmapped.append(f)
        else:
            files[dst] = f
    if unmapped:
        sys.exit("helper files no rule maps (add a rule or an ignore in tools/sync_helper.py):\n  "
                 + "\n  ".join(unmapped))
    return files


def refresh(ref: str | None, local: str | None) -> None:
    tmp, src = clone(ref or "origin/main" if not local else ref, local)
    try:
        files = mapping(src)
        old = load_manifest()["files"] if MANIFEST.exists() else {}
        for carried in set(old) - set(files):
            (ROOT / carried).unlink(missing_ok=True)
        entries = {}
        for carried, helper in sorted(files.items()):
            dst = ROOT / carried
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src / helper, dst)
            shutil.copymode(src / helper, dst)
            entries[carried] = {"from": helper, "sha256": sha256(dst)}
        commit = subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], check=True,
                                capture_output=True, text=True).stdout.strip()
        version = helper_version(src)
        MANIFEST.write_text(json.dumps({
            "repository": REPOSITORY,
            "commit": commit,
            "version": version,
            "files": entries,
        }, indent=2) + "\n")
        (ROOT / "VERSION").write_text(version + "\n")
        print(f"carried {len(entries)} files from the helper {version} at {commit}")
        print("next: bring SKILL.md, README.md and CHANGELOG.md into step, then python3 tools/run_tests.py")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check(local: str | None) -> int:
    """Online: the recorded commit holds exactly the carried bytes."""
    m = load_manifest()
    tmp, src = clone(m["commit"], local)
    try:
        problems = verify()
        files = mapping(src)
        if set(files) != set(m["files"]):
            problems.append(f"the helper at {m['commit'][:12]} maps to other files: "
                            f"{sorted(set(files) ^ set(m['files']))}")
        for carried, helper in files.items():
            if carried in m["files"] and sha256(src / helper) != m["files"][carried]["sha256"]:
                problems.append(f"the helper's {helper} at {m['commit'][:12]} is not the recorded bytes")
        subprocess.run(["git", "-C", str(src), "fetch", "-q", "origin", "main"], check=False)
        head = subprocess.run(["git", "-C", str(src), "rev-parse", "FETCH_HEAD"],
                              capture_output=True, text=True).stdout.strip()
        if head and head != m["commit"]:
            print(f"note: the helper's main is at {head[:12]}; this skill carries {m['commit'][:12]} "
                  f"({m['version']}). Run tools/sync_helper.py refresh when a release lands.")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for p in problems:
        print(p)
    if not problems:
        print(f"ok: {len(m['files'])} carried files equal the helper {m['version']} at {m['commit'][:12]}")
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    local = None
    if "--from" in argv:
        i = argv.index("--from")
        local = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    cmd = argv[0] if argv else "verify"
    if cmd == "verify":
        problems = verify()
        for p in problems:
            print(p)
        if not problems:
            m = load_manifest()
            print(f"ok: {len(m['files'])} carried files match HELPER_SOURCE.json ({m['version']})")
        return 1 if problems else 0
    if cmd == "check":
        return check(local)
    if cmd == "refresh":
        refresh(argv[1] if len(argv) > 1 else None, local)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
