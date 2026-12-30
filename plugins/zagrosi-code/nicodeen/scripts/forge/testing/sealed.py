"""Sealed acceptance tests: written apart, committed by hash, revealed and gated at Finish.

The seal is tamper-evident and leak-detecting, not secret: a same-user agent can read Git
objects, and one that rewrites the plan config, the implement config and the archive together
can forge a seal. The commitment and the implement-setup pin catch edits to fewer of them; the
canary, folder and history checks catch copies made after sealing.
"""

from __future__ import annotations

import ast
import base64
import binascii
from fnmatch import fnmatch
import gzip
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ..checks import mutable_inputs, verification
from ..core import managed_path, output, storage, wording
from ..core.git_files import git_result, git_text
from ..core.policy import CANARY_PREFIXES, PRODUCT, REQUIREMENT_MARKERS, REQ_ID_RE, SEALED_REFS
from ..core.tool_files import TOOL_FOLDERS, cache_artifact, is_bytecode, is_tool_file
from ..plan import artifacts, gates, sections

DEFAULT_THRESHOLD = 0.6
MAX_FILES, MAX_BYTES = 500, 10 * 1024 * 1024
COMMENTS = {
    **dict.fromkeys((".py", ".rb", ".sh", ".bash", ".pl", ".r", ".ex", ".exs", ".jl", ".ps1"), "#"),
    **dict.fromkeys((".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".java", ".kt", ".kts", ".scala",
                     ".groovy", ".go", ".rs", ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".swift", ".dart", ".php"), "//"),
    **dict.fromkeys((".sql", ".lua", ".hs"), "--"),
}
# Sealed tests may also use these formats; mutation's changed sources stay COMMENTS plus templates.
SEALED_COMMENTS = {**COMMENTS, **dict.fromkeys((".feature", ".robot"), "#"), **dict.fromkeys((".clj", ".cljs", ".cljc"), ";")}
# Explicit selection options; positional filters and project configuration cannot be told apart,
# so the run argv is fixed at Plan and shown at reveal.
FILTER_OPTIONS = frozenset({
    "-k", "-m", "-t", "-g", "-o", "--deselect", "--ignore", "--ignore-glob", "--lf", "--last-failed", "--sw",
    "--stepwise", "--co", "--collect-only", "--override-ini", "--grep", "--testNamePattern", "--testPathPattern",
    "--testPathIgnorePatterns", "--onlyChanged", "--filter", "-run", "--run", "-skip", "--skip", "--tests", "-Dtest",
})
ATTACHED_FILTERS = ("-k", "-m", "-o")  # Python tools also accept -kEXPR, -mEXPR and -oNAME=VALUE.
INTERPRETER = re.compile(r"(python|pypy)[\d.]*(\.exe)?|py(\.exe)?", re.IGNORECASE)
COVERAGE = re.compile(r"coverage[\d.-]*(\.exe)?", re.IGNORECASE)
COVERAGE_VALUES = frozenset({"--concurrency", "--context", "--data-file", "--debug", "--include", "--omit", "--rcfile",
                             "--source"})  # `coverage run` options whose value may be the next word.
# Options of `python -m unittest` and its discover form that take a value, by what they set (unittest/main.py).
UNITTEST_VALUES = {"-s": "start", "--start-directory": "start", "-p": "pattern", "--pattern": "pattern",
                   "-t": "top", "--top-level-directory": "top", "-k": "names", "--durations": ""}
# Discovery enters a folder that holds an __init__.py, whatever the folder's name, and loads a file only under this
# name (VALID_MODULE_NAME in unittest/loader.py).
MODULE_FILE = re.compile(r"[_a-z]\w*\.py", re.IGNORECASE)
# What a unittest test calls or raises to skip itself: the skip decorators, TestCase.skipTest and SkipTest.
SKIPS = frozenset({"skip", "skipIf", "skipTest", "skipUnless", "SkipTest"})
QUOTING = ("implementation/code_review", "implementation/verification")  # Records that quote revealed tests.
COST = {"tokens": "about 15,000-50,000 for one fresh-context test-author run at Plan (estimate)",
        "time": "about 2-6 minutes at Plan; at Finish, one sealed-test run plus the mutation gate"}


class SealError(ValueError):
    def __init__(self, code: str, message: str, **details):
        super().__init__(message)
        self.code, self.details = code, details


@dataclass(frozen=True)
class Archive:
    canary: str
    files: dict[str, bytes]
    folders: list[str]
    run: list[str]
    threshold: float
    base: str | None


def default_policy(choice: str, depth: str, target: Path) -> str | None:
    """Policy saved by new plans: on at standard and deep in a Git repository unless chosen otherwise."""
    if choice != "auto":
        return "required" if choice == "on" else "off"
    if depth not in {"standard", "deep"} or not target.is_dir():
        return None
    from ..team import team_git

    team_git.look_up_repository(target)
    try:
        return "required" if git_result(target, "rev-parse", "--show-toplevel").returncode == 0 else None
    except (OSError, subprocess.SubprocessError):  # No usable Git means no seal store.
        return None


