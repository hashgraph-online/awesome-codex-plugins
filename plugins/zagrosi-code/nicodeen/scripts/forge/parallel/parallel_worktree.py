"""A worktree for one worker: made from a named commit, able to run the project's checks, and removed only once its work is in."""

from __future__ import annotations

from collections.abc import Collection, Generator, Iterable, Iterator
from contextlib import contextmanager
import fnmatch
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from typing import NamedTuple

from ..changes import diffs as _diffs
from ..changes import git_listing as _git_listing
from ..changes import provenance as _provenance
from ..core import child_process as _child_process
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import throwaway as _throwaway
from ..core import tool_files as _tool_files
from ..core import wording as _wording
from ..team.team_git import _REPOSITORY_ENV
from . import parallel_ignored as _ignored
from . import parallel_ledger as _ledger

PLANS = f"{_policy.STATE_DIRS[0]}/plans"  # Where a worktree keeps a plan that lives outside the repository.
SET_UP_SECONDS, GIT_SECONDS, PROBE_SECONDS = 1200, 600, 180
NPM = ("npm", "ci", "--prefer-offline", "--no-audit", "--no-fund")
YARN = (("--immutable",), ("--frozen-lockfile",))  # From version 2 on, and before it.
# A lock file, what its install leaves beside it, and the command that installs exactly what the lock file says.
INSTALLS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("package-lock.json", ("node_modules",), NPM),
    ("npm-shrinkwrap.json", ("node_modules",), NPM),
    ("pnpm-lock.yaml", ("node_modules",), ("pnpm", "install", "--frozen-lockfile")),
    ("yarn.lock", ("node_modules", ".pnp.cjs"), ("yarn", "install")),
    ("bun.lock", ("node_modules",), ("bun", "install", "--frozen-lockfile")),
    ("bun.lockb", ("node_modules",), ("bun", "install", "--frozen-lockfile")),
    ("uv.lock", (".venv",), ("uv", "sync", "--frozen")),
    ("poetry.lock", (".venv",), ("poetry", "install")),
    ("Gemfile.lock", ("vendor/bundle",), ("bundle", "install")),
    ("composer.lock", ("vendor",), ("composer", "install")),
)
SETTINGS, ENVIRONMENTS = (".env", ".env.*"), (".venv", "venv", "node_modules")  # Ignored files and folders that checks often need.
ACTIVE = ("VIRTUAL_ENV", "CONDA_PREFIX", "UV_PROJECT_ENVIRONMENT")  # They name the environment that an install writes into.


class Install(NamedTuple):
    folder: str  # From the checkout's root; "." for the root itself.
    command: list[str]

    @property
    def shown(self) -> str:
        return _wording.pretty_command(self.command) + ("" if self.folder == "." else f" in {self.folder}")


class SetUpError(ValueError):
    """A worktree that cannot be made or cannot run the project's checks."""


class Desk(NamedTuple):
    """Whose worktree a command runs in: its worker's number, the coordinator's checkout and the worktree."""
    number: int
    root: Path
    folder: Path


def _moved(part: str, desk: Desk) -> str | None:
    """A path as a worker's commands get it: one into the coordinator's checkout, or into the virtual environment that is active, as the same
    place in the worktree and in its `.venv`. None where the worktree has no such place."""
    real = os.path.realpath(part) if os.path.isabs(part) else ""
    for here, there in ((str(desk.root), desk.folder), (os.path.realpath(os.environ.get("VIRTUAL_ENV") or os.devnull), desk.folder / ".venv")):
        if real == here or real.startswith(f"{here}{os.sep}"):
            place = there / os.path.relpath(real, here)
            return str(place) if place.exists() else None
    return part


def environment(desk: Desk | None = None, *, installs: bool = False) -> dict[str, str]:
    """What Git and a worker's commands run with. No variable leads Git to another repository, and nothing asks a question.

    With the coordinator's virtual environment, checks in the worktree would test the coordinator's files: they get the worktree's. Where that
    has none, a check runs with the coordinator's packages, and an install gets to see none of them: it would change them."""
    kept = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV} | {"GIT_TERMINAL_PROMPT": "0"}
    if desk is None:
        return kept
    found = {}
    for key, value in kept.items():
        if installs and key in ACTIVE:
            continue
        parts = [(part, _moved(part, desk)) for part in value.split(os.pathsep)]
        found[key] = os.pathsep.join(part if there is None else there for part, there in parts if there is not None or not (installs and key == "PATH"))
    return found | {_ledger.NUMBER: str(desk.number), "POETRY_VIRTUALENVS_IN_PROJECT": "true"}  # Else Poetry's stays behind when the worktree goes.


