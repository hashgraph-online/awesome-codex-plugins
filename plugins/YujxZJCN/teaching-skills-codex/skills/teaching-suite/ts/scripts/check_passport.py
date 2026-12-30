#!/usr/bin/env python3
"""Course Passport validator.

Validates a course_passport.yaml in two layers:
  1. Structure — JSON Schema (shared/course_passport.schema.json, v1.1)
  2. Cross-reference invariants + PII guard (P1-P11 below)

Usage:
  python3 scripts/check_passport.py path/to/course_passport.yaml [--json]

Exit codes: 0 = valid · 1 = violations found · 2 = usage/environment error

Invariants:
  P1  ids unique within learning_outcomes / assessment_plan / schedule
  P2  every LO.assessed_by id exists in assessment_plan
  P3  every assessment.outcomes_assessed id exists in learning_outcomes
  P4  assessed_by <-> outcomes_assessed are exact mirrors
  P5  every LO.taught_in id exists in schedule
  P6  every schedule[].outcomes id exists in learning_outcomes
  P7  taught_in <-> schedule[].outcomes are exact mirrors
  P8  every schedule[].assessments_due id exists in assessment_plan
  P9  when policies.grading_model is weighted (default), assessment weights are numeric and sum to 100
  P10 gate findings' affected_ids reference existing ids (WARN-level)
  P11 zero student-identifying PII anywhere in learner_profile, iteration_evidence,
      iteration_history, gates, or artifacts[] paths (BLOCK-level privacy guard)
"""

import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = REPO_ROOT / "shared" / "course_passport.schema.json"

NON_WEIGHTED_MODELS = {"specs", "mastery", "contract", "pass-fail"}

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 6+ digit run (student ID / phone / SSN-like)
_IDNUM = re.compile(r"(?<!\d)\d{6,}(?!\d)")
_COMPACT_DATE = re.compile(r"^(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])$")
_DATE_KEY_RE = re.compile(r"(?:^|[.\[])(?:date|start_date|end_date|last_run|deadline|term|updated)(?:\]|$)", re.I)
_ID_KEY_RE = re.compile(r"(?:student[_-]?id|sid|uid|学号|身份证|手机|phone|email|邮箱|姓名|student[_-]?name)", re.I)
_STUDENT_CONTEXT_RE = re.compile(r"(?:student|pupil|advisee|id\s*[:=#]|学号|学生|姓名)", re.I)
_ROSTER_HINT = re.compile(
    r"(?:\b(student name|roster|grade|gpa|score)s?\b\s*[:=]|"
    r"(?:学号|姓名|花名册|个人成绩|学生成绩|身份证号|手机号)\s*[:：=])",
    re.I,
)
_PERSON_AFFECTING_ARTIFACT = re.compile(
    r"(?:recommendation_letter|intake_record|integrity_case|intervention_plan|"
    r"feedback_report|feedback_comments|(?:^|/|_)feedback/|(?<!midcourse)_feedback\.|"
    r"audit/(?!class_pattern)[^/]*_report\.md)",
    re.I,
)


def load_passport(path):
    import yaml
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError("passport root is not a mapping")
    return data


def schema_findings(passport, schema_path):
    import jsonschema
    with open(schema_path, encoding="utf-8") as f:
        schema = json.load(f)
    validator = jsonschema.Draft202012Validator(schema)
    out = []
    for err in sorted(validator.iter_errors(passport), key=lambda e: list(e.absolute_path)):
        loc = "/".join(str(p) for p in err.absolute_path) or "(root)"
        out.append({"check_id": "SCHEMA", "severity": "BLOCK",
                    "detail": f"{loc}: {err.message}", "affected_ids": [loc]})
    return out


def grading_model(passport):
    pol = passport.get("policies") or {}
    return (pol.get("grading_model") or "weighted").strip().lower()


