#!/usr/bin/env python3
"""Check a data management and sharing plan (DMSP) against the structure funders publish.

The element lists and limits below are NOT authoritative: they are loaded from the plan
specification file (--spec, default assets/spec.json) which records, for each rule, the source URL
and verbatim quote read on the verification date. Run `validate` first to see the spec's age.

Input plan (JSON): see assets/nih_plan.example.json and assets/nsf_plan.example.json.

Usage:
    python scripts/dms_check.py assets/nih_plan.example.json --funder nih
    python scripts/dms_check.py plan.json --funder nsf --json
    python scripts/dms_check.py plan.json --funder nih --spec my_spec.json

Checks (NIH 2026 format): yes/no answers valid; each limit (words) respected; a "No" or "limited"
answer has a limitations explanation; a human-data "Yes" names access controls statement; the data
table has a repository or the explicit text "none known". Checks (NSF webform): every data category
has all required fields; none empty or placeholder.

Exit codes: 0 = pass, 1 = check failed, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SPEC = HERE.parent / "assets" / "spec.json"
PLACEHOLDER = re.compile(r"\[(INPUT NEEDED|UNVERIFIED|TODO)[^\]]*\]|\bTBD\b|\bXXX\b", re.I)


def words(text: str) -> int:
    return len(re.findall(r"\S+", text or ""))


def check_nih(plan: dict, spec: dict) -> list[dict]:
    out: list[dict] = []
    s = spec["nih"]
    answers = plan.get("answers", {})
    for el in s["yes_no_elements"]:
        key = str(el["id"])
        val = answers.get(key)
        allowed = el["allowed"]
        if val not in allowed:
            out.append({"id": f"nih.e{key}", "status": "fail", "msg": f"element {key}: answer must be one of {allowed}, got {val!r}"})
    needs_limits = any(answers.get(str(i)) == "No" for i in s["limits_required_if_no"]) or bool(plan.get("sharing_limited"))
    lim = plan.get("limitations", "") or ""
    if needs_limits and not lim.strip():
        out.append({"id": "nih.e4", "status": "fail", "msg": "a 'No' answer or limited sharing needs the limitations explanation (element 4)"})
    if lim and words(lim) > s["limitations_max_words"]:
        out.append({"id": "nih.e4", "status": "fail", "msg": f"limitations {words(lim)} words > {s['limitations_max_words']}"})
    table = plan.get("data_table", [])
    tw = sum(words(str(r.get("data_type", ""))) + words(str(r.get("repository", ""))) for r in table)
    if not table:
        out.append({"id": "nih.e6", "status": "fail", "msg": "data type / repository table is empty"})
    if tw > s["table_max_words"]:
        out.append({"id": "nih.e6", "status": "fail", "msg": f"table {tw} words > {s['table_max_words']}"})
    for i, r in enumerate(table):
        if not str(r.get("repository", "")).strip():
            out.append({"id": "nih.e6", "status": "fail", "msg": f"row {i + 1}: repository empty (write 'none known' if unknown)"})
    if answers.get("5") == "Yes" and not str(plan.get("human_data_access_controls", "")).strip():
        out.append({"id": "nih.e5", "status": "fail", "msg": "human data sharing: state whether access controls are used"})
    blob = json.dumps(plan)
    if PLACEHOLDER.search(blob):
        out.append({"id": "all", "status": "fail", "msg": "placeholder text remains in the plan"})
    return out


def check_nsf(plan: dict, spec: dict) -> list[dict]:
    out: list[dict] = []
    fields = spec["nsf"]["required_fields"]
    cats = plan.get("categories", [])
    if not cats:
        out.append({"id": "nsf.cat", "status": "fail", "msg": "no data or research-product categories listed"})
    for i, c in enumerate(cats, 1):
        for f in fields:
            v = str(c.get(f, "")).strip()
            if not v:
                out.append({"id": f"nsf.cat{i}.{f}", "status": "fail", "msg": f"category {i}: '{f}' is empty"})
            elif PLACEHOLDER.search(v):
                out.append({"id": f"nsf.cat{i}.{f}", "status": "fail", "msg": f"category {i}: '{f}' has a placeholder"})
    return out


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--funder", required=True, choices=["nih", "nsf"])
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.funder not in spec:
        print(f"error: spec has no section for {a.funder}", file=sys.stderr)
        return 2
    findings = check_nih(plan, spec) if a.funder == "nih" else check_nsf(plan, spec)
    fails = [f for f in findings if f["status"] == "fail"]
    result = {"funder": a.funder, "spec_verified": spec[a.funder].get("verified"), "findings": findings,
              "pass": not fails, "note": "Confirm the current format page; the spec records the date it was read."}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        for f in findings:
            print(f"{f['status'].upper():5} {f['id']}: {f['msg']}")
        print(f"spec verified {spec[a.funder].get('verified')}; {'PASS' if not fails else 'FAIL'}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
