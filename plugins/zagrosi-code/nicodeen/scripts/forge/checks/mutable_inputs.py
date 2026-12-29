"""What a section's evidence was taken from: hashes of its contract and files, and where a moved plan keeps them now."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from contextlib import suppress
from functools import cache
import hashlib
import json
import os
from itertools import takewhile
from pathlib import Path, PureWindowsPath
import stat
import subprocess
from typing import BinaryIO

from ..changes import git_listing
from ..core import answer_time, git_files, policy, session, storage
from ..core.git_files import GIT_TIMEOUT_SECONDS
from ..core.tool_files import BYTECODE_SUFFIXES, TOOL_FOLDERS, cache_artifact
from ..plan import artifacts, context, ownership, sections
from ..project import lessons
from .moved_commands import Moved


def _mode(path: Path, *, follow_symlinks: bool = True) -> int:
    """A path's mode, or 0 when it is missing or unresolvable: Windows reports a link it cannot
    resolve with errors such as WinError 123 or EINVAL, not FileNotFoundError."""
    try:
        return os.stat(path, follow_symlinks=follow_symlinks).st_mode
    except OSError:
        return 0


def is_statement(path: str) -> bool:
    """Whether a target-relative POSIX path names an attestation statement, in either evidence folder.

    Statements attest receipts, so they are never receipt inputs.
    """
    return path.startswith(tuple(f"{folder}/" for folder in policy.EVIDENCE_DIRS)) and path.endswith(".intoto.json")


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def prepared_contract(planning_dir: Path, target_dir: Path | None = None) -> dict | None:
    """Revalidate outside analysis caches; stale contracts invalidate saved evidence."""
    from ..core import models
    from ..team import team_plans

    try:
        return team_plans.validate(planning_dir, target_dir)
    except models.TeamError as exc:
        raise ValueError(str(exc)) from exc


def target_directory(planning_dir: Path, target_dir: Path | None = None) -> Path:
    """The target given, else the one the plan was set up for, where that is now: a plan in another checkout than its
    setup ran in works on the target there. TargetUnsure where only a guess tells that place, so that no command ever runs
    in the wrong one."""
    from ..implement.state import TargetUnsure, load_implementation_config

    if target_dir is not None:
        return storage.real_path(target_dir)
    config = load_implementation_config(planning_dir)
    if not config.get("target_dir"):
        return Path.cwd().resolve()
    here, saved = storage.real_path(planning_dir), storage.real_path(config["target_dir"])
    if (home := _left(here, config.get("planning_dir"))) is None:
        return saved
    moved = _followed(here, home, config["target_dir"], _recorded_code(planning_dir, config["target_dir"]))
    if moved.sure and moved.target:
        return storage.real_path(moved.target)
    if os.path.isdir(saved) and (checkout := git_files.checkout(here)) and git_files.checkout(saved) == checkout:
        return saved  # The plan moved within its checkout, and the code may have too.
    raise TargetUnsure(f"This plan was set up at {moved.home} for {saved}, and nothing sure tells where that target is now. "
                       f"Set it up here, with the folder that holds its code: {_setup_command(here, moved.target)}", moved.target)


def _setup_command(planning_dir: Path, target_dir: Path | None) -> str:
    from ..core.command_args import command
    from ..core.wording import shell_command

    return shell_command(command("implement-setup", "--sections-dir", str(planning_dir / "sections"), "--target-dir",
                                 str(target_dir or "<target>")))


def _above(path: Path, names: int) -> Path:
    return Path(*path.parts[:len(path.parts) - names])


def _alike(names: Iterable[str], others: Iterable[str]) -> int:
    """How many names two paths begin with alike or, when both are reversed, end with."""
    return sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], zip(names, others)))


def relocation(here: Path, home: Path, target: Path, code: dict) -> Moved:
    """How a plan came from the folder `home` to `here`, with or without the `target` that held the files in `code`.

    It is sure where the target is:
    - Outside the Git checkout that held the plan, and in the same checkout: where it was.
    - In another checkout: at its path from the root. Once the first is gone, or on a branch with neither the plan nor
      those files, the plan's own path tells the root, unless a longer end of the target's path holds them all there.

    But once the plan has another place, only if they all are there and none of the same names is at the target's old
    distance from it, as both may have moved. Else, and in a copy outside Git, a folder of this checkout that holds them
    all is a guess."""
    if home.anchor != target.anchor:  # On Windows, a target on another drive.
        return Moved(home, here, here, target)
    kept = [name for name, value in code.items() if value]

    def holds(folder: Path, some=all) -> bool:
        return some(os.path.lexists(folder / name) for name in kept)

    found = any(os.path.lexists(target / name) for name in code)
    first, own = (git_files.checkout(home), git_files.checkout(target)) if found or os.path.isdir(home) else (None, None)
    checkout, inside = git_files.checkout(here), home.is_relative_to(target)
    root, ends, longest = first if checkout else None, {}, None
    if checkout and not first:
        place = len(here.relative_to(checkout).parts)
        root = _above(home, place) if _alike(reversed(home.parts), reversed(here.parts)) >= place else None
        if root and inside and not target.is_relative_to(root):  # The plan has another place now.
            root = None
        # Each end of its path, from the longest, below what may have been the first checkout: a folder that is gone, or
        # the root of one.
        ends = {end: above for above in reversed((target, *target.parents))
                if (not os.path.isdir(above) or os.path.lexists(above / ".git"))
                and holds(end := checkout / target.relative_to(above), any)}
        longest = next(filter(holds, ends), None)
    # One whose own repository outlived the plan's was never in that.
    outside = not target.is_relative_to(first) if first else own is not None
    came = checkout / target.relative_to(root) if root and not outside and target.is_relative_to(root) else None
    if came and not os.path.isdir(came):
        came = None
    left = own == first if first else inside and not here.is_relative_to(target)
    now = came or (target if found and not left else None)

    # Where it is if it kept its distance from the plan.
    shared = Path(*home.parts[:_alike(home.parts, target.parts)])
    along = Path(os.path.normpath(here / os.path.relpath(shared, home)))
    beside = along / target.relative_to(shared)
    near = [beside] if beside != now and git_files.checkout(beside) == checkout else []
    if checkout:
        rival = any(holds(folder, any) for folder in near) or longest not in (None, now)
    else:  # A folder beside the plan came along with it. One around it is there anyway.
        rival = any(holds(folder) or not here.is_relative_to(folder) and os.path.isdir(folder) for folder in near if kept)
    settled = outside or beside == now and (first or now == target)
    held = (root, checkout) if root else (here, here)
    if now and (settled or holds(now) and not rival):
        return Moved(home, *held, now)
    # A plan that is still at its old place in this checkout too was copied, and its target with it.
    copied = root is not None and os.path.isdir(checkout / home.relative_to(root))
    if kept and near and holds(beside, any if copied else all):
        return Moved(home, shared, along, beside, False)
    if root or not ends:
        return Moved(home, *held, came, False)
    end, above = next(iter(ends.items()))
    return Moved(home, above, checkout, end, False)


def _saved_path(path: str) -> Path:
    """A path a record keeps, in the parts this system reads where Windows wrote it."""
    windows = PureWindowsPath(path)
    return Path(windows.as_posix() if windows.drive else path)


def _left(here: Path, named) -> Path | None:
    """The folder a record names for the plan that is `here` now, or None where it names none or this one."""
    if not isinstance(named, str) or (home := _saved_path(named)) == here:
        return None
    with suppress(OSError):  # A path from elsewhere may be closed to this user here.
        if storage.same_file(home, here):
            return None
    return home


def set_up_here(planning_dir: Path) -> bool:
    """Whether the plan's last setup ran where the plan is now."""
    from ..implement.state import load_implementation_config

    return _left(storage.real_path(planning_dir), load_implementation_config(planning_dir).get("planning_dir")) is None


