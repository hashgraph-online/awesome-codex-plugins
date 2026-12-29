"""Local title matching. Never return titles or enumerate project directories."""

import datetime as dt
import json
import re
from collections import Counter
from pathlib import Path

from .intervals import afk_intervals, clip_event, merge_intervals
from .projects import _foreground
from .source import ActivityWatchUnavailable, fetch_events


def configuration(args):
    from .review import _load

    path = Path.home() / ".config/computer-usage-summary/projects.json"
    default = _load(str(path), None) if path.is_file() else {}
    if args.config:
        default.update(_load(args.config, None))
    return default


def patterns(terms, safe):
    if not isinstance(terms, dict):
        raise TypeError("project_terms must be a map of labels to keyword arrays")
    result = {}
    for label, words in terms.items():
        if (
            not label
            or label[0] in "=+-@"
            or safe(label) != label
            or not isinstance(words, list)
            or not words
            or not all(isinstance(word, str) and word.strip() for word in words)
        ):
            raise ValueError("Invalid project label or keyword list")
        parts = []
        for word in words:
            term = word.strip()
            parts.append(
                (r"(?<![a-z0-9])" if term[0].isascii() and term[0].isalnum() else "")
                + re.escape(term)
                + (r"(?![a-z0-9])" if term[-1].isascii() and term[-1].isalnum() else "")
            )
        result[label] = re.compile("|".join(parts), re.IGNORECASE)
    return result


def attribute(terms, windows, active, start, end, blocks, safe, orca_spans=None):
    markers = patterns(terms, safe)
    tagged = []
    orca_tagged = []
    if orca_spans is None:
        totals = _foreground(windows, active, start, end, markers, {}, tagged)
    else:
        from .orca import APP as ORCA_APP, BUCKET as ORCA_BUCKET

        other = [
            window
            for window in windows
            if ((window.get("data") or {}).get("app") or "").casefold() != ORCA_APP
        ]
        totals = _foreground(other, active, start, end, markers, {}, tagged)
        for left, right, label in orca_spans:
            seconds = (right - left).total_seconds()
            if seconds <= 0:
                continue
            orca_tagged.append((left, right, label))
            if label != ORCA_BUCKET:
                totals[label] += seconds
    for block in blocks:
        left, right = (dt.datetime.fromisoformat(block[k]) for k in ("start", "end"))
        counts = Counter()
        orca_counts = Counter()
        for a, b, label in tagged:
            if a < right and b > left:
                counts[label] += (min(right, b) - max(left, a)).total_seconds()
        for a, b, label in orca_tagged:
            if a < right and b > left:
                seconds = (min(right, b) - max(left, a)).total_seconds()
                counts[label] += seconds
                orca_counts[label] += seconds
        block["projects"] = [k for k, _ in counts.most_common(2)]
        block["title_seconds"] = {k: round(v, 3) for k, v in counts.most_common(2)}
        if orca_counts:
            block["orca_seconds"] = {k: round(v, 3) for k, v in orca_counts.most_common()}
    return [
        {
            "project": label,
            "foreground_seconds": round(seconds, 3),
            "active_minutes": round(seconds / 60, 1),
            "commits": None,
            "progress_lines": None,
            "codex_sessions": None,
            "source": "title",
        }
        for label, seconds in totals.most_common()
        if seconds > 0
    ]


def match_topic(topic, terms, safe):
    """Return the single project a browser topic names, or '' when ambiguous/unknown."""
    if not topic or not terms:
        return ""
    folded = topic.casefold()
    scores = {}
    for label, pattern in patterns(terms, safe).items():
        match = pattern.search(topic)
        if match:
            scores[label] = max(scores.get(label, 0), match.end() - match.start())
        name = label.casefold()
        if len(name) >= 2 and name != folded and (name in folded or folded in name):
            span = min(len(name), len(folded))
            scores[label] = max(scores.get(label, 0), span)
        elif name == folded:
            scores[label] = max(scores.get(label, 0), len(name))
    if not scores:
        return ""
    ranked = sorted(scores.items(), key=lambda item: -item[1])
    if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
        return ""
    return ranked[0][0]


