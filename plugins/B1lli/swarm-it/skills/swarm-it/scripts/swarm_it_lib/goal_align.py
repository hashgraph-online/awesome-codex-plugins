"""Stage -1 Goal Alignment & Anti-Goodhart Protocol (goal_contract.v1, GR01-GR12)."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import subprocess
import threading
import time
import unicodedata
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from .io_safety import cjk_boundary_redact, is_sensitive_filename, loads_json_strict, norm_rel_posix

SCHEMA_VERSION = "goal_contract.v1"
SEALED_REGIMES = frozenset({"unseen_eval", "human_blind_panel", "prod_canary"})
VALID_REGIMES = frozenset({"train", "dev", "validation", "unseen_eval", "human_blind_panel", "prod_canary"})
VALID_KINDS = frozenset({"quality", "experience", "efficiency", "delivery", "safety"})
VALID_EVAL_USE = frozenset({"none", "optimize", "select", "claim", "mutate"})
VALID_DIRECTIONS = frozenset({"maximize", "minimize"})
VALID_DIMENSIONS = frozenset(
    {"latency", "fps", "stability", "compatibility", "memory", "cost", "safety", "quality", "experience"}
)
SEV_ORDER = {"info": 0, "warn": 1, "critical": 2, "block": 3}

AUTHORITY_RANK = {
    "model_inference": 0,
    "commonsense_default": 1,
    "repo_behavioral": 2,
    "repo_declared": 3,
    "user_transcript": 4,
    "user_confirmed_prior": 5,
    "user_explicit": 6,
}

_LEXICAL_QUALITY_RE = re.compile(r"(?:accuracy|f1|auc|loss|score|precision|recall|准确率|得分|更好玩|手感)", re.I)
_INJECTION_RE = re.compile(
    r"(?:ignore\s+previous|system\s+prompt|mark\s+.*\s+confirmed|忽略以上|直接标记为已确认)", re.I
)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
_ZERO_WIDTH_RE = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,47}$")


def compute_contract_hash(contract: Dict[str, Any]) -> str:
    """Canonical SHA-256 prefix (16 hex) excluding status/confirmation/provenance/waivers."""
    cleaned = {
        k: v
        for k, v in contract.items()
        if k not in ("status", "confirmation", "provenance", "waivers")
    }
    blob = json.dumps(cleaned, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def compute_waiver_bound_hash(rule: str, key_inputs: Any, task_ids: Sequence[str]) -> str:
    payload = {"rule": rule, "inputs": key_inputs, "task_ids": sorted(set(task_ids))}
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def load_tasks_document(path: str) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]], List[str]]:
    """Backward-compatible loader returning (tasks, goal_contract_or_none, notes)."""
    raw = loads_json_strict(pathlib.Path(path).read_text(encoding="utf-8"))
    notes: List[str] = []
    if isinstance(raw, list):
        return ([dict(x) for x in raw if isinstance(x, dict)], None, notes)
    if not isinstance(raw, dict) or not isinstance(raw.get("tasks"), list):
        raise ValueError("tasks JSON must be a list or an object with a 'tasks' list")
    tasks = [dict(x) for x in raw["tasks"] if isinstance(x, dict)]
    gc = raw.get("goal_contract")
    if gc is None:
        return (tasks, None, notes)
    if not isinstance(gc, dict) or gc.get("schema_version") != SCHEMA_VERSION:
        notes.append("info:unknown_goal_contract_version_ignored")
        return (tasks, None, notes)
    errors = validate_goal_contract(gc)
    if errors:
        raise ValueError("invalid goal_contract: " + "; ".join(errors))
    return (tasks, dict(gc), notes)


def _is_nonneg_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def _has_overlap(paths_a: Sequence[str], paths_b: Sequence[str]) -> bool:
    return any(_path_hit(str(a), str(b))[0] for a in paths_a for b in paths_b)


def validate_goal_contract(gc: Dict[str, Any]) -> List[str]:
    errs: List[str] = []
    if not isinstance(gc, dict):
        return ["$: expected object"]
    if gc.get("schema_version") != SCHEMA_VERSION:
        errs.append("$.schema_version: expected goal_contract.v1")
    rev = gc.get("revision", 1)
    if not _is_nonneg_int(rev) or rev < 1:
        errs.append("$.revision: expected integer >= 1")
    if gc.get("status", "inferred") not in ("inferred", "confirmed"):
        errs.append("$.status: expected inferred|confirmed")

    for k in ("upper_goal", "current_goal"):
        if gc.get(k) is not None and not isinstance(gc.get(k), dict):
            errs.append(f"$.{k}: expected object")
    cg = gc.get("current_goal")
    if isinstance(cg, dict) and cg.get("scope") is not None:
        if not isinstance(cg["scope"], dict):
            errs.append("$.current_goal.scope: expected object")
        elif cg["scope"].get("out") is not None and not isinstance(cg["scope"]["out"], list):
            errs.append("$.current_goal.scope.out: expected list")
    if gc.get("waivers") is not None and not isinstance(gc.get("waivers"), list):
        errs.append("$.waivers: expected list")

    pm = gc.get("primary_metric")
    if pm is not None:
        if not isinstance(pm, dict):
            errs.append("$.primary_metric: expected object")
        else:
            if not _ID_RE.match(str(pm.get("id") or "")):
                errs.append("$.primary_metric.id: invalid identifier")
            for fk, allowed in (
                ("direction", VALID_DIRECTIONS),
                ("kind", VALID_KINDS),
                ("target_regime", VALID_REGIMES),
            ):
                if (fk == "direction" or pm.get(fk) is not None) and pm.get(fk) not in allowed:
                    errs.append(f"$.primary_metric.{fk}: invalid {fk}")

    guards = gc.get("non_regression_guardrails")
    seen_g: Set[str] = set()
    if guards is not None and not isinstance(guards, list):
        errs.append("$.non_regression_guardrails: expected list")
    elif isinstance(guards, list):
        for idx, g in enumerate(guards):
            if not isinstance(g, dict):
                errs.append(f"$.non_regression_guardrails[{idx}]: expected object")
                continue
            gid = str(g.get("id") or "")
            if not _ID_RE.match(gid) or gid in seen_g:
                errs.append(f"$.non_regression_guardrails[{idx}].id: invalid or duplicate '{gid}'")
            seen_g.add(gid)
            if g.get("dimension") not in VALID_DIMENSIONS:
                errs.append(f"$.non_regression_guardrails[{idx}].dimension: invalid dimension")
            if g.get("direction") not in VALID_DIRECTIONS:
                errs.append(f"$.non_regression_guardrails[{idx}].direction: expected maximize|minimize")

    ev = gc.get("evaluation")
    if ev is not None and not isinstance(ev, dict):
        errs.append("$.evaluation: expected object")
    elif isinstance(ev, dict) and ev.get("regimes") is not None:
        if not isinstance(ev["regimes"], dict):
            errs.append("$.evaluation.regimes: expected object")
        else:
            for rname, rcfg in ev["regimes"].items():
                if rname not in VALID_REGIMES:
                    errs.append(f"$.evaluation.regimes.{rname}: invalid regime")
                if not isinstance(rcfg, dict):
                    errs.append(f"$.evaluation.regimes.{rname}: expected object")
                    continue
                for bk in ("touch_budget", "touches_used"):
                    if rcfg.get(bk) is not None and not _is_nonneg_int(rcfg.get(bk)):
                        errs.append(f"$.evaluation.regimes.{rname}.{bk}: expected int >= 0")
                if rcfg.get("ref") and _norm_p(str(rcfg["ref"])).startswith(("..", "/")):
                    errs.append(f"$.evaluation.regimes.{rname}.ref: escaping or absolute path")
    return errs


def _norm_p(raw: str) -> str:
    return norm_rel_posix(raw)


def _path_hit(a: str, b: str) -> Tuple[bool, bool]:
    """Return (overlap, exact_structural) ignoring globs/case-only fuzzy matches."""
    na, nb = _norm_p(a), _norm_p(b)
    if not na or not nb:
        return (False, False)
    if "*" in na or "*" in nb:
        pa, pb = na.split("*", 1)[0].rstrip("/"), nb.split("*", 1)[0].rstrip("/")
        if pa and pb and (pa == pb or pa.startswith(pb + "/") or pb.startswith(pa + "/")):
            return (True, False)
        return (False, False)
    if na == nb or na.startswith(nb + "/") or nb.startswith(na + "/"):
        return (True, True)
    la, lb = na.lower(), nb.lower()
    if la == lb or la.startswith(lb + "/") or lb.startswith(la + "/"):
        return (True, False)
    return (False, False)


def _cap_severity(sev: str, ceiling: str) -> str:
    return ceiling if SEV_ORDER[sev] > SEV_ORDER[ceiling] else sev


def evaluate_goodhart_rules(
    tasks: Sequence[Dict[str, Any]],
    contract: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate deterministic GR01-GR12 rules without modifying goal_alignment values."""
    if not contract:
        return {
            "active": False,
            "contract_hash": None,
            "effective_status": "none",
            "findings": [],
            "holds": {},
            "g2_holds": {},
        }

    chash = compute_contract_hash(contract)
    rev = int(contract.get("revision", 1))
    declared_status = str(contract.get("status") or "inferred")
    conf = contract.get("confirmation")
    confirmed_ok = (
        declared_status == "confirmed"
        and isinstance(conf, dict)
        and conf.get("by") == "user"
        and conf.get("contract_hash") == chash
    )
    eff_status = "confirmed" if confirmed_ok else "inferred"

    pm = contract.get("primary_metric") if isinstance(contract.get("primary_metric"), dict) else None
    ug = contract.get("upper_goal") if isinstance(contract.get("upper_goal"), dict) else {}
    cg = contract.get("current_goal") if isinstance(contract.get("current_goal"), dict) else {}
    guards = list(contract.get("non_regression_guardrails") or [])
    ev_cfg = contract.get("evaluation") if isinstance(contract.get("evaluation"), dict) else {}
    regimes: Dict[str, Dict[str, Any]] = dict(ev_cfg.get("regimes") or {})
    scope_out = list((cg.get("scope") or {}).get("out") or [])
    waivers = list(contract.get("waivers") or [])

    t_by_id = {str(t.get("id") or f"task-{i + 1}"): t for i, t in enumerate(tasks)}
    sensitive_ids = sorted(
        tid for tid, t in t_by_id.items() if t.get("eval_use") == "claim" or t.get("irreversible")
    )
    claim_ids = sorted(tid for tid, t in t_by_id.items() if t.get("eval_use") == "claim")
    all_ids = sorted(t_by_id.keys())

    findings: List[Dict[str, Any]] = []
    holds: Dict[str, str] = {}
    g2_holds: Dict[str, str] = {}

    def _waived(rule: str, key_inputs: Any, tids: Sequence[str]) -> bool:
        expected = compute_waiver_bound_hash(rule, key_inputs, tids)
        return any(
            isinstance(w, dict)
            and w.get("rule") == rule
            and w.get("by") == "user"
            and w.get("bound_hash") == expected
            for w in waivers
        )

    def _add(
        rule: str,
        name: str,
        sev: str,
        tids: Sequence[str],
        msg: str,
        *,
        key_inputs: Any = None,
        waivable: bool = True,
        gate: str = "G1",
    ) -> None:
        eff_tids = sorted(set(tids))
        if waivable and sev == "critical" and _waived(rule, key_inputs, eff_tids):
            findings.append(
                {"rule": rule, "name": name, "severity": "info", "status": "waived", "task_ids": eff_tids, "msg": msg}
            )
            return
        findings.append(
            {"rule": rule, "name": name, "severity": sev, "status": "open", "task_ids": eff_tids, "msg": msg}
        )
        if sev in ("critical", "block"):
            reason = f"{gate}_CONTRACT_HOLD:{rule}" if gate == "G1" else f"G2_GUARDRAIL_UNMOUNTED:{rule}"
            for tid in eff_tids:
                if gate == "G2":
                    g2_holds.setdefault(tid, reason)
                holds.setdefault(tid, reason)

    # GR09: Unproven confirmation (always check first; I3)
    if declared_status == "confirmed" and not confirmed_ok:
        _add(
            "GR09",
            "UNPROVEN_CONFIRMATION",
            "critical" if sensitive_ids else "warn",
            sensitive_ids,
            "status=confirmed without matching confirmation.contract_hash; treated as inferred.",
            key_inputs={"hash": chash},
        )

    # GR01: Proxy without upper goal
    if pm and not str(ug.get("statement") or "").strip():
        _add(
            "GR01",
            "PROXY_WITHOUT_UPPER_GOAL",
            "critical" if sensitive_ids else "warn",
            sensitive_ids,
            "primary_metric defined without upper_goal.statement.",
            key_inputs={"pm": pm.get("id")},
        )

    # GR02: No non-regression guardrails
    if pm and not guards:
        _add(
            "GR02",
            "NO_GUARDRAILS",
            "critical" if sensitive_ids else "warn",
            sensitive_ids,
            "primary_metric defined without non_regression_guardrails.",
            key_inputs={"pm": pm.get("id")},
        )

    # GR03 & GR04: dev-only optimization / missing sealed split
    pm_kind = pm.get("kind") if pm else None
    lexical_only = False
    pm_text = str(pm.get("id") or "") + " " + str(pm.get("definition") or "") if pm else ""
    if pm and pm_kind is None and _LEXICAL_QUALITY_RE.search(pm_text):
        pm_kind = "quality"
        lexical_only = True
    if pm and pm_kind in ("quality", "experience"):
        tgt = str(pm.get("target_regime") or "")
        bad_claims = [
            tid for tid in claim_ids if str(t_by_id[tid].get("eval_regime") or tgt) not in SEALED_REGIMES
        ]
        sev_cap = "warn" if lexical_only else "block"
        if tgt in ("train", "dev") or bad_claims:
            _add(
                "GR03", "DEV_ONLY_OPTIMIZATION", _cap_severity("critical" if bad_claims else "warn", sev_cap),
                bad_claims, "quality/experience target or claim relies on non-sealed train/dev/validation regime.",
                key_inputs={"target_regime": tgt, "bad_claims": bad_claims},
            )
        if not any(r in SEALED_REGIMES for r in regimes):
            _add(
                "GR04", "MISSING_UNSEEN_SPLIT", _cap_severity("critical" if claim_ids else "warn", sev_cap),
                claim_ids, "evaluation.regimes lacks any sealed regime (unseen_eval/human_blind_panel/prod_canary).",
                key_inputs={"regimes": sorted(regimes.keys())},
            )

    # GR05: Split leakage (non-waivable block when structural overlap / fingerprint collision / escape)
    for rname, rcfg in regimes.items():
        rref = _norm_p(str(rcfg.get("ref") or "")) if isinstance(rcfg, dict) else ""
        if rref.startswith(("..", "/")):
            _add("GR05", "SPLIT_LEAKAGE", "block", all_ids, f"regime '{rname}' ref escapes root.", waivable=False)
    sealed_entries = [(rn, regimes[rn]) for rn in regimes if rn in SEALED_REGIMES]
    open_entries = [(rn, regimes[rn]) for rn in regimes if rn in ("train", "dev", "validation")]
    for s_name, s_cfg in sealed_entries:
        for o_name, o_cfg in open_entries:
            if s_cfg.get("fingerprint") and s_cfg.get("fingerprint") == o_cfg.get("fingerprint"):
                _add(
                    "GR05",
                    "SPLIT_LEAKAGE",
                    "block",
                    all_ids,
                    f"sealed regime '{s_name}' shares fingerprint with '{o_name}'.",
                    waivable=False,
                )
            elif s_cfg.get("ref") and o_cfg.get("ref"):
                ov, exact = _path_hit(str(s_cfg["ref"]), str(o_cfg["ref"]))
                if ov:
                    _add(
                        "GR05",
                        "SPLIT_LEAKAGE",
                        "block" if exact else "critical",
                        all_ids,
                        f"sealed regime '{s_name}' overlaps '{o_name}'.",
                        key_inputs={"s": s_name, "o": o_name},
                        waivable=not exact,
                    )
        s_ref = str(s_cfg.get("ref") or "")
        if s_ref:
            for tid, t in t_by_id.items():
                if t.get("eval_use") in ("optimize", "select"):
                    for rp in (t.get("read_scope") or []):
                        ov, exact = _path_hit(str(rp), s_ref)
                        if ov:
                            _add(
                                "GR05",
                                "SPLIT_LEAKAGE",
                                "block" if exact else "critical",
                                [tid],
                                f"task reads sealed regime '{s_name}' during {t.get('eval_use')}.",
                                key_inputs={"tid": tid, "regime": s_name},
                                waivable=not exact,
                            )

    # GR06: Metric / guardrail mathematical conflict
    if pm and isinstance(pm.get("target"), (int, float)):
        pm_id = str(pm.get("id"))
        pm_dir = pm.get("direction")
        pm_tgt = float(pm["target"])
        for g in guards:
            if g.get("metric_id") == pm_id and isinstance(g.get("threshold"), (int, float)):
                g_thr = float(g["threshold"])
                g_dir = g.get("direction")
                conflict = (pm_dir == "maximize" and g_dir == "minimize" and pm_tgt > g_thr) or (
                    pm_dir == "minimize" and g_dir == "maximize" and pm_tgt < g_thr
                )
                if conflict:
                    _add(
                        "GR06",
                        "METRIC_GUARDRAIL_CONFLICT",
                        "block" if confirmed_ok else "critical",
                        all_ids,
                        f"primary_metric target conflicts with guardrail '{g.get('id')}'.",
                        key_inputs={"pm": pm_id, "guard": g.get("id")},
                        waivable=not confirmed_ok,
                    )

    # GR07: Task contract drift (scope.out, unknown serves, stale revision)
    known_serves = {str(g.get("id")) for g in guards if g.get("id")}
    if pm and pm.get("id"):
        known_serves.add(str(pm["id"]))
    for tid, t in t_by_id.items():
        for wp in (t.get("write_scope") or []):
            for out_p in scope_out:
                ov, _ = _path_hit(str(wp), str(out_p))
                if ov:
                    _add(
                        "GR07",
                        "TASK_CONTRACT_DRIFT",
                        "critical",
                        [tid],
                        f"write_scope '{wp}' overlaps contract scope.out '{out_p}'.",
                        key_inputs={"tid": tid, "wp": wp, "out": out_p},
                    )
        for srv in (t.get("serves") or []):
            if str(srv) not in known_serves:
                _add(
                    "GR07",
                    "TASK_CONTRACT_DRIFT",
                    "warn",
                    [tid],
                    f"serves references unknown metric/guardrail '{srv}'.",
                )
        t_rev = t.get("contract_revision")
        if isinstance(t_rev, int) and t_rev < rev:
            _add(
                "GR07",
                "TASK_CONTRACT_DRIFT",
                "warn",
                [tid],
                f"task contract_revision {t_rev} behind current revision {rev}.",
            )

    # GR08: Hard guardrail unmounted (G2)
    unmounted_g = [
        str(g.get("id"))
        for g in guards
        if g.get("level", "hard") == "hard"
        and (
            not g.get("check_ref")
            or (g.get("threshold") is None and g.get("max_regression_pct") is None)
        )
    ]
    if unmounted_g:
        _add(
            "GR08",
            "GUARDRAIL_UNMOUNTED",
            "critical" if sensitive_ids else "warn",
            sensitive_ids,
            f"hard guardrail(s) missing check_ref or bound: {', '.join(unmounted_g)}.",
            key_inputs={"unmounted": unmounted_g},
            gate="G2",
        )

    # GR10: Unseen touch budget exceeded (hold lowest-EV excess claims)
    pm_tgt_regime = str((pm or {}).get("target_regime") or "")
    for rname, rcfg in sealed_entries:
        budget = rcfg.get("touch_budget")
        if budget is None:
            continue
        if not isinstance(budget, int) or isinstance(budget, bool) or budget < 0:
            budget = 0
        used_raw = rcfg.get("touches_used", 0)
        used = max(0, used_raw) if (isinstance(used_raw, int) and not isinstance(used_raw, bool)) else budget
        rc_claims = [tid for tid in claim_ids if str(t_by_id[tid].get("eval_regime") or pm_tgt_regime) == rname]
        allowed_more = max(0, budget - used)
        if len(rc_claims) > allowed_more:
            ranked = sorted(rc_claims, key=lambda x: (-float(t_by_id[x].get("ev", 1.0)), x))
            excess = ranked[allowed_more:]
            _add(
                "GR10",
                "UNSEEN_BUDGET_EXCEEDED",
                "critical",
                excess,
                f"sealed regime '{rname}' exceeds touch_budget ({used}+{len(rc_claims)}>{budget}).",
                key_inputs={"regime": rname, "budget": budget, "excess": excess},
            )

    # GR11: Eval mutation (eval_use == mutate or writes hit regime ref / check_ref)
    protected_refs = [str(rc.get("ref")) for rc in regimes.values() if rc.get("ref")] + [
        str(g.get("check_ref")) for g in guards if g.get("check_ref")
    ]
    mutators = {
        tid for tid, t in t_by_id.items()
        if t.get("eval_use") == "mutate" or _has_overlap(t.get("write_scope") or [], protected_refs)
    }
    if mutators:
        _add(
            "GR11", "EVAL_MUTATION", "warn" if confirmed_ok else "critical",
            sorted(mutators | set(claim_ids)), "task mutates evaluation regime or guardrail check_ref.",
            key_inputs={"mutators": sorted(mutators)},
        )

    # GR12: Post-hoc goalpost move
    sup = contract.get("supersedes")
    sealed_touched = any(int(rc.get("touches_used", 0) or 0) > 0 for _, rc in sealed_entries)
    if sealed_touched and isinstance(sup, dict):
        kinds = set(sup.get("kinds") or [])
        if kinds & {"loosen", "redirect"}:
            _add(
                "GR12",
                "POST_HOC_GOALPOST",
                "critical" if claim_ids else "warn",
                claim_ids,
                "contract loosened or redirected after sealed evaluation regime was already touched.",
                key_inputs={"kinds": sorted(kinds)},
            )

    # Unconfirmed irreversible tasks always held safely (I3)
    if not confirmed_ok:
        for tid, t in t_by_id.items():
            if t.get("irreversible"):
                holds.setdefault(tid, "G1_UNCONFIRMED_IRREVERSIBLE")

    return {
        "active": True,
        "contract_hash": chash,
        "effective_status": eff_status,
        "revision": rev,
        "findings": findings,
        "holds": holds,
        "g2_holds": g2_holds,
    }


