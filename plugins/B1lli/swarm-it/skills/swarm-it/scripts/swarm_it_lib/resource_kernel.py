"""Unified Purpose x Multi-Dimensional Resource Kernel (replaces dual speed/quota scorers)."""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

C0 = 0.05
RESCUE_MAX_DISCOUNT = 0.25
HYSTERESIS_DWELL_SEC = 120.0
DEFAULT_HUMAN_ATTENTION_MIN = 30.0
DEFAULT_HUMAN_PATIENCE_MIN = 15.0

STATES = (
    "ENDLESS_OR_ABUNDANT",
    "EXPIRING_SURPLUS",
    "BOUNDED",
    "SCARCE",
    "EXHAUSTED",
)

STATE_BETA: Dict[str, float] = {
    "ENDLESS_OR_ABUNDANT": 0.01,
    "EXPIRING_SURPLUS": 0.0,
    "BOUNDED": 1.0,
    "SCARCE": 4.0,
    "EXHAUSTED": math.inf,
}

STATE_SEVERITY: Dict[str, int] = {
    "ENDLESS_OR_ABUNDANT": 0,
    "EXPIRING_SURPLUS": 1,
    "BOUNDED": 2,
    "SCARCE": 3,
    "EXHAUSTED": 4,
}

STORABLE_DIMS = frozenset({"cash", "specialty_tokens", "human_attention", "human_patience"})
SOFT_DEFAULT_DIMS = frozenset({"human_attention", "human_patience"})
BANDS = ("P1.E", "P1.S", "P2.A", "P2.B", "P3", "P4")
FIB_EV = {"V1": 1.0, "V2": 3.0, "V3": 8.0, "V4": 13.0}

DEFAULT_WEIGHTS: Dict[str, float] = {
    "agent_quota": 0.5,
    "tier_tokens": 0.5,
    "specialty_tokens": 1.0,
    "compute": 0.3,
    "disk": 0.3,
    "wall_clock": 0.5,
    "cash": 1.0,
    "human_attention": 1.0,
    "human_patience": 0.5,
}

PROFILES: Dict[str, Dict[str, Any]] = {
    "default": {"weights": {}, "pin": (), "reserve": {}, "horizon": 0.5, "directives": ()},
    "deadline_sprint": {
        "weights": {"wall_clock": 1.0, "agent_quota": 0.05, "tier_tokens": 0.05},
        "pin": ("wall_clock",),
        "reserve": {},
        "horizon": 0.5,
        "directives": ("widen_parallel",),
    },
    "specialty_conserve": {
        "weights": {"specialty_tokens": 4.0, "agent_quota": 0.05, "tier_tokens": 0.05},
        "pin": ("specialty_tokens",),
        "reserve": {"specialty_tokens": 0.20},
        "horizon": 0.5,
        "directives": ("pre_spend_rehearsal",),
    },
    "budget_strict": {
        "weights": {"cash": 4.0, "wall_clock": 0.2, "agent_quota": 0.3},
        "pin": ("cash",),
        "reserve": {"cash": 0.10},
        "horizon": 0.5,
        "directives": ("defer_off_peak",),
    },
    "expiring_harvest": {
        "weights": {"wall_clock": 0.35, "compute": 0.15, "disk": 0.15, "cash": 2.0},
        "pin": (),
        "reserve": {},
        "horizon": 0.5,
        "directives": (),
    },
    "attention_first": {
        "weights": {"human_attention": 3.0, "human_patience": 2.0, "agent_quota": 0.05, "tier_tokens": 0.05},
        "pin": ("human_attention", "human_patience"),
        "reserve": {"human_attention": 0.20},
        "horizon": 0.5,
        "directives": ("plain_human_mode", "batch_decisions", "shadow_self_repair"),
    },
}

MODE_ALIAS: Dict[str, str] = {
    "speed": "deadline_sprint",
    "quota": "expiring_harvest",
}

SUBSTITUTE: Dict[str, Tuple[str, ...]] = {
    "human_attention": ("plain_human_mode", "batch_decisions", "shadow_self_repair"),
    "human_patience": ("plain_human_mode", "batch_decisions", "shadow_self_repair"),
    "specialty_tokens": ("pre_spend_rehearsal",),
    "cash": ("defer_off_peak",),
    "compute": ("remote_overflow",),
    "disk": ("remote_overflow",),
    "wall_clock": ("widen_parallel",),
}

UNCOMPRESSIBLE_SAFETY_EXCEPTIONS = (
    "failed_or_unverified",
    "data_loss_or_security",
    "paid_spend",
    "irreversible_action",
)

TIER_CAP = {"lean": 1.0, "standard": 2.0, "flagship": 3.0}
EFFORT_BONUS = {"low": 0.0, "medium": 0.35, "high": 0.70, "max": 1.0}

