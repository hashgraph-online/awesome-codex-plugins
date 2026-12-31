"""Opt-in, local project evidence. Never assign time from background events."""

import datetime as dt
import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from .intervals import clip_event, overlap, parse_time


def _foreground(windows, active, start, end, markers, titles, tagged=None):
    # Split at every boundary. Competing observations cannot earn the
    # same second twice, even if one of them has no project marker.
    changes = defaultdict(Counter)
    for event in windows:
        left, right = clip_event(event, start, end)
        if right <= left:
            continue
        title = event["data"].get("title") or ""
        matches = {name for name, pattern in markers.items() if pattern.search(title)}
        if (event["data"].get("app") or "").casefold() in {
            "chatgpt",
            "codex",
        } and title in titles:
            matches.add(titles[title])
        key = next(iter(matches)) if len(matches) == 1 else None
        changes[left][key] += 1
        changes[right][key] -= 1
    totals = Counter()
    live = Counter()
    previous = start
    for moment, change in sorted(changes.items()):
        if len(live) == 1 and None not in live:
            key = next(iter(live))
            totals[key] += overlap(previous, moment, active)
            if tagged is not None:
                tagged.extend(
                    (max(a, previous), min(b, moment), key)
                    for a, b in active
                    if a < moment and b > previous
                )
        live.update(change)
        live = +live
        previous = moment
    return totals