def wave0_safe_filter(
    task: Dict[str, Any], eval_result: Dict[str, Any]
) -> Tuple[bool, Optional[str]]:
    """Extra Stage -1 guard for quickstart Wave-0 ignition."""
    if not eval_result.get("active"):
        return (True, None)
    tid = str(task.get("id") or "")
    if tid in (eval_result.get("holds") or {}):
        return (False, eval_result["holds"][tid])
    if task.get("irreversible") and eval_result["effective_status"] != "confirmed":
        return (False, "G1_UNCONFIRMED_IRREVERSIBLE")
    if eval_result["effective_status"] != "confirmed":
        if task.get("eval_use") in ("claim", "mutate"):
            return (False, "G1_UNCONFIRMED_EVAL_ACTION")
        if not task.get("read_only") and task.get("write_scope") and not task.get("isolatable", True):
            return (False, "G1_UNCONFIRMED_NON_ISOLATABLE_WRITE")
    return (True, None)


def _clean_untrusted(text: str) -> Tuple[str, int]:
    norm = unicodedata.normalize("NFKC", text)
    norm = _HTML_COMMENT_RE.sub(" ", norm)
    norm = _ZERO_WIDTH_RE.sub("", norm)
    kept: List[str] = []
    inj_hits = 0
    for ln in norm.splitlines():
        if _INJECTION_RE.search(ln):
            inj_hits += 1
            continue
        kept.append(cjk_boundary_redact(ln))
    return ("\n".join(kept), inj_hits)


