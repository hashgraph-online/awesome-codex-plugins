from __future__ import annotations

import argparse
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from functools import partial
from itertools import count
from pathlib import Path

import pytest
from attestation_support import PLAN, new_repository, record_section
from forge_test_helpers import (
    MANUAL_WAIVER,
    ROOT,
    git_out,
    load_zagrosi_module,
    run_cmd,
    run_raw,
    run_text,
    save_run,
    write_compact_project_fixture,
    write_lean_plan_fixture,
)
from test_compact_plan import SECTION, make_plan

BOUND_BY_PERMISSIONS = pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0,
                                          reason="needs POSIX permissions that bind the caller")
UNKNOWN_HOME = pytest.mark.skipif(os.name == "nt", reason="Windows guesses a home folder for every user name")


@contextmanager
def unreadable(*paths: Path, mode: int = 0) -> Iterator[None]:
    """Close files and folders to this user, as when a container made them for root, but for what `mode` allows."""
    for path in paths:
        path.chmod(mode)
    try:
        yield
    finally:
        for path in paths:
            path.chmod(0o755)


@contextmanager
def closed_places(monkeypatch: pytest.MonkeyPatch, project: Path, folder: Path) -> Iterator[None]:
    """Let variables, PATH and a link in a project lead below a folder that is closed to this user, as one does to root's on
    GitHub's Ubuntu, and to a name that is too long, as a command may be. Before Python 3.14, Path.exists raises for each."""
    (project / ".git/info/exclude").write_text("build\nnode_modules\n")
    (project / "build").symlink_to(folder / "in")
    for name, value in {"MODULES": [folder / "in/modules", project / "build/modules"], "TOOL_OPTIONS": [f"-v --from={folder}/in/options"],
                        "PATH": [folder / "in/bin", os.environ["PATH"]], "LAST": ["/run " + "x" * 300]}.items():
        monkeypatch.setenv(name, os.pathsep.join(map(str, value)))
    with unreadable(folder):
        yield


def saved_files(folder: Path) -> dict[Path, bytes]:
    """What a folder holds, but for the locks of a plan and the file that keeps them out of Git."""
    return {path: path.read_bytes() for path in folder.rglob("*")
            if path.is_file() and path.suffix != ".lock" and path.name != ".gitignore"}


def link_to_itself(path: Path) -> None:
    """A symbolic link that loops, so nothing can read it."""
    try:
        path.symlink_to(path.name)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")


def test_project_setup_and_create_dirs(tmp_path: Path) -> None:
    req = tmp_path / "requirements.md"
    req.write_text("# Build a SaaS app\n\nAuth, billing, dashboard.\n")

    setup = run_cmd("project-setup", "--file", str(req))
    assert setup["success"] is True
    assert setup["depth_mode"] == "lean"
    assert setup["resume_step"] == 2
    assert setup["resume_label"] == "split_analysis"
    assert not (tmp_path / "zagrosi_project_interview.md").exists()
    assert json.loads((tmp_path / ".zagrosi-project" / "session.json").read_text())["contract_version"] == "compact-v1"
    assert setup["preflight"]["phase"] == "project"
    assert setup["preflight"]["stage"] == "preflight"

    (tmp_path / "project-manifest.md").write_text(
        "<!-- SPLIT_MANIFEST\n"
        "01-auth\n"
        "02-billing\n"
        "END_MANIFEST -->\n\n"
        "# Project Manifest\n"
    )
    result = run_raw("project-create-dirs", "--planning-dir", str(tmp_path))
    created = json.loads(result.stdout)
    assert result.returncode == 1 and not created["success"]
    assert created["splits"] == ["01-auth", "02-billing"]
    assert created["postflight"]["phase"] == "project"
    assert (tmp_path / "01-auth").is_dir()
    assert (tmp_path / "02-billing").is_dir()
    assert str(tmp_path / "01-auth" / "spec.md") in created["missing_specs"]


def test_project_setup_from_chat_brief_materializes_requirements(tmp_path: Path) -> None:
    brief = "Improve nicodeen so project decomposition can start from a chat idea and interview."

    setup = run_cmd("project-setup", "--brief", brief, "--planning-dir", str(tmp_path))

    generated = tmp_path / "requirements.md"
    assert setup["success"] is True
    assert setup["input_mode"] == "chat"
    assert setup["initial_file"] == str(generated)
    assert setup["generated_requirements_file"] == str(generated)
    assert setup["depth_mode"] == "lean"
    assert setup["resume_step"] == 2
    assert setup["resume_label"] == "split_analysis"
    assert not (tmp_path / "zagrosi_project_interview.md").exists()
    assert setup["preflight"]["input_mode"] == "chat"
    assert setup["preflight"]["gates"][0]["name"] == "chat-brief"
    assert generated.exists()
    assert brief in generated.read_text()

    resumed = run_cmd("project-setup", "--brief", brief, "--planning-dir", str(tmp_path))
    assert resumed["mode"] == "resume"
    assert resumed["initial_file"] == str(generated)
    assert resumed["generated_requirements_file"] is None
    assert not (tmp_path / "requirements-2.md").exists()

    preflight = run_cmd("preflight", "--phase", "project", "--brief", brief, "--planning-dir", str(tmp_path))
    assert preflight["success"] is True
    assert preflight["input_mode"] == "chat"


def test_plan_setup_sections_and_prompts(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("# Auth\n\nAdd OAuth login.\n")

    setup = run_cmd("plan-setup", "--file", str(spec), "--plugin-root", str(ROOT), "--for-detached")
    assert setup["success"] is True
    assert setup["depth_mode"] == "lean"
    assert setup["resume_step"] == 11
    assert setup["resume_label"] == "write_plan"
    assert setup["preflight"]["phase"] == "plan"
    assert (tmp_path / "zagrosi_plan_config.json").exists()
    assert not (tmp_path / "codex-research.md").exists()
    assert not (tmp_path / "codex-interview.md").exists()
    assert not (tmp_path / "decisions.md").exists()
    assert not (tmp_path / "risk-register.md").exists()

    sections = tmp_path / "sections"
    sections.mkdir()
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-foundation\n"
        "section-02-oauth\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n"
    )

    checked = run_cmd("plan-check-sections", "--planning-dir", str(tmp_path))
    assert checked["state"] == "has_index"
    assert checked["missing"] == ["section-01-foundation", "section-02-oauth"]

    prompts = run_cmd(
        "plan-generate-section-prompts",
        "--planning-dir",
        str(tmp_path),
        "--batch-size",
        "1",
    )
    assert len(prompts["prompt_files"]) == 1
    assert Path(prompts["prompt_files"][0]).exists()


def test_parallel_plan_parses_documented_dependency_graph_prose(tmp_path: Path) -> None:
    from test_resume_guidance import documented_detached_plan

    documented_detached_plan(tmp_path, "lean")
    sections = tmp_path / "sections"
    original = sections / "section-01-normalize.md"
    section_body = original.read_text()
    original.unlink()
    for name in ("section-01-foundation", "section-02-endpoints", "section-03-ui"):
        (sections / f"{name}.md").write_text(section_body.replace("section-01-normalize", name))
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-foundation\n"
        "section-02-endpoints\n"
        "section-03-ui\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n\n"
        "## Dependency Graph\n\n"
        "- section-02-endpoints depends on section-01-foundation.\n"
        "- `section-03-ui` depends on `section-02-endpoints`.\n"
        "\nExecution order: section-01-foundation, section-02-endpoints, section-03-ui. Parallel: no.\n"
    )

    parallel = run_cmd("parallel-plan", "--planning-dir", str(tmp_path))

    assert parallel["layers"] == [
        ["section-01-foundation"],
        ["section-02-endpoints"],
        ["section-03-ui"],
    ]


def test_parallel_plan_reports_unknown_dependency_tokens(tmp_path: Path) -> None:
    sections = tmp_path / "sections"
    sections.mkdir(parents=True)
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-foundation\n"
        "section-02-api\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n\n"
        "## Dependency Graph\n\n"
        "- section-02-api depends on section-99-missing.\n"
    )

    result = run_raw("parallel-plan", "--planning-dir", str(tmp_path))

    assert result.returncode != 0
    payload = json.loads(result.stdout)
    assert payload["unknown_dependencies"] == {"section-02-api": ["section-99-missing"]}
    assert payload["blocked_or_cyclic"] == ["section-02-api"]


def test_status_reports_plan_artifact_sequence(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("# Improve Forge\n\nMake operator workflows clearer.\n")
    run_cmd("plan-setup", "--file", str(spec), "--plugin-root", str(ROOT), "--flight", "off", "--for-detached")

    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "write the canonical implementation plan"
    assert status["plan_artifacts"]["research"] is None
    assert status["plan_artifacts"]["interview"] is None

    (tmp_path / "codex-plan.md").write_text("")
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "write the canonical implementation plan"

    (tmp_path / "codex-plan.md").write_text("# Plan\n\nREQ-001 implementation plan.\n")
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "review plan and record the verdict"

    reviews = tmp_path / "reviews"
    reviews.mkdir()
    (reviews / "codex.md").write_text("# Review\n\nPASS: no material findings.\n")
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "create concise sections/index.md"

    sections = tmp_path / "sections"
    sections.mkdir()
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-status\n"
        "END_MANIFEST -->\n\n"
        "# Sections\n"
    )
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "write missing concise section files"

    (sections / "section-01-status.md").write_text(
        "# section-01-status\n\nREQ-001 tests first; implement, verify, accept, and rollback.\n"
    )
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == "repair planning admission findings before implementation"
    assert status["admission"]["success"] is False

    from test_resume_guidance import documented_detached_plan

    documented_detached_plan(tmp_path, "lean")
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["next_action"] == f"run {load_zagrosi_module().policy.skill_ref('implement')}"


