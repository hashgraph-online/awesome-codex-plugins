"""Local preflight self-check: is ActivityWatch installed, running and fresh?

Read-only. Never reads the Screen Time database contents; only checks whether
the file exists and is readable. Does not install or restart anything.
"""

import datetime as dt
import json
import os
import platform
import shutil
import sys
import time
import urllib.request

from .intervals import resolve_timezone
from .models import format_duration

API = "http://127.0.0.1:5600/api/0"
STALE_SECONDS = 600
SCREEN_TIME = os.path.expanduser(
    "~/Library/Application Support/Knowledge/knowledgeC.db"
)


def _get(path, timeout=4.0):
    with urllib.request.urlopen(API + path, timeout=timeout) as response:
        return json.load(response)


def _age(meta, now):
    stamp = meta.get("last_updated")
    if not stamp:
        return None
    parsed = dt.datetime.fromisoformat(stamp).timestamp()
    return now - parsed


def collect(now=None, hostname=None, requested_zone=None):
    now = time.time() if now is None else now
    checks = []
    steps = []
    os_name = platform.system()

    if os_name == "Darwin":
        app = "/Applications/ActivityWatch.app"
        exists = os.path.isdir(app)
        checks.append(
            {
                "id": "app",
                "status": "ok" if exists else "fail",
                "detail": f"{app} {'存在' if exists else '未安装'}",
            }
        )
        if not exists:
            steps.append(
                "从固定版本 v0.14.4 官方 release 安装（macOS 步骤与 SHA256 见 references/setup.md）：https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4"
            )
    else:
        checks.append(
            {
                "id": "app",
                "status": "info",
                "detail": f"{os_name} 平台：请从固定版本 release 页 https://github.com/ActivityWatch/activitywatch/releases/tag/v0.14.4 安装 ActivityWatch",
            }
        )

    info = None
    try:
        info = _get("/info")
        checks.append(
            {
                "id": "server",
                "status": "ok",
                "detail": f"{API} 可达 · 版本 {info.get('version', '未知')} · 主机 {info.get('hostname', '未知')}",
            }
        )
    except Exception:
        checks.append(
            {"id": "server", "status": "fail", "detail": f"{API} 不可达"}
        )
        steps.append("open -a ActivityWatch" if os_name == "Darwin" else "启动 ActivityWatch")
        steps.append("系统设置 → 隐私与安全性 → 辅助功能 中允许 ActivityWatch")
        steps.append("首次安装或重启后等待 2 分钟，再运行一次 --doctor")

    buckets = {}
    if info is not None:
        try:
            buckets = _get("/buckets/")
        except Exception:
            buckets = {}
        host = hostname or info.get("hostname")
        kinds = {}
        for bid, meta in buckets.items():
            if isinstance(meta, dict) and meta.get("hostname") == host:
                kinds.setdefault(meta.get("type"), []).append(bid)
        window = kinds.get("currentwindow", [])
        afk = kinds.get("afkstatus", [])
        missing = [k for k, v in (("window", window), ("afk", afk)) if not v]
        checks.append(
            {
                "id": "buckets",
                "status": "ok" if not missing else "fail",
                "detail": (
                    "、".join(window + afk)
                    if not missing
                    else f"缺少 {'/'.join(missing)} 桶（主机 {host}）"
                ),
            }
        )
        if missing:
            steps.append("确认 ActivityWatch 的 window 与 AFK watcher 正在运行（菜单栏图标）")
        for kind, ids in (("window", window), ("afk", afk)):
            for bid in ids:
                age = _age(buckets[bid], now)
                if age is None:
                    checks.append(
                        {"id": f"fresh-{kind}", "status": "warn", "detail": f"{bid} 无 last_updated"}
                    )
                    continue
                if age > STALE_SECONDS or age < -120:
                    checks.append(
                        {
                            "id": f"fresh-{kind}",
                            "status": "fail",
                            "detail": f"{bid} 最新事件 {format_duration(max(0, age))} 前（超过 10 分钟未更新）",
                        }
                    )
                    steps.append("open -a ActivityWatch 重启监测器，并确认登录项中有 ActivityWatch")
                else:
                    checks.append(
                        {
                            "id": f"fresh-{kind}",
                            "status": "ok",
                            "detail": f"{bid} 最新事件 {age / 60:.1f} 分钟前",
                        }
                    )
        if not buckets:
            checks.append({"id": "buckets", "status": "fail", "detail": "无法读取数据桶列表"})

    if os_name == "Darwin":
        if os.path.exists(SCREEN_TIME):
            readable = os.access(SCREEN_TIME, os.R_OK)
            checks.append(
                {
                    "id": "screentime",
                    "status": "info",
                    "detail": "Screen Time 数据库存在且可读（仅探测，不读取内容）"
                    if readable
                    else "Screen Time 数据库存在但不可读（需「完全磁盘访问权限」，试用模式未启用）",
                }
            )
        else:
            checks.append({"id": "screentime", "status": "info", "detail": "未找到 Screen Time 数据库"})

    config = os.path.expanduser("~/.config/computer-usage-summary/projects.json")
    orca_setting = None
    codex_setting = None
    if os.path.isfile(config):
        try:
            with open(config, encoding="utf-8") as handle:
                data = json.load(handle)
            terms = data.get("project_terms", {})
            if not isinstance(data, dict) or not isinstance(terms, dict) or not all(
                isinstance(v, list) for v in terms.values()
            ):
                raise ValueError("project_terms 必须是 项目名 → 关键词数组")
            from .matter import parse_topics

            parse_topics(data.get("browser_topics", []))
            from .orca import parse_config

            orca_setting = parse_config(data.get("orca_tasks"))
            from .codex import parse_config as parse_codex

            codex_setting = parse_codex(data.get("codex_tasks"))
            known = {
                "timezone",
                "project_terms",
                "project_aliases",
                "matter_summary",
                "browser_topics",
                "orca_tasks",
                "codex_tasks",
                "deny_apps",
                "deny_domains",
            }
            extra = sorted(set(data) - known)
            if extra:
                raise ValueError("未知字段 " + "、".join(extra))
            checks.append(
                {
                    "id": "config",
                    "status": "ok",
                    "detail": f"项目词表可读（{len(terms)} 个项目）：{config}",
                }
            )
        except Exception as error:
            checks.append(
                {"id": "config", "status": "fail", "detail": f"项目词表无法解析：{error}"}
            )
            steps.append(f"修好或删掉 {config}（删掉后回到默认，不影响使用）")
    else:
        checks.append(
            {"id": "config", "status": "info", "detail": "未配置项目词表（可选；同意后可开启本地事项摘要并把「X 归到 Y 项目」写进词表）"}
        )

    if orca_setting is not None:
        from .orca import OrcaUnavailable, count_tasks

        if not orca_setting["enabled"]:
            checks.append(
                {
                    "id": "orca",
                    "status": "info",
                    "detail": "Orca 任务归因已关闭（orca_tasks.enabled=false）",
                }
            )
        else:
            try:
                total_tasks = count_tasks(orca_setting["db"])
            except OrcaUnavailable as error:
                checks.append(
                    {
                        "id": "orca",
                        "status": "warn",
                        "detail": f"Orca 任务库不可用（{error}）：{orca_setting['db']}；复盘会静默回退旧归因",
                    }
                )
                steps.append(
                    "检查 projects.json 的 orca_tasks.db 路径，或把 orca_tasks.enabled 改为 false"
                )
            else:
                try:
                    from .orca import worker_support

                    extra = "，含执行者信息" if worker_support(orca_setting["db"]) else "，无执行者表（AI 协作只能按未知计）"
                except Exception:
                    extra = ""
                checks.append(
                    {
                        "id": "orca",
                        "status": "ok",
                        "detail": f"Orca 任务库可读（{total_tasks} 个任务{extra}，仅用于项目映射，不写表）：{orca_setting['db']}",
                    }
                )

    if codex_setting is not None:
        from .codex import CodexUnavailable, count_threads

        if not codex_setting["enabled"]:
            checks.append(
                {
                    "id": "codex",
                    "status": "info",
                    "detail": "Codex 会话统计已关闭（codex_tasks.enabled=false）",
                }
            )
        else:
            try:
                total_threads = count_threads(codex_setting["db"])
            except CodexUnavailable as error:
                checks.append(
                    {
                        "id": "codex",
                        "status": "warn",
                        "detail": f"Codex 会话库不可用（{error}）：{codex_setting['db']}",
                    }
                )
                steps.append("检查 projects.json 的 codex_tasks.db 路径，或把 codex_tasks.enabled 改为 false")
            else:
                history_ok = bool(codex_setting.get("history")) and os.path.isfile(codex_setting["history"])
                checks.append(
                    {
                        "id": "codex",
                        "status": "ok" if history_ok else "warn",
                        "detail": (
                            f"Codex 会话库可读（{total_threads} 个会话"
                            + ("，含轮次库" if history_ok else "，缺 thread_history 数据库，无法按轮次计时")
                            + "）"
                        ),
                    }
                )

    ok = all(c["status"] != "fail" for c in checks)
    if not ok:
        readable = next(
            (
                c
                for c in checks
                if c["id"] == "screentime" and "可读" in c["detail"] and "不可读" not in c["detail"]
            ),
            None,
        )
        if readable:
            steps.append("也可以先不装 ActivityWatch：说「先用系统屏幕使用时间试试」，用 --trial 出一个 App 级试用复盘")
    timezone, name = resolve_timezone(requested_zone)
    return {
        "ok": ok,
        "checked_at": dt.datetime.fromtimestamp(now, timezone).isoformat(),
        "timezone": name,
        "platform": os_name,
        "checks": checks,
        "next_steps": steps,
    }


