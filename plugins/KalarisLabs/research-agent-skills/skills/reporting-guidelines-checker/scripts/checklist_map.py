"""Item-location mapping for a reporting guideline (CONSORT, SPIRIT, STROBE, PRISMA, ARRIVE, TRIPOD+AI, STARD, CARE, COREQ,
SRQR). The script never contains checklist wording: the official checklist text is supplied by the user (downloaded from the
guideline's publisher / EQUATOR Network). It only extracts item IDs, builds a mapping table and audits it.

Usage:
  python checklist_map.py init  --guideline consort2025 --checklist official_checklist.txt --out mapping.csv
  python checklist_map.py check --guideline consort2025 mapping.csv --manuscript paper.md [--json]

mapping.csv columns: item,status,location,quote
  status = reported | not_applicable | not_reported
  reported        needs location (section/heading/line) AND quote (a short exact snippet from the manuscript)
  not_applicable  needs quote = reason
With --manuscript every `quote` of a reported item must occur in the manuscript (whitespace/case-insensitive); a quote
that is not there is a fabricated location and fails the check.

Exit codes: 0 all items mapped and quotes found, 1 a check failed, 2 usage/input error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys

# expected number of top-level items; None = no verified total, only coverage of supplied IDs is checked.
# Values and sources: references/facts.yaml (verified 2026-12-22). Re-check there before relying on them.
GUIDELINES = {
    "consort2025": 30, "spirit2025": 34, "strobe": 22, "prisma2020": 27, "arrive2": 21,
    "tripod-ai": 27, "stard2015": 30, "care": 13, "coreq": 32, "srqr": 21,
}
ID_RE = re.compile(r"^\s*(?:item\s*)?(\d{1,2})([a-z](?:\([ivx]+\))?)?[.):\s]", re.I)
STATUSES = {"reported", "not_applicable", "not_reported"}


def extract_ids(text: str) -> list[str]:
    """Item IDs like 1a, 12b, 5 taken from line starts, de-duplicated in order."""
    seen, out = set(), []
    for line in text.splitlines():
        m = ID_RE.match(line)
        if m:
            i = (m.group(1) + (m.group(2) or "")).lower()
            if i not in seen:
                seen.add(i)
                out.append(i)
    return out


def top(i: str) -> int:
    return int(re.match(r"\d+", i).group())


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def cmd_init(a: argparse.Namespace) -> int:
    ids = extract_ids(open(a.checklist, encoding="utf-8-sig").read())
    if not ids:
        print("error: no item IDs found; each item should start a line, e.g. '1a. ...' or '12 ...'", file=sys.stderr)
        return 2
    with open(a.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "status", "location", "quote"])
        for i in ids:
            w.writerow([i, "", "", ""])
    exp = GUIDELINES[a.guideline]
    tops = len({top(i) for i in ids})
    print(f"wrote {len(ids)} item IDs ({tops} top-level) to {a.out}; expected top-level items for {a.guideline}: {exp}")
    return 0 if tops == exp else 1


def cmd_check(a: argparse.Namespace) -> int:
    try:
        rows = list(csv.DictReader(open(a.mapping, encoding="utf-8-sig", newline="")))
        ms = norm(open(a.manuscript, encoding="utf-8-sig").read()) if a.manuscript else None
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not rows or not {"item", "status", "location", "quote"} <= set(rows[0]):
        print("error: mapping.csv needs columns item,status,location,quote", file=sys.stderr)
        return 2
    problems, counts = [], {s: 0 for s in STATUSES}
    seen_items: set[str] = set()
    for r in rows:
        i, st = r["item"].strip(), r["status"].strip().lower()
        if not i:
            problems.append({"item": "?", "problem": "row has no item ID"})
            continue
        if i.lower() in seen_items:
            problems.append({"item": i, "problem": "duplicate item ID (a later row would hide the earlier one)"})
            continue
        seen_items.add(i.lower())
        if st not in STATUSES:
            problems.append({"item": i, "problem": "status empty or invalid"})
            continue
        counts[st] += 1
        quote = r["quote"].strip()
        if st == "reported":
            if not r["location"].strip() or not quote:
                problems.append({"item": i, "problem": "reported needs location and quote"})
            elif ms is not None and norm(quote) not in ms:
                problems.append({"item": i, "problem": "quote not found in manuscript"})
        elif st == "not_applicable" and not quote:
            problems.append({"item": i, "problem": "not_applicable needs a reason in quote"})
    tops = {top(r["item"]) for r in rows if re.match(r"\d", r["item"].strip())}
    exp = GUIDELINES[a.guideline]
    if len(tops) != exp:
        problems.append({"item": "*", "problem": f"{len(tops)} top-level items in mapping, expected {exp} for {a.guideline} (wrong checklist or rows deleted)"})
    res = {"guideline": a.guideline, "items": len(rows), "counts": counts, "problems": problems,
           "not_checked": "whether a quoted passage actually satisfies the item; adequacy needs a human reading the official item wording"}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(res["counts"], f"{len(problems)} problems")
        for p in problems:
            print(f"- {p['item']}: {p['problem']}")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "check"):
        p = sub.add_parser(name)
        p.add_argument("--guideline", required=True, choices=sorted(GUIDELINES))
        if name == "init":
            p.add_argument("--checklist", required=True)
            p.add_argument("--out", required=True)
        else:
            p.add_argument("mapping")
            p.add_argument("--manuscript")
            p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        return cmd_init(a) if a.cmd == "init" else cmd_check(a)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
