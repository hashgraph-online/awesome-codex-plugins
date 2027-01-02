"""Optional read-only Orca task attribution.

Maps Orca foreground seconds to project labels through completed task
windows read from the local Orca task database. Task titles stay in memory
for matching and are never returned, logged or written into any report.
"""

import datetime as dt
import json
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


def _opened_at(created):
    """Parse tasks.created_at (UTC text) into an aware datetime."""
    if not isinstance(created, str) or not created.strip():
        return None
    try:
        return dt.datetime.strptime(created.strip(), "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=dt.timezone.utc
        )
    except ValueError:
        try:
            moment = parse_time(created.strip())
        except (ValueError, TypeError, OverflowError):
            return None
        return moment if moment.tzinfo is not None else None


def _closed_at(opened, completed):
    """Parse tasks.completed_at (ISO Z); None when empty, naive or not after start."""
    if not isinstance(completed, str) or not completed.strip():
        return None
    try:
        closed = parse_time(completed.strip())
    except (ValueError, TypeError, OverflowError):
        return None
    if closed.tzinfo is None or closed <= opened:
        return None
    return closed


def _worker_meta(options, dock_model):
    """Agent, model and worktree from worker_dispatches.start_options JSON."""
    agent, model, worktree = None, dock_model if isinstance(dock_model, str) else None, None
    data = None
    if isinstance(options, str) and options.strip():
        try:
            data = json.loads(options)
        except ValueError:
            data = None
    if isinstance(data, dict):
        if isinstance(data.get("agent"), str) and data["agent"].strip():
            agent = data["agent"].strip()
        launch = data.get("launch")
        if isinstance(launch, dict):
            for key in ("effective", "requested"):
                block = launch.get(key)
                if not isinstance(block, dict):
                    continue
                if not agent:
                    candidate = block.get("agent")
                    if isinstance(candidate, str) and candidate.strip():
                        agent = candidate.strip()
                if not model:
                    candidate = block.get("model")
                    if isinstance(candidate, str) and candidate.strip():
                        model = candidate.strip()
        worktree = data.get("worktree") if isinstance(data.get("worktree"), str) else None
    return agent or "unknown", model, worktree


def _worktree_path(worktree):
    """Filesystem path inside a worktree descriptor, else None."""
    if not isinstance(worktree, str) or not worktree.strip():
        return None
    text = worktree.strip()
    if "::" in text:
        text = text.split("::", 1)[1]
    elif text.startswith("path:"):
        text = text[5:]
    if not text or text in ("current", "new-child") or text.startswith(("id:", "folder:")):
        return None
    return text if ("/" in text or "\\" in text) else None


def _path_project(path_text, markers):
    """Unique non-bucket project hit inside a worktree path, else None."""
    if not path_text or not markers:
        return None
    hits = {
        label
        for label, pattern in markers.items()
        if label != BUCKET and pattern.search(path_text)
    }
    return next(iter(hits)) if len(hits) == 1 else None


def _worker_rows(path):
    """Task rows with worker identity; None when the store lacks worker tables."""
    connection = _connect(path)
    try:
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if not {"dispatch_contexts", "worker_dispatches"} <= names:
            return None
        dock = "worker_dock_facts" in names
        sql = (
            "SELECT coalesce(t.task_title, t.display_name), t.created_at, t.completed_at,"
            " t.status, d.status, d.failure_count, w.start_options"
            + (", f.model" if dock else ", NULL")
            + " FROM tasks t"
            " LEFT JOIN dispatch_contexts d ON d.task_id = t.id"
            " LEFT JOIN worker_dispatches w ON w.dispatch_id = d.id"
            + (" LEFT JOIN worker_dock_facts f ON f.dispatch_id = d.id" if dock else "")
        )
        return connection.execute(sql).fetchall()
    except sqlite3.Error:
        return None
    finally:
        connection.close()


def worker_support(path):
    """True when the store exposes dispatch/worker tables (agent + model)."""
    connection = _connect(path)
    try:
        names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        return {"dispatch_contexts", "worker_dispatches"} <= names
    except sqlite3.Error:
        return False
    finally:
        connection.close()