_JARGON_RE = re.compile(r"(?:--[a-z][a-z0-9\-]+|[A-Za-z0-9_]+/[A-Za-z0-9_./\-]+|\b[A-Z]{2,}[A-Z0-9_]*\b)")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


class Res(NamedTuple):
    """Uniform resource record (all built-in and custom dimensions share this shape)."""

    id: str
    kind: str  # renewable_rate | consumable | capacity_gauge | deadline_window | cognitive_budget
    unit: str
    have: Optional[float] = None
    cap: float = 1.0
    hard_floor: float = 0.0
    forecast: Optional[float] = None
    reset_in: float = math.inf
    window: float = 0.0
    unlimited: bool = False
    soft: bool = False
    hard_cap_set: bool = False


def res_dim(res_id: str) -> str:
    return res_id.split(":", 1)[0]


def profile_weight(profile_name: str, dim: str) -> float:
    prof = PROFILES.get(profile_name, PROFILES["default"])
    return float(prof["weights"].get(dim, DEFAULT_WEIGHTS.get(dim, 1.0)))


_DEFAULT_KINDS: Dict[str, str] = {
    "cash": "consumable",
    "specialty_tokens": "consumable",
    "wall_clock": "deadline_window",
    "compute": "capacity_gauge",
    "disk": "capacity_gauge",
}


def hard_gate_reasons(task: Dict[str, Any]) -> List[str]:
    """Single source of truth for non-negotiable Gate 1/2 task holds."""
    reasons: List[str] = []
    if task.get("needs_human"):
        reasons.append("needs_human_approval")
    if task.get("requires_quota_reset"):
        reasons.append("red_line_no_reset_forever")
    if task.get("touches_holdout") or task.get("touches_secrets"):
        reasons.append("red_line_data_boundary")
    if task.get("gates_mounted") is False:
        reasons.append("gates_not_mounted")
    return reasons


def parse_resource_spec(spec: str) -> Res:
    """Parse --resource ID=HAVE/CAP[,floor=N,reset=S,kind=K,unit=U,unlimited=true]."""
    if "=" not in spec:
        raise ValueError(f"invalid --resource spec (missing '='): {spec}")
    rid, rest = spec.split("=", 1)
    rid = rid.strip()
    if not rid:
        raise ValueError(f"invalid --resource id: {spec}")
    parts = [p.strip() for p in rest.split(",") if p.strip()]
    if not parts or "/" not in parts[0]:
        raise ValueError(f"invalid --resource HAVE/CAP: {spec}")
    have_s, cap_s = parts[0].split("/", 1)
    have: Optional[float] = None if have_s.strip().lower() in ("none", "unknown", "?") else float(have_s)
    cap = float(cap_s)
    if cap <= 0:
        raise ValueError(f"resource cap must be > 0: {spec}")
    kv: Dict[str, str] = {}
    for p in parts[1:]:
        if "=" not in p:
            raise ValueError(f"invalid --resource option '{p}'")
        k, v = p.split("=", 1)
        kv[k.strip().lower()] = v.strip()

    dim = res_dim(rid)
    default_kind = "cognitive_budget" if dim in SOFT_DEFAULT_DIMS else _DEFAULT_KINDS.get(dim, "renewable_rate")
    return Res(
        id=rid,
        kind=kv.get("kind", default_kind),
        unit=kv.get("unit", "units"),
        have=have,
        cap=cap,
        hard_floor=float(kv.get("floor", "0")),
        forecast=float(kv["forecast"]) if "forecast" in kv else None,
        reset_in=float(kv.get("reset", "inf")),
        window=float(kv.get("window", "0")),
        unlimited=False if dim == "cash" else (kv.get("unlimited", "").lower() in ("1", "true", "yes")),
        soft=dim in SOFT_DEFAULT_DIMS,
    )


def enforce_reserve_floor(res: Res, profile_name: str = "default") -> Res:
    """INV-2 & INV-3: cash ignores unlimited; renewable_rate keeps >= 10% reserve floor."""
    dim = res_dim(res.id)
    prof = PROFILES.get(profile_name, PROFILES["default"])
    floor = max(0.0, float(res.hard_floor))
    if res.kind == "renewable_rate":
        floor = max(floor, 0.10 * res.cap)
    prof_res = float(prof.get("reserve", {}).get(dim, 0.0))
    if prof_res > 0.0:
        floor = max(floor, prof_res * res.cap)
    unlimited = False if dim == "cash" else bool(res.unlimited)
    return res._replace(hard_floor=floor, unlimited=unlimited)


