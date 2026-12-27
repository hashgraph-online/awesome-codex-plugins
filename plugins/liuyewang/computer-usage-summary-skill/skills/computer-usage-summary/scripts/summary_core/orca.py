"""Optional read-only Orca task attribution.

Maps Orca foreground seconds to project labels through completed task
windows read from the local Orca task database. Task titles stay in memory
for matching and are never returned, logged or written into any report.
"""

import datetime as dt
import os
import re
import sqlite3
import urllib.parse
from collections import Counter

from .intervals import merge_intervals, parse_time
from .models import normalize_title
from .projects import _foreground

APP = "orca"
BUCKET = "Orca（数字CEO）"
_MARKER = {"orca": re.compile("")}


class OrcaUnavailable(RuntimeError):
    """Raised when the configured local Orca task store cannot be read."""


def parse_config(value):
    """Validate the optional private orca_tasks config; None when absent."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError('配置里的 orca_tasks 必须是对象：{"enabled": true, "db": "路径"}')
    extra = sorted(set(value) - {"enabled", "db", "show_tasks"})
    if extra:
        raise ValueError("orca_tasks 有不认识的字段：" + "、".join(extra))
    enabled = value.get("enabled")
    if not isinstance(enabled, bool):
        raise ValueError("orca_tasks.enabled 必须是 true 或 false")
    show_tasks = value.get("show_tasks", False)
    if not isinstance(show_tasks, bool):
        raise ValueError("orca_tasks.show_tasks 必须是 true 或 false")
    if not enabled:
        return {"enabled": False, "db": None, "show_tasks": False}
    path = value.get("db")
    if not isinstance(path, str) or not path.strip():
        raise ValueError("orca_tasks.db 必须是本机 Orca 任务库的路径")
    return {"enabled": True, "db": os.path.expanduser(path.strip()), "show_tasks": show_tasks}


def _uri(path):
    """SQLite URI for a read-only local file (POSIX and Windows separators)."""
    text = os.path.abspath(path).replace("\\", "/")
    return "file:" + urllib.parse.quote(text, safe="/:") + "?mode=ro"


def _connect(path):
    if not os.path.isfile(path):
        raise OrcaUnavailable("任务库不存在")
    uri = _uri(path)
    try:
        connection = sqlite3.connect(uri, uri=True, timeout=3.0)
        connection.execute("PRAGMA query_only = ON")
        return connection
    except sqlite3.Error as error:
        raise OrcaUnavailable("任务库不可读") from error


def count_tasks(path):
    connection = _connect(path)
    try:
        return connection.execute("SELECT count(*) FROM tasks").fetchone()[0]
    except sqlite3.Error as error:
        raise OrcaUnavailable("任务表结构变化") from error
    finally:
        connection.close()


def task_rows(path):
    connection = _connect(path)
    try:
        return connection.execute(
            "SELECT coalesce(task_title, display_name), created_at, completed_at"
            " FROM tasks"
        ).fetchall()
    except sqlite3.Error as error:
        raise OrcaUnavailable("任务表结构变化") from error
    finally:
        connection.close()


def _unique_project(text, markers, normalize=True):
    """Single non-bucket project label matching text, else None; text stays local."""
    if not isinstance(text, str) or not text:
        return None
    normalized = normalize_title(text) if normalize else text
    hits = {
        label
        for label, pattern in markers.items()
        if label != BUCKET and pattern.search(normalized)
    }
    return next(iter(hits)) if len(hits) == 1 else None


def load_tasks(path, start, end, terms, safe):
    """Return (start, end, project-or-None) for completed tasks overlapping the day."""
    from .keywords import patterns

    markers = patterns(terms, safe)
    tasks = []
    for title, created, completed in task_rows(path):
        if not isinstance(created, str) or not isinstance(completed, str):
            continue
        try:
            opened = dt.datetime.strptime(created.strip(), "%Y-%m-%d %H:%M:%S")
            closed = parse_time(completed.strip())
        except (ValueError, TypeError, OverflowError):
            continue
        if closed.tzinfo is None:
            continue
        opened = opened.replace(tzinfo=dt.timezone.utc)
        if closed <= opened or opened >= end or closed <= start:
            continue
        project = _unique_project(title, markers)
        tasks.append((opened, closed, project))
    return tasks


def foreground_spans(windows, active, start, end):
    """Merged active foreground intervals where the app is Orca."""
    entries = [
        window
        for window in windows
        if ((window.get("data") or {}).get("app") or "").casefold() == APP
    ]
    if not entries:
        return []
    tagged = []
    _foreground(entries, active, start, end, _MARKER, {}, tagged)
    return merge_intervals((left, right) for left, right, _ in tagged)


def attribute(spans, tasks):
    """Split Orca spans by task windows; unique mapped projects only."""
    windows = sorted(tasks)
    covered = mapped = 0.0
    pieces = []
    for left, right in spans:
        if right <= left:
            continue
        cuts = {left, right}
        for opened, closed, _ in windows:
            if opened < right and closed > left:
                cuts.update((max(left, opened), min(right, closed)))
        points = sorted(cuts)
        for first, second in zip(points, points[1:]):
            if second <= first:
                continue
            seconds = (second - first).total_seconds()
            inside = [
                project
                for opened, closed, project in windows
                if opened <= first and closed >= second
            ]
            if not inside:
                pieces.append((first, second, seconds, None, False))
                continue
            covered += seconds
            projects = {project for project in inside if project}
            if len(projects) == 1:
                label = next(iter(projects))
                mapped += seconds
                pieces.append((first, second, seconds, label, True))
            else:
                pieces.append((first, second, seconds, None, True))
    totals = Counter()
    output = []
    unattributed = 0.0
    for first, second, seconds, label, inside in pieces:
        if label:
            target = label
        else:
            target = BUCKET
            if inside:
                unattributed += seconds
        totals[target] += seconds
        output.append((first, second, target))
    total = sum(totals.values())
    covered_spans = merge_intervals(
        (first, second)
        for first, second, _seconds, _label, inside in pieces
        if inside
    )
    return {
        "spans": output,
        "covered_spans": covered_spans,
        "summary": {
            "total_seconds": round(total, 3),
            "covered_seconds": round(covered, 3),
            "mapped_seconds": round(mapped, 3),
            "uncovered_seconds": round(total - covered, 3),
            "unattributed_seconds": round(unattributed, 3),
            "projects": {
                label: round(seconds / 60, 1)
                for label, seconds in sorted(
                    totals.items(), key=lambda item: (-item[1], item[0])
                )
                if seconds > 0
            },
        },
    }


def annotate_covered(blocks, covered_spans):
    """Attach block['orca_covered_seconds'] = overlap with task-window seconds."""
    if not covered_spans:
        return
    for block in blocks:
        left, right = (dt.datetime.fromisoformat(block[k]) for k in ("start", "end"))
        seconds = 0.0
        for first, second in covered_spans:
            if first < right and second > left:
                seconds += (min(right, second) - max(left, first)).total_seconds()
        if seconds > 0:
            block["orca_covered_seconds"] = round(seconds, 3)


def _task_log_rows(path):
    connection = _connect(path)
    try:
        return connection.execute(
            "SELECT coalesce(task_title, display_name), status, created_at, completed_at"
            " FROM tasks"
        ).fetchall()
    except sqlite3.Error as error:
        raise OrcaUnavailable("任务表结构变化") from error
    finally:
        connection.close()


def day_tasks(path, start, end, safe=None):
    """Return the day's Orca task log ordered by start (local ISO times).

    Read-only; includes failed and unfinished rows (completed_at empty) whose
    created_at falls in [start, end). Titles are for the local review report
    only (opt-in via orca_tasks.show_tasks) and are never uploaded to Feishu.
    """
    zone = start.tzinfo
    rows = []
    for title, status, created, completed in _task_log_rows(path):
        title = (title or "").strip() if isinstance(title, str) else ""
        if not title or title == "New messages":
            continue
        if not isinstance(created, str) or not created.strip():
            continue
        try:
            opened = dt.datetime.strptime(created.strip(), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                opened = parse_time(created.strip())
            except (ValueError, TypeError, OverflowError):
                continue
            if opened.tzinfo is None:
                continue
        else:
            opened = opened.replace(tzinfo=dt.timezone.utc)
        closed = None
        if isinstance(completed, str) and completed.strip():
            try:
                closed = parse_time(completed.strip())
            except (ValueError, TypeError, OverflowError):
                closed = None
            if closed is not None and closed.tzinfo is None:
                closed = None
        if closed is not None and closed <= opened:
            closed = None
        if closed is None:
            if opened < start or opened >= end:
                continue
        elif opened >= end or closed <= start:
            continue
        rows.append(
            {
                "title": safe(title) if safe else title[:120],
                "status": (status or "").strip() or "unknown",
                "start": opened.astimezone(zone).isoformat(),
                "end": closed.astimezone(zone).isoformat() if closed else None,
            }
        )
    return sorted(rows, key=lambda row: row["start"])