# Setup keeps the targets of earlier setups that its own took over, each with the planning folder it was set up in.
EARLIER = "earlier_targets"


def _setups(planning_dir: Path) -> list[dict[str, str]]:
    """The setups whose target is the plan's in another checkout: those the last one took over and, once the plan left the
    folder it ran in, that one."""
    from ..implement.state import load_implementation_config

    config = load_implementation_config(planning_dir)
    earlier = config.get(EARLIER)
    found = [*(earlier if isinstance(earlier, list) else []),
             *([config] if _left(storage.real_path(planning_dir), config.get("planning_dir")) else [])]
    return [setup for setup in found if isinstance(setup, dict)
            and all(isinstance(setup.get(key), str) for key in ("planning_dir", "target_dir"))]


def taken_over(planning_dir: Path, target_dir: Path) -> list[dict[str, str]]:
    """The earlier targets a setup for `target_dir` keeps: what was recorded for them was recorded for this one, in another
    checkout. A setup for another target keeps none."""
    from ..implement.state import load_implementation_config

    config, target = load_implementation_config(planning_dir), storage.real_path(target_dir)
    last = {key: value for key in ("planning_dir", "target_dir") if isinstance(value := config.get(key), str)}
    if len(last) < 2 or last["target_dir"] != str(target) and not _same_target(planning_dir, target, last):
        return []
    kept = {setup["target_dir"]: {key: setup[key] for key in last} for setup in (*_setups(planning_dir), last)}
    return [setup for name, setup in kept.items() if name != str(target)]


