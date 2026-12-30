"""Gate G1: check that requirements.yaml is sourced, quoted and current before any drafting.

Every numeric limit must carry a source ID, a verbatim quote and a locator. A limit that
could not be checked must have `status: unverified` and NO number. Saved source files are
hashed and compared with the recorded sha256. The deadline must not have passed.

Usage:
    python scripts/validate_requirements.py requirements.yaml
    python scripts/validate_requirements.py requirements.yaml --root . --today 2026-12-18 --json
    python scripts/validate_requirements.py requirements.yaml --strict   # warnings fail too

Exit codes: 0 = pass, 1 = check failed, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
from pathlib import Path

from _common import EXIT_FAIL, EXIT_OK, as_date, emit, load_data, setup_console, usage_error

UNITS = {"pages", "words", "characters", "lines", "sentences", "items"}
AI_MODES = {"assist", "draft-allowed", "unknown"}
STAGES = {"loi", "pre-proposal", "full", "resubmission", "renewal", "revision", "white-paper", "invited"}
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
                9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 15: "fifteen", 20: "twenty",
                25: "twenty-five", 30: "thirty", 40: "forty"}


def _quote_has_number(quote: str, value) -> bool:
    """True if the verbatim quote contains the limit as digits (with or without thousands separators) or a word."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return False
    digits = re.sub(r"[,\u202f\u00a0 ](?=\d{3}\b)", "", quote)
    text = f"{int(num)}" if num == int(num) else f"{num}"
    if re.search(rf"(?<![\d.]){re.escape(text)}(?![\d])", digits):
        return True
    word = NUMBER_WORDS.get(int(num)) if num == int(num) else None
    return bool(word and re.search(rf"\b{word}\b", quote, re.I))


class Report:
    def __init__(self, strict: bool):
        self.items: list[dict] = []
        self.strict = strict

    def add(self, level: str, where: str, msg: str) -> None:
        self.items.append({"level": level, "where": where, "message": msg})

    @property
    def failed(self) -> bool:
        return any(i["level"] == "error" or (self.strict and i["level"] == "warning") for i in self.items)


def check_target(req: dict, rep: Report, today: dt.date) -> None:
    t = req.get("target")
    if not isinstance(t, dict):
        rep.add("error", "target", "missing 'target' mapping (funder, programme, call_id, stage, deadline)")
        return
    for key in ("funder", "call_id", "stage"):
        if not t.get(key):
            rep.add("error", f"target.{key}", "required (use call_id: none for open/unsolicited proposals)")
    if t.get("stage") and str(t["stage"]) not in STAGES:
        rep.add("warning", "target.stage", f"unknown stage '{t['stage']}' (expected one of {sorted(STAGES)})")
    deadline = as_date(t.get("deadline"))
    if t.get("deadline") in (None, "", "unknown"):
        rep.add("warning", "target.deadline", "no deadline recorded; get it from the call and its time zone")
    elif deadline is None:
        rep.add("error", "target.deadline", f"not an ISO date: {t.get('deadline')!r}")
    elif deadline < today:
        rep.add("error", "target.deadline", f"deadline {deadline} has passed (today {today}); find the next cycle")


def check_sources(req: dict, rep: Report, root: Path, today: dt.date, max_age: int) -> set[str]:
    ids: set[str] = set()
    sources = req.get("sources") or []
    if not sources:
        rep.add("error", "sources", "no sources: fetch the call and the agency guide and record them")
    for i, s in enumerate(sources):
        where = f"sources[{i}]"
        if not isinstance(s, dict) or not s.get("id"):
            rep.add("error", where, "each source needs an id")
            continue
        sid = str(s["id"])
        where = f"sources.{sid}"
        if sid in ids:
            rep.add("error", where, "duplicate source id")
        ids.add(sid)
        if not str(s.get("url", "")).startswith(("http://", "https://")):
            rep.add("error", where, "url must be the http(s) address the file was fetched from")
        got = as_date(s.get("retrieved"))
        if got is None:
            rep.add("error", where, "retrieved must be an ISO date (YYYY-MM-DD)")
        elif got > today:
            rep.add("error", where, f"retrieved date {got} is in the future")
        elif (today - got).days > max_age:
            rep.add("warning", where, f"retrieved {(today - got).days} days ago; re-fetch (max {max_age})")
        sha = str(s.get("sha256") or "")
        if s.get("path"):
            f = root / str(s["path"])
            if not f.is_file():
                rep.add("error", where, f"saved copy not found: {f}")
            else:
                actual = hashlib.sha256(f.read_bytes()).hexdigest()
                if not sha:
                    rep.add("warning", where, f"no sha256 recorded; actual is {actual}")
                elif sha.lower() != actual:
                    rep.add("error", where, "sha256 does not match the saved file (source changed or wrong file)")
        elif not re.fullmatch(r"[0-9a-fA-F]{64}", sha):
            rep.add("warning", where, "no saved copy (path) and no sha256; save the fetched page under sources/")
    return ids