def _policy(record: dict) -> str:
    return "required" if record.get("commitment") or record.get("policy") == "required" else "off"


def setup_summary(config: dict) -> dict:
    record = config.get("sealed_tests")
    return {"policy": _policy(record if isinstance(record, dict) else {}), "cost": COST}


def change_policy(path: Path, config: dict, choice: str, planning: Path) -> list[str]:
    """Save an explicit on/off choice on resume; once tests are sealed or implementation starts, warn instead."""
    record = config.get("sealed_tests")
    record = record if isinstance(record, dict) else {}
    current, policy = _policy(record), "required" if choice == "on" else "off"
    if current == policy:
        return []
    if record.get("commitment") or _started(planning):
        return [f"Sealed tests stay {current}: tests are already sealed or implementation has started."]
    config["sealed_tests"] = {**record, "policy": policy}
    storage.write_json(path, config)
    return []


def _config_path(planning: Path) -> Path:
    legacy = planning / "deep_plan_config.json"
    return legacy if legacy.exists() and not (planning / "zagrosi_plan_config.json").exists() else planning / "zagrosi_plan_config.json"


def _checked(record, source: str) -> dict:
    """A saved sealed_tests object with the field types Forge reads."""
    def text(value) -> bool:
        return value is None or isinstance(value, str)

    history = record.get("history", []) if isinstance(record, dict) else None
    if not (isinstance(record, dict) and record.get("policy") in {None, "required", "off"}
            and text(record.get("commitment")) and text(record.get("target_dir")) and isinstance(history, list)
            and all(isinstance(entry, dict) and isinstance(entry.get("commitment"), str) for entry in history)):
        raise SealError("sealed-invalid-record", f"{source} sealed_tests must be an object with a required or off "
                                                 "policy, text commitment and target, and a list of earlier seals.")
    return record


def _pinned(planning: Path) -> dict | None:
    from ..implement.state import load_implementation_config

    pin = load_implementation_config(planning).get("sealed_tests")
    return None if pin is None else _checked(pin, "Implement config")


def _record(planning: Path) -> dict | None:
    """The plan's seal settings when sealing applies; the implement-setup pin keeps them from being dropped."""
    saved = artifacts.planning_config(planning).get("sealed_tests")
    record = {} if saved is None else _checked(saved, "Plan config")
    applies = _policy(record) == "required"
    if (pin := _pinned(planning)) is not None:
        seals = {record.get("commitment"), *(entry["commitment"] for entry in record.get("history", []))}
        if not applies or (pin.get("commitment") is not None and pin["commitment"] not in seals):
            raise SealError("sealed-missing", "Implementation started under sealed tests the plan config no longer "
                                              "holds; restore its sealed_tests record.")
    return record if applies else None


def pin(planning: Path) -> dict:
    """Implement-config entry binding the seal that applied when implementation started; later setups keep it."""
    kept = _pinned(planning)
    if kept is None and (record := _record(planning)):
        kept = {"commitment": record.get("commitment")}
    return {} if kept is None else {"sealed_tests": kept}


def _target(planning: Path, explicit, record: dict) -> Path:
    from ..implement.state import load_implementation_config

    if explicit is None and not load_implementation_config(planning).get("target_dir") and record.get("target_dir"):
        explicit = record["target_dir"]
    return mutable_inputs.target_directory(planning, explicit)


def _started(planning: Path) -> bool:
    return any((planning / "implementation" / name).exists()
               for name in ("zagrosi_implement_config.json", "deep_implement_config.json"))


def _receipt_path(planning: Path, name: str = "sealed") -> Path:
    return planning / "implementation" / "verification" / f"{name}.json"


def _reveal_record(planning: Path) -> dict:
    path = _receipt_path(planning, "sealed-reveal")
    record = storage.load_json(path) if managed_path.check_managed_path(planning, path) else {}
    valid = (isinstance(record, dict) and isinstance(record.get("commitment"), str)
             and isinstance(record.get("revealed_at", ""), str) and all(
                 isinstance(record.get(key), list) and all(isinstance(name, str) for name in record[key])
                 for key in ("files", "folders")))
    return record if valid else {}


def _allowed(planning: Path, record: dict, archive: Archive | None = None) -> set[str]:
    """Folders an earlier reveal wrote for this plan: the current seal's, matching its archive, or a replaced seal's."""
    previous = _reveal_record(planning)
    seals = {entry["commitment"] for entry in record.get("history", [])}
    if archive is None or (previous.get("files") == sorted(archive.files) and previous.get("folders") == archive.folders):
        seals.add(record.get("commitment"))
    return set(previous["folders"]) if previous.get("commitment") in seals - {None} else set()


def _canonical(manifest: dict) -> bytes:
    return json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()


def _marked(files: dict[str, bytes]) -> Iterator[list[str]]:
    """The requirements each marked test names: one list per marker comment naming any."""
    for data in files.values():
        for line in data.decode("utf-8", "replace").splitlines():
            if marker := next((marker for marker in REQUIREMENT_MARKERS if marker in line), None):
                if requirements := REQ_ID_RE.findall(line.split(marker, 1)[1]):
                    yield requirements