def classify_resource(
    raw_res: Res,
    *,
    profile_name: str = "default",
    horizon_ratio: float = 0.5,
    prev_state: Optional[str] = None,
    stable_since: Optional[float] = None,
    now_sec: float = 0.0,
    dwell_sec: float = HYSTERESIS_DWELL_SEC,
) -> Dict[str, Any]:
    """Classify a single resource into 1 of 5 states with asymmetric Schmitt hysteresis."""
    res = enforce_reserve_floor(raw_res, profile_name)
    dim = res_dim(res.id)
    prof = PROFILES.get(profile_name, PROFILES["default"])
    pinned = dim in prof.get("pin", ())

    span = max(res.cap - res.hard_floor, 1e-9)
    unknown = res.have is None
    soft_ex = False
    next_stable = now_sec
    if unknown:
        eff_state = state = "EXHAUSTED" if dim == "cash" else "SCARCE"
        tau, head, idle_abs = 1.0, 0.0, 0.0
        w_eff = profile_weight(profile_name, dim) * 2.0
        lam = math.inf if eff_state == "EXHAUSTED" else w_eff * 4.0
    else:
        head = res.have - res.hard_floor
        fc = 0.0 if res.forecast is None else max(0.0, float(res.forecast))
        tau = 1.0 if head <= 0 else max(0.0, min(1.0, max(1.0 - 2.0 * head / span, fc / head)))
        idle = (head - fc) / span if res.forecast is not None else 0.0
        idle_abs = max(0.0, head - fc) if res.forecast is not None else max(0.0, head)
        exp_limit = min(86400.0, max(1.0, horizon_ratio * res.window)) if res.window > 0 else 0.0

        if res.unlimited and dim != "cash":
            raw_state = "ENDLESS_OR_ABUNDANT"
        elif head <= 0:
            raw_state = "EXHAUSTED"
        elif (
            res.kind == "renewable_rate"
            and res.forecast is not None
            and res.window > 0
            and 0.0 < res.reset_in <= exp_limit
            and idle >= 0.15
        ):
            raw_state = "EXPIRING_SURPLUS"
        elif tau >= 0.80:
            raw_state = "SCARCE"
        elif (
            res.kind in ("renewable_rate", "capacity_gauge")
            and dim not in STORABLE_DIMS
            and res.forecast is not None
            and tau <= 0.10
        ):
            raw_state = "ENDLESS_OR_ABUNDANT"
        else:
            raw_state = "BOUNDED"

        state = raw_state
        if prev_state in STATE_SEVERITY and STATE_SEVERITY[raw_state] < STATE_SEVERITY[prev_state]:
            can_exit = not (
                (prev_state == "EXHAUSTED" and head < 0.05 * span)
                or (prev_state == "SCARCE" and tau >= 0.65)
                or (prev_state == "EXPIRING_SURPLUS" and raw_state == "ENDLESS_OR_ABUNDANT" and idle >= 0.08)
            )
            elapsed = (now_sec - stable_since) if stable_since is not None else dwell_sec
            if not can_exit or elapsed < dwell_sec:
                state = prev_state
                next_stable = stable_since if stable_since is not None else now_sec
        elif prev_state == raw_state and stable_since is not None:
            next_stable = stable_since

        eff_state = "SCARCE" if (pinned and state == "BOUNDED") else state
        soft_ex = bool(eff_state == "EXHAUSTED" and res.soft and not res.hard_cap_set)
        w_eff = profile_weight(profile_name, dim) * (1.0 + tau)
        lam = 8.0 * w_eff if soft_ex else (math.inf if eff_state == "EXHAUSTED" else w_eff * STATE_BETA[eff_state])

    return {
        "id": res.id,
        "dim": dim,
        "state": eff_state,
        "raw_state": state,
        "unknown": unknown,
        "tau": round(tau, 4),
        "head": max(0.0, head),
        "idle_abs": idle_abs,
        "beta": STATE_BETA[eff_state],
        "w_eff": w_eff,
        "lam": lam,
        "soft_exhausted": soft_ex,
        "stable_since": next_stable,
        "res": res,
    }