def test_status_exposes_plan_artifact_state(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("# Improve Forge\n\nExpose plan artifact state.\n")
    run_cmd("plan-setup", "--file", str(spec), "--plugin-root", str(ROOT), "--flight", "off", "--for-detached")
    (tmp_path / "codex-research.md").write_text("# Research\n\nVerified current state.\n")
    (tmp_path / "codex-plan.md").write_text("   ")

    status = run_cmd("status", "--path", str(tmp_path))

    assert status["files"]["zagrosi_plan_config"] == str(tmp_path / "zagrosi_plan_config.json")
    assert status["plan_artifacts"]["research"] == str(tmp_path / "codex-research.md")
    assert status["plan_artifacts"]["interview"] is None
    assert status["plan_artifacts"]["plan"] is None
    assert status["plan_artifacts"]["section_index"] is None
    assert status["section_progress"]["state"] == "no_index"


def test_status_directs_unfinished_scaffold_to_draft_completion(tmp_path: Path) -> None:
    spec = tmp_path / "spec.md"
    spec.write_text("Preserve existing errors while adding preview.\n")
    setup = run_cmd("plan-setup", "--file", str(spec), "--plugin-root", str(ROOT), "--flight", "off")
    before = {path: path.read_bytes() for path in (tmp_path / "sections").iterdir()}
    assert setup["scaffold"]["unfinished"] is True
    status = run_cmd("status", "--path", str(tmp_path))
    assert status["scaffold_unfinished"] is True
    assert status["next_action"] == "complete the draft plan: choose section boundaries, fill the contract, and record review"
    assert "admission" not in status
    assert {path: path.read_bytes() for path in before} == before
    resumed = run_cmd("plan-setup", "--file", str(spec), "--plugin-root", str(ROOT), "--flight", "off")
    assert resumed["scaffold"] == {"created": [], "unfinished": True}
    assert resumed["resume_label"] == "write_plan"


@pytest.mark.parametrize("case", ["repository root", "file in it", "loose plan files", "missing path"])
def test_status_fails_without_a_saved_run(tmp_path: Path, case: str) -> None:
    readme, loose, missing = tmp_path / "README.md", tmp_path / "loose", tmp_path / "docs/gone"
    readme.write_text("# Labels\n")
    save_run(tmp_path / "docs")  # A run saved below the root is not the root's.
    (loose / "implementation").mkdir(parents=True)
    for name in ("codex-plan.md", "implementation/nicodeen-progress.json"):
        (loose / name).write_text("{}")
    path, error = {"repository root": (tmp_path, f"No saved nicodeen run in {tmp_path}."),
                   "file in it": (readme, f"No saved nicodeen run in {tmp_path}."),
                   "loose plan files": (loose, f"No saved nicodeen run in {loose}."),
                   "missing path": (missing, f"{missing} does not exist.")}[case]
    result = run_raw("status", "--path", str(path))
    payload = json.loads(result.stdout)
    assert result.returncode == 1 and payload["success"] is False and payload["error"] == error
    assert load_zagrosi_module().policy.skill_ref("plan") in payload["next_action"]
    pretty = run_raw("--pretty", "status", "--path", str(path))
    assert pretty.returncode == 1 and "Status: FAIL" in pretty.stdout and error in pretty.stdout
    assert not missing.exists()


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("closed", [".", "plan", "plan/status.json"], ids=["above the run", "its folder", "its record"])
def test_status_names_the_run_it_cannot_read(tmp_path: Path, capsys, closed: str) -> None:
    forge, plan = load_zagrosi_module(), tmp_path / "above/plan"
    plan.mkdir(parents=True)
    (plan / "status.json").write_text('{"mode": "direct"}')
    locked = tmp_path / "above" / closed
    mode = locked.stat().st_mode
    locked.chmod(0)
    try:
        code = forge.status.status(argparse.Namespace(path=str(plan)))
    finally:
        locked.chmod(mode)
    payload = json.loads(capsys.readouterr().out)
    assert code == 1 and payload["success"] is False and "Permission denied" in payload["error"]


def assert_refused_unread(root: Path, command: str, name: str) -> None:
    """The command stops at the path it ends with, before its handler runs, with the reason the system gives."""
    path = root / name
    with pytest.raises(OSError) as system:
        os.stat(path)  # Raises for a loop on every system; a closed folder only refuses what it holds.
        os.lstat(path / "entry")
    result = run_raw(*command.split(), str(path), cwd=root)
    assert result.returncode == 1 and result.stdout, result.stderr
    assert json.loads(result.stdout) == {"success": False, "error_code": "planning-unreadable", "details": {},
                                         "error": f"Cannot read {path}: {system.value.strerror}."}


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command, name", [
    ("status --path", "closed"),
    ("status --path", "closed/plan"),
    ("resume --planning-dir", "closed"),
    ("traceability --planning-dir", "closed/plan"),
    # Closed, though the planning directory reads.
    ("lint-implementation-state --sections-dir", "plan/closed"),
    ("commit-message --section-file", "plan/closed/section-01-core.md"),
    ("preflight --phase implement --planning-dir plan --sections-dir", "closed/sections"),
])
def test_a_closed_planning_path_is_refused_with_its_cause(tmp_path: Path, command: str, name: str) -> None:
    closed = [tmp_path / "closed", tmp_path / "plan/closed"]
    for folder in closed:
        (folder / "plan").mkdir(parents=True)
        folder.chmod(0)
    try:
        assert_refused_unread(tmp_path, command, name)
    finally:
        for folder in closed:
            folder.chmod(0o755)


@pytest.mark.parametrize("command, name", [
    ("status --path", "loop"),
    ("traceability --planning-dir", "loop"),
    # Looping, though the planning directory reads.
    ("lint-implementation-state --sections-dir", "plan/loop"),
    ("extract-requirements --file", "plan/loop"),
    ("preflight --phase implement --planning-dir plan --sections-dir", "loop"),
])
def test_a_planning_path_that_loops_is_refused_with_its_cause(tmp_path: Path, command: str, name: str) -> None:
    (tmp_path / "plan").mkdir()
    link_to_itself(tmp_path / name)
    assert_refused_unread(tmp_path, command, name)


def cause_of(path: Path) -> str:
    """Why the system cannot look a path up, in its own words, which differ between systems."""
    with pytest.raises(OSError) as error:
        path.stat()
    return error.value.strerror


def assert_names_the_cause(root: Path, command: str, path: Path) -> str:
    """The command fails in JSON that names a path it cannot look up or read, with the reason the system gives: its
    error."""
    with pytest.raises(OSError) as system:
        path.stat()  # Reads a closed path itself, which only refuses to open.
        path.open("rb")
    result = run_raw(*command.split(), cwd=root)
    assert result.returncode == 1 and result.stdout, result.stderr
    payload = json.loads(result.stdout)
    assert payload["success"] is False and system.value.strerror in payload["error"], payload
    assert str(path) in payload["error"].replace("\\\\", "\\"), payload  # Python doubles backslashes in some errors.
    return payload["error"]


@pytest.mark.parametrize("path", ["loop", "loop/x", pytest.param("closed/x", marks=BOUND_BY_PERMISSIONS)])
@pytest.mark.parametrize("command", [
    "help --planning-dir {0}",
    "why {0}:1",
    "plan-diff --before {0} --after {0}",
    "workflow-options --spec-file {0}",
    "mutation-plan --target-dir . --file {0}",
    "rules check --planning-dir plan --stage plan --verdicts {0}",
    "team status --target-dir {0}",
    f"section-group create --planning-dir plan --sections {SECTION} --target-dir {{0}}",
    "implement-setup --sections-dir plan/sections --target-dir {0}",
    f"implement-record-section --sections-dir plan/sections --section {SECTION} --target-dir {{0}}",
    "debug-record --planning-dir plan --symptom x --target-dir {0} -- false",
    "provenance-record --planning-dir plan --target-dir {0}",
    "attest-build --planning-dir plan --target-dir {0}",
    "review-findings check --planning-dir plan --report review.md --target-dir {0}",
    f"journey-status --planning-dir plan --section {SECTION} --target-dir {{0}}",
    "prevention status --planning-dir plan --target-dir {0}",
    "install-codex --config {0} --dry-run",
    "route-model --role lookup --output {0}",
    "provider-review --provider codex --input {0} --output review.json",
    "features check --target-dir {0}",
    "outcomes preview --target-dir {0} --feature labels --request r1 --decision d1",
    "outcomes intake --target-dir {0} --events events.json",
    "properties status --target-dir {0} --report report.json",
])
def test_a_command_names_the_path_it_cannot_look_up(tmp_path: Path, command: str, path: str) -> None:
    git_out(tmp_path, "init", "-q")
    make_plan(tmp_path / "plan")
    (tmp_path / "closed").mkdir()
    link_to_itself(tmp_path / "loop")
    with unreadable(tmp_path / "closed"):
        assert_names_the_cause(tmp_path, command.format(path), tmp_path / path.split("/")[0])


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", [
    "doctor --plugin-root closed", "release-check --plugin-root closed", "eval-suite --examples-dir closed",
    "codebase-evidence --target-dir closed", "mutation-plan --target-dir closed", "lessons select --target-dir closed",
    "team init --target-dir closed --name solo",
])
def test_a_command_finds_nothing_missing_in_a_folder_it_cannot_open(tmp_path: Path, command: str) -> None:
    (tmp_path / "closed").mkdir()
    with unreadable(tmp_path / "closed"):
        assert_names_the_cause(tmp_path, command, tmp_path / "closed")


CAPTURE = ("implement-verify", "--planning-dir", "plan", "--target-dir", "app", "--source", "attestation", "--outcome",
           "passed", "--evidence", "Suite")


def ignore_advice(top: Path, line: str) -> str:
    """What a capture suggests for a closed folder Git does not track: a line that ignores exactly that folder."""
    return f"Make it readable, or have Git ignore the whole folder, such as with the line {line} in {top / '.gitignore'}."


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("git, lead", [(False, ""), (True, ""), (True, " lead é")])
def test_a_capture_names_a_folder_below_its_target_it_cannot_list(tmp_path: Path, git: bool, lead: str) -> None:
    """Taken for an empty folder, its files would go unbound by the receipt the capture writes."""
    if git:
        git_out(tmp_path, "init", "-q")  # Git names the folder from the top of the work tree, above the target.
    root = tmp_path / lead
    make_plan(root / "plan")
    closed = root / "app/closed"
    (closed / "sub").mkdir(parents=True)
    (closed / "sub/data.txt").write_text("v1\n", encoding="utf-8")
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", "app", "--flight", "off",
                   cwd=root).returncode == 0
    with unreadable(closed):
        error = assert_names_the_cause(root, " ".join(CAPTURE), closed)
    remedy = (ignore_advice(tmp_path, f"/{lead}/app/closed/".replace("//", "/")) if git else
              "Make it readable: nicodeen reads every folder of a target that Git does not list.")
    assert error.endswith(f"Permission denied: '{closed}'. {remedy}"), error
    assert not (root / "plan/implementation/verification/integration.json").exists()


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("pattern", ["pgdata/*", "pgdata/**", "pgdata/"])
def test_a_capture_says_how_to_leave_out_a_closed_folder_git_ignores(tmp_path: Path, pattern: str) -> None:
    """Git opens a folder whose contents alone it ignores, as a later rule may take some back, so one it cannot open,
    such as a database container's, stops the capture; a folder it ignores whole it never opens."""
    git_out(tmp_path, "init", "-q")
    make_plan(tmp_path / "plan")
    closed = tmp_path / "app/pgdata"
    closed.mkdir(parents=True)
    (closed / "base.db").write_bytes(b"\0")
    (tmp_path / "app/.gitignore").write_text(f"{pattern}\n", encoding="utf-8")
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", "app", "--flight", "off",
                   cwd=tmp_path).returncode == 0
    with unreadable(closed):
        result = run_raw(*CAPTURE, cwd=tmp_path)
    if pattern == "pgdata/":
        assert result.returncode == 0, result.stdout
        return
    error = json.loads(result.stdout)["error"]
    assert result.returncode == 1 and error.endswith(
        f"Permission denied: '{closed}'. {ignore_advice(tmp_path, '/app/pgdata/')}"), error


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("top, folder, line, kept", [
    ("app", "data", "/data/", "sub/data/kept.txt"), ("app", "#tmp", "/#tmp/", "sub/#tmp/kept.txt"),
    ("app", "!keep", "/!keep/", "sub/!keep/kept.txt"), ("app", "data[1]", "/data\\[1\\]/", "data1/kept.txt"),
    ("app", "d*?", "/d\\*\\?/", "dxy/kept.txt"), (".", "app/data", "/app/data/", "app/sub/data/kept.txt"),
    ("app/vendor/lib", "cache", "/cache/", "sub/cache/kept.txt")])
