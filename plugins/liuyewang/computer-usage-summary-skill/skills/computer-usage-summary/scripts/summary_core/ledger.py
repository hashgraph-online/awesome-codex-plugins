"""Shared private review ledger and optional daily sheet projection."""

import datetime as dt
import math
import re
from collections import Counter

from .matter import is_fragment
from .models import format_duration
from .orca import BUCKET as ORCA_BUCKET

HEADERS = [
    "时段",
    "事项",
    "时长（分钟）",
    "判定",
    "证据",
    "活跃（分钟）",
    "切换次数",
    "匹配项目",
    "应用",
    "数据来源",
    "备注",
]
TYPES = {
    "ai_assistant": "AI 工具",
    "browsing": "网页浏览",
    "communication": "沟通",
    "email": "邮件",
    "research": "资料查阅",
    "development": "开发工具",
    "creative": "内容制作",
    "system": "系统操作",
    "other": "前台操作",
}


def duration(value):
    if (
        type(value) not in (int, float)
        or not math.isfinite(value)
        or not 0 <= value <= 86400
    ):
        raise ValueError("Invalid duration")
    return format_duration(value)


def label(text):
    if not isinstance(text, str) or not re.fullmatch(
        r"[\w\u4e00-\u9fff][\w\u4e00-\u9fff ()（）\-、·]{0,79}", text
    ):
        raise ValueError("Use short plain project labels without URLs or formulas")
    return text


def groups(report):
    day = dt.date.fromisoformat(report["date"])
    cutoff = dt.datetime.fromisoformat(report["cutoff"])
    if cutoff.tzinfo is None or day.isoformat() != report["date"]:
        raise ValueError("Invalid review date")
    start = dt.datetime.combine(day, dt.time.min, cutoff.tzinfo)
    if not start < cutoff <= start + dt.timedelta(days=1):
        raise ValueError("Invalid cutoff")
    previous = start
    result = []
    for block in report["patterns"]["blocks"]:
        a, b = (dt.datetime.fromisoformat(block[k]) for k in ("start", "end"))
        seconds = block["active_seconds"]
        duration(seconds)
        if (
            not previous <= a < b <= cutoff
            or seconds > (b - a).total_seconds() + 0.01
            or (b - a).total_seconds() > 3600
        ):
            raise ValueError("Invalid ledger boundaries")
        switches = block.get("switches", 0)
        if type(switches) is not int or switches < 0:
            raise ValueError("Invalid switch count")
        matter = block.get("matter") or ""
        matter_seconds = block.get("matter_seconds") or 0
        if matter:
            label(matter)
            duration(matter_seconds)
        topic = block.get("topic") or ""
        topic_seconds = block.get("topic_seconds") or 0
        if topic:
            label(topic)
            duration(topic_seconds)
        if (
            result
            and (a - previous).total_seconds() <= 60
            and (b - result[-1]["start"]).total_seconds() <= 3600
            and (
                (previous - result[-1]["start"]).total_seconds() < 300
                or (b - a).total_seconds() < 300
            )
        ):
            group = result[-1]
        else:
            group = {
                "start": a,
                "seconds": 0,
                "switches": 0,
                "projects": [],
                "types": Counter(),
                "title_seconds": Counter(),
                "app_seconds": Counter(),
                "matter": "",
                "matter_seconds": 0.0,
                "topic": "",
                "topic_seconds": 0.0,
                "topic_projects": [],
                "orca_seconds": Counter(),
                "orca_covered_seconds": 0.0,
            }
            result.append(group)
        group["end"] = b
        group["seconds"] += seconds
        group["switches"] += switches
        if matter and matter_seconds > group["matter_seconds"]:
            group["matter"], group["matter_seconds"] = matter, matter_seconds
        if topic and topic_seconds > group["topic_seconds"]:
            group["topic"], group["topic_seconds"] = topic, topic_seconds
        app_seconds = block.get("app_seconds")
        if app_seconds is None and block.get("top_apps"):
            app_seconds = {block["top_apps"][0]: seconds}
        for name, matched in (app_seconds or {}).items():
            duration(matched)
            try:
                group["app_seconds"][label(name)] += matched
            except ValueError:
                continue
        for name, matched in (block.get("orca_seconds") or {}).items():
            duration(matched)
            try:
                group["orca_seconds"][label(name)] += matched
            except ValueError:
                continue
        group["orca_covered_seconds"] += block.get("orca_covered_seconds") or 0.0
        for name, matched in block.get("title_seconds", {}).items():
            duration(matched)
            group["title_seconds"][label(name)] += matched
        for name in block.get("projects", []):
            if name not in group["projects"]:
                group["projects"].append(label(name))
            if block.get("category") == "browsing" and name not in group["topic_projects"]:
                group["topic_projects"].append(label(name))
        group["types"][TYPES.get(block.get("category"), "前台操作")] += seconds
        previous = b
    return result


