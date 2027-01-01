"""Single-day local review. Never serialize the underlying window records."""

import csv
import datetime as dt
import json
import re
import sys
from collections import defaultdict

from . import codex, orca
from .analytics import activity_patterns, long_gaps, task_overlap
from .classify import classify_activity
from .intervals import afk_intervals, overlap, parse_time
from .keywords import attribute, attribute_topics
from .ledger import TYPES, markdown, rows_for
from .ledger import groups as ledger_groups
from .models import SENSITIVE, format_duration
from .reports import summarize_period
from .source import ActivityWatchUnavailable, fetch_events


def _load(path, key):
    if not path:
        return {} if key is None else []
    if key is None and path == "-":
        data = json.load(sys.stdin)
        if isinstance(data, dict):
            return data
        raise ValueError("Expected a config object")
    with open(path, encoding="utf-8-sig", newline="") as file:
        if key and path.lower().endswith(".csv"):
            data = list(csv.DictReader(file))
        else:
            data = json.load(file)
    if key is None and isinstance(data, dict):
        return data
    if key and isinstance(data, dict):
        data = data.get(key)
    if key and isinstance(data, list) and all(isinstance(row, dict) for row in data):
        return data
    raise ValueError("Invalid review input structure")


def _text(value):
    if not isinstance(value, str):
        raise TypeError("Expected a text field")
    return " ".join(value.split())


PRIVATE = re.compile(
    r"[<>\[\]]|@|://|www\.|\b[\w-]+\.[a-z]{2,}\b|[?&]\w+=|bearer|api[ _-]?key|token|"
    r"password|passcode|secret|sk-|ghp_|github_pat_|[\w-]{32,}|密码|验证码|登录|sign in|login",
    re.IGNORECASE,
)


def _safe(value):
    text = _text(value)
    return "[已隐藏]" if PRIVATE.search(text) or SENSITIVE.search(text) else text[:120]


def _policy(config):
    extra = sorted(set(config) - {"deny_apps", "deny_domains"})
    if extra:
        raise ValueError(
            "配置里有未知字段："
            + "、".join(extra)
            + "（支持 timezone / project_terms / project_aliases / matter_summary / browser_topics / orca_tasks / codex_tasks / deny_apps / deny_domains；可先跑 --doctor 自检）"
        )
    apps, domains = [config.get(key, []) for key in ("deny_apps", "deny_domains")]
    if not all(isinstance(group, list) for group in (apps, domains)):
        raise ValueError("Deny lists must be arrays")
    apps = {_text(app).casefold() for app in apps}
    domains = {_text(domain).casefold() for domain in domains}

    def allowed(row):
        app = _text(row.get("app", "Unknown")).casefold()
        context = " ".join(
            _text(row.get(k) or "") for k in ("app", "title", "url")
        ).casefold()
        return app not in apps and not any(domain in context for domain in domains)

    return allowed


def _screen(rows, day, allowed):
    totals = {}
    for row in rows:
        if row.get("date"):
            try:
                date = dt.date.fromisoformat(_text(row["date"]))
            except ValueError:
                raise ValueError("Invalid Screen Time date") from None
            if date != day:
                continue
        if not allowed(row):
            continue
        app = _text(row.get("app", ""))
        duration = row.get("duration_seconds")
        if not app or not str(duration).isdecimal() or int(duration) > 86400:
            raise ValueError("Expected app and whole duration_seconds within one day")
        key = app.casefold()
        if key in totals:
            raise ValueError("Provide one Screen Time total per app and day")
        totals[key] = (app, int(duration))
    return totals