def _same_target(planning_dir: Path, target: Path, last: dict[str, str]) -> bool:
    """Whether a target is the last setup's in this checkout. Where the plan's move does not tell, such as for code in a
    repository of its own that was cloned too, the files recorded in it do."""
    here = storage.real_path(planning_dir)
    if (home := _left(here, last["planning_dir"])) is None:  # A setup up to 0.10.0 kept the first checkout's target.
        twin = twin_target(planning_dir, _saved_path(last["target_dir"]))
        return twin is not None and storage.real_path(twin) == target
    code = _recorded_code(planning_dir, last["target_dir"])
    moved = _followed(here, home, last["target_dir"], code)
    if moved.sure and moved.target and str(moved.target) != last["target_dir"]:
        return storage.real_path(moved.target) == target
    hashed = [name for name, value in code.items() if value]
    return not hashed or any(os.path.lexists(target / name) for name in hashed)


def twin_target(planning_dir: Path, target_dir: Path) -> Path | None:
    """This checkout's folder at the place of a target in another checkout that holds the plan too, or None for any other
    target."""
    here = storage.real_path(planning_dir)
    checkout, other = git_files.checkout(here), git_files.checkout(target_dir)
    if checkout is None or other is None or checkout == other or not os.path.isdir(other / here.relative_to(checkout)):
        return None
    return checkout / target_dir.relative_to(other)


def target_warnings(planning_dir: Path, target_dir: Path, building: bool = True) -> list[str]:
    """What to know about a plan's target before a check runs: that it is another checkout which holds the plan too, as a
    setup up to 0.10.0 could leave it, or, where sections are left to build, that this checkout is new to the plan."""
    from ..implement.state import load_implementation_config

    if twin := twin_target(planning_dir, target_dir):
        return [f"This plan works on {target_dir}, another checkout that holds the plan too, as its last setup said. To work on "
                f"this one instead, run {_setup_command(planning_dir, twin)}"]
    last = load_implementation_config(planning_dir)
    home = _left(storage.real_path(planning_dir), last.get("planning_dir"))
    if home is None or last.get("target_dir") == str(target_dir) or not building:
        return []
    return [f"This plan was last set up in {home}; here it works on {target_dir}. Install the project's dependencies before a "
            "check runs, as a worktree inside another checkout may otherwise load that one's packages, and run implement-setup."]


def _followed(here: Path, home: Path, target: str, code: dict) -> Moved:
    """Where a plan's target is now. Until a record tells what is in it, its folder has to, unless the plan is still in the
    first checkout too, which tells its root."""
    moved = relocation(here, home, _saved_path(target), code)
    if any(code.values()) or moved.sure and os.path.isdir(home):
        return moved
    folder = relocation(here, home, _saved_path(target), {".": "a folder"})
    return folder if folder.sure else moved._replace(sure=False)


def _moved(planning_dir: Path, named, target: str, code: dict) -> Moved | None:
    """How a plan came here since it saved the folder it was in, `named`, and a target that held the files in `code`, or
    None if it was here then. The target of an earlier setup is wherever the plan's own is now."""
    from ..implement.state import TargetUnsure, load_implementation_config

    here, config = storage.real_path(planning_dir), load_implementation_config(planning_dir)
    setup = next((setup for setup in _setups(planning_dir) if setup["target_dir"] == target), None)
    if setup is None and "target_dir" not in config:  # Even one that kept no target ran after what was saved before.
        named = config.get("planning_dir", named)
    home = _left(here, named)
    if setup is None:
        return _followed(here, home, target, code) if home else None
    later = _left(here, setup["planning_dir"])  # Where the plan was set up after it saved this, if it moved in between.
    try:
        now, sure = target_directory(planning_dir), True
    except TargetUnsure as exc:
        now, sure = exc.guess, False
    if now == _saved_path(target) and (home if isinstance(named, str) else later) is None:
        return None  # Made here, wherever the last setup ran.
    home = later or home
    return relocation(here, home or here, _saved_path(target), code)._replace(target=now, sure=sure)


def came_from(planning_dir: Path, target_dir: Path, saved: dict, code: dict) -> Moved | None:
    """How a plan and this target came from the folders a saved record names, if both did. `code` holds what it hashed."""
    if not isinstance(saved.get("target_dir"), str):
        return None
    moved = _moved(planning_dir, saved.get("planning_dir"), saved["target_dir"], code)
    return moved if moved and moved.target and storage.real_path(moved.target) == storage.real_path(target_dir) else None


