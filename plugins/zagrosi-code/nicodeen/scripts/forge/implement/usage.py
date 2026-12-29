"""Usage lines: tokens and wall time per stage, read from the host's own session transcripts."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable
import json

from ..core import storage as _storage
from ..core.policy import PLAN_CONFIGS
from ..install import hosts as _hosts
from .session_links import DATA_ERRORS, link_plan, link_store, linked_sessions, plan_mode, plan_target

if TYPE_CHECKING:  # Transcript parsers load only when lines are read, never on a command's hot path.
    from .build_measurements import Request
CONFIG = ".nicodeen/config.json"
ROLE_PLUGINS = frozenset({"nicodeen", "zagrosi-forge", "forge"})
UNLINKED = "unavailable: no host session is linked to this plan"


@dataclass(frozen=True)
class Stage:
    label: str
    start: datetime
    end: datetime | None  # None while the stage is open.
    sections: tuple[str, ...] = ()


def _moment(value: Any) -> datetime | None:
    from .build_measurements import _moment as moment

    return moment(value)


def _role(path: Path) -> str:
    """Claude Code names each subagent's type beside its transcript; nicodeen's own agents read as their role."""
    try:
        kind = _storage.load_json(path.with_suffix(".meta.json")).get("agentType")
    except DATA_ERRORS:
        kind = None
    kind = " ".join(kind.split()) if isinstance(kind, str) else ""
    if not kind:
        return "subagent"
    plugin, _, name = kind.rpartition(":")
    return name.removeprefix("forge-") or "subagent" if plugin in ROLE_PLUGINS else kind


def _claude_files(session: str, closed: set[Path]) -> list[tuple[str, Path]]:
    """(role, path) of each transcript of a Claude session: first its own, role "", one under each project it was
    resumed in. `closed` takes the folders that may hold more but cannot be read."""
    def listed(folder: Path, pattern: str = "*") -> list[Path]:
        try:
            return _storage.entries(folder, pattern)
        except OSError:
            closed.add(folder)
            return []

    own, delegated = [], []
    for project in listed(_hosts.claude_config_dir() / "projects"):
        path = project / f"{session}.jsonl"
        try:
            path.lstat()
            own.append(("", path))
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError:
            closed.add(project)
            continue
        delegated += [(_role(path), path) for path in listed(project / session / "subagents", "agent-*.jsonl")]
    return own + delegated


def _codex_files(threads: set[str], since: float, closed: set[Path]) -> tuple[dict[str, list[Path]], set[str]]:
    """Rollouts of the linked Codex threads and of the threads they spawned, and which threads were spawned. `closed`
    takes the folders that may hold more but cannot be listed.

    A spawned thread that ran a plan command itself is linked too, yet it still reads as a subagent.
    """
    from ..install.codex_config import default_codex_config_path

    root = default_codex_config_path().parent
    files: dict[str, list[Path]] = defaultdict(list)
    parents: dict[str, str] = {}
    for folder in filter(Path.is_dir, (root / "sessions", root / "archived_sessions")):
        walk = _storage.walk(folder, closed=lambda error: closed.add(Path(error.filename)))
        for path in sorted(Path(parent) / name for parent, folders, names in walk for name in [*folders, *names]
                           if fnmatch(name, "rollout-*.jsonl")):
            thread = path.stem[-36:]
            try:
                if thread not in threads and path.stat().st_mtime < since:
                    continue  # Older than the plan, so not spawned for it.
                with path.open(encoding="utf-8", errors="replace") as stream:
                    meta = json.loads(stream.readline())
                parent = meta["payload"]["source"]["subagent"]["thread_spawn"]["parent_thread_id"]
            except DATA_ERRORS:
                parent = None
            files[thread].append(path)
            if isinstance(parent, str):
                parents[thread] = parent
    known, found = set(threads), True
    while found:  # Children may spawn children of their own.
        found = False
        for thread, parent in parents.items():
            if parent in known and thread not in known:
                known.add(thread)
                found = True
    return {thread: files[thread] for thread in known if thread in files}, {
        thread for thread in known if parents.get(thread) in known}


def _transcripts(links: list[tuple[str, str]], since: float) -> tuple[list[tuple[str, str, Path]], int, int]:
    """(host, role, path) per transcript file, role "" for a linked session's own, links without one here, and folders
    that cannot be read."""
    files: list[tuple[str, str, Path]] = []
    closed: set[Path] = set()
    missing = 0
    threads = {session for host, session in links if host == "codex"}
    codex, spawned = _codex_files(threads, since, closed) if threads else ({}, set())
    for host, session in links:
        if host == "claude":
            claude = _claude_files(session, closed)
            files += [("claude", role, path) for role, path in claude]
            found = [path for role, path in claude if not role]
        else:
            found = codex.get(session, [])
        if not found:
            missing += 1
    files += [("codex", "subagent" if thread in spawned else "", path)
              for thread, paths in codex.items() for path in paths]
    return files, missing, len(closed)


def _json(path: Path) -> dict[str, Any]:
    """A plan record, or {} before it exists; a damaged one raises, so the lines say why they are missing."""
    if not path.exists():
        return {}
    value = _storage.load_json(path)
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must hold a JSON object")
    return value


def _sequence(start: datetime, closed: dict[str, datetime], remaining: list[str], finish: datetime | None,
              began: dict[str, datetime], now: datetime) -> list[Stage]:
    """Sections in the order they closed, then the next open section or Finish; parallel sections merge."""
    stages: list[Stage] = []
    for name, end in sorted(closed.items(), key=lambda item: item[1]):
        end = max(end, start)
        label, first, names = name, start, (name,)
        # Work that began before the previous stage ended ran beside it, so those sections share one stage.
        while stages and (prior := stages[-1]).end and min(
                (began[n] for n in names if n in began), default=end) < prior.end:
            stages.pop()
            label, first, names = f"{prior.label} + {label}", prior.start, prior.sections + names
        stages.append(Stage(label, first, end, names))
        start = end
    if remaining:
        stages.append(Stage(f"{remaining[0]} (open)", start, None, (remaining[0],)))
    else:
        stages.append(Stage("finish", start, finish if finish and finish >= start else now))
    return stages


def _ordinary_stages(planning: Path, now: datetime) -> list[Stage]:
    from ..core import plan_blocks, policy
    from . import state

    config = _json(planning / "zagrosi_plan_config.json") or _json(planning / "deep_plan_config.json")
    plan_start = _moment(config.get("created_at"))
    if plan_start is None:
        return []
    implementation = _json(state.implementation_state_path(planning))
    started = _moment(implementation.get("created_at"))
    if started is None:
        return [Stage("plan (open)", plan_start, None)]
    closed: dict[str, datetime] = {}
    for group in ("completed_sections", "pending_sections"):
        records = implementation.get(group)
        for name, record in records.items() if isinstance(records, dict) else ():
            if isinstance(record, dict) and (at := _moment(record.get("completed_at"))):
                closed.setdefault(name, at)
    progress = next((path for name in policy.PROGRESS_FILES if (path := planning / "implementation" / name).exists()), None)
    events = _json(progress).get("events") if progress else None
    began: dict[str, datetime] = {}
    latest: dict[str, tuple[Any, datetime]] = {}
    for event in events if isinstance(events, list) else ():
        name = event.get("section") if isinstance(event, dict) else None
        if isinstance(name, str) and (at := _moment(event.get("timestamp"))):
            began[name] = min(began.get(name, at), at)
            latest[name] = (event.get("stage"), at)
    for name, (stage, at) in latest.items():
        # As status reads it: a latest outcome of blocked or disputed ends an unrecorded section until reopened.
        if stage in state.UNPROVEN_OUTCOMES:
            closed.setdefault(name, at)
    index = planning / "sections" / "index.md"
    # Only the section order matters here, so a plan still being repaired keeps its lines.
    manifest = (plan_blocks.parse_numbered_manifest(_storage.read_text(index), "SECTION_MANIFEST", policy.SECTION_RE,
                                                    prefix="section-")[0] if index.is_file() else [])
    for name in manifest:
        receipt = _json(planning / "implementation" / "verification" / f"{name}.json")
        if at := _moment(receipt.get("started_at")):
            began[name] = min(began.get(name, at), at)
    finish = _moment(_json(planning / "implementation" / "provenance.json").get("recorded_at"))
    return [Stage("plan", plan_start, max(started, plan_start)),
            *_sequence(max(started, plan_start), closed, [n for n in manifest if n not in closed], finish, began, now)]


def _state_first_stages(planning: Path, now: datetime) -> list[Stage]:
    from . import state_first

    status = state_first.load_status(planning)
    start = _moment(status.get("created_at"))
    if start is None:
        return []
    # A section reopened after it was done keeps its old completed_at, so its state says whether it is closed.
    closed = {name: at for name, entry in status["sections"].items()
              if isinstance(entry, dict) and entry.get("state") == "done" and (at := _moment(entry.get("completed_at")))}
    final = status.get("final")
    finish = _moment(final.get("finished_at")) if isinstance(final, dict) else None
    return _sequence(start, closed, [name for name in status["sections"] if name not in closed], finish, {}, now)


def _direct_stages(planning: Path, now: datetime) -> list[Stage]:
    from . import direct

    record = direct.load(planning)
    start = _moment(record.get("created_at"))
    review = record.get("review")
    end = _moment(review.get("at")) if isinstance(review, dict) else None
    return [Stage("direct", start, end if end and end >= start else now)] if start else []


def _stages(planning: Path, now: datetime) -> list[Stage]:
    """The plan's stages; Finish and a Direct record end now until their own record closes them."""
    mode = plan_mode(planning)
    return (_direct_stages if mode == "direct" else _state_first_stages if mode == "state-first"
            else _ordinary_stages)(planning, now)


