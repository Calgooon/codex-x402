"""The one-word setup: `setup` at the skill's root (POSIX sh)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "setup"


def skill_copy(tmp_path: Path) -> Path:
    dst = tmp_path / "x402"
    dst.mkdir()
    for name in ("setup", "VERSION", "requirements.txt"):
        shutil.copy2(ROOT / name, dst / name)
    return dst


def run_setup(skill: Path, **env: str) -> subprocess.CompletedProcess:
    full_env = dict(os.environ, **env)
    full_env.pop("NO_COLOR", None)
    return subprocess.run(
        ["sh", str(skill / "setup")], env=full_env, capture_output=True, text=True, timeout=600
    )


def test_setup_is_executable_posix_sh_with_set_eu():
    assert os.access(SETUP, os.X_OK)
    text = SETUP.read_text()
    assert text.startswith("#!/bin/sh\n")
    assert "\nset -eu\n" in text
    assert "[[" not in text and "function " not in text and "local " not in text


@pytest.mark.skipif(shutil.which("dash") is None, reason="dash not installed")
def test_setup_parses_under_dash():
    assert subprocess.run(["dash", "-n", str(SETUP)]).returncode == 0


def test_missing_python_says_what_to_install(tmp_path):
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PYTHON="no-such-python3")
    assert out.returncode == 1
    assert "Python 3 is not installed" in out.stderr
    assert "3.8 or later" in out.stderr
    assert not (skill / ".venv").exists()


def test_old_python_is_refused_by_version(tmp_path):
    fake = tmp_path / "python-old"
    fake.write_text(
        "#!/bin/sh\n"
        'case "$2" in *version_info\\ \\>=*) exit 1;; esac\n'
        "echo 3.6\n"
    )
    fake.chmod(0o755)
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PYTHON=str(fake))
    assert out.returncode == 1
    assert "Python 3.6 is too old" in out.stderr
    assert "3.8 or later" in out.stderr


def test_setup_creates_the_venv_and_is_safe_to_run_again(tmp_path):
    skill = skill_copy(tmp_path)
    version = (ROOT / "VERSION").read_text().strip()
    last_lines = []
    for _ in range(2):
        out = run_setup(skill, PYTHON=sys.executable)
        assert out.returncode == 0, out.stderr
        assert "\033[" not in out.stdout  # no colour when the output is not a terminal
        last_lines.append(out.stdout.strip().splitlines()[-1])
    assert last_lines[0] == last_lines[1]
    assert last_lines[0] == (
        f"x402 {version} is ready. Start Codex and ask: what x402 agents are available?"
    )
    venv_py = skill / ".venv" / "bin" / "python"
    assert subprocess.run([str(venv_py), "-c", "import requests"]).returncode == 0