def resolve_profile(
    explicit_profile: Optional[str],
    mode: Optional[str],
    states: Sequence[Dict[str, Any]],
    tasks: Sequence[Dict[str, Any]] = (),
) -> Tuple[str, str]:
    """Resolve active profile; conflict between --profile and --mode raises ValueError."""
    norm_mode = mode.lower().strip() if mode else None
    norm_prof = explicit_profile.lower().strip() if explicit_profile else None
    if norm_prof and norm_prof != "auto":
        if norm_prof not in PROFILES:
            raise ValueError(f"unknown profile: {norm_prof}")
        if norm_mode and MODE_ALIAS.get(norm_mode) != norm_prof:
            raise ValueError(f"conflicting --profile {norm_prof} and --mode {norm_mode}")
        return (norm_prof, "explicit_profile")
    if norm_mode:
        if norm_mode not in MODE_ALIAS:
            raise ValueError(f"unknown mode: {norm_mode}")
        return (MODE_ALIAS[norm_mode], f"mode_alias:{norm_mode}")

    # Deterministic auto-selection order
    by_dim: Dict[str, List[Dict[str, Any]]] = {}
    for st in states:
        by_dim.setdefault(st["dim"], []).append(st)
    if any(st["state"] == "SCARCE" for st in by_dim.get("wall_clock", [])):
        return ("deadline_sprint", "auto:wall_clock_scarce")
    spec_ids = {st["id"] for st in by_dim.get("specialty_tokens", []) if st["state"] != "ENDLESS_OR_ABUNDANT"}
    if spec_ids and any(any(k in spec_ids for k in (t.get("demand") or {})) for t in tasks):
        return ("specialty_conserve", "auto:specialty_demand")
    if any(st["res"].cap > 0 and st["state"] == "SCARCE" for st in by_dim.get("cash", [])):
        return ("budget_strict", "auto:cash_scarce")
    if any(st["state"] == "EXPIRING_SURPLUS" for st in states):
        return ("expiring_harvest", "auto:expiring_surplus")
    text_pools = by_dim.get("agent_quota", []) + by_dim.get("tier_tokens", [])
    if text_pools and all(st["state"] == "ENDLESS_OR_ABUNDANT" for st in text_pools):
        return ("attention_first", "auto:text_abundant")
    return ("default", "auto:default")


def resolve_lane_mode(wall_state: Optional[Dict[str, Any]], window_min: Optional[float] = None) -> str:
    """Derive THOROUGH / URGENT / ULTRA_URGENT directly from wall_clock state & window."""
    if window_min is not None:
        if window_min < 60.0:
            return "ULTRA_URGENT"
        if window_min < 180.0:
            return "URGENT"
        return "THOROUGH"
    if not wall_state:
        return "THOROUGH"
    if wall_state["state"] == "EXHAUSTED" or (wall_state["state"] == "SCARCE" and wall_state["tau"] >= 0.90):
        return "ULTRA_URGENT"
    if wall_state["state"] == "SCARCE":
        return "URGENT"
    return "THOROUGH"


def ultra_urgent_hard_checks(task: Dict[str, Any], fit_ok: bool, scope_free: bool, p_first: float) -> Tuple[bool, str]:
    """5 deterministic zero-model hard checks (H1..H5) for ULTRA_URGENT lane."""
    if not (task.get("h1_goal_ok", True) and float(task.get("goal_alignment", 1.0)) >= 0.25):
        return (False, "H1_goal_unaligned")
    if task.get("gates_mounted") is False:
        return (False, "H2_gate_unmounted")
    if not scope_free:
        return (False, "H3_scope_or_dag_busy")
    if not fit_ok:
        return (False, "H4_tail_exceeds_boundary")
    if not (task.get("exclusive_status") in ("hard", "evidenced") or p_first >= 0.70):
        return (False, "H5_low_first_pass_prob")
    return (True, "ok")


def verify_assertion_evidence(assertion: Dict[str, Any], sources: Optional[Dict[str, bytes]] = None) -> str:
    """Validate ternary YES/NO/UNKNOWN assertion with optional byte-span + span_hash check."""
    ans = str(assertion.get("answer") or "UNKNOWN").upper().strip()
    if ans not in ("YES", "NO", "UNKNOWN"):
        return "UNKNOWN"
    if ans == "UNKNOWN":
        return "UNKNOWN"
    ev = assertion.get("evidence")
    if not isinstance(ev, list) or not ev:
        return "UNKNOWN"  # No citation -> downgrade to UNKNOWN
    if sources is None:
        return ans
    for item in ev:
        if not isinstance(item, dict):
            return "UNKNOWN"
        sid = str(item.get("source_id") or "")
        start = item.get("start")
        end = item.get("end")
        shash = str(item.get("span_hash") or "")
        if sid not in sources or not isinstance(start, int) or not isinstance(end, int):
            return "UNKNOWN"
        blob = sources[sid]
        if start < 0 or end > len(blob) or end <= start:
            return "UNKNOWN"
        digest = hashlib.sha256(blob[start:end]).hexdigest()
        if shash and not digest.startswith(shash):
            return "UNKNOWN"
    return ans