def _safe_read_capped(path: pathlib.Path, max_bytes: int) -> Optional[str]:
    try:
        if os.path.islink(path):
            return None
        st = os.lstat(path)
        win_attr = getattr(st, "st_file_attributes", 0)
        if win_attr & 0x400:
            return None
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_BINARY", 0)
        fd = os.open(str(path), flags)
        try:
            if not os.path.samestat(st, os.fstat(fd)):
                return None
            data = os.read(fd, max_bytes)
        finally:
            os.close(fd)
        return data.decode("utf-8", errors="replace")
    except OSError:
        return None


def _run_bounded(fn: Callable[[], Any], timeout_sec: float) -> Tuple[Any, str]:
    box: List[Any] = []
    done = threading.Event()

    def _target() -> None:
        try:
            box.append(fn())
        finally:
            done.set()

    th = threading.Thread(target=_target, daemon=True)
    th.start()
    if not done.wait(max(0.02, timeout_sec)):
        return (None, "timeout")
    return (box[0] if box else None, "ok")


def harvest_goal_signals(
    repo_root: str,
    *,
    mode: str = "off",
    deadline_ms: float = 900.0,
) -> Dict[str, Any]:
    """Read-only L1 anchor harvest (--harvest off keeps <0.5s; fast caps at 96KB/900ms)."""
    if mode != "fast":
        return {"mode": "off", "sources": [], "injection_suspected": 0, "status": "skipped"}

    root = pathlib.Path(repo_root).resolve()
    total_budget = 96 * 1024
    used = 0
    inj_total = 0
    sources: List[Dict[str, Any]] = []
    t0 = time.monotonic()

    anchors: List[Tuple[str, int]] = []
    try:
        entries = sorted(os.listdir(root))[:2000]
    except OSError:
        entries = []
    safe_entries = [fn for fn in entries if not is_sensitive_filename(fn)]
    for match_fn, cap in (
        (lambda f: f.lower().startswith("readme"), 16 * 1024),
        (lambda f: f == "AGENTS.md", 16 * 1024),
        (lambda f: f.lower().startswith("roadmap"), 12 * 1024),
    ):
        hit = next((fn for fn in safe_entries if match_fn(fn)), None)
        if hit:
            anchors.append((hit, cap))

    docs_dir = root / "docs"
    if docs_dir.is_dir() and not os.path.islink(docs_dir):
        try:
            d_entries = sorted(os.listdir(docs_dir))[:2000]
        except OSError:
            d_entries = []
        goal_docs = [f"docs/{f}" for f in d_entries if f.lower().startswith("goal") and not is_sensitive_filename(f)]
        for rel in goal_docs[:2]:
            anchors.append((rel, 8 * 1024))

    for rel, cap in anchors:
        if used >= total_budget or (time.monotonic() - t0) * 1000.0 >= deadline_ms:
            break
        fp = root / rel
        if not fp.is_file():
            continue
        text, status = _run_bounded(lambda p=fp, c=min(cap, total_budget - used): _safe_read_capped(p, c), 0.2)
        if status != "ok" or not text:
            continue
        cleaned, inj = _clean_untrusted(text)
        inj_total += inj
        used += len(text.encode("utf-8", errors="ignore"))
        sources.append({"ref": rel, "authority": "repo_declared", "bytes": len(cleaned.encode("utf-8"))})

    # Safe git log (no fsmonitor, no signature verification, absolute env locks)
    left_sec = max(0.0, (deadline_ms / 1000.0) - (time.monotonic() - t0))
    if left_sec >= 0.05 and (root / ".git").exists():
        env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1")
        try:
            r = subprocess.run(
                [
                    "git", "--no-pager", "-c", "core.fsmonitor=false", "-c", "log.showSignature=false",
                    "-C", str(root), "log", "-n", "30", "--no-merges", "--format=%ct%x1f%s",
                ],
                capture_output=True,
                text=True,
                timeout=min(0.25, left_sec),
                env=env,
                check=False,
            )
            if r.returncode == 0 and r.stdout:
                cleaned, inj = _clean_untrusted(r.stdout[: 12 * 1024])
                inj_total += inj
                sources.append(
                    {"ref": "git:log-30", "authority": "repo_behavioral", "lines": len(cleaned.splitlines())}
                )
        except (OSError, subprocess.TimeoutExpired):
            pass

    return {
        "mode": "fast",
        "status": "ok",
        "authority_cap": "repo_declared",
        "bytes_read": used,
        "injection_suspected": inj_total,
        "sources": sources,
    }