def run(folder: Path, command: list[str], *, seconds: float = GIT_SECONDS, desk: Desk | None = None, installs: bool = False) -> tuple[int, str]:
    """Run a command the way the user would; its exit code and the end of what it said."""
    env = environment(desk, installs=installs)
    if desk and (found := shutil.which(command[0], path=env.get("PATH"))):  # Else this process's own PATH is searched for the program.
        command = [found, *command[1:]]
    done = _child_process.execute(command, folder, timeout=seconds, env=env, inherit_env=False)
    said = "\n".join(filter(None, (done["stdout"].strip(), done["stderr"].strip())))
    return done["returncode"], f"it took longer than {seconds:g} seconds\n{said}" if done["timed_out"] else said


def git(folder: Path, *args: str, seconds: float = GIT_SECONDS) -> str:
    """What a Git command that changes something says; ValueError when it fails. The user's settings and hooks apply."""
    code, said = run(folder, ["git", *args], seconds=seconds)
    if code:
        raise ValueError(f"git {args[0]} failed: {_end(said)}")
    return said


def _end(said: str, lines: int = 12) -> str:
    return "\n".join(said.splitlines()[-lines:]) or "it said nothing"


def besides(plan: Iterable[str]) -> list[str]:
    """Every file of a checkout but the plan's, as Git takes it."""
    return [":/", *(f":(exclude,top,literal){name}" for name in plan)]


def changed(folder: Path, leave_out: Iterable[str] = (), *, untracked: bool = True, staged: bool = True) -> list[str]:
    """The files that differ from the last commit, or only what is not staged, but none of the plan's and no new one in a tool's folder."""
    listed = _provenance.git(folder, "status", "--porcelain=v1", "-z", f"--untracked-files={'all' if untracked else 'no'}", "--no-renames", "--", *besides(leave_out)) or ""
    return sorted({entry[3:] for entry in listed.split("\0") if entry and (staged or entry[1] != " ")
                   and not (entry.startswith("??") and _tool_files.in_tool_folder(entry[3:]))})


# Making one

def installs(root: Path) -> list[Install]:
    """The installs that this checkout has and a fresh one lacks."""
    tracked = _provenance.git(root, "ls-files", "-z", "--", *(f":(glob)**/{name}" for name, *_ in INSTALLS)) or ""
    found: dict[str, Install] = {}
    for path in sorted(filter(None, tracked.split("\0"))):
        name, folder = PurePosixPath(path).name, PurePosixPath(path).parent
        for lock, leaves, command in INSTALLS:
            if name == lock and any(os.path.lexists(root / folder / item) for item in leaves):
                newer = (root / folder / ".yarnrc.yml").is_file()
                words = [*command, *(YARN[0 if newer else 1] if lock == "yarn.lock" else ())]
                found.setdefault(f"{folder}:{leaves[0]}", Install(str(folder), words))
    return list(found.values())


def missed(root: Path, installed: Collection[Install], copied: Collection[str]) -> tuple[list[str], list[str]]:
    """What this checkout has, a fresh one lacks, and checks often need: local settings, and environments that an install makes."""
    made = {str(PurePosixPath(item.folder) / leaf) for item in installed for lock, leaves, command in INSTALLS
            if command[0] == item.command[0] for leaf in leaves}
    left = [name.rstrip("/") for name in _ignored.listed(root, "--exclude-standard", "--directory") if name.rstrip("/") not in made and name not in copied]
    settings, environments = ([name for name in left if any(fnmatch.fnmatch(PurePosixPath(name).name, pattern) for pattern in kind)] for kind in (SETTINGS, ENVIRONMENTS))
    return settings, environments


def _crosses(name: str, other: str) -> bool:
    """Whether Git refuses a branch because another one has its name, or a name that goes on where the other one ends."""
    return f"{name}/".startswith(f"{other}/") or other.startswith(f"{name}/")


