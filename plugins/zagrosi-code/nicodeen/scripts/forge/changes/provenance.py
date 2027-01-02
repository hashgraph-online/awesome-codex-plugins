"""Content-addressed provenance maps: fingerprints of the hunks each recorded section wrote.

Finish records the map beside the implementation records. Fingerprints hold digests of
whitespace-collapsed lines and their context, never source text, so `why` can find a
section's lines after squash merges, rebases, moves and edits rewrite the history.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

from ..checks import mutable_inputs as _mutable_inputs
from ..core import git_files as _git_files
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import output as _output
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core.git_files import GIT_TIMEOUT_SECONDS
from ..implement import state as _state
from ..plan import artifacts as _artifacts
from ..plan import ownership as _ownership
from ..plan import sections as _sections
from ..team.team_git import _REPOSITORY_ENV
from . import git_listing as _git_listing
from . import integrity as _integrity

MAP_FILE = "provenance.json"
VERSION = 1
CONTEXT_LINES = 3
LINE_HEX = 16
MAX_FILE_BYTES = 2 * 1024 * 1024
# Finish waits at most this long for blame; files it cannot reach in time are listed as skipped.
BLAME_BUDGET_SECONDS = 60
# Paths per git argument list, well under the Windows command-line limit.
PATHSPEC_BATCH = 100
NORMALIZATION = ("non-blank lines with whitespace runs collapsed; sha256, truncated to 16 hex for lines "
                 "and for up to 3 context lines per side")
# A saved or explicit base meaning "before the first commit": every commit counts.
ROOT_BASE = "root"
# Blame of a line git did not annotate: never attributed.
UNKNOWN = ""
# An empty --ignore-revs-file clears configured ignore lists, so blame names the commit that wrote each
# line; `-c blame.ignoreRevsFile=` would not. A configured list that does not exist still fails blame.
BLAME = ("blame", "--porcelain", "--ignore-revs-file=")
BLAME_HEADER_RE = re.compile(r"^([0-9a-f]{40,64}) \d+ (\d+)(?: \d+)?$")
COMMIT_RE = re.compile(r"[0-9a-fA-F]{7,64}")
# How a hunk's sections were found, weakest first.
ATTRIBUTIONS = ("shared-ownership", "ownership", "shared-commit", "commit")
SHARED_OWNERSHIP, OWNERSHIP, SHARED_COMMIT, COMMIT = ATTRIBUTIONS
DECISION_ID = r"DEC-[A-Z0-9]+(?:-[A-Z0-9]+)*"
DECISION_RE = re.compile(DECISION_ID)
DECISION_LINE_RE = re.compile(rf"^\s*(?:[-*]\s+)?[*_]*({DECISION_ID})[*_]*\s*[:—–-]\s*(\S.*)$")
DECISION_COLUMNS = {"id": ("id", "decision id"), "req": ("req", "reqs", "req ids", "requirement", "requirements"),
                    "decision": ("decision",), "decided_by": ("decided by",), "reversibility": ("reversibility",),
                    "reason": ("reason", "rationale")}


def git_bytes(root: Path, *args: str, data: bytes | None = None, check: bool = True,
              timeout: float = GIT_TIMEOUT_SECONDS, unread: list[OSError] | None = None) -> bytes | None:
    """Raw stdout of git in root; None when check is False and git exits nonzero.

    Inherited variables that name a repository or change how pathspecs match are dropped, and git never prompts or
    fetches missing objects. A listing of untracked files raises why git could not open a folder it leaves out, or adds
    that to `unread`.
    """
    environment = {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV and not key.endswith("_PATHSPECS")}
    environment.update(GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    if listing := "--others" in args:
        environment.update(_git_listing.C_LOCALE)
    try:
        result = subprocess.run(["git", "--no-optional-locks", "-c", "log.showSignature=false", *args], cwd=root, env=environment, input=data,
                                capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"Git is unavailable: {exc}") from exc
    if result.returncode:
        if check:
            raise ValueError(result.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed.")
        return None
    if listing and unread is None:
        _git_listing.refuse_unopened(root, result.stderr, environment)
    elif listing:
        unread.extend(_git_listing.unopened(root, result.stderr, environment))
    return result.stdout


def git(root: Path, *args: str, check: bool = True, timeout: float = GIT_TIMEOUT_SECONDS,
        unread: list[OSError] | None = None) -> str | None:
    """Decoded stdout of git in root, as `git_bytes` reads it."""
    stdout = git_bytes(root, *args, check=check, timeout=timeout, unread=unread)
    return None if stdout is None else stdout.decode("utf-8", "replace")


def repo_root(path: Path) -> Path:
    directory = path if _storage.looked_up(path).is_dir() else path.parent
    try:
        top = (git(directory, "rev-parse", "--show-toplevel") or "").strip() if directory.is_dir() else ""
    except ValueError as exc:
        raise ValueError(f"This needs a Git repository: {path} ({exc})") from exc
    if not top:
        raise ValueError(f"This needs a Git repository: {path}")
    return Path(top).resolve()


def commit_id(root: Path, revision: str) -> str | None:
    value = git(root, "rev-parse", "--verify", "-q", f"{revision}^{{commit}}", check=False)
    return value.strip() if value else None


def is_ancestor(root: Path, commit: str, head: str) -> bool:
    return git(root, "merge-base", "--is-ancestor", commit, head, check=False) is not None


def normalize(line: str) -> str:
    return " ".join(line.split())


def line_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:LINE_HEX]


def file_lines(path: Path) -> list[str] | None:
    """Lines numbered as Git numbers them; None for links, binaries and oversized files."""
    if path.is_symlink() or not _storage.looked_up(path).is_file() or path.stat().st_size > MAX_FILE_BYTES:
        return None
    data = path.read_bytes()
    if b"\0" in data[:8192]:
        return None
    lines = data.decode("utf-8", "replace").split("\n")
    if lines[-1] == "":
        lines.pop()
    return lines


def context(normalized: list[str], start: int, step: int) -> str:
    """Digest of up to CONTEXT_LINES non-blank lines from index start, walking by step."""
    found: list[str] = []
    index = start
    while 0 <= index < len(normalized) and len(found) < CONTEXT_LINES:
        if normalized[index]:
            found.append(normalized[index])
        index += step
    return line_digest("\n".join(reversed(found) if step < 0 else found))


def fingerprint(normalized: list[str], start: int, end: int) -> dict[str, Any]:
    """Digests for 1-based lines start..end of a file's normalized lines."""
    body = [text for text in normalized[start - 1:end] if text]
    return {"lines": [start, end], "digest": hashlib.sha256("\n".join(body).encode("utf-8")).hexdigest(),
            "line_digests": [line_digest(text) for text in body],
            "before": context(normalized, start - 2, -1), "after": context(normalized, end, 1)}