def _counts(files: dict[str, bytes]) -> dict[str, int]:
    """Marked tests per requirement; a test naming two requirements counts for each."""
    counts: dict[str, int] = {}
    for requirements in _marked(files):
        for requirement in requirements:
            counts[requirement] = counts.get(requirement, 0) + 1
    return dict(sorted(counts.items()))


def _folder(path: str) -> str | None:
    """The nearest folder above a sealed file whose name contains 'sealed'."""
    return next((parent.as_posix() for parent in PurePosixPath(path).parents if "sealed" in parent.name.lower()), None)


def _staged(staging: Path) -> dict[str, bytes]:
    files, total = {}, 0
    for directory, directories, names in storage.walk(staging, strict=True):  # What it seals must hold still.
        here = Path(directory)
        if ".git" in directories or ".git" in names:
            raise SealError("sealed-invalid-staging", "The staging folder must not contain a Git repository.")
        if any((here / name).is_symlink() for name in directories):
            raise SealError("sealed-invalid-staging", "The staging folder must not contain links.")
        directories[:] = sorted(name for name in directories if name not in TOOL_FOLDERS)
        for name in sorted(names):
            path = here / name
            if is_tool_file(name):
                continue
            if path.is_symlink() or not path.is_file():
                raise SealError("sealed-invalid-staging", "Staged tests must be regular files, not links.")
            files[path.relative_to(staging).as_posix()] = data = path.read_bytes()
            total += len(data)
            if len(files) > MAX_FILES or total > MAX_BYTES:
                raise SealError("sealed-invalid-staging", f"Stage at most {MAX_FILES} files and {MAX_BYTES >> 20} MiB.")
    return files


def _with_canary(files: dict[str, bytes], canary: str) -> dict[str, bytes]:
    """Append a comment carrying the canary to every file; appending keeps shebang and encoding lines first."""
    comments = {path: SEALED_COMMENTS.get(PurePosixPath(path).suffix.lower()) for path in files}
    if unmarkable := sorted({PurePosixPath(path).suffix.lower() or "(none)" for path, comment in comments.items() if not comment}):
        raise SealError("sealed-unmarkable", "Every sealed file must take a comment line, so the canary marks its copies; "
                        "ask the test author to state expected values in test code instead of data files.",
                        suffixes=unmarkable)
    return {path: data + (b"" if not data or data.endswith(b"\n") else b"\n") + f"{comments[path]} {PRODUCT}-sealed: {canary}\n".encode()
            for path, data in sorted(files.items())}


def _filters(argv: list[str]) -> list[str]:
    """Selection options in the sealed run; a Python interpreter's own -m names the module to run."""
    found, interpreter, python = [], False, False
    for token in argv:
        if interpreter and token.startswith("-m"):
            interpreter = False
            continue
        name = PurePosixPath(token.replace("\\", "/")).name
        starts = bool(INTERPRETER.fullmatch(name))
        python = python or starts or name.lower() in {"pytest", "py.test", "pytest.exe"}
        interpreter = starts or (interpreter and token.startswith("-"))
        attached = python and not token.startswith("--") and token[:2] in ATTACHED_FILTERS
        if token.split("=", 1)[0] in FILTER_OPTIONS or attached:
            found.append(token)
    return found


def _uncovered(argv: list[str], paths) -> list[str]:
    """Sealed files not named, by themselves or an ancestor folder, in the run argv."""
    named = set()
    for token in argv[1:]:
        if token.startswith("-") or "::" in token or os.path.isabs(token):
            continue
        name = PurePosixPath(os.path.normpath(token).replace(os.sep, "/")).as_posix()
        if name != ".":
            named.add(name)
    return sorted(path for path in paths if not any(path == name or path.startswith(name + "/") for name in named))


def _python_module(words) -> str | None:
    """The module an interpreter's own -m runs; None when it runs a script or -c code."""
    for word in words:
        if word.startswith("-m"):
            return word[2:] or next(words, None)
        if word.startswith("-c") or not word.startswith("-"):
            return None
        if word in {"-W", "-X"}:
            next(words, None)
    return None


def _coverage_module(words) -> str | None:
    """The module `coverage run -m` runs; None for a script or another coverage command."""
    if next(words, None) != "run":
        return None
    module = False
    for word in words:
        if not word.startswith("-"):
            return word if module else None
        module = module or word in {"-m", "--module"}
        if word in COVERAGE_VALUES:
            next(words, None)
    return None


def _unittest_option(word: str) -> tuple[str | None, str | None]:
    """A unittest option that takes a value, and the value attached to it; argparse also reads a unique prefix of a
    long option."""
    if word.startswith("--"):
        name, equals, value = word.partition("=")
        names = [option for option in UNITTEST_VALUES if len(name) > 2 and option.startswith(name)]
        return (names[0], value if equals else None) if len(names) == 1 else (None, None)
    return (word[:2], word[2:] or None) if word[:2] in UNITTEST_VALUES else (None, None)


