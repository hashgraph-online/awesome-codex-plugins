"""Replay check: Forge-era on-disk state stays readable and writable across the name migration.

Each fixture writes today's Forge-era state by hand (FORGE_META, FORGE_SCAFFOLD and DEEP_META markers,
implementation/forge-progress.json, .forge/scores/history.jsonl, a committed .forge/team.json with its
refs/heads/forge/team board, a .git/forge-plans workspace holding .forge outputs) and drives only the helper CLI.
Assertions cover exit codes, `success`, codes, paths and counts, never message text: this file must
pass unchanged before and after the rename.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "zagrosi_skills.py"
SECTION = "section-01-normalize"
STAMP = "2026-11-20T09:00:00Z"
TEAM_REF = "refs/heads/forge/team"
BOARD_ID = "0123456789abcdef0123456789abcdef"
TEAMMATE = "fedcba9876543210fedcba9876543210"

INDEX = (
    "<!-- PROJECT_CONFIG\nruntime: python-uv\ntest_command: uv run pytest tests/test_labels.py\nEND_PROJECT_CONFIG -->\n"
    f"<!-- SECTION_MANIFEST\n{SECTION}\nEND_MANIFEST -->\n"
    "Dependencies: none. Execution order: one section. Parallel: no siblings.\n"
)
SECTION_TEXT = (
    f"# {SECTION}\n\n## Goal\nREQ-001 strips label edges. Non-goals: case changes or new input types.\n\n"
    "## Dependencies\nNone.\n\n## Owned files\nThis section owns exactly these files:\n\n"
    "```text\nsrc/labels.py\ntests/test_labels.py\n```\n\n"
    "## Tests first\nREQ-001: `test_trim_edges` expects `\" Ada  Lovelace \" -> \"Ada  Lovelace\"`. "
    "Expected failure: current helper preserves edges. Run `uv run pytest tests/test_labels.py`.\n\n"
    "## Implementation contract\nModify `normalize(value: str) -> str` to return `value.strip()`. "
    "Empty input returns empty; repeated normalization is idempotent.\n\n"
    "## Evidence\nVerified `src/labels.py`, existing tests in `tests/test_labels.py`, and runtime `pyproject.toml` "
    "with `rg --files`. Assumption: callers supply strings.\n\n"
    "## Decisions\nDEC-001: reuse the function. Rationale: its ownership fits; reject a new abstraction.\n\n"
    "## Risks\nRISK-001: case drift; test exact result. Security/privacy: no I/O. Migration: none. "
    "Rollback: revert this section's files.\n\n"
    "## Review\nVerdict: pass\nReviewed: REQ-001 contract, edge cases, ownership, tests, and rollback; no material findings.\n\n"
    "## Acceptance\nDone when the targeted command passes and edge whitespace is removed without case changes.\n"
)


def environment() -> dict[str, str]:
    """Read at call time so conftest isolation applies; ignore, never write, the developer's Git config."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return env


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def helper(cwd: Path, *args: str) -> tuple[int, dict]:
    result = subprocess.run([sys.executable, str(CLI), *args], cwd=cwd, env=environment(),
                            capture_output=True, encoding="utf-8", timeout=120, check=False)
    try:
        return result.returncode, json.loads(result.stdout)
    except json.JSONDecodeError:
        pytest.fail(f"{args} printed no JSON (exit {result.returncode}):\n{result.stdout}\n{result.stderr}")


def passes(cwd: Path, *args: str) -> dict:
    code, payload = helper(cwd, *args)
    assert (code, payload.get("success")) == (0, True), payload
    return payload


def git(cwd: Path, *args: str, stdin: str = "") -> str:
    result = subprocess.run(["git", *args], cwd=cwd, env=environment(), input=stdin.encode(),
                            capture_output=True, timeout=60, check=False)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    return result.stdout.decode().strip()


def same(path: str, expected: Path) -> bool:
    return Path(path).resolve() == expected.resolve()


