"""Calendar reviews with explicit missing days and scoped project history."""

import datetime as dt
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

from .keywords import attribution
from .ledger import TYPES, markdown, rows_for
from .models import format_duration
from .review import build_review


def calendar_range(period, today):
    if period.endswith("week"):
        first = today - dt.timedelta(days=today.weekday())
        if period == "last-week":
            return first - dt.timedelta(days=7), first - dt.timedelta(days=1)
    else:
        first = today.replace(day=1)
        if period == "last-month":
            last = first - dt.timedelta(days=1)
            return last.replace(day=1), last
    return first, today


def first_commit(path, zone):
    if not (Path(path).expanduser() / ".git").exists():
        return None
    try:
        result = subprocess.check_output(
            [
                "git",
                "--no-pager",
                "-C",
                str(Path(path).expanduser()),
                "log",
                "--no-show-signature",
                "--format=%ct",
                "--max-parents=0",
                "HEAD",
            ],
            text=True,
            env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1", "GIT_TERMINAL_PROMPT": "0"},
            stderr=subprocess.DEVNULL,
            timeout=12,
        )
        return (
            dt.datetime.fromtimestamp(min(map(int, result.split())), zone)
            .date()
            .isoformat()
        )
    except (OSError, ValueError, OverflowError, subprocess.SubprocessError):
        return None


def period_report(args, start, end, zone):
    if args.screen_time or args.evidence:
        raise ValueError("Use a single day for imported daily files")
    if args.history and not args.project:
        raise ValueError("--history requires --project")
    if args.project:
        from .projects import authorized_folders

        authorized_folders(args.project, getattr(args, "project_root", None))
    days = []
    cache = {}
    totals = Counter()
    keyword_totals = Counter()
    projects = {}
    current = start
    while current < end:
        stop = min(
            dt.datetime.combine(
                current.date() + dt.timedelta(days=1), dt.time.min, current.tzinfo
            ),
            end,
        )
        report = build_review(args, current, stop, zone, cache)
        for app in report["patterns"]["apps"]:
            totals[app["app"]] += app["seconds"]
        for row in report["projects"]:
            name = row["project"]
            project = projects.setdefault(
                name,
                {
                    "project": name,
                    "seconds": 0,
                    "first_match": None,
                    "first_evidence": None,
                    "matched_days": 0,
                },
            )
            if row["foreground_seconds"]:
                project["seconds"] += row["foreground_seconds"]
                project["matched_days"] += 1
                project["first_match"] = project["first_match"] or report["date"]
            if row["commits"] or any((row["progress_lines"] or {}).values()):
                project["first_evidence"] = project["first_evidence"] or report["date"]
        day = {
            key: report[key]
            for key in (
                "date",
                "active_seconds",
                "afk_seconds",
                "untracked_seconds",
                "focus",
                "health_warnings",
                "ai_overlap",
                "orca_attribution",
                "orca_tasks",
                "orca_workers",
                "codex_threads",
            )
        }
        day["ledger"] = rows_for(report) if report["available"] else []
        for row in report["title_projects"]:
            keyword_totals[row["project"]] += row["foreground_seconds"]
        day["switches"] = report["patterns"]["switches"]
        day["project_seconds"] = {
            p["project"]: p["foreground_seconds"]
            for p in report["projects"]
            if p["foreground_seconds"]
        }
        days.append(day)
        current = stop
    if args.history:
        for path in args.project:
            projects[Path(path).expanduser().resolve().name]["git_root_date"] = (
                first_commit(path, start.tzinfo)
            )
    worker_days = [d["orca_workers"] for d in days if d.get("orca_workers")]
    ai_workers = None
    if worker_days:
        roll = {
            "tasks": 0,
            "completed": 0,
            "failed": 0,
            "open": 0,
            "wall_seconds": 0.0,
            "agents": {},
            "projects": {},
        }
        for day in worker_days:
            summary = day.get("summary") or {}
            for key in ("tasks", "completed", "failed", "open", "wall_seconds"):
                roll[key] += summary.get(key) or 0
            for name, bucket in (summary.get("agents") or {}).items():
                tgt = roll["agents"].setdefault(
                    name, {"tasks": 0, "completed": 0, "failed": 0, "wall_seconds": 0.0}
                )
                for key in ("tasks", "completed", "failed", "wall_seconds"):
                    tgt[key] += bucket.get(key) or 0
            for label, bucket in (summary.get("projects") or {}).items():
                tgt = roll["projects"].setdefault(
                    label, {"tasks": 0, "completed": 0, "failed": 0, "wall_seconds": 0.0}
                )
                for key in ("tasks", "completed", "failed", "wall_seconds"):
                    tgt[key] += bucket.get(key) or 0
        roll["wall_seconds"] = round(roll["wall_seconds"], 3)
        for bucket in list(roll["agents"].values()) + list(roll["projects"].values()):
            bucket["wall_seconds"] = round(bucket["wall_seconds"], 3)
        roll["agents"] = dict(sorted(roll["agents"].items(), key=lambda item: (-item[1]["tasks"], item[0])))
        roll["projects"] = dict(sorted(roll["projects"].items(), key=lambda item: (-item[1]["wall_seconds"], item[0])))
        ai_workers = roll
    codex_days = [d["codex_threads"] for d in days if d.get("codex_threads")]
    ai_codex = None
    if codex_days:
        roll = {"threads": 0, "turns": 0, "failed_turns": 0, "wall_seconds": 0.0, "projects": {}}
        for day in codex_days:
            summary = day.get("summary") or {}
            for key in ("threads", "turns", "failed_turns", "wall_seconds"):
                roll[key] += summary.get(key) or 0
            for label, bucket in (summary.get("projects") or {}).items():
                tgt = roll["projects"].setdefault(
                    label, {"threads": 0, "turns": 0, "wall_seconds": 0.0}
                )
                for key in ("threads", "turns", "wall_seconds"):
                    tgt[key] += bucket.get(key) or 0
        roll["wall_seconds"] = round(roll["wall_seconds"], 3)
        for bucket in roll["projects"].values():
            bucket["wall_seconds"] = round(bucket["wall_seconds"], 3)
        roll["projects"] = dict(
            sorted(roll["projects"].items(), key=lambda item: (-item[1]["wall_seconds"], item[0]))
        )
        ai_codex = roll
    known = [d for d in days if d["active_seconds"] is not None]
    comparable = [d for d in known if d["date"] != end.date().isoformat()]
    peak = max(comparable, key=lambda d: d["active_seconds"], default=None)
    matched_ai = [
        d["ai_overlap"] for d in days if d["ai_overlap"] and d["ai_overlap"]["tasks"]
    ]
    return {
        "peak_date": peak["date"] if peak else None,
        "mean_active_seconds": round(
            sum(d["active_seconds"] for d in comparable) / len(comparable), 1
        )
        if comparable
        else None,
        "ai_away_seconds": round(sum(a["away_seconds"] for a in matched_ai), 1)
        if matched_ai
        else None,
        "title_projects": [
            {"project": k, "foreground_seconds": round(v, 3)}
            for k, v in keyword_totals.most_common()
        ],
        "start": start.isoformat(),
        "cutoff": end.isoformat(),
        "timezone": zone,
        "days": days,
        "missing_days": [d["date"] for d in days if d["active_seconds"] is None],
        "active_seconds": round(sum(d["active_seconds"] for d in known), 1)
        if known
        else None,
        "apps": dict(totals.most_common()),
        "projects": sorted(projects.values(), key=lambda p: -p["seconds"]),
        "ai_workers": ai_workers,
        "ai_codex": ai_codex,
    }