def _unittest_args(argv: list[str]) -> list[str] | None:
    """What `python -m unittest` receives from a run argv, also under `coverage run -m`; None for any other command."""
    words = iter(argv)
    for word in words:
        name = PurePosixPath(word.replace("\\", "/")).name
        if INTERPRETER.fullmatch(name) or COVERAGE.fullmatch(name):
            module = _python_module(words) if INTERPRETER.fullmatch(name) else _coverage_module(words)
            while module == "coverage":  # python -m coverage run -m unittest
                module = _coverage_module(words)
            return list(words) if module == "unittest" else None
    return None


def _discovery_run(argv: list[str]) -> dict[str, str] | None:
    """Start folder, pattern, top-level folder and -k names of a unittest run's discovery; None when it names the
    tests to run, or for any other command (unittest/main.py)."""
    if (args := _unittest_args(argv)) is None:
        return None
    discover = bool(args) and args[0].lower() == "discover"
    found, positional, words = {}, [], iter(args[discover:])
    for word in words:
        option, value = _unittest_option(word)
        if option:
            value = next(words, "") if value is None else value
            if key := UNITTEST_VALUES[option]:
                found[key] = value
        elif not word.startswith("-"):
            positional.append(word)
    if positional and not discover:
        return None  # Named modules, classes or files run without discovery.
    return {**dict(zip(("start", "pattern", "top"), positional)), **found}


def _tree(data: bytes) -> ast.Module | None:
    """A sealed file's syntax tree; None for code that does not parse, which fails in every run."""
    try:
        return ast.parse(data)
    except (SyntaxError, ValueError):
        return None


def _reruns(argv: list[str], files: dict[str, bytes], reached: set[str]) -> int:
    """How many sealed test files the run reaches that start that run again, naming every word unittest gets from it,
    and call no skip: each such run would start another."""
    if (args := _unittest_args(argv)) is None:
        return 0
    words, count = {"unittest", *args}, 0
    for name in reached:
        if (tree := _tree(files[name])) is None:
            continue
        nodes = list(ast.walk(tree))
        texts = {piece for node in nodes if isinstance(node, ast.Constant) and isinstance(node.value, str)
                 for piece in (node.value, *node.value.split())}
        skips = any(isinstance(node, ast.Attribute) and node.attr in SKIPS or isinstance(node, ast.Name)
                    and node.id in SKIPS for node in nodes)
        count += words <= texts and not skips
    return count


def _shadowed(files: dict[str, bytes]) -> set[str]:
    """Folders holding a sealed Python file that imports a module beside it by its top-level name: once discovery
    imports that folder as a package, the import fails."""
    beside: dict[PurePosixPath, set[str]] = {}
    for name in files:
        path = PurePosixPath(name)
        for parent, entry in zip(path.parents, (path, *path.parents)):
            if entry != path or path.suffix == ".py":
                beside.setdefault(parent, set()).add(entry.stem if entry == path else entry.name)
    shadowed = set()
    for name, data in files.items():
        path = PurePosixPath(name)
        if path.suffix != ".py" or (tree := _tree(data)) is None:
            continue
        imported = {alias.name.partition(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import)
                    for alias in node.names}
        imported.update(node.module.partition(".")[0] for node in ast.walk(tree)
                        if isinstance(node, ast.ImportFrom) and not node.level and node.module)
        if imported & (beside[path.parent] - {path.stem}):
            shadowed.add(path.parent.as_posix())
    return shadowed


def _discovery(argv: list[str], target: Path, files: dict[str, bytes],
               folders: list[str]) -> tuple[set[str], list[str], set[str]]:
    """Package files inside sealed folders that let a `python -m unittest` discovery run import each sealed test, how
    many sealed test files it still would not run, by reason, and the sealed test files it runs. Other commands get
    none of them."""
    run = _discovery_run(argv)
    if run is None:
        return set(), [], set()
    start, pattern = run.get("start") or ".", run.get("pattern") or "test*.py"

    def parts(folder: str) -> tuple[str, ...] | None:
        try:
            return PurePosixPath((target / folder).resolve().relative_to(target.resolve()).as_posix()).parts
        except ValueError:
            return None

    begin = parts(start)
    # A top-level folder other than the start folder makes discovery import the start folder as a package too.
    first = len(begin or ()) + (parts(run["top"]) == begin if run.get("top") else 1)
    shadowed, packages, missed, reached = _shadowed(files), set(), {}, set()
    for name, data in sorted(files.items()):
        path = PurePosixPath(name)
        if path.suffix != ".py" or not any(marker.encode() in data for marker in REQUIREMENT_MARKERS):
            continue
        reason = None
        if begin is None or path.parts[:len(begin)] != begin:
            reason = f"discovery starts in `{start}`"
        elif not MODULE_FILE.fullmatch(path.name):
            reason = "its name is not a module name"
        elif not fnmatch(path.name, pattern):
            reason = f"the pattern `{pattern}` skips its name"
        else:
            needed = []
            for depth in range(first, len(path.parts)):
                here = PurePosixPath(*path.parts[:depth])
                init = (here / "__init__.py").as_posix()
                sealed = any(init.startswith(folder + "/") for folder in folders)
                if init in files or init in packages or not sealed and (target / init).is_file():
                    continue
                if not sealed:
                    reason = "a folder above its sealed folder has no `__init__.py`"
                elif here.as_posix() in shadowed:
                    reason = ("a sealed file imports a module beside it by its top-level name, which fails once their "
                              "folder is a package")
                else:
                    needed.append(init)
                    continue
                break
            else:
                packages.update(needed)
                if "names" in run:
                    reason = "the `-k` option may skip its tests"
        if reason:
            missed[reason] = missed.get(reason, 0) + 1
        else:
            reached.add(name)
    return (packages, [f"{wording.plural(count, 'sealed test file')}: {reason}" for reason, count in missed.items()],
            reached)


