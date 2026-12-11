#!/usr/bin/env python3
"""Executable Quality & Integrity Gate (Gate 3.5).

Deterministic implementation of the machine-checkable subset of
shared/quality_gate_protocol.md over a Course Passport + its produced artifacts.
Read-only: reports findings, writes nothing (the gate_runner agent persists the verdict).

Executable here:
  Q1  policies.ai_use_policy non-empty + names tiers (EN/ZH or L1–L5)                    BLOCK
  Q2  every assessment has ai_resilience in {reviewed, redesigned}                       BLOCK
  Q4  no assessment/syllabus/policy relies on AI-detection tools (negation-aware EN/ZH)  WARN
  T1  every project/paper brief artifact has Purpose / Task / Criteria (EN/ZH)           BLOCK
  T2  every assessment >=10% weight (or high-stakes non-weighted) has artifact_ref       WARN
  T4  no student-facing artifact has unresolved [NEEDS PROFESSOR INPUT]/[VERIFY]         WARN
  W1  workload_audit present (re-audit hook; reuses Alignment D1)                        WARN
Not script-evaluable (reported NOT_EVALUABLE — handled by gate_runner + professor):
  Q3 resilience adequacy · T3 syllabus-content nuance · U1-U3 UDL · I1-I2 inclusion/tone

Usage: python3 scripts/check_quality_gate.py <passport.yaml> [--json]
Exit: 0 = PASS / PASS-WITH-WARNINGS · 1 = FAIL (BLOCK) · 2 = error
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_passport import load_passport, grading_model, NON_WEIGHTED_MODELS  # noqa: E402
from check_content_markers import artifact_paths, scan  # noqa: E402

TIER_WORDS = re.compile(
    r"(?:permit|disclos|prohibit|allowed|not\s+allowed|tier\s*[pdo]|\bL[1-5]\b|"
    r"允许|披露|声明|禁止|不得使用|禁用|分级|分层|开放使用|受限使用)",
    re.I,
)
DETECTION = re.compile(
    r"(?:\b(?:turnitin|gptzero|ai[ -]?detector|detection\s+tool|originality\.ai|zerogpt)\b|"
    r"(?:AI\s*检测|AIGC\s*检测|知网\s*AIGC|维普\s*AIGC|大模型检测|人工智能检测工具))",
    re.I,
)
NEGATION_RE = re.compile(
    r"(?:\b(?:not|never|no|neither|without|avoid|refuse|forbid|prohibit|don't|doesn't|does\s+not|do\s+not|cannot|won't|will\s+not)\b"
    r"|(?:不使用|不依赖|禁止使用|禁止将|严禁|不采用|不得将|不以.*(?:为依据|作为)|拒绝使用|不靠))",
    re.I,
)
TILT_SECTIONS = {
    "purpose": re.compile(r"(?:\bpurpose\b|目的|教学目标|实验目的|项目目的|课程目标)", re.I),
    "task": re.compile(r"(?:\btask\b|任务|作业要求|实验内容|实验任务|项目任务|具体要求)", re.I),
    "criteria": re.compile(r"(?:\bcriteria\b|评分标准|评价标准|考核标准|评分细则|评判标准)", re.I),
}
T2_WEIGHT = 10


CLAUSE_SPLIT_RE = re.compile(r"[.;!?\n；。！？]+")


def _has_affirmative_detector_reliance(text):
    """Return True if any clause mentions an AI-detection tool without clause-local negation."""
    for clause in CLAUSE_SPLIT_RE.split(text or ""):
        if DETECTION.search(clause) and not NEGATION_RE.search(clause):
            return True
    return False


def gate_findings(passport, passport_path):
    findings, nev = [], []
    base = Path(passport_path).parent

    def block(c, d, ids=None, snapshot=None):
        entry = {"check_id": c, "severity": "BLOCK", "detail": d, "affected_ids": ids or []}
        if snapshot is not None:
            entry["snapshot"] = snapshot
        findings.append(entry)

    def warn(c, d, ids=None, snapshot=None):
        entry = {"check_id": c, "severity": "WARN", "detail": d, "affected_ids": ids or []}
        if snapshot is not None:
            entry["snapshot"] = snapshot
        findings.append(entry)

    def nevf(c, d):
        nev.append({"check_id": c, "severity": "NOT_EVALUABLE", "detail": d, "affected_ids": []})

    plan = passport.get("assessment_plan") or []
    pol = passport.get("policies") or {}
    is_weighted = grading_model(passport) not in NON_WEIGHTED_MODELS

    # Q1
    aiu = (pol.get("ai_use_policy") or "").strip()
    if not aiu:
        block("Q1", "policies.ai_use_policy is empty — every course needs a stated AI-use policy")
    elif not TIER_WORDS.search(aiu):
        warn("Q1", "ai_use_policy is present but does not name per-assignment tiers "
                   "(permitted/disclosed/prohibited, L1–L5, or 允许/披露/禁止) — students need the rule and the reason")

    # Q4 on policies.ai_use_policy and syllabus.md
    if aiu and _has_affirmative_detector_reliance(aiu):
        warn("Q4", "policies.ai_use_policy mentions an AI-detection tool as an integrity "
                   "mechanism — the suite does not rely on detection")

    syllabus_candidates = []
    for art in passport.get("artifacts") or []:
        if (art or {}).get("type") == "syllabus" and art.get("path"):
            syllabus_candidates.append(base / art["path"])
    if not syllabus_candidates and (base / "syllabus.md").exists():
        syllabus_candidates.append(base / "syllabus.md")
    for syl in syllabus_candidates:
        if syl.exists() and syl.suffix.lower() in (".md", ".txt", ".markdown", ""):
            stext = syl.read_text(encoding="utf-8", errors="ignore")
            if _has_affirmative_detector_reliance(stext):
                warn("Q4", f"syllabus ({syl.name}) relies on an AI-detection tool as an integrity "
                           "mechanism — the suite does not rely on detection")

    # Q2
    for a in plan:
        if a.get("ai_resilience") not in ("reviewed", "redesigned"):
            block("Q2", f"{a.get('id')} ai_resilience is '{a.get('ai_resilience')}' — the integrity "
                        f"audit has not run on it", [a.get("id")])

    # T2 + Q4 + T1 (artifact-aware)
    for a in plan:
        w = a.get("weight")
        stakes = (a.get("stakes") or "").lower()
        needs_artifact = (w is not None and w >= T2_WEIGHT) or (not is_weighted and stakes == "high")
        if needs_artifact:
            ref = a.get("artifact_ref")
            label = f"{w}%" if w is not None else f"stakes={stakes}"
            if not ref:
                warn("T2", f"{a.get('id')} ({label}) has no rubric/brief artifact_ref", [a.get("id")])
            elif not (base / ref).exists():
                warn("T2", f"{a.get('id')} artifact_ref '{ref}' is missing on disk", [a.get("id")])
        ref = a.get("artifact_ref")
        if ref and (base / ref).exists():
            text = (base / ref).read_text(encoding="utf-8", errors="ignore")
            if _has_affirmative_detector_reliance(text):
                warn("Q4", f"{a.get('id')} artifact ({ref}) relies on an AI-detection tool as an "
                           f"integrity mechanism — the suite does not rely on detection", [a.get("id")])
            if a.get("type") in ("project", "paper") or "brief" in ref.lower():
                missing = [sec for sec, pat in TILT_SECTIONS.items() if not pat.search(text)]
                if missing:
                    block("T1", f"{a.get('id')} brief ({ref}) is missing TILT section(s): "
                                f"{', '.join(missing)}", [a.get("id")])

    # T4 — unresolved markers in student-facing artifacts
    marks = scan(artifact_paths(passport_path))
    if marks:
        warn("T4", f"{len(marks)} unresolved [NEEDS PROFESSOR INPUT]/[VERIFY] marker(s) across "
                   "artifacts — fine for drafts, must be 0 before student release "
                   "(Gate 3.5; run check_content_markers.py --strict)",
             snapshot={"marker_count": len(marks)})

    # W1 — workload re-audit hook
    if (passport.get("workload_audit") or {}).get("estimated_hours_per_week") is None:
        warn("W1", "workload_audit not populated — re-run the workload estimate against built artifacts")

    # honest NOT_EVALUABLE for the judgment-heavy checks
    nevf("Q3", "resilience adequacy of each ≥20% (or high-stakes) assessment — gate_runner + professor judge against ai_era_integrity.md")
    nevf("T3", "syllabus help/late/grading nuance — content judgment")
    nevf("U1-U3/I1-I2", "UDL accessibility + inclusion/tone — advisory, content judgment (never block per protocol)")

    return findings, nev


def _extract_t4_count(stored_finding):
    snap = stored_finding.get("snapshot") or {}
    if isinstance(snap, dict) and snap.get("marker_count") is not None:
        return int(snap["marker_count"])
    m = re.match(r"^\s*(\d+)\s+unresolved", stored_finding.get("detail") or "")
    return int(m.group(1)) if m else None


def suppress_dismissed(findings, passport):
    """Drop findings matching previously dismissed or resolved entries.

    For T4 marker counts, if unresolved markers increased above the dismissed snapshot,
    re-raise T4 rather than silently hiding new markers.
    """
    prior = {}
    for f in ((passport.get("gates") or {}).get("quality_gate") or {}).get("findings") or []:
        if f.get("dismissed") or f.get("resolved"):
            key = (f.get("check_id"), tuple(sorted(f.get("affected_ids") or [])))
            prior[key] = f

    kept, sup = [], []
    for f in findings:
        key = (f["check_id"], tuple(sorted(f["affected_ids"])))
        stored = prior.get(key)
        if not stored:
            kept.append(f)
            continue
        # BLOCK findings require explicit 3-round `resolved`, never casual `dismissed`
        if f.get("severity") == "BLOCK" and not stored.get("resolved"):
            kept.append(f)
            continue
        if f["check_id"] == "T4":
            old_n = _extract_t4_count(stored)
            new_n = _extract_t4_count(f)
            if old_n is not None and new_n is not None and new_n > old_n:
                kept.append(f)  # new unresolved markers appeared since dismissal
                continue
        sup.append(f)
    return kept, sup


def run(path):
    passport = load_passport(path)
    findings, nev = gate_findings(passport, path)
    findings, sup = suppress_dismissed(findings, passport)
    blocks = [f for f in findings if f["severity"] == "BLOCK"]
    warns = [f for f in findings if f["severity"] == "WARN"]
    verdict = "FAIL" if blocks else ("PASS-WITH-WARNINGS" if warns else "PASS")
    return {"verdict": verdict, "findings": findings, "not_evaluable": nev, "suppressed_as_dismissed": sup}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("passport")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = run(args.passport)
    except Exception as ex:
        print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for f in result["findings"] + result["not_evaluable"]:
            ids = ", ".join(f["affected_ids"])
            print(f"[{f['severity']}] {f['check_id']}: {f['detail']}" + (f" ({ids})" if ids else ""))
        for f in result["suppressed_as_dismissed"]:
            print(f"[dismissed/resolved earlier — not re-raised] {f['check_id']}: {f['detail']}")
        print(f"VERDICT: {result['verdict']}")
    return 1 if result["verdict"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
