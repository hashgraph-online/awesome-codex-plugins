"""What Git says changed, for `patch-scope` and `implementation-drift`; also drafts a section's `commit-message`."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess

from ..core import markdown as _markdown
from ..core import models as _models
from ..core import output as _output
from ..core import quality as _quality
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core.throwaway import ThrowawayFolder
from ..plan import ownership as _ownership
from ..plan import sections as _sections
from . import git_listing as _git_listing

# Git C-quotes a name holding `"`, `\`, control bytes or, by default, non-ASCII bytes.
_QUOTED_NAME = re.compile(r'"(?:[^"\\]|\\.)*"')
_ESCAPE = re.compile(rb'\\([0-3][0-7]{2}|[abtnvfr"\\])')
_ESCAPES = dict(zip(b'abtnvfr"\\', b'\a\b\t\n\v\f\r"\\'))
# A backslash, control characters and undecodable bytes; each is escaped so no two names render alike.
_UNPRINTABLE = re.compile(r"[\\\x00-\x1f\x7f-\x9f\udc80-\udcff]")


def _escape(match: re.Match) -> str:
    if match[0] == "\\":
        return "\\\\"
    return "".join(f"\\x{byte:02x}" for byte in match[0].encode("utf-8", "surrogateescape"))


def _decoded(raw: bytes) -> str:
    """UTF-8 name; a backslash reads `\\\\` and each byte of a control character or invalid UTF-8 `\\xNN`."""
    return _UNPRINTABLE.sub(_escape, raw.decode("utf-8", "surrogateescape"))


def git_name(name: str) -> str:
    """Decode one name as Git prints it; an unquoted name is returned unchanged."""
    if not _QUOTED_NAME.fullmatch(name):
        return name
    return _decoded(_ESCAPE.sub(lambda match: bytes([int(match[1], 8) if len(match[1]) == 3 else _ESCAPES[match[1][0]]]),
                                name[1:-1].encode("utf-8", "surrogateescape")))


def raw_name(name: str) -> str:
    """A name from `git_name` as the disk and `git … -z` have it."""
    return re.sub(rb"\\(?:\\|x([0-9a-f]{2}))", lambda match: bytes.fromhex(match[1].decode()) if match[1] else b"\\",
                  name.encode("utf-8", "surrogateescape")).decode("utf-8", "replace") if "\\" in name else name


def header_name(header: str) -> str | None:
    """New-side name of `diff --git <old> <new>`; None when unquoted spaces leave it ambiguous."""
    if quoted := _QUOTED_NAME.match(header):
        new = header[quoted.end() + 1:]
    elif header.endswith('"'):
        new = header[header.find(' "') + 1:]
    else:
        # Git leaves spaces unquoted: only equal halves (`a/N b/N`) or a single space split safely.
        half = len(header) // 2
        new = header[half + 1:]
        if header[half:half + 1] != " " or header[:half].removeprefix("a/") != new.removeprefix("b/"):
            if header.count(" ") != 1:
                return None
            new = header.partition(" ")[2]
    return git_name(new).removeprefix("b/")


def changed_files_from_diff(text: str) -> list[str]:
    lines = text.splitlines()
    is_unified_diff = any(
        line.startswith(("diff --git ", "--- ", "+++ ", "@@ "))
        for line in lines
    )
    if not is_unified_diff:
        return sorted({
            path
            for line in lines
            if (path := git_name(line.strip()).removeprefix("./")) and path != "/dev/null"
        })

    files: set[str] = set()
    in_header = False
    for line in lines:
        if line.startswith("diff --git "):
            in_header = True
            # Hand-edited diffs may end a header with spaces Git never writes.
            name = header_name(line[11:])
            if name is None:
                name = header_name(line[11:].rstrip())
            if name is not None:
                files.add(name)
        elif line.startswith(("--- ", "+++ ", "@@ ")):
            in_header = False
            if line.startswith("+++ "):
                # Git ends a name holding a space with a tab; GNU diff adds a tab and a timestamp.
                name = git_name(line[4:].split("\t", 1)[0] if "\t" in line else line[4:].rstrip())
                if name.startswith("b/"):
                    files.add(name[2:])
        elif in_header and line.startswith(("rename to ", "copy to ")):
            files.add(git_name(line.partition(" to ")[2]))
    return sorted(file for file in files if file != "/dev/null")


def _git(repo: Path, *args: str, env: dict[str, str] | None = None, stdin: bytes | None = None) -> bytes:
    """Git's output; a failure or a two-minute timeout raises ValueError with Git's own message."""
    try:
        result = subprocess.run(["git", *args], cwd=repo, env=env, input=stdin, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"git {args[0]} did not finish within 120 seconds in {repo}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace").strip() or result.stdout.decode("utf-8", "replace").strip()
        raise ValueError(detail or f"git {args[0]} failed in {repo}")
    return result.stdout


def hidden_entries(listing: bytes) -> list[tuple[bytes, str]]:
    """`(name, flag)` for each entry `git ls-files -v -z` lists that Git trusts without reading its file; flag is
    `assume-unchanged` or `skip-worktree`."""
    entries = [(entry[:1], entry[2:]) for entry in listing.split(b"\0") if entry]
    # `ls-files -v` writes an assume-unchanged entry's tag in lowercase, and a skip-worktree entry's as S.
    return sorted([(name, "assume-unchanged") for tag, name in entries if tag.islower()]
                  + [(name, "skip-worktree") for tag, name in entries if tag in (b"S", b"s")])


def _hidden(repo: Path) -> list[tuple[bytes, str]]:
    """Index entries Git trusts without reading their files: assume-unchanged and skip-worktree ones. The files a
    sparse checkout leaves out count too, since an agent can set one up to hide a file."""
    return hidden_entries(_git(repo, "ls-files", "-v", "-z"))


def hidden_paths(repo: Path) -> list[tuple[str, str]]:
    """`(path, flag)` for each path Git skips reading; flag is `assume-unchanged` or `skip-worktree`."""
    return [(_decoded(name), flag) for name, flag in _hidden(repo)]


@contextmanager
def revealed_index(repo: Path, env: Mapping[str, str] = os.environ) -> Iterator[dict[str, str]]:
    """Git's environment over a scratch copy of the index whose hidden entries are cleared, so Git reads those files
    again; the real index keeps its flags."""
    hidden = _hidden(repo)
    index = Path(repo, os.fsdecode(_git(repo, "rev-parse", "--git-path", "index").strip()))
    with ThrowawayFolder() as scratch:
        copy = Path(scratch) / "index"
        if index.is_file():
            shutil.copy2(index, copy)  # Its timestamp keeps Git's recheck of same-second edits.
        env = {**env, "GIT_INDEX_FILE": str(copy)}
        for flag in ("assume-unchanged", "skip-worktree"):
            # One `update-index` call applies only its first flag option.
            if names := [name for name, kind in hidden if kind == flag]:
                _git(repo, "-c", "core.splitIndex=false", "update-index", f"--no-{flag}", "-z", "--stdin",
                     env=env, stdin=b"".join(name + b"\0" for name in names))
        yield env


@contextmanager
def writing_elsewhere(repo: Path, env: Mapping[str, str]) -> Iterator[dict[str, str]]:
    """This environment for a comparison whose result nobody needs in the repository: what Git writes on the way goes to a
    temporary folder. A sandbox can hold Git's own folder read-only, as Codex's does."""
    objects = os.path.join(repo, os.fsdecode(_git(repo, "rev-parse", "--git-path", "objects", env={**env}).removesuffix(b"\n")))
    if os.pathsep in objects or objects.startswith('"'):
        objects = '"' + objects.replace("\\", "\\\\").replace('"', '\\"') + '"'  # As Git takes such a path in a list.
    known = filter(None, (objects, env.get("GIT_ALTERNATE_OBJECT_DIRECTORIES")))
    with ThrowawayFolder() as scratch:
        yield {**env, "GIT_OBJECT_DIRECTORY": scratch, "GIT_ALTERNATE_OBJECT_DIRECTORIES": os.pathsep.join(known)}


def git_changed_files(repo: Path, staged: bool) -> tuple[list[str], str | None]:
    commands = [["diff", "--name-only", "--cached"]]
    changed: set[str] = set()
    try:
        if not staged:
            commands.append(["diff", "--name-only"])
            changed.update(map(_decoded, _git_listing.untracked(repo, os.environ)))
            top = Path(os.fsdecode(_git(repo, "rev-parse", "--show-toplevel").removesuffix(b"\n")))
            if not os.path.samefile(top, repo):  # The diff names what changed in the whole repository.
                _git_listing.refuse_unseen(top, os.environ, others=False)
        # Assume-unchanged and skip-worktree entries hide edits from `git diff` until the scratch index clears them.
        with revealed_index(repo) as env:
            for command in commands:
                # -z prints names unquoted and NUL-terminated; it follows the subcommand, ahead of any pathspec.
                output = _git(repo, command[0], "-z", *command[1:], env=env)
                changed.update(_decoded(name) for name in output.split(b"\0") if name)
    except (OSError, ValueError) as exc:
        return [], str(exc)
    return sorted(changed), None


def patch_scope(args: argparse.Namespace) -> int:
    section_file = _storage.resolve_path(args.section_file)
    if not section_file.exists():
        return _output.print_json({"success": False, "error": f"Section file not found: {section_file}"}, 1)
    declared = set(_ownership.extract_section_owned_paths(_storage.read_text(section_file)))
    if args.diff_file:
        diff_path = _storage.resolve_path(args.diff_file)
        if not diff_path.exists():
            return _output.print_json({"success": False, "error": f"Diff file not found: {diff_path}"}, 1)
        changed = set(changed_files_from_diff(_storage.read_text(diff_path)))
    else:
        changed_list, error = git_changed_files(_storage.resolve_path(args.repo), args.staged)
        if error:
            return _output.print_json({"success": False, "error": error}, 1)
        changed = set(changed_list)

    out_of_scope = sorted(file for file in changed if file not in declared)
    missing_declared = sorted(file for file in declared if file not in changed)
    findings: list[_models.Finding] = []
    for file in out_of_scope:
        findings.append(_quality.finding("high", "out-of-scope-file", f"Changed file is not declared in section: {file}", section_file))
    if missing_declared:
        findings.append(
            _quality.finding(
                "low",
                "declared-file-not-changed",
                f"Declared files not present in patch: {', '.join(missing_declared)}",
                section_file,
            )
        )
    payload = _quality.quality_from_args(
        "patch-scope",
        findings,
        args,
        {
            "section_file": str(section_file),
            "declared_files": sorted(declared),
            "changed_files": sorted(changed),
            "out_of_scope": out_of_scope,
            "missing_declared": missing_declared,
        },
    )
    return _quality.emit_payload(payload, args)


def commit_message(args: argparse.Namespace) -> int:
    section_file = _storage.resolve_path(args.section_file)
    if not section_file.exists():
        return _output.print_json({"success": False, "error": f"Section file not found: {section_file}"}, 1)
    section = section_file.stem
    label = section.removeprefix("section-").replace("-", " ")
    if args.style == "conventional":
        subject = f"feat: implement {label}"
    else:
        subject = f"Implement {label}"
    text = _storage.read_text(section_file)
    req_ids = _markdown.requirement_ids(text)
    files = _ownership.extract_section_owned_paths(text)
    body_lines = []
    if req_ids:
        body_lines.append(f"Requirements: {', '.join(req_ids)}")
    if files:
        body_lines.append(f"Scope: {', '.join(files[:8])}" + (" ..." if len(files) > 8 else ""))
    body_lines.append("Tests and review follow the section plan.")
    return _output.print_json(
        {
            "success": True,
            "section_file": str(section_file),
            "subject": subject[:72],
            "body": "\n".join(body_lines),
            "message": subject[:72] + "\n\n" + "\n".join(body_lines),
        }
    )


def implementation_drift(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    progress = _sections.check_section_progress(planning_dir)
    findings: list[_models.Finding] = []
    if progress["state"] in {"invalid_index", "no_index"}:
        findings.append(_quality.finding("critical", "invalid-sections", "Drift detection requires valid sections.", planning_dir / "sections" / "index.md"))
        return _quality.emit_quality("implementation-drift", findings, args, {"section_progress": progress})
    if progress["state"] != "complete":
        findings.append(
            _quality.finding(
                "critical",
                "invalid-sections",
                "Drift detection requires every manifested section to exist and be non-empty.",
                planning_dir / "sections" / "index.md",
            )
        )
        return _quality.emit_quality("implementation-drift", findings, args, {"section_progress": progress})
    if args.diff_file:
        diff_path = _storage.resolve_path(args.diff_file)
        changed = set(changed_files_from_diff(_storage.read_text(diff_path)))
    else:
        changed_list, error = git_changed_files(_storage.resolve_path(args.repo), args.staged)
        if error:
            return _output.print_json({"success": False, "error": error}, 1)
        changed = set(changed_list)

    planned_files: set[str] = set()
    section_owned_files: dict[str, set[str]] = {}
    latest_owner: dict[str, str] = {}
    for section in progress["sections"]:
        section_path = planning_dir / "sections" / f"{section}.md"
        files = set(_ownership.extract_section_owned_paths(_storage.read_text(section_path)))
        section_owned_files[section] = files
        planned_files.update(files)
        for file in files:
            latest_owner[file] = section
    active_sections = {
        latest_owner[file]
        for file in changed
        if file in latest_owner
    }
    section_planned_tests = {
        section: {
            file
            for file in section_owned_files[section]
            if latest_owner.get(file) == section and _recognize_tests.is_test_path(file)
        }
        for section in active_sections
    }
    planned_tests = {
        file
        for tests in section_planned_tests.values()
        for file in tests
    }
    changed_tests = changed.intersection(planned_tests)
    sections_missing_changed_tests = sorted(
        section
        for section, tests in section_planned_tests.items()
        if tests and not changed.intersection(tests)
    )
    out_of_scope = sorted(file for file in changed if file not in planned_files)
    missing_planned_tests = sorted(file for file in planned_tests if file not in changed_tests)
    for file in out_of_scope:
        findings.append(_quality.finding("high", "implementation-drift-file", f"Changed file was not planned: {file}", planning_dir))
    if sections_missing_changed_tests:
        findings.append(
            _quality.finding(
                "medium",
                "planned-tests-not-changed",
                "No changed test files match planned test ownership for active sections: "
                + ", ".join(sections_missing_changed_tests)
                + ".",
                planning_dir,
            )
        )
    return _quality.emit_quality(
        "implementation-drift",
        findings,
        args,
        {
            "planning_dir": str(planning_dir),
            "planned_files": sorted(planned_files),
            "changed_files": sorted(changed),
            "out_of_scope": out_of_scope,
            "active_sections": sorted(active_sections),
            "planned_tests": sorted(planned_tests),
            "changed_tests": sorted(changed_tests),
            "missing_planned_tests": missing_planned_tests,
            "sections_missing_changed_tests": sections_missing_changed_tests,
        },
    )