def _project_run(planning: Path) -> list[str]:
    """The plan's PROJECT_CONFIG test_command as an argv; empty when it declares none that parses."""
    declared = sections.check_section_progress(planning).get("project_config", {}).get("test_command") or ""
    try:
        return verification.declared_command(declared)[1]
    except ValueError:
        return []


def _archive(target: Path, record: dict) -> Archive:
    """The seal behind a plan record, after checking the ref, object, commitment and counts."""
    commitment = record.get("commitment")
    if not isinstance(commitment, str):
        raise SealError("sealed-missing", "The plan requires sealed tests; seal them at Plan with sealed-tests seal.")
    mismatch = SealError("sealed-commitment-mismatch", "The sealed archive or plan record no longer matches the commitment.")
    ref = record.get("ref")
    if ref not in [prefix + commitment[:16] for prefix in SEALED_REFS]:
        raise mismatch
    found = git_result(target, "rev-parse", "--verify", "-q", ref)
    if found.returncode != 0:
        raise SealError("sealed-missing", "The sealed archive ref is missing from the target repository. A clone gets it "
                                          f"with git fetch origin {ref}:{ref}, once the checkout that sealed it pushed it.")
    if found.stdout.decode().strip() != record.get("object"):
        raise mismatch
    try:
        manifest = json.loads(gzip.decompress(git_result(target, "cat-file", "blob", record["object"]).stdout))
        if hashlib.sha256(_canonical(manifest)).hexdigest() != commitment:
            raise mismatch
        files = {}
        for entry in manifest["files"]:
            path, data = entry["path"], base64.b64decode(entry["data"], validate=True)
            pure = PurePosixPath(path)
            if (pure.as_posix() != path or pure.is_absolute() or ".." in pure.parts or path in files
                    or hashlib.sha256(data).hexdigest() != entry["sha256"]):
                raise mismatch
            files[path] = data
        archive = Archive(manifest["canary"], files, manifest["folders"], manifest["run"],
                          manifest["mutation_threshold"], manifest["base_commit"])
    except (OSError, EOFError, KeyError, TypeError, binascii.Error, UnicodeDecodeError, json.JSONDecodeError,
            zlib.error) as exc:
        raise mismatch from exc
    if ([record.get("mutation_threshold"), record.get("base_commit")] != [archive.threshold, archive.base]
            or not archive.canary.startswith(CANARY_PREFIXES) or not archive.run):
        raise mismatch
    if _counts(files) != record.get("counts") or len(files) != record.get("files"):
        raise SealError("sealed-counts-mismatch", "Sealed test counts differ from the plan record.")
    return archive


def _contains(path: Path, token: bytes) -> bool:
    # Files shorter than the token are never opened: Forge's one-byte lock files, which Windows refuses to read
    # while any handle, reveal's own included, holds their lock.
    if path.is_symlink() or not path.is_file() or path.stat().st_size < len(token):
        return False
    tail = b""
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            if token in tail + chunk:
                return True
            tail = chunk[-len(token):]
    return False


def _sources(planning: Path, target: Path) -> dict[str, Path]:
    """Target source files outside the planning folder, whose records may quote revealed tests."""
    return {name: path for path in mutable_inputs.source_paths(target)
            if not path.is_relative_to(planning) and not path.is_dir()
            and not is_tool_file(name := path.relative_to(target).as_posix())}


def _copies(planning: Path, target: Path, archive: Archive) -> list[str]:
    token = archive.canary.encode()
    return sorted(name for name, path in _sources(planning, target).items()
                  if name not in archive.files and _contains(path, token))


def _extra(target: Path, archive: Archive) -> list[str]:
    """Entries in sealed folders besides the sealed files, whatever Git ignores; links and linked folders count."""
    extra = []
    for folder in archive.folders:
        try:
            present = managed_path.check_managed_path(target, target / folder, directory=True)
        except ValueError:
            extra.append(folder)
            continue
        # Linked folders are listed, not entered.
        for directory, directories, names in storage.walk(target / folder) if present else ():
            here = Path(directory)
            for name in [*directories, *names]:
                relative = (here / name).relative_to(target).as_posix()
                # A sealed run may leave bytecode and test-runner caches in a sealed folder.
                if (here / name).is_symlink() or (name in names and relative not in archive.files
                                                  and not cache_artifact(relative)):
                    extra.append(relative)
    return sorted(extra)


