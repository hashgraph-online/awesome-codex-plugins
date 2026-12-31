"""Resubmission check: every reviewer critique is answered and every pointer lands in the draft.

critiques.yaml lists atomic critiques parsed from the summary statement / evaluation report:
    critiques:
      - {id: R1.1, text: "Aim 2 lacks power analysis", severity: major}
The response (NIH Introduction to Resubmission, ERC/HE resubmission note, cover letter) must cite
each id, e.g. "R1.1: we added a power analysis (see: Approach)". Each `(see: Heading)` pointer must
name a heading that exists in the revised draft. A critique may be declined only with the word
"decline" (or "disagree") next to its id plus a reason.

Usage:
    python scripts/coverage_check.py --critiques critiques.yaml --response intro.md --draft draft.md
    python scripts/coverage_check.py --critiques critiques.yaml --response intro.md --draft draft.md --json

Exit codes: 0 = all answered and all pointers resolve, 1 = unanswered critique or dangling pointer, 2 = usage error.
"""

from __future__ import annotations

import argparse
import re

from _common import EXIT_FAIL, EXIT_OK, emit, load_data, norm, read_text, setup_console, split_sections, usage_error

POINTER = re.compile(r"\(see:\s*([^)]+)\)", re.I)


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--critiques", required=True)
    ap.add_argument("--response", required=True)
    ap.add_argument("--draft", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    data = load_data(args.critiques)
    crits = data.get("critiques") if isinstance(data, dict) else data
    if not isinstance(crits, list) or not crits:
        usage_error("critiques file needs a non-empty 'critiques' list")
    response = read_text(args.response)
    headings = {norm(s["title"]) for s in split_sections(read_text(args.draft)) if s["level"]}
    rows, problems = [], []
    for c in crits:
        cid = str(c.get("id", "")).strip()
        if not cid:
            usage_error("every critique needs an id")
        hits = [ln for ln in response.splitlines() if re.search(rf"(?<![\w.]){re.escape(cid)}(?![\w]|\.\d)", ln)]
        status = "answered" if hits else "UNANSWERED"
        if hits and any(re.search(r"\b(decline|disagree)", h, re.I) for h in hits):
            status = "declined-with-reason" if any(len(h.split()) > 8 for h in hits) else "DECLINED-NO-REASON"
        if status in ("UNANSWERED", "DECLINED-NO-REASON"):
            problems.append(f"{cid}: {status.lower()} ({str(c.get('text', ''))[:70]})")
        rows.append({"id": cid, "severity": c.get("severity", ""), "status": status})
    pointers = []
    for n, ln in enumerate(response.splitlines(), 1):
        for m in POINTER.finditer(ln):
            for target in re.split(r"[;,]", m.group(1)):
                ok = norm(target) in headings
                pointers.append({"line": n, "target": target.strip(), "resolves": ok})
                if not ok:
                    problems.append(f"line {n}: pointer '(see: {target.strip()})' does not match a draft heading")
    failed = bool(problems)
    lines = [f"{r['status']:<22} {r['id']} {r['severity']}" for r in rows]
    lines += [f"PROBLEM  {p}" for p in problems] + ["FAIL" if failed else "PASS"]
    emit({"pass": not failed, "critiques": rows, "pointers": pointers, "problems": problems}, args.json, lines)
    return EXIT_FAIL if failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
