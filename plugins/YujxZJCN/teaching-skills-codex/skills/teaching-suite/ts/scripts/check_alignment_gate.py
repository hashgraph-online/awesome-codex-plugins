#!/usr/bin/env python3
"""Executable Alignment Gate (Gate 1.5).

Deterministic implementation of shared/alignment_gate_protocol.md checks A1-D3
over a Course Passport. Read-only: reports findings, never edits the passport.

Usage:
  python3 scripts/check_alignment_gate.py path/to/course_passport.yaml [--json]

Exit codes: 0 = PASS / PASS-WITH-WARNINGS · 1 = FAIL (BLOCK findings) · 2 = error

Features (v1.1):
- Regional presets via course.region_preset (US=40%, CN=70%, EU-UK=80% single-item cap)
- Alternative grading models via policies.grading_model (specs/mastery/contract/pass-fail)
- Non-cognitive outcomes via learning_outcomes[].domain (affective/psychomotor)
- Bilingual B1 weak-verb check (EN incl. 'Students will understand...' + ZH with CN nested-verb support)
- Series/milestone weighting (per_item_weight / count / milestones[]) for C3 & D3
- Honors both `dismissed` and 3-round `resolved`, with numeric snapshot guard on D2
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_passport import load_passport, grading_model, NON_WEIGHTED_MODELS  # noqa: E402

EN_LEADIN_RE = re.compile(
    r"^(?:(?:(?:by\s+the\s+end\s+of|upon\s+completion\s+of|after\s+completing)\s+(?:this|the)\s+(?:course|module|unit|lesson),?\s+)?"
    r"(?:students?|learners?|participants?)\s+(?:will\s+)?(?:be\s+able\s+to\s+|can\s+|should\s+)?"
    r"|(?:be\s+able\s+to\s+|to\s+))",
    re.IGNORECASE,
)
BANNED_VERB_RE = re.compile(
    r"^(know|knows|understand|understands|appreciate|appreciates|learn|learns|"
    r"grasp|grasps|realize|realizes|believe|believes|cover|covers|"
    r"be\s+familiar|be\s+aware)\b|^demonstrate\s+(an?\s+)?understanding",
    re.IGNORECASE,
)
ZH_LEADIN_RE = re.compile(r"^(?:学生(?:能够|能|应|可以|将)?|通过本课程(?:的学习)?[,，]?\s*(?:学生)?(?:能够|能|应|可以)?)")
ZH_BANNED_VERB_RE = re.compile(r"^(?:了解|掌握|熟悉|认识|体会|领会)")
ZH_OBSERVABLE_VERB_RE = re.compile(
    r"(?:列举|识别|陈述|解释|概括|比较|对比|总结|阐释|运用|应用|求解|演示|实现|分析|区分|"
    r"诊断|推断|评价|论证|评判|权衡|选择|设计|构建|提出|综合|编写|撰写|推导|证明|计算|评估|调试|测试|验证)"
)

LOW_STAKES_MAX = 10      # weight <= this counts as low-stakes (C3)
HIGH_STAKES_MIN = 20     # weight >= this counts as high-stakes (C3)
MAJOR_WEIGHT = 15        # weight >= this counts as a major deliverable (D3)
SINGLE_WEIGHT_CAP = 40   # C2 default (US)
REGIONAL_WEIGHT_CAPS = {
    "US": 40,
    "CN": 70,
    "EU-UK": 80,
    "custom": 40,
}
WORKLOAD_TOLERANCE = 0.25  # D2
D2_SNAPSHOT_DRIFT = 0.15   # re-raise dismissed D2 if est/target ratio shifts by >15pp


def week_num(week_id):
    m = re.match(r"^W(\d+)$", week_id or "")
    return int(m.group(1)) if m else None


def single_weight_cap(passport):
    course = passport.get("course") or {}
    preset = (course.get("region_preset") or "US").strip()
    cap = REGIONAL_WEIGHT_CAPS.get(preset, SINGLE_WEIGHT_CAP)
    constraints = " ".join(str(c) for c in (course.get("institution_constraints") or []))
    if preset == "EU-UK" and re.search(r"modulpr[üu]fung|100%\s*final", constraints, re.I):
        return 100
    return cap


def _effective_item_weight(a):
    """Per-item weight for C3 low-stakes classification."""
    if a.get("per_item_weight") is not None:
        return a["per_item_weight"]
    w = a.get("weight")
    cnt = a.get("count")
    if w is not None and cnt and cnt > 1:
        return w / cnt
    ms = [m.get("weight") for m in (a.get("milestones") or []) if m.get("weight") is not None]
    if ms:
        return min(ms)
    return w


def _week_weight(a, wid):
    """Weight landing specifically on week `wid` (honors milestones[] and series)."""
    for m in a.get("milestones") or []:
        if m.get("week") == wid and m.get("weight") is not None:
            return m["weight"]
    if a.get("per_item_weight") is not None:
        return a["per_item_weight"]
    w = a.get("weight")
    cnt = a.get("count")
    if w is not None and cnt and cnt > 1:
        return w / cnt
    return w


def _has_weak_verb(stmt):
    s = (stmt or "").strip()
    if not s:
        return False
    # English check (with optional lead-in stripped)
    en = EN_LEADIN_RE.sub("", s).strip()
    if BANNED_VERB_RE.match(en) or BANNED_VERB_RE.match(s):
        return True
    # Chinese check (allowing compliant nested phrasing with an observable verb)
    zh = ZH_LEADIN_RE.sub("", s).strip()
    if ZH_BANNED_VERB_RE.match(zh):
        if ZH_OBSERVABLE_VERB_RE.search(zh):
            return False  # compliant CN nested phrasing (shared/regional_presets.md)
        return True
    return False


def gate_findings(passport):
    """Return (findings, not_evaluable) lists of dicts shaped like passport gate findings."""
    findings, nev = [], []

    def block(check, detail, ids, snapshot=None):
        entry = {"check_id": check, "severity": "BLOCK", "detail": detail,
                 "affected_ids": sorted(set(ids))}
        if snapshot is not None:
            entry["snapshot"] = snapshot
        findings.append(entry)

    def warn(check, detail, ids, snapshot=None):
        entry = {"check_id": check, "severity": "WARN", "detail": detail,
                 "affected_ids": sorted(set(ids))}
        if snapshot is not None:
            entry["snapshot"] = snapshot
        findings.append(entry)

    def not_evaluable(check, detail, ids=None):
        nev.append({"check_id": check, "severity": "NOT_EVALUABLE", "detail": detail,
                    "affected_ids": sorted(set(ids or []))})

    los = passport.get("learning_outcomes") or []
    plan = passport.get("assessment_plan") or []
    weeks = passport.get("schedule") or []
    a_by_id = {a.get("id"): a for a in plan}
    lo_by_id = {o.get("id"): o for o in los}
    gmodel = grading_model(passport)
    is_weighted = gmodel not in NON_WEIGHTED_MODELS
    cap = single_weight_cap(passport)

    # Empty-course guards (an empty course must never earn PASS)
    if not los:
        block("A1", "learning_outcomes is empty — a course design requires at least one outcome", [])
    if not weeks:
        block("A2", "schedule is empty — outcomes cannot be taught without a schedule", [])
    if not plan:
        block("A3", "assessment_plan is empty — outcomes cannot be evidenced without assessments", [])

    # Due weeks per assessment, from the schedule (authoritative).
    due_weeks = {}
    for w in weeks:
        n = week_num(w.get("id"))
        for aid in w.get("assessments_due") or []:
            if n is not None:
                due_weeks.setdefault(aid, []).append(n)

    # --- A. Constructive alignment triangle ---
    for o in los:
        if not o.get("assessed_by"):
            block("A1", f"{o['id']} has empty assessed_by — outcome is never assessed", [o["id"]])
        if not o.get("taught_in"):
            block("A2", f"{o['id']} has empty taught_in — outcome is never taught", [o["id"]])
    for a in plan:
        if not a.get("outcomes_assessed"):
            block("A3", f"{a['id']} maps to no outcome", [a["id"]])
    for w in weeks:
        if not w.get("outcomes") and w.get("tag") != "logistics":
            warn("A4", f"{w['id']} maps to no outcome and is not tagged logistics", [w["id"]])
    # A5 (lenient series rule — unscheduled assessments report NOT_EVALUABLE)
    for a in plan:
        dws = due_weeks.get(a.get("id"))
        if not dws:
            not_evaluable("A5", f"{a['id']} has no due week in schedule[].assessments_due — cannot verify teaching precedes assessment", [a["id"]])
            continue
        last_due = max(dws)
        for lo_id in a.get("outcomes_assessed") or []:
            lo = lo_by_id.get(lo_id)
            taught = [week_num(x) for x in (lo or {}).get("taught_in") or []]
            taught = [t for t in taught if t is not None]
            if lo and taught and last_due < min(taught):
                warn("A5", f"{a['id']} (last due W{last_due}) assesses {lo_id}, "
                           f"first taught W{min(taught)}", [a["id"], lo_id])

    # --- B. Outcome quality ---
    for o in los:
        stmt = (o.get("statement") or "").strip()
        if _has_weak_verb(stmt):
            warn("B1", f"{o['id']} uses a non-measurable operative verb: \"{stmt[:60]}…\"", [o["id"]])
        domain = (o.get("domain") or "cognitive").lower()
        if domain == "cognitive":
            if not o.get("bloom_level"):
                block("B2", f"{o['id']} has no bloom_level", [o["id"]])
        else:
            if not o.get("domain_level") and not o.get("bloom_level"):
                block("B2", f"{o['id']} ({domain}) has neither domain_level nor bloom_level", [o["id"]])

    cog_los = [o for o in los if (o.get("domain") or "cognitive").lower() == "cognitive"]
    blooms = {o.get("bloom_level") for o in cog_los if o.get("bloom_level")}
    if cog_los and blooms and blooms <= {"remember", "understand"}:
        warn("B3", "no cognitive outcome above remember/understand — may be right for an intro "
                   "survey course; professor decides", [o["id"] for o in cog_los])
    if los and (len(los) < 3 or len(los) > 12):
        warn("B4", f"{len(los)} outcomes (3-8 typical"
                   f"{'; >12 usually means topics restated as outcomes' if len(los) > 12 else '; <3 may be under-specified'})",
             [o["id"] for o in los])

    # --- C. Assessment structure ---
    if plan:
        if is_weighted:
            null_w = [a["id"] for a in plan if a.get("weight") is None]
            if null_w:
                block("C1", "assessment weight is null under weighted grading_model", null_w)
            else:
                total = sum(a.get("weight") or 0 for a in plan)
                if abs(total - 100) > 0.01:
                    block("C1", f"weights sum to {total}, expected 100", [a["id"] for a in plan])
            for a in plan:
                if (a.get("weight") or 0) > cap:
                    preset = ((passport.get("course") or {}).get("region_preset") or "US")
                    warn("C2", f"{a['id']} carries {a['weight']}% (> {cap}% cap for {preset} preset)", [a["id"]])
        else:
            # Non-weighted grading model (specs/mastery/contract/pass-fail): C1 exempted
            for a in plan:
                if a.get("weight") is not None and a["weight"] > cap:
                    warn("C2", f"{a['id']} carries {a['weight']}% (> {cap}%)", [a["id"]])

        # C3: a low-stakes assessment must be due strictly before the first high-stakes one
        # Evaluate per-deliverable / per-milestone weights so a 10x2%=20% series or a
        # 5% early milestone of a 30% project is never falsely classified as high-stakes.
        high_items = []
        high_weeks = []
        low_weeks = []
        for a in plan:
            aid = a["id"]
            stakes = (a.get("stakes") or "").lower()
            eff_w = _effective_item_weight(a)
            ms_weights = [m.get("weight") for m in (a.get("milestones") or []) if m.get("weight") is not None]
            max_deliverable_w = max(ms_weights) if ms_weights else eff_w
            is_high_any = (stakes == "high") or (max_deliverable_w is not None and max_deliverable_w >= HIGH_STAKES_MIN)
            if is_high_any:
                high_items.append(aid)

            for wn in due_weeks.get(aid) or []:
                wid = f"W{wn}"
                ww = _week_weight(a, wid)
                occ_high = (stakes == "high" and (ww is None or ww >= HIGH_STAKES_MIN)) or (ww is not None and ww >= HIGH_STAKES_MIN)
                occ_low = (stakes == "low") or (ww is not None and ww <= LOW_STAKES_MAX)
                if occ_high:
                    high_weeks.append(wn)
                if occ_low:
                    low_weeks.append(wn)

        if high_items:
            if not due_weeks:
                not_evaluable("C3", "no assessments_due entries in the schedule — cannot evaluate early low-stakes calibration")
            elif not high_weeks:
                not_evaluable("C3", "high-stakes assessments have no due weeks in schedule")
            elif not low_weeks or min(low_weeks) >= min(high_weeks):
                warn("C3", f"first high-stakes assessment (W{min(high_weeks)}) is not preceded by "
                           "any low-stakes one — students get no calibration", [],
                     snapshot={"first_high_week": min(high_weeks),
                               "first_low_week": min(low_weeks) if low_weeks else None})
        elif not is_weighted and not any(a.get("stakes") for a in plan):
            not_evaluable("C3", f"grading_model='{gmodel}' has no stakes tags — add stakes: low/high to check C3")

        # C4: evaluate/create cognitive outcomes assessed only by exam/quiz
        for o in cog_los:
            if o.get("bloom_level") in ("evaluate", "create"):
                types = {a_by_id[aid].get("type") for aid in (o.get("assessed_by") or [])
                         if aid in a_by_id}
                if types and types <= {"exam", "quiz"}:
                    warn("C4", f"{o['id']} ({o['bloom_level']}) is assessed only by "
                               f"{sorted(types)} — artifact-level outcomes need "
                               "artifact-producing evidence", [o["id"]])

    # --- D. Workload ---
    wa = passport.get("workload_audit") or {}
    est, target = wa.get("estimated_hours_per_week"), wa.get("credit_hour_target")
    if est is None:
        block("D1", "workload_audit.estimated_hours_per_week not computed", [])
    elif target is None:
        not_evaluable("D2", "credit_hour_target not set — cannot judge range")
    elif target > 0 and abs(est - target) > WORKLOAD_TOLERANCE * target:
        ratio = round(est / target, 3)
        warn("D2", f"estimated {est} h/wk vs target {target} h/wk "
                   f"(outside ±{int(WORKLOAD_TOLERANCE * 100)}%)", [],
             snapshot={"estimated_hours_per_week": est, "credit_hour_target": target, "ratio": ratio})
    # D3: two major deliverables due the same week
    for w in weeks:
        majors = []
        for aid in w.get("assessments_due") or []:
            if aid not in a_by_id:
                continue
            a = a_by_id[aid]
            ww = _week_weight(a, w["id"])
            if (ww is not None and ww >= MAJOR_WEIGHT) or (ww is None and (a.get("stakes") or "").lower() == "high"):
                majors.append(aid)
        if len(majors) >= 2:
            warn("D3", f"{w['id']} has {len(majors)} major deliverables due "
                       f"({', '.join(sorted(majors))})", majors + [w["id"]])

    return findings, nev


def _extract_d2_ratio(stored_finding):
    snap = stored_finding.get("snapshot") or {}
    if isinstance(snap, dict) and snap.get("ratio") is not None:
        return float(snap["ratio"])
    if isinstance(snap, dict) and snap.get("estimated_hours_per_week") and snap.get("credit_hour_target"):
        return float(snap["estimated_hours_per_week"]) / float(snap["credit_hour_target"])
    m = re.search(r"(\d+(?:\.\d+)?)\s*h/wk\s*vs\s*(?:credit-hour\s*)?target\s*(\d+(?:\.\d+)?)",
                  stored_finding.get("detail") or "", re.I)
    if m and float(m.group(2)) > 0:
        return float(m.group(1)) / float(m.group(2))
    return None


def _extract_c3_high_week(stored_finding):
    snap = stored_finding.get("snapshot") or {}
    if isinstance(snap, dict) and snap.get("first_high_week") is not None:
        return int(snap["first_high_week"])
    m = re.search(r"\bW(\d+)\b", stored_finding.get("detail") or "")
    return int(m.group(1)) if m else None


def suppress_dismissed(findings, passport):
    """Drop findings whose (check_id, affected_ids) match a previously dismissed or resolved entry.

    - `dismissed` applies to WARN findings only (per shared/alignment_gate_protocol.md);
      `resolved` (3-round professor escalation) may close either WARN or BLOCK findings.
    - For course-level D2 and C3 warnings, checks numeric snapshots so a prior dismissal
      never permanently masks a materially worse workload overload or earlier high-stakes exam.
    """
    prior = {}
    for f in ((passport.get("gates") or {}).get("alignment_gate") or {}).get("findings") or []:
        if f.get("dismissed") or f.get("resolved"):
            key = (f.get("check_id"), tuple(sorted(f.get("affected_ids") or [])))
            prior[key] = f

    kept, suppressed = [], []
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
        if f["check_id"] == "D2":
            old_ratio = _extract_d2_ratio(stored)
            new_ratio = _extract_d2_ratio(f)
            if old_ratio is not None and new_ratio is not None and abs(new_ratio - old_ratio) > D2_SNAPSHOT_DRIFT:
                kept.append(f)  # workload changed materially since dismissal — re-raise!
                continue
        if f["check_id"] == "C3":
            old_hw = _extract_c3_high_week(stored)
            new_hw = _extract_c3_high_week(f)
            if old_hw is not None and new_hw is not None and new_hw < old_hw:
                kept.append(f)  # first high-stakes assessment moved earlier — re-raise!
                continue
        suppressed.append(f)
    return kept, suppressed


def run(path):
    passport = load_passport(path)
    findings, nev = gate_findings(passport)
    findings, suppressed = suppress_dismissed(findings, passport)
    blocks = [f for f in findings if f["severity"] == "BLOCK"]
    warns = [f for f in findings if f["severity"] == "WARN"]
    verdict = "FAIL" if blocks else ("PASS-WITH-WARNINGS" if warns else "PASS")
    return {"verdict": verdict, "findings": findings, "not_evaluable": nev,
            "suppressed_as_dismissed": suppressed}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("passport", help="path to course_passport.yaml")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        result = run(args.passport)
    except Exception as e:
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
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