def _recorded_code(planning_dir: Path, target_dir: str) -> dict[str, str | None]:
    """The files a plan's completion records hashed in a target, each as the latest record saw it."""
    from ..implement.state import load_implementation_state

    code = {}
    records = [record for record in load_implementation_state(planning_dir).get("completed_sections", {}).values()
               if isinstance(record, dict)]
    for record in sorted(records, key=lambda record: str(record.get("completed_at") or "")):
        if hashed := hashed_code(record):
            code.update(hashed if record["input_snapshot"].get("target_dir") == target_dir else {})
    return code


def hashed_code(record: dict) -> dict[str, str | None]:
    """The files a completion record hashed, by path."""
    snapshot = record.get("input_snapshot")
    return snapshot["code"] if isinstance(snapshot, dict) and isinstance(snapshot.get("code"), dict) else {}


def captured_in(result) -> str | None:
    """The planning folder a verification result was captured or typed in, if it names one."""
    receipt = result.get("snapshot") if isinstance(result, dict) else None
    homes = (saved.get("planning_dir") for saved in (receipt, result) if isinstance(saved, dict))
    return next((home for home in homes if isinstance(home, str)), None)


def made_in(planning_dir: Path, record: dict, moved: Moved) -> str:
    """The planning folder a completion record was made in or, where its run was only saved in this one, the target of it."""
    named = captured_in(record.get("verification_result")) or str(moved.home)
    return named if _left(storage.real_path(planning_dir), named) else record["input_snapshot"]["target_dir"]


def recorded_move(planning_dir: Path, record: dict) -> Moved | None:
    """How a plan moved since a completion record was made, if it did."""
    snapshot = record.get("input_snapshot")
    if not (isinstance(snapshot, dict) and isinstance(snapshot.get("target_dir"), str)):
        return None
    return _moved(planning_dir, captured_in(record.get("verification_result")), snapshot["target_dir"], hashed_code(record))


def evidence_move(planning_dir: Path, record: dict, moved: Moved | None) -> Moved | None:
    """The move by which to read a record's compatibility pair: it names the folder the record was made in, which the plan
    may have left before its last setup."""
    here = storage.real_path(planning_dir)
    if (home := _left(here, captured_in(record.get("verification_result")))) is None:
        return moved
    return moved._replace(home=home) if moved else Moved(home, here, here, None)


def recorded_target(planning_dir: Path, record: dict) -> tuple[Path | None, bool]:
    """Where the target that a completion record hashed its files in is now, if anything tells, and whether that is
    sure."""
    moved = recorded_move(planning_dir, record)
    if moved is None:
        return _saved_path(record["input_snapshot"]["target_dir"]), True
    return moved.target and storage.real_path(moved.target), moved.sure


def _code_observation(path: Path, name: str, inside: Callable[[Path], bool]) -> str | None:
    """Hash an owned tree, retaining directory links without traversing them. `name` is its path in the target, and `inside`
    tells whether a folder is still there once its links are followed."""
    if name != "." and not inside(path.parent):
        raise ValueError(f"Observed code path must stay within the target directory: {name}")
    plain = stat.S_ISREG(_mode(path, follow_symlinks=False))  # Such a file lies where its folder does.
    if not plain:
        if path.is_symlink():
            linked_mode = _mode(path)
            if not linked_mode or stat.S_ISDIR(linked_mode):
                return "link:" + digest({"link": os.readlink(path), "target_type": "directory" if linked_mode else "missing"})
        if not inside(path):
            raise ValueError(f"Observed code path must stay within the target directory: {name}")
    try:
        if not plain and path.is_dir():
            return "directory:" + digest({
                child.name: _code_observation(child, child.name if name == "." else f"{name}/{child.name}", inside)
                for child in sorted(path.iterdir())
                if not (child.name in TOOL_FOLDERS and child.is_dir())
                and not child.name.endswith(BYTECODE_SUFFIXES)
            })
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError(f"Observed code path is not a regular file: {name}")
            return _sha256(handle)
    except (FileNotFoundError, NotADirectoryError):  # A file may have taken the place of its folder.
        return None


def _sha256(stream: BinaryIO) -> str:
    """The hash of a file, read in parts: one may be larger than memory, or take longer than a hook has."""
    found = hashlib.sha256()
    while part := stream.read(1 << 18):
        answer_time.check()
        found.update(part)
    return found.hexdigest()


def _inside(target_dir: Path) -> Callable[[Path], bool]:
    """Tells whether a path lies in the target once its links are followed, looked up once for each: a large project has
    many files to a folder."""
    return cache(lambda path: storage.real_path(path).is_relative_to(target_dir))


def code_observations(target_dir: Path, paths) -> dict[str, str | None]:
    result, inside = {}, _inside(target_dir)
    for name in sorted(set(paths)):
        relative = Path(name)
        normalized = relative.as_posix()
        if not name or relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Observed code path must stay within the target directory: {name}")
        result[normalized] = _code_observation(target_dir / normalized, normalized, inside)
    return result