def _purge_bytecode(target: Path, archive: Archive) -> None:
    """Drop Python caches in sealed folders so a planted .pyc cannot stand in for a sealed test."""
    for folder in archive.folders:
        for directory, directories, names in os.walk(target / folder):
            here = Path(directory)
            for name in names:
                if is_bytecode(name):
                    (here / name).unlink()
            for name in [name for name in directories if name == "__pycache__"]:
                shutil.rmtree(here / name)
                directories.remove(name)


def _history(target: Path, archive: Archive, allowed: set[str], quoting: list[str]) -> list[str]:
    """Commits since the base that add or drop the canary outside folders an earlier reveal wrote."""
    if git_result(target, "rev-parse", "--verify", "-q", "HEAD").returncode != 0:
        return []
    base = archive.base
    known = base is not None and git_result(target, "cat-file", "-e", f"{base}^{{commit}}").returncode == 0
    scope = [f"{base}..HEAD"] if known else ["HEAD"]  # An unknown base widens the scan to all of HEAD.
    paths = [":(top)", *(f":(exclude,literal){folder}" for folder in sorted(allowed)),
             *(f":(top,exclude,literal){path}" for path in quoting)]
    return git_text(target, "log", "--format=%H", f"-S{archive.canary}", *scope, "--", *paths).split()


def _quoting(planning: Path, target: Path) -> tuple[set[Path], list[str]]:
    """Review and verification records, which quote revealed tests, as planning folders and Git paths from the top."""
    folders = {planning / name for name in QUOTING}
    top = Path(git_text(target, "rev-parse", "--show-toplevel").strip()).resolve()
    paths = (folder.resolve() for folder in folders)
    return folders, sorted(path.relative_to(top).as_posix() for path in paths if path.is_relative_to(top))


def _leaks(planning: Path, target: Path, archive: Archive, allowed: set[str], *, revealed: bool) -> list[dict]:
    """Canary copies; once this seal was revealed, review and verification records may quote it."""
    quoting, paths = _quoting(planning, target) if revealed else (set(), [])
    leaks = [{"kind": "source", "path": name} for name in _copies(planning, target, archive)]
    for directory, directories, names in storage.walk(planning):
        here = Path(directory)
        directories[:] = [name for name in directories if here / name not in quoting]
        leaks.extend({"kind": "planning", "path": (here / name).relative_to(planning).as_posix()}
                     for name in sorted(names) if _contains(here / name, archive.canary.encode()))
    leaks.extend({"kind": "history", "commit": commit} for commit in _history(target, archive, allowed, paths))
    leaks.extend({"kind": "path", "path": folder} for folder in archive.folders
                 if folder not in allowed and os.path.lexists(target / folder))
    return leaks