def test_the_suggested_ignore_line_leaves_out_that_folder_alone(tmp_path: Path, top: str, folder: str, line: str,
                                                                 kept: str) -> None:
    """Followed, the advice lets the capture pass. Anchored to the top of the work tree that names the folder, such as a
    nested repository's, and escaped, the line spares a namesake deeper down and a folder its name matches as a
    pattern."""
    (tmp_path / "app").mkdir()
    git_out(tmp_path if top == "." else tmp_path / "app", "init", "-q")
    make_plan(tmp_path / "plan")
    work = tmp_path / top
    closed = work / folder
    closed.mkdir(parents=True)
    (closed / "base.db").write_bytes(b"\0")
    (work / kept).parent.mkdir(parents=True, exist_ok=True)
    (work / kept).write_text("v1\n", encoding="utf-8")
    if top.count("/"):
        git_out(work, "init", "-q")
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", "app", "--flight", "off",
                   cwd=tmp_path).returncode == 0
    with unreadable(closed):
        error = json.loads(run_raw(*CAPTURE, cwd=tmp_path).stdout)["error"]
        assert error.endswith(f"Permission denied: '{closed}'. {ignore_advice(work, line)}"), error
        with (work / ".gitignore").open("a", encoding="utf-8") as ignored:
            ignored.write(f"{line}\n")
        result = run_raw(*CAPTURE, cwd=tmp_path)
    assert result.returncode == 0, result.stdout
    assert subprocess.run(["git", "check-ignore", "-q", "--no-index", kept], cwd=work).returncode == 1


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("namesake", [False, True])
def test_a_capture_names_a_closed_folder_git_names_otherwise(tmp_path: Path, namesake: bool) -> None:
    """Git writes a control character in a name as '?', so the folder it names is not there, or another one: its own
    words stand."""
    git_out(tmp_path, "init", "-q")
    make_plan(tmp_path / "plan")
    closed = tmp_path / "app/c\rd"
    closed.mkdir(parents=True)
    if namesake:
        (tmp_path / "app/c?d").mkdir()
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", "app", "--flight", "off",
                   cwd=tmp_path).returncode == 0
    with unreadable(closed):
        result = run_raw(*CAPTURE, cwd=tmp_path)
    error = json.loads(result.stdout)["error"]
    assert result.returncode == 1 and error.endswith(
        f"Git could not open app/c?d/ in the work tree at {tmp_path}: Permission denied."), error


def commit_all(repo: Path) -> None:
    git_out(repo, "add", "-A")
    git_out(repo, "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", "commit", "-qm", "Base")


def save_new_folder(root: Path) -> Path:
    """A repository with a plan and one source file, and in the folder returned, a file Git does not track yet."""
    git_out(root, "init", "-q")
    make_plan(root / "plan")
    (root / "a.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    commit_all(root)
    (root / "extra").mkdir()
    (root / "extra/b.py").write_text("from a import f\n", encoding="utf-8")
    return root / "extra"


SCOPE = f"patch-scope --section-file plan/sections/{SECTION}.md --repo ."


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", [
    SCOPE,
    "implementation-drift --planning-dir plan --repo .",
    "integrity-scan --planning-dir plan --target-dir . --base HEAD",
    "implement-setup --sections-dir plan/sections --target-dir . --flight off",
    "codebase-evidence --target-dir .",
])
def test_a_command_stops_at_a_folder_git_cannot_open(tmp_path: Path, command: str) -> None:
    """Git lists no file there, only warns and exits 0, so the command would answer for fewer files than there are."""
    closed = save_new_folder(tmp_path)
    before = saved_files(tmp_path / "plan")
    with unreadable(closed):
        error = assert_names_the_cause(tmp_path, command, closed)
    assert error.endswith(f"Permission denied: '{closed}'. Make it readable, or have Git ignore the whole folder, such as "
                          f"with the line /extra/ in {tmp_path / '.git/info/exclude'}."), error
    assert saved_files(tmp_path / "plan") == before


@BOUND_BY_PERMISSIONS
def test_a_command_names_the_ignore_file_that_counts_for_a_folder_git_cannot_open(tmp_path: Path) -> None:
    """A `.gitignore` that takes folders back, as an allow-list does, outranks the repository's own exclude file."""
    closed = save_new_folder(tmp_path)
    ignores = tmp_path / ".gitignore"
    ignores.write_text("*\n!*/\n!*.py\n", encoding="utf-8")
    command = "codebase-evidence --target-dir ."
    with unreadable(closed):
        error = assert_names_the_cause(tmp_path, command, closed)
        assert error.endswith(f"such as with the line /extra/ in {ignores}."), error
        ignores.write_text(f"{ignores.read_text(encoding='utf-8')}/extra/\n", encoding="utf-8")
        run_cmd(*command.split(), cwd=tmp_path)


@BOUND_BY_PERMISSIONS
def test_the_rules_of_a_change_stop_at_a_folder_git_cannot_open(tmp_path: Path) -> None:
    """The change they are selected for may hold a file there."""
    closed = save_new_folder(tmp_path)
    run_cmd("integrity-scan", "--planning-dir", "plan", "--target-dir", ".", "--base", "HEAD", cwd=tmp_path)
    with unreadable(closed):
        assert_names_the_cause(tmp_path, "rules select --target-dir . --planning-dir plan --stage finish", closed)


@BOUND_BY_PERMISSIONS
def test_impact_names_a_folder_git_cannot_open(tmp_path: Path) -> None:
    """A caller may be there. Impact still answers, and lists it with what else to check by hand."""
    closed = save_new_folder(tmp_path)
    with unreadable(closed):
        answer = run_cmd("impact", "--target-dir", ".", "--file", "a.py", "--symbol", "f", cwd=tmp_path)
    assert [gap for gap in answer["gaps"] if "folder" in gap] == [
        "Skipped folder: [Errno 13] Permission denied: 'extra'. Make it readable, or have Git ignore the whole folder, "
        "such as with the line /extra/ in .git/info/exclude."], answer


def add_repository(root: Path, name: str) -> Path:
    """A repository committed in the one at `root` as a submodule is, by its commit alone."""
    nested = root / name
    nested.mkdir(parents=True)
    git_out(nested, "init", "-q")
    (nested / "lib.py").write_text("v = 1\n", encoding="utf-8")
    commit_all(nested)
    git_out(root, "-c", "advice.addEmbeddedRepo=false", "add", name)
    commit_all(root)
    return nested


CHANGES = ["a new file", "a tracked file", "a submodule", "a new file in a submodule"]


def hide_change(root: Path, change: str) -> Path:
    """Make a change that Git's status shows, in the folder returned. Closed, the folder hides it. Only of new files
    does Git warn then: it ignores the folder of the tracked file whole, and says nothing of a submodule."""
    if change.endswith(" in a submodule"):
        return hide_change(add_repository(root, "vendor/lib"), change.removesuffix(" in a submodule"))
    if change == "a submodule":
        closed = add_repository(root, "vendor/lib")
    else:
        closed = root / "vault"
        closed.mkdir()
    if change == "a tracked file":
        (closed / "lib.py").write_text("v = 1\n", encoding="utf-8")
        with (root / ".gitignore").open("a", encoding="utf-8") as ignored:
            ignored.write("/vault/\n")
        git_out(root, "add", "-f", "vault/lib.py")
        commit_all(root)
    (closed / "lib.py").write_text("v = 2\n", encoding="utf-8")
    return closed


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("change, advice", [
    ("a tracked file", "."), ("a submodule", "."), ("a tracked file in a submodule", "."),
    ("a new file in a submodule", ", or have Git ignore the whole folder, such as with the line /vault/ in "
                                  "{}/vendor/lib/.git/info/exclude.")])
def test_a_command_stops_at_a_tracked_file_git_cannot_look_up(tmp_path: Path, change: str, advice: str) -> None:
    """`git diff` and `git status` pass over it, too, and exit 0. A submodule's new files count, as they do for the diff
    where the project asks for them."""
    save_new_folder(tmp_path)
    commit_all(tmp_path)
    closed = hide_change(tmp_path, change)
    with unreadable(closed):
        error = assert_names_the_cause(tmp_path, SCOPE, closed)
    assert error.endswith(f"Permission denied: '{closed}'. Make it readable{advice.format(tmp_path)}"), error


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", ["integrity-scan --planning-dir plan --target-dir . --base HEAD",
                                     "implement-setup --sections-dir plan/sections --target-dir . --flight off",
                                     "codebase-evidence --target-dir ."])
def test_a_link_in_place_of_a_tracked_folder_hides_nothing(tmp_path: Path, command: str) -> None:
    """Git follows no link to a file it tracks: it takes the file for deleted, wherever the link leads."""
    root = tmp_path / "root"
    (root / "data").mkdir(parents=True)
    (root / "data/x.csv").write_text("1\n", encoding="utf-8")
    save_new_folder(root)
    commit_all(root)
    shutil.rmtree(root / "data")
    (tmp_path / "closed").mkdir()
    (root / "data").symlink_to(tmp_path / "closed", target_is_directory=True)
    with unreadable(tmp_path / "closed"):
        run_cmd(*command.split(), cwd=root)


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", [SCOPE, "implementation-drift --planning-dir plan --repo ."])
@pytest.mark.parametrize("change", ["a tracked file", "a new file"])
def test_a_command_below_the_root_stops_at_a_tracked_file_git_cannot_look_up(tmp_path: Path, command: str,
                                                                             change: str) -> None:
    """Its diff names what changed in the whole repository, unlike its listing of new files."""
    git_out(tmp_path, "init", "-q")
    make_plan(tmp_path / "app/plan")
    commit_all(tmp_path)
    closed = hide_change(tmp_path, change)
    with unreadable(closed):
        if change == "a new file":
            run_cmd(*command.split(), cwd=tmp_path / "app")
        else:
            assert_names_the_cause(tmp_path / "app", command, closed)