def free(folder: Path, branch: str, root: Path) -> tuple[Path, str]:
    """A folder and a branch that are not there yet, by names like these."""
    first, _, rest = branch.partition("/")
    listed = (_provenance.git(root, "for-each-ref", "--format=%(refname:lstrip=2)", f"refs/heads/{first}", f"refs/heads/{first}-workers") or "").split()
    for number in range(1, 100):
        more = "" if number == 1 else f"-{number}"
        path = folder.with_name(folder.name + more)
        name = next((name for name in (f"{branch}{more}", f"{first}-workers/{rest}{more}") if not any(_crosses(name, other) for other in listed)), "")
        if name and not os.path.lexists(path):
            return path.resolve(), name
    raise SetUpError(f"no name is free for {folder} and its branch {branch}: remove the worktrees and branches that are done.")


def make(root: Path, start: str, folder: Path, branch: str) -> None:
    """A worktree at a commit, on a branch of its own, with what the project wants in every worktree."""
    try:
        folder.parent.mkdir(parents=True, exist_ok=True)
        _hide(root, folder.parent)
        git(root, "worktree", "add", "-b", branch, str(folder), start)
    except (OSError, ValueError) as exc:
        raise SetUpError(f"no worktree could be made at {folder}: {exc}. Name another place with --worktrees.") from exc
    if (root / ".gitmodules").is_file() and re.search(r"^[ +U]", _provenance.git(root, "submodule", "status", check=False) or "", re.MULTILINE):
        git(folder, "submodule", "update", "--init", "--recursive")
    for name in _ignored.included(root):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, folder / name, follow_symlinks=False)


def give_plan(root: Path, folder: Path, plan: Iterable[str], planning: Path, copy: Path) -> None:
    """Give a worktree the plan as it is now, which may differ from the commit or not be in it at all."""
    for source, place in ((root / name, folder / name) for name in plan) if planning.is_relative_to(root) else ((planning, copy),):
        if place.is_dir() and not place.is_symlink():
            shutil.rmtree(place)
        place.unlink(missing_ok=True)
        if source.is_dir():
            shutil.copytree(source, place, symlinks=True, ignore=shutil.ignore_patterns("*.lock"))
        elif source.is_file():
            place.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, place)


def _hide(root: Path, folder: Path) -> None:
    """Keep worktrees that the user wants inside the checkout out of its commits."""
    if folder.resolve().is_relative_to(root) and _provenance.git(root, "check-ignore", "-q", "--", str(folder), check=False) is None:
        exclude = _ledger.common_dir(root) / "info/exclude"
        exclude.parent.mkdir(exist_ok=True)
        with exclude.open("a", encoding="utf-8") as handle:
            handle.write(f"\n# Worktrees of nicodeen's parallel workers.\n/{folder.resolve().relative_to(root).as_posix()}/\n")


def undo(root: Path, folder: Path, branch: str, start: str) -> None:
    """Take back a worktree that was just made, wholly or in part, and that nobody worked in."""
    ours = is_checkout(folder)  # Else somebody else made what is there.
    run(root, ["git", "worktree", "remove", "--force", "--force", str(folder)])  # Twice, so that Git also takes one whose making was cut short.
    if ours:
        shutil.rmtree(folder, ignore_errors=True)
    if _provenance.commit_id(root, f"refs/heads/{branch}") == start:
        run(root, ["git", "branch", "-D", branch])
    _clear(folder, branch)


def _clear(folder: Path, branch: str) -> None:
    """Remove a worktree's folder once it holds nothing, and those around it that were made for it: one for each part of its branch's name."""
    for place in (folder, *folder.parents)[:branch.count("/") + 1]:
        if place.is_dir():
            try:
                place.rmdir()
            except OSError:
                break


def set_up(desk: Desk, commands: Iterable[Install], plan: Collection[str]) -> None:
    """Make a new worktree able to run the checks. What an install changes in committed files, such as its lock file, is nobody's work."""
    for item in commands:
        code, said = run(desk.folder / item.folder, item.command, seconds=SET_UP_SECONDS, desk=desk, installs=True)
        if code == 127:
            raise SetUpError(f"{item.shown} cannot run there: {_end(said)}. It does not get to see the environment that is active here, so that it changes "
                             "nothing in that: name a program from outside of it, such as python3 -m venv .venv to make one there")
        if code:
            raise SetUpError(f"{item.shown} failed there: {_end(said)}")
    if left := changed(desk.folder, plan, untracked=False):
        git(desk.folder, "restore", "--source=HEAD", "--staged", "--worktree", "--", *(f":(literal,top){name}" for name in left))