def _wall(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02d}s"
    return f"{seconds // 3600}h {seconds % 3600 // 60:02d}m"


def _line(label: str, rows: list[Request], seconds: float) -> str:
    from .build_measurements import TOKENS

    total = {name: sum(row.counts[name] for row in rows) for name in TOKENS}
    tokens_in = total["input_tokens"]
    cached = total["cached_input_tokens"] * 100 // tokens_in if tokens_in else 0
    models = "/".join(sorted({row.model for row in rows if row.model})) or "unknown"
    return f"{label}: {tokens_in:,} in ({cached}% cached), {total['output_tokens']:,} out, {_wall(seconds)}, {models}"


def _reason(exc: Exception) -> str:
    """Why something could not be read; a file error names the file, never its local path."""
    if isinstance(exc, OSError) and exc.strerror:
        return f"{exc.strerror}: {Path(exc.filename).name}" if isinstance(exc.filename, str) else exc.strerror
    if isinstance(exc, json.JSONDecodeError):
        return f"{exc.msg}: line {exc.lineno} column {exc.colno}"
    return "not UTF-8 text" if isinstance(exc, UnicodeDecodeError) else str(exc)


def _budget(target: Path | None, depth: str | None) -> tuple[int | None, str | None]:
    """The per-section token budget for this depth, or a note saying why the config was ignored."""
    if depth is None or target is None:
        return None, None
    path = target / CONFIG
    try:
        if not _storage.looked_up(path).exists():
            return None, None
        config = _storage.load_json(path)
        budgets = config.get("budgets", {}) if isinstance(config, dict) else None
        if not isinstance(budgets, dict):
            raise ValueError("expected an object with an optional `budgets` object")
        entry = budgets.get(depth)
        if entry is None:
            return None, None
        tokens = entry.get("section_tokens") if isinstance(entry, dict) else None
        if type(tokens) is not int or tokens < 1:
            raise ValueError(f"budgets.{depth}.section_tokens must be a positive integer")
        return tokens, None
    except DATA_ERRORS as exc:
        return None, f"budget ignored: {CONFIG}: {_reason(exc)}"


