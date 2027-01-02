"""Intent blame: provenance maps survive history rewrites and explain surviving lines."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from forge_test_helpers import ROOT, declare_test_command, seed_red
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable

BASE = "import os\n\n\ndef main():\n    return os.getcwd()\n"
PARSE = (
    "\n\ndef parse(text):\n"
    "    fields = text.split(',')\n"
    "    cleaned = [field.strip() for field in fields]\n"
    "    return [field for field in cleaned if field]\n"
)
FORMAT = (
    "\n\ndef render(values):\n"
    "    joined = ', '.join(values)\n"
    "    limit = 80\n"
    "    return joined[:limit]\n"
)
PARSE_TEST = "from src.app import parse\n\n\ndef test_parse():\n    assert parse('a, b,,c') == ['a', 'b', 'c']\n"
FORMAT_TEST = "\n\ndef test_render():\n    from src.app import render\n    assert render(['a', 'b']) == 'a, b'\n"
RECORDS = {
    "section-01-parse": ("REQ-001", "DEC-001"),
    "section-02-render": ("REQ-002", "DEC-002"),
}


@pytest.fixture(autouse=True)
def isolated_git(monkeypatch):
    """Keep the developer's Git configuration, hooks and signing out of fixture histories."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.name", "Human"), ("user.email", "human@example.com"),
                       ("commit.gpgsign", "false"), ("core.autocrlf", "false")):
        git(repo, "config", key, value)