def canonical_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def sha256_json(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


def write_plan(planning: Path, *, marker: str = "FORGE_META", plan_file: str | None = None,
               depth: str = "lean") -> Path:
    """A reviewed one-section compact plan; its marker sits in sections/index.md or in plan_file."""
    meta = json.dumps({"artifact_type": "compact_plan", "depth_mode": depth, "source": "spec.md"})
    block = f"<!-- {marker}\n{meta}\nEND_{marker} -->\n"
    write(planning / "spec.md", "REQ-001: Strip label edge whitespace; preserve internal whitespace and case.\n")
    write(planning / "sections" / f"{SECTION}.md", SECTION_TEXT)
    write(planning / "sections/index.md", INDEX if plan_file else block + INDEX)
    if plan_file:
        write(planning / plan_file, block + SECTION_TEXT)
    return planning


@pytest.mark.parametrize("plan_file", [None, "plan.md"], ids=["index-marker", "plan-md-marker"])
def test_forge_meta_plan_passes_gates_status_and_next_section(tmp_path, plan_file):
    planning = write_plan(tmp_path / "planning", plan_file=plan_file)
    target = tmp_path / "target"
    target.mkdir()
    for gate in ("lint-plan", "lint-sections"):
        passes(tmp_path, gate, "--planning-dir", str(planning), "--strict")
    status = passes(tmp_path, "status", "--path", str(planning))
    assert same(status["plan_artifacts"]["plan"], planning / (plan_file or f"sections/{SECTION}.md"))
    assert status["next_section"] == SECTION
    entry = passes(tmp_path, "next-section", "--planning-dir", str(planning), "--target-dir", str(target))
    assert entry["next_section"] == SECTION


def test_deep_meta_plan_marker_still_parses(tmp_path):
    planning = write_plan(tmp_path / "planning", marker="DEEP_META", plan_file="codex-plan.md", depth="standard")
    result = passes(tmp_path, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert result["depth_mode"] == "standard"  # Only the DEEP_META block names a non-default depth.
    assert "metadata" not in {item["code"] for item in result["findings"]}


def test_plan_setup_flags_an_unfinished_forge_scaffold(tmp_path):
    planning = tmp_path / "planning"
    spec = write(planning / "spec.md", "REQ-001: Trim labels.\n")
    write(planning / "zagrosi_plan_config.json", json.dumps({
        "initial_file": str(spec), "planning_dir": str(planning), "plugin_root": None, "review_mode": "agent_review",
        "depth_mode": "lean", "workflow": "zagrosi-plan", "created_at": STAMP, "compatibility_policy": "declared"}))
    meta = json.dumps({"artifact_type": "compact_plan", "depth_mode": "lean", "source": "spec.md"})
    write(planning / "sections/index.md",
          "<!-- FORGE_SCAFFOLD -->\n<!-- FORGE_META\n" + meta + "\nEND_FORGE_META -->\n"
          "<!-- PROJECT_CONFIG\nruntime: TODO\ntest_command: TODO\nEND_PROJECT_CONFIG -->\n"
          "<!-- SECTION_MANIFEST\nsection-01-contract\nEND_MANIFEST -->\n"
          "Dependencies: none. Execution order: section-01-contract. Parallel: no siblings.\n")
    write(planning / "sections/section-01-contract.md",
          "<!-- FORGE_SCAFFOLD -->\n# Draft: choose section boundaries before implementation\n\n"
          "## Contract\n### REQ-001\nSource: spec.md#L1-L1\nBehavior: TODO\nExpected: TODO\nCommand: TODO\n\n"
          '## Owned files\nTODO\n\n## Compatibility\n```json\n{"version": 1, "mode": "TODO"}\n```\n\n'
          "## Evidence\nTODO\n\n## Review\nVerdict: blocked\nReviewed: TODO\n")
    setup = passes(tmp_path, "plan-setup", "--file", str(spec), "--target-dir", str(tmp_path), "--flight", "off")
    assert setup["scaffold"]["unfinished"] is True
    assert setup["scaffold"]["created"] == []
    assert passes(tmp_path, "status", "--path", str(planning))["scaffold_unfinished"] is True


def test_forge_progress_keeps_receiving_and_serving_events(tmp_path):
    planning = write_plan(tmp_path / "planning")
    target = tmp_path / "target"
    target.mkdir()
    implementation = planning / "implementation"
    write(implementation / "zagrosi_implement_config.json", json.dumps({
        "sections_dir": str(planning / "sections"), "target_dir": str(target), "planning_dir": str(planning),
        "test_command": "uv run pytest tests/test_labels.py", "runtime": "python-uv", "profile": "solo",
        "depth_mode": "lean"}))
    write(implementation / "zagrosi_implement_state.json", json.dumps({"completed_sections": {}, "created_at": STAMP}))
    progress = write(implementation / "forge-progress.json", json.dumps({"created_at": STAMP, "events": [
        {"timestamp": STAMP, "section": SECTION, "stage": "started", "command": None, "result": None, "notes": None}]}))

    saved = passes(tmp_path, "status", "--path", str(planning))["resume"]
    assert saved["stage"] == "started"
    assert same(saved["path"], progress)
    recorded = passes(tmp_path, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                      "--stage", "red", "--command", "uv run pytest tests/test_labels.py", "--result", "failed")
    assert same(recorded["state_path"], progress)
    assert recorded["event_count"] == 2
    status = passes(tmp_path, "status", "--path", str(progress))
    assert same(status["planning_dir"], planning)
    entry = passes(tmp_path, "next-section", "--planning-dir", str(planning), "--target-dir", str(target))
    for resume in (status["resume"], entry["resume"]):
        assert resume["stage"] == "red"
        assert same(resume["path"], progress)
    events = json.loads(progress.read_text(encoding="utf-8"))["events"]
    assert [event["stage"] for event in events] == ["started", "red"]
    assert [path.name for path in implementation.glob("*progress.json")] == ["forge-progress.json"]


def test_forge_score_history_is_read_and_appended_in_place(tmp_path):
    planning = write_plan(tmp_path / "planning")
    runs = [json.dumps({"timestamp": f"2026-11-0{day}T10:00:00Z", "depth_mode": "lean", "profile": "solo",
                        "forge_score": score, "components": {}, "blocking_score": score, "advisory_score": 90},
                       sort_keys=True) for day, score in ((1, 40), (2, 55))]
    history = write(planning / ".forge/scores/history.jsonl", "".join(run + "\n" for run in runs))
    result = passes(tmp_path, "forge-score", "--planning-dir", str(planning), "--write-history")
    assert result["trend_delta"] == result["forge_score"] - 55  # Measured against the latest Forge-era run.
    assert same(result["history_path"], history)
    rows = history.read_text(encoding="utf-8").splitlines()
    assert len(rows) == 3
    assert rows[:2] == runs
    assert json.loads(rows[2])["forge_score"] == result["forge_score"]
    assert list(planning.rglob("history.jsonl")) == [history]


def test_zagrosi_plan_project_manifest_passes_strict_lint(tmp_path):
    planning = tmp_path / "project"
    write(planning / "brief.md", "# Requirements\n\nREQ-001: Add auth.\nREQ-002: Add billing.\n")
    write(planning / "project-manifest.md",
          '<!-- FORGE_META\n{"artifact_type":"project_manifest","depth_mode":"lean","source":"brief.md"}\n'
          "END_FORGE_META -->\n\n<!-- SPLIT_MANIFEST\n01-auth\n02-billing\nEND_MANIFEST -->\n\n# Project Manifest\n\n"
          "| Split | REQ | Depends on | Owns/boundary | Next command |\n|---|---|---|---|---|\n"
          "| 01-auth | REQ-001 | none | `src/auth.py` | `$zagrosi-plan 01-auth/spec.md` |\n"
          "| 02-billing | REQ-002 | 01-auth | `src/billing.py` | `$zagrosi-plan 02-billing/spec.md` |\n\n"
          "Execution order: 01-auth then 02-billing. Dependencies are listed above. "
          "Parallel work is blocked by the dependency. Shared concerns: tests only.\n")
    for split, req_id, boundary, dependency in (("01-auth", "REQ-001", "src/auth.py", "none"),
                                               ("02-billing", "REQ-002", "src/billing.py", "01-auth")):
        write(planning / split / "spec.md",
              f"# {split}\n\nDependencies: {dependency}\nBoundary: `{boundary}`\n\nIn scope: {req_id}. "
              "Out of scope: other splits. Tests verify behavior. Risk: boundary drift. "
              "Acceptance criteria: done when tests pass.\n")
    result = passes(tmp_path, "lint-project-manifest", "--planning-dir", str(planning), "--strict")
    assert result["splits"] == ["01-auth", "02-billing"]
    assert same(result["source"], planning / "brief.md")  # Only the manifest's FORGE_META names this source.


class TeamRepo(NamedTuple):
    work: Path
    remote: Path
    plan: Path
    board: str


@pytest.fixture
def forge_team_repo(tmp_path) -> TeamRepo:
    """A clone with a committed .forge/team.json and shared plan; its remote holds a Forge-era board."""
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(tmp_path, "init", "-q", "-b", "main", str(work))
    for key, value in (("user.name", "Sam"), ("user.email", "sam@example.invalid"),
                       ("commit.gpgsign", "false"), ("core.autocrlf", "false")):
        git(work, "config", key, value)
    write(work / ".forge/team.json",
          json.dumps({"version": 1, "board_id": BOARD_ID, "ref": TEAM_REF}, sort_keys=True, indent=2) + "\n")
    plan = write_plan(work / ".forge/plans/labels", plan_file="codex-plan.md")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "Share the team marker and plan")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "origin", "main")
    teammate = {"participant_id": "1" * 32, "checkout_id": "2" * 32, "generation": "3" * 32, "name": "Alex",
                "host": "codex", "task": "Draft label rules", "state": "planning", "paths": [], "branch": "main",
                "head": git(work, "rev-parse", "HEAD"), "updated_at": 1764547200, "note": ""}
    board = {"version": 2, "board_id": BOARD_ID, "sessions": {TEAMMATE: teammate}}
    blob = git(remote, "hash-object", "-w", "--stdin", stdin=canonical_json(board) + "\n")
    tree = git(remote, "mktree", stdin=f"100644 blob {blob}\tboard.json\n")
    commit = git(remote, "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
                 "commit-tree", tree, "-m", "Forge team initialized")
    git(remote, "update-ref", TEAM_REF, commit)
    return TeamRepo(work, remote, plan, commit)