def test_a_submodule_git_cannot_read_is_left_to_git(tmp_path: Path) -> None:
    """Its own error names the submodule, and a first setup goes on."""
    save_new_folder(tmp_path)
    nested = add_repository(tmp_path, "vendor/lib")
    (nested / ".git").rename(tmp_path / ".git/moved")
    (nested / ".git").write_text("gitdir: ../../.git/modules/gone\n", encoding="utf-8")
    result = run_raw(*SCOPE.split(), cwd=tmp_path)
    assert result.returncode == 1 and "vendor/lib" in json.loads(result.stdout)["error"], result.stdout
    run_cmd("implement-setup", "--sections-dir", "plan/sections", "--target-dir", ".", "--flight", "off", cwd=tmp_path)


def test_a_first_setup_says_that_git_cannot_list_the_tree(tmp_path: Path) -> None:
    """Git's status fails as well, which setup takes for a clean tree."""
    save_new_folder(tmp_path)
    (tmp_path / ".git/index").write_bytes(b"cut short")
    started = run_cmd("implement-setup", "--sections-dir", "plan/sections", "--target-dir", ".", "--flight", "off",
                      cwd=tmp_path)
    assert any(warning.startswith("Could not snapshot uncommitted edits (") for warning in started["warnings"]), started


def as_another_user(config: Path, *trusted: Path) -> dict[str, str]:
    """An environment in which Git takes every repository for someone else's and trusts `trusted` alone, by a `config`
    whose empty entry drops those the system's names, such as a CI runner's `*`."""
    entries = "".join(f"\tdirectory = {path}\n" for path in ("", *(folder.as_posix() for folder in trusted)))
    config.write_text(f"[safe]\n{entries}", encoding="utf-8")
    return {**os.environ, "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1", "GIT_CONFIG_GLOBAL": str(config)}


@BOUND_BY_PERMISSIONS
def test_a_command_stops_in_a_submodule_another_user_owns(tmp_path: Path) -> None:
    """Git vouches for the submodules of a repository it trusts, as its own status does."""
    repo = tmp_path / "repo"
    repo.mkdir()
    save_new_folder(repo)
    closed = hide_change(repo, "a new file in a submodule")
    with unreadable(closed):
        result = run_raw(*SCOPE.split(), cwd=repo, env=as_another_user(tmp_path / "config", repo))
    assert result.returncode == 1 and f"Permission denied: '{closed}'" in result.stdout, result.stdout


@BOUND_BY_PERMISSIONS
def test_evidence_stops_at_a_tracked_file_git_cannot_look_up(tmp_path: Path) -> None:
    """Git's listing names it without a warning, as it ignores the folder."""
    save_new_folder(tmp_path)
    closed = hide_change(tmp_path, "a tracked file")
    with unreadable(closed):
        assert_names_the_cause(tmp_path, "codebase-evidence --target-dir .", closed)


@BOUND_BY_PERMISSIONS
def test_evidence_outside_git_stops_at_a_folder_it_cannot_list(tmp_path: Path) -> None:
    (tmp_path / "app/tests").mkdir(parents=True)
    with unreadable(tmp_path / "app/tests"):
        assert_names_the_cause(tmp_path, "codebase-evidence --target-dir app", tmp_path / "app/tests")


@BOUND_BY_PERMISSIONS
def test_evidence_says_why_git_did_not_list_a_folder_it_cannot_list(tmp_path: Path) -> None:
    """Once it trusts the repository, Git passes over the folder, as it ignores it."""
    git_out(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("/pgdata/\n", encoding="utf-8")
    (tmp_path / "pgdata").mkdir()
    command = ["codebase-evidence", "--target-dir", "."]
    with unreadable(tmp_path / "pgdata"):
        run_cmd(*command, cwd=tmp_path)
        refused = run_raw(*command, cwd=tmp_path, env=as_another_user(tmp_path / ".git/trust"))
    error = json.loads(refused.stdout)["error"]
    assert f"Permission denied: '{tmp_path / 'pgdata'}'. Make it readable" in error, error
    assert "Git did not list it: fatal: detected dubious ownership" in error, error


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("target, git", [("scratch", True), ("scratch/app", True), ("scratch/app", False)])
def test_a_mutation_plan_stops_in_a_target_git_ignores_whole(tmp_path: Path, target: str, git: bool) -> None:
    """Git ignores every folder of it, so that tells nothing of the closed one, and one more line would change nothing.
    Nor would it outside Git."""
    if git:
        git_out(tmp_path, "init", "-q")
    (tmp_path / ".gitignore").write_text("scratch/\n", encoding="utf-8")
    closed = tmp_path / target / "web"
    closed.mkdir(parents=True)
    with unreadable(closed):
        error = assert_names_the_cause(tmp_path, f"mutation-plan --target-dir {target}", closed)
    assert error.endswith(f"'{closed}'. Make it readable. Or pass --file for each file to plan."), error


@BOUND_BY_PERMISSIONS
def test_a_mutation_plan_from_a_git_hook_reads_its_ignore_rules(tmp_path: Path) -> None:
    """A hook's GIT_DIR counts from the top of the work tree."""
    git_out(tmp_path, "init", "-q")
    (tmp_path / "app/pgdata").mkdir(parents=True)
    (tmp_path / "app/a.py").write_text("v = 1\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text("/app/pgdata/\n", encoding="utf-8")
    with unreadable(tmp_path / "app/pgdata"):
        run_cmd("mutation-plan", "--target-dir", ".", cwd=tmp_path, env={**os.environ, "GIT_DIR": ".git"})


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("folder, ignored", [("web", None), ("web", "web/*"), ("web", "web/"), ("planning", None),
                                             ("a*", "/a\\*/"), (".docker/postgres/data", "/.docker/"),
                                             ("web", "*\n!*/\n!*.py\n/web/")])
def test_a_mutation_plan_lists_every_folder_but_plans_and_those_git_ignores_whole(tmp_path: Path, folder: str,
                                                                                  ignored: str | None) -> None:
    """Such as a database container's: like Git's own listings, the inventory leaves it alone. Another may hold a
    package that lacks its tools."""
    git_out(tmp_path, "init", "-q")
    (tmp_path / "a.py").write_text("v = 1\n", encoding="utf-8")
    git_out(tmp_path, "add", "a.py")  # The pattern `a*` matches it, too.
    if ignored:
        (tmp_path / ".gitignore").write_text(f"{ignored}\n", encoding="utf-8")
    closed = tmp_path / folder
    closed.mkdir(parents=True)
    (closed / "b.ts").write_text("export const b = 1\n", encoding="utf-8")
    with unreadable(closed):
        if folder == "planning" or ignored and ignored.endswith("/"):
            assert run_cmd("mutation-plan", "--target-dir", ".", cwd=tmp_path)["ready"] is True
        else:
            error = assert_names_the_cause(tmp_path, "mutation-plan --target-dir .", closed)
            assert error.endswith(f"Make it readable, or have Git ignore the whole folder, such as with the line /web/ in "
                                  f"{tmp_path / '.git/info/exclude'}. Or pass --file for each file to plan."), error


@BOUND_BY_PERMISSIONS
def test_a_mutation_plan_passes_over_a_submodule_it_cannot_list(tmp_path: Path) -> None:
    """As it does over an open one, whose `.git` tells it apart."""
    save_new_folder(tmp_path)
    with unreadable(add_repository(tmp_path, "vendor/lib")):
        assert run_cmd("mutation-plan", "--target-dir", ".", cwd=tmp_path)["ready"] is True


@BOUND_BY_PERMISSIONS
def test_a_mutation_plan_never_asks_to_ignore_a_tracked_folder_it_cannot_list(tmp_path: Path) -> None:
    """Git would go on reading what it tracks there."""
    git_out(tmp_path, "init", "-q")
    (tmp_path / "web").mkdir()
    (tmp_path / "web/b.ts").write_text("export const b = 1\n", encoding="utf-8")
    git_out(tmp_path, "add", "web")
    with unreadable(tmp_path / "web"):
        error = assert_names_the_cause(tmp_path, "mutation-plan --target-dir .", tmp_path / "web")
    assert error.endswith("Make it readable. Or pass --file for each file to plan."), error


@BOUND_BY_PERMISSIONS
def test_help_names_a_folder_it_did_not_inspect(tmp_path: Path) -> None:
    """It answers all the same, with the packages it found."""
    (tmp_path / "a.py").write_text("v = 1\n", encoding="utf-8")
    (tmp_path / "web").mkdir()
    with unreadable(tmp_path / "web"):
        answer = run_cmd("help", "--target-dir", ".", "--topic", "verify", cwd=tmp_path)
    assert answer["warnings"] == [f"[Errno 13] Permission denied: '{tmp_path / 'web'}'"], answer
    assert [package["language"] for package in answer["packages"]] == ["python"], answer


@pytest.mark.parametrize("git", [False, True])
@pytest.mark.parametrize("file", [False, True])
def test_a_capture_names_a_target_that_is_gone(tmp_path: Path, git: bool, file: bool) -> None:
    """Gone, or a file in its place, the target needs no permission: the error is the system's alone."""
    if git:
        git_out(tmp_path, "init", "-q")
    make_plan(tmp_path / "plan")
    target = tmp_path / "app"
    target.mkdir()
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", "app", "--flight", "off",
                   cwd=tmp_path).returncode == 0
    target.rmdir()
    if file:
        target.write_text("v1\n", encoding="utf-8")
    with pytest.raises(OSError) as gone:
        os.scandir(target)
    result = run_raw(*CAPTURE, cwd=tmp_path)
    error = json.loads(result.stdout)["error"]
    assert result.returncode == 1 and error.endswith(f"{gone.value.strerror}: {str(target)!r}"), error


@pytest.fixture
def capture_root(tmp_path: Path) -> Iterator[Path]:
    # With an unreadable cwd, macOS can spend Git's whole timeout scanning the user's temp folder in getcwd.
    if sys.platform == "darwin":
        with tempfile.TemporaryDirectory(dir="/tmp") as folder:
            yield Path(folder).resolve()
    else:
        yield tmp_path


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("target", ["top", "top/app"])
def test_a_capture_names_a_target_it_can_enter_but_not_list(capture_root: Path, target: str) -> None:
    """Git names the target's own folder from the top of the work tree too, and the top itself '.'."""
    folder = capture_root / target
    folder.mkdir(parents=True)
    git_out(capture_root / "top", "init", "-q")
    (folder / "extra.txt").write_text("v1\n", encoding="utf-8")
    make_plan(capture_root / "plan")
    assert run_raw("implement-setup", "--sections-dir", "plan/sections", "--target-dir", target, "--flight", "off",
                   cwd=capture_root).returncode == 0
    with unreadable(folder, mode=0o311):
        result = run_raw(*CAPTURE[:4], target, *CAPTURE[5:], cwd=capture_root)
    error = json.loads(result.stdout)["error"]
    assert result.returncode == 1 and f"Permission denied: '{folder}'. Make it readable." in error, error


def test_team_commands_name_a_target_that_is_not_there(tmp_path: Path) -> None:
    result = run_raw("team", "init", "--target-dir", "missing", "--name", "solo", cwd=tmp_path)
    assert result.returncode == 1 and json.loads(result.stdout)["error"] == f"No folder is at {tmp_path / 'missing'}."


@BOUND_BY_PERMISSIONS
def test_team_commands_name_a_git_folder_they_cannot_open(tmp_path: Path) -> None:
    """Git itself takes the checkout for none, so only the folder tells why."""
    git_out(tmp_path, "init", "-q")
    git_out(tmp_path, "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "--allow-empty", "-qm", "Base")
    with unreadable(tmp_path / ".git"):
        assert_names_the_cause(tmp_path, "team init --target-dir . --name solo", tmp_path / ".git")


@pytest.mark.parametrize("damage", ["loop", pytest.param("closed", marks=BOUND_BY_PERMISSIONS)])
def test_score_names_a_plan_source_it_cannot_read_and_records_nothing(tmp_path: Path, damage: str) -> None:
    """Scored as a plan without its source, the run would enter a false score in its history."""
    spec = make_plan(tmp_path / "plan") / "spec.md"
    if damage == "loop":
        spec.unlink()
        link_to_itself(spec)
    with unreadable(*[spec] * (damage == "closed")):
        assert_names_the_cause(tmp_path, "score --planning-dir plan --write-history", spec)
    assert not (tmp_path / "plan/.nicodeen").exists()


def test_review_capabilities_name_plan_settings_that_hold_no_object(tmp_path: Path) -> None:
    settings = make_plan(tmp_path / "plan") / "zagrosi_plan_config.json"
    settings.write_text("[]")
    result = run_raw("review-capabilities", "--planning-dir", "plan", cwd=tmp_path)
    assert result.returncode == 1, result.stderr
    error = json.loads(result.stdout)["error"].replace("\\\\", "\\")
    assert error == f"[Errno 22] Planning configuration must be an object: '{settings}'", error


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", [
    "implement-setup --sections-dir plan/sections --target-dir {0}",
    "debug-record --planning-dir plan --symptom x --target-dir {0} -- false",
    "route-model --role lookup --output {0}/route.json",
    "provider-review --provider codex --input {0}/packet.md --output review.json",
])
@pytest.mark.parametrize("passed, cause", [
    ("closed/../repo", "closed/.."), ("spec.md/../repo", "spec.md/.."), ("linked", "linked"),
    ("linked-below-a-file", "linked-below-a-file"),
])
def test_a_command_looks_up_a_path_before_it_shortens_it(tmp_path: Path, command: str, passed: str, cause: str) -> None:
    """The system cannot follow `closed/../repo` or `spec.md/../repo`, though `repo` opens."""
    make_plan(tmp_path / "plan")
    (tmp_path / "spec.md").write_text("# Trim labels\n")
    for folder in ("closed", "repo"):
        (tmp_path / folder).mkdir()
    (tmp_path / "repo/packet.md").write_text("Check labels.\n")
    (tmp_path / "linked").symlink_to("closed/../repo")
    (tmp_path / "linked-below-a-file").symlink_to("spec.md/../repo")
    with unreadable(tmp_path / "closed"):
        assert_names_the_cause(tmp_path, command.format(passed), tmp_path / cause)


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", [
    "build-report --planning-dir {0}plan", "resume --planning-dir {0}plan",
    "section-group create --planning-dir {0}plan --sections section-01-normalize --pr 1",
    "attest-verify --statement {0}statement.json", "certificate build {0}statement.json",
    "update-check --config {0}config.toml",
])
def test_a_command_keeps_a_path_the_system_cannot_follow(tmp_path: Path, command: str) -> None:
    """These take a path by its text, so that its links stay in it."""
    git_out(tmp_path, "init", "-q")
    git_out(tmp_path, "-c", "user.name=a", "-c", "user.email=a@b.c", "commit", "--allow-empty", "-qm", "Base")
    make_plan(tmp_path / "plan")
    for name in ("statement.json", "config.toml"):
        (tmp_path / name).write_text("{}" if name.endswith("json") else "")
    (tmp_path / "closed").mkdir()
    with unreadable(tmp_path / "closed"):
        result = run_raw(*command.format("closed/../").split(), cwd=tmp_path)
    assert result.returncode == 1 and "Permission denied" in result.stdout, result.stdout or result.stderr
    assert str(tmp_path / "closed/..") in result.stdout, result.stdout