def map_path(planning_dir: Path) -> Path:
    return planning_dir / "implementation" / MAP_FILE


def document_digest(document: dict[str, Any]) -> str:
    """sha256 of the canonical JSON of the map without its digest and recording time."""
    body = {key: value for key, value in document.items() if key not in {"digest", "recorded_at"}}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_map(path: Path) -> tuple[dict[str, Any], str]:
    """A structurally valid map and whether its digest matches its content ("consistent" or "modified").

    A consistent digest proves the map is unchanged since someone computed it, not who did:
    that is what an attestation adds.
    """
    document: Any = _storage.load_json(path)
    if not isinstance(document, dict) or document.get("version") != VERSION or not _valid_map(document):
        raise ValueError(f"Not a version {VERSION} provenance map: {path}")
    return document, "consistent" if document.get("digest") == document_digest(document) else "modified"


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _valid_map(document: dict[str, Any]) -> bool:
    sections, requirements, decisions = (document.get(key) for key in ("sections", "requirements", "decisions"))
    return (isinstance(sections, dict) and isinstance(requirements, dict) and isinstance(decisions, dict)
            and all(isinstance(value, str) for value in requirements.values())
            and all(isinstance(value, dict) and _strings(value.get("requirements")) for value in decisions.values())
            and all(isinstance(entry, dict) and _strings(entry.get("requirements")) and _strings(entry.get("decisions"))
                    and isinstance(entry.get("hunks"), list) and all(_valid_hunk(hunk) for hunk in entry["hunks"])
                    for entry in sections.values()))