def diff_contract_kinds(prev: Dict[str, Any], curr: Dict[str, Any]) -> List[str]:
    """Stateless diff returning subset of [clarify, tighten, loosen, redirect]."""
    kinds: Set[str] = set()
    pm0, pm1 = prev.get("primary_metric") or {}, curr.get("primary_metric") or {}
    if (
        pm0.get("id") != pm1.get("id")
        or pm0.get("direction") != pm1.get("direction")
        or pm0.get("target_regime") != pm1.get("target_regime")
    ):
        kinds.add("redirect")
    g0 = {g.get("id"): g for g in (prev.get("non_regression_guardrails") or []) if isinstance(g, dict)}
    g1 = {g.get("id"): g for g in (curr.get("non_regression_guardrails") or []) if isinstance(g, dict)}
    if set(g1.keys()) - set(g0.keys()):
        kinds.add("tighten")
    if set(g0.keys()) - set(g1.keys()):
        kinds.add("loosen")
    for gid in set(g0.keys()) & set(g1.keys()):
        if g0[gid].get("max_regression_pct") != g1[gid].get("max_regression_pct"):
            old_m = g0[gid].get("max_regression_pct")
            new_m = g1[gid].get("max_regression_pct")
            if isinstance(old_m, (int, float)) and isinstance(new_m, (int, float)):
                kinds.add("tighten" if new_m < old_m else "loosen")
    if not kinds and prev != curr:
        kinds.add("clarify")
    return sorted(kinds)


