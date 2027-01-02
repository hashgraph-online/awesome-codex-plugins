"""Small repositories with a plan of several sections, for the tests of building with several agents at once."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import threading
import time
from typing import NamedTuple

from attestation_support import PLAN, commit, git, new_repository, run
from forge_test_helpers import ROOT, declare_test_command
from test_compact_plan import SECTION, make_plan
from test_project_ledger import AUTH, UNITS, project_repo

CHECK = "check.py"  # The sample project's test runner.
RUNNER = """import pathlib, sys
missing = [name for name in sys.argv[1:] if not pathlib.Path(name).is_file()]
print("missing:", *missing) if missing else print(len(sys.argv) - 1, "passed")
sys.exit(bool(missing))
"""


class Part(NamedTuple):
    """A section of the sample plan: the files it owns, the sections it needs, and words of its own."""
    owns: tuple[str, ...]
    after: tuple[str, ...] = ()
    text: str = ""


ONE, TWO, THREE, FOUR = "section-01-one", "section-02-two", "section-03-three", "section-04-four"
PARTS = {ONE: Part(("src/one.py", "tests/test_one.py")), TWO: Part(("src/two.py", "tests/test_two.py")),
         THREE: Part(("src/three.py", "tests/test_three.py"), after=(ONE,)), FOUR: Part(("src/four.py", "tests/test_four.py"), after=(TWO, THREE))}
PAIR = {name: PARTS[name] for name in (ONE, TWO)}


def there(*files: str) -> list[str]:
    """A check that passes once these files exist."""
    return [sys.executable, CHECK, *files]


def write_files(root: Path, files: Mapping[str, str]) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")


def write_sections(unit: Path, parts: Mapping[str, Part], check=there) -> None:
    """Turn the compact plan of one section into a plan of these sections. `check` gives each one its command."""
    index, first = unit / "sections/index.md", unit / "sections" / f"{SECTION}.md"
    text = first.read_text(encoding="utf-8")
    first.unlink()
    marker, rest = index.read_text(encoding="utf-8").split("END_FORGE_META -->\n", 1)
    (unit / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + text, encoding="utf-8")
    table = "".join(f"| {name} | {', '.join(part.after) or 'none'} |\n" for name, part in parts.items())
    index.write_text(rest.replace(f"{SECTION}\nEND_MANIFEST", "".join(f"{name}\n" for name in parts) + "END_MANIFEST")
                     + f"\n| Section | Depends on |\n| --- | --- |\n{table}", encoding="utf-8")
    for name, part in parts.items():
        body = text.replace(SECTION, name).replace("src/labels.py\ntests/test_labels.py\n```", "\n".join(part.owns) + "\n```")
        body = body.replace("Run `uv run pytest tests/test_labels.py`.", f"\n\nTest command: `{shlex.join(check(*part.owns))}`")
        body = body.replace("src/labels.py", part.owns[0]).replace("tests/test_labels.py", part.owns[-1])
        (unit / "sections" / f"{name}.md").write_text(body + part.text, encoding="utf-8")
    declare_test_command(unit, *check(*dict.fromkeys(path for part in parts.values() for path in part.owns)))


def plan_repo(tmp_path: Path, parts: Mapping[str, Part], *, files: Mapping[str, str] | None = None, ignore: str = "", check=there) -> Path:
    """A repository with an admitted plan of these sections, and these files committed before it."""
    repo = new_repository(tmp_path / "repo", ignore=ignore)
    write_files(repo, {CHECK: RUNNER, **(files or {})})
    write_sections(repo / PLAN, parts, check)
    commit(repo, "plan several sections")
    return repo


def planned_project(tmp_path: Path) -> tuple[Path, Path]:
    """A repository with a project of four units: two with a plan, one that waits for the first, and one without a plan."""
    units = (*UNITS, ("03-search", "REQ-003", "none", "src/search.py"), ("04-mail", "REQ-004", "none", "src/mail.py"))
    source = "# Requirements\n\nREQ-001: Sign users in.\nREQ-002: Bill signed-in users.\nREQ-003: Search.\nREQ-004: Mail.\n"
    repo, project = project_repo(tmp_path, units, source)
    write_files(repo, {CHECK: RUNNER})
    for unit, number, name in ((AUTH, 1, "auth"), ("03-search", 3, "search")):
        make_plan(project / unit)
        write_sections(project / unit, {f"section-01-{name}": Part((f"src/{name}.py",)), f"section-02-{name}s": Part((f"src/{name}s.py",))})
        for path in (project / unit).rglob("*.md"):
            path.write_text(path.read_text().replace("REQ-001", f"REQ-00{number}"))
    commit(repo, "plans")
    return repo, project


def parallel(runtime, repo: Path, action: str, *args: str, code: int = 0) -> dict:
    """What a `parallel` command says about the plan of a repository."""
    got, payload = run(runtime, "parallel", action, "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), *args)
    assert got == code, str(payload)[:3000]
    return payload


def in_process(runtime, monkeypatch) -> None:
    """Let the coordinator run nicodeen's own commands here instead of in a new Python each time, which is most of the wait."""
    one_at_a_time = threading.RLock()

    def helper(*args: str, folder: Path, desk=None, seconds: float = 0) -> tuple[int, dict]:
        with one_at_a_time:
            return run(runtime, *args)
    monkeypatch.setattr(runtime.parallel_packet, "helper", helper)