def _edited(target: Path, files: dict[str, bytes]) -> list[str]:
    def same(path: Path, data: bytes) -> bool:
        try:  # Line endings may follow the checkout's autocrlf setting.
            return (not path.is_symlink() and path.is_file()
                    and path.read_bytes().replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n"))
        except OSError:
            return False

    return sorted(path for path, data in files.items() if not same(target / path, data))


def _revealed(planning: Path, target: Path, record: dict) -> Archive:
    archive = _archive(target, record)
    if _reveal_record(planning).get("commitment") != record["commitment"]:
        raise SealError("sealed-not-revealed", "Reveal the sealed tests at Finish with sealed-tests reveal.")
    if edited := _edited(target, archive.files):
        raise SealError("sealed-test-edited", "Sealed tests differ from their sealed bytes; sealed-tests reveal restores them.",
                        edited=edited)
    if extra := _extra(target, archive):
        raise SealError("sealed-dir-extra", "Sealed folders must be plain folders holding only sealed files; "
                                            "move or delete the rest.", extra=extra)
    return archive


def _respond(action) -> int:
    try:
        payload = action()
    except SealError as exc:
        return output.print_json({"success": False, "error_code": exc.code, "error": str(exc), **exc.details}, 1)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
    return output.print_json(payload, 0 if payload["success"] else 1)


def _context(args) -> tuple[Path, dict, Path]:
    planning = storage.resolve_path(args.planning_dir)
    record = _record(planning)
    if record is None:
        raise SealError("sealed-missing", "This plan holds no sealed tests.")
    return planning, record, _target(planning, args.target_dir, record)


def _check_staging(staging: Path, target: Path, planning: Path) -> None:
    top = git_result(target, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        raise SealError("sealed-no-git", "Sealing stores the archive as a Git object; the target must be a Git repository.")
    if any(staging.is_relative_to(root) or root.is_relative_to(staging)
           for root in (Path(top.stdout.decode().strip()).resolve(), planning)):
        raise SealError("sealed-staging-inside", "Stage sealed tests outside the target repository and planning folder.")
    if Path.home().resolve().is_relative_to(staging):
        raise SealError("sealed-invalid-staging", "Stage sealed tests in a dedicated folder, not a home or system folder.")


def seal(args) -> int:
    def action() -> dict:
        planning = storage.resolve_path(args.planning_dir)
        path = _config_path(planning)
        config: object = storage.load_json(path) if path.exists() else {}
        if not isinstance(config, dict):
            raise SealError("sealed-invalid-record", f"Plan config must be a JSON object: {path}")
        previous = _checked(config.get("sealed_tests", {}), "Plan config")
        _record(planning)  # An implement-setup pin refuses seals that replace a dropped record.
        target = mutable_inputs.target_directory(planning, args.target_dir)
        staging = storage.resolve_path(args.staging)
        _check_staging(staging, target, planning)
        reason = (args.reseal_reason or "").strip() or None
        if _started(planning) and not reason:
            raise SealError("sealed-after-start", "Implementation has started; seal again only with --reseal-reason, which is recorded.")
        argv = args.command_argv[1:]
        if args.command_argv[:1] != ["--"] or not argv or not args.author.strip():
            raise ValueError("Name the test author with --author and pass the sealed-test command after --.")
        threshold = previous.get("mutation_threshold", DEFAULT_THRESHOLD) if args.mutation_threshold is None else args.mutation_threshold
        if type(threshold) not in (int, float) or not 0 <= threshold <= 1:
            raise ValueError("The mutation threshold must be a number from 0 to 1.")
        canary = CANARY_PREFIXES[0] + secrets.token_hex(16)
        files = _with_canary(_staged(staging) if staging.is_dir() else {}, canary)
        counts, tests = _counts(files), sum(1 for _ in _marked(files))
        if not counts:
            raise SealError("sealed-no-tests", f"Stage test files marked with {REQUIREMENT_MARKERS[0]} REQ-ID comments.")
        from ..plan.planning_contract import requirements

        if unknown := sorted(set(counts) - set(requirements(planning)[0])):
            raise SealError("sealed-unknown-requirement", "Sealed tests name requirements the plan lacks.", unknown=unknown)
        found = [_folder(name) for name in files]
        folders = sorted({folder for folder in found if folder is not None})
        if None in found:
            raise SealError("sealed-path-unreserved", "Put sealed tests in a new folder whose name contains 'sealed', "
                                                      "such as tests/sealed_<feature>/.")
        allowed = _allowed(planning, previous)
        if existing := [folder for folder in folders if folder not in allowed and os.path.lexists(target / folder)]:
            raise SealError("sealed-path-exists", f"{len(existing)} sealed folder(s) already exist in the target; "
                                                  "ask the test author for a new folder name.")
        if filters := _filters(argv):
            raise SealError("sealed-run-filtered", "The sealed run must include every sealed test; drop selection options.",
                            filters=filters)
        if _uncovered(argv, files):
            raise SealError("sealed-run-uncovered", "Name every sealed file, or a folder holding it, in the sealed run command.")
        packages, missed, _ = _discovery(argv, target, files, folders)
        if missed:
            raise SealError("sealed-run-uncovered", "The sealed run's unittest discovery would skip sealed test files; "
                                                    "start it at the sealed folder with a pattern their names match.",
                            reasons=missed)
        project = _project_run(planning)
        found, missed, reached = _discovery(project, target, files, folders)
        warnings = [f"The plan's test_command will not run {item}." for item in missed]
        if loops := _reruns(project, files, reached):
            warnings.append(f"The plan's test_command reaches {wording.plural(loops, 'sealed test file')} holding every "
                            "word of that command and calling no skip, a match by text alone; a test that starts the "
                            "command inside its own run starts another each run, so have the author make the nested "
                            "run skip it, then seal again.")
        files = dict(sorted({**files, **_with_canary(dict.fromkeys(packages | found, b""), canary)}.items()))
        head = git_result(target, "rev-parse", "--verify", "-q", "HEAD")
        base = previous["base_commit"] if previous.get("commitment") else head.stdout.decode().strip() or None
        manifest = {"version": 1, "canary": canary, "folders": folders, "run": argv,
                    "mutation_threshold": threshold, "base_commit": base, "files": [
                        {"path": name, "sha256": hashlib.sha256(data).hexdigest(), "data": base64.b64encode(data).decode()}
                        for name, data in files.items()]}
        raw = _canonical(manifest)
        commitment = hashlib.sha256(raw).hexdigest()
        blob = git_text(target, "hash-object", "-w", "--stdin", data=gzip.compress(raw, mtime=0))
        ref = SEALED_REFS[0] + commitment[:16]
        git_text(target, "update-ref", ref, blob)
        record = {key: previous[key] for key in ("policy",) if key in previous}
        record.update(commitment=commitment, ref=ref, object=blob, counts=counts, files=len(files),
                      mutation_threshold=threshold, base_commit=base, author=args.author.strip(),
                      target_dir=str(target), sealed_at=storage.now_iso())
        if previous.get("commitment"):  # Earlier seals stay readable under their own refs.
            record["history"] = [*previous.get("history", []), {
                **{key: previous.get(key) for key in ("commitment", "ref", "author", "sealed_at", "counts")},
                "reason": reason}]
        _archive(target, record)  # Read the seal back before the plan points at it.
        storage.write_json(path, {**config, "sealed_tests": record})
        try:
            shutil.rmtree(staging)
        except OSError as exc:
            warnings.append(f"Delete the staging folder yourself; the seal is saved: {exc}")
        return {"success": True, "commitment": commitment, "tests": tests, "tests_per_requirement": counts,
                "files": len(files), "ref": ref,
                "author": record["author"], "mutation_threshold": threshold, "reseals": len(record.get("history", [])),
                **({"warnings": warnings} if warnings else {})}

    return _respond(action)


def reveal(args) -> int:
    def action() -> dict:
        planning, record, target = _context(args)
        with verification.verification_lock(planning):
            from ..implement.state import implementation_recording_status

            archive = _archive(target, record)
            status = implementation_recording_status(planning, target_dir=target)
            if not status["sections_recorded_complete"]:
                raise SealError("sealed-reveal-early", "Reveal at Finish, after every section is recorded complete.",
                                remaining_sections=status["remaining_sections"])
            previous = _reveal_record(planning)
            again = previous.get("commitment") == record["commitment"]
            if leaks := _leaks(planning, target, archive, _allowed(planning, record, archive), revealed=again):
                raise SealError("sealed-tests-leaked", "Sealed tests were seen or copied before reveal; reseal new tests.",
                                leaks=leaks)
            # The record comes first, so a reveal stopped midway is finished by the next one, not refused as a leak.
            storage.write_json(_receipt_path(planning, "sealed-reveal"), {
                "version": 1, "commitment": record["commitment"], "files": sorted(archive.files),
                "folders": archive.folders, "revealed_at": again and previous.get("revealed_at") or storage.now_iso()})
            restored = []
            for name, data in archive.files.items():
                managed_path.check_managed_path(target, target / name)
                if _edited(target, {name: data}):
                    storage.write_bytes(target / name, data)
                    restored.append(name)
        return {"success": True, "commitment": record["commitment"], "files": sorted(archive.files), "run": archive.run,
                **({"restored": restored} if again and restored else {})}

    return _respond(action)


def run(args) -> int:
    def action() -> dict:
        planning, record, target = _context(args)
        if not 0 < args.timeout <= 86400:
            raise ValueError("Timeout must be positive and at most 86400 seconds.")
        with verification.verification_lock(planning):
            archive = _revealed(planning, target, record)
            _purge_bytecode(target, archive)
            path = _receipt_path(planning)
            identity = {"kind": "sealed", "commitment": record["commitment"], "files": sorted(archive.files)}
            before = mutable_inputs.verification_snapshot(planning, target)
            verification.archive_receipts(planning, [path])
            storage.write_json(path, {"version": 1, "source": "captured", "outcome": "pending", "snapshot": before, **identity})
            result = verification.run_check(archive.run, target, args.timeout)
            result.update(version=1, completed_at=storage.now_iso(), snapshot=before, **identity)
            code = None if result["outcome"] == "passed" else "sealed-run-failed"
            if edited := _edited(target, archive.files):
                code = "sealed-test-edited"
                result.update(outcome="failed", error="Sealed tests changed during the run.", edited=edited)
            elif code is None and (error := verification.receipt_error(result, planning, target)):
                code = "sealed-run-stale"
                result.update(outcome="failed", error=error)
            storage.write_json(path, result)
        return {"success": code is None, "receipt_path": str(path), "outcome": result["outcome"],
                **({"error_code": code, "error": result.get("error") or f"Sealed tests {result['outcome']}."} if code else {}),
                **verification.check_summary(result)}

    return _respond(action)


def _check_run(planning: Path, target: Path, record: dict, archive: Archive) -> str:
    path = _receipt_path(planning)
    if not managed_path.check_managed_path(planning, path):
        raise SealError("sealed-run-missing", "Run the revealed sealed tests with sealed-tests run.")
    receipt = storage.load_json(path)
    if (not isinstance(receipt, dict) or receipt.get("kind") != "sealed" or receipt.get("command") != archive.run
            or receipt.get("commitment") != record["commitment"] or receipt.get("files") != sorted(archive.files)):
        raise SealError("sealed-run-stale", "The sealed-test receipt belongs to another seal; run the sealed tests again.")
    if error := verification.result_error(receipt):
        raise SealError("sealed-run-failed", error)
    if error := verification.receipt_error(receipt, planning, target):
        raise SealError("sealed-run-stale", error)
    return str(path)


def gate(planning: Path, target_dir=None, *, final: bool) -> dict | None:
    """Plan gate: the archive matches its commitment. Final gate: revealed, unedited, run, passed and fresh."""
    try:
        record = _record(planning)
        if record is None:
            return None
        target = _target(planning, target_dir, record)
        archive = _revealed(planning, target, record) if final else _archive(target, record)
        payload = {"success": True, "commitment": record["commitment"], "files": len(archive.files),
                   "reseals": len(record.get("history", []))}
        if final:
            if copies := _copies(planning, target, archive):
                raise SealError("sealed-tests-leaked", "Sealed test copies exist outside their sealed paths.", copies=copies)
            payload["receipt_path"] = _check_run(planning, target, record, archive)
    except SealError as exc:
        payload = {"success": False, "error_code": exc.code, "error": str(exc), **exc.details}
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        payload = {"success": False, "error_code": "sealed-check-failed", "error": str(exc)}
    return gates.direct_gate("sealed-tests", payload["success"], payload)
