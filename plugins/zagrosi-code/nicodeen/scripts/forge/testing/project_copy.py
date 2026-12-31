"""Run a project's tests in a throwaway copy: what is copied, how a command and its paths lead there, and an environment without secrets."""

from __future__ import annotations

import glob
import os
import re
import shutil
from collections.abc import Iterable, Iterator
from contextlib import suppress
from pathlib import Path, PurePosixPath

from ..core import tool_files
from ..core.child_process import execute
from ..core.git_files import git_names, git_output, git_result
from ..core.wording import some
from . import linked_packages

OUTPUT_LIMIT = 2000
IGNORED_COPY_BYTES = 256 << 20
SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSW|_PASS$|PWD$|CREDENTIAL|PRIVATE|API_?KEY|ACCESS_?KEY|AUTH(?!OR)|(^|_)KEY$|DSN$",
                         re.IGNORECASE)
URL_CREDENTIALS = re.compile(r"://[^/\s:@]+:[^/\s@]+@")
HOMES = ("HOME", "USERPROFILE")
GIT_LOCATION = frozenset({"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_COMMON_DIR",
                          "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX"})
# Where uv run, hatch run and tox install a project, and where cargo builds it: a copy would take its place there, and be gone afterwards.
WRITTEN = frozenset({"UV_PROJECT_ENVIRONMENT", "HATCH_ENV_TYPE_VIRTUAL_PATH", "TOX_WORK_DIR", "CARGO_TARGET_DIR", "CARGO_BUILD_TARGET_DIR"})
# The parts of a word, also of code in it. One with a slash is a path, such as app/[id]/page.tsx or src/{date,sort}.ts, and any other may name programs.
PART = re.compile(r"(?:\{[^\s\"'`{}]*\}|[^\s\"'`;|&<>=,:])+")
PROGRAM = re.compile(r"[\w.+-]+")
# A Python that ignores PYTHONPATH, and so what keeps it in a copy: a program of that name with one of its own options, not swig -python -Iinclude.
ISOLATED = re.compile(r"(?:^|[\s\"'`;|&(])(?!-)(?:[^\s\"'`;|&()=]*[\\/])?(?:python|pypy)[\w.]*[\"']?"
                      r"(?>\s+-(?:[WX]\s*|(?!\w*[cm]))\S+)*?\s+-(?:(?![cm])\w)*[EI]")
ENVIRONMENT = ("pyvenv.cfg", "conda-meta")  # What marks the folder of a Python environment.
COPY_LIMITS = ("The copy holds tracked, untracked and small ignored files, and tracked .env files as Git holds them; "
               ".git, caches, other .env files, ignored folders and virtual environments stay out (run tests through "
               "the target's interpreter path, such as .venv/bin/python -m pytest), and packages in node_modules are linked. "
               "Variables named like secrets are dropped; --keep-env NAME passes one through.")


def planning_prefix(planning: Path | None, target: Path) -> str | None:
    """The planning folder as names from the target begin with it, or None when it stands elsewhere."""
    if planning is None:
        return None
    root, planning = target.resolve(), planning.resolve()
    return planning.relative_to(root).as_posix() + "/" if planning.is_relative_to(root) else None


def is_left_out(name: str, prefix: str | None) -> bool:
    """Paths neither mutated nor copied: caches, environments and the planning folder."""
    return tool_files.is_tool_file(name) or bool(prefix and name.startswith(prefix))


def is_env_file(name: str) -> bool:
    """.env files, copied only when Git tracks them and never mutated."""
    return PurePosixPath(name).name.startswith(".env")


def _fold(name: str) -> str:
    """Windows variable names ignore case."""
    return name.upper() if os.name == "nt" else name