def regular_tree_observations(target_dir: Path, paths, *, allow_missing: bool = False) -> tuple[dict, set]:
    """Observe explicit compatibility inputs, including ignored files and file modes.

    Links and special files are unsupported rather than partially attested. Only
    known cache/dependency directories are omitted while traversing a tree; all
    regular files and explicit roots are observed. Inodes detect source/check
    aliases in memory; portable receipts contain hashes.
    """
    target_dir = target_dir.resolve()
    inodes = set()

    def observe(path: Path):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError(f"Compatibility inputs must not contain symlinks: {path}")
        if stat.S_ISDIR(info.st_mode):
            children = {child.name: observe(child) for child in sorted(path.iterdir())
                        if not (child.name in TOOL_FOLDERS
                                and stat.S_ISDIR(child.lstat().st_mode))}
            return {"mode": stat.S_IMODE(info.st_mode), "children": children}
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Compatibility inputs must be regular files: {path}")
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"Compatibility inputs must be regular files: {path}")
            inodes.add((info.st_dev, info.st_ino))
            return {"mode": stat.S_IMODE(info.st_mode), "content": _sha256(handle)}

    observations = {}
    for name in paths:
        relative = Path(name)
        if not name or relative.anchor or ".." in relative.parts:
            raise ValueError(f"Compatibility inputs must stay within the target directory: {name}")
        path = target_dir / relative
        for parent in (path, *path.parents):
            if parent == target_dir:
                break
            if parent.is_symlink():
                raise ValueError(f"Compatibility inputs must not contain symlinks: {parent}")
        try:
            observations[relative.as_posix()] = digest(observe(path))
        except FileNotFoundError as exc:
            if not allow_missing:
                raise ValueError(f"Compatibility input is missing: {name}") from exc
            observations[relative.as_posix()] = None
    return observations, inodes


def contract_inputs(planning_dir: Path, section: str, moved: Moved | None = None) -> tuple[dict, set[str]]:
    """A section's contract and the paths it owns. Documents outside the plan's folder go by their full path or, for a
    plan that `moved` since, by the path a record made before that has for them."""
    return _bound_contract_inputs(planning_dir, section, prepared_contract(planning_dir), moved)


def _bound_contract_inputs(planning_dir: Path, section: str, prepared: dict | None,
                           moved: Moved | None = None) -> tuple[dict, set[str]]:
    """Share one freshly validated descriptor within a single input observation."""
    contract, owned = session.cached_analysis("completion_contract", (planning_dir, section, moved),
                                             lambda observe: _contract_inputs(planning_dir, section, observe, moved))
    return ({**contract, "shared_plan": digest(prepared)} if prepared is not None else contract), owned


def _contract_inputs(planning_dir: Path, section: str, observe, moved: Moved | None) -> tuple[dict, set[str]]:
    def named(path: Path) -> str:
        if path.is_relative_to(planning_dir):
            return str(path.relative_to(planning_dir))
        return str(moved.then / path.relative_to(moved.now) if moved and path.is_relative_to(moved.now) else path)

    # Directory identities cover newly selected artifacts; reads observe exact files.
    for path in (planning_dir, planning_dir / "sections", planning_dir / "implementation"):
        observe(path)
    source = artifacts.planning_config(planning_dir).get("initial_file")
    if isinstance(source, str) and source.strip():
        observe(planning_dir / storage.expand_home(source))
    progress = sections.check_section_progress(planning_dir)
    if progress.get("state") != "complete" or section not in progress["sections"]:
        raise ValueError(f"Cannot observe an absent section or incomplete index: {section}")
    dependencies = sections.dependency_graph(planning_dir, progress)
    predecessors = sections.transitive_section_predecessors(section, dependencies)
    selected = sorted({section, *predecessors})
    contract = {}
    requirements = set()
    owned = set()
    seeds = []
    for name in selected:
        text = storage.read_text(planning_dir / "sections" / f"{name}.md")
        seeds.append((planning_dir / "sections" / f"{name}.md", text))
        contract[f"section:{name}"] = digest(text)
        requirements.update(context.context_requirement_ids(text))
        if name == section:
            owned.update(ownership.extract_section_owned_paths(text))
    contract["configuration"] = digest({
        "depth": artifacts.planning_depth(planning_dir),
        "project": progress["project_config"],
        "dependencies": {name: dependencies.get(name, []) for name in selected},
    })
    sources = artifacts.planning_artifacts(planning_dir)
    sources["spec"] = artifacts.requirement_source_spec(planning_dir)
    section_paths = {planning_dir / "sections" / f"{name}.md" for name in selected}
    for name in ("spec", "plan", "tdd", "decisions", "risks"):
        path = sources.get(name)
        if not path or path in section_paths:
            continue
        text = artifacts.planning_artifact_text(planning_dir, name, path)
        blocks = [body for _, body, ids in context.context_blocks(text)
                  if not ids or not requirements or ids.intersection(requirements)]
        contract[name] = digest({"path": named(path), "blocks": blocks})
        seeds.append((path, "\n\n".join(blocks)))
    from ..plan.context_links import linked_contracts

    known = section_paths | {path for path in sources.values() if path}
    for path, excerpts in linked_contracts(planning_dir, seeds=seeds, known_paths=known).items():
        contract[f"link:{named(path)}"] = digest([text for _, _, text in excerpts])
    return contract, owned