def _commits(folder, start, end):
    if not (folder / ".git").exists():
        return None
    try:
        output = subprocess.check_output(
            [
                "git",
                "--no-pager",
                "-C",
                str(folder),
                "log",
                "--no-show-signature",
                "--format=%ct %H",
                "--since-as-filter=@" + str(int(start.timestamp())),
                "--until=@" + str(int(end.timestamp())),
                "HEAD",
            ],
            env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
            stderr=subprocess.DEVNULL,
            timeout=12,
            text=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return [
        (int(stamp), sha[:10])
        for row in output.splitlines()
        for stamp, sha in [row.split()]
        if start.timestamp() <= int(stamp) < end.timestamp()
    ]


def _progress(folder, day):
    hits = {}
    for name in ("PROGRESS.md", "LOOP-PROGRESS.md"):
        path = folder / name
        if path.is_file() and not path.is_symlink():
            with path.open(encoding="utf-8", errors="replace") as stream:
                hits[name] = [
                    i
                    for i, line in enumerate(stream, 1)
                    if line.lstrip().startswith("#") and day in line
                ]
    return hits or None


def _sessions(root, folders, start):
    """Include older threads updated that day. Ignore message bodies and child agents."""
    root = Path(root).expanduser()
    if not root.is_dir():
        raise ValueError("Invalid sessions directory")
    records = []
    skipped = 0
    for file in root.glob("*/*/*/rollout-*.jsonl"):
        if file.is_symlink() or file.stat().st_mtime < start.timestamp():
            continue
        try:
            with file.open("rb") as stream:
                header = json.loads(stream.readline())
                meta = header["payload"]
                if header["type"] != "session_meta" or isinstance(
                    meta.get("source"), dict
                ):
                    continue
                folder = Path(meta["cwd"]).resolve()
                if folder not in folders:
                    continue
                for line in stream:
                    if b'"event_msg"' not in line[:200] or not any(
                        tag in line[:300]
                        for tag in (b'"task_started"', b'"task_complete"')
                    ):
                        continue
                    event = json.loads(line)
                    payload = event["payload"]
                    if event["type"] != "event_msg":
                        continue
                    if payload["type"] == "task_started":
                        stamp = parse_time(event["timestamp"])
                        if stamp.tzinfo and stamp >= start:
                            records.append((folder, meta["id"], stamp, None))
                    elif payload["type"] == "task_complete":
                        left = payload.get("started_at")
                        right = payload.get("completed_at")
                        if (
                            isinstance(left, int)
                            and isinstance(right, int)
                            and left < right
                            and right > start.timestamp()
                        ):
                            records.append(
                                (
                                    folder,
                                    meta["id"],
                                    dt.datetime.fromtimestamp(left, dt.timezone.utc),
                                    dt.datetime.fromtimestamp(right, dt.timezone.utc),
                                )
                            )
        except (
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            OverflowError,
            OSError,
        ):
            skipped += 1
    return records, skipped


def _thread_titles(index, threads):
    # A repeated or renamed title is not a stable project identifier.
    owners = defaultdict(set)
    latest = {}
    with open(index, encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if (
                not isinstance(row, dict)
                or not isinstance(row.get("thread_name"), str)
                or not isinstance(row.get("id"), str)
            ):
                raise TypeError("Invalid Codex session index")
            name = row["thread_name"]
            latest[row["id"]] = name
            owners[name].add(row["id"])
    return {
        name: threads[key].name
        for key, name in latest.items()
        if key in threads
        and len(owners[name]) == 1
        and len(name.strip()) >= 4
        and name.casefold() not in {"chatgpt", "codex", "new chat", "untitled"}
    }


def authorized_folders(paths, roots=None):
    folders = [Path(path).expanduser().resolve() for path in paths]
    if folders:
        base = [Path(root).expanduser().resolve() for root in (roots or [Path.cwd()])]
        if not all(path.is_dir() for path in base):
            raise ValueError("--project-root 必须是已存在的目录")
        if not all(
            any(folder == root or root in folder.parents for root in base)
            for folder in folders
        ):
            raise ValueError(
                "项目目录必须在授权根目录内：请用 --project-root 指定包含它的目录（默认仅当前目录）"
            )
    return folders


def collect_projects(
    paths,
    sessions,
    index,
    aliases,
    windows,
    active,
    start,
    end,
    allowed,
    safe,
    cache,
    spans,
    roots=None,
):
    folders = authorized_folders(paths, roots)
    names = {p.name for p in folders}
    if (
        not folders
        or len(names) != len(folders)
        or not all(p.is_dir() for p in folders)
    ):
        raise ValueError("Supply distinct, existing --project directories")
    if not isinstance(aliases, dict) or set(aliases) - names:
        raise ValueError("Project aliases must refer to listed directories")
    markers = {}
    for name in names:
        extra = aliases.get(name, [])
        if not isinstance(extra, list) or not all(
            isinstance(x, str) and x.strip() for x in extra
        ):
            raise ValueError("Expected a list of nonempty project aliases")
        if not allowed({"app": name}) or safe(name) != name:
            raise ValueError("Choose a non-sensitive project directory name")
        terms = [re.escape(x.strip()) for x in [name, *extra]]
        markers[name] = re.compile(
            r"(?<![a-z0-9])(?:" + "|".join(terms) + r")(?![a-z0-9])", re.IGNORECASE
        )
    if index and not sessions:
        raise ValueError("--session-index requires --codex-sessions")
    if sessions and "sessions" not in cache:
        cache["sessions"] = _sessions(sessions, folders, start)
    records, skipped = cache.get("sessions", ([], 0))
    threads = {
        ident: folder
        for folder, ident, left, right in records
        if right is None and start <= left < end
    }
    completed = defaultdict(list)
    for folder, _, left, right in records:
        if right and left < end and right > start:
            completed[folder].append((max(start, left), min(end, right)))
    counts = Counter(threads.values())
    titles = _thread_titles(index, threads) if index else {}
    totals = _foreground(windows, active, start, end, markers, titles)
    rows = []
    for folder in folders:
        commits = _commits(folder, start, end)
        verified = [
            (left, right)
            for left, right in completed[folder]
            if any(
                left.timestamp() <= stamp < right.timestamp()
                for stamp, _ in commits or []
            )
        ]
        spans.extend(verified)
        rows.append(
            {
                "project": folder.name,
                "foreground_seconds": round(totals[folder.name], 3),
                "commits": [sha for _, sha in commits] if commits is not None else None,
                "completed_spans": len(completed[folder]) if sessions else None,
                "corroborated_spans": len(verified)
                if sessions and commits is not None
                else None,
                "progress_lines": _progress(folder, start.date().isoformat()),
                "codex_sessions": counts.get(folder, 0) if sessions else None,
            }
        )
    return sorted(rows, key=lambda row: -row["foreground_seconds"]), skipped
