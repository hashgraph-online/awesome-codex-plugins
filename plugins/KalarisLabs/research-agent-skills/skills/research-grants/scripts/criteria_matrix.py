"""Gate G3/G5: map every review criterion to the draft sections that answer it.

Inputs: requirements.yaml (criteria: id, name, optional keywords) and outline.yaml (sections
with `maps_to_criteria: [criterion ids]`). With a draft, each mapped section must exist and
be non-empty; each criterion's keywords (if given) are searched for in the mapped text.

Usage:
    python scripts/criteria_matrix.py --req requirements.yaml --outline outline.yaml
    python scripts/criteria_matrix.py --req requirements.yaml --outline outline.yaml --draft draft.md --csv matrix.csv

Exit codes: 0 = every criterion mapped (and answered, if a draft is given), 1 = orphan criterion,
unknown criterion id, or mapped section missing/empty in the draft, 2 = usage error.
"""

from __future__ import annotations

import argparse
import csv
import re

from _common import EXIT_FAIL, EXIT_OK, emit, load_data, read_text, section_text, setup_console, split_sections


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--req", required=True)
    ap.add_argument("--outline", required=True)
    ap.add_argument("--draft")
    ap.add_argument("--csv", help="write the matrix as CSV")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    req, outline = load_data(args.req), load_data(args.outline)
    criteria = [c for c in req.get("criteria") or [] if isinstance(c, dict)]
    crit_ids = {str(c["id"]) for c in criteria if c.get("id")}
    contracts = outline.get("sections") if isinstance(outline, dict) else outline
    contracts = [c for c in contracts or [] if isinstance(c, dict)]
    sections = split_sections(read_text(args.draft)) if args.draft else None
    problems, rows = [], []
    for c in contracts:
        for cid in c.get("maps_to_criteria") or []:
            if str(cid) not in crit_ids:
                problems.append(f"outline section '{c.get('section')}' maps to unknown criterion '{cid}'")
    for crit in criteria:
        cid = str(crit["id"])
        mapped = [c for c in contracts if cid in [str(x) for x in c.get("maps_to_criteria") or []]]
        row = {"criterion": cid, "name": crit.get("name"), "sections": [c.get("title") or c.get("section")
                                                                      for c in mapped], "status": "mapped"}
        if not mapped:
            row["status"] = "ORPHAN"
            problems.append(f"criterion {cid} ({crit.get('name')}) is not answered by any section")
        elif sections is not None:
            texts = []
            for c in mapped:
                t = section_text(sections, c.get("title") or "")
                if not t or not t.strip():
                    problems.append(f"criterion {cid}: mapped section '{c.get('title')}' missing or empty in draft")
                    row["status"] = "MISSING-IN-DRAFT"
                else:
                    texts.append(t)
            kws = crit.get("keywords") or []
            hits = [k for k in kws if any(re.search(re.escape(str(k)), t, re.I) for t in texts)]
            row["keywords_found"] = f"{len(hits)}/{len(kws)}" if kws else "n/a"
            if row["status"] == "mapped":
                row["status"] = "answered" if (not kws or hits) else "weak (no keyword found)"
        rows.append(row)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["criterion", "name", "sections", "status", "keywords_found"])
            for r in rows:
                w.writerow([r["criterion"], r["name"], "; ".join(map(str, r["sections"])), r["status"],
                            r.get("keywords_found", "")])
    failed = bool(problems)
    lines = [f"{r['status']:<26} {r['criterion']} {r['name']} -> {', '.join(map(str, r['sections'])) or '-'}"
             for r in rows] + [f"PROBLEM  {p}" for p in problems] + ["FAIL" if failed else "PASS"]
    emit({"pass": not failed, "matrix": rows, "problems": problems}, args.json, lines)
    return EXIT_FAIL if failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
