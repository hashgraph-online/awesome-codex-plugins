"""Optional read-only Codex thread log.

Reads the local Codex state database (`threads`) and the turn history
(`thread_turns`) to report which projects Codex worked in, when, and how many
turns it took. Titles stay in memory unless the private config opts in with
`show_tasks`; no prompt or response text is read.
"""

import datetime as dt
import glob
import os
import re
import sqlite3

from .intervals import merge_intervals
from .orca import BUCKET, _path_project, _unique_project, _uri

TITLE_LIMIT = 80


class CodexUnavailable(RuntimeError):
    """Raised when the configured local Codex stores cannot be read."""


def _find_history(state_db):
    """Newest sibling thread_history_*.sqlite next to the state database."""
    folder = os.path.dirname(os.path.abspath(state_db))
    candidates = sorted(glob.glob(os.path.join(folder, "thread_history_*.sqlite")))
    return candidates[-1] if candidates else None


def parse_config(value):
    """Validate the optional private codex_tasks config; None when absent."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError('配置里的 codex_tasks 必须是对象：{"enabled": true, "db": "路径"}')
    extra = sorted(set(value) - {"enabled", "db", "history", "show_tasks"})
    if extra:
        raise ValueError("codex_tasks 有不认识的字段：" + "、".join(extra))
    enabled = value.get("enabled")
    if not isinstance(enabled, bool):
        raise ValueError("codex_tasks.enabled 必须是 true 或 false")
    show_tasks = value.get("show_tasks", False)
    if not isinstance(show_tasks, bool):
        raise ValueError("codex_tasks.show_tasks 必须是 true 或 false")
    if not enabled:
        return {"enabled": False, "db": None, "history": None, "show_tasks": False}
    path = value.get("db")
    if not isinstance(path, str) or not path.strip():
        raise ValueError("codex_tasks.db 必须是本机 Codex state 数据库（state_5.sqlite）的路径")
    history = value.get("history")
    if history is not None and (not isinstance(history, str) or not history.strip()):
        raise ValueError("codex_tasks.history 必须是本机 Codex thread_history 数据库的路径")
    state_db = os.path.expanduser(path.strip())
    history_db = (
        os.path.expanduser(history.strip()) if history else _find_history(state_db)
    )
    return {
        "enabled": True,
        "db": state_db,
        "history": history_db,
        "show_tasks": show_tasks,
    }


def _norm(text):
    """Loose comparable form for project names (spaces, dashes, brackets)."""
    return re.sub(r"\s+", "", re.sub(r"[\-—–_/·、（）()\[\]【】]+", " ", text)).casefold()


def _match_label(name, labels):
    """Configured project label matching a Codex project name, else None."""
    norm = _norm(name)
    if not norm:
        return None
    exact = [label for label in labels if _norm(label) == norm]
    if len(exact) == 1:
        return exact[0]
    partial = [
        label
        for label in labels
        if _norm(label) and (_norm(label) in norm or norm in _norm(label))
    ]
    return partial[0] if len(partial) == 1 else None


def _codex_projects(connection):
    """List of (root path, project name) from Codex's own project table."""
    try:
        rows = connection.execute(
            "SELECT pr.path, p.name FROM project_roots pr"
            " JOIN projects p ON p.id = pr.project_id"
        ).fetchall()
    except sqlite3.Error:
        return []
    pairs = [
        (str(path).replace("\\", "/").rstrip("/"), str(name))
        for path, name in rows
        if isinstance(path, str) and isinstance(name, str)
    ]
    return sorted(pairs, key=lambda pair: -len(pair[0]))


def _codex_project(cwd, pairs):
    """Longest Codex project root containing cwd (or None)."""
    for root, name in pairs:
        if root and (cwd == root or cwd.startswith(root + "/")):
            return name
    return None


def _connect(path, label):
    if not os.path.isfile(path):
        raise CodexUnavailable(f"{label}不存在")
    try:
        connection = sqlite3.connect(_uri(path), uri=True, timeout=3.0)
        connection.execute("PRAGMA query_only = ON")
        return connection
    except sqlite3.Error as error:
        raise CodexUnavailable(f"{label}不可读") from error


def count_threads(state_db):
    connection = _connect(state_db, "会话库")
    try:
        return connection.execute("SELECT count(*) FROM threads").fetchone()[0]
    except sqlite3.Error as error:
        raise CodexUnavailable("会话表结构变化") from error
    finally:
        connection.close()


def _peak(intervals):
    points = []
    for left, right in intervals:
        points.append((left, 1))
        points.append((right, -1))
    points.sort(key=lambda item: (item[0], item[1]))
    current = best = 0
    for _moment, delta in points:
        current += delta
        best = max(best, current)
    return best