def quickest(planning: Path) -> list[str]:
    """The quickest check that passed for this plan before, to try a new worktree with; empty when there is none."""
    found: list[tuple[float, list[str]]] = []
    folder = planning / "implementation/verification"
    for path in [*folder.glob("*.json"), *folder.glob("history/*/*.json")]:
        try:
            saved = _storage.load_json(path)
        except (OSError, ValueError):
            continue
        if saved.get("source") == "captured" and saved.get("outcome") == "passed" and isinstance(saved.get("seconds"), int | float):
            found.append((saved["seconds"], saved["command"]))
    seconds, command = min(found, key=lambda item: item[0], default=(0.0, []))
    return command if seconds < PROBE_SECONDS / 2 else []


def probe(desk: Desk, target: Path, command: list[str]) -> None:
    """Fail when a check does not pass in a new worktree although it passes in the coordinator's checkout."""
    code, said = run(target, command, seconds=PROBE_SECONDS, desk=desk)
    here = desk.root / target.relative_to(desk.folder)
    if code and run(here, command, seconds=PROBE_SECONDS)[0] == 0:
        raise SetUpError(f"a check that passes here fails there, so the worktree lacks something: {_wording.pretty_command(command)}\n{_end(said)}")


# Its work

def _tracked(folder: Path, plan: Iterable[str]) -> list[str]:
    """The parts of the plan that are committed, as Git takes them."""
    parts = {name: f":(literal,top){name}" for name in plan}
    known = (_provenance.git(folder, "ls-files", "-z", "--", *parts.values()) or "").split("\0") if parts else []
    above = {str(place) for name in known for place in (PurePosixPath(name), *PurePosixPath(name).parents)}
    return [part for name, part in parts.items() if name in above]


@contextmanager
def without(folder: Path, plan: Collection[str]) -> Generator[None]:
    """A worktree whose copy of the plan stands aside, so that Git can merge into it."""
    put_back(folder, plan)
    aside = folder.with_name(f"{folder.name}.plan")
    aside.mkdir()
    try:
        for number, name in enumerate(plan):
            if os.path.lexists(folder / name):
                os.replace(folder / name, aside / str(number))
        if tracked := _tracked(folder, plan):
            git(folder, "restore", "--staged", "--worktree", "--", *tracked)
        yield
    finally:
        put_back(folder, plan)


def put_back(folder: Path, plan: Collection[str]) -> None:
    """Give a worktree its copy of the plan again, also after a command that ended while it stood aside."""
    aside = folder.with_name(f"{folder.name}.plan")
    for number, name in enumerate(plan):
        if os.path.lexists(held := aside / str(number)):
            if (place := folder / name).is_dir():
                shutil.rmtree(place)
            place.unlink(missing_ok=True)
            place.parent.mkdir(parents=True, exist_ok=True)
            os.replace(held, place)
    if aside.is_dir():
        aside.rmdir()


def _index(folder: Path, env: dict[str, str], *args: str, names: Iterable[bytes] = ()) -> str:
    return _diffs._git(folder, "-c", "core.splitIndex=false", *args, env=env, stdin=b"".join(name + b"\0" for name in names)).decode("utf-8", "replace").strip()


def _reveal(folder: Path, env: dict[str, str]) -> None:
    """Let Git see changes to files that it was told to pass over. Those that are not there are what a sparse checkout leaves out."""
    hidden = [(name, flag) for name, flag in _diffs._hidden(folder) if os.path.lexists(os.path.join(os.fsencode(folder), name))]
    for flag in dict.fromkeys(flag for _, flag in hidden):
        _index(folder, env, "update-index", f"--no-{flag}", "-z", "--stdin", names=[name for name, kind in hidden if kind == flag])


def _new(folder: Path, plan: Collection[str]) -> list[bytes]:
    """The files that Git does not know yet, but none of the plan's and none in a tool's folder. A repository of its own is one name with a slash."""
    return [name for name in _git_listing.untracked(folder) if not _tool_files.in_tool_folder(text := os.fsdecode(name))
            and not any(text == part or text.startswith(f"{part}/") for part in plan)]