@pytest.mark.parametrize("target", ["loop", "loop/x", *(pytest.param(path, marks=BOUND_BY_PERMISSIONS)
                                                        for path in ("closed/x", "closed/../x"))])
def test_plan_setup_writes_no_draft_for_a_target_it_cannot_look_up(tmp_path: Path, target: str) -> None:
    """A retry would take the drafts for a plan someone wrote, which gets fewer defaults than a new one."""
    (tmp_path / "spec.md").write_text("# Trim labels\n")
    (tmp_path / "closed").mkdir()
    link_to_itself(tmp_path / "loop")
    with unreadable(tmp_path / "closed"):
        assert_names_the_cause(tmp_path, f"plan-setup --file spec.md --target-dir {target}",
                               tmp_path / target.split("/")[0])
    assert not (tmp_path / "sections").exists()


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("target, closed", [
    ("repo", "repo"), ("repo", "repo/.git"), ("repo/src", "repo/.git"), ("linked", "linked/.git"),
    ("linked", "repo/.git"), ("team", "team/.git")])
def test_plan_setup_writes_no_draft_for_a_repository_it_cannot_read(tmp_path: Path, target: str, closed: str) -> None:
    """Its sealed tests need Git, which takes a closed `.git` for none. A plan that seals none needs no Git."""
    (tmp_path / "spec.md").write_text("# Trim labels\n")
    (tmp_path / "repo/src").mkdir(parents=True)
    git_out(tmp_path, "init", "-q", *(["--separate-git-dir", "repo/.git", "linked"] if target == "linked" else
                                      [target.split("/")[0]]))
    if target == "team":
        (tmp_path / "team/.nicodeen").mkdir()
        (tmp_path / "team/.nicodeen/team.json").write_text("{}")
    command = ["plan-setup", "--file", "spec.md", "--target-dir", target, "--flight", "off"]
    with unreadable(tmp_path / closed):
        result = run_raw(*command, "--depth", "standard", cwd=tmp_path)
        assert result.returncode == 1 and result.stdout, result.stderr
        assert f"Permission denied: '{tmp_path / closed}" in json.loads(result.stdout)["error"], result.stdout
        assert not (tmp_path / "sections").exists()
        assert run_cmd(*command, "--depth", "standard", "--sealed-tests", "off", cwd=tmp_path)["success"] is True


@BOUND_BY_PERMISSIONS
def test_traceability_names_a_state_first_brief_it_cannot_look_up(tmp_path: Path) -> None:
    """No other spec stands in for it."""
    brief, moved = tmp_path / "spec.md", tmp_path / "closed/spec.md"
    brief.write_text("# Trim labels\n\n- REQ-001: Trim labels.\n")
    run_raw("plan-setup", "--file", "spec.md", "--state-first", cwd=tmp_path)  # Fails until its draft is filled in.
    assert json.loads((tmp_path / "status.json").read_text())["mode"] == "state-first"
    moved.parent.mkdir()
    brief.rename(moved)
    brief.symlink_to(moved)
    with unreadable(moved.parent):
        assert_names_the_cause(tmp_path, "traceability --planning-dir .", brief)


def test_why_names_a_planning_path_that_loops(tmp_path: Path) -> None:
    git_out(tmp_path, "init", "-q")
    link_to_itself(tmp_path / "loop")
    assert_names_the_cause(tmp_path, "why a.py:1 --planning-dir loop", tmp_path / "loop")


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("plan", ["closed/x", "closed/../x"])
def test_why_still_answers_beside_a_plan_closed_to_this_user(tmp_path: Path, plan: str) -> None:
    git_out(tmp_path, "init", "-q")
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "closed").mkdir()
    with unreadable(tmp_path / "closed"):
        answer = run_cmd("why", "a.py:1", "--planning-dir", plan, cwd=tmp_path)
    saved = tmp_path / plan / "implementation/provenance.json"
    assert answer["blame"]["status"] == "untracked"
    assert answer["warnings"] == [f"Cannot read {saved}: [Errno 13] Permission denied: '{saved}'"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command, path", [
    ("extract-requirements --file closed.md", "closed.md"),
    ("project-setup --file closed.md", "closed.md"),
    ("plan-setup --file closed.md", "closed.md"),
    ("preflight --phase plan --file closed.md", "closed.md"),
    ("workflow-options --spec-file closed.md", "closed.md"),
    ("help --planning-dir plan", "plan"),
    ("help --planning-dir plan", "plan/sections"),
    ("help --planning-dir recorded", "recorded/status.json"),
    ("hooks install --host claude --target-dir . --planning-dir recorded", "recorded/status.json"),
])
def test_a_command_names_the_closed_path_it_reads(tmp_path: Path, command: str, path: str) -> None:
    make_plan(tmp_path / "plan")
    (tmp_path / "recorded").mkdir()
    for record in ("closed.md", "recorded/status.json"):
        (tmp_path / record).touch()
    with unreadable(tmp_path / path):
        assert_names_the_cause(tmp_path, command, tmp_path / path)


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command, folder", [
    ("status --path plan", "sections"),
    ("status --path plan", "implementation"),
    ("status --path plan", ".zagrosi-project"),
    ("status --path plan", ".deep-project"),
    ("resume --planning-dir plan", "sections"),
    (f"implement-progress --planning-dir plan --section {SECTION} --stage red --command x --result y", "sections"),
    ("plan-setup --file plan/spec.md --sealed-tests off", "implementation"),
    ("plan-setup --file link.md --sealed-tests off", "implementation"),
    ("project-setup --planning-dir . --file link.md", "implementation"),
    ("preflight --phase implement --planning-dir . --sections-dir plan/sections", "implementation"),
    ("lint-review-integration --planning-dir plan", "reviews"),
    ("postflight --phase implement --planning-dir plan", "implementation/code_review"),
    ("postflight --phase implement --planning-dir plan", "implementation/verification"),
])
def test_a_command_stops_at_a_closed_folder_of_records(tmp_path: Path, command: str, folder: str) -> None:
    """From Python 3.14 on, lookups in it find nothing, so a command that went on could write as if none were saved."""
    plan = make_plan(tmp_path / "plan")
    (plan / folder).mkdir(parents=True, exist_ok=True)
    (tmp_path / "link.md").symlink_to(plan / "spec.md")
    assert_stops_at_a_closed_record(plan, folder, command.split())