def crossref_findings(passport):
    out = []

    def fail(check, detail, ids):
        out.append({"check_id": check, "severity": "BLOCK",
                    "detail": detail, "affected_ids": sorted(ids)})

    def warn(check, detail, ids):
        out.append({"check_id": check, "severity": "WARN",
                    "detail": detail, "affected_ids": sorted(ids)})

    los = passport.get("learning_outcomes") or []
    plan = passport.get("assessment_plan") or []
    weeks = passport.get("schedule") or []

    lo_ids = [o.get("id") for o in los]
    a_ids = [a.get("id") for a in plan]
    w_ids = [w.get("id") for w in weeks]

    # P1 uniqueness
    for name, ids in (("learning_outcomes", lo_ids),
                      ("assessment_plan", a_ids),
                      ("schedule", w_ids)):
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            fail("P1", f"duplicate ids in {name}", dupes)

    lo_set, a_set, w_set = set(lo_ids), set(a_ids), set(w_ids)

    # P2 / P3 referential existence
    for o in los:
        missing = set(o.get("assessed_by") or []) - a_set
        if missing:
            fail("P2", f"{o.get('id')}.assessed_by references missing assessments", missing)
    for a in plan:
        missing = set(a.get("outcomes_assessed") or []) - lo_set
        if missing:
            fail("P3", f"{a.get('id')}.outcomes_assessed references missing outcomes", missing)

    # P4 mirror: LO.assessed_by <-> assessment.outcomes_assessed
    from_lo = {(o.get("id"), aid) for o in los for aid in (o.get("assessed_by") or [])}
    from_a = {(lid, a.get("id")) for a in plan for lid in (a.get("outcomes_assessed") or [])}
    for lo_id, a_id in sorted(from_lo - from_a):
        fail("P4", f"{lo_id} lists {a_id} in assessed_by but {a_id} does not list {lo_id}", [lo_id, a_id])
    for lo_id, a_id in sorted(from_a - from_lo):
        fail("P4", f"{a_id} lists {lo_id} in outcomes_assessed but {lo_id} does not list {a_id}", [lo_id, a_id])

    # P5 / P6 referential existence
    for o in los:
        missing = set(o.get("taught_in") or []) - w_set
        if missing:
            fail("P5", f"{o.get('id')}.taught_in references missing weeks", missing)
    for w in weeks:
        missing = set(w.get("outcomes") or []) - lo_set
        if missing:
            fail("P6", f"{w.get('id')}.outcomes references missing outcomes", missing)

    # P7 mirror: taught_in <-> schedule.outcomes
    from_lo_w = {(o.get("id"), wid) for o in los for wid in (o.get("taught_in") or [])}
    from_w = {(lid, w.get("id")) for w in weeks for lid in (w.get("outcomes") or [])}
    for lo_id, w_id in sorted(from_lo_w - from_w):
        fail("P7", f"{lo_id} lists {w_id} in taught_in but {w_id} does not list {lo_id}", [lo_id, w_id])
    for lo_id, w_id in sorted(from_w - from_lo_w):
        fail("P7", f"{w_id} lists {lo_id} in outcomes but {lo_id} does not list {w_id}", [lo_id, w_id])

    # P8
    for w in weeks:
        missing = set(w.get("assessments_due") or []) - a_set
        if missing:
            fail("P8", f"{w.get('id')}.assessments_due references missing assessments", missing)

    # P9 weights (only enforced for weighted grading model)
    gmodel = grading_model(passport)
    if plan and gmodel not in NON_WEIGHTED_MODELS:
        null_weights = [a.get("id") for a in plan if a.get("weight") is None]
        if null_weights:
            fail("P9", "assessment weight is null under weighted grading_model "
                       "(set policies.grading_model to specs/mastery/contract/pass-fail if intentional)",
                 null_weights)
        else:
            total = sum(a.get("weight") or 0 for a in plan)
            if abs(total - 100) > 0.01:
                fail("P9", f"assessment weights sum to {total}, expected 100", a_set)

    # P10 gate findings reference existing ids (WARN — findings may cite removed entries)
    known = lo_set | a_set | w_set
    for gate_name, gate in (passport.get("gates") or {}).items():
        for fnd in (gate or {}).get("findings") or []:
            stray = set(fnd.get("affected_ids") or []) - known
            if stray:
                warn("P10", f"{gate_name} finding {fnd.get('check_id')} cites unknown ids", stray)

    # P11 PII guard — the passport is about the course, never identifiable students.
    for finding in pii_findings(passport):
        out.append(finding)

    return out