def nested(folder: Path, plan: Collection[str]) -> list[str]:
    """The repositories in a worktree that are none of its submodules, such as a clone to look things up in."""
    return [os.fsdecode(name).rstrip("/") for name in _new(folder, plan) if name.endswith(b"/")]


def _stage(folder: Path, plan: Collection[str], env: dict[str, str], *intent: str) -> None:
    """Make an index hold a worker's work: every change to a file that Git knows, and every new file. The plan is none of it, and neither
    is what lies in a tool's folder, such as a `node_modules/` that nobody told Git to ignore."""
    _reveal(folder, env)
    if not intent:
        _index(folder, env, "add", "--update", "--", *besides(plan))
    if new := [name for name in _new(folder, plan) if not name.endswith(b"/")]:
        _index(folder, env, "--literal-pathspecs", "add", *intent, "--pathspec-from-file=-", "--pathspec-file-nul", names=new)


@contextmanager
def scratch_index(folder: Path, plan: Collection[str], *intent: str) -> Generator[dict[str, str]]:
    """Git's environment over a copy of a worktree's index that holds the work in it, or with `--intent-to-add` only the names of new
    files, for which nothing is written into the repository. The index itself stays as it is."""
    index = Path(os.path.join(folder, (_provenance.git(folder, "rev-parse", "--git-path", "index") or "").strip()))
    with _throwaway.ThrowawayFolder(prefix="nicodeen-index-") as temporary:
        env = {**environment(), "GIT_INDEX_FILE": str(shutil.copy2(index, Path(temporary) / "index"))}
        _stage(folder, plan, env, *intent)
        yield env


def collect(folder: Path, branch: str, plan: Collection[str], base: str, message: str) -> str:
    """Commit everything a worker left, but nothing of the plan, on its own branch, as the user commits: with their name and hooks."""
    if _ledger.branch(folder) != branch:
        raise ValueError(f"{folder} is not on {branch} any more: go back to it with git switch.")
    for again in (False, True):
        _stage(folder, plan, environment())
        if plan:  # A worker that committed by itself may have taken its copy of the plan along.
            git(folder, "reset", "-q", base, "--", *(f":(literal,top){name}" for name in plan))
        if _provenance.git(folder, "diff", "--cached", "--quiet", check=False) is not None and not _provenance.commit_id(folder, "MERGE_HEAD"):
            break
        try:
            git(folder, "commit", "-q", *(["--no-edit", "--cleanup=strip"] if _provenance.commit_id(folder, "MERGE_HEAD") else ["-m", message]))
            break
        except ValueError:
            if again or not changed(folder, plan, staged=False):
                raise  # Else a hook, such as a formatter, changed files and wants them added again.
    return _provenance.commit_id(folder, "HEAD") or ""


def refuses_commits(folder: Path) -> str:
    """Why Git makes no commit in a worktree at all, such as a name or a signature that it lacks. Nothing where only a hook can be in the way."""
    signs = (_provenance.git(folder, "config", "--type=bool", "commit.gpgsign", check=False) or "").strip() == "true"
    code, said = run(folder, ["git", "commit-tree", *(["-S"] if signs else []), "-p", "HEAD", "-m", "a try", "HEAD^{tree}"])  # On no branch.
    return _end(said) if code else ""


def snapshot(folder: Path, plan: Collection[str]) -> str:
    """A commit of a worktree as it is now, on no branch and without touching its index, to try a merge with."""
    head = _provenance.commit_id(folder, "HEAD") or ""
    with scratch_index(folder, plan) as env:
        tree = _index(folder, env, "write-tree")
        if tree == (_provenance.git(folder, "rev-parse", "HEAD^{tree}") or "").strip():
            return head
        return _index(folder, env, "-c", "user.name=nicodeen", "-c", "user.email=nicodeen@example.invalid", "commit-tree", tree, "-p", head, "-m", "a look ahead")


# Removing one

def _submodules(folder: Path) -> Iterator[Path]:
    listed = _provenance.git(folder, "ls-files", "-z", "--stage") or ""
    for entry in listed.split("\0"):
        if entry.startswith("160000 ") and (place := folder / entry.partition("\t")[2]).joinpath(".git").exists():
            yield place
            yield from _submodules(place)