def render(data, fmt="markdown"):
    if fmt == "json":
        return json.dumps(data, ensure_ascii=False, indent=2)
    lines = [f"环境自检 · {data['checked_at'][:16].replace('T', ' ')} ({data['timezone']})"]
    marks = {"ok": "OK", "fail": "FAIL", "warn": "WARN", "info": "INFO"}
    for check in data["checks"]:
        lines.append(f"[{marks.get(check['status'], check['status'])}] {check['detail']}")
    lines.append(
        "结论："
        + (
            "OK，正在记录——现在说「总结今天」就能开始"
            if data["ok"]
            else "未通过，见下方下一步"
        )
    )
    for step in data["next_steps"]:
        lines.append(f"- 下一步：{step}")
    if data["ok"]:
        lines.append("试试：「总结今天」「本周复盘」「从什么时候开始做 X」")
    else:
        lines.append("- 处理完再说「活动记录正常吗」复查也可以")
    return "\n".join(lines) + "\n"


def _preferred_zone(args):
    from .review import _load

    path = os.path.expanduser("~/.config/computer-usage-summary/projects.json")
    config = _load(path, None) if os.path.isfile(path) else {}
    if getattr(args, "config", None):
        extra = _load(args.config, None)
        if isinstance(extra, dict):
            config.update(extra)
    value = config.get("timezone")
    return value if isinstance(value, str) else None


def run(args):
    data = collect(requested_zone=_preferred_zone(args))
    text = render(data, getattr(args, "format", "markdown") if getattr(args, "format", "markdown") in ("json", "markdown") else "markdown")
    if getattr(args, "output", None):
        from .output import write_output

        try:
            write_output(args.output, text, getattr(args, "output_root", None))
        except (OSError, ValueError) as error:
            print(f"error: {error}", file=sys.stderr)
            return 2
    else:
        print(text, end="")
    return 0 if data["ok"] else 1
