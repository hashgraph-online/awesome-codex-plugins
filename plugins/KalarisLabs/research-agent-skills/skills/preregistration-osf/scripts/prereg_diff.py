"""Compare what was preregistered with what was done. Each side is a JSON file {"fields": {label: text}} (as written
by osf_fetch.py) or a flat {label: text} object, or a Markdown file where each "## Heading" starts a field.

For every field present on either side it reports: unchanged, changed (with similarity and any numbers that differ),
only_registered (planned, not reported: must be explained or marked not done) and only_final (added, so exploratory).
It also checks the timeline: registration must precede data collection.

Usage:
  python prereg_diff.py registered.json final.md [--data-start 2026-03-01] [--json]

Exit codes: 0 no deviations, 1 deviations found (this is information to report, not an error in the work), 2 usage/input error.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from datetime import date

NUM = re.compile(r"(?<![\w.])-?\d+(?:[.,]\d+)*(?:%|e-?\d+)?")


def load(path: str) -> dict[str, str]:
    text = open(path, encoding="utf-8-sig").read()
    if path.lower().endswith(".json"):
        obj = json.loads(text)
        f = obj.get("fields", obj) if isinstance(obj, dict) else None
        if not isinstance(f, dict):
            raise ValueError(f"{path}: expected an object")
        return {str(k).strip(): str(v).strip() for k, v in f.items() if not isinstance(v, (dict, list)) or True}
    fields, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*\S)\s*$", line)
        if m:
            cur = m.group(1).strip()
            fields[cur] = ""
        elif cur is not None:
            fields[cur] += line + "\n"
    if not fields:
        raise ValueError(f"{path}: no '## Heading' sections found")
    return {k: v.strip() for k, v in fields.items()}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def numbers(s: str) -> list[str]:
    return NUM.findall(s)


def match_key(k: str, other: dict[str, str]) -> str | None:
    if k in other:
        return k
    nk = norm(k)
    for o in other:
        if norm(o) == nk:
            return o
    best = difflib.get_close_matches(nk, [norm(o) for o in other], n=1, cutoff=0.85)
    for o in other:
        if best and norm(o) == best[0]:
            return o
    return None


def diff(reg: dict[str, str], fin: dict[str, str]) -> list[dict]:
    rows, used = [], set()
    for k, v in reg.items():
        o = match_key(k, fin)
        if o is None:
            rows.append({"field": k, "status": "only_registered", "registered": v[:200]})
            continue
        used.add(o)
        a, b = norm(v), norm(fin[o])
        if a == b:
            rows.append({"field": k, "status": "unchanged"})
            continue
        na, nb = numbers(v), numbers(fin[o])
        rows.append({"field": k, "status": "changed", "similarity": round(difflib.SequenceMatcher(None, a, b).ratio(), 2),
                     "numbers_registered_only": sorted(set(na) - set(nb)), "numbers_final_only": sorted(set(nb) - set(na)),
                     "registered": v[:200], "final": fin[o][:200]})
    for k, v in fin.items():
        if k not in used:
            rows.append({"field": k, "status": "only_final", "final": v[:200]})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("registered")
    ap.add_argument("final")
    ap.add_argument("--registered-date", help="YYYY-MM-DD (default: date_registered inside the registered JSON)")
    ap.add_argument("--data-start", help="YYYY-MM-DD first data collection/observation")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        reg, fin = load(a.registered), load(a.final)
        rd = a.registered_date
        if not rd and a.registered.lower().endswith(".json"):
            rd = (json.load(open(a.registered, encoding="utf-8-sig")) or {}).get("date_registered")
        timeline = None
        if a.data_start:
            if not rd:
                timeline = "unknown: no registration date supplied"
            else:
                r, d = date.fromisoformat(rd[:10]), date.fromisoformat(a.data_start)
                timeline = "ok: registered before data collection" if r < d else f"VIOLATION: registered {r} not before data start {d}; this is not a preregistration of that data"
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rows = diff(reg, fin)
    dev = [r for r in rows if r["status"] != "unchanged"]
    res = {"counts": {s: sum(r["status"] == s for r in rows) for s in ("unchanged", "changed", "only_registered", "only_final")},
           "timeline": timeline, "rows": rows, "note": "similarity is lexical; read every changed row. A listed deviation needs a stated reason in the report."}
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(res["counts"], "timeline:", timeline)
        for r in dev:
            print(f"- {r['status']}: {r['field']}")
    bad_timeline = bool(timeline and timeline.startswith("VIOLATION"))
    return 1 if dev or bad_timeline else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