def _check_quote(obj: dict, where: str, ids: set[str], rep: Report) -> None:
    if str(obj.get("source", "")) not in ids:
        rep.add("error", where, f"source '{obj.get('source')}' is not a recorded source id")
    if not str(obj.get("quote", "")).strip():
        rep.add("error", where, "verbatim quote from the source is required")


def check_sections(req: dict, rep: Report, ids: set[str]) -> None:
    sections = req.get("sections") or []
    if not sections:
        rep.add("error", "sections", "no sections listed; copy the required sections from the call")
    seen = set()
    for i, s in enumerate(sections):
        where = f"sections[{i}]"
        if not isinstance(s, dict) or not s.get("id") or not s.get("title"):
            rep.add("error", where, "each section needs id and title (title = exact heading in the draft)")
            continue
        where = f"sections.{s['id']}"
        if s["id"] in seen:
            rep.add("error", where, "duplicate section id")
        seen.add(s["id"])
        status = str(s.get("status", "verified"))
        limit = s.get("limit")
        value = limit.get("value") if isinstance(limit, dict) else limit
        if status == "unverified":
            if value not in (None, "", "UNVERIFIED"):
                rep.add("error", where, "status unverified but a number is given; remove it (never fill from memory)")
            if not s.get("reason"):
                rep.add("warning", where, "unverified section should say why (reason:)")
            continue
        if status not in ("verified", "not-applicable"):
            rep.add("error", where, f"status must be verified, unverified or not-applicable, got '{status}'")
        if limit is None:
            if s.get("source"):
                _check_quote(s, where, ids, rep)
            continue
        if not isinstance(limit, dict):
            rep.add("error", where, "limit must be a mapping {value, unit}")
            continue
        if not isinstance(value, (int, float)) or value <= 0:
            rep.add("error", where, f"limit.value must be a positive number, got {value!r}")
        if limit.get("unit") not in UNITS:
            rep.add("error", where, f"limit.unit must be one of {sorted(UNITS)}")
        _check_quote(s, where, ids, rep)
        if not s.get("locator"):
            rep.add("warning", where, "add a locator (section/page/table of the source) for the quote")
        if s.get("quote") and isinstance(value, (int, float)) and not _quote_has_number(str(s["quote"]), value):
            rep.add("error", where, f"quote does not contain the limit {value}; quote the sentence that states it")


def check_policy_and_criteria(req: dict, rep: Report, ids: set[str]) -> None:
    ai = req.get("ai_policy")
    if not isinstance(ai, dict) or ai.get("mode") not in AI_MODES:
        rep.add("error", "ai_policy", f"ai_policy.mode is required: one of {sorted(AI_MODES)}")
    elif ai["mode"] != "unknown":
        _check_quote(ai, "ai_policy", ids, rep)
    else:
        rep.add("warning", "ai_policy", "AI-use policy unknown: work in assist mode until it is found")
    crit = req.get("criteria") or []
    if not crit:
        rep.add("error", "criteria", "no review criteria; copy them from the call (they drive criteria_matrix.py)")
    for i, c in enumerate(crit):
        if not isinstance(c, dict) or not c.get("id") or not c.get("name"):
            rep.add("error", f"criteria[{i}]", "each criterion needs id and name")
            continue
        if str(c.get("status", "verified")) != "unverified":
            _check_quote(c, f"criteria.{c['id']}", ids, rep)


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("requirements", help="requirements.yaml (or .json)")
    ap.add_argument("--root", default=None, help="directory that source paths are relative to (default: file's dir)")
    ap.add_argument("--today", default=None, help="override today's date (YYYY-MM-DD), for tests")
    ap.add_argument("--max-age-days", type=int, default=90, help="warn when a source is older (default 90)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    today = as_date(args.today) if args.today else dt.date.today()
    if today is None:
        usage_error("--today must be YYYY-MM-DD")
    req = load_data(args.requirements)
    if not isinstance(req, dict):
        usage_error("requirements file must be a mapping at the top level")
    root = Path(args.root) if args.root else Path(args.requirements).resolve().parent
    rep = Report(args.strict)
    check_target(req, rep, today)
    ids = check_sources(req, rep, root, today, args.max_age_days)
    check_sections(req, rep, ids)
    check_policy_and_criteria(req, rep, ids)
    unverified = [s.get("id") for s in req.get("sections") or [] if isinstance(s, dict) and s.get("status") == "unverified"]
    result = {"pass": not rep.failed, "unverified_sections": unverified, "findings": rep.items}
    lines = [f"{i['level'].upper():8} {i['where']}: {i['message']}" for i in rep.items]
    lines.append(f"unverified sections: {', '.join(map(str, unverified)) or 'none'}")
    lines.append("PASS" if result["pass"] else "FAIL")
    emit(result, args.json, lines)
    return EXIT_FAIL if rep.failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