def contract_snapshot(planning_dir: Path, section: str, *, target_dir=None, files=()) -> dict:
    """Separate contract freshness from code observations changed by later sections."""
    target = target_directory(planning_dir, target_dir)
    contract, owned = _bound_contract_inputs(planning_dir, section, prepared_contract(planning_dir, target))
    return {"version": 1, "contract": contract, "target_dir": str(target),
            "code": code_observations(target, owned | set(files))}


def filesystem_paths(target_dir: Path) -> list[Path]:
    return _filesystem_paths(target_dir, include_directories=False)


def _filesystem_paths(target_dir: Path, *, include_directories: bool) -> list[Path]:
    paths = []
    for directory, directories, files in storage.walk(target_dir):
        # A state folder's hook folders hold the guard's denial log and the briefs' records, written at any time.
        in_state_folder = os.path.basename(directory) in policy.STATE_DIRS
        directories[:] = [name for name in directories if name not in TOOL_FOLDERS
                          and not (in_state_folder and name in policy.HOOK_FOLDERS)]
        paths.extend(Path(directory) / name for name in directories
                     if include_directories or (Path(directory) / name).is_symlink())
        paths.extend(Path(directory) / name for name in files if not name.endswith(BYTECODE_SUFFIXES))
    return paths


def source_paths(target_dir: Path) -> dict[Path, list[str]]:
    """Map source paths to staged gitlink identities, never follow directory links."""
    try:
        result = subprocess.run(["git", "ls-files", "-z", "-t", "--stage", "--cached", "--others", "--exclude-standard", "--", "."],
                                cwd=storage.looked_up(target_dir), capture_output=True, timeout=answer_time.left(GIT_TIMEOUT_SECONDS),
                                env={**os.environ, **git_listing.C_LOCALE})
        if result.returncode == 0 and not (target_dir / ".git").exists():
            # An ignored nested workspace can return success with no source paths.
            # Check its parent so the target's own ignore rules remain authoritative.
            ignored_target = subprocess.run(["git", "check-ignore", "-q", "--no-index", "--", target_dir.name],
                                            cwd=target_dir.parent, capture_output=True, timeout=answer_time.left(GIT_TIMEOUT_SECONDS))
            if ignored_target.returncode == 0:
                result = None
    except FileNotFoundError:  # No Git to run, or no folder to run it in.
        result = None
    except NotADirectoryError:  # A file in the folder's place, or on Windows no folder; one past its path limit too.
        if os.path.isdir(target_dir):
            raise
        result = None
    if result is not None and result.returncode == 0:
        git_listing.refuse_unopened(target_dir, result.stderr, shared=True)
        linked = cache(lambda folder: git_listing.linked(target_dir, folder))
        paths, folders = {}, []
        for entry in filter(None, result.stdout.split(b"\0")):
            answer_time.check()
            tag, separator, name = entry.partition(b" ")
            metadata = None
            if not separator or tag not in {b"?", b"H", b"S", b"M"}:
                raise ValueError("Invalid tagged Git source inventory.")
            if tag != b"?":
                header, separator, name = name.partition(b"\t")
                fields = header.split()
                if not separator or len(fields) != 3:
                    raise ValueError("Invalid staged Git source inventory.")
                if fields[0] == b"160000":
                    metadata = header.decode("ascii")
            relative = Path(os.fsdecode(name))
            if not relative.parts or relative.anchor or ".." in relative.parts or linked(relative.parent):
                raise ValueError(f"Observed repository boundary must stay within the target directory: {relative}")
            if tag == b"?" and cache_artifact(relative.as_posix()):
                continue  # As in the walk without Git: a test run writes these.
            path = target_dir / relative
            found = git_listing.look_up_entry(path)
            if path not in paths:
                paths[path] = []
                if found and stat.S_ISDIR(found.st_mode):
                    folders.append(path)
            if metadata:
                paths[path].append(metadata)
        for path in folders:
            if path.is_dir():
                resolved = path.resolve()
                if resolved == target_dir or not resolved.is_relative_to(target_dir):
                    raise ValueError(f"Observed repository boundary must stay within the target directory: {path}")
                nested = (source_paths(path) if storage.looked_up(path / ".git").exists()
                          else {child: [] for child in filesystem_paths(path)})
                for child, metadata in nested.items():
                    paths.setdefault(child, []).extend(metadata)
    else:
        try:
            paths = {path: [] for path in filesystem_paths(target_dir)}
        except PermissionError as exc:
            raise git_listing.unlisted_by_git(exc, result and result.stderr) from exc
    return paths