def _valid_hunk(hunk: Any) -> bool:
    commit = hunk.get("commit") if isinstance(hunk, dict) else None
    return (isinstance(hunk, dict) and all(isinstance(hunk.get(key), str) for key in ("file", "before", "after"))
            and _strings(hunk.get("line_digests")) and isinstance(hunk.get("lines"), list) and len(hunk["lines"]) == 2
            and all(type(item) is int for item in hunk["lines"]) and hunk.get("attribution") in ATTRIBUTIONS
            and (commit is None or isinstance(commit, str) and COMMIT_RE.fullmatch(commit) is not None))


def relative(value: Any, target_dir: Path, root: Path) -> str | None:
    """A path as a repository-relative POSIX path; None outside the repository or unresolvable."""
    if not isinstance(value, str) or not value.strip():
        return None
    path = Path(value.strip())
    try:
        return _storage.real_path(target_dir / path).relative_to(root).as_posix()
    except (OSError, ValueError):
        return None


def _listed(value: Any) -> list[str]:
    """The strings in a record's list; any other value lists nothing."""
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _owners(path: str, owned: dict[str, set[str]]) -> list[str]:
    return [name for name, paths in owned.items()
            if any(path == item or path.startswith(item.rstrip("/") + "/") for item in paths)]


def _line_commits(root: Path, path: str, count: int, base: str | None, timeout: float) -> list[str | None]:
    """Blame commit of each working-tree line, walking history only back to base; None where
    uncommitted. Raises ValueError when blame fails."""
    output = git(root, *BLAME, *([f"^{base}"] if base else []), "--", path, timeout=timeout) or ""
    commits: list[str | None] = [UNKNOWN] * count
    for line in output.split("\n"):
        if match := BLAME_HEADER_RE.match(line):
            sha, final = match.group(1), int(match.group(2))
            if 1 <= final <= count:
                commits[final - 1] = sha if sha.strip("0") else None
    return commits


def _recorded_commit(root: Path, value: Any) -> str | None:
    """A recorded section commit given as an object ID; a symbolic name such as HEAD would
    resolve to whatever it names at Finish, so it records nothing."""
    if not isinstance(value, str) or not COMMIT_RE.fullmatch(value.strip()):
        return None
    return commit_id(root, value.strip()) or value.strip().lower()


def _base(root: Path, planning_dir: Path, explicit: str | None, head: str | None, recorded: list[str]) -> str | None:
    """Commit the plan's work started from; None counts every commit."""
    if explicit == ROOT_BASE:
        return None
    if explicit:
        if not (base := commit_id(root, explicit)):
            raise ValueError(f"Unknown base revision: {explicit}")
        return base
    if head is None:
        return None
    reachable = [commit for commit in recorded if is_ancestor(root, commit, head)]
    # A base saved after a section committed work is too late; a section recorded at the base itself committed nothing.
    for saved in _saved_bases(root, planning_dir):
        if (is_ancestor(root, saved, head)
                and not any(commit != saved and is_ancestor(root, commit, saved) for commit in reachable)):
            return saved
    # Plans without a usable saved base start just before their earliest recorded commit.
    if reachable and (common := git(root, "merge-base", "--octopus", *reachable, check=False)):
        common = common.strip()
        return commit_id(root, f"{common}^") if common in reachable else common
    for reference in _git_files.DEFAULT_REFS:
        tip = commit_id(root, reference)
        merge_base = (git(root, "merge-base", head, tip, check=False) or "").strip() if tip else ""
        if merge_base and merge_base != head:
            return merge_base
    return head


def _saved_bases(root: Path, planning_dir: Path) -> list[str]:
    """Bases the plan saved, best first: the integrity scan's, moved past upstream work that the plan was rebased on
    (skills/implement/references/finish-review.md), then the first setup's HEAD and its start commit."""
    try:
        values: list[Any] = [_integrity._load_record(planning_dir).get("base")]
    except _integrity.IntegrityError as exc:
        raise ValueError(str(exc)) from exc
    start = _state.load_implementation_state(planning_dir).get("start")
    values += [_state.load_implementation_config(planning_dir).get("base_commit"),
               start.get("commit") if isinstance(start, dict) else None]
    return [commit for value in values if isinstance(value, str) and (commit := commit_id(root, value))]


