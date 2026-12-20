"""Optional pre-install trial: macOS Screen Time app usage, read-only.

Only bundle identifiers, start and end timestamps leave the database.
App-level minutes only: no window titles, no AFK, no app switches.
"""

import datetime as dt
import json
import os
import plistlib
import sqlite3
import sys

DB = os.path.expanduser("~/Library/Application Support/Knowledge/knowledgeC.db")
COCOA = dt.datetime(2001, 1, 1, tzinfo=dt.timezone.utc)
STREAM = "/app/usage"


def readable(path=DB):
    return os.path.exists(path) and os.access(path, os.R_OK)


def _app_names():
    names = {}
    roots = [
        "/Applications",
        "/System/Applications",
        os.path.expanduser("~/Applications"),
    ]
    for root in roots:
        try:
            entries = os.listdir(root)
        except OSError:
            continue
        for entry in entries:
            if not entry.endswith(".app"):
                continue
            info = os.path.join(root, entry, "Contents/Info.plist")
            try:
                with open(info, "rb") as handle:
                    data = plistlib.load(handle)
            except Exception:
                continue
            bundle = data.get("CFBundleIdentifier")
            if isinstance(bundle, str) and bundle not in names:
                names[bundle] = (
                    data.get("CFBundleDisplayName")
                    or data.get("CFBundleName")
                    or entry[:-4]
                )
    return names


def _pretty(bundle):
    parts = str(bundle or "unknown").split(".")
    return parts[-1] or "unknown"


def rows(start, end, path=DB):
    if not os.path.exists(path):
        raise ValueError(
            "没有找到系统屏幕使用时间数据库（knowledgeC.db）：--trial 仅支持 macOS；其他系统请安装 ActivityWatch"
        )
    if not readable(path):
        raise ValueError(
            "Screen Time 数据库存在但不可读：请在 系统设置 → 隐私与安全性 → 完全磁盘访问权限 中给运行 AI 客户端的终端/进程授权，再重试"
        )
    lo = (start.astimezone(dt.timezone.utc) - COCOA).total_seconds()
    hi = (end.astimezone(dt.timezone.utc) - COCOA).total_seconds()
    connection = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    try:
        cursor = connection.cursor()
        cursor.execute(
            "select ZVALUESTRING, ZSTARTDATE, ZENDDATE from ZOBJECT "
            "where ZSTREAMNAME=? and ZENDDATE>? and ZSTARTDATE<?",
            (STREAM, lo, hi),
        )
        return cursor.fetchall(), lo, hi
    finally:
        connection.close()


def summarize(start, end, zone, name, path=DB):
    data, lo, hi = rows(start, end, path)
    names = _app_names()
    apps = {}
    for bundle, left, right in data:
        if left is None or right is None:
            continue
        left, right = max(left, lo), min(right, hi)
        seconds = right - left
        if seconds <= 0:
            continue
        label = names.get(bundle) or _pretty(bundle)
        item = apps.setdefault(label, {"app": label, "seconds": 0.0, "segments": 0})
        item["seconds"] += seconds
        item["segments"] += 1
    ordered = sorted(apps.values(), key=lambda x: -x["seconds"])
    total = sum(a["seconds"] for a in ordered)
    return {
        "trial": True,
        "date": start.date().isoformat(),
        "cutoff": end.isoformat(),
        "timezone": name,
        "source": "macOS Screen Time (knowledgeC.db, read-only)",
        "limits": "仅 App 级分钟；无窗口标题、无 AFK、无切换次数、无项目归因",
        "available": bool(data),
        "active_seconds": round(total, 1),
        "rows": [
            {
                "app": a["app"],
                "minutes": round(a["seconds"] / 60, 1),
                "segments": a["segments"],
            }
            for a in ordered
        ],
    }


def render(data, fmt="markdown"):
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    if not data["available"]:
        return (
            f"# macOS Screen Time 试用复盘 · {data['date']} ({data['timezone']})\n"
            "当天没有可用的 Screen Time 记录。\n"
        )
    cut = data.get("cutoff") or ""
    partial = cut[:10] == data["date"] and cut[11:19] not in ("", "00:00:00")
    lines = [
        f"# macOS Screen Time 试用复盘 · {data['date']} ({data['timezone']})" + (f" · 截至 {cut[11:16]}" if partial else ""),
        f"来源：{data['source']}；{data['limits']}",
        f"当日 App 使用合计 {data['active_seconds'] / 60:.0f} 分钟（{len(data['rows'])} 个 App）" + ("（今天未结束）" if partial else ""),
        "",
        "| App | 分钟 | 记录段 |",
        "| --- | --- | --- |",
    ]
    for row in data["rows"][:15]:
        lines.append(f"| {row['app']} | {row['minutes']} | {row['segments']} |")
    rest = data["rows"][15:]
    if rest:
        minutes = sum(r["minutes"] for r in rest)
        lines.append(f"| 其他 {len(rest)} 个 | {minutes:.1f} | |")
    lines.append("")
    lines.append(
        "试用版说明：这是免安装的粗口径预览，不等同于 ActivityWatch 的完整复盘；"
        "安装 ActivityWatch 后才能得到事项、项目归因、AFK 与切换统计。"
    )
    return "\n".join(lines) + "\n"


def run(args):
    from .intervals import resolve_timezone

    preferred = None
    for path in (
        os.path.expanduser("~/.config/computer-usage-summary/projects.json"),
        getattr(args, "config", None),
    ):
        if path and os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as handle:
                    config = json.load(handle)
            except (OSError, ValueError):
                config = {}
            if isinstance(config, dict) and isinstance(config.get("timezone"), str):
                preferred = config["timezone"]
    zone, name = resolve_timezone(getattr(args, "timezone", None) or preferred)
    now = dt.datetime.now(zone)
    text = getattr(args, "date", None) or "today"
    if text == "today":
        day = now.date()
    else:
        try:
            day = dt.date.fromisoformat(text)
        except ValueError:
            print(
                "日期格式应为 YYYY-MM-DD（如 2026-12-17），或写 today。",
                file=sys.stderr,
            )
            return 2
    start = dt.datetime.combine(day, dt.time.min, zone)
    end = min(start + dt.timedelta(days=1), now)
    data = summarize(start, end, zone, name)
    output = render(data, getattr(args, "format", "markdown") if getattr(args, "format", "markdown") in ("json", "markdown") else "markdown")
    if getattr(args, "output", None):
        from .output import write_output

        try:
            write_output(args.output, output, getattr(args, "output_root", None))
        except (OSError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
    else:
        print(output, end="")
    return 0 if data["available"] else 1
