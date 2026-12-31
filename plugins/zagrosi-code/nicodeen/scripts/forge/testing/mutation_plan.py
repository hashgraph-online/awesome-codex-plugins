"""Read-only mutation planning. Help can call inspect_project without running repository tools."""

from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from collections.abc import Callable
from functools import cache
from pathlib import Path

from ..changes import git_listing
from ..core import policy, recognize_tests, storage, tool_files
from ..plan import ownership
from . import sealed

TYPESCRIPT = frozenset({".ts", ".tsx", ".mts", ".cts"})
CORE = "@stryker-mutator/core"
RUNNER = "@stryker-mutator/vitest-runner"
PROGRAM = "bin/stryker.js"
PLUGIN = "dist/src/index.js"
DOWNLOAD = (f"Ask for approval to install the latest compatible stable {CORE} and {RUNNER} with npm in a temporary "
            "prefix using the npm cache. Only then pass --allow-download. Project manifests and locks stay unchanged.")


def version(value: str) -> tuple[int, ...]:
    """Only final numeric versions may be interpolated into package requests."""
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}", value):
        return tuple(map(int, value.split(".")))
    return ()


def _matches(value: str, requirement: str) -> bool:
    """The exact, minimum and compatible ranges Stryker publishes. Unknown syntax fails closed."""
    actual = version(value)
    if not actual or not isinstance(requirement, str):
        return False
    for alternative in requirement.split("||"):
        match = re.fullmatch(r"(>=|~|\^)?\s*([0-9.]+)", alternative.strip())
        if match and (minimum := version(match[2])) and actual >= minimum:
            if actual == minimum or match[1] == ">=":
                return True
            if match[1] == "~" and actual[:2] == minimum[:2]:
                return True
            if match[1] == "^" and actual[0] == minimum[0] > 0:
                return True
    return False


def _field(data: dict, section: str, key: str, default=None):
    group = data.get(section)
    return group.get(key, default) if isinstance(group, dict) else default


def compatible(core: dict, runner: dict, vitest: str, node: str | None) -> bool:
    core_version = core.get("version")
    return (bool(version(core_version)) and bool(version(runner.get("version")))
            and _matches(core_version, _field(runner, "peerDependencies", CORE))
            and _matches(vitest, _field(runner, "peerDependencies", "vitest"))
            and (node is None or all(_matches(node, _field(item, "engines", "node", ">=0.0.0"))
                                     for item in (core, runner))))


def _manifest(folder: Path) -> dict:
    path = folder / "package.json"
    try:
        if path.is_file() and not path.is_symlink() and path.stat().st_size <= 1 << 20:
            data = json.loads(path.read_bytes())
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def _ancestors(root: Path, folder: Path):
    while folder.is_relative_to(root):
        yield folder
        if folder == root:
            break
        folder = folder.parent


def local_install(target: Path, package: str, vitest: str, node: str | None = None) -> tuple[Path, str] | None:
    """Keep both plugins together, including when a workspace hoists them to its root."""
    for folder in _ancestors(target, target / package):
        modules = folder / "node_modules"
        core, runner = _manifest(modules / CORE), _manifest(modules / RUNNER)
        if ((modules / CORE / PROGRAM).is_file() and (modules / RUNNER / PLUGIN).is_file()
                and compatible(core, runner, vitest, node)):
            return modules, core["version"]
    return None


def _runner(folder: Path) -> str | None:
    data = _manifest(folder)
    scripts = data.get("scripts")
    runners = ("vitest", "jest", "mocha", "ava")
    if isinstance(scripts, dict):
        for command in [scripts.get("test"), *scripts.values()]:
            if isinstance(command, str) and (match := re.search(r"\b(vitest|jest|mocha|ava)\b", command)):
                return match[1]
    for runner in runners:
        if (any(_field(data, group, runner) is not None for group in ("devDependencies", "dependencies"))
                or any(folder.glob(f"{runner}.config.*"))):
            return runner
    return None


def _typescript(target: Path, package: str) -> tuple[str | None, str | None, str, str, dict]:
    # The nearest explicit runner owns the tests. Its installation can still be hoisted to an ancestor.
    runner = None
    installed = None
    for folder in _ancestors(target, target / package):
        if runner is None:
            runner = _runner(folder)
        if installed is None:
            installed = _manifest(folder / "node_modules/vitest").get("version")
    if runner != "vitest":
        return runner, None, "unsupported", "No Vitest runner selected. Choose an explicit mutation command and --report.", {}
    extra = {"vitest_version": installed if version(installed) else None}
    if not version(installed):
        return "vitest", "stryker", "unavailable", "Install this project's stable Vitest dependencies first.", extra
    if not shutil.which("node"):
        return "vitest", "stryker", "unavailable", "Install Node.js for Vitest and Stryker first.", extra
    if local := local_install(target, package, installed):
        return ("vitest", "stryker", "ready", "Use local Stryker. The gate checks Node compatibility before running.",
                {**extra, "stryker_version": local[1]})
    if not shutil.which("npm"):
        return "vitest", "stryker", "unavailable", "Install npm or provide a compatible local Stryker pair.", extra
    return "vitest", "stryker", "needs-approval", DOWNLOAD, extra