def render_period(data, fmt):
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)

    def duration(value):
        return format_duration(value) if value is not None else "未知"

    cutoff_text = data["cutoff"]
    if cutoff_text[11:19] == "00:00:00":
        end_label = (dt.datetime.fromisoformat(cutoff_text) - dt.timedelta(days=1)).date().isoformat()
    else:
        end_label = cutoff_text[:10] + f"（截至 {cutoff_text[11:16]}）"
    lines = [
        f"# 区间复盘 · {data['start'][:10]} 至 {end_label} ({data['timezone']})",
        f"已记录活跃 {duration(data['active_seconds'])} · 缺记录 {len(data['missing_days'])} 天",
        "主要应用 "
        + "、".join(
            f"{app} {duration(seconds)}"
            for app, seconds in list(data["apps"].items())[:5]
        ),
    ]
    if data["peak_date"]:
        lines.append(
            f"排除未结束和无覆盖日期后，日均记录活跃 {duration(data['mean_active_seconds'])}，最高为 {data['peak_date']}。记录缺口会影响比较。"
        )
    if data["ai_away_seconds"] is not None:
        lines.append(
            "任务窗口与离开时间重叠 "
            + duration(data["ai_away_seconds"])
            + "，可能包含等待。"
        )
    lines.append(
        attribution(data["title_projects"])
        if data["title_projects"]
        else "项目归因（标题匹配分钟）：未匹配"
    )
    if data.get("ai_workers"):
        roll = data["ai_workers"]
        parts = "、".join(
            f"{name} {bucket['tasks']} 次 {duration(bucket['wall_seconds'])}"
            for name, bucket in (roll.get("agents") or {}).items()
        )
        head = f"AI 协作（Orca）：派活 {roll['tasks']} 次（成功 {roll['completed']} · 失败 {roll['failed']}"
        if roll.get("open"):
            head += f" · 进行中 {roll['open']}"
        lines.append(head + "）" + (f"；{parts}" if parts else ""))
    if data.get("ai_codex"):
        roll = data["ai_codex"]
        parts = "、".join(
            f"{label} {bucket['threads']} 段 / {bucket['turns']} 轮"
            for label, bucket in list((roll.get("projects") or {}).items())[:5]
        )
        lines.append(
            f"AI 协作（Codex）：会话 {roll['threads']} 段 / {roll['turns']} 轮"
            + (f"；{parts}" if parts else "")
        )
    lines.append(
        "归因范围：非网页浏览行按标题匹配；网页浏览行「事项」命中项目名或关键词时计入对应项目，未命中不计"
        + (
            "；Orca 行按本地 Orca 任务窗口匹配，看板/等待与未映射任务时间归 Orca（数字CEO）"
            if any(day.get("orca_attribution") for day in data["days"])
            else ""
        )
        + "。"
    )
    notes = []
    total_active = data["active_seconds"] or 0
    if data["title_projects"]:
        top = data["title_projects"][0]
        matched = sum(p["foreground_seconds"] for p in data["title_projects"])
        share = 100 * top["foreground_seconds"] / matched if matched else 0
        coverage = 100 * matched / total_active if total_active else 0
        notes.append(
            f"最投入项目：{top['project']} {duration(top['foreground_seconds'])}（占已归因 {share:.0f}%）；"
            f"归因覆盖 {duration(matched)}（占活跃 {coverage:.0f}%，{len(data['title_projects'])} 个项目）"
        )
    today = data["cutoff"][:10]
    closed = [d for d in data["days"] if d["active_seconds"] is not None and d["date"] != today]
    compared = closed or [d for d in data["days"] if d["active_seconds"] is not None]
    if compared:
        peak = max(compared, key=lambda d: d["active_seconds"])
        low = min(compared, key=lambda d: d["active_seconds"])
        notes.append(
            f"单日最高 {peak['date']} {duration(peak['active_seconds'])}；最低 {low['date']} {duration(low['active_seconds'])}"
            + ("（今天未结束，未参与比较）" if len(closed) < len(data["days"]) else "")
        )
        untracked = sum(d["untracked_seconds"] or 0 for d in compared)
        if untracked >= 1800:
            notes.append(f"期间未覆盖合计 {duration(untracked)}（未记录，不算摸鱼）")
    if data["missing_days"]:
        notes.append("缺记录日期：" + "、".join(data["missing_days"][:5]))
    if notes:
        lines.append("## 区间要点")
        lines.extend(f"- {note}" for note in notes)
        lines.append("")
    for day in data["days"]:
        top = max(
            day["project_seconds"], key=day["project_seconds"].get, default="无明确项目"
        )
        if day["active_seconds"] is None:
            lines.append(f"- {day['date']} · 无监测覆盖")
            continue
        lines.append(
            f"- {day['date']} · 活跃 {duration(day['active_seconds'])} · 离开 {duration(day['afk_seconds'])} · 未覆盖 {duration(day['untracked_seconds'])} · {TYPES.get(day['focus'], day['focus']) if day['focus'] else '未知'} · {top} · 切换 {day['switches']} 次"
        )
    for warning in sorted({w for day in data["days"] for w in day["health_warnings"]}):
        lines.append("采集提示 · " + warning)
    if data["projects"]:
        lines.append(
            "## 项目轨迹（首次记录仅限查询范围，仓库根提交不代表个人开工日期）"
        )
    for p in data["projects"]:
        lines.append(
            f"- {p['project']} · 匹配 {duration(p['seconds'])} · {p['matched_days']} 天 · 首次前台 {p['first_match'] or '未知'} · 首次提交或进度 {p['first_evidence'] or '未知'}"
            + (
                f" · Git 根提交 {p['git_root_date'] or '未知'}"
                if "git_root_date" in p
                else ""
            )
        )
    for day in data["days"]:
        if day["ledger"]:
            lines.extend(["", "## " + day["date"], markdown(day["ledger"])])
    return "\n".join(lines) + "\n"
