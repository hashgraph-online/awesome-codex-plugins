"""Optional, consent-gated upload of one minimized daily or weekly review to Feishu."""

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

from summary_core.ledger import HEADERS, TYPES, label, rows_for
from summary_core.models import SENSITIVE, format_duration, safe_cell

SETTING = Path.home() / ".config" / "computer-usage-summary" / "feishu.json"
WEEK_COLUMNS = ["日期", "活跃", "离开", "未覆盖", "主分类", "切换次数", "头号项目"]
WEEK_WIDTH = 8
WEEK_NAME = re.compile(r"\d{1,2}月\d{1,2}-(?:\d{1,2}月)?\d{1,2}")
DATE_NAME = re.compile(r"\d{1,2}月\d{1,2}日?|\d{4}-\d{2}-\d{2}")


def setting():
    if SETTING.is_symlink() or not SETTING.is_file():
        raise ValueError("Feishu is off. Only the user can opt in with enable.")
    state = json.loads(SETTING.read_text(encoding="utf-8"))
    if state.get("consent_version") != 2:
        raise ValueError("Review destinations and enable again")
    return state


def enable(config):
    path = Path(config).expanduser().resolve(strict=True)
    raw = path.read_bytes()
    months = json.loads(raw).get("months")
    if not isinstance(months, dict) or not months:
        raise TypeError("Expected a monthly destination file")
    for month, dest in months.items():
        if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
            raise ValueError("Invalid month")
        profile, url, _ = validated_target(dest)
        print(month, profile, target_id(url))
    print(
        "Allow this Skill to check configured Feishu workbooks and upload a previewed daily or weekly summary on explicit request. Workbook readers may see it. No automatic uploads."
    )
    if not sys.stdin.isatty() or input("Type YES to enable: ") != "YES":
        raise ValueError("Consent not given")
    SETTING.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    record = {
        "consent_version": 2,
        "config": str(path),
        "digest": hashlib.sha256(raw).hexdigest(),
        "nonce": secrets.token_hex(16),
    }
    tmp = SETTING.with_suffix("." + secrets.token_hex(8))
    try:
        with open(
            tmp, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)
        ) as out:
            json.dump(record, out)
        os.replace(tmp, SETTING)
    finally:
        tmp.unlink(missing_ok=True)