def source_identities(target_dir: Path, paths: dict[Path, list[str]], observed: list[str]) -> dict[str, dict]:
    """Hash observed files; bind links and directories without reading outside the target."""
    identities, inside = {}, _inside(target_dir)
    for name in observed:
        path = target_dir / name
        mode = _mode(path, follow_symlinks=False)
        linked_mode = _mode(path) if stat.S_ISLNK(mode) else None
        if linked_mode is not None and (not linked_mode or stat.S_ISDIR(linked_mode)):
            if not inside(path.parent):
                raise ValueError(f"Observed code path must stay within the target directory: {name}")
            # Bind the entry, never enumerate linked directories or read outside source roots.
            identity = {"content": None, "mode": stat.S_IMODE(mode), "link": os.readlink(path),
                        "target_type": "directory" if linked_mode else "missing"}
        elif not stat.S_ISREG(mode) and path.is_dir():
            identity = {"content": None, "mode": stat.S_IMODE(path.stat().st_mode), "target_type": "directory"}
        else:
            content = _code_observation(path, name, inside)
            identity = {"content": content, "mode": stat.S_IMODE(path.lstat().st_mode) if content is not None else None,
                        "link": None if linked_mode is None else os.readlink(path)}
        if metadata := paths[path]:
            identity["gitlink"] = sorted(metadata)
        identities[name] = identity
    return identities


def written_records(planning_dir: Path, names: list[str]) -> set[Path]:
    """The records nicodeen writes in a planning directory: configuration, state, progress, locks, verification and
    review records, scores and section files, without plan documents such as `decisions.md` or `traceability.md`.

    A directory in the set covers everything inside it.
    """
    records = {planning_dir / name for name in (".zagrosi-project", ".deep-project", "implementation/verification",
                                               "implementation/code_review")}
    records.update(planning_dir / state / name for state in policy.STATE_DIRS
                   for name in ("scores", "report.html", *policy.HOOK_FOLDERS))
    records.update(planning_dir / "sections" / f"{name}.md" for name in ["index", *names])
    records.update(planning_dir / "implementation" / name for name in (
        "zagrosi_implement_config.json", "deep_implement_config.json", "zagrosi_implement_state.json",
        "deep_implement_state.json", *policy.PROGRESS_FILES, *policy.PLAN_LOCKS, "debug.json", "provenance.json",
    ))
    ignore = planning_dir / "implementation" / ".gitignore"
    with suppress(OSError):  # a user's own ignore file stays a source input, as does one nicodeen cannot read
        if not os.path.lexists(ignore) or storage.owns_plan_ignore(ignore):  # Missing, another run may be about to write it.
            records.add(ignore)
    records.update(planning_dir / name for name in (
        "zagrosi_plan_config.json", "deep_plan_config.json", "forge-report.md",
    ))
    return records


def planning_records(planning_dir: Path, names: list[str]) -> set[Path]:
    """nicodeen's own records in a planning directory, plan documents included: neither receipts nor provenance maps
    count them as code. A directory in the set covers everything inside it."""
    return written_records(planning_dir, names) | {
        path for path in artifacts.planning_artifacts(planning_dir).values() if path}


def plan_files(planning_dir: Path, names: list[str]) -> set[Path]:
    """The plan's records with its generated state directories (`.nicodeen`, or Forge-era `.forge`), section files and
    source brief, which are never code."""
    records = planning_records(planning_dir, names)
    records.update(planning_dir / state for state in policy.STATE_DIRS)
    records.update((planning_dir / "sections").glob("*.md"))
    if spec := artifacts.requirement_source_spec(planning_dir):
        records.add(spec)
    return records


def plan_scope(planning_dir: Path, target_dir: Path) -> set[Path]:
    """What holds the plan rather than code: its whole folder, or only its files when the plan sits at the target
    root, whose folder holds the code too. A directory in the set covers everything inside it."""
    return plan_files(planning_dir, []) if planning_dir == target_dir else {planning_dir}


