"""Command-line orchestration for the ActivityWatch report skill."""

import argparse
import datetime as dt
import math
import sys

from .intervals import resolve_timezone
from .models import DEFAULT_BROWSER_THRESHOLD
from .render import render_table
from .reports import filter_browser_pages, summarize_period
from .source import API, ActivityWatchUnavailable, fetch_events


def nonnegative_finite_float(value):
    try:
        parsed = float(value)
    except (TypeError, ValueError) as error:
        raise argparse.ArgumentTypeError(
            "must be a finite non-negative number"
        ) from error
    if not math.isfinite(parsed) or parsed < 0:
        raise argparse.ArgumentTypeError("must be a finite non-negative number")
    return parsed


def build_parser():
    parser = argparse.ArgumentParser(
        description="Summarize local ActivityWatch foreground and AFK events.",
        epilog=(
            "Quick start: --welcome (onboarding card) · --doctor (self-check) · "
            "--review --date today (daily review) · --review --period week (weekly review)"
        ),
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--date", help="Local date in YYYY-MM-DD format or 'today'")
    group.add_argument(
        "--start", help="Inclusive local start date in YYYY-MM-DD format"
    )
    group.add_argument("--period", choices=["week", "last-week", "month", "last-month"])
    parser.add_argument(
        "--history",
        action="store_true",
        help="Include project origin in a review range",
    )
    parser.add_argument(
        "--old-host",
        action="append",
        default=[],
        help="Previous hostname of this device",
    )
    parser.add_argument("--end", help="Inclusive local end date; required with --start")
    parser.add_argument(
        "--timezone",
        help="IANA timezone name; defaults to the configured timezone, then the OS timezone",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown", "tsv", "csv"),
        default="markdown",
        help="Output format; Markdown is the default and TSV is suitable for spreadsheets",
    )
    parser.add_argument(
        "--table",
        choices=(
            "report",
            "summary",
            "daily",
            "categories",
            "apps",
            "browser",
            "timeline",
        ),
        default="report",
        help="Table to render; report produces the complete Markdown report",
    )
    parser.add_argument(
        "--min-tab-seconds",
        type=nonnegative_finite_float,
        default=DEFAULT_BROWSER_THRESHOLD,
        help="Display browser pages at or above this foreground duration; default 120",
    )
    parser.add_argument(
        "--output", help="Optional UTF-8 file path; otherwise write to standard output"
    )
    parser.add_argument(
        "--output-root",
        action="append",
        default=[],
        help="Authorized directory for --output (repeatable; default: current directory)",
    )
    parser.add_argument(
        "--review", action="store_true", help="Local daily or calendar review"
    )
    parser.add_argument("--include-titles", action="store_true",
                        help="Include untrusted window titles in local browser/timeline reports only with permission")
    parser.add_argument("--screen-time", help="Daily app totals in JSON or CSV")
    parser.add_argument(
        "--evidence", help="Timestamped output summaries in JSON or CSV"
    )
    parser.add_argument("--config", help="Review deny lists in JSON")
    parser.add_argument(
        "--project",
        action="append",
        default=[],
        help="Authorized project directory (repeatable)",
    )
    parser.add_argument(
        "--project-root",
        action="append",
        default=[],
        help="Root directory that every --project path must stay inside (repeatable; default: current directory)",
    )
    parser.add_argument(
        "--codex-sessions", help="Authorized Codex sessions root for listed projects"
    )
    parser.add_argument(
        "--session-index",
        help="Optional local Codex thread index for exact title matching",
    )
    parser.add_argument("--keyword", help="Literal title query with --history")
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Check ActivityWatch installation, buckets and freshness; local read-only",
    )
    parser.add_argument(
        "--trial",
        action="store_true",
        help="Pre-install trial from macOS Screen Time app usage; read-only, app level only",
    )
    parser.add_argument(
        "--welcome",
        action="store_true",
        help="Print the first-run onboarding card (what it does, how to start, what to ask)",
    )
    parser.add_argument(
        "--lang",
        choices=("zh", "en"),
        help="Language for --welcome (default zh)",
    )
    return parser


def parse_day(text):
    try:
        return dt.date.fromisoformat(text)
    except ValueError as error:
        raise ValueError(
            f"日期格式应为 YYYY-MM-DD（如 2026-12-17），或 today：{text}"
        ) from error


def date_range(args, timezone):
    if args.start:
        if not args.end:
            raise ValueError("--end is required with --start")
        start_day = parse_day(args.start)
        end_day = parse_day(args.end)
    else:
        start_day = (
            dt.datetime.now(timezone).date()
            if args.date in (None, "today")
            else parse_day(args.date)
        )
        end_day = start_day
    if end_day < start_day:
        raise ValueError("--end must not precede --start")
    return start_day, end_day