def _walk_scalars(obj, path):
    """Yield (path, key_name, stringified_value, raw_type) for strings and numbers."""
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, str):
        yield path, path.rsplit(".", 1)[-1], obj, str
    elif isinstance(obj, (int, float)):
        # Format integer cleanly without trailing .0 so 20230101 is checked properly
        txt = str(int(obj)) if isinstance(obj, int) or obj.is_integer() else str(obj)
        yield path, path.rsplit(".", 1)[-1], txt, type(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_scalars(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_scalars(v, f"{path}[{i}]")


def _is_benign_compact_date(loc, key, text, num_match):
    """Return True if an 8-digit match is clearly a date in a date-keyed field and not student context."""
    digits = num_match.group(0)
    if not _COMPACT_DATE.match(digits):
        return False
    if _ID_KEY_RE.search(loc) or _STUDENT_CONTEXT_RE.search(text):
        return False
    return bool(_DATE_KEY_RE.search(loc)) or bool(re.search(r"(?:date|日期)\s*[:：=]?\s*" + re.escape(digits), text, re.I))


def pii_findings(passport):
    """P11: detect likely student-identifying data across passport sections."""
    out = []
    scan_sections = (
        ("learner_profile", passport.get("learner_profile")),
        ("iteration_evidence", passport.get("iteration_evidence")),
        ("iteration_history", passport.get("iteration_history")),
        ("gates", passport.get("gates")),
    )
    for root_name, section in scan_sections:
        if not section:
            continue
        for loc, key, s, _typ in _walk_scalars(section, root_name):
            if _EMAIL.search(s):
                out.append({
                    "check_id": "P11", "severity": "BLOCK",
                    "detail": f"{loc} contains an email address — student PII must never "
                              "enter the passport (route to student-mentor)",
                    "affected_ids": [loc],
                })
                continue
            flagged_id = None
            for m in _IDNUM.finditer(s):
                if not _is_benign_compact_date(loc, key, s, m):
                    flagged_id = m.group(0)
                    break
            if flagged_id:
                out.append({
                    "check_id": "P11", "severity": "BLOCK",
                    "detail": f"{loc} contains a long digit run ({flagged_id}) resembling a "
                              "student ID — the passport holds aggregates only",
                    "affected_ids": [loc],
                })
                continue
            if _ID_KEY_RE.search(key) and s.strip():
                out.append({
                    "check_id": "P11", "severity": "BLOCK",
                    "detail": f"{loc} uses a student-identifying key ('{key}') — student PII "
                              "must never enter the passport",
                    "affected_ids": [loc],
                })
                continue
            if _ROSTER_HINT.search(s):
                out.append({
                    "check_id": "P11", "severity": "WARN",
                    "detail": f"{loc} looks roster/grade-shaped — verify it is an aggregate, "
                              "not per-student data",
                    "affected_ids": [loc],
                })

    # Also guard artifacts[] paths against per-student / person-affecting files
    for idx, art in enumerate(passport.get("artifacts") or []):
        p = str((art or {}).get("path") or "")
        loc = f"artifacts[{idx}].path"
        if _PERSON_AFFECTING_ARTIFACT.search(p):
            out.append({
                "check_id": "P11", "severity": "BLOCK",
                "detail": f"{loc} ('{p}') is a person-affecting / per-student artifact — "
                          "keep out of course_passport.yaml artifacts[]",
                "affected_ids": [loc],
            })
            continue
        bad_path_id = False
        for m in _IDNUM.finditer(p):
            digits = m.group(0)
            # Exempt canonical YYYYMMDD date stamps in aggregate filenames (e.g. cohort_profile_20260901.md)
            # unless student-identifying terms appear anywhere in the path.
            if _COMPACT_DATE.match(digits) and not (_ID_KEY_RE.search(p) or _STUDENT_CONTEXT_RE.search(p)):
                continue
            bad_path_id = True
            break
        if _EMAIL.search(p) or bad_path_id:
            out.append({
                "check_id": "P11", "severity": "BLOCK",
                "detail": f"{loc} ('{p}') appears to embed a student ID or email — "
                          "per-student files must never enter the passport ledger",
                "affected_ids": [loc],
            })
    return out


def run(path, schema_path=DEFAULT_SCHEMA):
    passport = load_passport(path)
    findings = schema_findings(passport, schema_path) + crossref_findings(passport)
    return passport, findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("passport", help="path to course_passport.yaml")
    ap.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    try:
        _, findings = run(args.passport, args.schema)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2

    blocks = [f for f in findings if f["severity"] == "BLOCK"]
    if args.json:
        print(json.dumps({"valid": not blocks, "findings": findings}, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            ids = ", ".join(f["affected_ids"])
            print(f"[{f['severity']}] {f['check_id']}: {f['detail']} ({ids})")
        print(f"{'INVALID' if blocks else 'VALID'} — {len(blocks)} blocking, "
              f"{len(findings) - len(blocks)} advisory")
    return 1 if blocks else 0


if __name__ == "__main__":
    sys.exit(main())