def assert_stops_at_a_closed_record(plan: Path, record: str, command: list[str]) -> None:
    before = saved_files(plan)
    with unreadable(plan / record):
        result = run_raw(*command, cwd=plan.parent)
    assert saved_files(plan) == before
    assert json.loads(result.stdout) == {"success": False, "error_code": "planning-unreadable", "details": {},
                                         "error": f"Cannot read {plan / record}: Permission denied."}


def start_state_first_run(plan: Path) -> None:
    plan.mkdir()
    (plan / "spec.md").write_text("# Trim labels\n\n- REQ-001: Trim labels.\n")
    run_raw("plan-setup", "--file", "spec.md", "--state-first", cwd=plan)  # Fails until its draft is filled in.


def require_sealed_tests(plan: Path) -> None:
    (make_plan(plan) / "zagrosi_plan_config.json").write_text('{"sealed_tests": {"policy": "required"}}')


def dispute_its_section(plan: Path) -> None:
    run_cmd("implement-progress", "--planning-dir", str(make_plan(plan)), "--section", SECTION, "--stage", "disputed",
            "--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")


# What a command does that takes the record for a missing one.
UNSAFE = {
    "writes a second plan": (start_state_first_run, "status.json", ["plan-setup", "--file", "plan/spec.md"]),
    "skips required sealed tests": (require_sealed_tests, "zagrosi_plan_config.json",
                                    ["implement-setup", "--sections-dir", "plan/sections", "--target-dir", "."]),
    "completes a disputed section": (dispute_its_section, "implementation/nicodeen-progress.json", [
        "implement-record-section", "--sections-dir", "plan/sections", "--target-dir", ".", "--section", SECTION,
        "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation",
        "--verification", "pytest", *MANUAL_WAIVER, "--flight", "off"]),
}


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("make, record, command", UNSAFE.values(), ids=UNSAFE)
def test_a_command_stops_at_a_closed_record(
        tmp_path: Path, make: Callable, record: str, command: list[str]) -> None:
    """Another user's records are closed, such as those a container's root saved."""
    make(tmp_path / "plan")
    assert_stops_at_a_closed_record(tmp_path / "plan", record, command)


@pytest.mark.parametrize("removed", [False, True], ids=["makes", "removes"])
@pytest.mark.parametrize("name", ["implementation", "status.json"])
def test_a_record_that_another_command_makes_or_removes_meanwhile_stops_none(
        tmp_path: Path, monkeypatch, name: str, removed: bool) -> None:
    """Commands may run at once, so the record comes or goes right before each look at the plan in turn."""
    guard = load_zagrosi_module().command_guard
    for moment in count():
        record, looks = tmp_path / str(moment) / name, count()
        record.parent.mkdir()
        make, remove = (record.touch, record.unlink) if record.suffix else (record.mkdir, record.rmdir)
        if removed:
            make()

        def after(look: Callable, *args, **options) -> object:
            if next(looks) == moment:
                (remove if removed else make)()
            return look(*args, **options)

        with monkeypatch.context() as patch:
            for module, looking in ((os, "stat"), (os, "lstat"), (os, "scandir"), (io, "open")):
                patch.setattr(module, looking, partial(after, getattr(module, looking)))
            guard.check_records(record.parent)
        if next(looks) <= moment:
            break
    assert moment


@pytest.mark.parametrize("closed", [False, pytest.param(True, marks=BOUND_BY_PERMISSIONS)])
@pytest.mark.parametrize("name", ["plan.md", "codex-plan.md"])
def test_plan_setup_stops_at_a_plan_it_cannot_open(tmp_path: Path, name: str, closed: bool) -> None:
    """Taken for missing or for a scratch file, it would get a second plan beside it."""
    plan = tmp_path / "plan"
    plan.mkdir()
    (plan / "spec.md").write_text("# Trim labels\n\n- REQ-001: Trim labels.\n")
    (plan / name).touch() if closed else link_to_itself(plan / name)
    with unreadable(*[plan / name] * closed):
        result = run_raw("plan-setup", "--file", "plan/spec.md", cwd=tmp_path)
    answer = json.loads(result.stdout)
    assert answer["error_code"] == "planning-unreadable" and str(plan / name) in answer["error"], answer
    assert {path.name for path in plan.iterdir()} == {"spec.md", name}


def cut_short(path: Path) -> None:
    path.write_text(path.read_text()[:-2])


def empty(path: Path) -> None:
    path.write_text("")  # As an editor leaves it when the disk is full.


def save_as_utf_16(path: Path) -> None:
    path.write_text(path.read_text(), encoding="utf-16")  # As `>` does in Windows PowerShell 5.1.


def loop(path: Path) -> None:
    path.unlink()
    link_to_itself(path)


def given_reasons(result) -> str:
    answer = json.loads(result.stdout)
    reasons = [answer["error"], *(finding["message"] for finding in answer.get("diagnostics", []))]
    return " ".join(reasons).replace("\\\\", "\\")  # Python doubles backslashes in some errors.


@pytest.mark.parametrize("damage, cause", [
    (cut_short, "is not valid JSON"), (empty, "is not valid JSON"), (save_as_utf_16, "codec can't decode"), (loop, ""),
])
@pytest.mark.parametrize("make, record, command", UNSAFE.values(), ids=UNSAFE)
def test_a_command_stops_at_a_damaged_record(
        tmp_path: Path, make: Callable, record: str, command: list[str], damage: Callable, cause: str) -> None:
    plan = tmp_path / "plan"
    make(plan)
    damage(plan / record)
    before, result = saved_files(plan), run_raw(*command, cwd=tmp_path)
    assert saved_files(plan) == before
    assert result.returncode == 1 and result.stdout, result.stderr
    assert str(plan / record) in given_reasons(result) and cause in given_reasons(result), result.stdout


@pytest.mark.parametrize("command", [
    "parallel-plan --planning-dir plan", "next-section --planning-dir plan",
    "implement-setup --sections-dir plan/sections --target-dir . --flight off",
])
def test_a_command_offers_no_section_while_it_cannot_read_which_are_disputed(tmp_path: Path, command: str) -> None:
    plan = tmp_path / "plan"
    dispute_its_section(plan)
    progress = plan / "implementation/nicodeen-progress.json"
    cut_short(progress)
    before, result = saved_files(plan), run_raw(*command.split(), cwd=tmp_path)
    assert result.returncode == 1 and saved_files(plan) == before, result.stdout
    assert f"{progress} is not valid JSON" in given_reasons(result), result.stdout


@pytest.mark.parametrize("command", [
    "plan-setup --file plan/spec.md", "implement-setup --sections-dir plan/sections --target-dir .", "status --path plan",
    "preflight --phase plan --file plan/spec.md",
])
def test_a_command_refuses_plan_settings_that_hold_no_object(tmp_path: Path, command: str) -> None:
    """They may have required checks, such as sealed tests."""
    plan = make_plan(tmp_path / "plan")
    if "preflight" in command:
        shutil.rmtree(plan / "sections")  # Without a plan, it takes the depth from the settings.
    (plan / "zagrosi_plan_config.json").write_text("[]")
    before, result = saved_files(plan), run_raw(*command.split(), cwd=tmp_path)
    assert result.returncode == 1 and saved_files(plan) == before, result.stdout
    assert f"must be an object: '{plan / 'zagrosi_plan_config.json'}'" in given_reasons(result), result.stdout


@pytest.mark.parametrize("content, cause", [("[]", "must be an object: {}"), ("{", "{} is not valid JSON")])
def test_a_command_refuses_a_damaged_state_file(tmp_path: Path, content: str, cause: str) -> None:
    state = make_plan(tmp_path / "plan") / "implementation/zagrosi_implement_state.json"
    state.parent.mkdir()
    state.write_text(content)
    result = run_raw("score", "--planning-dir", "plan", cwd=tmp_path)
    assert result.returncode == 1 and result.stdout, result.stderr
    assert cause.format(state) in given_reasons(result), result.stdout


@BOUND_BY_PERMISSIONS
def test_a_closed_record_that_another_replaced_stops_nothing(tmp_path: Path) -> None:
    """A plan begun under nicodeen's older name may keep its old settings beside those in use."""
    plan = make_plan(tmp_path / "plan")
    (plan / "zagrosi_plan_config.json").write_text('{"depth_mode": "lean"}')
    (plan / "deep_plan_config.json").write_text("{}")
    with unreadable(plan / "deep_plan_config.json"):
        assert run_cmd("status", "--path", "plan", cwd=tmp_path)["success"] is True


@BOUND_BY_PERMISSIONS
def test_a_file_read_on_its_own_belongs_to_no_plan(tmp_path: Path) -> None:
    """Whatever the folders beside it are called, and whoever may read them."""
    (tmp_path / "artifact.bin").write_bytes(b"built")
    (tmp_path / "spec.md").write_text("# Trim labels\n")
    (tmp_path / "implementation").mkdir()
    with unreadable(tmp_path / "implementation"):
        result = run_raw("delivery", "artifact", "verify", "--receipt", "missing.json", "--file", "artifact.bin",
                         cwd=tmp_path)
        assert run_cmd("extract-requirements", "--file", "spec.md", cwd=tmp_path)["success"] is True
    assert "missing.json" in json.loads(result.stdout)["error"], result.stdout


@pytest.mark.parametrize("command, code", [
    ("attest-build --planning-dir plan", "not-git"), ("integrity-scan --planning-dir plan", "integrity-no-git"),
    ("certificate build statement.json", "not-git"), ("attest-verify --statement statement.json", "not-git"),
])
def test_a_command_keeps_its_own_code_for_a_target_that_loops(tmp_path: Path, command: str, code: str) -> None:
    make_plan(tmp_path / "plan")
    link_to_itself(tmp_path / "loop")
    result = run_raw(*command.split(), "--target-dir", "loop", cwd=tmp_path)
    answer = json.loads(result.stdout)
    assert answer["error_code"] == code and str(tmp_path / "loop") in answer["error"].replace("\\\\", "\\"), result.stdout


@pytest.mark.parametrize("make", [link_to_itself, pytest.param(Path.mkdir, marks=BOUND_BY_PERMISSIONS)],
                         ids=["looping", "closed"])
def test_a_unit_of_a_project_it_cannot_read_is_not_a_missing_one(tmp_path: Path, make: Callable) -> None:
    unit = tmp_path / "01-core"
    make(unit)
    (tmp_path / "project-manifest.md").write_text("<!-- SPLIT_MANIFEST\n01-core\nEND_MANIFEST -->\n")
    with unreadable(*([] if unit.is_symlink() else [unit])):
        action = run_cmd("status", "--path", str(tmp_path))["next_action"]
        for command in ("project-setup --brief Core", "project-create-dirs", "lint-project-manifest"):
            assert_names_the_cause(tmp_path, f"{command} --planning-dir .", unit)
    assert action.startswith("repair unit 01-core's records: ") and str(unit) in action.replace("\\\\", "\\")
    assert {path.name for path in tmp_path.iterdir()} == {"01-core", "project-manifest.md"}  # No brief or session.


