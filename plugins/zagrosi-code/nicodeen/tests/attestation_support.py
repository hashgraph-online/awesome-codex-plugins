"""Finished nicodeen runs in throwaway Git repositories, recorded with the real helpers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from forge_test_helpers import ROOT, declare_test_command
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan

PLAN = "planning/feature"
SECOND = "section-02-consumer"
STATEMENT = f".nicodeen/evidence/{PLAN}.intoto.json"
RULINGS = "Whole-change rulings: test-model: No findings."
LATER = "2999-01-01T00:00:00+00:00"
# Every capture runs the plan's declared test_command, as integration must; the exit code comes from the environment.
CHECK = (sys.executable, "-c", "import os; raise SystemExit(int(os.environ['NICODEEN_TEST_EXIT']))")
# A section recorded without a red run waives it: the fixture changes only settings.
WAIVER = ("config", "Fixture settings only")


def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def run(runtime, *args: str) -> tuple[int, dict]:
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        code = runtime.entrypoint.main(list(args))
    return code, json.loads(buffer.getvalue())


def fixture_git_env() -> dict[str, str]:
    """A hook can pass its own repository or config file to the test process."""
    redirects = {"GIT_CONFIG", "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                 "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX"}
    return {key: value for key, value in os.environ.items() if key not in redirects}


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo, env=fixture_git_env(), capture_output=True, text=True)
    assert result.returncode == 0, f"git {' '.join(args)} exited {result.returncode}: {result.stderr}"
    return result.stdout.strip()


def commit(repo: Path, message: str = "change") -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


@contextmanager
def read_only_git(repo: Path) -> Iterator[None]:
    """Keep Git's own folder as it is, as Codex's sandbox does."""
    # Background maintenance can remove a lock between the directory walk and stat.
    assert [git(repo, "config", "--local", key) for key in ("maintenance.auto", "gc.auto")] == ["false", "0"]
    modes = {path: path.stat().st_mode for path in (repo / ".git", *(repo / ".git").rglob("*"))}
    for path, mode in modes.items():
        path.chmod(mode & ~0o222)
    try:
        yield
    finally:
        for path, mode in modes.items():
            path.chmod(mode)


def init_quiet_git(repo: Path, *init_args: str) -> None:
    """Keep background maintenance from changing .git while tests copy it or make it read-only."""
    git(repo, "init", "-q", *init_args)
    git(repo, "config", "maintenance.auto", "false")
    git(repo, "config", "gc.auto", "0")


def new_repository(repo: Path, *, ignore: str = "") -> Path:
    """A Git work tree holding one source file and a compact single-section plan; `ignore` fills .gitignore."""
    repo.mkdir(parents=True)
    init_quiet_git(repo)
    git(repo, "config", "user.email", "nicodeen@example.test")
    git(repo, "config", "user.name", "nicodeen tests")
    git(repo, "config", "commit.gpgsign", "false")
    git(repo, "config", "core.autocrlf", "false")  # Records keep the bytes they were written with.
    git(repo, "config", "core.longpaths", "true")  # Receipt archives pass Windows' 260-character limit in pytest's tmp.
    (repo / "source.py").write_text("value = 1\n")
    if ignore:
        (repo / ".gitignore").write_text(ignore)
    make_plan(repo / PLAN)
    declare_test_command(repo / PLAN, *CHECK)
    commit(repo, "plan")
    return repo


def check(runtime, repo: Path, code: int, *section: str) -> dict:
    os.environ["NICODEEN_TEST_EXIT"] = str(code)
    try:
        result = run(runtime, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo),
                     *section, "--", *CHECK)[1]
    finally:
        del os.environ["NICODEEN_TEST_EXIT"]
    assert result["exit_code"] == code, result
    return result


def declare_red(runtime, repo: Path, command: str, section: str = SECTION) -> None:
    run(runtime, "implement-progress", "--planning-dir", str(repo / PLAN), "--section", section, "--stage", "red",
        "--command", command, "--result", "1 failed")


def add_section(repo: Path, name: str = SECOND) -> None:
    """Give the plan a second section beside a physical plan file, the shape in which lean runs defer reviews."""
    planning = repo / PLAN
    index, first = planning / "sections/index.md", planning / "sections" / f"{SECTION}.md"
    marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
    (planning / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + first.read_text())
    index.write_text(rest.replace("END_MANIFEST", f"{name}\nEND_MANIFEST"))
    (planning / "sections" / f"{name}.md").write_text(first.read_text().replace(SECTION, name))
    commit(repo, "second section")


def record_section(runtime, repo: Path, *, red: bool = True, section: str = SECTION, review: str = "pass") -> None:
    """Red first (captured and declared), then the change, then green and the section record.

    Without `red`, the green alone, recorded with WAIVER."""
    if red:
        check(runtime, repo, 1, "--section", section)
        declare_red(runtime, repo, "pytest tests/test_labels.py", section)
        # The green reruns the red check on a changed tree; a prose note changes it without adding code to review.
        (repo / f"{section}.md").write_text("Labels change.\n")
    green = check(runtime, repo, 0, "--section", section)
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(repo / PLAN / "sections"),
                       "--target-dir", str(repo), "--section", section, "--review-status", review, "--flight", "off",
                       "--notes", "Deferred: Unicode labels.", "--verification-receipt", green["receipt_path"],
                       *([] if red else ("--red-waiver", *WAIVER)))
    assert code == 0, result


def as_pre_gate(repo: Path, section: str = SECTION) -> None:
    """Strip the section record's red run or waiver, as records saved before the red-run gate lack both."""
    path = repo / PLAN / "implementation/zagrosi_implement_state.json"
    saved = json.loads(path.read_text())
    for field in ("red_run", "red_waiver"):
        saved["completed_sections"][section].pop(field, None)
    path.write_text(json.dumps(saved, indent=2, sort_keys=True) + "\n")


def finish(runtime, repo: Path, rulings: str = RULINGS, *, late_red: bool = False) -> None:
    """Integration capture, then the rulings; `late_red` first saves a Finish fix's red after the section green."""
    if late_red:
        time.sleep(1.05 - time.time() % 1)  # Progress events keep whole seconds; start a later one.
        declare_red(runtime, repo, "pytest tests/test_review_fix.py")
    check(runtime, repo, 0)
    run(runtime, "implement-progress", "--planning-dir", str(repo / PLAN), "--section", SECTION, "--stage", "review",
        "--notes", rulings)


def finished_repository(runtime, repo: Path, *, ignore: str = "", late_red: bool = False) -> Path:
    new_repository(repo, ignore=ignore)
    record_section(runtime, repo)
    finish(runtime, repo, late_red=late_red)
    commit(repo, "implementation")
    return repo
