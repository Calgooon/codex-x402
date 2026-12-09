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
SH = shutil.which("sh") or "/bin/sh"


def skill_copy(tmp_path: Path) -> Path:
    dst = tmp_path / "x402"
    dst.mkdir()
    for name in ("setup", "VERSION", "requirements.txt"):
        shutil.copy2(ROOT / name, dst / name)
    shutil.copytree(ROOT / "lib", dst / "lib", ignore=shutil.ignore_patterns("__pycache__"))
    return dst


def real_python() -> str:
    """An interpreter that meets the floor (the one running the tests)."""
    assert sys.version_info >= (3, 9)
    return sys.executable


def tool_path(tmp_path: Path, *extra: Path) -> str:
    """A PATH with only the tools setup uses, so no system python leaks in."""
    tools = tmp_path / "tools"
    tools.mkdir(exist_ok=True)
    for name in ("readlink", "dirname", "cat", "uname", "rm", "tail"):
        link = tools / name
        if not link.exists():
            link.symlink_to(shutil.which(name))
    return os.pathsep.join([*(str(e) for e in extra), str(tools)])


def fake_python(path: Path, version: str) -> Path:
    path.write_text(f"#!/bin/sh\necho {version}\n")
    path.chmod(0o755)
    return path


def run_setup(skill: Path, **env: str) -> subprocess.CompletedProcess:
    full_env = {k: v for k, v in os.environ.items() if k not in ("NO_COLOR", "PYTHON")}
    full_env.update(env)
    return subprocess.run(
        [SH, str(skill / "setup")], env=full_env, capture_output=True, text=True, timeout=600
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
    out = run_setup(skill, PATH=tool_path(tmp_path), X402_PYTHON_DIRS="")
    assert out.returncode == 1
    assert "Python 3 is not installed; the skill needs Python 3.9 or later." in out.stderr
    assert "python.org/downloads" in out.stderr
    assert "sudo" not in out.stderr and "curl" not in out.stderr
    assert not (skill / ".venv").exists()


def test_only_python_38_is_refused_with_what_was_found(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    old = fake_python(bin_ / "python3", "3.8")
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PATH=tool_path(tmp_path, bin_), X402_PYTHON_DIRS="")
    assert out.returncode == 1
    assert f"Found Python 3.8 at {old}; the skill needs Python 3.9 or later." in out.stderr
    assert "is ready" not in out.stdout
    assert not (skill / ".venv").exists()


def test_explicit_old_python_is_refused_by_version(tmp_path):
    fake = fake_python(tmp_path / "python-old", "3.6")
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PYTHON=str(fake))
    assert out.returncode == 1
    assert "Python 3.6" in out.stderr and "too old" in out.stderr
    assert "3.9 or later" in out.stderr


def test_explicit_python_that_does_not_run_is_refused(tmp_path):
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PYTHON="no-such-python3")
    assert out.returncode == 1
    assert "does not run" in out.stderr


def test_floor_is_stated_once():
    text = SETUP.read_text()
    assert text.count("MIN_MINOR=") == 1
    assert "MIN_MAJOR=3 MIN_MINOR=9" in text


def test_a_versioned_python_is_found_when_python3_is_too_old(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    fake_python(bin_ / "python3", "3.8")
    (bin_ / "python3.12").symlink_to(real_python())
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PATH=tool_path(tmp_path, bin_), X402_PYTHON_DIRS="")
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip().splitlines()[-1].startswith("x402 ")
    assert "is ready" in out.stdout


def test_setup_through_a_symlink_works_in_the_skill_folder(tmp_path):
    skill = skill_copy(tmp_path)
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "x402-setup").symlink_to(skill / "setup")
    full_env = dict(os.environ, PYTHON=real_python())
    out = subprocess.run([SH, str(bin_ / "x402-setup")], env=full_env,
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr
    assert (skill / ".venv" / "bin" / "python").exists()
    assert not (bin_ / ".venv").exists()


def test_a_folder_that_is_not_the_skill_is_refused(tmp_path):
    lone = tmp_path / "lone"
    lone.mkdir()
    shutil.copy2(SETUP, lone / "setup")
    out = run_setup(lone, PYTHON=real_python())
    assert out.returncode == 1
    assert "not the skill's folder" in out.stderr
    assert not (lone / ".venv").exists()


def test_a_venv_without_pip_is_repaired(tmp_path):
    skill = skill_copy(tmp_path)
    subprocess.run([real_python(), "-m", "venv", "--without-pip", str(skill / ".venv")], check=True)
    out = run_setup(skill, PYTHON=real_python())
    assert out.returncode == 0, out.stderr
    assert "rebuilding" in out.stdout
    assert "is ready" in out.stdout


def test_offline_with_a_working_environment_exits_0(tmp_path):
    skill = skill_copy(tmp_path)
    assert run_setup(skill, PYTHON=real_python()).returncode == 0
    # pip now cannot succeed (no index, an unknown package): the working env is kept.
    with open(skill / "requirements.txt", "a") as f:
        f.write("x402-no-such-package-for-tests\n")
    out = run_setup(skill, PYTHON=real_python(), PIP_NO_INDEX="1")
    assert out.returncode == 0, out.stderr
    assert "Could not check for updates (offline?); kept the working environment." in out.stdout
    assert "is ready" in out.stdout


def test_offline_first_run_fails_and_never_says_ready(tmp_path):
    skill = skill_copy(tmp_path)
    out = run_setup(skill, PYTHON=real_python(), PIP_NO_INDEX="1")
    assert out.returncode == 1
    assert "is ready" not in out.stdout
    assert "network" in out.stderr


def test_ready_is_said_only_when_the_helper_imports(tmp_path):
    skill = skill_copy(tmp_path)
    (skill / "lib" / "refund.py").write_text("raise ImportError('this helper does not run here')\n")
    out = run_setup(skill, PYTHON=real_python())
    assert out.returncode == 1
    assert "is ready" not in out.stdout
    assert "the helper does not import" in out.stderr
    assert "this helper does not run here" in out.stderr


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