def commit(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def write(path: Path, text: str, *, append: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((path.read_text() if append else "") + text)


def line_of(path: Path, text: str) -> int:
    return path.read_text().split("\n").index(text) + 1


def make_planning(planning: Path) -> Path:
    write(planning / "spec.md", "# Spec\n\nREQ-001: Parse comma-separated fields.\nREQ-002: Render fields within 80 characters.\n")
    write(planning / "decisions.md",
          "# Decisions\n\n| ID | REQ | Decision | Reversibility | Decided by | Reason |\n|---|---|---|---|---|---|\n"
          "| DEC-001 | REQ-001 | Drop empty fields | reversible | default | Matches the CSV reader. |\n"
          "| DEC-002 | REQ-002 | Cut at 80 characters | costly | user | Q1 answer: \"80 columns\". |\n")
    write(planning / "sections/index.md",
          "<!-- PROJECT_CONFIG\nruntime: python\ntest_command: python -m pytest\nEND_PROJECT_CONFIG -->\n"
          "<!-- SECTION_MANIFEST\nsection-01-parse\nsection-02-render\nEND_MANIFEST -->\n"
          "Dependencies: section-02-render follows section-01-parse.\n")
    for name, (req, decision) in RECORDS.items():
        write(planning / f"sections/{name}.md",
              f"# {name}\n\nGoal: {req}, following {decision}.\n\n## Owned files\n- src/app.py\n- tests/test_app.py\n")
    return planning


def save_records(planning: Path, commits: dict[str, str | None]) -> None:
    records = {}
    for name, sha in commits.items():
        receipt = {"version": 1, "source": "captured", "outcome": "passed", "exit_code": 0,
                   "command": ["python", "-m", "pytest", "tests/test_app.py"], "completed_at": "2026-12-01T10:00:00+00:00"}
        records[name] = {"commit": sha, "files_changed": ["src/app.py"], "test_files": ["tests/test_app.py"],
                         "review_status": "pass", "review_artifacts": [], "verification_result": receipt}
    write(planning / "implementation/zagrosi_implement_state.json", json.dumps({"completed_sections": records}))
    events = [{"section": name, "stage": "red", "command": "python -m pytest tests/test_app.py",
               "result": f"{name} failed before the change", "timestamp": "2026-12-01T09:00:00+00:00"}
              for name in commits]
    events.append({"section": "section-02-render", "stage": "review", "timestamp": "2026-12-01T11:00:00+00:00",
                   "notes": "Whole-change rulings: test-model: No findings."})
    write(planning / "implementation/nicodeen-progress.json", json.dumps({"events": events}))


@pytest.fixture
def history(tmp_path):
    """A human base on main, then one commit per section on a feature branch."""
    repo, planning = tmp_path / "repo", make_planning(tmp_path / "plan")
    init_repo(repo)
    write(repo / "src/app.py", BASE)
    base = commit(repo, "Human base")
    git(repo, "checkout", "-q", "-b", "feature")
    write(repo / "src/app.py", PARSE, append=True)
    write(repo / "tests/test_app.py", PARSE_TEST)
    parse = commit(repo, "section-01-parse")
    write(repo / "src/app.py", FORMAT, append=True)
    write(repo / "tests/test_app.py", FORMAT_TEST, append=True)
    render = commit(repo, "section-02-render")
    save_records(planning, {"section-01-parse": parse, "section-02-render": render})
    return repo, planning, base


def hunks(document: dict, section: str, path: str) -> list[dict]:
    return [hunk for hunk in document["sections"][section]["hunks"] if hunk["file"] == path]


def record(forge, planning: Path, repo: Path, base: str | None) -> dict:
    summary = forge.provenance.record_map(planning, repo, base=base)
    assert summary["success"], summary
    return json.loads((planning / "implementation/provenance.json").read_text())


def spy_git(forge, monkeypatch, calls: list) -> None:
    """Record every git argument list the provenance module runs, with its output."""
    real = forge.provenance.git

    def spy(root, *args, **kwargs):
        output = real(root, *args, **kwargs)
        calls.append((args, output))
        return output

    monkeypatch.setattr(forge.provenance, "git", spy)


def own(planning: Path, path: str) -> None:
    """Give section-02-render one more owned file."""
    write(planning / "sections/section-02-render.md", f"- {path}\n", append=True)


def owned_sections(planning: Path, owned: dict[str, str]) -> None:
    """Give each section one owned file instead of the shared fixture files."""
    for name, file in owned.items():
        requirement, decision = RECORDS[name]
        write(planning / f"sections/{name}.md",
              f"# {name}\n\nGoal: {requirement}, following {decision}.\n\n## Owned files\n- {file}\n")


def test_record_map_attributes_hunks_by_commit_and_ownership(forge, history):
    repo, planning, base = history
    write(repo / "src/app.py", "\n\ndef extra():\n    return 'uncommitted shared work'\n", append=True)
    own(planning, "src/notes.py")
    write(repo / "src/notes.py", "NOTE = 'owned only by render'\n")

    summary = forge.provenance.record_map(planning, repo, base=base)
    document = json.loads((planning / "implementation/provenance.json").read_text())

    assert summary["success"] and summary["digest"] == document["digest"]
    assert document["base"] == base and document["head"] == git(repo, "rev-parse", "HEAD")
    parse = hunks(document, "section-01-parse", "src/app.py")
    render = hunks(document, "section-02-render", "src/app.py")
    first = line_of(repo / "src/app.py", "def parse(text):")
    assert [hunk["attribution"] for hunk in parse] == ["commit", "shared-ownership"]
    assert parse[0]["lines"][0] <= first <= parse[0]["lines"][1]
    assert parse[0]["commit"] == document["sections"]["section-01-parse"]["commit"]
    assert len(parse[0]["line_digests"]) == 4 and parse[0]["test"] is False
    assert render[0]["attribution"] == "commit" and render[1] == parse[1]
    assert all(hunk["lines"][0] > BASE.count("\n") for hunk in parse + render)
    assert hunks(document, "section-02-render", "src/notes.py")[0]["attribution"] == "ownership"
    assert not hunks(document, "section-01-parse", "src/notes.py")
    assert hunks(document, "section-01-parse", "tests/test_app.py")[0]["test"] is True
    assert document["sections"]["section-01-parse"]["requirements"] == ["REQ-001"]
    assert document["sections"]["section-02-render"]["decisions"] == ["DEC-002"]
    assert document["requirements"]["REQ-002"] == "Render fields within 80 characters."
    assert document["decisions"]["DEC-002"]["requirements"] == ["REQ-002"]
    assert document["decisions"]["DEC-002"]["decided_by"] == "user"
    assert "def parse" not in json.dumps(document) and str(repo) not in json.dumps(document)


def test_map_digest_is_stable_and_detects_edits(forge, history):
    repo, planning, base = history
    first = forge.provenance.record_map(planning, repo, base=base)
    path = planning / "implementation/provenance.json"
    document = json.loads(path.read_text())
    second = forge.provenance.record_map(planning, repo, base=base)

    assert first["digest"] == second["digest"] == forge.provenance.document_digest(document)
    assert forge.provenance.read_map(path)[1] == "consistent"
    document["sections"]["section-01-parse"]["hunks"][0]["lines"] = [1, 1]
    path.write_text(json.dumps(document))
    assert forge.provenance.document_digest(document) != first["digest"]
    assert forge.provenance.read_map(path)[1] == "modified"


def finished_plan(tmp_path):
    """One compact section, planned inside its target, with an uncommitted edit ready to capture."""
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    repo = tmp_path / "repo"
    init_repo(repo)
    planning = make_plan(repo / "plan")
    declare_test_command(planning, sys.executable, "check.py")
    write(repo / "src/labels.py", "def normalize(value):\n    return value\n")
    write(repo / "check.py", "import runpy\nnormalize = runpy.run_path('src/labels.py')['normalize']\n"
                             "assert normalize(' Ada ') == 'Ada'\n")
    commit(repo, "Human base")
    write(repo / "src/labels.py", "def normalize(value):\n    trimmed = value.strip()\n    return trimmed\n")
    return forge, planning, repo


def run(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def record_section(forge, capsys, planning: Path, repo: Path) -> None:
    """Capture integration, then record the plan's one section as Finish expects."""
    seed_red(planning, SECTION, [sys.executable, "check.py"])
    code, verified = run(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir", str(repo),
                         "--section", SECTION, "--integration", "--", sys.executable, "check.py")
    assert code == 0, verified
    code, recorded = run(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                         "--target-dir", str(repo), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                         "--verification-receipt", verified["receipt_path"], "--file", "src/labels.py")
    assert code == 0, recorded


def test_finish_postflight_records_map_and_keeps_receipts_current(tmp_path, capsys):
    forge, planning, repo = finished_plan(tmp_path)
    record_section(forge, capsys, planning, repo)

    code, result = run(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                       "--target-dir", str(repo), "--strict")

    assert code == 0, result
    assert result["provenance"]["success"] is True, result["provenance"]
    document = json.loads((planning / "implementation/provenance.json").read_text())
    [hunk] = document["sections"][SECTION]["hunks"]
    assert (hunk["file"], hunk["lines"], hunk["attribution"]) == ("src/labels.py", [2, 3], "ownership")
    assert forge.verification.integration_report(planning, repo)["success"]
    code, again = run(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                      "--target-dir", str(repo), "--strict")
    assert code == 0 and again["provenance"]["digest"] == result["provenance"]["digest"]


def test_finish_postflight_reports_map_errors_without_failing(tmp_path, capsys, monkeypatch):
    forge, planning, repo = finished_plan(tmp_path)
    record_section(forge, capsys, planning, repo)

    def unavailable(*args, **kwargs):
        raise ValueError("This needs a Git repository.")

    monkeypatch.setattr(forge.provenance, "record_map", unavailable)
    code, result = run(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                       "--target-dir", str(repo), "--strict")

    assert code == 0 and result["success"] is True, result
    assert result["provenance"] == {"success": False, "error": "This needs a Git repository."}
    assert not (planning / "implementation/provenance.json").exists()


def test_record_map_ignores_a_saved_base_that_already_holds_section_work(forge, history):
    repo, planning, base = history
    write(planning / "implementation/zagrosi_implement_config.json",
          json.dumps({"base_commit": git(repo, "rev-parse", "HEAD")}))

    document = record(forge, planning, repo, None)

    assert document["base"] == base
    assert [hunk["attribution"] for hunk in hunks(document, "section-01-parse", "src/app.py")] == ["commit"]


def test_record_map_ignores_symbolic_commits_and_stale_records(forge, history):
    repo, planning, base = history
    render = git(repo, "rev-parse", "HEAD")
    save_records(planning, {"section-01-parse": "HEAD", "section-02-render": render, "section-99-gone": render})

    document = record(forge, planning, repo, base)

    assert "section-99-gone" not in document["sections"]
    assert document["sections"]["section-01-parse"]["commit"] is None
    assert [hunk["attribution"] for hunk in hunks(document, "section-01-parse", "src/app.py")] == ["shared-ownership"]
    assert [hunk["attribution"] for hunk in hunks(document, "section-02-render", "src/app.py")] == [
        "shared-ownership", "commit"]


def test_record_map_splits_a_commit_two_sections_share(forge, history):
    repo, planning, base = history
    own(planning, "src/render_only.py")
    write(repo / "src/render_only.py", "WIDTH = 80\nPADDING = ' '\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--amend", "--no-edit")
    shared = git(repo, "rev-parse", "HEAD")
    save_records(planning, {"section-01-parse": shared, "section-02-render": shared})

    document = record(forge, planning, repo, base)

    assert [hunk["attribution"] for hunk in hunks(document, "section-02-render", "src/render_only.py")] == ["commit"]
    assert not hunks(document, "section-01-parse", "src/render_only.py")
    assert hunks(document, "section-01-parse", "src/app.py")[-1]["attribution"] == "shared-commit"
    assert hunks(document, "section-01-parse", "src/app.py")[-1] == hunks(document, "section-02-render", "src/app.py")[-1]


@pytest.mark.parametrize("upstream", ["refs/heads/main", "refs/remotes/origin/main", "refs/remotes/upstream/main"])
def test_record_map_skips_base_and_merged_upstream_lines(forge, history, upstream):
    repo, planning, base = history
    render = git(repo, "rev-parse", "HEAD")
    write(planning / "implementation/zagrosi_implement_config.json", json.dumps({"base_commit": base}))
    git(repo, "checkout", "-q", "main")
    write(repo / "src/app.py", BASE.replace("import os\n", "import os\nimport sys\n"))
    commit(repo, "Teammate import")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-edit", "main")
    if upstream != "refs/heads/main":
        # A clone without origin/HEAD whose local main is stale still knows the remote's main.
        git(repo, "update-ref", upstream, "main")
        git(repo, "branch", "-f", "main", base)
    save_records(planning, {"section-01-parse": base, "section-02-render": render})

    document = record(forge, planning, repo, None)

    teammate = line_of(repo / "src/app.py", "import sys")
    starts = [hunk["lines"][0] for entry in document["sections"].values() for hunk in entry["hunks"]
              if hunk["file"] == "src/app.py"]
    assert document["base"] == base and starts
    assert all(start > teammate + BASE.count("\n") - 1 for start in starts), starts


def test_record_map_starts_from_the_base_the_integrity_scan_saved(forge, history):
    repo, planning, base = history
    write(planning / "implementation/zagrosi_implement_config.json", json.dumps({"base_commit": base}))
    git(repo, "checkout", "-q", "-b", "develop", base)
    write(repo / "src/app.py", BASE.replace("import os\n", "import os\nimport sys\n"))
    develop = commit(repo, "Teammate import on develop")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-edit", "develop")
    write(planning / "implementation/code_review/integrity.json",
          json.dumps({"version": 1, "base": develop, "justifications": {}}))

    document = record(forge, planning, repo, None)

    teammate = line_of(repo / "src/app.py", "import sys")
    assert document["base"] == develop
    assert not [hunk for entry in document["sections"].values() for hunk in entry["hunks"]
                if hunk["file"] == "src/app.py" and hunk["lines"][0] <= teammate <= hunk["lines"][1]]


def test_record_map_falls_back_to_the_default_branch_and_records_root_bases(forge, history, capsys):
    repo, planning, base = history
    save_records(planning, {"section-01-parse": None, "section-02-render": None})

    found = record(forge, planning, repo, None)
    code, root = run(forge, capsys, "provenance-record", "--planning-dir", str(planning), "--target-dir", str(repo),
                     "--base", "root")

    assert found["base"] == base
    assert code == 0 and root["base"] is None


def test_finish_keeps_the_map_after_history_is_rewritten(forge, history):
    repo, planning, base = history
    first = forge.provenance.finish(planning, repo)
    path = planning / "implementation/provenance.json"
    recorded = path.read_bytes()
    git(repo, "reset", "-q", "--soft", base)
    commit(repo, "Squashed sections")

    second = forge.provenance.finish(planning, repo)

    assert first["success"] and all(first["hunks"].values()), first
    assert second["success"] and second["kept"] is True and second["digest"] == first["digest"], second
    assert path.read_bytes() == recorded


def test_record_map_skips_files_blame_cannot_annotate(forge, history, monkeypatch):
    repo, planning, base = history
    real = forge.provenance.git

    def slow(root, *args, **kwargs):
        if "blame" in args and args[-1] == "src/app.py":
            raise ValueError("Git is unavailable: Command 'git blame' timed out after 120 seconds")
        return real(root, *args, **kwargs)

    monkeypatch.setattr(forge.provenance, "git", slow)
    summary = forge.provenance.record_map(planning, repo, base=base)
    document = json.loads((planning / "implementation/provenance.json").read_text())

    assert summary["skipped"] == document["skipped"] == ["src/app.py"]
    assert "src/app.py: Git is unavailable" in summary["warning"]
    assert hunks(document, "section-01-parse", "tests/test_app.py")
    assert not hunks(document, "section-01-parse", "src/app.py")
    monkeypatch.setattr(forge.provenance, "BLAME_BUDGET_SECONDS", 0)
    spent = forge.provenance.record_map(planning, repo, base=base)
    assert spent["skipped"] == ["src/app.py", "tests/test_app.py"] and "seconds" in spent["warning"]


def test_record_map_ignores_blame_ignore_lists_and_reports_blame_errors(forge, history, monkeypatch, tmp_path):
    repo, planning, base = history
    path = repo / "src/app.py"
    write(path, path.read_text().replace("    limit = 80", "    limit = 72"))
    tweak = commit(repo, "section-02-render tweak")
    save_records(planning, {"section-01-parse": git(repo, "rev-parse", "HEAD~2"), "section-02-render": tweak})
    write(repo / ".git-blame-ignore-revs", tweak + "\n")
    git(repo, "config", "blame.ignoreRevsFile", ".git-blame-ignore-revs")

    document = record(forge, planning, repo, base)

    limit = line_of(path, "    limit = 72")
    [hunk] = [hunk for hunk in hunks(document, "section-02-render", "src/app.py")
              if hunk["lines"][0] <= limit <= hunk["lines"][1]]
    assert (hunk["attribution"], hunk["commit"]) == ("commit", tweak)
    git(repo, "config", "--unset", "blame.ignoreRevsFile")
    settings = tmp_path / "gitconfig"
    settings.write_text("[blame]\n\tignoreRevsFile = missing-revs\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    summary = forge.provenance.record_map(planning, repo, base=base)
    assert summary["skipped"] == ["src/app.py", "tests/test_app.py"]
    assert "could not open object name list" in summary["warning"]


def test_record_map_blames_only_files_sections_own_or_commit(forge, history, monkeypatch):
    repo, planning, base = history
    for index in range(20):
        write(repo / f"vendor/module_{index}.py", f"VALUE = {index}\n")
    own(planning, "src/notes.py")
    write(repo / "src/notes.py", "NOTE = 'owned and new'\n")
    calls: list = []
    spy_git(forge, monkeypatch, calls)
    monkeypatch.setattr(forge.provenance, "PATHSPEC_BATCH", 1)

    document = record(forge, planning, repo, base)

    listings = [args for args, _ in calls if "--others" in args]
    assert listings and all(len(args) - args.index("--") - 1 <= 1 for args in listings)
    blames = [args for args, _ in calls if "blame" in args]
    assert sorted(args[-1] for args in blames) == ["src/app.py", "tests/test_app.py"]
    assert all(f"^{base}" in args and "--ignore-revs-file=" in args for args in blames)
    assert not any("vendor/" in (output or "") for _, output in calls)
    assert [hunk["attribution"] for hunk in hunks(document, "section-02-render", "src/notes.py")] == ["ownership"]


def test_record_map_survives_link_loops_and_a_planning_root(forge, tmp_path):
    repo = tmp_path / "repo"
    init_repo(repo)
    write(repo / "src/app.py", BASE)
    base = commit(repo, "Human base")
    make_planning(repo)
    write(repo / "risk-register.md", "R-1: Parsing drops quoted commas.\n")
    write(repo / ".nicodeen/packets/section-01-parse.md", "Context packet for the parse section.\n")
    write(repo / "sections/section-00-retired.md", "# section-00-retired\n\nNo longer in the manifest.\n")
    write(repo / "src/app.py", PARSE, append=True)
    parse = commit(repo, "section-01-parse with its plan")
    save_records(repo, {"section-01-parse": parse})
    state = repo / "implementation/zagrosi_implement_state.json"
    records = json.loads(state.read_text())
    records["completed_sections"]["section-01-parse"]["files_changed"].append("loop/app.py")
    records["completed_sections"]["section-01-parse"]["test_files"] = 7
    state.write_text(json.dumps(records))
    try:
        (repo / "loop").symlink_to("loop")
    except OSError:
        pass  # Without link support the path is ordinary and still unowned.

    document = record(forge, repo, repo, base)

    assert {hunk["file"] for entry in document["sections"].values() for hunk in entry["hunks"]} == {"src/app.py"}
    (tmp_path / "plain").mkdir()
    with pytest.raises(ValueError, match="not a git repository"):
        forge.provenance.record_map(repo, tmp_path / "plain")


def test_record_map_leaves_a_file_to_its_owner_when_another_section_commits_it(forge, tmp_path):
    repo, planning = tmp_path / "repo", make_planning(tmp_path / "plan")
    init_repo(repo)
    write(repo / "README.md", "Human base\n")
    base = commit(repo, "Human base")
    owned_sections(planning, {"section-01-parse": "src/parse.py", "section-02-render": "src/render.py"})
    write(repo / "src/parse.py", PARSE.lstrip("\n"))
    write(repo / "src/render.py", FORMAT.lstrip("\n"))
    both = commit(repo, "Both sections in one commit")
    save_records(planning, {"section-01-parse": None, "section-02-render": both})

    document = record(forge, planning, repo, base)

    assert [hunk["attribution"] for hunk in hunks(document, "section-01-parse", "src/parse.py")] == ["ownership"]
    assert not hunks(document, "section-02-render", "src/parse.py")
    assert [hunk["attribution"] for hunk in hunks(document, "section-02-render", "src/render.py")] == ["commit"]


def test_record_map_keeps_own_work_a_default_branch_already_holds(forge, history):
    repo, planning, base = history
    parse = git(repo, "rev-parse", "HEAD~1")
    write(planning / "implementation/zagrosi_implement_config.json", json.dumps({"base_commit": base}))
    write(repo / "src/app.py", "\n\ndef pushed():\n    return 'pushed before the last section'\n", append=True)
    git(repo, "branch", "-f", "main", commit(repo, "Unrecorded fix pushed to main"))
    write(repo / "tests/test_app.py", "\n\ndef test_pushed():\n    assert True\n", append=True)
    save_records(planning, {"section-01-parse": parse, "section-02-render": commit(repo, "section-02-render follow-up")})

    document = record(forge, planning, repo, None)

    pushed = line_of(repo / "src/app.py", "def pushed():")
    assert any(hunk["lines"][0] <= pushed <= hunk["lines"][1] and hunk["attribution"] == "shared-ownership"
               for hunk in hunks(document, "section-01-parse", "src/app.py")), document["sections"]


def test_record_map_leaves_rebased_upstream_work_to_its_authors(forge, history):
    repo, planning, base = history
    parse = git(repo, "rev-parse", "HEAD~1")
    write(planning / "implementation/zagrosi_implement_config.json", json.dumps({"base_commit": base}))
    git(repo, "checkout", "-q", "main")
    write(repo / "src/app.py", BASE.replace("import os\n", "import os\nimport sys\n"))
    commit(repo, "Teammate import")
    git(repo, "checkout", "-q", "feature")
    git(repo, "rebase", "-q", "main")
    write(repo / "src/app.py", "\n\ndef later():\n    return 'recorded after the rebase'\n", append=True)
    save_records(planning, {"section-01-parse": parse, "section-02-render": commit(repo, "section-02-render later")})

    summary = forge.provenance.record_map(planning, repo)
    document = json.loads((planning / "implementation/provenance.json").read_text())

    teammate = line_of(repo / "src/app.py", "import sys")
    assert not any(hunk["lines"][0] <= teammate <= hunk["lines"][1] for entry in document["sections"].values()
                   for hunk in entry["hunks"] if hunk["file"] == "src/app.py"), document["sections"]
    assert "1 commit(s) on this branch" in summary["warning"], summary


def test_record_map_counts_files_a_recorded_merge_changed(forge, history):
    repo, planning, base = history
    parse = git(repo, "rev-parse", "HEAD~1")
    git(repo, "checkout", "-q", "main")
    write(repo / "README.md", "Teammate notes\n")
    commit(repo, "Teammate readme")
    git(repo, "checkout", "-q", "feature")
    git(repo, "merge", "-q", "--no-commit", "main")
    write(repo / "src/glue.py", "GLUE = 'written while merging'\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-edit")
    save_records(planning, {"section-01-parse": parse, "section-02-render": git(repo, "rev-parse", "HEAD")})

    document = record(forge, planning, repo, base)

    assert [hunk["attribution"] for hunk in hunks(document, "section-02-render", "src/glue.py")] == ["commit"]
    assert not any(hunk["file"] == "README.md" for entry in document["sections"].values() for hunk in entry["hunks"])


def test_finish_records_again_when_section_records_change(forge, history):
    repo, planning, _ = history
    first = forge.provenance.finish(planning, repo)
    write(repo / "src/app.py", "\n\ndef fixed():\n    return 'finish review fix'\n", append=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--amend", "--no-edit")
    amended = git(repo, "rev-parse", "HEAD")
    save_records(planning, {"section-01-parse": git(repo, "rev-parse", "HEAD~1"), "section-02-render": amended})

    second = forge.provenance.finish(planning, repo)

    document = json.loads((planning / "implementation/provenance.json").read_text())
    assert first["success"] and second["success"] and "kept" not in second, second
    assert document["sections"]["section-02-render"]["commit"] == amended


def test_finish_records_again_when_only_unrecorded_commits_change(forge, history):
    repo, planning, _ = history
    write(repo / "src/app.py", "\n\ndef fix():\n    return 1\n", append=True)
    commit(repo, "Unrecorded Finish fix")
    first = forge.provenance.finish(planning, repo)
    write(repo / "src/app.py", (repo / "src/app.py").read_text().replace("return 1", "return 2"))
    git(repo, "commit", "-q", "-a", "--amend", "--no-edit")

    second = forge.provenance.finish(planning, repo)

    assert first["success"] and second["success"] and "kept" not in second, second
    assert second["digest"] != first["digest"]


def test_finish_keeps_the_map_when_abbreviated_commits_are_pruned(forge, history):
    repo, planning, base = history
    save_records(planning, {"section-01-parse": git(repo, "rev-parse", "--short=10", "HEAD~1"),
                            "section-02-render": git(repo, "rev-parse", "--short=10", "HEAD")})
    first = forge.provenance.finish(planning, repo)
    git(repo, "reset", "-q", "--soft", base)
    commit(repo, "Squashed sections")
    git(repo, "reflog", "expire", "--expire=now", "--all")
    git(repo, "gc", "-q", "--prune=now")

    second = forge.provenance.finish(planning, repo)

    assert second.get("kept") is True and second["digest"] == first["digest"], second


def test_finish_reports_unexpected_map_failures(forge, history, monkeypatch):
    repo, planning, _ = history

    def broken(*args, **kwargs):
        raise TypeError("'int' object is not iterable")

    monkeypatch.setattr(forge.provenance, "record_map", broken)

    assert forge.provenance.finish(planning, repo) == {"success": False, "error": "TypeError: 'int' object is not iterable"}


def test_record_map_maps_code_beside_its_planning_directory(forge, tmp_path):
    repo = tmp_path / "repo"
    init_repo(repo)
    app = repo / "app"
    write(app / "src/app.py", BASE)
    base = commit(repo, "Human base")
    make_planning(app)
    write(app / "src/app.py", PARSE, append=True)
    parse = commit(repo, "section-01-parse beside its plan")
    save_records(app, {"section-01-parse": parse})

    document = record(forge, app, app, base)

    assert {hunk["file"] for entry in document["sections"].values() for hunk in entry["hunks"]} == {"app/src/app.py"}


def test_record_map_maps_an_unborn_repository(forge, tmp_path):
    repo, planning = tmp_path / "repo", make_planning(tmp_path / "plan")
    init_repo(repo)
    write(repo / "src/app.py", BASE + PARSE)
    save_records(planning, {"section-01-parse": None})
    write(planning / "implementation/zagrosi_implement_config.json", json.dumps({"base_commit": "root"}))

    document = record(forge, planning, repo, None)

    assert document["base"] is None and document["head"] is None
    [hunk] = hunks(document, "section-01-parse", "src/app.py")
    assert (hunk["lines"], hunk["attribution"]) == ([1, (BASE + PARSE).count("\n")], "ownership")


def why(forge, capsys, repo, target, *planning):
    arguments = ["why", target, "--target-dir", str(repo)]
    for directory in planning:
        arguments += ["--planning-dir", str(directory)]
    code, payload = run(forge, capsys, *arguments)
    assert code == 0, payload
    return payload


def at(repo, path, text):
    return f"{path}:{line_of(repo / path, text)}"


def labels(payload):
    return [(answer["section"], answer["match"], answer["confidence"]) for answer in payload["answers"]]


def test_why_resolves_through_squash_merge(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--squash", "feature")
    squash = commit(repo, "Squash feature")

    payload = why(forge, capsys, repo, at(repo, "src/app.py", "    fields = text.split(',')"), planning)

    assert payload["provenance"] == "forge" and payload["blame"]["commit"] == squash
    assert labels(payload) == [("section-01-parse", "exact", "high")]
    [answer] = payload["answers"]
    assert answer["recorded"]["commit_status"] == "not-in-history"
    assert answer["requirements"] == [{"id": "REQ-001", "status": "current", "summary": "Parse comma-separated fields."}]
    assert [(item["id"], item["decision"], item["decided_by"]) for item in answer["decisions"]] == [
        ("DEC-001", "Drop empty fields", "default")]
    evidence = answer["evidence"]
    assert evidence["red"] == [{"timestamp": "2026-12-01T09:00:00+00:00", "command": "python -m pytest tests/test_app.py",
                                "result": "section-01-parse failed before the change"}]
    assert evidence["receipt"]["outcome"] == "passed" and evidence["receipt_matches_map"] is True
    assert evidence["review_status"] == "pass"
    assert evidence["rulings"] == ["Whole-change rulings: test-model: No findings."]
    assert [(test["file"], test["status"]) for test in answer["tests"]] == [("tests/test_app.py", "present")]


@BOUND_BY_PERMISSIONS
def test_why_answers_beside_receipts_it_cannot_look_up(forge, history, capsys):
    repo, planning, base = history
    record(forge, planning, repo, base)
    receipt = planning / "implementation/verification/section-01-parse.json"
    receipt.parent.mkdir(exist_ok=True)
    with unreadable(receipt.parent):
        payload = why(forge, capsys, repo, "REQ-001", planning)
    [answer] = payload["sections"]
    assert answer["evidence"]["receipt"]["outcome"] == "passed" and "path" not in answer["evidence"]["receipt"], answer
    assert payload["warnings"] == [f"Cannot read {receipt}: [Errno 13] Permission denied: '{receipt}'"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("hidden", ["its map", "moved lines", "moved lines Git tracks"])
def test_why_names_a_folder_it_did_not_search(forge, history, capsys, tmp_path, hidden):
    """Git lists nothing there, so the map or the lines it follows may be in it. The answer still comes, once told."""
    repo, planning, base = history
    if hidden == "its map":
        planning = Path(shutil.copytree(planning, repo / "plan"))
        record(forge, planning, repo, base)
        closed, asked = planning, ()
    else:
        record(forge, planning, repo, base)
        app = repo / "src/app.py"
        write(repo / "moved/parse.py", PARSE.lstrip())
        write(app, app.read_text().replace(PARSE, ""))
        closed, asked = repo / "moved", (planning,)
    advice = (f"Make it readable, or have Git ignore the whole folder, such as with the line /{closed.name}/ in "
              f"{closed.resolve().parent / '.git/info/exclude'}.")
    if hidden == "moved lines Git tracks":  # In a folder it ignores: its diff passes over the file without a word.
        write(repo / ".gitignore", "/moved/\n")
        git(repo, "add", "-f", "moved/parse.py")
        commit(repo, "Move")
        advice = "Make it readable."
    with unreadable(closed):
        payload = why(forge, capsys, repo, "REQ-001", *asked)
    assert [warning for warning in payload.get("warnings", []) if str(closed.resolve()) in warning] == [
        f"Not searched: [Errno 13] Permission denied: '{closed.resolve()}'. {advice}"], payload


@BOUND_BY_PERMISSIONS
def test_provenance_record_stops_at_an_owned_folder_git_cannot_open(forge, history, capsys):
    """The map would leave out the lines of a new file there, and `why` find no section for them. A new file no section
    owns stops nothing: its lines are nobody's."""
    repo, planning, base = history
    own(planning, "notes/render.py")
    write(repo / "notes/render.py", "NOTE = 'owned only by render'\n")
    (repo / "pgdata").mkdir()
    command = ("provenance-record", "--planning-dir", str(planning), "--target-dir", str(repo), "--base", base)
    with unreadable(repo / "notes"):
        code, payload = run(forge, capsys, *command)
    assert code == 1 and f"Permission denied: '{repo.resolve() / 'notes'}'" in payload["error"], payload
    assert not (planning / "implementation/provenance.json").exists()
    with unreadable(repo / "pgdata"):
        assert run(forge, capsys, *command)[0] == 0


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("owned, ignored", [(False, True), (True, True), (True, False)])
def test_provenance_record_skips_a_committed_file_git_cannot_look_up_aloud(forge, history, capsys, owned, ignored):
    """Git's diff passes over a file added since the base, whether a section owns it or only committed it."""
    repo, planning, base = history
    write(repo / "vault/render.py", "NOTE = 'committed by render'\n")
    write(repo / ".gitignore", "/vault/\n" if ignored else "")
    git(repo, "add", "-f", "vault/render.py")
    late = commit(repo, "section-02-render")
    if owned:
        own(planning, "vault/render.py")
    else:
        save_records(planning, {"section-02-render": late})
    with unreadable(repo / "vault"):
        code, payload = run(forge, capsys, "provenance-record", "--planning-dir", str(planning), "--target-dir", str(repo),
                            "--base", base)
    assert code == 0 and payload["skipped"] == ["vault/render.py"], payload
    assert f"vault/render.py: [Errno 13] Permission denied: '{repo.resolve() / 'vault/render.py'}'" in payload["warning"]


@BOUND_BY_PERMISSIONS
def test_why_warns_beside_a_plan_whose_sections_it_cannot_read(forge, history, capsys):
    """Every Python version reads it alike: the answer cannot tell whether the plan is current."""
    repo, planning, base = history
    record(forge, planning, repo, base)
    with unreadable(planning / "sections"):
        payload = why(forge, capsys, repo, "REQ-001", planning)
    assert payload["requirement"]["status"] == "unknown", payload
    index = planning / "sections/index.md"
    assert payload["warnings"] == [f"Cannot read every record in {planning}: [Errno 13] Permission denied: '{index}'"]


def test_why_resolves_through_rebase(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    git(repo, "checkout", "-q", "main")
    write(repo / "src/app.py", '"""Application entry points."""\n' + BASE)
    commit(repo, "Human docstring")
    git(repo, "checkout", "-q", "feature")
    git(repo, "rebase", "-q", "main")

    payload = why(forge, capsys, repo, at(repo, "src/app.py", "    joined = ', '.join(values)"), planning)

    assert labels(payload) == [("section-02-render", "exact", "high")]
    [answer] = payload["answers"]
    assert payload["blame"]["commit"] == git(repo, "rev-parse", "HEAD")
    assert answer["recorded"]["commit_status"] == "not-in-history"
    assert answer["current"] == {"file": "src/app.py", "lines": [line_of(repo / "src/app.py", "def render(values):"),
                                                                 line_of(repo / "src/app.py", "    return joined[:limit]")]}


def test_why_reports_moved_block(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + FORMAT)
    write(repo / "src/parsing.py", PARSE.lstrip("\n"))
    commit(repo, "Move parsing")

    payload = why(forge, capsys, repo, at(repo, "src/parsing.py", "    cleaned = [field.strip() for field in fields]"),
                  planning)
    requirement = why(forge, capsys, repo, "REQ-001", planning)

    assert labels(payload) == [("section-01-parse", "moved", "medium")]
    assert payload["answers"][0]["recorded"]["file"] == "src/app.py"
    assert payload["answers"][0]["current"] == {"file": "src/parsing.py", "lines": [1, 4]}
    [section] = requirement["sections"]
    assert [(item["status"], [span["file"] for span in item["current"]]) for item in section["lines"]] == [
        ("moved", ["src/parsing.py"])]


def test_why_reports_edited_line(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    path = repo / "src/app.py"
    write(path, path.read_text().replace("limit = 80", "limit = 100")
          .replace("def parse(text):", "def parse(text, separator=','):"))
    commit(repo, "Widen the limit")

    edited = why(forge, capsys, repo, at(repo, "src/app.py", "    limit = 100"), planning)
    signature = why(forge, capsys, repo, at(repo, "src/app.py", "def parse(text, separator=','):"), planning)
    kept = why(forge, capsys, repo, at(repo, "src/app.py", "    return joined[:limit]"), planning)
    requirement = why(forge, capsys, repo, "REQ-002", planning)

    assert labels(edited) == [("section-02-render", "edited", "medium")]
    assert labels(signature) == [("section-01-parse", "edited", "medium")]
    assert labels(kept) == [("section-02-render", "exact", "high")]
    assert requirement["sections"][0]["lines"][0]["status"] == "edited"


def test_why_requirement_reports_deleted_requirement_lines(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    current = why(forge, capsys, repo, "REQ-002", planning)
    write(planning / "spec.md", "# Spec\n\nREQ-001: Parse comma-separated fields.\n")

    deleted = why(forge, capsys, repo, "REQ-002", planning)
    line = why(forge, capsys, repo, at(repo, "src/app.py", "    limit = 80"), planning)
    unknown = why(forge, capsys, repo, "REQ-404", planning)

    assert current["requirement"] == {"id": "REQ-002", "status": "current", "summary": "Render fields within 80 characters."}
    assert deleted["requirement"]["status"] == "deleted"
    [section] = deleted["sections"]
    assert section["section"] == "section-02-render"
    assert [(item["file"], item["status"]) for item in section["lines"]] == [("src/app.py", "present")]
    assert [(item["file"], item["status"]) for item in section["tests"]] == [("tests/test_app.py", "present")]
    assert [item["id"] for item in section["decisions"]] == ["DEC-002"]
    assert line["answers"][0]["requirements"][0]["status"] == "deleted"
    assert unknown["provenance"] == "none" and unknown["message"] == "no nicodeen provenance; no provenance map cites REQ-404."


def test_why_answers_non_forge_lines_with_plain_blame(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    shutil.copytree(planning, repo / "plans/blame")
    write(repo / "src/extra.py", "VALUE = 'written by hand'\n")

    human = why(forge, capsys, repo, at(repo, "src/app.py", "def main():"))
    untracked = why(forge, capsys, repo, "src/extra.py:1")
    found = why(forge, capsys, repo, at(repo, "src/app.py", "def parse(text):"))
    code, beyond = run(forge, capsys, "why", "src/app.py:99", "--target-dir", str(repo))

    assert human["provenance"] == "none" and human["answers"] == []
    assert human["message"].startswith(f"no nicodeen provenance; plain git blame: {base[:12]} Human ")
    assert human["message"].endswith('"Human base"')
    assert untracked["message"] == "no nicodeen provenance; plain git blame: untracked file"
    assert labels(found) == [("section-01-parse", "exact", "high")]
    assert found["answers"][0]["planning_dir"] == str((repo / "plans/blame").resolve())
    assert code == 1 and beyond["error"] == "src/app.py has 17 lines; line 99 is outside it."


def test_why_shows_the_red_run_or_waiver_each_record_keeps(forge, history, capsys):
    repo, planning, base = history
    path = planning / "implementation/zagrosi_implement_state.json"
    state = json.loads(path.read_text())
    red = {"command": ["python", "-m", "pytest", "tests/test_app.py"], "exit_code": 1,
           "finished_at": "2026-12-01T09:30:00+00:00", "source_digest": "a" * 64}
    waiver = {"kind": "refactor", "reason": "Renames only.", "coverage": "baseline"}
    state["completed_sections"]["section-01-parse"]["red_run"] = red
    state["completed_sections"]["section-02-render"].update(red_waiver=waiver, red_run=["not", "a", "run"])
    path.write_text(json.dumps(state))
    forge.provenance.record_map(planning, repo, base=base)
    lines = {"section-01-parse": "def parse(text):", "section-02-render": "    joined = ', '.join(values)"}

    answers = {name: why(forge, capsys, repo, at(repo, "src/app.py", line), planning)["answers"][0]["evidence"]
               for name, line in lines.items()}
    assert (answers["section-01-parse"]["red_run"], answers["section-01-parse"]["red_waiver"]) == (red, None)
    assert (answers["section-02-render"]["red_run"], answers["section-02-render"]["red_waiver"]) == (None, waiver)
    arguments = ["--planning-dir", str(planning), "--target-dir", str(repo)]
    for line, expected in ((lines["section-01-parse"], "    red run: exit 1 `python -m pytest tests/test_app.py` at "
                            "2026-12-01T09:30:00+00:00\n"),
                           (lines["section-02-render"], "    red waiver: refactor (baseline): Renames only.\n")):
        assert forge.entrypoint.main(["--pretty", "why", at(repo, "src/app.py", line), *arguments]) == 0
        assert expected in capsys.readouterr().out


def test_why_counts_a_one_line_file_in_the_singular(forge, history, capsys):
    repo, _, _ = history
    write(repo / "src/one.py", "VALUE = 1\n")
    commit(repo, "One line")
    code, beyond = run(forge, capsys, "why", "src/one.py:5", "--target-dir", str(repo))
    assert code == 1 and beyond["error"] == "src/one.py has 1 line; line 5 is outside it."


def test_pretty_why_prints_the_chain(forge, history, capsys):
    repo, planning, base = history
    code, recorded = run(forge, capsys, "provenance-record", "--planning-dir", str(planning),
                         "--target-dir", str(repo), "--base", base)
    assert code == 0 and recorded["hunks"] == {"section-01-parse": 2, "section-02-render": 2}
    target = at(repo, "src/app.py", "def parse(text):")

    arguments = ["--planning-dir", str(planning), "--target-dir", str(repo)]
    assert forge.entrypoint.main(["--pretty", "why", target, *arguments]) == 0
    text = capsys.readouterr().out
    assert forge.entrypoint.main(["--pretty", "why", "REQ-002", *arguments]) == 0
    requirement = capsys.readouterr().out

    for expected in (f"{target}: nicodeen provenance; plain git blame: ", "section-01-parse: exact, high confidence",
                     "REQ-001 (current): Parse comma-separated fields.",
                     "DEC-001: Drop empty fields [reversible; default]",
                     "red: 2026-12-01T09:00:00+00:00 python -m pytest tests/test_app.py",
                     "receipt: passed `python -m pytest tests/test_app.py`", "test: tests/test_app.py:",
                     "review: pass", "ruling: Whole-change rulings: test-model: No findings."):
        assert expected in text, text
    assert requirement.startswith("REQ-002 (current): Render fields within 80 characters.\n  section-02-render\n")
    assert "    line: src/app.py:" in requirement and " present -> " in requirement
    assert forge.entrypoint.main(["--pretty", "provenance-record", *arguments, "--base", base]) == 0
    recorded_text = capsys.readouterr().out
    assert forge.entrypoint.main(["--pretty", "provenance-record", *arguments, "--base", "nosuch"]) == 1
    assert recorded_text.startswith(f"Provenance map: {(planning / 'implementation/provenance.json').resolve()}\nDigest: ")
    assert "  section-01-parse: 2 hunk(s)\n" in recorded_text
    assert capsys.readouterr().out == "Provenance map not recorded: Unknown base revision: nosuch\n"


def test_why_never_reads_files_a_map_places_outside_the_repository(forge, history, capsys, tmp_path):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/parsing.py", PARSE.lstrip("\n"))
    write(tmp_path / "outside.py", (repo / "src/app.py").read_text())
    path = planning / "implementation/provenance.json"
    document = json.loads(path.read_text())
    for entry in document["sections"].values():
        for hunk in entry["hunks"]:
            hunk["file"] = "../outside.py"
    path.write_text(json.dumps(document))

    payload = why(forge, capsys, repo, "REQ-001", planning)

    [section] = payload["sections"]
    assert {span["file"] for item in section["lines"] for span in item["current"]} == {"src/parsing.py"}
    assert any("changed after it was recorded" in warning for warning in payload["warnings"])


def last_line_of(path: Path, text: str) -> int:
    lines = path.read_text().split("\n")
    return len(lines) - lines[::-1].index(text)


def test_why_leaves_copies_of_surviving_lines_to_their_authors(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    app = repo / "src/app.py"
    write(app, FORMAT.lstrip("\n") + app.read_text())
    write(repo / "src/tidy.py", "def tidy(text):\n    fields = text.split(',')\n"
                                "    cleaned = [field.strip() for field in fields]\n    return cleaned\n")
    commit(repo, "Human copies")

    copy = why(forge, capsys, repo, at(repo, "src/app.py", "    limit = 80"), planning)
    original = why(forge, capsys, repo, f"src/app.py:{last_line_of(app, '    limit = 80')}", planning)
    tidy = why(forge, capsys, repo, at(repo, "src/tidy.py", "    fields = text.split(',')"), planning)
    requirement = why(forge, capsys, repo, "REQ-002", planning)

    assert copy["provenance"] == tidy["provenance"] == "none"
    assert labels(original) == [("section-02-render", "exact", "high")]
    [section] = requirement["sections"]
    assert [(item["status"], [span["lines"] for span in item["current"]]) for item in section["lines"]] == [
        ("present", [[last_line_of(app, "def render(values):"), last_line_of(app, "    return joined[:limit]")]])]


def test_why_needs_two_strong_lines_to_follow_a_deleted_file(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/cli.py")
    footer = '\n\nif __name__ == "__main__":\n    main()\n'
    write(repo / "src/cli.py", "import sys\n\n\ndef main():\n    print(render(sys.argv[1:]))\n" + footer)
    forge.provenance.record_map(planning, repo, base=base)
    (repo / "src/cli.py").unlink()
    write(repo / "src/tool.py", "import sys\n\n\ndef main():\n    sys.exit(0)\n" + footer)

    answers = [why(forge, capsys, repo, f"src/tool.py:{line}", planning) for line in (1, 4, 5, 8, 9)]

    assert [answer["provenance"] for answer in answers] == ["none"] * 5


def test_why_finds_an_edit_after_a_common_first_line(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/view.js")
    write(repo / "src/view.js", "}\nfunction render(values) {\n  return values.join(', ');\n}\n")
    forge.provenance.record_map(planning, repo, base=base)
    helpers = "".join(f"function helper{index}() {{\n  return {index};\n}}\n" for index in range(6))
    write(repo / "src/view.js", helpers + "}\nfunction render(values, separator) {\n  return values.join(', ');\n}\n")

    payload = why(forge, capsys, repo, at(repo, "src/view.js", "function render(values, separator) {"), planning)
    brace = why(forge, capsys, repo, "src/view.js:18", planning)

    assert labels(payload) == [("section-02-render", "edited", "medium")]
    assert brace["provenance"] == "none"


def test_why_requirement_flags_an_id_several_plans_use(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    for name in ("a", "b"):
        shutil.copytree(planning, repo / "plans" / name)
    write(repo / "plans/b/spec.md", "# Spec\n\nREQ-001: Export reports.\n")

    shared = why(forge, capsys, repo, "REQ-001")
    single = why(forge, capsys, repo, "REQ-001", repo / "plans/a")
    assert forge.entrypoint.main(["--pretty", "why", "REQ-001", "--target-dir", str(repo)]) == 0
    pretty = capsys.readouterr().out

    assert shared["requirement"] == {"id": "REQ-001", "status": "ambiguous", "summary": ""}
    assert {item["planning_dir"] for item in shared["sections"]} == {str((repo / "plans" / name).resolve())
                                                                    for name in ("a", "b")}
    assert any(warning.startswith("2 plans cite REQ-001") for warning in shared["warnings"])
    assert single["requirement"]["status"] == "current"
    assert not any("plans cite" in warning for warning in single.get("warnings", []))
    assert pretty.startswith("REQ-001 (ambiguous)\n  section-01-parse in ")
    assert f"  section-01-parse in {(repo / 'plans/b').resolve()}\n" in pretty
    assert "Warning: 2 plans cite REQ-001; " in pretty


def test_why_answers_files_forge_never_maps_with_plain_blame(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    (repo / "data.bin").write_bytes(b"\0binary\n")
    commit(repo, "Human data")
    write(repo / "src/app.py", "VALUE = 1\n", append=True)

    binary = why(forge, capsys, repo, "data.bin:1", planning)
    pending = why(forge, capsys, repo, at(repo, "src/app.py", "VALUE = 1"), planning)
    code, missing = run(forge, capsys, "why", "src/missing.py:1", "--target-dir", str(repo))

    assert binary["provenance"] == "none"
    assert binary["message"].startswith("no nicodeen provenance (not a text file nicodeen maps); plain git blame: ")
    assert pending["message"] == "no nicodeen provenance; plain git blame: not committed yet"
    assert code == 1 and missing["error"] == "src/missing.py does not exist."


def test_why_reads_paths_from_the_target_directory(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)

    nested = why(forge, capsys, repo / "src", f"app.py:{line_of(repo / 'src/app.py', 'def parse(text):')}", planning)
    code, outside = run(forge, capsys, "why", "../outside.py:1", "--target-dir", str(repo))

    assert nested["query"]["path"] == "src/app.py"
    assert labels(nested) == [("section-01-parse", "exact", "high")]
    assert code == 1 and outside["error"].startswith("../outside.py is outside the repository ")


def test_why_splits_a_line_target_at_its_last_colon(forge):
    assert forge.why.LINE_TARGET.fullmatch("notes/a:b.txt:2").group("path", "line") == ("notes/a:b.txt", "2")
    assert forge.why.LINE_TARGET.fullmatch("notes/a.txt:0") is None


@pytest.mark.skipif(os.name == "nt", reason="Windows file names cannot hold colons.")
def test_why_reads_paths_holding_colons(forge, history, capsys):
    repo, planning, _ = history
    write(repo / "notes/a:b.txt", "first\nsecond\n")
    commit(repo, "Human notes")

    payload = why(forge, capsys, repo, "notes/a:b.txt:2", planning)

    assert payload["query"] == {"kind": "line", "path": "notes/a:b.txt", "line": 2}
    assert payload["message"].endswith('"Human notes"')


def test_why_skips_maps_with_malformed_hunks(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    path = planning / "implementation/provenance.json"
    document = json.loads(path.read_text())
    document["sections"]["section-01-parse"]["hunks"][0]["commit"] = "--output=x"
    path.write_text(json.dumps(document))

    payload = why(forge, capsys, repo, "REQ-001", planning)

    assert payload["provenance"] == "none"
    assert any(warning.startswith(f"Cannot read {path.resolve()}: Not a version 1 provenance map")
               for warning in payload["warnings"])


def test_pretty_postflight_names_the_map_only_when_finish_reports_one(forge):
    flight = {"stage": "postflight", "phase": "implement", "success": True, "gates": []}
    path, digest = "/plan/implementation/provenance.json", "ab" * 32

    plain = forge.readable_flight.format_flight(flight)
    recorded = forge.readable_flight.format_flight({**flight, "provenance": {"success": True, "path": path, "digest": digest}})
    kept = forge.readable_flight.format_flight({**flight, "provenance": {"success": True, "path": path, "digest": digest,
                                                                "warning": "History changed."}})
    failed = forge.readable_flight.format_flight({**flight, "provenance": {"success": False, "error": "Git is unavailable"}})

    assert not any(line.startswith("Provenance:") for line in plain)
    assert recorded == [*plain, f"Provenance: {path} ({digest[:12]})"]
    assert kept[-1] == f"Provenance: {path} ({digest[:12]}); History changed."
    assert failed[-1] == "Provenance: not recorded (Git is unavailable)"


RENDER_ROWS = (
    "def render_rows(rows):\n"
    "    header = ' | '.join(rows[0])\n"
    "    body = [' | '.join(row) for row in rows[1:]]\n"
    "    return '\\n'.join([header, *body])\n"
)
LOAD = (
    "def load(path):\n"
    "    with open(path) as handle:\n"
    "        rows = handle.read().splitlines()\n"
    "    return [row.strip() for row in rows if row.strip()]\n"
)
SAVE = (
    "def save(path, rows):\n"
    "    text = '\\n'.join(rows)\n"
    "    with open(path, 'w') as handle:\n"
    "        handle.write(text + '\\n')\n"
    "    return len(rows)\n"
)


def statuses(payload):
    return [(item["status"], [span["file"] for span in item["current"]]) for item in payload["sections"][0]["lines"]]


def test_why_follows_a_renamed_file_past_the_shim_left_behind(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/view.py")
    write(repo / "src/view.py", RENDER_ROWS)
    forge.provenance.record_map(planning, repo, base=base)
    (repo / "src/view.py").rename(repo / "src/render_view.py")
    write(repo / "src/view.py", "from src.render_view import *\n")

    moved = why(forge, capsys, repo, at(repo, "src/render_view.py", "    header = ' | '.join(rows[0])"), planning)
    shim = why(forge, capsys, repo, "src/view.py:1", planning)

    assert labels(moved) == [("section-02-render", "moved", "medium")]
    assert shim["provenance"] == "none"


def test_why_leaves_lines_a_file_held_before_the_map_to_their_authors(forge, history, capsys):
    repo, planning, base = history
    imports = "from pathlib import Path\nfrom typing import Any\n"
    write(repo / "src/other.py", imports + "\n\ndef home() -> Path:\n    return Path.home()\n")
    commit(repo, "Human other")
    own(planning, "src/pkg.py")
    write(repo / "src/pkg.py", imports + "VALUES: dict[str, Any] = {}\n")
    forge.provenance.record_map(planning, repo, base=base)
    (repo / "src/pkg.py").unlink()

    untouched = why(forge, capsys, repo, "src/other.py:1", planning)
    write(repo / "src/other.py", "\n\ndef cwd() -> Path:\n    return Path.cwd()\n", append=True)
    edited = why(forge, capsys, repo, "src/other.py:1", planning)

    assert untouched["provenance"] == edited["provenance"] == "none"


def test_why_follows_the_part_of_a_module_moved_out(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/store.py")
    write(repo / "src/store.py", LOAD + "\n\n" + SAVE)
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/store.py", LOAD)
    write(repo / "src/save.py", "from src.store import load\n\n\n" + SAVE)

    moved = why(forge, capsys, repo, at(repo, "src/save.py", "    return len(rows)"), planning)
    kept = why(forge, capsys, repo, at(repo, "src/store.py", "def load(path):"), planning)
    requirement = why(forge, capsys, repo, "REQ-002", planning)

    assert labels(moved) == [("section-02-render", "moved", "medium")]
    assert labels(kept) == [("section-02-render", "exact", "high")]
    [store] = [item for item in requirement["sections"][0]["lines"] if item["file"] == "src/store.py"]
    assert store["status"] == "moved"
    assert [(span["file"], span["match"]) for span in store["current"]] == [("src/store.py", "exact"),
                                                                            ("src/save.py", "moved")]


def test_why_needs_half_the_lost_lines_to_follow_them_elsewhere(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/report.py")
    body = [f"    total_{index} = sum(values[{index}::7])\n" for index in range(8)]
    write(repo / "src/report.py", "def report(values):\n" + "".join(body) + "    return locals()\n")
    forge.provenance.record_map(planning, repo, base=base)
    (repo / "src/report.py").unlink()

    write(repo / "src/summary.py", "def summary(values):\n" + "".join(body[:4]) + "    return total_0\n")
    four = why(forge, capsys, repo, "src/summary.py:2", planning)
    write(repo / "src/summary.py", "def summary(values):\n" + "".join(body[:5]) + "    return total_0\n")
    five = why(forge, capsys, repo, "src/summary.py:2", planning)

    assert four["provenance"] == "none"
    assert labels(five) == [("section-02-render", "moved", "medium")]


def test_why_reads_a_forge_era_progress_file(forge, history, capsys):
    """DEC-003: a run that kept `forge-progress.json` still shows its red runs and rulings."""
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    implementation = planning / "implementation"
    (implementation / "nicodeen-progress.json").rename(implementation / "forge-progress.json")

    payload = why(forge, capsys, repo, "REQ-001", planning)

    [section] = payload["sections"]
    assert section["evidence"]["red"] and section["evidence"]["rulings"], payload


@pytest.mark.parametrize("progress", [{"created_at": "x"}, {"events": ["x"]}])
def test_why_reads_progress_files_without_usable_events(forge, history, capsys, progress):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(planning / "implementation/nicodeen-progress.json", json.dumps(progress))

    payload = why(forge, capsys, repo, "REQ-001", planning)

    [section] = payload["sections"]
    assert section["evidence"]["red"] == section["evidence"]["rulings"] == []


def test_why_searches_from_the_map_head_then_its_base_then_every_file(forge, history, capsys):
    repo, planning, base = history
    write(repo / "src/legacy.py", PARSE.lstrip("\n"))
    commit(repo, "Human copy")
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + FORMAT)
    copy = repo / "plans/blame"
    shutil.copytree(planning, copy)
    write(copy / "notes.py", PARSE.lstrip("\n"))
    path = copy / "implementation/provenance.json"
    document = json.loads(path.read_text())

    found = []
    for head, start in ((document["head"], base), ("f" * 40, base), ("f" * 40, "e" * 40)):
        path.write_text(json.dumps({**document, "head": head, "base": start}))
        found.append(statuses(why(forge, capsys, repo, "REQ-001", copy)))

    # The copy predates the map: from the base it reads as gained, and with neither commit known so does every line.
    assert found == [[("missing", [])], [("moved", ["src/legacy.py"])], [("moved", ["src/legacy.py"])]]


def test_why_compares_with_the_map_base_once_its_head_is_gone(forge, history, capsys):
    repo, planning, _ = history
    imports = "from pathlib import Path\nfrom typing import Any\n"
    write(repo / "src/other.py", imports + "\n\ndef home() -> Path:\n    return Path.home()\n")
    human = commit(repo, "Human other")
    own(planning, "src/pkg.py")
    write(repo / "src/pkg.py", imports + "VALUES: dict[str, Any] = {}\n")
    forge.provenance.record_map(planning, repo, base=human)
    path = planning / "implementation/provenance.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "head": "f" * 40}))
    (repo / "src/pkg.py").unlink()

    untouched = why(forge, capsys, repo, "src/other.py:1", planning)
    write(repo / "src/other.py", "\n\ndef cwd() -> Path:\n    return Path.cwd()\n", append=True)
    edited = why(forge, capsys, repo, "src/other.py:1", planning)

    assert untouched["provenance"] == edited["provenance"] == "none"


def test_why_counts_every_file_it_reads_against_the_scan_limits(forge, history, capsys, monkeypatch):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + FORMAT)
    (repo / "a.bin").write_bytes(b"\0" * 64)
    write(repo / "src/parsing.py", PARSE.lstrip("\n"))

    limit = forge.why.MAX_SCAN_BYTES
    monkeypatch.setattr(forge.why, "MAX_SCAN_BYTES", 1)
    by_bytes = why(forge, capsys, repo, "REQ-001", planning)
    monkeypatch.setattr(forge.why, "MAX_SCAN_BYTES", limit)
    monkeypatch.setattr(forge.why, "MAX_SCAN_FILES", 1)
    by_files = why(forge, capsys, repo, "REQ-001", planning)

    for payload in (by_bytes, by_files):
        assert "Searched 1 of 3 files for moved lines." in payload["warnings"]
        assert statuses(payload) == [("missing", [])]


def test_why_counts_one_unscanned_file_in_the_singular(forge, history, capsys, monkeypatch):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + FORMAT)
    monkeypatch.setattr(forge.why, "MAX_SCAN_FILES", 0)
    assert "Searched 0 of 1 file for moved lines." in why(forge, capsys, repo, "REQ-001", planning)["warnings"]


def test_why_warns_about_files_it_cannot_read(forge, history, capsys, monkeypatch):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + FORMAT)
    locked = repo / "src/locked.py"
    write(locked, "SECRET = 1\n")
    real = forge.provenance.file_lines

    def file_lines(path):
        if path == locked:
            raise PermissionError(13, "Permission denied", str(path))
        return real(path)

    monkeypatch.setattr(forge.provenance, "file_lines", file_lines)
    payload = why(forge, capsys, repo, "REQ-001", planning)

    assert any(warning.startswith("Cannot read src/locked.py: ") for warning in payload["warnings"])


def test_why_blames_untracked_paths_holding_glob_characters(forge, history, capsys):
    repo, planning, _ = history
    write(repo / "src/a.py", "A = 1\n")
    commit(repo, "Human a")
    write(repo / "src/[ab].py", "VALUE = 1\n")

    payload = why(forge, capsys, repo, "src/[ab].py:1", planning)

    assert payload["message"] == "no nicodeen provenance; plain git blame: untracked file"


def test_why_dates_blame_in_the_author_time_zone(forge):
    assert forge.why._date("1700000000", "+0200") == "2023-11-15"
    assert forge.why._date("1700000000", "-0500") == "2023-11-14"
    assert forge.why._date("1700000000", "+2500") == "2023-11-14"
    assert forge.why._date("x", "+0000") is None


def test_why_keeps_an_intact_hunk_of_weak_lines(forge, history, capsys):
    repo, planning, base = history
    own(planning, "src/settings.cfg")
    write(repo / "src/settings.cfg", "debug = true\nport = 8080\n")
    forge.provenance.record_map(planning, repo, base=base)

    payload = why(forge, capsys, repo, "src/settings.cfg:1", planning)

    assert labels(payload) == [("section-02-render", "exact", "high")]


def test_why_leaves_a_neighbour_tail_to_its_author_when_a_function_moves_out(forge, history, capsys):
    repo, planning, _ = history
    own(planning, "src/math.js")
    add = "function add(a, b) {\n  const total = a + b;\n  return total;\n}\n"
    mul = "function mul(a, b) {\n  const total = a * b;\n  return total;\n}\n"
    sub = "function sub(a, b) {\n  const delta = a - b;\n  return delta;\n}\n"
    write(repo / "src/math.js", add + sub)
    human = commit(repo, "Human math")
    write(repo / "src/math.js", add + mul + sub)
    forge.provenance.record_map(planning, repo, base=human)
    write(repo / "src/math.js", add + sub)
    write(repo / "src/mul.js", mul)

    tail = why(forge, capsys, repo, "src/math.js:4", planning)
    moved = why(forge, capsys, repo, "src/mul.js:2", planning)

    assert tail["provenance"] == "none"
    assert labels(moved) == [("section-02-render", "moved", "medium")]


@pytest.mark.parametrize("left", ["\n\ndef parse(text):\n    return parsing.parse(text)\n", "\n\nparse = parsing.parse\n"])
def test_why_follows_a_body_moved_out_past_the_code_left_behind(forge, history, capsys, left):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    write(repo / "src/app.py", BASE + left + FORMAT)
    write(repo / "src/parsing.py", PARSE.lstrip("\n"))

    moved = why(forge, capsys, repo, "src/parsing.py:2", planning)
    stub = why(forge, capsys, repo, at(repo, "src/app.py", left.rstrip("\n").split("\n")[-1]), planning)
    requirement = why(forge, capsys, repo, "REQ-001", planning)

    assert labels(moved) == [("section-01-parse", "moved", "medium")]
    assert labels(stub) == [("section-01-parse", "edited", "medium")]
    [section] = requirement["sections"]
    assert [span["file"] for item in section["lines"] for span in item["current"]] == ["src/app.py", "src/parsing.py"]


def test_why_reads_no_more_files_for_each_map_it_adds(forge, history, capsys, monkeypatch, tmp_path):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    later = tmp_path / "later"
    shutil.copytree(planning, later)
    write(repo / "README.md", "Notes\n")
    commit(repo, "Human notes")
    forge.provenance.record_map(later, repo, base=base)
    app = repo / "src/app.py"
    write(app, app.read_text().replace("    cleaned = [field.strip() for field in fields]\n", ""))
    reads: list[Path] = []
    real = forge.provenance.file_lines
    monkeypatch.setattr(forge.provenance, "file_lines", lambda path: reads.append(path) or real(path))

    why(forge, capsys, repo, "REQ-001", planning)
    one = sorted(reads)
    reads.clear()
    both = why(forge, capsys, repo, "REQ-001", planning, later)

    assert len(both["sections"]) == 2
    assert sorted(reads) == one




def test_why_needs_a_full_context_to_anchor_lines_in_another_file(forge, history, capsys):
    repo, planning, _ = history
    own(planning, "src/stats.py")
    write(repo / "src/stats.py", "import os\n")
    human = commit(repo, "Human stats")
    body = [f"    total_{index} = sum(values[{index}::31])\n" for index in range(30)]
    write(repo / "src/stats.py", "".join(body), append=True)
    forge.provenance.record_map(planning, repo, base=human)
    (repo / "src/stats.py").unlink()
    write(repo / "src/totals.py", "import os\n" + "".join(body[:3]))

    payload = why(forge, capsys, repo, "src/totals.py:2", planning)

    assert payload["provenance"] == "none"


def test_why_marks_edits_held_on_one_side_low(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)
    app = repo / "src/app.py"
    write(app, app.read_text().replace("    return [field for field in cleaned if field]", "    return list(filter(None, cleaned))")
          .replace("def render(values):", "def render(values, limit=80):"))

    tail = why(forge, capsys, repo, at(repo, "src/app.py", "    return list(filter(None, cleaned))"), planning)
    head = why(forge, capsys, repo, at(repo, "src/app.py", "def render(values, limit=80):"), planning)

    assert labels(tail) == [("section-01-parse", "edited", "low")]
    assert labels(head) == [("section-02-render", "edited", "low")]


def test_why_reads_each_planning_directory_once(forge, history, capsys):
    repo, planning, base = history
    forge.provenance.record_map(planning, repo, base=base)

    payload = why(forge, capsys, repo, "REQ-001", planning, planning)

    assert payload["requirement"]["status"] == "current"
    assert [answer["section"] for answer in payload["sections"]] == ["section-01-parse"]