def save_source(record: Path, source: str) -> None:
    """Name `source` as the requirements a project or a plan was set up from; the folder holds a copy of its own."""
    record.parent.mkdir(exist_ok=True)
    record.write_text(json.dumps({"initial_file": source}))


PROJECT_SOURCE = (write_compact_project_fixture, ".zagrosi-project/session.json")
PLAN_SOURCE = (write_lean_plan_fixture, "zagrosi_plan_config.json")


@pytest.mark.parametrize("folder", ["loop", pytest.param("closed", marks=BOUND_BY_PERMISSIONS)])
@pytest.mark.parametrize("write, record, commands", [
    (*PROJECT_SOURCE, ("status --path", "traceability --planning-dir", "lint-project-manifest --planning-dir")),
    (*PLAN_SOURCE, ("status --path", "traceability --planning-dir")),
], ids=["project", "plan"])
def test_a_saved_source_it_cannot_look_up_reads_as_a_missing_one(
        tmp_path: Path, write: Callable, record: str, commands: tuple, folder: str) -> None:
    """Another user, such as a container's root, may have saved the path."""
    saved = write(tmp_path / "saved")
    (tmp_path / "closed").mkdir()
    link_to_itself(tmp_path / "loop")
    answers = []
    for name in ("missing", folder):
        save_source(saved / record, str(tmp_path / name / "requirements.md"))
        with unreadable(tmp_path / "closed"):
            answers.append([run_raw(*command.split(), str(saved)).stdout for command in commands])
    assert answers[0] == answers[1] and "REQ-001" in "".join(answers[0]), answers[1]


@UNKNOWN_HOME
@pytest.mark.parametrize("write, record, command", [
    (*PROJECT_SOURCE, "status --path"),
    (*PLAN_SOURCE, "traceability --planning-dir"),
    (partial(make_plan, depth="standard"), PLAN_SOURCE[1], "status --path"),
], ids=["project", "plan", "standard plan"])
def test_a_command_names_a_saved_source_in_an_unknown_users_home(
        tmp_path: Path, write: Callable, record: str, command: str) -> None:
    saved, source = write(tmp_path / "saved"), "~no-such-user/requirements.md"
    save_source(saved / record, source)
    result = run_raw(*command.split(), str(saved))
    assert result.returncode == 1 and result.stdout, result.stderr
    assert json.loads(result.stdout)["error"] == f"No home folder is known for {source}."


@BOUND_BY_PERMISSIONS
def test_project_setup_reuses_a_readable_source_beside_one_it_cannot_look_up(tmp_path: Path) -> None:
    save_source(tmp_path / ".zagrosi-project/session.json", str(tmp_path / "closed/requirements.md"))
    save_source(tmp_path / ".deep-project/session.json", str(tmp_path / "requirements.md"))
    (tmp_path / "requirements.md").write_text("# Labels\n")
    (tmp_path / "closed").mkdir()
    with unreadable(tmp_path / "closed"):
        answer = run_cmd("project-setup", "--brief", "Trim labels", cwd=tmp_path)
    assert answer["initial_file"] == str(tmp_path / "requirements.md")


@BOUND_BY_PERMISSIONS
def test_project_setup_names_the_source_its_only_session_names_but_cannot_look_up(tmp_path: Path) -> None:
    """Taken for a missing one, it would set up from a new brief each run, beside the one the session names."""
    source = tmp_path / "closed/requirements.md"
    save_source(tmp_path / ".zagrosi-project/session.json", str(source))
    source.parent.mkdir()
    source.write_text("# Labels\n")
    with unreadable(source.parent):
        assert_names_the_cause(tmp_path, "project-setup --brief Trim", source)
    assert sorted(path.name for path in tmp_path.iterdir()) == [".zagrosi-project", "closed"]


def test_a_project_session_names_its_source_from_the_project(tmp_path: Path) -> None:
    for folder in (tmp_path, tmp_path / "project"):
        folder.mkdir(exist_ok=True)
        (folder / "requirements.md").write_text(f"# {folder.name}\n")
    save_source(tmp_path / "project/.deep-project/session.json", "requirements.md")
    answer = run_cmd("project-setup", "--planning-dir", "project", "--brief", "Trim labels", cwd=tmp_path)
    assert answer["initial_file"] == str(tmp_path / "project/requirements.md")


def test_status_reads_a_project_beside_a_legacy_session_that_loops(tmp_path: Path) -> None:
    project = write_compact_project_fixture(tmp_path / "project")
    save_source(project / ".zagrosi-project/session.json", "requirements.md")
    (project / ".deep-project").mkdir()
    link_to_itself(project / ".deep-project/session.json")
    assert run_cmd("status", "--path", str(project))["success"] is True


def test_project_setup_names_the_cause_its_session_cannot_be_read(tmp_path: Path) -> None:
    session = tmp_path / ".zagrosi-project/session.json"
    session.parent.mkdir()
    link_to_itself(session)
    (tmp_path / "requirements.md").write_text("# Trim labels\n")
    assert_names_the_cause(tmp_path, "project-setup --file requirements.md", session)


def test_the_folder_of_prepared_plans_holds_no_run(tmp_path: Path) -> None:
    git_out(tmp_path, "init", "-q")
    (tmp_path / ".git/forge-plans").mkdir()
    result = run_raw("status", "--path", str(tmp_path / ".git/forge-plans"))
    assert result.returncode == 1 and json.loads(result.stdout)["error_code"] == "no-forge-run", result.stdout


def test_an_error_no_path_caused_keeps_its_traceback(monkeypatch: pytest.MonkeyPatch) -> None:
    forge = load_zagrosi_module()

    def broken(_: argparse.Namespace) -> int:
        raise RuntimeError("a bug in the helper")

    monkeypatch.setattr(forge.status, "status", broken)
    with pytest.raises(RuntimeError, match="a bug in the helper"):
        forge.entrypoint.main(["status", "--path", "."])


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("records", [".zagrosi-project", "implementation"])
def test_project_setup_saves_no_brief_beside_records_it_cannot_read(tmp_path: Path, records: str) -> None:
    closed = tmp_path / records
    closed.mkdir()
    with unreadable(closed):
        result = run_raw("project-setup", "--brief", "Trim labels", cwd=tmp_path)
    answer = json.loads(result.stdout)
    assert answer["error_code"] == "planning-unreadable" and f"{closed}: Permission denied" in answer["error"], answer
    assert list(tmp_path.iterdir()) == [closed]


@BOUND_BY_PERMISSIONS
def test_help_lists_the_plans_beside_folders_it_cannot_read(tmp_path: Path) -> None:
    own, plan, root = tmp_path / "sections", tmp_path / "planning/closed", tmp_path / "plans"
    for folder in (own, plan, root):
        folder.mkdir(parents=True)
    # Help lists a plan by the records it can read.
    saved, direct = save_run(tmp_path / "planning/readable"), tmp_path / "planning/readable-direct"
    (saved / "status.json").touch()
    (direct / "sections").mkdir(parents=True)
    (direct / "status.json").write_text('{"mode": "direct"}')
    (tmp_path / "planning/linked").symlink_to(root / "elsewhere")
    with unreadable(own, plan, root, saved / "status.json", direct / "sections"):
        answer = run_cmd("help", "--target-dir", str(tmp_path))
    assert [found["planning_dir"] for found in answer["plans"]] == [str(saved), str(direct)]
    assert answer["warnings"] == [f"[Errno 13] Permission denied: '{path}'"
                                  for path in (own / "index.md", plan / "status.json", root / "status.json", root)]


@pytest.mark.parametrize("damage", [empty, save_as_utf_16])
def test_help_lists_the_plans_beside_a_damaged_one(tmp_path: Path, damage: Callable) -> None:
    status = tmp_path / "planning/damaged/status.json"
    status.parent.mkdir(parents=True)
    saved = save_run(tmp_path / "planning/readable")
    status.write_text('{"mode": "direct"}')
    damage(status)
    answer = run_cmd("help", "--target-dir", str(tmp_path))
    assert [found["planning_dir"] for found in answer["plans"]] == [str(saved)]
    assert len(answer["warnings"]) == 1 and str(status) in answer["warnings"][0], answer
    result = run_raw("help", "--target-dir", str(tmp_path), "--planning-dir", str(status.parent))
    assert result.returncode == 1 and json.loads(result.stdout)["error"] == answer["warnings"][0], result.stdout


@BOUND_BY_PERMISSIONS
def test_help_lists_a_plan_whose_folder_cannot_be_listed(tmp_path: Path) -> None:
    plan = save_run(tmp_path / "planning")
    with unreadable(plan, mode=0o300):  # Its records open by name.
        answer = run_cmd("help", "--target-dir", str(tmp_path))
    assert [found["planning_dir"] for found in answer["plans"]] == [str(plan)]
    assert answer["warnings"] == [f"[Errno 13] Permission denied: '{plan}'"]


@BOUND_BY_PERMISSIONS
def test_help_names_a_plan_it_can_list_but_not_look_up(tmp_path: Path) -> None:
    root, plan = tmp_path / "plans", tmp_path / "plans/labels"
    plan.mkdir(parents=True)
    with unreadable(root, mode=0o600):
        answer = run_cmd("help", "--target-dir", str(tmp_path))
    assert answer["warnings"] == [f"[Errno 13] Permission denied: '{path}'" for path in (root / "status.json", plan)]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("target, record", [("repo", ".nicodeen/team.json"), ("repo", ".git/forge-team/state.json"),
                                            ("worktree", ".git/forge-team/state.json")])
def test_team_status_does_not_take_a_closed_folder_for_no_team(tmp_path: Path, target: str, record: str) -> None:
    git_out(tmp_path, "init", "-q", "repo")
    closed = tmp_path / "repo" / record
    closed.parent.mkdir()
    (tmp_path / "worktree").mkdir()
    (tmp_path / "worktree/.git").write_text("gitdir: ../repo/.git\n")
    with unreadable(closed.parent):
        result = run_raw("team", "status", "--target-dir", target, cwd=tmp_path)
    payload = json.loads(result.stdout)
    assert result.returncode == 1 and payload["status"] == "unavailable"
    assert payload["error"] == f"[Errno 13] Permission denied: '{closed}'"


