"""Active-only foreground segments, time blocks and corroborated task spans."""

import datetime as dt
from collections import Counter, defaultdict

from .intervals import clip_event, interval_seconds, merge_intervals, overlap


def activity_patterns(windows, active, start, end, safe):
    changes = defaultdict(Counter)
    for event in windows:
        left, right = clip_event(event, start, end)
        if left < right:
            app = safe(event["data"].get("app") or "Unknown")
            changes[left][app] += 1
            changes[right][app] -= 1
    live = Counter()
    pieces = []
    previous = start
    for stamp, change in sorted(changes.items()):
        if len(live) == 1:
            app = next(iter(live))
            for a, b in active:
                left, right = max(a, previous), min(b, stamp)
                if left < right:
                    if pieces and pieces[-1][1] == left and pieces[-1][2] == app:
                        pieces[-1] = (pieces[-1][0], right, app)
                    else:
                        pieces.append((left, right, app))
        live.update(change)
        live = +live
        previous = stamp

    runs = []
    for left, right, app in pieces:
        if runs and runs[-1][2] == app and (left - runs[-1][1]).total_seconds() <= 1:
            runs[-1] = (runs[-1][0], right, app)
        else:
            runs.append((left, right, app))
    returns = Counter()
    for before, middle, after in zip(runs, runs[1:], runs[2:]):
        if (
            before[2] == after[2] != middle[2]
            and (after[0] - before[1]).total_seconds() <= 30
        ):
            returns[(before[2], middle[2])] += 1
    blocks = []
    totals = Counter()
    last = {}
    segments = Counter()
    switches = 0
    prior = None
    for left, right, app in pieces:
        seconds = (right - left).total_seconds()
        totals[app] += seconds
        if app not in last or (left - last[app]).total_seconds() > 60:
            segments[app] += 1
        last[app] = right
        switched = prior and prior[1] != app and (left - prior[0]).total_seconds() <= 5
        switches += int(bool(switched))
        prior = (right, app)
        cursor = left
        while cursor < right:
            if (
                not blocks
                or (cursor - blocks[-1]["end"]).total_seconds() > 60
                or cursor >= blocks[-1]["limit"]
            ):
                blocks.append(
                    {
                        "start": cursor,
                        "limit": cursor + dt.timedelta(minutes=30),
                        "apps": Counter(),
                        "switches": 0,
                    }
                )
            block = blocks[-1]
            stop = min(right, block["limit"])
            block["end"] = stop
            block["apps"][app] += (stop - cursor).total_seconds()
            block["switches"] += int(bool(switched) and cursor == left)
            cursor = stop
    rows = []
    for block in blocks:
        apps = block["apps"]
        rows.append(
            {
                "start": block["start"].astimezone(start.tzinfo).isoformat(),
                "end": block["end"].astimezone(start.tzinfo).isoformat(),
                "active_seconds": round(sum(apps.values()), 3),
                "app_seconds": {
                    name: round(seconds, 3) for name, seconds in apps.most_common()
                },
                "top_apps": [name for name, _ in apps.most_common(3)],
                "switches": block["switches"],
            }
        )
    return {
        "blocks": rows,
        "switches": switches,
        "short_runs": sum((b - a).total_seconds() < 30 for a, b, _ in runs),
        "runs": len(runs),
        "quick_returns": sum(returns.values()),
        "return_pairs": [
            {"from": a, "via": b, "count": n} for (a, b), n in returns.most_common(5)
        ],
        "unresolved_seconds": round(
            max(0, interval_seconds(active) - sum(totals.values())), 3
        ),
        "apps": [
            {
                "app": app,
                "segments": segments[app],
                "seconds": round(seconds, 2),
                "mean_seconds": round(seconds / segments[app], 1),
            }
            for app, seconds in totals.most_common()
        ],
    }


def task_overlap(spans, active, away):
    # Union across projects. A task may be waiting for tools or approval.
    intervals = merge_intervals(spans)
    covered = merge_intervals(active + away)
    total = interval_seconds(intervals)
    observed = sum(overlap(a, b, covered) for a, b in intervals)
    simultaneous = sum(overlap(a, b, active) for a, b in intervals)
    return {
        "tasks": len(spans),
        "span_seconds": round(total, 1),
        "concurrent_seconds": round(simultaneous, 1),
        "away_seconds": round(observed - simultaneous, 1),
        "unknown_seconds": round(total - observed, 1),
    }


def long_gaps(active, away, start, end):
    """Keep confirmed inactivity separate from recording gaps."""
    changes = defaultdict(Counter)
    for kind, intervals in (("active", active), ("away", away)):
        for left, right in intervals:
            changes[left][kind] += 1
            changes[right][kind] -= 1
    gaps = []
    live = Counter()
    previous = start
    for right in sorted(set(changes) | {end}):
        left = previous
        previous = right
        state = "active" if live["active"] else "away" if live["away"] else "untracked"
        live.update(changes[right])
        if state == "active" or right <= left:
            continue
        if gaps and gaps[-1][2] == state and gaps[-1][1] == left:
            gaps[-1] = (gaps[-1][0], right, state)
        else:
            gaps.append((left, right, state))
    return [
        {
            "start": left.astimezone(start.tzinfo).isoformat(),
            "end": right.astimezone(start.tzinfo).isoformat(),
            "state": state,
        }
        for left, right, state in gaps
        if (right - left).total_seconds() >= 2400
    ]
