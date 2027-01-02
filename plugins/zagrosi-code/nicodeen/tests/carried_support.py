"""What the tests of a unit in several checkouts share: a repository with an admitted plan, and the steps that build, record
and prove its sections."""

from __future__ import annotations

import json
from pathlib import Path
import sys

from attestation_support import RULINGS, commit, git, run
from forge_test_helpers import declare_test_command
from test_compact_plan import SECTION
from test_compatibility_checks import block
from test_project_ledger import AUTH, checkout as other_checkout, plan_auth, project_repo

UNIT = f"project/{AUTH}"
SECOND, THIRD = "section-02-session", "section-03-logout"
SOURCES = {SECTION: "src/auth.py", SECOND: "src/session.py", THIRD: "src/logout.py"}
RECORDS = f"{UNIT}/implementation"


def check(*files: str) -> list[str]:
    """A check that passes once these files are there."""
    return [sys.executable, "-c", "import os, sys; sys.exit(not all(map(os.path.isfile, sys.argv[1:])))", *files]


def unit_repo(tmp_path: Path, *sections: str, **edits: str) -> Path:
    """A repository with an admitted plan of these sections, each after the one before and owning its own source. `edits`
    adds text to a section, by its number."""
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, *sections[1:])
    for number, section in enumerate(sections, 1):
        path = unit / "sections" / f"{section}.md"
        source = SOURCES[section]
        text = path.read_text().replace("src/auth.py", source).replace("tests/test_auth.py", f"tests/test_{Path(source).stem}.py")
        path.write_text(text + edits.get(f"section_{number}", ""))
    declare_test_command(unit, *check(*(SOURCES[section] for section in sections)))
    commit(repo, "plan the unit")
    return repo


def own(repo: Path, section: str, *paths: str) -> None:
    """A section owns these files in place of its own one."""
    page = repo / UNIT / "sections" / f"{section}.md"
    page.write_text(page.read_text().replace(SOURCES[section], "\n".join(paths)))


def checkout(repo: Path, kind: str) -> Path:
    """Another checkout that commits as the first does: a clone takes none of its settings along."""
    here = other_checkout(repo, kind)
    for key in ("user.email", "user.name", "commit.gpgsign"):
        git(here, "config", key, git(repo, "config", key))
    return here


def call(runtime, root: Path, command: str, *args: str, ok: bool = True) -> dict:
    """A command about the unit of a checkout, without a target: the unit knows it."""
    where = {"status": ("--path", str(root / UNIT)), "implement-setup": ("--sections-dir", str(root / UNIT / "sections")),
             "implement-record-section": ("--sections-dir", str(root / UNIT / "sections"))}
    code, payload = run(runtime, command, *where.get(command, ("--planning-dir", str(root / UNIT))), *args)
    assert (code == 0) is ok, payload
    return payload


def set_up(runtime, root: Path, *args: str) -> dict:
    return call(runtime, root, "implement-setup", "--target-dir", str(root), "--flight", "off", *args)


def capture(runtime, root: Path, section: str | None, argv: list[str], *options: str, ok: bool = True) -> dict:
    return call(runtime, root, "implement-verify", *(("--section", section) if section else ()), *options, "--", *argv, ok=ok)


def record(runtime, root: Path, section: str, *args: str, ok: bool = True) -> dict:
    """Records a section with its last run."""
    receipt = root / RECORDS / "verification" / f"{section}.json"
    return call(runtime, root, "implement-record-section", "--section", section, "--review-status", "pass", "--flight", "off",
                "--verification-receipt", str(receipt), *args, ok=ok)


def submit(runtime, root: Path, section: str, *args: str, ok: bool = True) -> dict:
    return record(runtime, root, section, "--file", SOURCES[section], *args, ok=ok)


def write(root: Path, section: str) -> None:
    source = root / SOURCES[section]
    source.parent.mkdir(exist_ok=True)
    source.write_text(f"# {section}\n")


def build(runtime, root: Path, section: str, target: Path | None = None) -> dict:
    """Its check failing, its source, its check passing, its record."""
    capture(runtime, root, section, check(SOURCES[section]), ok=False)
    write(target or root, section)
    capture(runtime, root, section, check(SOURCES[section]))
    return submit(runtime, root, section)


def finish(runtime, root: Path, *sections: str) -> None:
    capture(runtime, root, None, check(*(SOURCES[section] for section in sections)))
    call(runtime, root, "implement-progress", "--section", sections[-1], "--stage", "review", "--notes", RULINGS)