def _points(rows, start, allowed, timeline, active):
    points = []
    for row in rows:
        if not allowed(row):
            continue
        try:
            stamp = parse_time(_text(row.get("timestamp", "")))
        except ValueError:
            raise ValueError("Invalid evidence timestamp") from None
        if stamp.tzinfo is None:
            raise ValueError("Evidence timestamps need a UTC offset")
        local = stamp.astimezone(start.tzinfo)
        if local.date() != start.date():
            continue
        app = _safe(row.get("app", ""))
        matched = (
            bool(app and app != "[已隐藏]")
            and any(left <= stamp < right for left, right in active)
            and any(
                app.casefold() == item["app"].casefold()
                and parse_time(item["start"]) <= stamp < parse_time(item["end"])
                for item in timeline
            )
        )
        points.append(
            {
                "timestamp": local.isoformat(),
                "app": app,
                "matched": matched,
                "source": _safe(row.get("source", "evidence")),
                "title": _safe(row.get("title", "")),
            }
        )
    return sorted(points, key=lambda p: parse_time(p["timestamp"]))


def build_review(args, start, end, zone, cache=None):
    multiple = cache is not None
    if cache is None:
        cache = {}
    config = args.review_config.copy()
    terms = config.pop("project_terms", {})
    aliases = config.pop("project_aliases", {})
    matter_on = config.pop("matter_summary", False)
    if not isinstance(matter_on, bool):
        raise ValueError("matter_summary must be true or false")
    from .matter import annotate, parse_topics

    topics = parse_topics(config.pop("browser_topics", []))
    orca_setting = orca.parse_config(config.pop("orca_tasks", None))
    codex_setting = codex.parse_config(config.pop("codex_tasks", None))
    allowed = _policy(config)
    screen = _screen(_load(args.screen_time, "apps"), start.date(), allowed)
    evidence = _load(args.evidence, "events")
    warnings = []
    try:
        windows, afk = fetch_events(
            start, end, warnings=warnings, old_hosts=args.old_host
        )
    except ActivityWatchUnavailable:
        warnings.append("未取得本机监测数据，请检查服务和设备名称")
        windows, afk = [], []
    visible = [w for w in windows if allowed(w.get("data", {}))]
    summary = summarize_period(visible, afk, start, end, start.tzinfo, zone)
    timeline = []
    observed = defaultdict(float)
    for item in summary["timeline"]:
        observed[item["app"].casefold()] += item["active_seconds"]
        timeline.append(
            {
                key: item[key]
                for key in (
                    "start",
                    "end",
                    "category",
                    "confidence",
                    "active_seconds",
                    "source",
                )
            }
        )
        timeline[-1]["app"] = _safe(item["app"])
    active, away = afk_intervals(afk, start, end)
    patterns = activity_patterns(visible, active, start, end, _safe)
    patterns["long_gaps"] = long_gaps(active, away, start, end)
    for block in patterns["blocks"]:
        block["category"] = classify_activity(block["top_apps"][0], "")["category"]
    spans = []
    points = _points(evidence, start, allowed, timeline, active)
    covered = bool(summary["coverage_seconds"])
    projects, skipped = [], 0
    if args.project or args.codex_sessions or args.session_index or aliases:
        from .projects import collect_projects

        projects, skipped = collect_projects(
            args.project,
            args.codex_sessions,
            args.session_index,
            aliases,
            visible,
            active,
            start,
            end,
            allowed,
            _safe,
            cache,
            spans,
            getattr(args, "project_root", None),
        )
    orca_result = None
    if terms and orca_setting and orca_setting["enabled"]:
        orca_foreground = orca.foreground_spans(visible, active, start, end)
        if orca_foreground:
            try:
                orca_tasks = orca.load_tasks(
                    orca_setting["db"], start, end, terms, _safe
                )
            except orca.OrcaUnavailable as error:
                warnings.append(f"Orca 任务库不可用（{error}），已回退旧归因")
            else:
                orca_result = orca.attribute(orca_foreground, orca_tasks)
    orca_spans = orca_result["spans"] if orca_result else None
    if orca_result:
        orca.annotate_covered(patterns["blocks"], orca_result.get("covered_spans"))
    orca_task_log = None
    if orca_setting and orca_setting["enabled"] and orca_setting.get("show_tasks"):
        try:
            orca_task_log = orca.day_tasks(orca_setting["db"], start, end, _safe)
        except orca.OrcaUnavailable as error:
            if not any(str(error) in warning for warning in warnings):
                warnings.append(f"Orca 任务库不可用（{error}），未列出 Orca 任务")
    codex_threads = None
    if codex_setting and codex_setting["enabled"]:
        if not codex_setting.get("history"):
            warnings.append("Codex 缺少 thread_history 数据库，未统计 Codex 协作")
        try:
            codex_threads = codex.thread_log(
                codex_setting["db"],
                codex_setting["history"],
                start,
                end,
                terms,
                _safe,
                show_titles=bool(codex_setting.get("show_tasks")),
            )
        except codex.CodexUnavailable as error:
            codex_threads = None
            if not any(str(error) in warning for warning in warnings):
                warnings.append(f"Codex 会话库不可用（{error}），未统计 Codex 协作")
        if codex_threads and not (codex_threads.get("summary") or {}).get("threads"):
            excluded = (codex_threads.get("summary") or {}).get("excluded") or {}
            if not (excluded.get("orca") or excluded.get("guardian")):
                codex_threads = None
        if codex_threads:
            codex_spans = codex_threads.pop("spans")
            codex_threads["summary"]["active_overlap_seconds"] = round(
                sum(overlap(left, right, active) for left, right in codex_spans), 3
            )
            codex_threads["summary"]["away_seconds"] = round(
                sum(overlap(left, right, away) for left, right in codex_spans), 3
            )
    orca_workers = None
    if orca_setting and orca_setting["enabled"]:
        try:
            orca_workers = orca.worker_log(
                orca_setting["db"],
                start,
                end,
                terms,
                _safe,
                show_titles=bool(orca_setting.get("show_tasks")),
            )
        except orca.OrcaUnavailable as error:
            orca_workers = None
            if not any(str(error) in warning for warning in warnings):
                warnings.append(f"Orca 任务库不可用（{error}），未统计 AI 协作")
        if orca_workers and not (orca_workers.get("summary") or {}).get("tasks"):
            orca_workers = None
        if orca_workers:
            worker_spans = orca_workers.pop("spans")
            orca_workers["summary"]["active_overlap_seconds"] = round(
                sum(overlap(left, right, active) for left, right in worker_spans), 3
            )
            orca_workers["summary"]["away_seconds"] = round(
                sum(overlap(left, right, away) for left, right in worker_spans), 3
            )
    title_projects = (
        attribute(
            terms, visible, active, start, end, patterns["blocks"], _safe, orca_spans
        )
        if terms
        else []
    )
    non_browsing = [
        window
        for window in visible
        if classify_activity((window.get("data") or {}).get("app") or "Unknown", "")[
            "category"
        ]
        != "browsing"
    ]
    if terms and len(non_browsing) != len(visible):
        title_projects = attribute(
            terms, non_browsing, active, start, end, [], _safe, orca_spans
        )
    if patterns["blocks"] and (matter_on or topics or terms):
        annotate(
            patterns["blocks"],
            visible,
            active,
            start,
            end,
            _safe,
            topics=topics,
            with_matter=matter_on,
        )
    if terms:
        topic_rows = attribute_topics(terms, patterns["blocks"], _safe)
        if topic_rows:
            merged = {
                row["project"]: row["foreground_seconds"] for row in title_projects
            }
            for row in topic_rows:
                merged[row["project"]] = round(
                    merged.get(row["project"], 0) + row["foreground_seconds"], 3
                )
            title_projects = [
                {
                    "project": label,
                    "foreground_seconds": round(seconds, 3),
                    "active_minutes": round(seconds / 60, 1),
                    "commits": None,
                    "progress_lines": None,
                    "codex_sessions": None,
                    "source": "title",
                }
                for label, seconds in sorted(
                    merged.items(), key=lambda item: (-item[1], item[0])
                )
                if seconds > 0
            ]
    if not (matter_on or topics):
        for block in patterns["blocks"]:
            block.pop("topic", None)
            block.pop("topic_seconds", None)

    if not args.project:
        projects = title_projects
    has_records = any(
        row["commits"]
        or row["codex_sessions"]
        or any((row["progress_lines"] or {}).values())
        for row in projects
    )
    if not multiple and not covered and not screen and not points and not has_records:
        raise ValueError(
            "没有可用的活动记录：先运行自检（--doctor）看看缺什么，或按 references/setup.md 安装 ActivityWatch。 "
            + " ".join(warnings)
        )
    differences = [
        {
            "app": _safe(app),
            "seconds": total,
            "excess_seconds": max(0, total - observed[key]),
        }
        for key, (app, total) in screen.items()
    ]
    categories = summary["category_totals"]
    focus = summary["main_focus"] if categories else None
    advice = {
        "ai_assistant": "为每轮 AI 任务写下验收条件，结束时核对文件或测试结果。",
        "browsing": "浏览前列出要回答的问题，结束时保存结论。",
        "other": "给常用项目配置可识别的窗口标题，减少未归属时间。",
    }
    suggestions = [
        advice.get(focus, "为主要任务预留一段免打扰时间，结束时记录产出。")
        if focus
        else "先为明天最重要的任务安排一段专注时间。",
        "核对屏幕时间差额是否来自其他设备或应用别名。"
        if any(d["excess_seconds"] for d in differences)
        else "检查未记录时段的采集状态。"
        if summary["untracked_seconds"]
        else "对照任务清单检查时间分配。",
        "从最近一项成果确定下一步，写下验收条件。"
        if points or has_records
        else "留一条带时间的成果摘要，方便明天核对。",
    ]
    if patterns["blocks"]:
        top_matter = None
        try:
            merged = ledger_groups(
                {
                    "date": start.date().isoformat(),
                    "cutoff": end.isoformat(),
                    "patterns": patterns,
                }
            )
            kept = [
                g for g in merged if (g["end"] - g["start"]).total_seconds() >= 300
            ]
            if kept:
                best = max(kept, key=lambda g: (g["seconds"], -g["start"].timestamp()))
                browsing = best["types"].most_common(1)[0][0] == "网页浏览"
                top_matter = (
                    best.get("topic")
                    if browsing
                    else best.get("matter")
                )
        except (ValueError, KeyError, TypeError):
            top_matter = None
        if top_matter:
            suggestions[0] = (
                f"继续推进「{top_matter}」：先写一条验收条件，结束时核对文件、测试或发布结果。"
            )
        peak = max(patterns["blocks"], key=lambda block: block["switches"])
        if peak["switches"] >= 10:
            suggestions[1] = (
                f"复查 {peak['start'][11:16]}–{peak['end'][11:16]} 的 {peak['switches']} 次切换，尝试把同类操作集中处理。"
            )
    ai = (
        task_overlap(spans, active, away)
        if args.codex_sessions and args.project
        else None
    )
    result = {
        "patterns": patterns,
        "health_warnings": warnings,
        "ai_overlap": ai,
        "cutoff": end.isoformat(),
        "date": start.date().isoformat(),
        "timezone": zone,
        "utc_offset": start.strftime("%z"),
        "available": covered,
        "active_seconds": summary["active_seconds"] if covered else None,
        "afk_seconds": summary["afk_seconds"] if covered else None,
        "coverage_seconds": summary["coverage_seconds"],
        "untracked_seconds": summary["untracked_seconds"],
        "timeline": timeline,
        "category_totals": categories,
        "focus": focus,
        "evidence": points,
        "screen_time": differences,
        "projects": projects,
        "title_projects": title_projects,
        "orca_attribution": orca_result["summary"] if orca_result else None,
        "orca_tasks": orca_task_log,
        "orca_workers": orca_workers,
        "codex_threads": codex_threads,
        "skipped_session_files": skipped,
        "unassigned_seconds": max(
            0,
            round(
                summary["active_seconds"]
                - sum(row["foreground_seconds"] for row in projects),
                1,
            ),
        )
        if covered and projects
        else None,
        "suggestions": suggestions,
    }
    if covered:
        try:
            result["ledger"] = rows_for(result)
        except (ValueError, KeyError, TypeError):
            pass
    return result