def _measure(planning: Path, target: Path | None, depth: str | None, budget: int | None,
             notes: list[str]) -> dict[str, Any]:
    from . import build_measurements as measurements

    result: dict[str, Any] = {"lines": [], "warnings": [], "notes": notes, "section_warnings": []}
    links = linked_sessions(planning, link_store(planning, target))
    if not links:
        notes.insert(0, UNLINKED)
        return result
    now = datetime.now(timezone.utc)
    stages = _stages(planning, now)
    if not stages:
        notes.insert(0, "unavailable: the plan's records have no start time")
        return result
    files, missing, closed = _transcripts(links, min(stage.start for stage in stages).timestamp())
    rows: dict[Any, Request] = {}
    roles: dict[Any, str] = {}
    spans: list[tuple[datetime, datetime]] = []
    unread = skipped = 0
    for host, role, path in files:
        try:
            found, lost = measurements.transcript_requests(path, host)
        except OSError:
            unread += 1
            continue
        skipped += lost
        if found:  # A delegated agent working while its session waits still shows the session was recorded.
            spans.append((min(row.at for row in found.values()), max(row.at for row in found.values())))
        for key in found:
            roles.setdefault((host, key), role)
        measurements.merge_requests(rows, {(host, key): row for key, row in found.items()})
    for stage in stages:
        inside = [key for key, row in rows.items() if stage.start <= row.at and (stage.end is None or row.at < stage.end)]
        by_role: dict[str, list[Request]] = defaultdict(list)
        for key in inside:
            by_role[roles[key]].append(rows[key])
        if stage.end is not None and not any(first < stage.end and last >= stage.start for first, last in spans):
            result["lines"].append(f"{stage.label}: unavailable (no linked transcript covers it)")
        elif stage.end is None and not inside:
            result["lines"].append(f"{stage.label}: no usage recorded yet")
        else:
            result["lines"].append(_line(stage.label, by_role.pop("", []), ((stage.end or now) - stage.start).total_seconds()))
        for role in sorted(name for name in by_role if name):
            times = [row.at for row in by_role[role]]
            result["lines"].append(_line(f"{stage.label} {role}", by_role[role], (max(times) - min(times)).total_seconds()))
        used = sum(rows[key].counts["input_tokens"] + rows[key].counts["output_tokens"] for key in inside)
        if budget and stage.sections and used > budget * len(stage.sections):
            warning = f"{stage.label} used {used:,} tokens, over the {depth} budget of {budget:,} per section"
            result["warnings"].append(warning)
            result["section_warnings"].append((stage.sections, warning))
    if missing:
        notes.append(f"partial: {missing} linked session(s) have no transcript here; totals may be low")
    if closed:
        notes.append(f"partial: {closed} transcript folder(s) could not be read; totals may be low")
    if unread:
        notes.append(f"partial: {unread} transcript file(s) could not be read; totals may be low")
    if skipped:
        notes.append(f"partial: {skipped} transcript line(s) could not be read; totals may be low")
    return result