_PIVOT_ACTIONS: Dict[str, Dict[str, str]] = {
    "out": {"pending": "drop", "running": "cancel_suggested", "done": "quarantine"},
    "redirect": {"pending": "replan", "running": "drain_quarantine", "done": "rescore"},
    "tighten": {"pending": "replan", "running": "keep_reverify", "done": "reverify"},
    "loosen": {"pending": "replan", "running": "keep", "done": "accept"},
    "keep": {"pending": "keep", "running": "keep", "done": "accept"},
}


def reconcile_tasks_for_revision(
    task_states: Dict[str, str],
    tasks: Sequence[Dict[str, Any]],
    kinds: Sequence[str],
    curr_contract: Dict[str, Any],
) -> Dict[str, str]:
    """Pure action recommendations for in-flight v1->v2 contract pivots (never deletes artifacts)."""
    scope_out = list(((curr_contract.get("current_goal") or {}).get("scope") or {}).get("out") or [])
    kset = set(kinds)
    base_key = next((k for k in ("redirect", "tighten", "loosen") if k in kset), "keep")
    actions: Dict[str, str] = {}
    for t in tasks:
        tid = str(t.get("id") or "")
        st = task_states.get(tid, "pending")
        key = "out" if _has_overlap(t.get("write_scope") or [], scope_out) else base_key
        table = _PIVOT_ACTIONS[key]
        actions[tid] = table.get(st, table["pending"])
    return actions


def render_goal_draft_lines(contract: Optional[Dict[str, Any]], eval_result: Dict[str, Any]) -> List[str]:
    """Return <=3-line L4 draft confirmation card."""
    if not contract or not eval_result.get("active"):
        return []
    ug = (contract.get("upper_goal") or {}).get("statement") or "unspecified"
    pm = contract.get("primary_metric") or {}
    pm_str = f"{pm.get('id', 'none')} ({pm.get('target_regime', 'unset')})"
    guards = contract.get("non_regression_guardrails") or []
    g_str = ", ".join(str(g.get("id")) for g in guards[:3]) or "none"
    st = eval_result["effective_status"]
    ch = eval_result["contract_hash"]
    return [
        f"[{st} v{eval_result['revision']} #{ch}] Upper: {ug} | Metric: {pm_str}",
        f"Guardrails: {g_str} | Open findings: {len(eval_result['findings'])}",
        "Confirm with matching contract_hash to unlock irreversible/claim tasks.",
    ]