def render_review(data, fmt):
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    duration = format_duration
    weekdays = "一二三四五六日"
    weekday = weekdays[dt.date.fromisoformat(data["date"]).weekday()]
    lines = [
        f"# 每日复盘 · {data['date']} 周{weekday} ({data['timezone']} UTC{data['utc_offset']})"
    ]
    if data["available"]:
        lines.append(
            f"ActivityWatch 覆盖 {duration(data['coverage_seconds'])}，"
            f"活跃 {duration(data['active_seconds'])}，离开 {duration(data['afk_seconds'])}，"
            f"未记录 {duration(data['untracked_seconds'])}。"
        )
    else:
        lines.append(
            "无 ActivityWatch 覆盖，无法确认活跃时长。请检查本机服务和监测器。"
        )
    if data["cutoff"][:10] == data["date"]:
        lines.append("当日截止 " + data["cutoff"][11:19])
    lines.extend("采集提示 · " + warning for warning in data["health_warnings"])
    patterns = data["patterns"]
    if data["available"]:
        lines += [
            "",
            "## 应用切换",
            f"观察到 {patterns['switches']} 次切换，{patterns['short_runs']} 个前台片段短于 30 秒。切换不等于低效。",
        ]
    if patterns["return_pairs"]:
        pair = patterns["return_pairs"][0]
        lines.append(
            f"30 秒内切到另一个应用又返回共 {patterns['quick_returns']} 次，其中 {pair['from']} → {pair['via']} → {pair['from']} 有 {pair['count']} 次。短暂弹窗也可能触发。"
        )
    for app in patterns["apps"][:8]:
        lines.append(
            f"- {app['app']} · {app['segments']} 段 · 平均 {app['mean_seconds']} 秒"
        )
    if patterns["long_gaps"]:
        lines.append("## 40 分钟以上的离开或缺口")
        for gap in patterns["long_gaps"]:
            label = "已记录离开" if gap["state"] == "away" else "未记录，原因待确认"
            lines.append(f"- {gap['start'][11:19]}–{gap['end'][11:19]} · {label}")
    ai = data["ai_overlap"]
    tasks = data.get("orca_tasks")
    workers = data.get("orca_workers")
    if tasks:
        counts = {}
        for task in tasks:
            counts[task["status"]] = counts.get(task["status"], 0) + 1
        order = ["completed", "failed", "dispatched"]
        parts = [f"{name} {counts.pop(name)}" for name in order if name in counts]
        parts += [f"{name} {count}" for name, count in sorted(counts.items())]
        lines += ["", f"## Orca 任务（{len(tasks)} 条" + ("：" + " · ".join(parts) if parts else "") + "）"]
        who_by_key = {}
        if workers:
            for item in workers.get("tasks") or []:
                if item.get("title"):
                    who_by_key[(item["start"], item["end"], item["title"])] = item
        for task in tasks:
            begin = task["start"][11:16]
            span = begin + "–" + (task["end"][11:16] if task.get("end") else "进行中")
            mark = " ✗" if task["status"] == "failed" else (" ▶" if task["status"] == "dispatched" else "")
            who = who_by_key.get((task["start"], task.get("end"), task["title"]))
            label = ""
            if who:
                label = who["agent"] + (" / " + who["project"] if who.get("project") else "")
            lines.append(
                f"- {span} | {task['status']}{mark} | " + (f"{label} | " if label else "") + task["title"]
            )
    if workers:
        summary = workers["summary"]
        lines += ["", "## AI 协作（Orca）"]
        head = f"派活 {summary['tasks']} 次：成功 {summary['completed']} · 失败 {summary['failed']}"
        if summary.get("open"):
            head += f" · 进行中 {summary['open']}"
        head += (
            f"；任务墙钟 {duration(summary['wall_seconds'])}，"
            f"覆盖 {duration(summary['coverage_seconds'])}，峰值并行 {summary['peak_parallel']}。"
        )
        lines.append(head)
        agents = summary.get("agents") or {}
        if agents:
            lines.append(
                "- 执行者："
                + " · ".join(
                    f"{name} {bucket['tasks']} 次 {duration(bucket['wall_seconds'])}"
                    + (f"（失败 {bucket['failed']}）" if bucket.get("failed") else "")
                    for name, bucket in agents.items()
                )
            )
        projects = summary.get("projects") or {}
        if projects:
            parts = []
            for label, bucket in list(projects.items())[:8]:
                who = "、".join(
                    f"{name} {count}"
                    for name, count in sorted(
                        bucket.get("agents", {}).items(), key=lambda item: -item[1]
                    )
                )
                parts.append(
                    f"{label} {bucket['tasks']} 次 {duration(bucket['wall_seconds'])}"
                    + (f"（{who}）" if who else "")
                )
            lines.append("- 项目：" + " · ".join(parts))
        if data.get("active_seconds") is not None:
            lines.append(
                f"- 你：AW 前台活跃 {duration(data['active_seconds'])}；"
                f"与 AI 任务重叠 {duration(summary.get('active_overlap_seconds', 0))}；"
                f"AI 独立运行（你离开/不在）{duration(summary.get('away_seconds', 0))}"
            )
    codex_data = data.get("codex_threads")
    if codex_data:
        summary = codex_data["summary"]
        lines += ["", "## AI 协作（Codex）"]
        if not summary["threads"]:
            excluded = summary.get("excluded") or {}
            bits = []
            if excluded.get("orca"):
                note = "已计入 Orca 协作" if workers else "今天没有 Orca 协作统计"
                bits.append(f"Orca 相关 {excluded['orca']} 段（{note}）")
            if excluded.get("guardian"):
                bits.append(f"Guardian 复核 {excluded['guardian']} 段")
            if excluded.get("subagent"):
                bits.append(f"子代理会话 {excluded['subagent']} 段")
            bits = [
                piece.replace("（已计入 Orca 协作）", "（已计入 Orca 协作）" if workers else "（未计入统计）")
                for piece in bits
            ]
            lines.append("当天没有独立的 Codex 会话；已排除：" + "、".join(bits) + "。")
            summary = None
        if summary is None:
            pass
        else:
            head = (
                f"会话 {summary['threads']} 段 / {summary['turns']} 轮："
                f"轮次耗时合计 {duration(summary['wall_seconds'])}，"
                f"覆盖 {duration(summary['coverage_seconds'])}，峰值并行 {summary['peak_parallel']}"
            )
            if summary.get("failed_turns"):
                head += f"；失败轮次 {summary['failed_turns']}"
            if summary.get("interrupted_turns"):
                head += f"；中断轮次 {summary['interrupted_turns']}"
            if summary.get("open"):
                head += f"；进行中会话 {summary['open']} 段"
            lines.append(head + "。")
            projects = summary.get("projects") or {}
            if projects:
                parts = [
                    f"{label} {bucket['threads']} 段 / {bucket['turns']} 轮 {duration(bucket['wall_seconds'])}"
                    for label, bucket in list(projects.items())[:8]
                ]
                lines.append("- 项目：" + " · ".join(parts))
            excluded = summary.get("excluded") or {}
            bits = []
            if excluded.get("orca"):
                note = "已计入 Orca 协作" if workers else "今天没有 Orca 协作统计"
                bits.append(f"Orca 相关会话 {excluded['orca']} 段（{note}）")
            if excluded.get("guardian"):
                bits.append(f"Guardian 复核 {excluded['guardian']} 段")
            if excluded.get("subagent"):
                bits.append(f"子代理会话 {excluded['subagent']} 段")
            if bits:
                lines.append("- 未计入：" + "、".join(bits))
            if data.get("active_seconds") is not None:
                lines.append(
                    f"- 你：与 Codex 会话重叠 {duration(summary.get('active_overlap_seconds', 0))}；"
                    f"Codex 独立运行（你离开/不在）{duration(summary.get('away_seconds', 0))}"
                )
            for item in codex_data.get("items") or []:
                if not item.get("title"):
                    continue
                finish = item["end"][11:16]
                if finish == "00:00":
                    finish = "24:00"
                lines.append(
                    f"- {item['start'][11:16]}–{finish} | {item['turns']} 轮 | "
                    f"{item['status']} | {item['project'] or '未映射'} | {item['title']}"
                )
    if ai:
        lines += ["", "## AI 任务与设备状态"]
        if ai["tasks"]:
            lines.append(
                f"{ai['tasks']} 个有同项目提交佐证的任务窗口去重后 {duration(ai['span_seconds'])}，其中电脑活跃 {duration(ai['concurrent_seconds'])}，离开 {duration(ai['away_seconds'])}，无覆盖 {duration(ai['unknown_seconds'])}。窗口可能含等待，不计为新增工时。"
            )
        else:
            lines.append("缺少完成任务和同期同项目提交的双重证据，无法估计后台活动。")
    if data["available"]:
        lines += ["", "## 时间账单与复盘", ""]
        lines.append(markdown(rows_for(data)))
    if data["screen_time"]:
        lines += [
            "",
            "## 屏幕使用时间（粗略）",
            "高于可见同名应用的差额可能重叠，不计入活跃时间。",
        ]
        for row in data["screen_time"]:
            lines.append(
                f"- {row['app']} · {duration(row['seconds'])} · 差额 {duration(row['excess_seconds'])}"
            )
    if data["projects"] and data["projects"][0].get("source") != "title":
        lines += [
            "",
            "## 项目核对",
            "仅唯一标题匹配计时。会话、仓库提交及进度标题均不代表本人完成或交付。",
        ]
        for row in data["projects"]:
            refs = row["progress_lines"]
            progress = "、".join(
                f"{name}#{i}" for name, numbers in (refs or {}).items() for i in numbers
            )
            commits = row["commits"]
            count = row["codex_sessions"]
            timing = (
                duration(row["foreground_seconds"]) if data["available"] else "未知"
            )
            lines.append(
                f"- {row['project']} · 匹配 {timing} · 会话 {count if count is not None else '未查'}"
                f" · 提交 {', '.join(commits or []) or ('无匹配' if commits is not None else '未获取')}"
                f" · 进度 {progress or ('无匹配' if refs else '未获取')}"
            )
        if data["unassigned_seconds"] is not None:
            lines.append("未归属活跃时间 " + duration(data["unassigned_seconds"]))
        if data["skipped_session_files"]:
            lines.append(
                f"有 {data['skipped_session_files']} 个会话文件无法解析，计数可能不完整。"
            )
    lines += ["", "## 补充成果记录（不计时）"]
    for point in data["evidence"]:
        link = "同应用前台区间内" if point["matched"] else "独立记录"
        lines.append(
            f"- {point['timestamp'][11:19]} · {point['source']} · {point['app']} · {point['title']} · {link}"
        )
    if not data["evidence"]:
        lines.append("未导入当天成果摘要。")
    lines += ["", "## 专注观察"]
    if data["focus"]:
        lines.append(
            f"可见前台时长最多的分类为 {TYPES.get(data['focus'], data['focus'])}。分类可能重叠，时长不能证明专注程度。"
        )
        lines.extend(
            f"- {TYPES.get(key, key)} · {duration(value)}"
            for key, value in sorted(
                data["category_totals"].items(), key=lambda item: -item[1]
            )
        )
    else:
        lines.append("缺少前台记录，无法判断。")
    lines += ["", "## 明日建议"] + [
        f"{i}. {s}" for i, s in enumerate(data["suggestions"], 1)
    ]
    return "\n".join(lines) + "\n"