def _compute(planning: Path, target: Path | None, depth: str | None, *, budget_only: bool = False) -> dict[str, Any] | None:
    depth = "lean" if depth == "fast" else depth  # `fast` is lean's compatibility alias.
    budget, budget_note = _budget(target, depth)
    if budget_only and budget is None:
        return None if budget_note is None else {"notes": [budget_note]}
    notes = [budget_note] if budget_note else []
    try:
        return _measure(planning.resolve(), target, depth, budget, notes)
    except DATA_ERRORS as exc:
        return {"notes": [*notes, f"unavailable: {_reason(exc)}"]}


def _public(result: dict[str, Any]) -> dict[str, Any]:
    return {key: result[key] for key in ("lines", "warnings", "notes") if result.get(key)}


def report(planning_dir: Path, target_dir: Path | None, depth: str | None) -> dict[str, Any]:
    """One line per stage and delegated role, budget warnings and notes on what could not be counted."""
    return _public(_compute(Path(planning_dir), Path(target_dir) if target_dir else None, depth) or {})


def _shown(planning: Path, target: Path | None, link: bool,
           compute: Callable[[], dict[str, Any] | None]) -> dict[str, Any] | None:
    """Usage as a command shows it: the command's own session linked first when it is a plan command, so a
    session's first plan command already counts, and never an exception, since usage only reports."""
    notes = []
    if link:
        try:
            link_plan(planning, target)
        except DATA_ERRORS as exc:  # The command's own link afterwards reports the cause on stderr.
            notes.append(f"partial: this session could not be linked ({type(exc).__name__}); totals may be low")
    try:
        result = compute()
    except Exception as exc:  # A defect in usage must never fail the command that shows it; report it.
        result = {"notes": [f"unavailable: {type(exc).__name__}: {exc}"]}
    if result is not None and notes:
        result["notes"] = [*notes, *result.get("notes", [])]
    return result


def section_report(planning_dir: Path, target_dir: Path | None, depth: str | None, section: str, *,
                   link: bool = False) -> dict[str, Any] | None:
    """A just-recorded section's budget warning and notes; None without a budget, before reading any transcript."""
    def compute() -> dict[str, Any] | None:
        result = _compute(Path(planning_dir), Path(target_dir) if target_dir else None, depth, budget_only=True)
        if result is None:
            return None
        result["warnings"] = [warning for names, warning in result.get("section_warnings", ()) if section in names]
        result["lines"] = []
        return _public(result)

    return _shown(Path(planning_dir), Path(target_dir) if target_dir else None, link, compute)


def plan_report(planning_dir: Path, *, link: bool = False) -> dict[str, Any] | None:
    """Usage for `status` and Finish; None when the directory holds no plan. Usage never fails its caller."""
    from ..plan import artifacts

    planning = Path(planning_dir).resolve()

    def compute() -> dict[str, Any] | None:
        try:
            mode = plan_mode(planning)
            if mode == "plan" and not any((planning / name).is_file() for name in PLAN_CONFIGS):
                return None
            # A Direct record is one small change with no section budget; state-first plans are lean.
            depth = artifacts.planning_depth(planning) if mode == "plan" else None if mode == "direct" else "lean"
            return report(planning, plan_target(planning), depth)
        except DATA_ERRORS as exc:
            return {"notes": [f"unavailable: {_reason(exc)}"]}

    return _shown(planning, None, link, compute)


def with_usage(payload: dict[str, Any], planning_dir: Path, *, link: bool = False) -> dict[str, Any]:
    """Add usage lines to a status, next-section or Finish payload; `status_payload`, which hooks read, has none.

    Finish passes `link`, being a plan command: its own session counts even when Finish is its first.
    """
    if shown := plan_report(planning_dir, link=link):
        payload["usage"] = shown
    return payload