def _sources(target: Path, closed: Callable[[OSError], None]):
    ignored = tool_files.TOOL_FOLDERS | {
        "dist", "build", "coverage", ".next", ".stryker-tmp", *policy.STATE_DIRS}
    # Archived test projects and neighbouring worktrees can dwarf the current project.
    plans = {"planning", ".planning", "docs/development", "docs/plans"}

    def unlisted(error: OSError) -> None:
        folder = Path(error.filename)
        if folder.relative_to(target).as_posix() not in plans and not git_listing.passed_over(folder, target):
            closed(error)  # Unlike a database container's data, it may hold sources.

    for folder, directories, names in storage.walk(target, closed=unlisted):
        here = Path(folder)
        if here != target and (".git" in directories or ".git" in names or here.relative_to(target).as_posix() in plans):
            directories.clear()
            continue
        directories[:] = sorted(set(directories) - ignored)
        for name in names:
            if Path(name).suffix.lower() in TYPESCRIPT or name.endswith(".py"):
                path = here / name
                if not path.is_symlink():
                    yield path.relative_to(target).as_posix()


def _refuse(error: OSError) -> None:
    raise OSError(f"{git_listing.advised(error)} Or pass --file for each file to plan.") from error


def inspect_project(target: Path, files: list[str] | None = None, *,
                    closed: Callable[[OSError], None] = _refuse) -> dict:
    """Use planned paths, including new files, or inventory the tree when no paths are known. `closed` takes why a
    folder that may hold more, one Git does not ignore whole, cannot be listed."""
    target = target.resolve()
    if not target.is_dir():
        raise ValueError("Pass a project directory to --target-dir.")
    if files is None:
        storage.listed(target)

    @cache
    def owner(folder: Path, marker: str) -> str:
        if folder == target or (folder / marker).is_file():
            return folder.relative_to(target).as_posix()
        return owner(folder.parent, marker)

    groups = defaultdict(set)
    for item in _sources(target, closed) if files is None else files:
        path = Path(item)
        if files is not None and (path.anchor or ".." in path.parts
                                  or not storage.resolve_path(target / path).is_relative_to(target)):
            raise ValueError("Use only target-relative source file paths within the project.")
        name = path.as_posix()
        if recognize_tests.is_test_path(name) or tool_files.in_tool_folder(name):
            continue
        suffix = path.suffix.lower()
        if suffix in TYPESCRIPT:
            language, marker = "typescript", "package.json"
        elif suffix == ".py":
            language, marker = "python", "pyproject.toml"
        elif suffix in sealed.COMMENTS:
            language, marker = suffix[1:], "package.json"
        else:
            continue
        groups[owner(target / path.parent, marker), language].add(name)
    packages = []
    for (package, language), names in sorted(groups.items()):
        if language == "typescript":
            runner, tool, status, action, extra = _typescript(target, package)
        elif language == "python":
            runner, tool, status, action, extra = None, "builtin", "ready", "Supply the Python test command after --.", {}
        else:
            runner, tool, status, action, extra = None, None, "unsupported", "Use an explicit tool with --report.", {}
        packages.append({"package": package, "language": language, "files": sorted(names), "runner": runner,
                         "tool": tool, "status": status, "action": action, **extra})
    return {"ready": bool(packages) and all(row["status"] == "ready" for row in packages), "packages": packages}


def preflight(target: Path, documents) -> dict:
    """An advisory from the brief or section ownership. An inventory is a hint, never the gate's scope."""
    try:
        paths = {name for path in documents if path.is_file() and not path.is_symlink()
                 for name in ownership.extract_section_owned_paths(storage.read_text(path))
                 if Path(name).suffix.lower() in TYPESCRIPT | {".py"} and not recognize_tests.is_test_path(name)}
        closed: list[str] = []
        result = inspect_project(target, sorted(paths) if paths else None,
                                 closed=lambda error: closed.append(f"Not inspected: {error}"))
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        return {"ready": False, "packages": [], "error": str(exc)}
    # Preserve the lean preflight budget for projects that only need the built-in tool.
    # Explicit mutation-plan always supplies full file lists and instructions.
    builtin_only = all(package["tool"] == "builtin" for package in result["packages"])
    for package in result["packages"]:
        if builtin_only or not paths:
            package["file_count"] = len(package.pop("files"))
        if builtin_only:
            del package["runner"], package["action"]
    if closed:  # One of them may hold a package that lacks its tools.
        result.update(ready=False, warnings=closed)
    return {"scope": "planned" if paths else "inventory", **result}


def run(args) -> int:
    return sealed._respond(lambda: {"success": True, **inspect_project(storage.resolve_path(args.target_dir), args.planned_files)})