def goal_class_and_value(
    assertions: Sequence[Dict[str, Any]],
    *,
    sources: Optional[Dict[str, bytes]] = None,
) -> Tuple[str, float, Dict[str, str]]:
    """Map ternary A01..A09 assertions to Goal Class + Fibonacci EV (anti-inflation)."""
    ans: Dict[str, str] = {}
    for a in assertions:
        if isinstance(a, dict) and a.get("id"):
            aid = str(a["id"]).upper()
            v = verify_assertion_evidence(a, sources)
            if aid in ans and ans[aid] != v:
                ans[aid] = "UNKNOWN"  # Contradiction -> UNKNOWN
            else:
                ans[aid] = v

    def yes(aid: str) -> bool:
        return ans.get(aid) == "YES"

    if yes("A02"):
        ev = FIB_EV["V4"] if (yes("A03") or yes("A09")) else FIB_EV["V3"]
        return ("MUST", ev, ans)
    if yes("A01") and yes("A09"):
        return ("LEVERAGE", FIB_EV["V3"], ans)
    if yes("A01") or (yes("A09") and yes("A06")):
        return ("LIKELY", FIB_EV["V2"], ans)
    return ("PRUNE", FIB_EV["V1"], ans)


def wilson_upper_95(successes: int, n: int) -> float:
    if n <= 0:
        return 1.0
    z = 1.95996
    p = successes / n
    denom = 1.0 + (z * z) / n
    center = p + (z * z) / (2.0 * n)
    margin = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)
    return min(1.0, (center + margin) / denom)


