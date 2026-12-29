"""Gate G5: count each draft section against the limits in requirements.yaml.

Units: words, characters (with or without spaces), sentences, lines and pages. Lines and
pages cannot be measured from text; they are ESTIMATED from a declared density that you must
pass (--chars-per-line, --words-per-page). Estimates are labelled "approximate" and the
assumption is printed. Render the real PDF in the funder's template before submission.

Draft sections are found by Markdown heading text equal to the section `title` in
requirements.yaml (case-insensitive). A section may also be its own file: --file ID=path.

Usage:
    python scripts/check_limits.py draft.md --req requirements.yaml
    python scripts/check_limits.py draft.md --req requirements.yaml --words-per-page 500 --json
    python scripts/check_limits.py aims.md --req requirements.yaml --only specific_aims --file specific_aims=aims.md \
        --words-per-page 550 --extra-pages specific_aims=0.25

Exit codes: 0 = every checked section within limit, 1 = a limit is exceeded or a required
section is missing, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import re

from _common import (EXIT_FAIL, EXIT_OK, emit, load_data, read_text, section_text, setup_console, split_sections,
                     usage_error)

NEAR = 0.9


def plain(md: str) -> str:
    """Strip Markdown syntax that is not printed text."""
    t = re.sub(r"<!--.*?-->", " ", md, flags=re.S)
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^\s{0,3}#{1,6}\s+", "", t, flags=re.M)
    t = re.sub(r"^\s*([-*+]|\d+[.)])\s+", "", t, flags=re.M)
    t = re.sub(r"^\s*\|?[-:| ]+\|?\s*$", "", t, flags=re.M)
    t = t.replace("|", " ")
    t = re.sub(r"(\*\*|__|\*|_|`)", "", t)
    return t


def count(text: str, unit: str, spec: dict, args) -> tuple[float, bool, str]:
    """Return (count, approximate?, assumption) for one unit."""
    p = plain(text)
    if spec.get("exclude_pattern"):
        p = "\n".join(ln for ln in p.splitlines() if not re.search(spec["exclude_pattern"], ln))
    words = len(re.findall(r"\S+", p))
    flat = re.sub(r"\s+", " ", p).strip()
    if unit == "words":
        return words, False, "words = whitespace-separated tokens after removing Markdown syntax"
    if unit == "characters":
        if spec.get("count") == "without_spaces":
            return len(re.sub(r"\s", "", flat)), False, "characters excluding all whitespace"
        return len(flat), False, "characters including spaces; line breaks counted as one space"
    if unit == "sentences":
        n = len([s for s in re.split(r"(?<=[.!?])\s+", flat) if re.search(r"\w", s)])
        return n, True, "sentences split at . ! ? followed by space (abbreviations may over-count)"
    if unit == "lines":
        if not args.chars_per_line:
            return -1, True, "needs --chars-per-line (measure from the funder's template)"
        paras = [x for x in re.split(r"\n\s*\n", p) if x.strip()]
        n = sum(max(1, -(-len(re.sub(r"\s+", " ", x).strip()) // args.chars_per_line)) for x in paras)
        return n, True, f"lines estimated at {args.chars_per_line} characters per line, each paragraph starts a line"
    if unit == "pages":
        if not (args.words_per_page or args.chars_per_page):
            return -1, True, "needs --words-per-page or --chars-per-page (measure a full page in the template)"
        base = words / args.words_per_page if args.words_per_page else len(flat) / args.chars_per_page
        extra = args.extra.get(spec["id"], 0.0)
        how = f"{args.words_per_page} words/page" if args.words_per_page else f"{args.chars_per_page} chars/page"
        return round(base + extra, 2), True, f"pages estimated at {how} + {extra} page(s) of figures/tables declared"
    if unit == "items":
        n = len(re.findall(r"^\s*([-*+]|\d+[.)])\s+", text, flags=re.M))
        return n, False, "items = Markdown list entries"
    raise ValueError(unit)


def parse_pairs(values: list[str], cast) -> dict:
    out = {}
    for v in values or []:
        k, sep, val = v.partition("=")
        if not sep:
            usage_error(f"expected ID=value, got {v!r}")
        try:
            out[k] = cast(val)
        except ValueError:
            usage_error(f"bad value in {v!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft", help="draft in Markdown or plain text")
    ap.add_argument("--req", required=True, help="requirements.yaml")
    ap.add_argument("--file", action="append", help="ID=path: read this section from its own file")
    ap.add_argument("--only", action="append", help="check only these section ids")
    ap.add_argument("--words-per-page", type=float, help="declared density for page estimates")
    ap.add_argument("--chars-per-page", type=float, help="declared density for page estimates")
    ap.add_argument("--chars-per-line", type=int, help="declared density for line estimates")
    ap.add_argument("--extra-pages", action="append", help="ID=N pages taken by figures/tables in that section")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    args.extra = parse_pairs(args.extra_pages, float)
    files = parse_pairs(args.file, str)
    req = load_data(args.req)
    sections = split_sections(read_text(args.draft))
    results, failed = [], False
    for s in req.get("sections") or []:
        if not isinstance(s, dict) or (args.only and s.get("id") not in args.only):
            continue
        sid, title = s.get("id"), s.get("title", "")
        row = {"id": sid, "title": title}
        limit = s.get("limit") if isinstance(s.get("limit"), dict) else None
        if s.get("status") == "unverified" or not limit or limit.get("value") in (None, ""):
            row.update(status="not-checked", reason="limit unverified or absent in requirements.yaml")
            results.append(row)
            continue
        text = read_text(files[sid]) if sid in files else section_text(sections, title)
        if text is None:
            row["status"] = "missing" if s.get("required", True) else "absent-optional"
            failed |= row["status"] == "missing"
            results.append(row)
            continue
        n, approx, how = count(text, limit["unit"], s, args)
        row.update(unit=limit["unit"], limit=limit["value"], count=n, approximate=approx, assumption=how)
        if n < 0:
            row["status"] = "not-checked"
        elif n > limit["value"]:
            row["status"] = "over"
            failed = True
        elif n >= NEAR * limit["value"] and approx:
            row["status"] = "near-limit (confirm in rendered PDF)"
        else:
            row["status"] = "within" + (" (approximate)" if approx else "")
        results.append(row)
    lines = []
    for r in results:
        detail = f"{r.get('count')}/{r.get('limit')} {r.get('unit')}" if "count" in r else r.get("reason", "")
        lines.append(f"{r['status']:<38} {r['id']}: {detail}" + (f"  [{r['assumption']}]" if r.get("approximate") else ""))
    lines.append("FAIL" if failed else "PASS")
    emit({"pass": not failed, "sections": results}, args.json, lines)
    return EXIT_FAIL if failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
