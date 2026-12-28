"""Gate G5: required sections and exact required headings are present; no placeholders remain.

For each section in requirements.yaml the draft must contain a heading equal to `title`
(case-insensitive). If the section lists `headings:` (for example the NSF Project Summary's
Overview / Intellectual Merit / Broader Impacts), each must appear as a heading or as a line
by itself starting with that text, inside the section. Required order is checked when the
requirements set `ordered: true`. `[INPUT NEEDED ...]` and `[UNVERIFIED ...]` markers are
counted; with --final any marker fails the check.

Usage:
    python scripts/check_sections.py draft.md --req requirements.yaml
    python scripts/check_sections.py draft.md --req requirements.yaml --final --json

Exit codes: 0 = pass, 1 = missing section/heading, wrong order or (with --final) placeholders, 2 = usage error.
"""

from __future__ import annotations

import argparse
import re

from _common import (EXIT_FAIL, EXIT_OK, PLACEHOLDER, emit, load_data, norm, read_text, section_text, setup_console,
                     split_sections)


def has_subheading(body: str, heading: str) -> bool:
    want = norm(heading)
    for line in body.splitlines():
        t = re.sub(r"^#{1,6}\s+", "", line.strip())
        t = re.sub(r"^\*\*(.+?)\*\*", r"\1", t)
        if norm(t) == want or norm(t).startswith(want + ":") or norm(t.split(":")[0]) == want:
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--req", required=True)
    ap.add_argument("--final", action="store_true", help="fail on any [INPUT NEEDED]/[UNVERIFIED] marker")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    req = load_data(args.req)
    text = read_text(args.draft)
    sections = split_sections(text)
    titles = [norm(s["title"]) for s in sections if s["level"]]
    problems, order = [], []
    for s in req.get("sections") or []:
        if not isinstance(s, dict) or s.get("status") == "not-applicable":
            continue
        body = section_text(sections, s.get("title", ""))
        if body is None:
            if s.get("required", True) and not s.get("separate_file"):
                problems.append({"id": s.get("id"), "problem": f"missing section heading '{s.get('title')}'"})
            continue
        order.append(titles.index(norm(s["title"])))
        for h in s.get("headings") or []:
            if not has_subheading(body, h):
                problems.append({"id": s.get("id"), "problem": f"required heading '{h}' not found in section"})
    if req.get("ordered") and order != sorted(order):
        problems.append({"id": "*", "problem": "sections are not in the order listed in requirements.yaml"})
    markers = [{"line": n, "text": m.group(0)} for n, ln in enumerate(text.splitlines(), 1)
               for m in PLACEHOLDER.finditer(ln)]
    failed = bool(problems) or (args.final and bool(markers))
    lines = [f"MISSING  {p['id']}: {p['problem']}" for p in problems]
    lines += [f"MARKER   line {m['line']}: {m['text']}" for m in markers]
    lines.append("FAIL" if failed else "PASS")
    emit({"pass": not failed, "problems": problems, "placeholders": markers}, args.json, lines)
    return EXIT_FAIL if failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