def _commits(root: Path, heads: list[str], excluded: str | None, *options: str) -> list[str]:
    """Commits reachable from heads and not from excluded, newest first."""
    if not heads:
        return []
    listed = git(root, "rev-list", *options, *heads, *([f"^{excluded}"] if excluded else []), "--")
    return listed.split() if listed else []


def _paths(output: str | None) -> set[str]:
    return {name for name in (output or "").split("\0") if name}


def tracked_names(root: Path) -> list[bytes]:
    return git_bytes(root, "ls-files", "-z").split(b"\0")[:-1]


def _changed_files(root: Path, base: str | None, owned: list[str]) -> tuple[list[str], set[str]]:
    """Paths changed since base, or tracked without one, and the untracked files under owned paths.

    Only an owner can claim an uncommitted line, so untracked files elsewhere are never listed. The diff leaves out a
    file added since base in a folder closed to this user: it counts as changed, for the caller to say so.
    """
    names = tracked_names(root)
    tracked = {name.decode("utf-8", "replace") for name in names}
    changed = tracked
    if base:
        closed = _git_listing.unseen(root, names)
        changed = {name.decode("utf-8", "replace") for name in names if os.path.dirname(name) in closed}
        changed |= _paths(git(root, "diff", "--name-only", "-z", "--no-renames", base, "--"))
    owned = [path for path in owned if path not in tracked]
    untracked: set[str] = set()
    for start in range(0, len(owned), PATHSPEC_BATCH):
        untracked |= _paths(git(root, "--literal-pathspecs", "ls-files", "-z", "--others", "--exclude-standard",
                                "--", *owned[start:start + PATHSPEC_BATCH]))
    return sorted(changed | untracked), untracked


def _summary(line: str, requirement: str) -> str:
    text = re.sub(r"^[\s#>*|`:.\-–—)]+", "", line.replace(requirement, " "))
    return " ".join(re.sub(r"[\s|*`]+$", "", text).split())


def requirement_summaries(planning_dir: Path, ids: set[str]) -> dict[str, str]:
    """First visible statement of each requirement in the source brief, else the plan."""
    summaries: dict[str, str] = {}
    for path in dict.fromkeys(filter(None, (_artifacts.requirement_source_spec(planning_dir),
                                            _artifacts.implementation_plan_path(planning_dir)))):
        lines = _markdown_layout.visible_markdown(_storage.read_text(path)).splitlines()
        for index, line in enumerate(lines):
            for requirement in sorted(set(_markdown.requirement_ids(line)) & ids - summaries.keys()):
                following = (_summary(item, requirement) for item in lines[index + 1:index + 5]
                             if not item.lstrip().lower().startswith("source:"))
                summaries[requirement] = (_summary(line, requirement) or next(filter(None, following), ""))[:200]
    return {requirement: summaries.get(requirement, "") for requirement in sorted(ids)}


def decisions(texts: list[tuple[str, str]]) -> dict[str, dict[str, Any]]:
    """Decision-log rows and `DEC-*:` notes from the given records, first occurrence wins."""
    found: dict[str, dict[str, Any]] = {}
    for name, text in texts:
        visible = _markdown_layout.visible_markdown(text)
        for table in _markdown.markdown_tables(visible):
            header = [" ".join(re.sub(r"[^a-z]+", " ", cell.lower()).split()) for cell in table[0]]
            columns = {key: next((header.index(alias) for alias in aliases if alias in header), None)
                       for key, aliases in DECISION_COLUMNS.items()}
            if columns["id"] is None:
                continue
            for row in table[1:]:
                cell = {key: row[index].strip() if index is not None and index < len(row) else None
                        for key, index in columns.items()}
                identifier = (cell["id"] or "").strip("`*_ ")
                if not DECISION_RE.fullmatch(identifier) or identifier in found:
                    continue
                linked = cell["req"] if cell["req"] is not None else " ".join(row)
                found[identifier] = {
                    "requirements": _markdown.requirement_ids(linked),
                    "decision": cell["decision"] or "", "source": name,
                    **{key: cell[key] for key in ("decided_by", "reversibility", "reason") if cell[key]},
                }
        for line in visible.splitlines():
            if (match := DECISION_LINE_RE.match(line)) and match.group(1) not in found:
                found[match.group(1)] = {"requirements": _markdown.requirement_ids(line),
                                         "decision": match.group(2).strip(), "source": name}
    return found