def attribute_topics(terms, blocks, safe):
    """Attribute browsing blocks by their shortened topic; non-browsing blocks untouched."""
    from .matter import is_fragment

    totals = Counter()
    for block in blocks:
        if block.get("category") != "browsing":
            continue
        topic = block.get("topic") or ""
        seconds = block.get("topic_seconds") or 0
        if is_fragment(topic):
            topic, seconds = "", 0
        label = match_topic(topic, terms, safe) if topic else ""
        if label:
            block["projects"] = [label]
            block["title_seconds"] = {label: round(seconds, 3)}
            if seconds > 0:
                totals[label] += seconds
        else:
            block["projects"] = []
            block["title_seconds"] = {}
    return [
        {
            "project": label,
            "foreground_seconds": round(seconds, 3),
            "active_minutes": round(seconds / 60, 1),
            "commits": None,
            "progress_lines": None,
            "codex_sessions": None,
            "source": "title",
        }
        for label, seconds in totals.most_common()
        if seconds > 0
    ]


def attribution(rows):
    return "项目归因（标题匹配分钟）：" + "、".join(
        f"{r['project']} {r['foreground_seconds'] / 60:.1f}"
        for r in rows
        if r["foreground_seconds"] > 0
    )


def history(args, start, end, zone):
    from .review import _policy

    if (
        args.project
        or args.codex_sessions
        or args.session_index
        or args.screen_time
        or args.evidence
    ):
        raise ValueError("Keyword history uses ActivityWatch only")
    config = args.review_config.copy()
    config.pop("project_terms", None)
    config.pop("project_aliases", None)
    config.pop("matter_summary", None)
    config.pop("browser_topics", None)
    config.pop("orca_tasks", None)
    config.pop("codex_tasks", None)
    allowed = _policy(config)
    query = args.keyword.strip().casefold()
    if not query:
        raise ValueError("关键词不能为空：请告诉我要查的具体词（如「小红书」）")
    if not (args.start or args.period or args.date):
        start = dt.datetime(1970, 1, 1, tzinfo=start.tzinfo)
    warnings = []
    try:
        windows, afk = fetch_events(
            start, end, warnings=warnings, old_hosts=args.old_host
        )
    except ActivityWatchUnavailable:
        raise ValueError("ActivityWatch unavailable") from None
    active, away = afk_intervals(afk, start, end)
    covered = bool(windows and (active or away))
    matches = merge_intervals(
        clip_event(w, start, end)
        for w in windows
        if allowed(w["data"]) and query in (w["data"].get("title") or "").casefold()
    )
    days = Counter()
    first = None
    i = 0
    for left, right in matches:
        while i < len(active) and active[i][1] <= left:
            i += 1
        j = i
        while j < len(active) and active[j][0] < right:
            a = max(left, active[j][0]).astimezone(start.tzinfo)
            b = min(right, active[j][1]).astimezone(start.tzinfo)
            if a < b and first is None:
                first = a.isoformat()
            while a < b:
                stop = min(
                    b,
                    dt.datetime.combine(
                        a.date() + dt.timedelta(days=1), dt.time.min, start.tzinfo
                    ),
                )
                days[a.date().isoformat()] += stop.timestamp() - a.timestamp()
                a = stop
            j += 1

    def local(stamp):
        return stamp.astimezone(start.tzinfo).isoformat()

    earliest = min((clip_event(w, start, end)[0] for w in windows), default=None)
    data = {
        "timezone": zone,
        "earliest_window": local(earliest) if earliest else None,
        "cutoff": end.isoformat(),
        "first_seen": local(matches[0][0]) if matches else None,
        "first_active": first,
        "first_5min_day": next((d for d, s in days.items() if s >= 300), None),
        "active_seconds": round(sum(days.values()), 1) if covered else None,
        "matched_days": len(days) if covered else None,
        "warnings": warnings,
    }
    if args.format == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    def short(stamp):
        return stamp[:16].replace("T", " ") if stamp else "未匹配"

    return (
        "\n".join(
            [
                f"窗口记录范围 {short(data['earliest_window'])} 至 {short(end.isoformat())}",
                f"首次出现 {short(data['first_seen'])}，首次活跃 {short(first)}",
                f"首次单日累计达到 5 分钟 {data['first_5min_day'] or '未达到'}，共 {len(days)} 天，{sum(days.values()) / 60:.1f} 分钟。"
                if covered
                else "记录覆盖不足，无法估计匹配时长。",
                "标题可能只是浏览，无法据此确定正式开工日期。",
                *warnings,
            ]
        )
        + "\n"
    )