def peak_count(intervals):
    """Largest number of intervals covering one instant."""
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


def worker_log(path, start, end, terms, safe=None, show_titles=False):
    """Per-task worker identity (agent/model/project) and a roll-up for the day.

    Returns None when the local store has no dispatch/worker tables (older
    Orca builds) so callers can skip the section. Titles only when show_titles.
    """
    from .keywords import patterns

    rows = _worker_rows(path)
    if rows is None:
        return None
    markers = patterns(terms, safe) if terms else {}
    zone = start.tzinfo
    entries = []
    intervals = []
    for title, created, completed, status, _dstatus, failures, options, model in rows:
        title = title.strip() if isinstance(title, str) else ""
        if not title or title == "New messages":
            continue
        opened = _opened_at(created)
        if opened is None:
            continue
        closed = _closed_at(opened, completed)
        if closed is None:
            if opened < start or opened >= end:
                continue
        elif opened >= end or closed <= start:
            continue
        agent, model, worktree = _worker_meta(options, model)
        project = _path_project(_worktree_path(worktree), markers)
        source = "worktree" if project else "none"
        if not project:
            project = _unique_project(title, markers)
            source = "title" if project else "none"
        seconds = 0.0
        if closed is not None:
            left, right = max(opened, start), min(closed, end)
            seconds = max(0.0, (right - left).total_seconds())
            if seconds:
                intervals.append((left, right))
        label = (status or "").strip() or "unknown"
        entries.append(
            {
                "title": (safe(title) if safe else title[:120]) if show_titles else None,
                "start": opened.astimezone(zone).isoformat(),
                "end": closed.astimezone(zone).isoformat() if closed else None,
                "status": label,
                "agent": agent,
                "model": model,
                "project": project,
                "project_source": source,
                "seconds": round(seconds, 3),
                "failed": label == "failed" or bool(failures),
            }
        )
    entries.sort(key=lambda entry: entry["start"])
    agents = {}
    projects = {}
    for entry in entries:
        agent = entry["agent"]
        bucket = agents.setdefault(
            agent,
            {"tasks": 0, "completed": 0, "failed": 0, "open": 0, "wall_seconds": 0.0},
        )
        bucket["tasks"] += 1
        if entry["status"] == "completed":
            bucket["completed"] += 1
        elif entry["failed"]:
            bucket["failed"] += 1
        else:
            bucket["open"] += 1
        bucket["wall_seconds"] += entry["seconds"]
        label = entry["project"] or "未映射"
        project = projects.setdefault(
            label,
            {"tasks": 0, "completed": 0, "failed": 0, "wall_seconds": 0.0, "agents": {}},
        )
        project["tasks"] += 1
        if entry["status"] == "completed":
            project["completed"] += 1
        elif entry["failed"]:
            project["failed"] += 1
        project["wall_seconds"] += entry["seconds"]
        project["agents"][agent] = project["agents"].get(agent, 0) + 1
    for bucket in list(agents.values()) + list(projects.values()):
        bucket["wall_seconds"] = round(bucket["wall_seconds"], 3)
    spans = merge_intervals(intervals)
    summary = {
        "tasks": len(entries),
        "completed": sum(1 for e in entries if e["status"] == "completed"),
        "failed": sum(1 for e in entries if e["failed"] and e["status"] != "completed"),
        "open": sum(
            1 for e in entries if e["status"] != "completed" and not e["failed"]
        ),
        "wall_seconds": round(sum(e["seconds"] for e in entries), 3),
        "coverage_seconds": round(sum((b - a).total_seconds() for a, b in spans), 3),
        "peak_parallel": peak_count(intervals),
        "agents": dict(sorted(agents.items(), key=lambda item: (-item[1]["tasks"], item[0]))),
        "projects": dict(
            sorted(projects.items(), key=lambda item: (-item[1]["wall_seconds"], item[0]))
        ),
        "first_start": entries[0]["start"] if entries else None,
        "last_end": max(
            (e["end"] for e in entries if e["end"]), default=None
        ),
    }
    return {"tasks": entries, "summary": summary, "spans": spans}