def copy_project(target: Path, planning: Path | None, destination: Path) -> list[str]:
    """Copy source files into the destination and link the packages in node_modules; return what was left out."""
    prefix = planning_prefix(planning, target)
    notes, budget = [], IGNORED_COPY_BYTES
    destination.mkdir(parents=True)
    tracked = set(git_names(target, "ls-files", "-z", "--cached", "--", "."))

    def place(name: str) -> None:
        source, copied = target / name, destination / name
        try:
            copied.parent.mkdir(parents=True, exist_ok=True)
            if source.is_symlink():
                copied.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
            elif source.is_dir():  # A submodule checkout.
                shutil.copytree(source, copied, symlinks=True,
                                ignore=shutil.ignore_patterns(*tool_files.TOOL_FOLDERS, "*.pyc", "*.pyo"))
            elif is_env_file(name):  # Git's copy, so local secrets added to a tracked .env file stay out.
                content = git_output(target, "cat-file", "blob", f":./{name}")
                copied.write_bytes(content)
                if source.read_bytes() != content:
                    notes.append(f"{name} is copied as Git holds it; the working file differs.")
            else:
                shutil.copy2(source, copied)
        except OSError as exc:  # Such as links without Windows symlink rights; shutil.Error is an OSError.
            notes.append(f"Left out of the copy: {name}: {exc}")

    for name in git_names(target, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "."):
        if is_left_out(name, prefix) or not os.path.lexists(target / name) or (is_env_file(name) and name not in tracked):
            continue
        if is_env_file(name) and (target / name).is_symlink():
            notes.append(f"Linked .env file left out of the copy: {name}")
        else:
            place(name)
    # Ignored files such as generated version modules or built extensions; ignored folders stay out.
    for name in git_names(target, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory", "--", "."):
        source = target / name
        if name.endswith("/") or is_left_out(name, prefix) or is_env_file(name) or source.is_symlink() or not source.is_file():
            continue
        if (size := source.stat().st_size) > budget:
            notes.append(f"Ignored file left out over the {IGNORED_COPY_BYTES >> 20} MiB budget: {name}")
            continue
        budget -= size
        place(name)
    # Virtual environments stay out because tools such as uv rewrite them.
    if (target / "node_modules").is_dir():
        try:
            linked_packages.stage(target / "node_modules", destination / "node_modules", target, destination)
        except OSError as exc:
            shutil.rmtree(destination / "node_modules", ignore_errors=True)
            notes.append(f"node_modules is not linked into the copy: {exc}")
    return notes


def may_be(path: str | os.PathLike[str]) -> bool:
    """Whether something is at a path, or may be, as in a folder that is closed to this user. Where a path can lead anywhere, look with os.path:
    before Python 3.14, Path.exists and its like raise below such a folder, and for a name that is too long."""
    try:
        os.lstat(path)
    except OSError as exc:
        return isinstance(exc, PermissionError)
    return True


def _in_copy(path: str, copy: Path, target: Path) -> str:
    """A path into the target as one into the copy, unless only the target has what it leads to, such as .venv or a build."""
    real = Path(os.path.realpath(path))
    if not os.path.isabs(path) or path.startswith("//") or not real.is_relative_to(target):  # A URL has two slashes.
        return path
    # As it is written first: a link inside the target may lead elsewhere in the copy, which can hold another version.
    top = next((folder for folder in (Path(path), *Path(path).parents) if os.path.realpath(folder) == str(target)), None)
    ways = [*([Path(path).relative_to(top)] if top else []), real.relative_to(target)]
    for way in ways:
        if os.path.exists(copy / way) or _held(target, target / way):
            return str(copy / way)
    return path if may_be(real) else str(copy / ways[0])


def _listed(target: Path, path: Path, *new: str) -> bool:
    return bool(git_result(target, "--literal-pathspecs", "ls-files", "-z", "--cached", *new, "--", str(path)).stdout)


def _installed(target: Path, path: Path) -> bool:
    """Whether a place in the target belongs to packages or to a Python environment that is installed there, by whichever name. What Git holds
    does not, as in a project that is such an environment itself."""
    folders = [folder for folder in (path, *path.parents) if folder.is_relative_to(target)]
    return ((tool_files.is_tool_file(path.relative_to(target).as_posix())
             or any(os.path.exists(folder / sign) for folder in folders for sign in ENVIRONMENT)) and not _listed(target, path))


def _held(target: Path, path: Path) -> bool:
    """Whether Git holds a file of the target or would take it with the next commit, or something in a folder of it."""
    return path == target or _listed(target, path, *(() if _installed(target, path) else ("--others", "--exclude-standard")))


def program_for_copy(argv: list[str], copy: Path, target: Path) -> list[str]:
    """A relative program path that only the target has, such as .venv/bin/python, runs from there; one that Git holds and the copy
    lacks belongs to another version of the code. Windows starts a command such as npm, there npm.cmd, only by its full name."""
    program = Path(argv[0])
    if os.name == "nt" and len(program.parts) == 1 and (found := shutil.which(argv[0])):
        return [_in_copy(found, copy, target), *argv[1:]]
    if (not program.is_absolute() and len(program.parts) > 1 and not (copy / program).exists() and may_be(target / program)
            and not _held(target, target / program)):
        return [str(target / program), *argv[1:]]
    return argv


def _spelled(path: Path) -> str:
    """What finds a path as it is, since it can hold a space. Windows takes it with either slash."""
    return re.escape(str(path)).replace(r"\\", r"[\\/]+")


def _paths(target: Path) -> re.Pattern[str]:
    """What finds each full path in a word of a command, after the option that it may follow at once, as in -I/usr/include."""
    root = r"[A-Za-z]:[\\/]" if os.name == "nt" else "/(?!/)"  # What follows the two slashes of a URL is no file.
    return re.compile(rf"(?<![\w.-])(--?[A-Za-z]+)?((?:{_spelled(target)}(?![\w.-])|{root})[^\s\"'`;|&()<>:,=]*)")


def _led(word: str, copy: Path, target: Path) -> str:
    """A word whose paths into the target lead into the copy, through whichever link they go."""
    def moved(found: str) -> str:
        led = _in_copy(found, copy, target)
        return found if led == found else led.replace(os.sep, "/") + "/" * found.endswith(("/", os.sep))  # In code, a backslash would escape.

    return moved(word) if os.path.lexists(word) else _paths(target).sub(lambda match: (match[1] or "") + moved(match[2]), word)


def command_in_copy(argv: list[str], copy: Path, target: Path) -> list[str]:
    """The command as it runs in the copy: a path into the target leads into the copy, also where it is part of a word."""
    return program_for_copy([_led(word, copy, target) for word in argv], copy, target)


def programs(argv: list[str], path: str | None = None) -> list[str]:
    """The programs that a command starts or names, by their full paths, and an empty one where its first is none."""
    parts = (part for word in argv[1:] for part in PART.findall(word) if not {"/", "\\"} & {*part})
    names = dict.fromkeys(name for part in parts for name in PROGRAM.findall(part))
    return [shutil.which(argv[0], path=path) or "", *filter(None, (shutil.which(name, path=path) for name in names))]


def _meant(path: Path) -> Iterator[Path]:
    """A path and, where nothing is there, the files that it stands for: Node runs bench.js by bench, and Windows starts bench.cmd."""
    yield path
    with suppress(OSError):
        if not may_be(path):
            yield from sorted(file for file in path.parent.iterdir() if file.with_suffix("") == path and file.is_file())


def _places(text: str, target: Path) -> Iterator[Path]:
    """The places in the target to which the full paths in a text or a list lead, by whichever name or link."""
    for part in text.split(os.pathsep):
        whole = os.path.isabs(part) and os.path.lexists(part)
        for path in [part] if whole else [found[2] for found in _paths(target).finditer(part)]:
            real = Path(os.path.realpath(path))
            if top := next((folder for folder in (real, *real.parents) if os.path.exists(folder) and folder.samefile(target)), None):
                yield from _meant(target / real.relative_to(top))
            elif target.is_relative_to(real) and re.search(rf"(?<![\w.-]){_spelled(target.relative_to(real))}[\\/]", text):
                yield target  # As in `cd /home/me && python3 shop/run.py`.


def leads_beyond_git(target: Path, texts: Iterable[str]) -> bool:
    """Whether a word or a variable leads to something in the target that Git does not hold, such as PYTHONPATH to a build."""
    return any(not _held(target, place) for text in texts for place in _places(text, target))


def _plainly(text: str, env: dict[str, str]) -> str:
    """What a shell makes of a text: ~ and variables by their values, no quotes and, but on Windows, no backslash before a space."""
    text = re.sub(r"[\"']" if os.name == "nt" else r"\\.|[\"']", lambda found: found[0][1:], text)
    text = re.sub(r"(?<![\w./~-])~(?![\w~-])", lambda _: env.get("HOME") or env.get("USERPROFILE", ""), text)
    return re.sub(r"\$(?:env:)?(\w+)|\$\{(\w+)\}|%(\w+)%", lambda found: env.get(_fold(found[1] or found[2] or found[3]), found[0]), text)


def keep_apart(target: Path, argv: list[str], copy: Path) -> tuple[set[str], str]:
    """For a command that tests other versions than the target's: what Git ignores there and every copy uses, such as a local database, and a
    note on it. Code of the target is refused: a program that Git ignores, such as a build, and whatever Git holds and a word or a variable
    still leads to. Where Python finds its code, only its run shows: see python_in_copy."""
    if ISOLATED.search(" ".join(argv)):
        raise ValueError("With -I or -E, Python ignores what keeps it in a copy, so it may run the project's own code. Leave the option out.")
    env = clean_environment(copy, [], target)[0]
    words = [_plainly(word, env) for word in command_in_copy(argv, copy, target)]
    started, scratch, shared = programs(words, env.get("PATH")), copy.parent.resolve(), set()
    for name, text in [*(("The command", word) for word in [*started, *words]), *(item for item in env.items() if item[0] not in HOMES)]:
        for led in _places(text, target):
            inside = led.relative_to(target).as_posix()
            if not may_be(led) or _installed(target, led) or led.is_relative_to(scratch):
                continue
            if _held(target, led):
                raise ValueError(f"{name} leads to {led}, so each copy would use the project's own. Commands start in the top folder of their copy: "
                                 "name files from there.")
            if text in started:
                raise ValueError(f"Git ignores {inside}, so each copy would run the project's own. Let the command build it there, or use a program "
                                 "from outside the project.")
            shared.add(inside)
    return shared, f"Git ignores {some(sorted(shared))}, so each copy used the project's own." if shared else ""


def _origins(environment: Path) -> Iterator[Path]:
    """The files by which the packages of a Python environment lead to where they were installed from."""
    for packages in (environment / name for kind in ("lib/*/site-packages", "Lib/site-packages") for name in glob.iglob(kind, root_dir=environment)):
        for kind in ("*.pth", "*.egg-link", "__editable__*", "*.dist-info/direct_url.json"):
            yield from (packages / name for name in glob.iglob(kind, root_dir=packages))


def installed_from(folder: Path, target: Path) -> str:
    """What a command did that installed a copy in this folder, as `uv run --active` does, or nothing. A Python environment then leads to what goes away:
    the active one, that of the Python on PATH or one in the project."""
    environments = [*(Path(place) for name in ("VIRTUAL_ENV", "CONDA_PREFIX") if (place := os.environ.get(name))),
                    *(place for name in ("python3", "python") if (found := shutil.which(name)) for place in Path(found).parents[:2]),
                    *(sign.parent for name in ENVIRONMENT for place in (name, f"*/{name}") for sign in target.glob(place))]
    for environment in environments:
        for origin in _origins(environment):
            with suppress(OSError):  # A folder, or closed to this user, who then wrote nothing there.
                if folder.name in origin.read_text(encoding="utf-8", errors="replace"):
                    return (f"installed a copy, which is gone now, into {environment}; install the project there again, as with pip install -e ., "
                            "and leave that out of a command that runs in a copy")
    return ""


def refuse_installed(folder: Path, target: Path) -> None:
    if installed := installed_from(folder, target):
        raise ValueError(f"The command {installed}.")


def check_kept_names(keep: list[str]) -> None:
    if located := sorted((GIT_LOCATION | WRITTEN).intersection(map(_fold, keep))):
        raise ValueError(f"--keep-env cannot pass {', '.join(located)}: it would lead the copy to the real repository, environment or build.")


def clean_environment(copy: Path, keep: list[str], target: Path | None = None) -> tuple[dict[str, str], list[str], list[str]]:
    """Inherited variables without secrets or repository overrides, with the names dropped and those kept on
    request; imports, temporary files, Git, paths into the target and what tools install or build stay in the copy."""
    wanted = {_fold(name) for name in keep}
    scrubbed = {name for name, value in os.environ.items()
                if SECRET_NAME.search(name) or URL_CREDENTIALS.search(value) or name in GIT_LOCATION}
    kept = sorted(name for name in scrubbed if _fold(name) in wanted)
    dropped = sorted(scrubbed.difference(kept))
    env = {name: value for name, value in os.environ.items() if name not in {*dropped, *WRITTEN}}
    if target:  # Such as PYTHONPATH, a list, or NODE_OPTIONS, which holds options as a command does.
        env = {name: value if name in HOMES else _led(value, copy, target) if value.lstrip().startswith("-")
               else os.pathsep.join(_in_copy(part, copy, target) for part in value.split(os.pathsep)) for name, value in env.items()}
    temporary = copy.parent / "tmp"
    temporary.mkdir(exist_ok=True)
    roots = [str(path) for path in (copy, copy / "src") if path.is_dir()]
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": os.pathsep.join([*roots, *filter(None, [env.get("PYTHONPATH")])]),
                "TMPDIR": str(temporary), "TMP": str(temporary), "TEMP": str(temporary), "PWD": str(copy),
                "GIT_CEILING_DIRECTORIES": str(copy.parent)})
    return env, dropped, kept


def run_tests(argv: list[str], copy: Path, env: dict[str, str], timeout: float) -> dict:
    return execute(argv, copy, timeout=timeout, env=env, inherit_env=False, output_limit=OUTPUT_LIMIT)


def passed(result: dict) -> bool:
    """Whether the tests ran to their end and none failed."""
    return result["returncode"] == 0 and not result["timed_out"]


def tails(result: dict) -> dict:
    return {"exit_code": result["returncode"], "stdout_tail": result["stdout"], "stderr_tail": result["stderr"]}


def run_altered(copy: Path, names: list[str], change, argv: list[str], env: dict[str, str], timeout: float) -> dict:
    """Run the tests with each named file replaced by change(name, raw), then restore the files."""
    originals = {name: (copy / name).read_bytes() for name in names}
    try:
        for name, raw in originals.items():
            (copy / name).write_bytes(change(name, raw))
        return run_tests(argv, copy, env, timeout)
    finally:
        for name, raw in originals.items():
            (copy / name).write_bytes(raw)