def thread_log(state_db, history_db, start, end, terms, safe=None, show_titles=False):
    """Threads active in the day: project, when, turns and turn-time.

    Wall seconds come from the individual turns (started_at → completed_at),
    not from the thread's whole span, so a conversation that stays open all
    day does not count as a full day of work. Orca-relayed threads and
    subagent/guardian threads are counted under `summary.excluded` and kept
    out of the per-project numbers. Returns None when the turn history is
    missing.
    """
    from .keywords import patterns

    if not history_db or not os.path.isfile(history_db):
        return None
    zone = start.tzinfo
    start_ts, end_ts = int(start.timestamp()), int(end.timestamp())
    state = _connect(state_db, "会话库")
    try:
        rows = state.execute("SELECT id, title, cwd, source FROM threads").fetchall()
        project_pairs = _codex_projects(state)
    except sqlite3.Error as error:
        raise CodexUnavailable("会话表结构变化") from error
    finally:
        state.close()
    threads = {row[0]: (row[1], row[2], row[3]) for row in rows}
    history = _connect(history_db, "轮次库")
    try:
        turns = history.execute(
            "SELECT thread_id, status, started_at, completed_at FROM thread_turns"
            " WHERE started_at < ? AND coalesce(completed_at, started_at) >= ?",
            (end_ts, start_ts),
        ).fetchall()
    except sqlite3.Error as error:
        raise CodexUnavailable("轮次表结构变化") from error
    finally:
        history.close()

    markers = patterns(terms, safe) if terms else {}
    labels = [label for label in markers if label != BUCKET] if markers else []
    by_thread = {}
    for thread_id, status, started, completed in turns:
        if not isinstance(started, (int, float)):
            continue
        has_end = isinstance(completed, (int, float)) and completed >= started
        left = max(start_ts, int(started))
        right = min(end_ts, int(completed)) if has_end else left
        seconds = float(max(0, right - left))
        bucket = by_thread.setdefault(
            thread_id,
            {
                "turns": 0,
                "failed": 0,
                "interrupted": 0,
                "open": 0,
                "seconds": 0.0,
                "intervals": [],
                "first": int(started),
                "last": int(completed) if has_end else int(started),
            },
        )
        bucket["turns"] += 1
        bucket["seconds"] += seconds
        bucket["intervals"].append((left, right))
        bucket["first"] = min(bucket["first"], int(started))
        bucket["last"] = max(bucket["last"], int(completed) if has_end else int(started))
        if status == "failed":
            bucket["failed"] += 1
        elif status == "interrupted":
            bucket["interrupted"] += 1
        elif status != "completed":
            bucket["open"] += 1

    entries = []
    turn_intervals = []
    excluded = {"orca": 0, "guardian": 0, "subagent": 0}
    for thread_id, bucket in by_thread.items():
        title, cwd, source = threads.get(thread_id, (None, None, None))
        title = title if isinstance(title, str) else ""
        cwd = (cwd or "").replace("\\", "/")
        source_text = source if isinstance(source, str) else ""
        if "guardian" in source_text or title.strip() == "Guardian review":
            excluded["guardian"] += 1
            continue
        if "subagent" in source_text:
            excluded["subagent"] += 1
            continue
        if (
            "/orca/" in cwd
            or "/.orca/" in cwd
            or title.startswith("You are working inside Orca")
            or title.startswith("[Orca ")
        ):
            excluded["orca"] += 1
            continue
        for interval in bucket["intervals"]:
            if interval[1] > interval[0]:
                turn_intervals.append(interval)
        project = _path_project(cwd, markers)
        source_label = "path" if project else "none"
        if not project and project_pairs:
            codex_name = _codex_project(cwd, project_pairs)
            if codex_name:
                project = _match_label(codex_name, labels) or codex_name[:30]
                source_label = "codex_project"
        if not project:
            project = _unique_project(title, markers)
            source_label = "title" if project else "none"
        label = (
            title.strip().splitlines()[0]
            if title.strip()
            else os.path.basename(cwd.rstrip("/"))
        )
        label = label[:TITLE_LIMIT]
        if safe:
            label = safe(label)
        if bucket["failed"]:
            status = "failed"
        elif bucket["open"]:
            status = "open"
        else:
            status = "completed"
        shown_start = min(max(bucket["first"], start_ts), end_ts)
        shown_end = min(max(bucket["last"], shown_start), end_ts)
        entries.append(
            {
                "title": label if show_titles else None,
                "start": dt.datetime.fromtimestamp(shown_start, zone).isoformat(),
                "end": dt.datetime.fromtimestamp(shown_end, zone).isoformat(),
                "turns": bucket["turns"],
                "failed_turns": bucket["failed"],
                "interrupted_turns": bucket["interrupted"],
                "status": status,
                "project": project,
                "project_source": source_label,
                "seconds": round(bucket["seconds"], 3),
            }
        )
    entries.sort(key=lambda entry: entry["start"])
    spans = merge_intervals(
        (dt.datetime.fromtimestamp(a, zone), dt.datetime.fromtimestamp(b, zone))
        for a, b in turn_intervals
    )
    projects = {}
    for entry in entries:
        label = entry["project"] or "未映射"
        bucket = projects.setdefault(
            label, {"threads": 0, "turns": 0, "failed_turns": 0, "wall_seconds": 0.0}
        )
        bucket["threads"] += 1
        bucket["turns"] += entry["turns"]
        bucket["failed_turns"] += entry["failed_turns"]
        bucket["wall_seconds"] += entry["seconds"]
    for bucket in projects.values():
        bucket["wall_seconds"] = round(bucket["wall_seconds"], 3)
    summary = {
        "threads": len(entries),
        "turns": sum(entry["turns"] for entry in entries),
        "failed_turns": sum(entry["failed_turns"] for entry in entries),
        "interrupted_turns": sum(entry["interrupted_turns"] for entry in entries),
        "completed": sum(1 for entry in entries if entry["status"] == "completed"),
        "failed": sum(1 for entry in entries if entry["status"] == "failed"),
        "open": sum(1 for entry in entries if entry["status"] == "open"),
        "wall_seconds": round(sum(entry["seconds"] for entry in entries), 3),
        "coverage_seconds": round(
            sum((b - a).total_seconds() for a, b in spans), 3
        ),
        "peak_parallel": _peak(turn_intervals),
        "projects": dict(
            sorted(projects.items(), key=lambda item: (-item[1]["wall_seconds"], item[0]))
        ),
        "excluded": excluded,
    }
    return {"items": entries, "summary": summary, "spans": spans}