def covered(path: Path, paths: set[Path]) -> bool:
    """Whether `path` is one of `paths`, inside one of them or the temporary file with which another run replaces one: a
    lookup for it and each of its parents, never a scan of `paths`, which can hold every record of a plan."""
    return path in paths or not paths.isdisjoint(path.parents) or storage.replaced_by(path) in paths


def uncovered_names(target_dir: Path, paths: Iterable[Path], by: set[Path]) -> list[str]:
    """The POSIX names in the target of those `paths` that `by` does not cover. A folder's place is looked up once for all
    its files, as a large project has many of them."""
    @cache
    def start(folder: str) -> str | None:
        """How the names of a folder's files start, or None where `by` covers them all."""
        if not by.isdisjoint((Path(folder), *Path(folder).parents)):
            return None
        inner = Path(folder).relative_to(target_dir).as_posix()
        return "" if inner == "." else f"{inner}/"

    names = []
    for path in paths:
        if path == target_dir:
            names.extend([] if covered(path, by) else ["."])
        elif path not in by and storage.replaced_by(path) not in by:
            folder, name = os.path.split(path)
            if (before := start(folder)) is not None:
                names.append(before + name)
    return names


def verification_snapshot(planning_dir: Path, target_dir: Path, section: str | None = None) -> dict:
    """Bind verification to source files and link identities, without traversing linked directories."""
    return verification_coverage(planning_dir, target_dir, section, ())[0]


def verification_coverage(planning_dir: Path, target_dir: Path, section: str | None,
                          required_sources: tuple[str, ...]) -> tuple[dict, list[str]]:
    """Return the snapshot and any requested paths absent from the same source observation."""
    prepared = prepared_contract(planning_dir, target_dir)
    names = sections.check_section_progress(planning_dir).get("sections", [])
    if not names or (section and section not in names):
        raise ValueError("Verification requires a complete section index.")
    contracts, owned = {}, set()
    for name in names:
        contracts[name], section_owned = _bound_contract_inputs(planning_dir, name, prepared)
        owned.update(section_owned)
    sources = artifacts.planning_artifacts(planning_dir)
    sources["spec"] = artifacts.requirement_source_spec(planning_dir)
    authoritative = {
        name: {"path": str(storage.real_path(path)), "content": storage.read_text(path) if path.is_file() else None}
        for name, path in sources.items() if path and name != "traceability"
    }
    contracts["artifacts"] = authoritative
    contracts["planning_config"] = artifacts.planning_config(planning_dir)
    excluded = planning_records(planning_dir, names)
    paths = source_paths(target_dir)
    if planning_dir.is_relative_to(target_dir):
        from ..core import managed_path

        # Removing a binding must not revive a receipt whose driver was outside the snapshot.
        # The map defines required sources even when the project ignores it in Git.
        feature_map = target_dir / policy.FEATURE_MAP
        try:
            if managed_path.check_managed_path(target_dir, feature_map, single_link=True):
                paths.setdefault(feature_map, [])
        except (OSError, ValueError):
            # Keep ordinary checks available without traversing a link. Distinguish an
            # inaccessible map from an absent one so removing it still invalidates a run.
            contracts["feature_map"] = "unavailable"
    for name in sorted(owned):
        relative = Path(name)
        if not name or relative.anchor or ".." in relative.parts:
            raise ValueError(f"Observed code path must stay within the target directory: {name}")
        path = target_dir / relative
        if path != target_dir and not storage.real_path(path.parent).is_relative_to(target_dir):
            raise ValueError(f"Observed code path must stay within the target directory: {name}")
        entries = [path]
        if not path.is_symlink() and path.is_dir():
            entries.extend(_filesystem_paths(path, include_directories=True))
        for entry in entries:
            if (entry not in paths and entry != target_dir and not entry.is_symlink()
                    and (entry / ".git").exists()):
                for child, metadata in source_paths(entry).items():
                    existing = paths.setdefault(child, [])
                    existing.extend(value for value in metadata if value not in existing)
            paths.setdefault(entry, [])
    # Receipt/report writes may create these containers; ordinary children remain inputs.
    containers = {planning_dir / "implementation", *(planning_dir / state for state in policy.STATE_DIRS)}
    observed = uncovered_names(target_dir, (path for path in paths if path not in containers), excluded)
    # Finish's learning step may add lessons after the integration capture; other files beside them still count.
    observed = [name for name in observed if not (
        is_statement(name) or lessons.is_lesson_path(name) or artifacts.is_project_record(name))]
    identities = source_identities(target_dir, paths, observed)
    snapshot = {"version": 1, "planning_dir": str(planning_dir), "target_dir": str(target_dir),
                "section": section, "contract_digest": digest(contracts), "source_digest": digest(identities),
                "source_file_count": len(identities)}
    return snapshot, [name for name in required_sources if name not in identities]
