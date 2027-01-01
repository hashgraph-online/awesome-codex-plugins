#!/usr/bin/env python3
"""Count words per Markdown section and check them against venue limits.

Venue word limits change. This script does not know any of them: pass the limits
you copied from the current author instructions, either on the command line or in a
JSON file. It counts words the same way every time so a draft can be checked
repeatedly without hand counting.

Counting rules (stated in the JSON output):
  * YAML front matter, fenced code blocks, HTML comments and image lines are skipped.
  * Link targets and pandoc citation keys ([@key]) are not counted; link text is.
  * Figure/table caption lines ("Figure 1:", "Fig. 2.", "Table 3 -") are counted
    separately and excluded from totals when --exclude-captions is given.
  * A section is a heading plus everything until the next heading of the same or
    higher level, so a level-1 section includes its subsections.

Usage:
    python section_budget.py draft.md --max-total 3000 --section "Abstract<=150" \
        --exclude References --exclude-captions --require Introduction --json
    python section_budget.py draft.md --limits limits.json --json

limits.json:
    {"total": {"min": 750, "max": 1750}, "sections": {"Summary": {"max": 250}},
     "exclude": ["References"], "exclude_captions": true, "require": ["Summary"]}

Exit codes: 0 = all limits met, 1 = a limit or required section failed,
2 = usage or input error. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
CAPTION = re.compile(r"^\s*(\*\*|_)?(figure|fig\.|table|supplementary (figure|table))\s*[A-Z]?\d+[a-z]?\s*[.:|\-\u2013\u2014]",
                     re.IGNORECASE)
WORD = re.compile(r"[0-9A-Za-z\u00C0-\u024F][0-9A-Za-z\u00C0-\u024F'\u2019\-]*")
SECTION_RULE = re.compile(r"^(?P<name>.+?)\s*(?P<op><=|>=)\s*(?P<n>\d+)$")


def norm(name: str) -> str:
    """Normalize a heading for matching: drop numbering, punctuation case and spacing."""
    name = re.sub(r"^\s*(\d+(\.\d+)*|[IVXLC]+)[.)]?\s+", "", name.strip())
    return re.sub(r"\s+", " ", name.strip(" :.*_`").lower())


def clean(line: str) -> str:
    """Remove markup that should not count as words."""
    line = re.sub(r"\[@[^\]]*\]", " ", line)          # pandoc citations
    line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)  # links: keep text
    line = re.sub(r"<[^>]+>", " ", line)               # inline html
    line = re.sub(r"`[^`]*`", lambda m: m.group(0).strip("`"), line)
    return line


def count_words(text: str) -> int:
    """Count word tokens."""
    return len(WORD.findall(text))


def parse(text: str) -> tuple[list[dict], int]:
    """Split Markdown into heading blocks. Returns blocks and the caption word count."""
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() in ("---", "..."):
                lines = lines[i + 1:]
                break
    blocks = [{"heading": "(before first heading)", "level": 0, "body": 0, "captions": 0}]
    in_fence = in_comment = False
    caption_words = 0
    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if in_comment or stripped.startswith("<!--"):
            in_comment = "-->" not in stripped
            continue
        m = HEADING.match(raw)
        if m:
            # Heading words count toward the section: journals count them in the word limit.
            blocks.append({"heading": m.group(2).strip(), "level": len(m.group(1)), "body": count_words(clean(m.group(2))),
                           "captions": 0})
            continue
        if stripped.startswith("!["):
            continue
        words = count_words(clean(raw))
        if CAPTION.match(stripped):
            blocks[-1]["captions"] += words
            caption_words += words
        else:
            blocks[-1]["body"] += words
    if blocks[0]["body"] == 0 and blocks[0]["captions"] == 0:
        blocks = blocks[1:]
    return blocks, caption_words


def sections(blocks: list[dict], include_captions: bool) -> list[dict]:
    """Aggregate each heading with its subsections."""
    out = []
    for i, b in enumerate(blocks):
        own = b["body"] + (b["captions"] if include_captions else 0)
        total = own
        for later in blocks[i + 1:]:
            if b["level"] and later["level"] <= b["level"]:
                break
            if not b["level"]:
                break
            total += later["body"] + (later["captions"] if include_captions else 0)
        out.append({"heading": b["heading"], "key": norm(b["heading"]), "level": b["level"],
                    "words_own": own, "words": total, "caption_words": b["captions"]})
    return out


def load_limits(args: argparse.Namespace) -> dict:
    """Merge --limits JSON with command-line rules."""
    limits: dict = {"total": {}, "sections": {}, "exclude": [], "require": [], "exclude_captions": False}
    if args.limits:
        try:
            data = json.loads(Path(args.limits).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(f"error: cannot read limits file: {exc}")
        if not isinstance(data, dict):
            raise SystemExit("error: limits file must be a JSON object")
        for key in ("total", "sections"):
            limits[key].update(data.get(key) or {})
        limits["exclude"] += list(data.get("exclude") or [])
        limits["require"] += list(data.get("require") or [])
        limits["exclude_captions"] = bool(data.get("exclude_captions", False))
    if args.max_total is not None:
        limits["total"]["max"] = args.max_total
    if args.min_total is not None:
        limits["total"]["min"] = args.min_total
    for rule in args.section or []:
        m = SECTION_RULE.match(rule.strip())
        if not m:
            raise SystemExit(f"error: --section must look like 'Abstract<=150', got {rule!r}")
        key = "max" if m.group("op") == "<=" else "min"
        limits["sections"].setdefault(m.group("name"), {})[key] = int(m.group("n"))
    limits["exclude"] += args.exclude or []
    limits["require"] += args.require or []
    limits["exclude_captions"] = limits["exclude_captions"] or args.exclude_captions
    return limits


def check(text: str, limits: dict) -> dict:
    """Run every check and build the report."""
    blocks, caption_words = parse(text)
    secs = sections(blocks, include_captions=not limits["exclude_captions"])
    excluded = {norm(e) for e in limits["exclude"]}
    findings = []
    counted = 0
    skip_level = None
    for s in secs:
        if skip_level is not None and s["level"] > skip_level:
            s["excluded"] = True
            continue
        skip_level = None
        if s["key"] in excluded:
            s["excluded"] = True
            skip_level = s["level"] or None
            continue
        s["excluded"] = False
        counted += s["words_own"]
    by_key: dict[str, dict] = {}
    for s in secs:
        by_key.setdefault(s["key"], s)
    for name in limits["require"]:
        if norm(name) not in by_key:
            findings.append({"code": "missing-section", "section": name,
                             "message": f"required heading '{name}' not found"})
    for name, rule in limits["sections"].items():
        s = by_key.get(norm(name))
        if s is None:
            findings.append({"code": "limit-section-missing", "section": name,
                             "message": f"a limit is set for '{name}' but no such heading exists"})
            continue
        if "max" in rule and s["words"] > int(rule["max"]):
            findings.append({"code": "section-over", "section": name, "words": s["words"], "max": int(rule["max"]),
                             "message": f"'{name}' has {s['words']} words, limit {rule['max']}"})
        if "min" in rule and s["words"] < int(rule["min"]):
            findings.append({"code": "section-under", "section": name, "words": s["words"], "min": int(rule["min"]),
                             "message": f"'{name}' has {s['words']} words, minimum {rule['min']}"})
    total = limits["total"]
    if "max" in total and counted > int(total["max"]):
        findings.append({"code": "total-over", "words": counted, "max": int(total["max"]),
                         "message": f"counted text has {counted} words, limit {total['max']}"})
    if "min" in total and counted < int(total["min"]):
        findings.append({"code": "total-under", "words": counted, "min": int(total["min"]),
                         "message": f"counted text has {counted} words, minimum {total['min']}"})
    return {
        "tool": "section_budget",
        "status": "fail" if findings else "pass",
        "total_words_counted": counted,
        "caption_words": caption_words,
        "rules": {"exclude": limits["exclude"], "exclude_captions": limits["exclude_captions"],
                  "total": total, "sections": limits["sections"], "require": limits["require"]},
        "sections": [{k: s[k] for k in ("heading", "level", "words", "words_own", "caption_words", "excluded")}
                     for s in secs],
        "findings": findings,
        "note": "Word counts approximate a word processor; the venue's own counting rule decides borderline cases.",
    }


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manuscript", help="Markdown or plain-text manuscript")
    ap.add_argument("--limits", help="JSON file with total/sections/exclude/require rules")
    ap.add_argument("--max-total", type=int, help="maximum counted words")
    ap.add_argument("--min-total", type=int, help="minimum counted words")
    ap.add_argument("--section", action="append", help="per-section rule such as 'Abstract<=150' (repeatable)")
    ap.add_argument("--exclude", action="append", help="heading to leave out of the total (repeatable)")
    ap.add_argument("--require", action="append", help="heading that must exist (repeatable)")
    ap.add_argument("--exclude-captions", action="store_true", help="leave figure/table captions out of totals")
    ap.add_argument("--json", action="store_true", help="print the JSON report")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    path = Path(args.manuscript)
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        limits = load_limits(args)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2
    report = check(text, limits)
    report["file"] = str(path)
    report["sha256"] = hashlib.sha256(raw).hexdigest()
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {report['total_words_counted']} counted words in {path}")
        for s in report["sections"]:
            mark = " (excluded)" if s["excluded"] else ""
            print(f"  {'#' * max(s['level'], 1)} {s['heading']}: {s['words']}{mark}")
        for f in report["findings"]:
            print(f"  [{f['code']}] {f['message']}")
    return 1 if report["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
