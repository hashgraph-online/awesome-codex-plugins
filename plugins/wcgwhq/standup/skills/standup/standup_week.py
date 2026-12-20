#!/usr/bin/env python3
"""Standup engine, a week, a month or a range: commits + Claude Code token usage for one ISO week.

A thin *weekly* wrapper around the EOD engine. It does two things the daily
engine doesn't:

1. Computes the current week's **Monday -> Sunday** window deterministically
   (real system date, no LLM date math), with an optional ``--week-offset`` so
   "last week" is ``--week-offset -1``.
2. Adds a **per-day commit breakdown**, derived from the single weekly commit
   list, so the recap can show what shipped on which day without extra git or
   transcript reads.

Everything else — commit collection, token attribution by worktree+branch+day,
the editable pricing table, and the shared ``units.json`` — is imported from
``standup.py`` so the two reviews never drift apart.

Cost is an ESTIMATE from the same editable price table and is labelled as such —
never quote it as billed cost.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

# Reuse the day engine as the single source of truth for collection, pricing and unit
# resolution (incl. the shared ~/.claude/standup/units.json). It is the file next to this one.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

try:
    from standup import (  # noqa: E402
        codex_unread,
        resolve_unit,
        parse_day,
        load_pricing,
        collect_commits,
        collect_agents,
        read_all_logs,
        meanwhile,
        CHANGES,
        summarize_tokens,
        summarize_groups,
        human,
        sources_note,
        render_commit,
        commits_header,
        render_agent_prs,
        add_agent_prs,
        render_token_block,
        render_personal,
        render_sessions,
        render_groups,
        summarize_activity,
        collect_worked_on,
        worked_on_agents,
        render_worked_on,
        render_activity,
        collect_hours,
    )
except Exception as exc:  # pragma: no cover - import guard
    sys.exit(
        "standup: could not import the engine (standup.py) from "
        f"{_HERE}: {exc}"
    )


# ------------------------------ week window -------------------------------- #


def week_bounds(today: dt.date, offset: int) -> tuple[dt.date, dt.date]:
    """Monday -> Sunday for the week containing ``today``, shifted by ``offset`` weeks.

    weekday(): Monday == 0 ... Sunday == 6. So ``today - weekday`` is this week's
    Monday; +6 days is Sunday. ``offset`` shifts whole weeks (-1 == last week).
    """
    monday = today - dt.timedelta(days=today.weekday()) + dt.timedelta(weeks=offset)
    sunday = monday + dt.timedelta(days=6)
    return monday, sunday


def month_bounds(today: dt.date, value: str) -> tuple[dt.date, dt.date]:
    """First -> last day of a month. ``value`` is "this", "last" or "YYYY-MM"."""
    if value == "this":
        year, month = today.year, today.month
    elif value == "last":
        year, month = (today.year, today.month - 1) if today.month > 1 else (today.year - 1, 12)
    else:
        try:
            year, month = (int(x) for x in value.split("-"))
            dt.date(year, month, 1)
        except ValueError:
            sys.exit(f"--month {value!r} is not a month. Write it as YYYY-MM, e.g. "
                     f"{today:%Y-%m}, or use 'this' or 'last'.")
    first = dt.date(year, month, 1)
    return first, (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


def group_commits_by_day(commits: list[dict], start: dt.date, end: dt.date) -> dict:
    """Bucket the weekly commit list by ISO date, with every day present (even empty)."""
    days: dict[str, list[dict]] = {}
    cur = start
    while cur <= end:
        days[cur.isoformat()] = []
        cur += dt.timedelta(days=1)
    for c in commits:
        day = (c.get("date") or "")[:10]
        if day in days:
            days[day].append(c)
    return days


# ------------------------------- rendering --------------------------------- #


def render_text(report: dict) -> str:
    u, w = report["unit"], report["window"]
    lines = []
    lines.append("=" * 64)
    week_long = w["kind"] == "week"
    lines.append({"week": f"STANDUP  (week {w['week']}, {w['year']})",
                  "month": f"MONTH REVIEW  ({w['label']})",
                  "range": f"RANGE REVIEW  ({w['days']} days)"}[w["kind"]])
    scope = f"branch={u['branch'] or '(all)'}  author={u['author'] or '(all)'}"
    lines.append(f"  worktree: {u['path']}")
    lines.append(f"  {scope}")
    lines.append(f"  window:   {w['start']} -> {w['end']}" + ("  (Mon -> Sun)" if week_long else ""))
    lines.append("=" * 64)

    commits = report["commits"]
    lines.append("\n" + commits_header(commits) + "  by day")
    lines_week = None
    for day, day_commits in report["by_day"].items():
        # A week shows all seven days. A month or a range shows the days with commits,
        # under a heading for each ISO week.
        if not week_long:
            if not day_commits:
                continue
            week = dt.date.fromisoformat(day).isocalendar()[1]
            if week != lines_week:
                lines_week = week
                lines.append(f"\n  -- week {week} --")
        weekday = dt.date.fromisoformat(day).strftime("%a")
        lines.append(f"\n  {weekday} {day}  ({len(day_commits)})")
        for c in day_commits:
            time = (c.get("date") or "")[11:] or "--:--"
            repo = f"[{c['repo']}] " if c.get("repo") else ""
            if c.get("group"):
                repo = f"({c['group']}) {repo}"
            by = f"  [by {c['agent']}]" if c.get("by_agent") else ""
            lines.append(f"    {time}  {c['hash']}  {repo}{c['subject']}{by}")
        if not day_commits:
            lines.append("    (none)")
    if not commits:
        lines.append("  (none in window)")

    render_agent_prs(lines, report)
    render_token_block(lines, report["tokens"], "TOKENS", sources_note(report))
    render_activity(lines, report)
    render_worked_on(lines, report)
    render_groups(lines, report)
    render_sessions(lines, report)
    render_personal(lines, report)
    lines.append("=" * 64)
    if report.get("unread"):
        lines += ["", f"Left out: {report['unread']['left_out']} To read them: {report['unread']['install']}"]
    return "\n".join(lines)


# --------------------------------- main ------------------------------------ #


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Standup: commits + token usage for one ISO week (Mon -> Sun)."
    )
    p.add_argument("--unit", help="named work unit from units.json (shared with the day report)")
    p.add_argument("--path", help="worktree path (default: cwd)")
    p.add_argument("--branch", help="git branch (default: current)")
    p.add_argument("--author", help="commit/author filter email (default: git config user.email)")
    p.add_argument("--week-offset", type=int, default=0,
                   help="whole-week shift: 0=current week, -1=last week, etc.")
    p.add_argument("--month", nargs="?", const="this", metavar="YYYY-MM",
                   help="a whole calendar month instead of a week: YYYY-MM, 'this' (default) or 'last'")
    p.add_argument("--since", help="start of a custom range YYYY-MM-DD (use with --until)")
    p.add_argument("--until", help="end of a custom range YYYY-MM-DD (default: today)")
    p.add_argument("--all-branches", action="store_true", help="do not filter by branch")
    p.add_argument("--all-authors", action="store_true", help="do not filter commits by author")
    p.add_argument("--no-codex", action="store_true",
                   help="exclude Codex CLI token usage (Claude only)")
    p.add_argument("--no-grok", action="store_true",
                   help="exclude Grok CLI token usage")
    p.add_argument("--no-cowork", action="store_true",
                   help="exclude Claude Cowork (local agent mode) token usage")
    p.add_argument("--skip", metavar="AGENTS",
                   help="comma list of other agents to leave out: "
                        "gemini, opencode, cursor, antigravity")
    p.add_argument("--pricing", help="path to a pricing.json override")
    p.add_argument("--json", action="store_true", help="emit JSON instead of text")
    return p


def build_report(args, wrapped: bool = False) -> dict:
    """The report for the window `args` names. For Wrapped (standup_wrapped.py) it
    adds `asks`, the counts of every prompt and reply in the window, and leaves out
    the pull requests, so it never asks GitHub."""
    unit = resolve_unit(args)
    today = dt.date.today()
    if args.since or args.until:
        if args.month or args.week_offset:
            sys.exit("Pick one window: --since/--until, --month or --week-offset.")
        if not args.since:
            sys.exit("--until needs --since: the range has to start somewhere.")
        kind = "range"
        start, end = parse_day(args.since, "--since"), parse_day(args.until, "--until") if args.until else today
        if start > end:
            sys.exit(f"--since {start} is after --until {end}. Swap them.")
    elif args.month:
        if args.week_offset:
            sys.exit("Pick one window: --month or --week-offset.")
        kind = "month"
        start, end = month_bounds(today, args.month)
    else:
        kind = "week"
        start, end = week_bounds(today, args.week_offset)
    pricing = load_pricing(args.pricing)

    # git and the conversations are read by other processes, while this one counts the tokens.
    git = meanwhile("git", args, start, end)
    read_all_logs(start, args)
    worked = meanwhile("worked_on", args, start, end)
    agents = collect_agents(unit, start, end, args)
    try:
        (commits, personal_commits), changes = git.result()
        CHANGES.update(((repo, start, end), c) for repo, c in changes.items())
    except Exception:  # no other process here, or it failed: do it here
        commits, personal_commits = collect_commits(unit, start, end)
    by_day = group_commits_by_day(commits, start, end)
    work_bm, personal_bm = agents["split"]
    tokens, by_group = summarize_groups(unit, work_bm, commits, pricing)
    personal_tokens = summarize_tokens(personal_bm, pricing) if personal_bm else None

    iso_year, iso_week, _ = start.isocalendar()
    report = {
        "unit": unit,
        "window": {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "week": iso_week,
            "year": iso_year,
            "kind": kind,
            "label": f"{start:%B %Y}" if kind == "month" else None,
            "days": (end - start).days + 1,
            # Days after today are in the window but have not happened yet.
            "complete": end <= today,
        },
        "commits": commits,
        "personal_commits": personal_commits,
        "by_day": by_day,
        "tokens": tokens,
        "personal_tokens": personal_tokens,
        "includes_codex": not args.no_codex,
        "includes_grok": not args.no_grok,
        "includes_cowork": not args.no_cowork,
        "includes_other": agents["includes_other"],
        # Sources that actually put tokens in this report (the includes_* flags
        # only say which were looked at), and those whose tokens are estimated.
        "contributed": agents["contributed"],
        "estimated": agents["estimated"],
        "sessions": agents["sessions"],
        "activity": summarize_activity(unit, commits, personal_commits, start, end),
    }
    try:
        found = worked.result()
    except Exception:  # no other process here, or it failed: do it here
        found = collect_worked_on(unit, start, end, worked_on_agents(args))
    report["worked_on"], report["worked_on_trimmed"], asks = found
    if wrapped:
        report["asks"] = asks
        report["claude_tokens"] = summarize_tokens(agents["claude_work_bm"], pricing)
        # What each agent's logged work cost, to price the prompts whose logs are gone.
        report["agent_cost"] = {agent: summarize_tokens(bm, pricing)["cost_usd_estimate"]
                                for agent, bm in agents["by_agent"].items() if bm}
    else:
        add_agent_prs(report, unit, start, end)
    if by_group:
        report["by_group"] = by_group
    unread = None if args.no_codex else codex_unread()
    if unread:
        report["unread"] = unread
    if args.json:
        report["hours"] = collect_hours(unit, start, end, commits, agents["turns"],
                                        not args.no_codex, not args.no_cowork)
    return report


def main() -> None:
    args = parser().parse_args()
    report = build_report(args)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text(report))


if __name__ == "__main__":
    main()