def records(repo: Path) -> dict:
    """The sections that the coordinator's checkout holds a record of."""
    path = repo / PLAN / "implementation/zagrosi_implement_state.json"
    return json.loads(path.read_text(encoding="utf-8")).get("completed_sections", {}) if path.is_file() else {}


def record(runtime, repo: Path, section: str, *owns: str) -> None:
    """Build a section by hand in the coordinator's checkout, its test first, and record it there."""
    flags = ("--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--section", section)
    for name in reversed(owns):
        write_files(repo, {name: "value = 1\n"})
        run(runtime, "implement-verify", *flags, "--", *there(*owns))
    code, said = run(runtime, "implement-record-section", "--sections-dir", str(repo / PLAN / "sections"), "--section", section, "--target-dir", str(repo),
                     "--review-status", "deferred", "--verification-receipt", str(repo / PLAN / f"implementation/verification/{section}.json"), "--flight", "off",
                     *(word for name in owns[:-1] for word in ("--file", name)), "--test-file", owns[-1])
    assert code == 0, said


class Hosts:
    """A folder on PATH whose `claude` and `codex` are the pretended host of parallel_host.py."""

    def __init__(self, folder: Path, monkeypatch):
        self.folder = folder
        folder.mkdir()
        script = shutil.copy(Path(__file__).with_name("parallel_host.py"), folder / "host.py")
        for name in ("claude", "codex"):
            if os.name == "nt":
                (folder / f"{name}.cmd").write_text(f'@"{sys.executable}" "{script}" {name} %*\n', encoding="utf-8")
            else:
                (folder / name).write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" {name} "$@"\n', encoding="utf-8")
                (folder / name).chmod(0o755)
        self.play()
        monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)

    def play(self, **plays: list[str]) -> None:
        """What each attempt at a section does, by the last word of its name; see parallel_host.py."""
        (self.folder / "play.json").write_text(json.dumps(plays), encoding="utf-8")

    def log(self, section: str) -> list[dict]:
        """How the host was started for a section, attempt by attempt."""
        path = self.folder / f"{section}.log"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []


def desk(repo: Path, section: str) -> Path:
    """The worktree that a section was handed out in."""
    return repo.parent / "repo-workers/feature" / section


def until(what, seconds: float = 180):
    """Wait for something to be so, and return it. On a busy machine an agent takes a minute to start."""
    end = time.monotonic() + seconds
    while not (found := what()):
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)
    return found


def commit_files(repo: Path, files: Iterable[Mapping[str, str]]) -> None:
    """One commit for each of these sets of files: a history to learn from."""
    for number, changed in enumerate(files):
        write_files(repo, changed)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", f"change {number}")


def build(runtime, repo: Path, *args: str, code: int = 0) -> dict:
    return parallel(runtime, repo, "run", *args, code=code)


@contextmanager
def building(repo: Path, *args: str) -> Iterator[subprocess.Popen]:
    """The command that builds, as a process of its own that can be killed."""
    words = ["parallel", "run", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), *args]
    with subprocess.Popen([sys.executable, str(ROOT / "scripts/zagrosi_skills.py"), *words], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) as coordinator:
        try:
            yield coordinator
        finally:
            coordinator.kill()


def answer(coordinator: subprocess.Popen) -> dict:
    return json.loads(coordinator.communicate(timeout=300)[0])


def do_git(shown: str) -> str:
    return subprocess.run(shlex.split(shown), capture_output=True, text=True, check=True).stdout


def do(runtime, shown: str, answer: str = "", code: int = 0) -> dict:
    """Run a command as it was shown, with an answer where it asks for one."""
    words = [answer if word.startswith("<") else word for word in shlex.split(shown)]
    got, said = run(runtime, *words[2:])
    assert got == code, said
    return said