def _write_result(result, output_path, roots=None):
    if output_path:
        from .output import write_output

        write_output(output_path, result, roots)
    else:
        print(result, end="" if result.endswith("\n") else "\n")


def main(argv=None, *, on_report=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.doctor:
        from .doctor import run as run_doctor

        return run_doctor(args)
    if args.trial:
        from .trial import run as run_trial

        return run_trial(args)
    if args.welcome:
        from .welcome import run as run_welcome

        return run_welcome(args)
    try:
        from .keywords import configuration

        if args.keyword is not None:
            if not args.history:
                parser.error("--keyword requires --history")
            args.review = True
        args.review_config = (
            configuration(args) if args.review or not args.config else {}
        )
        preferred = args.review_config.pop("timezone", None)
        if preferred is not None and not isinstance(preferred, str):
            raise ValueError("配置里的 timezone 必须是 IANA 时区名（如 Asia/Shanghai）")
        timezone, timezone_name = resolve_timezone(args.timezone or preferred)
        start_day, end_day = date_range(args, timezone)
    except (ValueError, TypeError, OSError, OverflowError) as error:
        parser.error(str(error))

    local_start = dt.datetime.combine(start_day, dt.time.min, timezone)
    local_end = dt.datetime.combine(
        end_day + dt.timedelta(days=1), dt.time.min, timezone
    )
    if args.review:
        from .periods import calendar_range, period_report, render_period
        from .review import build_review, render_review

        if (
            args.table != "report"
            or args.format not in ("json", "markdown")
            or (args.end and not args.start)
        ):
            parser.error(
                "--review needs a Markdown or JSON report and a valid date or range"
            )
        try:
            now = dt.datetime.now(timezone)
            if args.period:
                first, last = calendar_range(args.period, now.date())
                local_start = dt.datetime.combine(first, dt.time.min, timezone)
                local_end = dt.datetime.combine(
                    last + dt.timedelta(days=1), dt.time.min, timezone
                )
            if local_start >= now or local_end.date() > now.date() + dt.timedelta(
                days=1
            ):
                raise ValueError("不能复盘未来的日期：请换成今天或更早的日期（今天只统计到当前时刻）")
            local_end = min(local_end, now)
            if args.keyword is not None:
                from .keywords import history

                result = history(args, local_start, local_end, timezone_name)
            elif args.start or args.period:
                report = period_report(args, local_start, local_end, timezone_name)
                result = render_period(report, args.format)
            else:
                if args.history:
                    raise ValueError("--history needs --start/--end or --period")
                result = render_review(
                    build_review(args, local_start, local_end, timezone_name),
                    args.format,
                )
            _write_result(result, args.output, args.output_root)
        except (ValueError, TypeError, OSError, OverflowError) as error:
            parser.error(str(error))
        return 0
    if (
        args.project
        or args.project_root
        or args.history
        or args.period
        or args.old_host
        or args.codex_sessions
        or args.session_index
        or any(
            option is not None
            for option in (args.screen_time, args.evidence, args.config)
        )
    ):
        parser.error("Review inputs require --review")
    try:
        window_events, afk_events = fetch_events(local_start, local_end, API)
    except ActivityWatchUnavailable as error:
        summary = {
            "available": False,
            "reason": str(error),
            "source": "ActivityWatch",
            "timezone": timezone_name,
            "range_start": local_start.isoformat(),
            "range_end": local_end.isoformat(),
        }
        try:
            _write_result(render_table(summary, args.format, args.table), args.output, args.output_root)
        except (OSError, ValueError) as output_error:
            parser.error(str(output_error))
        return 1

    from .review import _policy

    allowed = _policy({k: v for k, v in args.review_config.items() if k in ("deny_apps", "deny_domains")})
    window_events = [e for e in window_events if allowed(e.get("data", {}))]
    summary = summarize_period(
        window_events,
        afk_events,
        local_start,
        local_end,
        timezone,
        timezone_name,
    )
    summary["available"] = True
    summary["days"] = []
    day = start_day
    while day <= end_day:
        day_start = dt.datetime.combine(day, dt.time.min, timezone)
        day_end = dt.datetime.combine(day + dt.timedelta(days=1), dt.time.min, timezone)
        summary["days"].append(
            summarize_period(
                window_events,
                afk_events,
                day_start,
                day_end,
                timezone,
                timezone_name,
            )
        )
        day += dt.timedelta(days=1)

    filter_browser_pages(summary, args.min_tab_seconds)
    try:
        rendered = render_table(
            summary, args.format, args.table, include_titles=args.include_titles
        )
        _write_result(rendered, args.output, args.output_root)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if on_report is not None and summary["coverage_seconds"] > 0:
        on_report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
