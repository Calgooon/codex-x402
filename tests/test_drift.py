"""This skill's own checks: the carried helper has not drifted, and SKILL.md
names only commands the carried helper has."""
import importlib.util
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sync_helper", ROOT / "tools" / "sync_helper.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


def copy_tree(tmp_path):
    dst = tmp_path / "skill"
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(".git", "__pycache__", ".venv"))
    return dst


def test_carried_files_equal_the_recorded_helper():
    assert sync.verify() == []


def test_a_changed_carried_byte_is_drift(tmp_path, monkeypatch):
    tree = copy_tree(tmp_path)
    monkeypatch.setattr(sync, "ROOT", tree)
    monkeypatch.setattr(sync, "MANIFEST", tree / "HELPER_SOURCE.json")
    target = tree / "lib" / "payment.py"
    target.write_bytes(target.read_bytes() + b"\n")
    assert any(p.startswith("changed: lib/payment.py") for p in sync.verify())


def test_a_file_added_to_a_carried_folder_is_drift(tmp_path, monkeypatch):
    tree = copy_tree(tmp_path)
    monkeypatch.setattr(sync, "ROOT", tree)
    monkeypatch.setattr(sync, "MANIFEST", tree / "HELPER_SOURCE.json")
    (tree / "lib" / "codex_only.py").write_text("x = 1\n")
    (tree / "lib" / "auth_request.py").unlink()
    problems = sync.verify()
    assert "not from the helper: lib/codex_only.py (carried folders hold helper files only)" in problems
    assert any(p.startswith("missing: lib/auth_request.py") for p in problems)


def test_version_follows_the_helper():
    manifest = sync.load_manifest()
    assert (ROOT / "VERSION").read_text().strip() == manifest["version"]
    skill = (ROOT / "SKILL.md").read_text()
    assert f"Version {manifest['version']}" in skill
    assert manifest["commit"][:12] in skill


def test_one_skill_file_in_the_tree():
    found = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("SKILL.md") if ".git" not in p.parts]
    assert found == ["SKILL.md"]


def helper_commands():
    text = (ROOT / "scripts" / "brc31_helpers.py").read_text()
    cmds = set(re.findall(r'cmd == "([a-z-]+)"', text))
    for group in re.findall(r"cmd in \(([^)]*)\)", text):
        cmds |= set(re.findall(r'"([a-z-]+)"', group))
    return cmds


def test_skill_names_only_helper_commands_and_all_the_payment_ones():
    skill = (ROOT / "SKILL.md").read_text()
    named = set(re.findall(r'"\$HELPER" ([a-z-]+)', skill))
    assert named, "SKILL.md names no helper command"
    assert named <= helper_commands(), named - helper_commands()
    for cmd in ("list", "discover", "auth", "pay", "retry-payment", "import-refund", "upload",
                "retry-upload", "identity", "execute-action"):
        assert cmd in named, cmd


def test_skill_frontmatter_is_codex_shaped():
    skill = (ROOT / "SKILL.md").read_text()
    head = skill.split("---", 2)[1]
    assert re.search(r"^name: x402$", head, re.M)
    assert re.search(r"^description: ", head, re.M)