@pytest.mark.parametrize("target", ["loop", pytest.param("closed/x", marks=BOUND_BY_PERMISSIONS)])
def test_status_reads_a_plan_whose_saved_target_it_cannot_look_up(tmp_path: Path, target: str) -> None:
    plan = make_plan(tmp_path / "plan")
    (plan / "implementation").mkdir()
    (plan / "implementation/zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(tmp_path / target)}))
    (tmp_path / "closed").mkdir()
    link_to_itself(tmp_path / "loop")
    (tmp_path / "elsewhere").mkdir()
    with unreadable(tmp_path / "closed"):
        assert run_cmd("status", "--path", str(plan))["section_progress"]["state"] == "complete"
        run_cmd("debug-record", "--planning-dir", str(plan), "--target-dir", str(tmp_path / "elsewhere"), "--symptom",
                "Totals are 0", "--allowance-seconds", "60", "--", sys.executable, "-c", "raise SystemExit(3)")
    account = json.loads((plan / "implementation/verification/allowance.json").read_text())
    assert account["target_dir"] == str(tmp_path / target)  # The plan's own, not where this capture ran.


@pytest.mark.parametrize("name", ["loop.md", "codex-evidence.md", pytest.param("closed/x.md", marks=BOUND_BY_PERMISSIONS)])
def test_status_reads_a_run_whose_linked_contract_it_cannot_look_up(tmp_path: Path, name: str) -> None:
    plan = new_repository(tmp_path / "repo") / PLAN
    section, linked = plan / "sections" / f"{SECTION}.md", plan / name
    (plan / "closed").mkdir()
    linked.write_text("Labels stay short.\n")
    section.write_text(f"{section.read_text()}\nKeep [the limits](../{name}).\n")
    record_section(load_zagrosi_module(), tmp_path / "repo")
    if linked.parent == plan:
        linked.unlink()
        link_to_itself(linked)
    with unreadable(plan / "closed"):
        status = run_cmd("status", "--path", str(plan))
        action, cause = status["next_action"], cause_of(linked)
        assert_names_the_cause(tmp_path, f"implementation-packet --planning-dir repo/{PLAN} --section {SECTION}", linked)
    # Saved progress needs no repair: restoring the file it cannot read settles the section.
    assert status["success"] is True and action.startswith("restore an unreadable record. "), action
    assert cause in action and str(linked) in action.replace("\\\\", "\\"), action


@UNKNOWN_HOME
@pytest.mark.parametrize("command", [
    "status --path",
    "help --planning-dir",
    "team status --target-dir",
    "hooks install --host claude --target-dir . --planning-dir",
    "rules check --planning-dir plan --stage plan --verdicts",
])
def test_a_command_names_a_path_in_an_unknown_users_home(tmp_path: Path, command: str) -> None:
    (tmp_path / "plan").mkdir()
    path = "~no-such-user/plan"
    result = run_raw(*command.split(), path, cwd=tmp_path)
    assert result.returncode == 1 and result.stdout, result.stderr
    assert json.loads(result.stdout)["error"] == f"No home folder is known for {path}."


@UNKNOWN_HOME
@pytest.mark.parametrize("variable, command", [
    ("CODEX_HOME", "install-codex --dry-run"), ("CODEX_HOME", "update-check"),
    ("CLAUDE_CONFIG_DIR", "hooks self-test --host claude"), ("CLAUDE_CODE_PLUGIN_CACHE_DIR", "update-check"),
])
def test_a_command_names_a_host_folder_in_an_unknown_users_home(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, variable: str, command: str) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv(variable, "~no-such-user/host")
    result = run_raw(*command.split())
    assert result.returncode == 1 and result.stdout, result.stderr
    assert json.loads(result.stdout)["error"] == "No home folder is known for ~no-such-user/host."


@pytest.mark.parametrize("state_first", [False, True])
def test_a_plan_kept_in_a_folder_named_implementation_is_its_own(tmp_path: Path, state_first: bool) -> None:
    """A plan keeps its implementation records in a folder of that name."""
    plan = tmp_path / "plans/implementation"
    plan.mkdir(parents=True)
    (plan / "spec.md").write_text("# Trim labels\n\n- REQ-001: Trim labels.\n")
    run_raw("plan-setup", "--file", "spec.md", *["--state-first"] * state_first, cwd=plan)
    for command in ("status --path", "resume --planning-dir"):
        assert Path(run_cmd(*command.split(), str(plan), cwd=tmp_path)["planning_dir"]) == plan


@pytest.mark.parametrize("record", [".zagrosi-project/session.json", "zagrosi_plan_config.json", "sections/index.md",
                                    "implementation/zagrosi_implement_state.json"])
def test_status_reads_a_folder_holding_one_record(tmp_path: Path, record: str) -> None:
    saved = tmp_path / record
    saved.parent.mkdir(exist_ok=True)
    saved.write_text("{}")
    assert run_cmd("status", "--path", str(tmp_path))["success"] is True


def test_project_preflight_checks_status_once_a_session_is_saved(tmp_path: Path) -> None:
    requirements = tmp_path / "requirements.md"
    requirements.write_text("# Labels\n\nTrim labels.\n")

    def gates() -> dict[str, bool]:
        report = run_cmd("preflight", "--phase", "project", "--file", str(requirements))
        return {gate["name"]: gate["success"] for gate in report["gates"]}

    assert gates() == {"requirements-file": True, "doctor": True}
    run_cmd("project-setup", "--file", str(requirements))
    assert gates() == {"requirements-file": True, "doctor": True, "status": True}


def test_commands_catalog_outputs_grouped_json_and_pretty_text() -> None:
    catalog = run_cmd("commands")

    required = {"project-setup", "plan-setup", "implement-setup", "status", "codebase-evidence", "eval-suite", "release-check"}
    by_name = {entry["name"]: entry for entry in catalog["commands"]}
    assert required <= set(by_name)
    for name in required:
        entry = by_name[name]
        assert entry["phase"]
        assert entry["summary"]
        assert "aliases" not in entry
        assert "examples" not in entry
    assert len(json.dumps(catalog)) < 77 * len(catalog["commands"])  # Agents read it whole: one short line each.

    verbose = run_cmd("commands", "--verbose")
    verbose_by_name = {entry["name"]: entry for entry in verbose["commands"]}
    for name in required:
        assert isinstance(verbose_by_name[name]["aliases"], list)
    assert verbose["examples_start_with"].endswith(f'"{ROOT / "scripts/zagrosi_skills.py"}"')
    parser = load_zagrosi_module().cli.build_parser()
    for example in (example for entry in verbose["commands"] for example in entry["examples"]):
        words = shlex.split(example)
        assert "--help" not in words and parser.parse_args([word for word in words if word != "--pretty"]), example

    plan_catalog = run_cmd("commands", "--phase", "plan")
    assert plan_catalog["commands"]
    assert {entry["phase"] for entry in plan_catalog["commands"]} <= {"plan", "all", "quality", "utility"}

    pretty = run_text("commands", "--pretty")
    assert "PLAN" in pretty.upper()
    assert "status" in pretty
    assert "codebase-evidence" in pretty


def test_command_catalog_matches_parser_aliases() -> None:
    catalog = run_cmd("commands", "--verbose")
    entries = catalog["commands"]
    names = {entry["name"] for entry in entries}
    aliases = {alias for entry in entries for alias in entry["aliases"]}

    assert {"project-setup", "plan-setup", "implement-setup", "status", "doctor", "eval-suite", "release-check"} <= names
    assert {
        "project",
        "plan",
        "implement",
        "install",
        "deep-project-setup",
        "deep-plan-setup",
        "deep-implement-setup",
    } <= aliases

    help_text = run_text("--help")
    assert all(name in help_text for name in names | aliases)


def test_codebase_evidence_includes_forge_surface_without_cache_noise(tmp_path: Path) -> None:
    planning = tmp_path / "planning"
    planning.mkdir()
    target = tmp_path / "target"
    included = (
        "scripts/zagrosi_skills.py", "skills/plan/SKILL.md",
        ".codex-plugin/plugin.json", ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json",
        ".github/workflows/validate.yml", "examples/evals/suite.json",
    )
    for name in included:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((ROOT / name).read_bytes())
    for name in (".git/internal.py", ".venv/library.py", "__pycache__/cached.py", ".codex/plugins/cache/plugin.py"):
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text("cache noise\n")

    evidence = run_cmd("codebase-evidence", "--target-dir", str(target), "--planning-dir", str(planning), "--write")

    assert evidence["source_files"] == ["scripts/zagrosi_skills.py"]
    assert evidence["truncated"]["source_files"] == 0
    assert "skills/plan/SKILL.md" in evidence["skill_files"]
    assert ".codex-plugin/plugin.json" in evidence["plugin_metadata"]
    assert ".claude-plugin/plugin.json" in evidence["plugin_metadata"]
    assert ".claude-plugin/marketplace.json" in evidence["plugin_metadata"]
    assert ".github/workflows/validate.yml" in evidence["ci_files"]
    assert "examples/evals/suite.json" in evidence["example_files"]

    grouped_paths = [
        path
        for key in ("runtime_files", "test_files", "source_files", "skill_files", "plugin_metadata", "ci_files", "example_files")
        for path in evidence[key]
    ]
    assert not any(".git/" in path or ".venv/" in path or "__pycache__/" in path for path in grouped_paths)
    assert not any(".codex/plugins/cache" in path for path in grouped_paths)

    written = Path(evidence["output"]).read_text()
    assert "Source Files" in written
    assert "Skills" in written
    assert "Assumptions / Open Questions" in written

    earlier_sources = [f"aaa/module_{index:02}.py" for index in range(80)]
    for name in earlier_sources:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text("")
    bounded = run_cmd("codebase-evidence", "--target-dir", str(target))
    assert bounded["source_files"] == earlier_sources
    assert bounded["truncated"]["source_files"] == 1


def test_lint_evidence_accepts_expanded_codebase_evidence(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / "pyproject.toml").write_text("[project]\nname = 'fixture'\n")
    (target / "scripts").mkdir()
    (target / "scripts" / "tool.py").write_text("print('fixture')\n")
    (target / "tests").mkdir()
    (target / "tests" / "test_tool.py").write_text("def test_tool():\n    assert True\n")

    planning = tmp_path / "planning"
    planning.mkdir()
    run_cmd("codebase-evidence", "--target-dir", str(target), "--planning-dir", str(planning), "--write")
    (planning / "codex-plan.md").write_text(
        "# Plan\n\n"
        "REQ-006: Current state verified with `uv run pytest`; see `codex-evidence.md` for existing files.\n"
        "Assumption: no open question blocks evidence linting.\n"
    )

    evidence = run_cmd("lint-evidence", "--planning-dir", str(planning), "--strict")

    assert evidence["success"] is True
    assert evidence["file_count"] >= 3
    assert "codex-evidence.md" in evidence["artifacts"]


def test_quality_commands_are_discoverable():
    listing = {row["name"] for row in run_cmd("commands", "--verbose")["commands"]}
    for command in ("features", "properties", "prevention", "outcomes"):
        assert command in listing
        assert command in run_text(command, "--help")