def block_minutes(seconds):
    return max(1, math.ceil(seconds / 60))


def orca_label(block):
    """Dominant project label from the Orca task-window attribution (bucket excluded)."""
    items = [
        (name, seconds)
        for name, seconds in (block.get("orca_seconds") or {}).items()
        if name != ORCA_BUCKET and seconds > 0
    ]
    if not items:
        return ""
    items.sort(key=lambda item: (-item[1], item[0]))
    return items[0][0]


def rows_for(report):
    if report.get("available") is not True or report.get("days") is not None:
        raise ValueError("Expected one covered daily review")
    blocks = groups(report)
    p = report["patterns"]
    switches, returns = p["switches"], p["quick_returns"]
    if any(type(n) is not int or n < 0 for n in (switches, returns)):
        raise ValueError("Invalid activity counts")
    cutoff = dt.datetime.fromisoformat(report["cutoff"])
    rows = []

    def add(*values):
        rows.append(list(values) + [""] * (11 - len(values)))

    def clock(moment):
        return moment.strftime("%H:%M")

    def when(block):
        a, b = block["start"], block["end"]
        return clock(a) + "–" + ("24:00" if b.date() != a.date() else clock(b))

    def project_share(block):
        total = block["seconds"]
        return sum(block["title_seconds"].values()) / total if total else 0.0

    def kind_of(block):
        return block["types"].most_common(1)[0][0]

    def top_app(block):
        apps = block.get("app_seconds") or {}
        if not apps:
            return ""
        return sorted(apps.items(), key=lambda item: (-item[1], item[0]))[0][0]

    def _topic(block):
        topic = block.get("topic") or ""
        return "" if is_fragment(topic) else topic

    def _matter(block):
        matter = block.get("matter") or ""
        return "" if is_fragment(matter) else matter

    def desc(block):
        if kind_of(block) == "网页浏览":
            return _topic(block) or "网页浏览"
        if block.get("orca_seconds") and top_app(block).casefold() == "orca":
            return orca_label(block) or "Orca"
        matter = _matter(block)
        name = (
            block["projects"][0]
            if len(block["projects"]) == 1 and project_share(block) >= 0.2
            else ""
        )
        if matter:
            return f"{name}：{matter}" if name and name not in matter else matter
        return "、".join(block["projects"]) or kind_of(block)

    def block_core(block):
        if kind_of(block) == "网页浏览":
            return _topic(block) or "网页浏览"
        return _matter(block) or desc(block)

    add("今日复盘", report["date"], "截止", cutoff.strftime("%m-%d %H:%M %z"))
    add("时间账单")
    add(*HEADERS)
    short = 0
    kept = []
    for block in blocks:
        a, b = block["start"], block["end"]
        total = (b - a).total_seconds()
        if total < 300:
            short += block["seconds"]
            continue
        kept.append(block)
        span = block_minutes(total)
        names = "、".join(block["projects"])
        evidence = "、".join(
            f"{k} {v / 60:.1f}分" for k, v in block["title_seconds"].most_common()
        )
        kind = kind_of(block)
        matter = _matter(block)
        orca_row = (
            bool(block.get("orca_seconds")) and top_app(block).casefold() == "orca"
        )
        if kind == "网页浏览":
            what = _topic(block) or "网页浏览"
            evidence = f"前台活跃 {duration(block['seconds'])}"
            names = "、".join(block.get("topic_projects") or [])
            if names:
                basis = "标题匹配"
            elif what != "网页浏览":
                basis = "事项已识别"
            else:
                basis = "—"
        else:
            if orca_row:
                basis = (
                    "任务匹配"
                    if block.get("orca_covered_seconds", 0) > 0
                    else "看板/等待"
                )
            elif names and project_share(block) >= 0.2:
                basis = "标题匹配"
            elif names:
                basis = "项目待确认"
            elif matter:
                basis = "事项已识别"
            else:
                basis = "项目待确认"
            if orca_row:
                what = orca_label(block) or "Orca"
            elif matter and basis == "标题匹配":
                name = block["projects"][0] if len(block["projects"]) == 1 else ""
                what = f"{name}：{matter}" if name and name not in matter else matter
            elif matter:
                what = matter
            else:
                what = f"{names} · {kind}" if names else kind
        add(
            when(block),
            what,
            str(span),
            basis,
            evidence or f"前台活跃 {duration(block['seconds'])}",
            f"{block['seconds'] / 60:.2f}",
            str(block["switches"]),
            names,
            top_app(block),
            "ActivityWatch",
            (
                f"含约 {span - block['seconds'] / 60:.0f} 分钟间歇"
                if span - block["seconds"] / 60 >= 1
                else "连续活跃"
            ),
        )
    active, away, unknown = (
        duration(report[k])
        for k in ("active_seconds", "afk_seconds", "untracked_seconds")
    )
    add("当日汇总", f"活跃 {active}", "", "离开 " + away, "未记录 " + unknown)
    add("短片段汇总", f"孤立不足 5 分钟的活跃时间 {duration(short)}，仅计入总量")
    if p.get("unresolved_seconds"):
        add(
            "前台缺口",
            f"冲突、隐藏或缺少前台记录的活跃时间 {duration(p['unresolved_seconds'])}",
        )
    items = report.get("title_projects", [])
    for item in items:
        label(item["project"])
        duration(item["foreground_seconds"])
    matched = "、".join(
        f"{r['project']} {r['foreground_seconds'] / 60:.1f}" for r in items
    )
    add("项目归因（标题匹配分钟）", matched or "未匹配")
    if items:
        total = sum(r["foreground_seconds"] for r in items)
        add(
            "归因覆盖",
            f"唯一匹配 {total / 60:.1f} 分钟，未匹配 {max(0, report['active_seconds'] - total) / 60:.1f} 分钟",
        )
    orca = report.get("orca_attribution")
    orca_on = isinstance(orca, dict) and all(
        type(orca.get(key)) in (int, float)
        for key in (
            "total_seconds",
            "covered_seconds",
            "mapped_seconds",
            "uncovered_seconds",
            "unattributed_seconds",
        )
    )
    if orca_on:
        add(
            "Orca 归因",
            f"前台 {orca['total_seconds'] / 60:.1f} 分；"
            f"任务窗内 {orca['covered_seconds'] / 60:.1f} 分（已归项目 {orca['mapped_seconds'] / 60:.1f} 分）；"
            f"看板/等待 {orca['uncovered_seconds'] / 60:.1f} 分不计项目；"
            f"未映射任务 {orca['unattributed_seconds'] / 60:.1f} 分",
        )
    add(
        "归因范围",
        "非网页浏览行按标题匹配；网页浏览行「事项」命中项目名或关键词时计入对应项目，未命中不计"
        + (
            "；Orca 行按本地 Orca 任务窗口匹配，事项写任务归到的项目（如 示例项目）；看板/等待与未映射任务时间归 Orca（数字CEO），不摊到具体项目"
            if orca_on
            else ""
        ),
    )

    gap_rows = []
    for gap in p.get("long_gaps") or []:
        hour = gap.get("start", "")[11:13]
        if "08" <= hour < "23":
            left = dt.datetime.fromisoformat(gap["start"])
            right = dt.datetime.fromisoformat(gap["end"])
            gap_rows.append((left, right, gap.get("state")))
    gap_minutes = sum((b - a).total_seconds() for a, b, _ in gap_rows) / 60
    ranked = sorted(kept, key=lambda block: (-block["seconds"], block["start"]))
    unknown_seconds = report["untracked_seconds"]

    add("复盘结论")
    if ranked:
        first_text = desc(ranked[0])
        core = block_core(ranked[0])
        second = next(
            (b for b in ranked[1:] if block_core(b) != core), None
        )
        lead = f"主要时间投入：{first_text}（{ranked[0]['seconds'] / 60:.0f} 分钟）"
        if second is not None:
            lead += f"；其次 {desc(second)}（{second['seconds'] / 60:.0f} 分钟）。"
        else:
            lead += "。"
    else:
        lead = f"未识别到可归属事项；活跃 {active}，未记录 {unknown}。"
    add(
        "1",
        lead,
        "",
        "",
        "账单事项按活跃分钟排序（只证明在做，不代表做成）",
    )
    switch_note = f"应用切换 {switches} 次（30 秒内往返 {returns} 次）。"
    if kept:
        first, last = kept[0]["start"], kept[-1]["end"]
        raw_minutes = (last - first).total_seconds() / 60
        breaks = sum(
            (nxt["start"] - prev["end"]).total_seconds()
            for prev, nxt in zip(kept, kept[1:])
            if (nxt["start"] - prev["end"]).total_seconds() > 2400
        )
        span_minutes = max(0.0, raw_minutes - breaks / 60)
        share = min(100.0, report["active_seconds"] / (span_minutes * 60) * 100) if span_minutes else 0.0
        longest = max(kept, key=lambda block: (block["end"] - block["start"]).total_seconds())
        end_clock = "24:00" if last.date() != first.date() else clock(last)
        add(
            "2",
            f"有效在岗跨度 {clock(first)}–{end_clock}（去掉 ≥40 分钟断档后 {span_minutes:.0f} 分钟）内活跃占 {share:.0f}%；"
            f"最长连续段 {when(longest)}（{block_minutes((longest['end'] - longest['start']).total_seconds())} 分钟）；"
            f"白天 ≥40 分钟离开或未记录 {len(gap_rows)} 段共 {gap_minutes:.0f} 分钟。" + switch_note,
            "",
            "",
            "活跃分钟 / 有效在岗跨度（去掉 ≥40 分钟断档）；长段来自 40 分钟以上离开或缺口",
        )
    else:
        add(
            "2",
            f"没有 ≥5 分钟的前台时段，无法判断时间密度；未记录 {unknown}。" + switch_note,
            "",
            "",
            "ActivityWatch 前台区间",
        )
    if unknown_seconds >= 3600:
        third = (
            f"明天先把 {desc(ranked[0])} 做完（今日 {ranked[0]['seconds'] / 60:.0f} 分钟），同时查未记录 {unknown} 的采集原因。"
            if ranked
            else f"明天先查未记录 {unknown} 的采集原因。"
        )
    elif gap_rows and gap_minutes >= 120:
        top = f"把 {desc(ranked[0])} 放在上午先做完" if ranked else "把主线任务放在上午"
        third = f"明天{top}：白天 {len(gap_rows)} 段长离开共 {gap_minutes:.0f} 分钟，尽量提前压缩。"
    elif ranked:
        third = f"明天先为 {desc(ranked[0])} 写一条验收标准（改完哪个文件/哪条命令），做完再核对。"
    else:
        third = "先补齐前台记录，再定明天第一件事。"
    add("3", third, "", "", "上一条复盘的延伸（未验证成果）")
    peak_switch = max(kept, key=lambda block: block["switches"]) if len(kept) > 1 and switches else None
    low_notes = []
    if gap_rows:
        for left, right, state in gap_rows[:3]:
            text = "已记录离开" if state == "away" else "未记录（原因待确认）"
            low_notes.append(f"{clock(left)}–{clock(right)} {text}")
        add("低效提示", "；".join(low_notes) + "。")
    else:
        add("低效提示", "白天无 ≥40 分钟离开或未记录段。")
    if peak_switch is not None and peak_switch["switches"] >= 30:
        add(
            "低效提示（切换）",
            f"{when(peak_switch)} 切换 {peak_switch['switches']} 次，可能是弹窗或协作触发，需核对；切换次数不等于低效。",
        )
    if unknown_seconds >= 1800:
        add("次日改进计划", f"收工前跑一次采集自检，把未记录 {unknown} 压下来。")
    elif gap_rows:
        wides = max(gap_rows, key=lambda item: (item[1] - item[0]).total_seconds())
        add(
            "次日改进计划",
            f"把 {clock(wides[0])}–{clock(wides[1])} 的离开压到 60 分钟内，再给 {desc(ranked[0])} 定上午验收结果。"
            if ranked
            else f"把 {clock(wides[0])}–{clock(wides[1])} 的离开压到 60 分钟内。",
        )
    elif ranked:
        add("次日改进计划", f"给 {desc(ranked[0])} 定一个明天上午能验收的小结果，先做完它。")
    else:
        add("次日改进计划", "早上先打开监测器并确认有前台记录。")
    return rows


def markdown(rows):
    lines = [" ".join(c for c in row if c) for row in rows[:2]]
    lines.append("")
    for row in rows[2:]:
        lines.append("| " + " | ".join(row) + " |")
        if row == HEADERS:
            lines.append("| " + " | ".join(["---"] * len(row)) + " |")
    return "\n".join(lines)