def test_forge_team_board_is_read_and_extended_in_place(tmp_path, forge_team_repo):
    work, remote, _, board = forge_team_repo
    team = ("--target-dir", str(work))
    code, unjoined = helper(tmp_path, "team", "status", *team)
    assert (code, unjoined["error_code"]) == (1, "team-join-required")  # The committed marker alone marks the repo.
    assert passes(tmp_path, "team", "join", *team, "--remote", "origin", "--name", "Sam")["revision"] == board
    status = passes(tmp_path, "team", "status", *team)
    assert (status["status"], status["revision"], status["protocol_version"]) == ("fresh", board, 2)
    assert [row["id"] for row in status["sessions"]] == [TEAMMATE]
    started = passes(tmp_path, "team", "start", *team, "--task", "Trim labels", "--host", "other")
    assert started["published"] is True
    assert len(started["sessions"]) == 2
    assert git(remote, "for-each-ref", "--format=%(refname)").split() == [TEAM_REF, "refs/heads/main"]
    assert git(remote, "rev-parse", TEAM_REF) == started["revision"]
    assert git(remote, "rev-parse", f"{TEAM_REF}^") == board
    assert git(work, "status", "--porcelain") == ""  # The marker stays as committed; no new discovery file.


def forge_era_workspace(repo: TeamRepo) -> Path:
    """Lay out the shared plan as Forge-era `team prepare` did: a marked private copy under .git/forge-plans."""
    root = repo.work.resolve()
    git_dir = root / ".git"
    canonical = repo.plan.relative_to(repo.work).as_posix()
    commit = git(root, "rev-parse", "HEAD")
    files = {}
    for row in git(root, "ls-tree", "-rl", commit, "--", canonical).splitlines():
        header, path = row.split("\t")
        mode, _, oid, size = header.split()
        files[path.removeprefix(f"{canonical}/")] = {"mode": mode, "oid": oid, "size": int(size)}
    digest = sha256_json(files)
    workspace = git_dir / "forge-plans" / sha256_json([canonical, digest, str(root), str(git_dir), str(root)])
    for name in files:
        write(workspace / name, (repo.plan / name).read_text(encoding="utf-8"))
    write(workspace / ".forge-team-plan.json", canonical_json({
        "version": 1, "root": str(root), "git_dir": str(git_dir), "target": str(root), "canonical": canonical,
        "commit": commit, "digest": digest, "files": files}) + "\n")
    git(root, "update-ref", f"refs/forge/plan-sources/{commit}", commit)
    return workspace


def test_forge_era_prepared_workspace_with_forge_outputs_validates(tmp_path, forge_team_repo):
    workspace = forge_era_workspace(forge_team_repo)
    outputs = [write(workspace / name, text) for name, text in (
        (f".forge/packets/{SECTION}-packet.md", f"# {SECTION} packet\n"),
        (".forge/tdd-skeletons/test_skeleton.py", "def test_trim_edges():\n    raise AssertionError\n"),
        (".forge/scores/history.jsonl", '{"forge_score": 100}\n'),
        (".forge/report.html", "<p>100</p>\n"),
    )]
    prepared = passes(tmp_path, "team", "prepare", "--target-dir", str(forge_team_repo.work),
                      "--planning-dir", str(forge_team_repo.plan))
    assert same(prepared["planning_dir"], workspace)  # Adopted in place, not prepared again beside it.
    passes(tmp_path, "lint-plan", "--planning-dir", str(workspace), "--strict")  # Guarded: revalidates the marker.
    assert all(path.is_file() for path in outputs)