def _record_texts(planning_dir: Path, names: list[str]) -> list[tuple[str, str]]:
    """The source brief, plan, decision log and section files, each read once."""
    paths = [_artifacts.requirement_source_spec(planning_dir), _artifacts.implementation_plan_path(planning_dir),
             planning_dir / "decisions.md", *(planning_dir / "sections" / f"{name}.md" for name in names)]
    unique = {path.resolve(): path for path in paths if path and path.is_file()}
    return [(path.relative_to(planning_dir).as_posix() if path.is_relative_to(planning_dir) else path.name,
             _storage.read_text(path)) for path in unique.values()]


def _planning_records(planning_dir: Path, names: list[str], root: Path) -> list[str]:
    """Repository paths of the plan's own files, which are never code."""
    return sorted(item for path in _mutable_inputs.plan_files(planning_dir, names)
                  if (item := relative(str(path), root, root)))


def evidence_digest(record: dict[str, Any]) -> str | None:
    """sha256 of a section's recorded verification result."""
    result = record.get("verification_result")
    if not isinstance(result, dict):
        return None
    return hashlib.sha256(json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _attribution(sha: str | None, owners: list[str], by_commit: dict[str, list[str]],
                 since_base: set[str], ownable: set[str]) -> tuple[tuple[str, ...], str, str | None] | None:
    """Sections a line belongs to: those that recorded its commit and own the file, or all of them
    for a file nobody owns; else the file's owners."""
    if sha and sha in by_commit and sha in since_base:
        holders = [name for name in by_commit[sha] if name in owners] if owners else by_commit[sha]
        if holders:
            return tuple(holders), COMMIT if len(holders) == 1 else SHARED_COMMIT, sha
    if owners and (sha is None or sha in ownable):
        return tuple(owners), OWNERSHIP if len(owners) == 1 else SHARED_OWNERSHIP, sha
    return None


def _section_records(planning_dir: Path) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """The manifest's sections and, in manifest order, the records of those recorded.

    Records for sections the manifest no longer lists are stale; they claim nothing.
    """
    completed = _state.load_implementation_state(planning_dir).get("completed_sections", {})
    order = _sections.check_section_progress(planning_dir).get("sections", [])
    return order, {name: completed[name] for name in order or sorted(completed) if isinstance(completed.get(name), dict)}


def record_map(planning_dir: Path, target_dir: Path, *, base: str | None = None) -> dict[str, Any]:
    """Write the planning directory's provenance map and return its summary."""
    planning_dir, target_dir = planning_dir.resolve(), target_dir.resolve()
    root = repo_root(target_dir)
    order, records = _section_records(planning_dir)
    if not records:
        raise ValueError("No recorded sections to map; record sections before Finish.")
    head = commit_id(root, "HEAD")
    commits = {name: _recorded_commit(root, record.get("commit")) for name, record in records.items()}
    base_commit = _base(root, planning_dir, base, head, [commit for commit in commits.values() if commit])
    since_base = set(_commits(root, [head] if head else [], base_commit))

    texts = dict(_record_texts(planning_dir, list(records)))
    owned: dict[str, set[str]] = {}
    tests: set[str] = set()
    by_commit: dict[str, list[str]] = {}
    entries: dict[str, dict[str, Any]] = {}
    for name, record in records.items():
        text = texts.get(f"sections/{name}.md", "")
        declared = _ownership.extract_section_owned_paths(text) if text else []
        section_tests = {path for item in _listed(record.get("test_files")) if (path := relative(item, target_dir, root))}
        owned[name] = {path for item in [*_listed(record.get("files_changed")), *declared]
                       if (path := relative(item, target_dir, root))} | section_tests
        tests |= section_tests
        if commit := commits[name]:
            by_commit.setdefault(commit, []).append(name)
        visible = _markdown_layout.visible_markdown(text)
        entries[name] = {"requirements": _markdown.requirement_ids(visible),
                         "decisions": sorted(set(DECISION_RE.findall(visible))), "commit": commits[name],
                         "files": sorted(owned[name]), "test_files": sorted(section_tests),
                         "evidence": evidence_digest(record), "hunks": []}

    recorded = sorted(by_commit.keys() & since_base)
    # The plan's own work: its recorded commits, and HEAD's first-parent line down to the earliest of
    # them. Below that, commits a default branch holds, merged or rebased in, are someone else's.
    line = _commits(root, [head] if head else [], base_commit, "--first-parent")
    cut = max((index for index, commit in enumerate(line) if commit in by_commit), default=-1)
    own = set(line[:cut + 1]) | set(recorded)
    tips = [tip for reference in (*_git_files.DEFAULT_REFS, *_git_files.default_branch(root)) if head and (tip := commit_id(root, reference))
            and not is_ancestor(root, head, tip)]
    upstream = set(_commits(root, list(dict.fromkeys(tips)), base_commit)) - own
    ownable = since_base - upstream
    touched: set[str] = set()
    for commit in recorded:
        # --cc lists what a merge itself changed, which plain diff-tree omits.
        touched |= _paths(git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", "--root", "--cc", commit))
    planning = _planning_records(planning_dir, [*order, *records], root)
    # Only a recorded commit or an owner can claim a line, so nothing else is read or blamed.
    changed, untracked = _changed_files(root, base_commit, sorted({path for paths in owned.values() for path in paths}))
    skipped: list[str] = []
    problems: list[str] = []
    deadline = time.monotonic() + BLAME_BUDGET_SECONDS
    for path in changed:
        owners = _owners(path, owned)
        if any(path == item or path.startswith(item + "/") for item in planning) or not owners and path not in touched:
            continue
        try:
            if not (lines := file_lines(root / path)):
                continue
            if head is None or path in untracked:
                line_commits: list[str | None] = [None] * len(lines)
            elif (remaining := deadline - time.monotonic()) > 0:
                line_commits = _line_commits(root, path, len(lines), base_commit, remaining)
            else:
                raise ValueError(f"blame stopped after {BLAME_BUDGET_SECONDS} seconds")
        except (OSError, ValueError) as exc:
            skipped.append(path)
            problems.append(f"{path}: {exc}")
            continue
        normalized = [normalize(line) for line in lines]
        runs: list[list[Any]] = []
        for number, sha in enumerate(line_commits, 1):
            key = _attribution(sha, owners, by_commit, since_base, ownable)
            if key and runs and runs[-1][0] == key and runs[-1][2] == number - 1:
                runs[-1][2] = number
            elif key:
                runs.append([key, number, number])
        for (holders, attribution, sha), start, end in runs:
            hunk = fingerprint(normalized, start, end)
            if hunk["line_digests"]:
                hunk.update(file=path, attribution=attribution, commit=sha,
                            test=path in tests or _recognize_tests.is_test_path(path))
                for name in holders:
                    entries[name]["hunks"].append(hunk)

    cited = {requirement for entry in entries.values() for requirement in entry["requirements"]}
    cited_decisions = {decision for entry in entries.values() for decision in entry["decisions"]}
    document: dict[str, Any] = {
        "version": VERSION, "kind": "forge-provenance", "normalization": NORMALIZATION,
        "base": base_commit, "head": head, "planning_dir": relative(str(planning_dir), target_dir, root),
        "target_dir": relative(str(target_dir), target_dir, root) or ".", "skipped": skipped,
        "sections": entries, "requirements": requirement_summaries(planning_dir, cited),
        "decisions": {identifier: entry for identifier, entry in decisions(list(texts.items())).items()
                      if identifier in cited_decisions or set(entry["requirements"]) & cited},
    }
    document["digest"] = document_digest(document)
    document["recorded_at"] = _storage.now_iso()
    path = map_path(planning_dir)
    _storage.write_json(path, document)
    counts = {name: len(entry["hunks"]) for name, entry in entries.items()}
    summary = {"success": True, "path": str(path), "digest": document["digest"], "base": base_commit,
               "head": head, "hunks": counts, "skipped": skipped}
    warnings = [f"git blame could not annotate {len(problems)} file(s), listed under skipped; first {problems[0]}"
                ] if problems else []
    if held := [commit for commit in line if commit in upstream]:
        warnings.append(f"{len(held)} commit(s) on this branch that a default branch also holds count as upstream "
                        "work; sections claim their lines only through recorded commits.")
    if empty := [name for name, count in counts.items() if not count]:
        warnings.append(f"No changed lines were attributed to {', '.join(empty)}; record their commits "
                        "or rerun provenance-record with --base.")
    if warnings:
        summary["warning"] = " ".join(warnings)
    return summary


def _same_commit(mapped: Any, recorded: str | None) -> bool:
    """Whether a map's commit is the one a record names; the record may abbreviate a pruned commit."""
    return mapped == recorded or bool(recorded and isinstance(mapped, str) and mapped.startswith(recorded))


def _kept(planning_dir: Path, target_dir: Path) -> dict[str, Any] | None:
    """The existing map when commits it attributed lines to left the history while the section records
    it read stayed the same: recording again would lose those commits."""
    path = map_path(planning_dir)
    if not path.is_file():
        return None
    try:
        document, integrity = read_map(path)
    except ValueError:
        return None  # An unreadable map is replaced.
    root, head = repo_root(target_dir), document.get("head")
    if integrity != "consistent" or not isinstance(head, str) or is_ancestor(root, head, "HEAD"):
        return None
    sections, records = document["sections"], _section_records(planning_dir)[1]
    if sections.keys() != records.keys() or any(
            not _same_commit(sections[name].get("commit"), _recorded_commit(root, record.get("commit")))
            or sections[name].get("evidence") != evidence_digest(record) for name, record in records.items()):
        return None
    pruned = commit_id(root, head) is None
    if not any(isinstance(commit := entry.get("commit"), str) and not is_ancestor(root, commit, "HEAD")
               and (pruned or is_ancestor(root, commit, head)) for entry in sections.values()):
        return None
    return {"success": True, "path": str(path), "digest": document["digest"], "kept": True,
            "warning": "History changed since this map was recorded, so Finish kept it; "
                       "run provenance-record to replace it."}


def finish(planning_dir: Path, target_dir: Path) -> dict[str, Any]:
    """Record the map at Finish; a failure is reported, never raised, so it cannot block completion."""
    try:
        return _kept(planning_dir.resolve(), target_dir.resolve()) or record_map(planning_dir, target_dir)
    except (OSError, RuntimeError, ValueError) as exc:
        return {"success": False, "error": str(exc)}
    except Exception as exc:  # A defect in the map must not block Finish either; report it.
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}


def _record_text(payload: dict[str, Any]) -> list[str]:
    if not payload.get("success"):
        return [f"Provenance map not recorded: {payload.get('error')}"]
    lines = [f"Provenance map: {payload['path']}", f"Digest: {payload['digest']}",
             f"Base: {payload['base'] or ROOT_BASE}   Head: {payload['head'] or 'none'}",
             *(f"  {name}: {count} hunk(s)" for name, count in payload["hunks"].items()),
             *(f"Skipped: {path}" for path in payload["skipped"])]
    return lines + ([f"Warning: {payload['warning']}"] if payload.get("warning") else [])


def record_command(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    try:
        target_dir = _storage.looked_up(_mutable_inputs.target_directory(planning_dir, args.target_dir))
        payload = record_map(planning_dir, target_dir, base=args.base)
    except (OSError, RuntimeError, ValueError) as exc:
        payload = {"success": False, "planning_dir": str(planning_dir), "error": str(exc)}
        return _output.print_json(payload, 1, text=_record_text)
    return _output.print_json(payload, text=_record_text)
