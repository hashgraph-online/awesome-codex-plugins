"""Version-pinned hosts receive runtime changes only under a new release version."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from forge_test_helpers import ROOT
from runtime_support import load_runtime

TOOL = ROOT / "tools" / "sync_release.py"


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid", *args],
                   cwd=repo, check=True, capture_output=True)


def release(repo: Path, version: str) -> None:
    (repo / "pyproject.toml").write_text(f'[project]\nname = "example"\nversion = "{version}"\n')
    for name in (".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "package.json", "gemini-extension.json"):
        (repo / name).write_text(json.dumps({"name": "example", "version": version}) + "\n")


def commit(repo: Path, path: str, text: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", f"Change {path}")


def check(repo: Path, base: str) -> tuple[int, dict]:
    result = subprocess.run([sys.executable, str(TOOL), "--plugin-root", str(repo), "--check", "--base", base],
                            capture_output=True, text=True, check=False)
    assert "Traceback" not in result.stderr
    return result.returncode, json.loads(result.stdout)


def released_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "plugin with spaces"
    for name in (".codex-plugin", ".claude-plugin"):
        (repo / name).mkdir(parents=True)
    git(repo, "init", "-q")
    release(repo, "1.0.0")
    commit(repo, "skills/example/SKILL.md", "original\n")
    git(repo, "branch", "base")
    return repo


def test_runtime_change_requires_version_bump(tmp_path):
    repo = released_repo(tmp_path)
    commit(repo, "tests/test_example.py", "def test_example():\n    pass\n")
    assert check(repo, "base") == (0, {"success": True, "changed": [], "unreleased": []})

    commit(repo, "skills/example/SKILL.md", "changed\n")
    code, report = check(repo, "base")
    assert code == 1 and report["success"] is False
    assert report["unreleased"] == ["skills/example/SKILL.md"]
    assert "1.0.0" in report["error"]

    release(repo, "1.0.1")
    git(repo, "commit", "-qam", "Release 1.0.1")
    assert check(repo, "base") == (0, {"success": True, "changed": [], "unreleased": []})

    code, report = check(repo, "missing-base")
    assert code == 1 and report["success"] is False and "missing-base" in report["error"]


def test_agent_change_requires_version_bump(tmp_path):
    repo = released_repo(tmp_path)
    commit(repo, "agents/reviewer.md", "new\n")
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["agents/reviewer.md"]


def test_non_ascii_runtime_paths_require_version_bump(tmp_path):
    repo = released_repo(tmp_path)
    commit(repo, "skills/\u00fcnicode/SKILL.md", "new\n")
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["skills/\u00fcnicode/SKILL.md"]


def test_manifest_only_changes_need_no_release(tmp_path):
    repo = released_repo(tmp_path)
    block = "# BEGIN RUNTIME MANIFEST\nRUNTIME_MANIFEST = {}\n# END RUNTIME MANIFEST\n"
    commit(repo, "scripts/zagrosi_skills.py", "import sys\n" + block)
    git(repo, "branch", "-f", "base")
    commit(repo, "scripts/zagrosi_skills.py", "import sys\n" + block.replace("{}", '{"forge/a.py": "1"}'))
    assert check(repo, "base") == (0, {"success": True, "changed": [], "unreleased": []})
    commit(repo, "scripts/zagrosi_skills.py", "import os\n" + block.replace("{}", '{"forge/a.py": "1"}'))
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["scripts/zagrosi_skills.py"]


def test_mode_changes_and_deletions_count(tmp_path):
    repo = released_repo(tmp_path)
    commit(repo, "scripts/forge/detached/test_hashes.py", "# BEGIN TEST MANIFEST\nTEST_MANIFEST = {}\n# END TEST MANIFEST\n")
    commit(repo, "scripts/forge/extra.py", "VALUE = 1\n")
    git(repo, "branch", "-f", "base")
    git(repo, "update-index", "--chmod=+x", "scripts/forge/detached/test_hashes.py")
    git(repo, "commit", "-qm", "Make sources executable")
    git(repo, "rm", "-q", "scripts/forge/extra.py")
    git(repo, "commit", "-qm", "Delete extra")
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["scripts/forge/detached/test_hashes.py", "scripts/forge/extra.py"]


def test_skill_linked_docs_require_version_bump(tmp_path):
    # Skills and agents load these docs at run time, so pinned installs need a new version for them too.
    repo = released_repo(tmp_path)
    commit(repo, "skills/example/SKILL.md",
           'Read [the guide](<../../docs/guide.md#usage> "Guide"), [below](#below) and '
           "[a site](https://example.com/../../../../docs/notes.md), which is never a repository path.\n")
    commit(repo, "docs/guide.md",
           "See [more](more%20notes.md), [the tool](../examples/run.py) and [the readme](../README.md).\n")
    commit(repo, "docs/more notes.md", "more\n")
    commit(repo, "examples/run.py", "# Only Markdown is followed: [notes](../docs/notes.md)\n")
    commit(repo, "README.md", "Only docs/ Markdown is followed: [license](LICENSE)\n")
    commit(repo, "LICENSE", "license\n")
    commit(repo, "agents/reviewer.md", "Run [the checks](../docs/checks.md).\n")
    commit(repo, "docs/checks.md", "checks\n")
    commit(repo, "docs/notes.md", "notes\n")
    git(repo, "branch", "-f", "base")
    for path in ("docs/notes.md", "LICENSE"):
        commit(repo, path, "unlinked\n")
    assert check(repo, "base") == (0, {"success": True, "changed": [], "unreleased": []})

    for path in ("docs/more notes.md", "examples/run.py", "README.md"):
        commit(repo, path, "changed\n")
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["README.md", "docs/more notes.md", "examples/run.py"]
    assert "1.0.0" in report["error"]

    # Links at the base count too: deleting a loaded doc needs a release even while its link dangles.
    git(repo, "branch", "-f", "base")
    git(repo, "rm", "-q", "docs/checks.md")
    git(repo, "commit", "-qm", "Delete checks")
    code, report = check(repo, "base")
    assert code == 1 and report["unreleased"] == ["docs/checks.md"]


@pytest.mark.skipif(os.name == "nt", reason="Windows file APIs cannot name a non-UTF-8 path")
def test_non_utf8_tracked_names_leave_the_gate_working(tmp_path):
    repo = released_repo(tmp_path)
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], input=b"x\n", cwd=repo,
                          capture_output=True, check=True).stdout.decode().strip()
    name = os.fsdecode(b"docs/caf\xe9.md")
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{name}")
    git(repo, "commit", "-qm", "Add a Latin-1 name")  # index only: some file systems refuse the name
    git(repo, "branch", "-f", "base")
    (repo / "tests").mkdir()
    (repo / "tests/test_example.py").write_text("def test_example():\n    pass\n")
    git(repo, "add", "tests/test_example.py")
    git(repo, "commit", "-qm", "Add a test")
    assert check(repo, "base") == (0, {"success": True, "changed": [], "unreleased": []})


def test_release_gate_reads_links_with_forge_grammar():
    spec = importlib.util.spec_from_file_location("sync_release", TOOL)
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    assert release.MARKDOWN_LINK.pattern == load_runtime(ROOT / "scripts/zagrosi_skills.py").context_links.LINK.pattern