def started(runtime, tmp_path: Path, *built: str, sections: tuple[str, ...] = (SECTION, SECOND), **edits: str) -> Path:
    """A committed unit of these sections, set up in the first checkout, which built some of them."""
    repo = unit_repo(tmp_path, *sections, **edits)
    set_up(runtime, repo)
    for section in built:
        build(runtime, repo, section)
    commit(repo, "build")
    return repo


def targets(payload: dict) -> set[str]:
    """The target of every command a payload returns."""
    argvs = payload.get("commands", {}).values()
    return {argv[index + 1] for argv in argvs for index, word in enumerate(argv) if word == "--target-dir"}


def follow(runtime, argv: list[str], *, ok: bool = True) -> dict:
    """Runs a returned helper command."""
    code, payload = run(runtime, *argv[2:])
    assert (code == 0) is ok, payload
    return payload


def to_prove(runtime, root: Path, section: str) -> dict:
    """The entry of the carried section that comes next, once a setup settled the plan in this checkout."""
    entry = call(runtime, root, "next-section")
    if "activate" in entry["commands"]:
        assert f"implement-setup --section {section}" in entry["next_action"]
        entry = follow(runtime, entry["commands"]["activate"])
    assert entry["next_section"] == section
    return entry


def prove(runtime, root: Path, section: str) -> dict:
    """Records a carried section again with the commands its entry gives, in their order."""
    entry = to_prove(runtime, root, section)
    assert entry["commands"]["verify_before"][-len(check("one")):] == check(SOURCES[section])
    follow(runtime, entry["commands"]["verify_before"])
    entry = call(runtime, root, "next-section")
    assert "verify_before" not in entry["commands"] and entry["next_action"].endswith("capture its check passing, review it and record it")
    follow(runtime, entry["commands"]["verify_section"])
    return submit(runtime, root, section)


def declared_pair() -> str:
    return block({"version": 1, "mode": "required", "source_paths": ["source.py"], "check_paths": ["callers.py"],
                  "check_provenance": {"source": "existing", "author": "Its callers"}})


PRESERVED = [sys.executable, "-B", "-c", "import callers"]


def pair_repo(runtime, tmp_path: Path, *, recorded: bool, mode: int = 0o644) -> Path:
    """A unit whose first section keeps a required pair, up to its baseline or to its record."""
    repo = unit_repo(tmp_path, SECTION, SECOND, section_1="\n" + declared_pair())
    (repo / "callers.py").write_text("import source\nassert source.value\n")
    commit(repo, "callers")
    (repo / "source.py").chmod(mode)
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "baseline")
    if recorded:
        capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
        write(repo, SECTION)
        (repo / "source.py").write_text("value = 2\n")
        capture(runtime, repo, SECTION, PRESERVED, "--stage", "candidate")
        capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
        submit(runtime, repo, SECTION, "--file", "source.py")
    commit(repo, "build")
    return repo


def make_independent(repo: Path) -> None:
    """The second section does not wait for the first."""
    index = repo / UNIT / "sections/index.md"
    index.write_text(index.read_text().replace(f"| {SECOND} | {SECTION} |", f"| {SECOND} | none |"))


def shared_repo(tmp_path: Path, *more: str, waits: bool = True) -> Path:
    """Two sections that own one file. The second waits for the first, or not."""
    repo = unit_repo(tmp_path, SECTION, SECOND)
    own(repo, SECOND, SOURCES[SECTION], *more)
    if not waits:
        make_independent(repo)
    commit(repo, "both own one file")
    return repo


def says(*marks: str, folder: str = "src") -> list[str]:
    """A check that these words are somewhere in the source."""
    return [sys.executable, "-B", "-c", """import pathlib, sys
text = "".join(path.read_text() for path in pathlib.Path(sys.argv[1]).rglob("*") if path.is_file())
sys.exit(not all(mark in text for mark in sys.argv[2:]))""", folder, *marks]


def add(root: Path, *marks: str, to: str = SOURCES[SECTION]) -> None:
    (root / to).parent.mkdir(parents=True, exist_ok=True)
    with (root / to).open("a") as file:
        file.write("".join(f"{mark}\n" for mark in marks))


def built(runtime, root: Path, section: str, mark: str, *options: str) -> None:
    """A section that adds a word to the first one's file, with its runs and its record."""
    capture(runtime, root, section, says(mark), ok=False)
    add(root, mark)
    capture(runtime, root, section, says(mark))
    submit(runtime, root, section, "--file", SOURCES[SECTION], *options)


def forget_start(repo: Path) -> None:
    """The commit that the plan started from is gone, as after a squash."""
    path = repo / RECORDS / "zagrosi_implement_config.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "base_commit": "1" * 40}))