def update_submodules(folder: Path, names: Collection[str], lender: Path | None = None) -> None:
    """Have the submodules among these files where the index wants them: a merge or a checkout leaves what is in them as it was. A commit that they lack
    comes from another worktree, if that has it, else from where the submodule comes from."""
    listed = _provenance.git(folder, "ls-files", "--stage", "-z", "--", *(f":(literal,top){name}" for name in names)) if names else ""
    links = {entry.partition("\t")[2]: entry.split()[1] for entry in (listed or "").split("\0") if entry.startswith("160000 ")}
    for name, commit in links.items():
        if lender and all((top / name / ".git").exists() for top in (folder, lender)) and not _provenance.commit_id(folder / name, commit):
            run(folder / name, ["git", "fetch", "-q", str(lender / name), "HEAD"])
    if links:
        git(folder, "submodule", "update", "--init", "--recursive", "--", *links)


def is_checkout(folder: Path) -> bool:
    """Whether a folder still is a worktree of its own. In one that Git half removed, its commands would reach the checkout around it."""
    try:
        return (folder / ".git").is_file() and _provenance.repo_root(folder) == folder
    except ValueError:
        return False


def unsaved(root: Path, folder: Path, branch: str, plan: Collection[str]) -> str:
    """What would be lost with a worktree, or nothing: its commits have to be in this checkout's branch and its files committed."""
    if not is_checkout(folder):
        return "it is no worktree any more, so what is left there is yours to look at"
    commits = [commit for name in ("HEAD", f"refs/heads/{branch}") if (commit := _provenance.commit_id(folder, name))]
    if not all(_provenance.is_ancestor(root, commit, "HEAD") for commit in commits):
        return "it has commits that are not merged"
    _reveal(folder, environment())
    if left := changed(folder, plan):
        return f"it has changes that are not committed: {', '.join(left[:5])}" + (f" and {len(left) - 5} more" if len(left) > 5 else "")
    for place in _submodules(folder):
        inside = _provenance.git(place, "log", "--oneline", "-n1", "HEAD", "--not", "--remotes", check=False)
        if inside or changed(place):
            return f"its submodule {place.relative_to(folder)} has work that is nowhere else"
    return ""


def _tool_folders(folder: Path) -> list[str]:
    """The folders of tools that nobody told Git to ignore, such as a `node_modules/`, with new files in them."""
    found = set()
    for name in map(os.fsdecode, _git_listing.untracked(folder)):
        above = [*map(str, PurePosixPath(name).parents)][-2::-1]  # The outer one first, without the root.
        found.update([place for place in above if _tool_files.in_tool_folder(f"{place}/any")][:1])
    return sorted(found)


def beside(root: Path, base: Path) -> set[Path]:
    """The worktrees of a repository below a folder."""
    listed = (_provenance.git(root, "worktree", "list", "--porcelain") or "").splitlines()
    return {folder for line in listed if line.startswith("worktree ") and (folder := Path(line.removeprefix("worktree "))).is_relative_to(base)}


def remove(root: Path, folder: Path, branch: str, plan: Collection[str]) -> str:
    """Remove a worktree whose work is in; why it stays, or nothing when it is gone."""
    if folder.is_dir():
        if why := unsaved(root, folder, branch, plan):
            return why
        if tracked := _tracked(folder, plan):  # The copy of the plan holds what its worker recorded, which counts for this worktree alone.
            git(folder, "restore", "--staged", "--worktree", "--", *tracked)
        if rest := [*plan, *_tool_folders(folder)]:
            git(folder, "clean", "-fdq", "--", *(f":(literal,top){name}" for name in rest))
        try:
            git(root, "worktree", "remove", *(["--force"] if any(_submodules(folder)) else []), str(folder))  # Git asks for it with submodules.
        except ValueError as exc:
            return str(exc)
    elif folder in beside(root, folder):
        git(root, "worktree", "remove", "--force", str(folder))  # Somebody removed it by hand, and Git still counts it.
    if commit := _provenance.commit_id(root, f"refs/heads/{branch}"):
        if not _provenance.is_ancestor(root, commit, "HEAD"):
            return f"the branch {branch} has commits that are not merged"
        git(root, "branch", "-d", branch)
    _clear(folder, branch)
    return ""