def destination(state, day):
    raw = Path(state["config"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != state["digest"]:
        raise ValueError(
            "Destination changed. Review the configuration and opt in again."
        )
    dest = json.loads(raw)["months"].get(day[:7])
    if not dest:
        raise ValueError("No destination configured for this month")
    return validated_target(dest)


def target_id(url):
    return urlsplit(url).hostname + "/…" + url[-4:] + " SHA256 " + hashlib.sha256(url.encode()).hexdigest()


def validated_target(dest):
    profile = dest["lark_profile"]
    url = urlsplit(dest["workbook_url"])
    if (
        dest.get("sheet_name_format", "auto") not in ("cn", "iso", "auto")
        or any(ord(c) < 33 for c in dest["workbook_url"])
        or not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", profile)
        or url.scheme != "https"
        or not re.fullmatch(r"[a-zA-Z0-9-]+\.(feishu\.cn|larksuite\.com)", url.netloc)
        or not re.fullmatch(r"/sheets/[A-Za-z0-9]+/?", url.path)
    ):
        raise ValueError("Invalid profile or Feishu spreadsheet address")
    return (
        profile,
        "https://" + url.netloc + url.path.rstrip("/"),
        dest.get("sheet_name_format", "auto"),
    )


def lark(profile, url, operation, *args, payload=None):
    if operation not in ("+workbook-info", "+table-put", "+table-get"):
        raise ValueError("Unsupported spreadsheet action")
    command = [
        "lark-cli",
        "--profile",
        profile,
        "--as",
        "user",
        "sheets",
        operation,
        "--url",
        url,
        *args,
    ]
    try:
        result = subprocess.run(
            command,
            env={k: v for k, v in os.environ.items() if k.upper() in {
                "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "APPDATA", "LOCALAPPDATA",
                "LANG", "TMPDIR", "TEMP", "TMP", "XDG_CONFIG_HOME", "LARK_CLI_CONFIG_DIR",
            }},
            input=json.dumps(payload, ensure_ascii=False) if payload else "",
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=45,
            check=False,
        )
        reply = json.loads(result.stdout)
        if (
            result.returncode
            or reply.get("ok") is not True
            or reply.get("partial_success")
            or reply["data"].get("partial_success")
        ):
            raise ValueError
        return reply["data"]
    except (OSError, ValueError, KeyError, AttributeError, subprocess.TimeoutExpired):
        raise ValueError(
            f"{operation} failed or uncertain. Check the workbook before retrying."
        ) from None


def is_week(report):
    return isinstance(report, dict) and "date" not in report and "days" in report


def _seconds(value, limit=None, allow_none=False):
    if value is None and allow_none:
        return None
    if (
        type(value) not in (int, float)
        or not math.isfinite(value)
        or value < 0
        or (limit is not None and value > limit)
    ):
        raise ValueError("Invalid duration")
    return value


def week_span(report):
    if not isinstance(report, dict):
        raise ValueError("Invalid weekly review")
    try:
        start = dt.datetime.fromisoformat(report["start"])
        cutoff = dt.datetime.fromisoformat(report["cutoff"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("Invalid week range") from None
    if start.tzinfo is None or cutoff.tzinfo is None or cutoff <= start:
        raise ValueError("Invalid week range")
    if (cutoff.hour, cutoff.minute, cutoff.second, cutoff.microsecond) == (0, 0, 0, 0):
        end = cutoff.date() - dt.timedelta(days=1)
    else:
        end = cutoff.date()
    if start.date() > end:
        raise ValueError("Invalid week range")
    return start.date(), end, cutoff


def week_name(start, end):
    if (start.year, start.month) == (end.year, end.month):
        return f"{start.month}月{start.day}-{end.day}"
    return f"{start.month}月{start.day}-{end.month}月{end.day}"


def week_rows_for(report):
    if not isinstance(report, dict):
        raise ValueError("Invalid weekly review")
    days = report.get("days")
    if not isinstance(days, list) or not days:
        raise ValueError("Expected one covered weekly review")
    start, end, cutoff = week_span(report)
    if (end - start).days >= 7 or len(days) > 7:
        raise ValueError("Export at most one week")
    if any(not isinstance(day, dict) for day in days):
        raise ValueError("Invalid weekly review")
    active_total = _seconds(report.get("active_seconds"), allow_none=True)
    mean = _seconds(report.get("mean_active_seconds"), allow_none=True)
    afk_total = untracked_total = 0.0
    parsed = []
    for day in days:
        text = day.get("date")
        if not isinstance(text, str):
            raise ValueError("Invalid weekly review")
        try:
            date = dt.date.fromisoformat(text)
        except ValueError:
            raise ValueError("Invalid weekly review") from None
        if text != date.isoformat() or not start <= date <= end:
            raise ValueError("Invalid weekly review")
        active = _seconds(day.get("active_seconds"), 86400, allow_none=True)
        afk = _seconds(day.get("afk_seconds"), 86400, allow_none=True)
        untracked = _seconds(day.get("untracked_seconds"), 86400, allow_none=True)
        switches = day.get("switches")
        if type(switches) is not int or switches < 0:
            raise ValueError("Invalid activity counts")
        focus = day.get("focus")
        if focus is not None and (not isinstance(focus, str) or focus not in TYPES):
            raise ValueError("Invalid weekly review")
        projects = day.get("project_seconds") or {}
        if not isinstance(projects, dict):
            raise ValueError("Invalid weekly review")
        for name, matched in projects.items():
            label(name)
            _seconds(matched, 86400)
        afk_total += afk or 0
        untracked_total += untracked or 0
        parsed.append((text, active, afk, untracked, focus, switches, projects))
    apps = report.get("apps") or {}
    if not isinstance(apps, dict):
        raise ValueError("Invalid weekly review")
    ranked = []
    for name, matched in apps.items():
        _seconds(matched)
        try:
            label(name)
        except ValueError:
            continue
        ranked.append((name, matched))
    ranked.sort(key=lambda item: (-item[1], item[0]))
    items = report.get("title_projects") or []
    if not isinstance(items, list):
        raise ValueError("Invalid weekly review")
    projects = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid weekly review")
        name = label(item.get("project"))
        matched = _seconds(item.get("foreground_seconds"))
        if matched > 0:
            projects.append((name, matched))
    missing = report.get("missing_days") or []
    if not isinstance(missing, list):
        raise ValueError("Invalid weekly review")

    rows = []

    def add(*values):
        rows.append(list(values) + [""] * (WEEK_WIDTH - len(values)))

    def span(value, empty="—"):
        return format_duration(value) if value is not None else empty

    add(
        "周复盘",
        f"{start.isoformat()}～{end.isoformat()}",
        "截至",
        cutoff.strftime("%m-%d %H:%M %z"),
    )
    add(
        "周汇总",
        "活跃 " + span(active_total, "未知"),
        "离开 " + span(afk_total),
        "未覆盖 " + span(untracked_total),
        "日均 " + span(mean, "未知"),
    )
    add(
        "主要应用",
        "、".join(f"{n} {format_duration(s)}" for n, s in ranked[:5]) or "无",
    )
    add(
        "项目归因（标题匹配分钟）",
        "、".join(f"{n} {s / 60:.1f}" for n, s in projects) or "未匹配",
    )
    matched_total = sum(s for _, s in projects)
    share = 100 * matched_total / active_total if active_total else 0
    lead = (
        f"{projects[0][0]} {format_duration(projects[0][1])}"
        if projects
        else "无明确项目"
    )
    add(
        "归因覆盖",
        f"已归因 {format_duration(matched_total)}（占活跃 {share:.0f}%）；最投入项目 {lead}",
    )
    add(
        "归因范围",
        "非网页浏览行按标题匹配；网页浏览行「事项」命中项目名或关键词时计入对应项目，未命中不计"
        + (
            "；Orca 行按本地 Orca 任务窗口匹配，事项写任务归到的项目；看板/等待与未映射任务时间归 Orca（数字CEO）"
            if any(
                isinstance(day, dict) and day.get("orca_attribution")
                for day in (report.get("days") or [])
            )
            else ""
        ),
    )
    add("备注", f"未覆盖=未记录，不算摸鱼；缺记录 {len(missing)} 天")
    rows.append([""] * WEEK_WIDTH)
    add("每日汇总", *WEEK_COLUMNS)
    for text, active, afk, untracked, focus, switches, day_projects in parsed:
        ranked_days = sorted(day_projects.items(), key=lambda item: (-item[1], item[0]))
        top = (
            ranked_days[0][0]
            if ranked_days and ranked_days[0][1] > 0
            else "无明确项目"
        )
        add(
            text,
            span(active, "无监测覆盖"),
            span(afk),
            span(untracked),
            TYPES.get(focus, focus) if focus else "未知",
            str(switches),
            top,
        )
    return rows


def _row_width(report):
    return WEEK_WIDTH if is_week(report) else len(HEADERS)


def draft_rows(report):
    if is_week(report):
        rows = week_rows_for(report)
    else:
        # Do not export even short or apparently harmless window text.
        blocks = [{k: v for k, v in b.items() if k not in ("matter", "topic")}
                  for b in report["patterns"]["blocks"]]
        rows = rows_for({**report, "patterns": {**report["patterns"], "blocks": blocks}})
    for row in rows:
        for cell in row:
            if not isinstance(cell, str) or safe_cell(cell) != cell or SENSITIVE.search(cell):
                raise ValueError("Sensitive or unsafe sheet content. Review locally.")
    return rows


def approve_write(profile, url, sheet, token):
    # stdin holds the report. Approval must come separately from the terminal.
    reader, writer = ("CONIN$", "CONOUT$") if os.name == "nt" else ("/dev/tty", "/dev/tty")
    try:
        with open(reader, "r", encoding="utf-8") as inp, open(writer, "w", encoding="utf-8") as out:
            if not inp.isatty() or not out.isatty():
                raise ValueError("Interactive approval required")
            print("Verify account and workbook readers. Untrusted data follows.", file=out)
            print(profile, target_id(url), sheet["name"], file=out)
            for row in sheet["data"]:
                print(json.dumps(row, ensure_ascii=False), file=out)
            expected = "WRITE " + token
            print("Approve this sheet only. Type " + expected, file=out, flush=True)
            if inp.readline().rstrip("\r\n") != expected:
                raise ValueError("Write not approved")
    except OSError:
        raise ValueError("Interactive approval required") from None


def process(report, confirm=None):
    state = setting()
    week = is_week(report)
    rows = draft_rows(report)
    if week:
        start, end, _ = week_span(report)
        day = start.isoformat()
        profile, url, style = destination(state, day)
        metadata = lark(profile, url, "+workbook-info")
        names = {item["sheet_name"] for item in metadata["sheets"]}
        if style not in ("cn", "iso", "auto"):
            raise ValueError("Invalid sheet_name_format")
        name = week_name(start, end)
        if (start.year, start.month) == (end.year, end.month):
            same_week = re.compile(
                rf"0?{start.month}月0?{start.day}-(?:0?{start.month}月)?0?{end.day}"
            )
        else:
            same_week = re.compile(
                rf"0?{start.month}月0?{start.day}-0?{end.month}月0?{end.day}"
            )
        if name in names or any(same_week.fullmatch(n.strip()) for n in names):
            raise ValueError("Date/week sheet already exists. No overwrite or retry.")
        if not (WEEK_NAME.fullmatch(name) or DATE_NAME.fullmatch(name)):
            raise ValueError("Only week or date tabs are allowed")
        columns = WEEK_COLUMNS
    else:
        day = report["date"]
        profile, url, style = destination(state, day)
        metadata = lark(profile, url, "+workbook-info")
        names = {item["sheet_name"] for item in metadata["sheets"]}
        date = dt.date.fromisoformat(day)
        cn = f"{date.month}月{date.day}"
        same_day = re.compile(rf"0?{date.month}月0?{date.day}日?")
        if day in names or any(same_day.fullmatch(n.strip()) for n in names):
            raise ValueError("Date sheet already exists. No overwrite or retry.")
        if style not in ("cn", "iso", "auto"):
            raise ValueError("Invalid sheet_name_format")
        if style == "auto":
            style = (
                "cn"
                if any(re.fullmatch(r"\d{1,2}月\d{1,2}日?", n) for n in names)
                else "iso"
            )
        name = cn if style == "cn" else day
        if not (same_day.fullmatch(name) or name == day):
            raise ValueError("Only date tabs are allowed")
        columns = HEADERS
    sheet = {
        "name": name,
        "columns": columns,
        "header": False,
        "start_cell": "A1",
        "allow_overwrite": False,
        "data": rows,
    }
    token = hashlib.sha256(
        json.dumps([state, profile, url, sheet, report], sort_keys=True).encode()
    ).hexdigest()[:32]
    if confirm is None:
        return {
            "preview": rows,
            "profile": profile,
            "workbook": target_id(url),
            "sheet": name,
            "confirm": token,
        }
    if confirm != token or setting() != state:
        raise ValueError("Preview or consent changed. Request a fresh preview.")
    approve_write(profile, url, sheet, token)
    if setting() != state or destination(state, day)[:2] != (profile, url):
        raise ValueError("Destination or consent changed")
    lark(profile, url, "+table-put", "--sheets", "-", payload={"sheets": [sheet]})
    data = lark(profile, url, "+table-get", "--sheet-name", name, "--no-header")
    sheets = data["sheets"]
    if len(sheets) != 1 or sheets[0].get("sheet_name", sheets[0].get("name")) != name:
        raise ValueError("Unverified sheet. Inspect before retrying.")
    actual = [
        [str(cell) if cell is not None else "" for cell in row]
        for row in sheets[0]["data"]
    ]
    while actual and not any(actual[-1]):
        actual.pop()
    width = _row_width(report)
    if [row + [""] * max(0, width - len(row)) for row in actual] != rows:
        raise ValueError("Readback mismatch. Inspect before retrying.")
    return {"verified": True, "sheet": name, "rows": len(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("status", "disable", "preview", "draft"):
        sub.add_parser(name)
    sub.add_parser("enable").add_argument(
        "--config", default=SETTING.with_name("months.json")
    )
    sub.add_parser("upload").add_argument("--confirm", required=True)
    args = parser.parse_args()
    if args.action == "draft":
        print(json.dumps(draft_rows(json.load(sys.stdin)), ensure_ascii=False))
        return
    if args.action == "enable":
        enable(args.config)
    elif args.action == "disable":
        SETTING.unlink(missing_ok=True)
    elif args.action in ("preview", "upload"):
        setting()
        result = process(json.load(sys.stdin), getattr(args, "confirm", None))
        print(json.dumps(result, ensure_ascii=False))
        return
    try:
        setting()
    except (OSError, ValueError, AttributeError):
        print("disabled")
    else:
        print("enabled")


if __name__ == "__main__":
    try:
        main()
    except (
        KeyError,
        TypeError,
        AttributeError,
        OSError,
        EOFError,
        OverflowError,
        json.JSONDecodeError,
    ):
        sys.exit("Invalid inputs or incomplete receipt. Verify before retrying.")
    except ValueError:
        sys.exit("Invalid input, missing consent or uncertain receipt. Check locally before retrying.")