def certify_exclusive(task: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    """Non-gameable exclusive_capability gate (hard | evidenced | none)."""
    ex = task.get("exclusive")
    if not isinstance(ex, dict):
        return ("none", None)
    status = str(ex.get("status") or "").lower().strip()
    if status == "hard":
        if ex.get("required_context_k", 0) > ex.get("max_non_flagship_context_k", 0) or ex.get("hard_capability"):
            return ("hard", None)
        return ("none", "VETO_EXCLUSIVE_MISSING_HARD_LIMIT")
    if status == "evidenced":
        if task.get("gates_mounted") is False:
            return ("none", "VETO_GATE_FOR_EXCLUSIVE")
        alt_ok = int(ex.get("alt_successes", 0))
        alt_n = int(ex.get("alt_attempts", 0))
        struct_signals = int(ex.get("structural_signals", 0))
        counter_ok = bool(ex.get("a04_counter_check", False))
        if alt_n >= 8 and wilson_upper_95(alt_ok, alt_n) < 0.50:
            return ("evidenced", None)
        if int(ex.get("low_tier_gate_failures", 0)) >= 2:
            return ("evidenced", None)
        if struct_signals >= 2 and counter_ok:
            return ("evidenced", None)
        return ("none", "VETO_EXCLUSIVE_WEAK_EVIDENCE")
    return ("none", None)


def capability_discount(raw_r: float, pool_tier: str, effort: str = "medium") -> Tuple[float, float]:
    """Compute (c_eff, p_prior) from raw complexity r in [1,5] and model capability."""
    r = max(1.0, min(5.0, float(raw_r)))
    cap = TIER_CAP.get(pool_tier, 2.0) + EFFORT_BONUS.get(effort, 0.35)
    if cap <= 1.5:
        delta = 0.0
    else:
        delta = min(2.2, 0.65 * (cap - 1.5) * min(1.0, (r - 1.0) / 2.0))
    c_eff = max(1.0, r - delta)
    p_prior = 1.0 / (1.0 + math.exp(1.10 * (c_eff - 3.35)))
    p_prior = max(0.08, min(0.98, p_prior))
    return (round(c_eff, 3), round(p_prior, 4))


def band(
    task: Dict[str, Any],
    goal_cls: str,
    ev_val: float,
    options_for_band: Sequence[Dict[str, Any]],
) -> str:
    """Lexicographic band with ZERO price/weight/utility params (inversion impossible by construction)."""
    if goal_cls == "PRUNE" or ev_val < 3.0:
        return "P4" if float(task.get("raw_complexity", 2.0)) > 2.5 or goal_cls == "PRUNE" else "P3"
    ex_status = task.get("_exclusive_certified", "none")
    if ex_status in ("hard", "evidenced") and ev_val >= 3.0:
        return "P1.E"
    opts = list(options_for_band) if options_for_band else list(task.get("options") or [])
    no_lean = task.get("tier") in ("T1", "T2") or ex_status in ("hard", "evidenced")
    non_flag = [
        o for o in opts
        if o.get("pool_tier", "standard") != "flagship" and not (no_lean and o.get("pool_tier") == "lean")
    ]
    if ev_val >= 8.0:
        for o in non_flag:
            ce, pf = capability_discount(
                float(task.get("raw_complexity", 2.0)),
                str(o.get("pool_tier", "standard")),
                str(o.get("effort", "medium")),
            )
            if ce <= 2.5 and pf >= 0.80:
                return "P1.S"
        for o in opts:
            if o.get("pool_tier") == "flagship":
                ce, pf = capability_discount(
                    float(task.get("raw_complexity", 2.0)),
                    "flagship",
                    str(o.get("effort", "high")),
                )
                if ce <= 2.5 and pf >= 0.80:
                    return "P2.A"
        return "P2.B"
    return "P3"


def estimate_human_demand(human_meta: Dict[str, Any]) -> Tuple[float, float]:
    """Return (attention_min, patience_min) from swarm-it's own queue & planned output only."""
    decisions = float(human_meta.get("decisions", 0) or 0)
    changed_lines = float(human_meta.get("changed_lines", 0) or 0)
    doc_words = float(human_meta.get("doc_words", 0) or 0)
    unbatched = float(human_meta.get("unbatched_interrupts", 0) or 0)
    first_min = float(human_meta.get("first_output_min", 1.0) or 1.0)
    manual_inputs = float(human_meta.get("manual_inputs", 0) or 0)
    jargon_excess = max(0.0, float(human_meta.get("jargon_per_100w", 0) or 0) - 2.0)

    att = 2.0 * decisions + changed_lines / 25.0 + doc_words / 200.0 + 5.0 * unbatched
    pat = max(0.0, first_min - 2.0) + 1.5 * manual_inputs + jargon_excess
    return (round(att, 3), round(pat, 3))


def estimate_human_patience_have(
    budget_min: float,
    mins_since_useful_output: float,
    manual_inputs_asked: int,
    friction_age_min: float = 0.0,
) -> float:
    """15m half-life decay for prior friction; refreshes on useful output."""
    decay = 0.5 ** (max(0.0, friction_age_min) / 15.0)
    cost = max(0.0, mins_since_useful_output) + 1.5 * max(0, manual_inputs_asked) * decay
    return max(0.0, round(budget_min - cost, 3))


def lint_plain_human_text(
    text: str,
    *,
    allowed_terms: Optional[Set[str]] = None,
    max_words: int = 150,
    max_jargon_per_100w: float = 2.0,
) -> Dict[str, Any]:
    """Static regex lint for plain-human mode (2 CJK chars = 1 word)."""
    cjk_n = len(_CJK_RE.findall(text))
    ascii_words = len(re.findall(r"[A-Za-z0-9_]+", _CJK_RE.sub(" ", text)))
    eff_words = max(1, ascii_words + int(math.ceil(cjk_n / 2.0)))
    allow = {t.lower() for t in (allowed_terms or set())}
    hits = [m.group(0) for m in _JARGON_RE.finditer(text) if m.group(0).lower() not in allow]
    jargon_rate = (len(hits) / eff_words) * 100.0
    return {
        "effective_words": eff_words,
        "over_word_limit": eff_words > max_words,
        "jargon_hits": hits[:10],
        "jargon_per_100w": round(jargon_rate, 2),
        "over_jargon_limit": jargon_rate > max_jargon_per_100w,
        "ok": eff_words <= max_words and jargon_rate <= max_jargon_per_100w,
    }


def _hold_decision(task: Dict[str, Any], reasons: Sequence[str]) -> Dict[str, Any]:
    return {
        "id": str(task.get("id") or "task"),
        "band": task["_band"],
        "goal_class": task["_goal_cls"],
        "ev": task["_ev"],
        "run": False,
        "utility": 0.0,
        "option": None,
        "blocked_by": list(reasons),
        "dominant": None,
    }


def evaluate_unified_plan(
    tasks: Sequence[Dict[str, Any]],
    resources: Sequence[Res],
    *,
    explicit_profile: Optional[str] = None,
    mode: Optional[str] = None,
    prev_states: Optional[Dict[str, Tuple[str, float]]] = None,
    now_sec: float = 0.0,
) -> Dict[str, Any]:
    """Run the 4-layer single-path pipeline: HARD -> BAND -> UTILITY -> RESERVE -> DIRECTIVES."""
    prev_map = prev_states or {}

    def _classify_all(prof_name: str, horizon_ratio: float) -> Dict[str, Dict[str, Any]]:
        return {
            r.id: classify_resource(
                r, profile_name=prof_name, horizon_ratio=horizon_ratio,
                prev_state=prev_map.get(r.id, (None, None))[0],
                stable_since=prev_map.get(r.id, (None, None))[1],
                now_sec=now_sec,
            )
            for r in resources
        }

    classified = _classify_all("default", 0.5)
    prof_name, prof_source = resolve_profile(explicit_profile, mode, list(classified.values()), tasks)
    prof = PROFILES[prof_name]
    horizon_ratio = float(prof.get("horizon", 0.5))
    if prof_name != "default" or horizon_ratio != 0.5:
        classified = _classify_all(prof_name, horizon_ratio)
    rem_head: Dict[str, float] = {rid: st["head"] for rid, st in classified.items()}
    frozen_ref: Dict[str, float] = {rid: max(1e-9, st["head"]) for rid, st in classified.items()}
    unknown_probes_used: Dict[str, int] = {}

    prepared: List[Dict[str, Any]] = []
    evidenced_count = 0
    for raw in tasks:
        t = dict(raw)
        if t.get("assertions"):
            gcls, ev_val, _ = goal_class_and_value(t["assertions"])
        else:
            ev_val = float(t.get("ev", 3.0))
            gcls = "MUST" if ev_val >= 8.0 else ("LIKELY" if ev_val >= 3.0 else "PRUNE")
        ex_st, ex_veto = certify_exclusive(t)
        evidenced_count += int(ex_st == "evidenced")
        t["_goal_cls"], t["_ev"] = gcls, ev_val
        t["_exclusive_certified"], t["_exclusive_veto"] = ex_st, ex_veto
        all_opts = list(t.get("options") or [{"pool_id": "default", "pool_tier": "standard", "effort": "medium"}])
        t["_all_opts"] = all_opts
        t["_band"] = band(t, gcls, ev_val, all_opts)
        prepared.append(t)

    # Sort before reservation so P1.E reserves flagship headroom before P1.S
    prepared.sort(
        key=lambda t: (
            BANDS.index(t["_band"]),
            0 if (t["_goal_cls"] == "MUST" or t.get("on_critical_path")) else 1,
            str(t.get("id") or ""),
        )
    )

    decisions: List[Dict[str, Any]] = []
    hot_dims: Set[str] = set()

    for t in prepared:
        tid = str(t.get("id") or "task")
        b = t["_band"]
        gate_rej = hard_gate_reasons(t)
        if gate_rej:
            decisions.append(_hold_decision(t, gate_rej))
            continue
        if b == "P4" and not t.get("allow_p4", False):
            decisions.append(_hold_decision(t, ["pruned:no_goal_link" if t["_goal_cls"] == "PRUNE" else "p4_held"]))
            continue

        best: Optional[Tuple[Tuple[int, float, str], Dict[str, Any], float, str, float, Dict[str, float]]] = None
        rej: List[str] = []
        if t.get("rehearsal_gate") and not t.get("rehearsed", False):
            rej.append(f"rehearsal:{t['rehearsal_gate']}")
            hot_dims.add("specialty_tokens")

        if not rej:
            for opt in t["_all_opts"]:
                ptier = str(opt.get("pool_tier", "standard"))
                # INV-4: never downgrade critical/T1/T2/exclusive to lean
                if ptier == "lean" and (
                    t.get("tier") in ("T1", "T2") or t["_exclusive_certified"] in ("hard", "evidenced")
                ):
                    rej.append("INV-4:no_lean_downgrade")
                    continue
                demand: Dict[str, float] = dict(opt.get("demand") or t.get("demand") or {})
                if t.get("human"):
                    att_d, pat_d = estimate_human_demand(t["human"])
                    for hk, hv in (("human_attention", att_d), ("human_patience", pat_d)):
                        if hk in classified:
                            demand[hk] = demand.get(hk, 0.0) + hv

                opt_blocked = False
                cost, dom_rid, dom_c, urgency = 0.0, "", -1.0, 0.0
                for rid, q_raw in demand.items():
                    q = max(0.0, float(q_raw))
                    if q <= 0.0:
                        continue
                    err_r: Optional[str] = None
                    if rid not in classified:
                        err_r = f"unknown_resource:{rid}"
                    else:
                        st = classified[rid]
                        if st["unknown"] and st["dim"] == "cash":
                            err_r = f"exhausted:{rid}"
                        elif st["unknown"] and unknown_probes_used.get(rid, 0) >= 1:
                            err_r = f"unknown_probe_cap:{rid}"
                        elif st["state"] == "EXHAUSTED" and not st["soft_exhausted"]:
                            err_r = f"exhausted:{rid}"
                            hot_dims.add(st["dim"])
                        elif not st["soft_exhausted"] and not st["unknown"] and q > rem_head[rid]:
                            err_r = f"insufficient:{rid}"
                            hot_dims.add(st["dim"])
                    if err_r:
                        rej.append(err_r)
                        opt_blocked = True
                        break
                    d_norm = q / frozen_ref[rid]
                    if st["state"] == "EXPIRING_SURPLUS":
                        p90_s = float(opt.get("p90_s", t.get("p90_min", 5.0) * 60.0))
                        if p90_s > st["res"].reset_in or q > st["idle_abs"]:
                            c_r = st["w_eff"] * d_norm
                        else:
                            c_r = 0.0
                            hz = max(1.0, st["res"].window * horizon_ratio)
                            urgency = max(urgency, max(0.0, min(1.0, 1.0 - st["res"].reset_in / hz)))
                    else:
                        c_r = st["lam"] * d_norm
                    cost += c_r
                    if c_r > dom_c:
                        dom_c, dom_rid = c_r, rid
                if opt_blocked:
                    continue
                _, pf = capability_discount(
                    float(t.get("raw_complexity", 2.0)), ptier, str(opt.get("effort", "medium"))
                )
                p_done = float(opt.get("p_done", 1.0 - (1.0 - pf) * (1.0 - 0.75 * pf) ** 2))
                denom = C0 + cost * (1.0 - RESCUE_MAX_DISCOUNT * urgency)
                util = (t["_ev"] * p_done) / max(C0, denom)
                bucket = int(math.floor(math.log2(max(util, 1e-6))))
                cand_key = (bucket, util, str(opt.get("pool_id", "")))
                if best is None or cand_key > best[0]:
                    best = (cand_key, opt, util, dom_rid, cost, demand)

        if best is None:
            decisions.append(_hold_decision(t, sorted(set(rej))))
            continue

        _, opt, util, dom_rid, cost, used_demand = best
        for rid, q_raw in used_demand.items():
            q = max(0.0, float(q_raw))
            if rid in classified and q > 0:
                if classified[rid]["unknown"]:
                    unknown_probes_used[rid] = unknown_probes_used.get(rid, 0) + 1
                if not classified[rid]["soft_exhausted"]:
                    rem_head[rid] = max(0.0, rem_head[rid] - q)
        if dom_rid and cost > C0 and classified[dom_rid]["state"] == "SCARCE":
            hot_dims.add(classified[dom_rid]["dim"])
        if any(st["soft_exhausted"] for st in classified.values()):
            for st in classified.values():
                if st["soft_exhausted"]:
                    hot_dims.add(st["dim"])

        decisions.append(
            {
                "id": tid,
                "band": b,
                "goal_class": t["_goal_cls"],
                "ev": t["_ev"],
                "run": True,
                "utility": round(util, 4),
                "log2_bucket": int(math.floor(math.log2(max(util, 1e-6)))),
                "option": opt.get("pool_id"),
                "pool_tier": opt.get("pool_tier", "standard"),
                "cost": round(cost, 4),
                "dominant": dom_rid or None,
                "blocked_by": [],
            }
        )

    cheap_text = any(
        st["dim"] in ("agent_quota", "tier_tokens") and st["state"] in ("ENDLESS_OR_ABUNDANT", "EXPIRING_SURPLUS")
        for st in classified.values()
    )
    directives: List[str] = list(prof.get("directives", ()))
    for dim in sorted(hot_dims):
        for d in SUBSTITUTE.get(dim, ()):
            if d not in directives:
                directives.append(d)
    if not cheap_text and "shadow_self_repair" in directives:
        directives.remove("shadow_self_repair")

    decisions.sort(
        key=lambda d: (
            BANDS.index(d["band"]),
            0 if d["run"] else 1,
            -int(d.get("log2_bucket", -99)),
            d["id"],
        )
    )
    alerts: List[str] = []
    if len(tasks) >= 6 and evidenced_count / max(1, len(tasks)) > 0.60:
        alerts.append("EXCLUSIVE_INFLATION")
    wall_st = next((st for st in classified.values() if st["dim"] == "wall_clock"), None)
    return {
        "schema_version": "swarm-it.unified.v3",
        "profile": prof_name,
        "profile_source": prof_source,
        "lane_mode": resolve_lane_mode(wall_st),
        "directives": directives,
        "plain_human_mode": "plain_human_mode" in directives,
        "safety_exceptions": list(UNCOMPRESSIBLE_SAFETY_EXCEPTIONS),
        "resource_states": {
            rid: {
                "state": st["state"],
                "unknown": st["unknown"],
                "tau": st["tau"],
                "beta": None if math.isinf(st["beta"]) else st["beta"],
                "soft_exhausted": st["soft_exhausted"],
                "head_start": round(frozen_ref[rid], 3),
                "head_remaining": round(rem_head[rid], 3),
            }
            for rid, st in classified.items()
        },
        "alerts": alerts,
        "decisions": decisions,
    }


def explain_task(plan_result: Dict[str, Any], task_id: str) -> Optional[Dict[str, Any]]:
    """Return zero-leak explain record for a task (IDs and numbers only, INV-5)."""
    for d in plan_result.get("decisions", []):
        if d.get("id") == task_id:
            return {
                "id": task_id,
                "profile": plan_result.get("profile"),
                "lane_mode": plan_result.get("lane_mode"),
                "band": d["band"],
                "goal_class": d["goal_class"],
                "ev": d["ev"],
                "run": d["run"],
                "utility": d["utility"],
                "dominant": d["dominant"],
                "cost": d.get("cost", 0.0),
                "blocked_by": d["blocked_by"],
                "directives": plan_result.get("directives", []),
                "resource_states": plan_result.get("resource_states", {}),
            }
    return None
