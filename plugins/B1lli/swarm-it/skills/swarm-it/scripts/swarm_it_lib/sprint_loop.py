"""Rolling Sprint Loop: verified merge, refill, outbox ledger, fail-closed stops."""

from __future__ import annotations

import argparse, datetime as dt, hashlib, json, math, os, pathlib, re
import shutil, subprocess, sys, tempfile, time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from . import governor as _gov, io_safety as _io, ops as _ops, parallel_audit as _pa

SPRINT_SCHEMA, LEDGER_SCHEMA = "swarm-it.sprint.v1", "swarm-it.sprint-event.v1"
CANDIDATE_SCHEMA = "swarm-it.sprint-candidate.v1"
ACTIONS = ("sprint-init", "sprint-tick", "sprint-status", "sprint-stop")
RESERVE_FLOOR_MIN, COMPACT_AT_BYTES, DEFAULT_MAX_AGE_S = 10.0, 49152, 120.0
HOLD_GRACE_S, JUMP_PP, JUMP_CONFIRM_S, SHIFT_S, CLOCK_GAP_S = 60.0, 15.0, 15.0, 300.0, 90.0
REFILL_MIN_INTERVAL_S, DEFAULT_EMPTY_ROUNDS, SIG_ATTEMPT_CAP = 60.0, 2, 3
DEFAULT_TEST_TIMEOUT_S, COOLDOWNS_S = 120, (60, 300)
STOP_PRIORITY = (
    "STOP_USER_REQUESTED", "STOP_QUOTA_FLOOR_REACHED", "STOP_USER_DEADLINE_REACHED",
    "STOP_QUOTA_RESET_DETECTED", "STOP_QUOTA_BUDGET_REACHED",
    "STOP_TELEMETRY_UNAVAILABLE", "STOP_CLOCK_UNRELIABLE", "STOP_NO_VALUE_TASKS",
)
IMMEDIATE_STOPS = frozenset(STOP_PRIORITY[:-1])
GENERIC_AUDITS = frozenset({"filler-flagship-cold-audit", "filler-cold-audit", "generic-audit"})
_SPRINT_FLAGS = (
    "expect_rev", "until", "stop_on_jump_immediate", "stop_at_remaining_pct",
    "max_spend_pct", "max_tokens", "allow_estimated_tokens", "target_ref", "reason",
)
_MONO_EP = f"{os.getpid()}.{time.time_ns()}"
_HHMM_RE, _REL_RE = re.compile(r"^(\d{2}):(\d{2})$"), re.compile(r"^\+(\d+)m$")
_REF_RE = re.compile(r"^refs/(?:heads|tags|swarm-it)/[A-Za-z0-9._/\-]+$")
_GIT_MARKS = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "rebase-merge", "rebase-apply")
_SNAP_INIT_KEYS = (
    "origin_oid", "expected_oid", "target_ref", "policy", "clock", "goal_key", "verify_cmds",
    "test_timeout_s", "max_diff_lines", "forbidden_prefixes", "max_empty_rounds", "enrolled_pools", "warnings",
)
_GOV_ARGS: Tuple[Tuple[str, Dict[str, Any]], ...] = (
    ("--run-dir", {"default": None, "help": "Governor run directory."}),
    ("--fence", {"default": None, "help": "Private fence from init/handoff --accept."}),
    ("--lang", {"default": "auto", "help": "Preferred language tag metadata."}),
    ("--wait", {"type": int, "default": 0, "help": "Wait seconds (0..3000) in status."}),
    ("--accept", {"type": int, "default": None, "help": "Accept handoff CAS epoch."}),
    ("--takeover", {"default": None, "help": "Takeover reason if prior governor dead."}),
    ("--repo-cwd", {"default": None, "help": "Repo dir for drift and git publish."}),
    ("--expect-rev", {"type": int, "default": None, "help": "Expected governor rev CAS."}),
    ("--until", {"default": None, "help": "Deadline: ISO8601+tz, UTC HH:MM, or +Nm."}),
    ("--stop-on-reset", {"dest": "stop_on_reset", "action": "store_true"}),
    ("--no-stop-on-reset", {"dest": "stop_on_reset", "action": "store_false"}),
    ("--stop-on-jump-immediate", {"action": "store_true", "default": False}),
    ("--stop-at-remaining-pct", {"type": float, "default": None}),
    ("--max-spend-pct", {"type": float, "default": None}),
    ("--max-tokens", {"type": int, "default": None}),
    ("--allow-estimated-tokens", {"action": "store_true", "default": False}),
    ("--target-ref", {"default": None, "help": "Unchecked-out ref for CAS publish."}),
    ("--reason", {"default": None, "help": "Stop reason for sprint-stop."}),
)


def _canon(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _copy(obj: Any) -> Any:
    return json.loads(_canon(obj))


def _sha(text: str, n: int = 24) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def _req(cond: Any, code: int, msg: str) -> None:
    if not cond:
        raise _gov.GovError(code, msg)


def _finite(val: Any) -> Optional[float]:
    ok = not isinstance(val, bool) and isinstance(val, (int, float))
    return float(val) if (ok and math.isfinite(float(val))) else None


def _test_clock_ok() -> bool:
    return os.environ.get("SWARM_IT_ALLOW_TEST_CLOCK") == "1"


def _strict_paid_ok(pool: Dict[str, Any]) -> bool:
    return isinstance(pool.get("authorized_paid"), bool) and pool.get("authorized_paid") is True


def _parse_iso_utc(raw: Any) -> Optional[float]:
    if isinstance(raw, (int, float)):
        return _finite(raw)
    s = str(raw or "").strip() if not isinstance(raw, bool) else ""
    if not s or ("T" not in s and " " not in s):
        return None
    norm = s[:-1] + "+00:00" if s.endswith(("Z", "z")) else s
    norm = norm[:-2] + ":" + norm[-2:] if re.search(r"[+-]\d{4}$", norm) else norm
    try:
        parsed = dt.datetime.fromisoformat(norm)
    except ValueError:
        return None
    return parsed.astimezone(dt.timezone.utc).timestamp() if parsed.tzinfo is not None else None


def _parse_until(raw: str, init_utc: float) -> float:
    s = str(raw or "").strip()
    m_rel, m_hm = _REL_RE.match(s), _HHMM_RE.match(s)
    ts = 0.0
    if m_rel and int(m_rel.group(1)) > 0:
        try:
            ts = init_utc + float(int(m_rel.group(1))) * 60.0
        except OverflowError:
            ts = 0.0
    elif m_hm and 0 <= int(m_hm.group(1)) <= 23 and 0 <= int(m_hm.group(2)) <= 59:
        base = dt.datetime.fromtimestamp(init_utc, tz=dt.timezone.utc)
        ts = base.replace(hour=int(m_hm.group(1)), minute=int(m_hm.group(2)), second=0, microsecond=0).timestamp()
    else:
        ts = _parse_iso_utc(s) or 0.0
    _req(math.isfinite(ts) and ts > init_utc, _gov.EXIT_BAD_INPUT, "UNTIL_INVALID_OR_ELAPSED")
    return ts


def _window_key(pool: Dict[str, Any]) -> str:
    acct = str(pool.get("account_id") or pool.get("provider") or "").strip().lower()
    win = str(pool.get("window_id") or pool.get("window") or "").strip().lower()
    if acct and win:
        return f"{acct}:{win}"
    pid = str(pool.get("id") or pool.get("pool_id") or "").strip().lower()
    return f"{acct}:{pid}" if acct else pid


def _obs_rem(pool: Dict[str, Any]) -> Optional[float]:
    rem, used = _finite(pool.get("remaining_pct")), _finite(pool.get("used_pct"))
    if rem is not None:
        return rem if 0.0 <= rem <= 100.0 else None
    return (100.0 - used) if (used is not None and 0.0 <= used <= 100.0) else None


def add_governor(sub: Any) -> Any:
    """Register governor subcommand with legacy and rolling sprint actions."""
    p = sub.add_parser("governor", help="CAS-fenced Swarm Governor and Rolling Sprint control plane.")
    p.add_argument("action", choices=("decide", "init", "apply", "status", "handoff") + ACTIONS)
    for flag, kw in _GOV_ARGS:
        p.add_argument(flag, **kw)
    p.set_defaults(stop_on_reset=True)
    return p


def validate_flags(args: argparse.Namespace) -> None:
    if args.action not in ACTIONS:
        bad = [f for f in _SPRINT_FLAGS if getattr(args, f, None) not in (None, False)]
        bad.extend(("no_stop_on_reset",) if getattr(args, "stop_on_reset", True) is False else ())
        _req(not bad, _gov.EXIT_BAD_INPUT, f"SPRINT_FLAGS_DISALLOWED:{','.join(bad)}")
        return
    _req(args.run_dir, _gov.EXIT_BAD_INPUT, "--run-dir required")
    _req(args.action != "sprint-init" or args.repo_cwd, _gov.EXIT_BAD_INPUT, "--repo-cwd required")
    _req(args.action != "sprint-tick" or (args.fence and (args.expect_rev or 0) >= 1),
         _gov.EXIT_BAD_INPUT, "--fence and --expect-rev >=1 required")
    _req(args.action != "sprint-stop" or args.fence, _gov.EXIT_BAD_INPUT, "--fence required")


def candidate_signature(goal_key: str, kind: str, target: str, issue_id: str) -> str:
    """Stable HEAD- and title-independent logical task signature."""
    raw = [goal_key.strip().lower(), kind.strip().lower(), _io.norm_rel_posix(target).lower(), issue_id.strip().lower()]
    return _sha(_canon(raw), 24)


def _hold_expired(cp: Dict[str, Any], pfx: str, active: bool, wall: float, mono: float, ep: str) -> bool:
    if not active:
        cp[f"{pfx}_since"] = cp[f"{pfx}_mono"] = cp[f"{pfx}_ep"] = None
        return False
    if cp.get(f"{pfx}_since") is None:
        cp[f"{pfx}_since"], cp[f"{pfx}_mono"], cp[f"{pfx}_ep"] = wall, mono, ep
    held = max(0.0, wall - float(cp[f"{pfx}_since"]))
    if ep and ep == cp.get(f"{pfx}_ep") and cp.get(f"{pfx}_mono") is not None:
        held = max(held, mono - float(cp[f"{pfx}_mono"]))
    return held >= HOLD_GRACE_S


def _eval_reset(
    wst: Dict[str, Any], rem: float, prev_rem: Optional[float], obs_rs: Optional[float],
    obs_gen: str, wall: float, pol: Dict[str, Any], refunded: bool, stops: Set[str], holds: Set[str],
) -> None:
    pinned, prov = _finite(wst.get("pinned_reset_utc")), str(wst.get("reset_prov") or "")
    old_gen = str(wst.get("generation") or "")
    if (obs_gen and old_gen and obs_gen != old_gen) or (
        prov == "authoritative" and pinned and obs_rs and obs_rs > pinned + SHIFT_S
    ):
        stops.add("STOP_QUOTA_RESET_DETECTED")
    elif prov == "relative_estimate" and pinned and obs_rs and abs(obs_rs - pinned) > SHIFT_S:
        holds.add("HOLD_RESET_CONFIRM")
    if refunded:
        wst["jump_hold_since"] = wst["jump_base_pct"] = None
    elif wst.get("jump_hold_since") is not None:
        base_r = float(wst["jump_base_pct"] if wst.get("jump_base_pct") is not None else (prev_rem or rem))
        if rem < base_r + 5.0:
            wst["jump_hold_since"] = wst["jump_base_pct"] = None
        elif (wall - float(wst["jump_hold_since"])) >= JUMP_CONFIRM_S:
            stops.add("STOP_QUOTA_RESET_DETECTED")
        else:
            holds.add("HOLD_RESET_CONFIRM")
    elif prev_rem is not None and (rem - prev_rem) >= JUMP_PP:
        if pol.get("stop_on_jump_immediate"):
            stops.add("STOP_QUOTA_RESET_DETECTED")
        else:
            wst["jump_hold_since"], wst["jump_base_pct"] = wall, prev_rem
            holds.add("HOLD_RESET_CONFIRM")


def _collect_obs_pools(raw_pools: Any) -> Dict[str, Tuple[Optional[float], Optional[float], Optional[float], str]]:
    obs_map: Dict[str, Tuple[Optional[float], Optional[float], Optional[float], str]] = {}
    for p in (raw_pools if isinstance(raw_pools, list) else []):
        wk = _window_key(p) if isinstance(p, dict) else ""
        if not wk:
            continue
        pr, pt = _obs_rem(p), _parse_iso_utc(p.get("telemetry_at"))
        prs = _parse_iso_utc(p.get("reset_at") or p.get("resets_at"))
        pgen = str(p.get("generation") or p.get("epoch_id") or "").strip()
        if wk in obs_map:
            o_r, o_t, o_rs, o_g = obs_map[wk]
            pr = None if (o_r is None or pr is None or o_t != pt) else min(o_r, pr)
            prs, pgen = (prs if prs is not None else o_rs), (pgen or o_g)
        obs_map[wk] = (pr, pt, prs, pgen)
    return obs_map


def evaluate_stop(
    policy: Dict[str, Any], checkpoint: Dict[str, Any],
    observations: Optional[Dict[str, Any]], clock: Dict[str, Any],
) -> Dict[str, Any]:
    """Pure fail-closed stop evaluator (zero I/O, zero run_pace reuse)."""
    cp, obs = _copy(checkpoint), (observations or {})
    if cp.get("stop_code"):
        return {"action": "stop", "stop_code": cp["stop_code"], "stop_mode": cp.get("stop_mode", "IMMEDIATE_STOP"),
                "stop_reasons": list(cp.get("stop_reasons") or [cp["stop_code"]]), "hold_reasons": [],
                "next_wake_s": 0, "checkpoint": cp}
    wall, mono, m_ep = _finite(clock.get("wall_utc")), _finite(clock.get("mono_s")), str(clock.get("mono_epoch") or "")
    if wall is None or mono is None:
        return {"action": "stop", "stop_code": "STOP_CLOCK_UNRELIABLE", "stop_mode": "IMMEDIATE_STOP",
                "stop_reasons": ["STOP_CLOCK_UNRELIABLE"], "hold_reasons": ["HOLD_CLOCK"],
                "next_wake_s": 0, "checkpoint": cp}
    stops, holds = set(), set()
    same_ep = bool(m_ep and m_ep == cp.get("last_mono_epoch"))
    prev_wall, prev_mono = _finite(cp.get("last_wall_utc")), _finite(cp.get("last_mono_s"))
    mono_d = (mono - prev_mono) if (same_ep and prev_mono is not None) else None
    cross_back = prev_wall is not None and wall < prev_wall - 5.0
    mono_bad = mono_d is not None and prev_wall is not None and (
        mono_d < 0 or abs((wall - prev_wall) - mono_d) > CLOCK_GAP_S)
    clk_bad = bool(cp.get("clock_hold_since") is not None and not obs.get("clock_verified")) or cross_back or mono_bad
    stops.update(("STOP_CLOCK_UNRELIABLE",) if _hold_expired(cp, "clock_hold", clk_bad, wall, mono, m_ep) else ())
    holds.update(("HOLD_CLOCK",) if clk_bad else ())
    deadline, prev_rem = _finite(cp.get("deadline_utc")), _finite(cp.get("remaining_s"))
    if deadline is not None:
        cand_r = (prev_rem - mono_d) if (mono_d is not None and mono_d >= 0 and prev_rem is not None) else prev_rem
        cp["remaining_s"] = min(cand_r, deadline - wall) if cand_r is not None else (deadline - wall)
        stops.update(("STOP_USER_DEADLINE_REACHED",) if cp["remaining_s"] <= 0 else ())
    cp["last_wall_utc"], cp["last_mono_s"], cp["last_mono_epoch"] = wall, mono, m_ep

    stop_on_reset = bool(policy.get("stop_on_reset", True))
    max_age = float(policy.get("max_telemetry_age_s") or DEFAULT_MAX_AGE_S)
    max_spend, max_tokens = _finite(policy.get("max_spend_pct")), _finite(policy.get("max_tokens"))
    monitor_tel = (stop_on_reset or policy.get("stop_at_remaining_pct") is not None
                   or max_spend is not None or max_tokens is not None)
    obs_map, ref_raw = _collect_obs_pools(obs.get("pools")), (obs.get("refund_acks") or {})
    refunds = ({k: bool(v) for k, v in ref_raw.items()} if isinstance(ref_raw, dict)
               else {str(x): True for x in ref_raw})
    any_stale, to_reset_s = False, None

    for wk, wst in (cp.get("windows") or {}).items() if monitor_tel else ():
        pinned, prov = _finite(wst.get("pinned_reset_utc")), str(wst.get("reset_prov") or "")
        if stop_on_reset and prov == "authoritative" and pinned is not None:
            to_reset_s = pinned - wall if to_reset_s is None else min(to_reset_s, pinned - wall)
            stops.update(("STOP_QUOTA_RESET_DETECTED",) if (wall >= pinned and "HOLD_CLOCK" not in holds) else ())
        item, last_tel = obs_map.get(wk), _finite(wst.get("last_telemetry_at"))
        if (item is None or item[0] is None or item[1] is None or (item[1] - wall) > 5.0
                or (wall - item[1]) > max_age or (last_tel is not None and item[1] < last_tel)):
            any_stale = True
            continue
        rem, tel_at, obs_rs, obs_gen = item
        eff_fl = max(RESERVE_FLOOR_MIN, float(wst.get("effective_floor") or RESERVE_FLOOR_MIN))
        stops.update(("STOP_QUOTA_FLOOR_REACHED",) if rem <= eff_fl else ())
        prev_r = _finite(wst.get("last_rem_pct"))
        wst["observed_spend_pp"] = float(wst.get("observed_spend_pp") or 0.0) + (
            (prev_r - rem) if (prev_r is not None and rem < prev_r and wst.get("jump_hold_since") is None) else 0.0)
        tot_p = wst["observed_spend_pp"] + float(wst.get("reserved_pp") or 0.0)
        stops.update(("STOP_QUOTA_BUDGET_REACHED",) if (max_spend is not None and tot_p >= max_spend) else ())
        if stop_on_reset:
            _eval_reset(wst, rem, prev_r, obs_rs, obs_gen, wall, policy, bool(refunds.get(wk)), stops, holds)
        if wst.get("jump_hold_since") is None:
            wst["last_rem_pct"] = rem
        wst["last_telemetry_at"], wst["generation"] = tel_at, (obs_gen or wst.get("generation", ""))

    if max_tokens is not None:
        tok = _finite(obs.get("tokens_total"))
        if tok is None or tok < 0.0:
            any_stale = True
        else:
            cp["observed_tokens"] = max(float(cp.get("observed_tokens") or 0.0), tok)
            tot_t = cp["observed_tokens"] + float(cp.get("reserved_tokens") or 0.0)
            stops.update(("STOP_QUOTA_BUDGET_REACHED",) if tot_t >= max_tokens else ())
    if monitor_tel:
        holds.update(("HOLD_TELEMETRY_STALE",) if any_stale else ())
        stops.update(("STOP_TELEMETRY_UNAVAILABLE",)
                     if _hold_expired(cp, "telemetry_hold", any_stale, wall, mono, m_ep) else ())
    stops.update(("STOP_NO_VALUE_TASKS",) if (not stops and not holds and obs.get("no_value_ready")) else ())
    if stops:
        ranked = sorted(stops, key=lambda c: STOP_PRIORITY.index(c) if c in STOP_PRIORITY else 99)
        mode = "IMMEDIATE_STOP" if ranked[0] in IMMEDIATE_STOPS else "DRAINING"
        cp.update(stop_code=ranked[0], stop_reasons=ranked, stop_mode=mode, stop_at=wall)
        return {"action": "stop", "stop_code": ranked[0], "stop_mode": mode, "stop_reasons": ranked,
                "hold_reasons": sorted(holds), "next_wake_s": 0, "checkpoint": cp}
    wake = 15 if holds else min([1800] + ([max(1, int(cp["remaining_s"]))] if cp.get("remaining_s") else [])
                                + ([max(1, int(to_reset_s))] if (to_reset_s or 0) > 0 else []))
    return {"action": "hold" if holds else "continue", "stop_code": None, "stop_mode": None,
            "stop_reasons": [], "hold_reasons": sorted(holds), "next_wake_s": wake, "checkpoint": cp}


def _git(cwd: str, args: Sequence[str], timeout: float = 5.0) -> subprocess.CompletedProcess:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0",
               GIT_COMMITTER_NAME=os.environ.get("GIT_COMMITTER_NAME") or "swarm-it",
               GIT_COMMITTER_EMAIL=os.environ.get("GIT_COMMITTER_EMAIL") or "swarm-it@localhost",
               GIT_AUTHOR_NAME=os.environ.get("GIT_AUTHOR_NAME") or "swarm-it",
               GIT_AUTHOR_EMAIL=os.environ.get("GIT_AUTHOR_EMAIL") or "swarm-it@localhost")
    cmd = ["git", "-c", "core.quotepath=false", "-c", "core.hooksPath=/dev/null",
           "-c", "commit.gpgsign=false", "-C", cwd, *args]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, env=env, check=False)


def _resolve_ref(repo_cwd: str, ref: str) -> Optional[str]:
    try:
        pr = _git(repo_cwd, ["rev-parse", "--verify", "--quiet", ref])
        return pr.stdout.strip() if pr.returncode == 0 and pr.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _git_common_dir(repo_cwd: str) -> pathlib.Path:
    pr = _git(repo_cwd, ["rev-parse", "--git-common-dir"])
    _req(pr.returncode == 0 and pr.stdout.strip(), _gov.EXIT_BAD_INPUT, "NOT_A_GIT_REPO")
    gd = pathlib.Path(pr.stdout.strip())
    return gd if gd.is_absolute() else (pathlib.Path(repo_cwd) / gd).resolve()


def _del_prep_ref(repo_cwd: str, did: str) -> None:
    try:
        _git(repo_cwd, ["update-ref", "-d", f"refs/swarm-it/prepared/{did}"])
    except (OSError, subprocess.TimeoutExpired):
        pass


def _git_state_clean(cwd: str) -> Tuple[Optional[str], bool, str]:
    try:
        h, s, g = (_git(cwd, ["rev-parse", "HEAD"]), _git(cwd, ["status", "--porcelain"]),
                   _git(cwd, ["rev-parse", "--git-dir"]))
    except (OSError, subprocess.TimeoutExpired):
        return (None, False, "git_probe_failed")
    if h.returncode or s.returncode or g.returncode:
        return (None, False, "git_probe_failed")
    gd = pathlib.Path(g.stdout.strip())
    gd = gd if gd.is_absolute() else (pathlib.Path(cwd) / gd)
    marks = [m for m in _GIT_MARKS if os.path.lexists(gd / m)]
    return (h.stdout.strip(), not marks and not s.stdout.strip(),
            f"git_op:{marks[0]}" if marks else ("worktree_dirty" if s.stdout.strip() else "ok"))


def _target_ref_checked_out(repo_cwd: str, target_ref: str) -> bool:
    try:
        pr = _git(repo_cwd, ["worktree", "list", "--porcelain"])
    except (OSError, subprocess.TimeoutExpired):
        return True
    return pr.returncode != 0 or any(ln.strip() == f"branch {target_ref}" for ln in pr.stdout.splitlines())


def _same_repo_wt(wt: str, repo_cwd: str) -> bool:
    if not wt or any(ch in wt for ch in ("\x00", "\r", "\n")) or not pathlib.Path(wt).is_dir():
        return False
    try:
        return _git_common_dir(wt) == _git_common_dir(repo_cwd)
    except (OSError, subprocess.TimeoutExpired, _gov.GovError):
        return False


def _verify_candidate(
    wt: str, base_oid: str, writes: Sequence[str], *, max_diff_lines: Optional[int],
    forbidden_extra: Sequence[str], verify_cmds: Sequence[Sequence[str]],
    test_timeout_s: int, dispatch_id: str, allow_binary: bool = False,
) -> Tuple[bool, Dict[str, Any], str]:
    cand_oid, clean, reason = _git_state_clean(wt)
    if not clean or not cand_oid or cand_oid == base_oid:
        return (False, {}, "empty_diff" if (clean and cand_oid == base_oid) else reason)
    if _git(wt, ["rev-list", "--parents", "-n", "1", cand_oid]).stdout.strip().split() != [cand_oid, base_oid]:
        return (False, {}, "requires_single_parent_on_base")
    raw = _git(wt, ["diff", "--raw", "--no-renames", "-z", base_oid, cand_oid])
    if raw.returncode != 0 or any(
        len(p := m[1:].split()) >= 2 and (p[0] in ("120000", "160000") or p[1] in ("120000", "160000"))
        for m in raw.stdout.split("\0")[::2] if m.startswith(":")
    ):
        return (False, {}, "disallowed_git_mode")
    ns = _git(wt, ["diff", "--numstat", "--no-renames", "-z", base_oid, cand_oid])
    bad_bin = not allow_binary and (ns.returncode != 0
                                    or any(r.split("\t", 2)[:2] == ["-", "-"] for r in ns.stdout.split("\0")))
    if bad_bin:
        return (False, {}, "disallowed_binary_diff")
    forbid = tuple(dict.fromkeys((*_ops._FORBIDDEN_DEFAULT_PREFIXES, *(str(p) for p in forbidden_extra))))
    sc = _ops.run_verify_scope(wt, writes, base_ref=base_oid, max_diff_lines=max_diff_lines, forbidden_prefixes=forbid)
    if sc.get("verdict") != "PASS":
        return (False, {}, f"scope_{sc.get('verdict')}")
    tp = _git(wt, ["rev-parse", f"{cand_oid}^{{tree}}"])
    tree_oid = tp.stdout.strip() if tp.returncode == 0 else ""
    if not tree_oid:
        return (False, {}, "tree_probe_failed")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0")
    digests: List[str] = []
    for argv in ([str(c) for c in cmd if str(c)] for cmd in verify_cmds):
        if not argv:
            continue
        try:
            wrapped = _io.wrap_win_cmd(argv)
            res = subprocess.run(wrapped, cwd=wt, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=test_timeout_s, env=env, check=False)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return (False, {}, "verify_cmd_timeout_or_error")
        if res.returncode != 0:
            return (False, {}, f"verify_cmd_failed:{res.returncode}")
        digests.append(_sha(_canon([argv, res.returncode]), 12))
    a_oid, a_clean, a_r = _git_state_clean(wt)
    if not a_clean or a_oid != cand_oid or _git(wt, ["rev-parse", f"{cand_oid}^{{tree}}"]).stdout.strip() != tree_oid:
        return (False, {}, f"post_test_mutation:{a_r}")
    return (True, {"dispatch_id": dispatch_id, "base_oid": base_oid, "cand_oid": cand_oid, "tree_oid": tree_oid,
                   "gate_digest": _sha(_canon([sc.get("changed_files"), digests]), 16)}, "ok")


def _rec_hash(rec: Dict[str, Any]) -> str:
    return _sha(_canon({k: v for k, v in rec.items() if k != "hash"}), 24)


def _read_ledger(rd: pathlib.Path) -> List[Dict[str, Any]]:
    lp = rd / "sprint_ledger.jsonl"
    if not lp.is_file():
        return []
    try:
        lines = [x for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, UnicodeDecodeError):
        raise _gov.GovError(_gov.EXIT_CORRUPT, "LEDGER_ENCODING_CORRUPT")
    recs, prev_h = [], "0" * 24
    for i, ln in enumerate(lines, 1):
        try:
            obj = _io.loads_json_strict(ln)
        except ValueError:
            raise _gov.GovError(_gov.EXIT_CORRUPT, "LEDGER_JSON_CORRUPT")
        _req(isinstance(obj, dict) and obj.get("schema") == LEDGER_SCHEMA and obj.get("seq") == i
             and obj.get("prev") == prev_h and obj.get("hash") == _rec_hash(obj),
             _gov.EXIT_CORRUPT, "LEDGER_CHAIN_CORRUPT")
        prev_h = str(obj["hash"])
        recs.append(obj)
    return recs


def _append_ledger_rec(rd: pathlib.Path, rec: Dict[str, Any]) -> None:
    with open(rd / "sprint_ledger.jsonl", "ab") as f:
        f.write((_canon(rec) + "\n").encode("utf-8"))
        f.flush()
        os.fsync(f.fileno())


def _compact_snapshot(recs: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    snap: Dict[str, Any] = {
        "schema": SPRINT_SCHEMA, "seq": 0, "head": "0" * 24, "candidates": {}, "queue": [], "done_sigs": [],
        "done_tasks": [], "sig_attempts": {}, "cooldowns": {}, "exhausted_sigs": [], "next_task_seq": 1,
        "pending_pub": None, "active_map": {}, "origin_oid": "", "expected_oid": "", "target_ref": "",
        "policy": {}, "clock": {}, "goal_key": "", "verify_cmds": [], "test_timeout_s": DEFAULT_TEST_TIMEOUT_S,
        "max_diff_lines": None, "forbidden_prefixes": [], "max_empty_rounds": DEFAULT_EMPTY_ROUNDS,
        "enrolled_pools": [], "empty_rounds": 0, "last_refill_at": None, "adaptive_limit": _gov.FANOUT_CAP,
        "warnings": [],
    }
    for r in recs:
        k, d = str(r.get("kind") or ""), r.get("delta") or {}
        snap["seq"], snap["head"] = int(r["seq"]), str(r["hash"])
        if k == "INIT":
            snap.update({f: _copy(d[f]) for f in _SNAP_INIT_KEYS if f in d})
        elif k == "CHECKPOINT":
            snap["clock"] = _copy(d["clock"])
        elif k == "CANDIDATES":
            for c in d.get("items") or []:
                snap["candidates"][c["sig"]] = c
                snap["queue"] = list(dict.fromkeys(snap["queue"] + [c["sig"]]))
        elif k == "DISPATCH":
            sig = str(d["sig"])
            snap["active_map"][str(d["dispatch_id"])] = _copy(d)
            snap["sig_attempts"][sig] = int(snap["sig_attempts"].get(sig, 0)) + 1
            snap["next_task_seq"] = max(int(snap["next_task_seq"]), int(d.get("next_task_seq", 1)))
            snap["queue"] = [x for x in snap["queue"] if x != sig]
        elif k == "PREPARED":
            snap["pending_pub"] = _copy(d)
        elif k == "PUBLISHED":
            did, sig, tid = str(d["dispatch_id"]), str(d["sig"]), str(d["task_id"])
            snap.update(expected_oid=str(d["cand_oid"]), pending_pub=None, empty_rounds=0)
            snap["active_map"].pop(did, None)
            snap["cooldowns"].pop(sig, None)
            snap["done_sigs"] = list(dict.fromkeys(snap["done_sigs"] + [sig]))
            snap["done_tasks"] = list(dict.fromkeys(snap["done_tasks"] + [tid]))
        elif k == "FAIL":
            sig = str(d["sig"])
            snap["active_map"].pop(str(d["dispatch_id"]), None)
            snap["pending_pub"] = None if d.get("clear_pending") else snap["pending_pub"]
            if int(snap["sig_attempts"].get(sig, 1)) >= SIG_ATTEMPT_CAP or d.get("exhaust"):
                snap["cooldowns"].pop(sig, None)
                snap["exhausted_sigs"] = list(dict.fromkeys(snap["exhausted_sigs"] + [sig]))
            elif d.get("cooldown_until") is not None:
                snap["cooldowns"][sig] = float(d["cooldown_until"])
                snap["queue"] = list(dict.fromkeys(snap["queue"] + [sig]))
        elif k == "REFILL":
            snap["empty_rounds"], snap["last_refill_at"] = int(d["empty_rounds"]), d.get("at")
        elif k == "STOP":
            snap["clock"].update({f: d[f] for f in ("stop_code", "stop_mode", "stop_reasons", "stop_at")})
    return snap


def _sync_reservations(snap: Dict[str, Any]) -> None:
    clk, wins = (snap.get("clock") or {}), ((snap.get("clock") or {}).get("windows") or {})
    for wst in wins.values():
        wst["reserved_pp"] = 0.0
    for info in (snap.get("active_map") or {}).values():
        if str(info.get("wk") or "") in wins:
            wins[str(info["wk"])]["reserved_pp"] += float(info.get("res_pp") or 0.0)
    clk["reserved_tokens"] = sum(float(i.get("res_tok") or 0.0) for i in (snap.get("active_map") or {}).values())


def _compact_gov_state(draft: Dict[str, Any], force_notes: bool) -> None:
    live_t = {a["task"] for a in draft["attempts"].values()
              if a["state"] in _gov.ACTIVE_ATTEMPT_STATES or a["state"] == "blocked"}
    for k_d in [k for k, a in draft["attempts"].items()
                if a["state"] in ("done", "failed") and a["task"] not in live_t]:
        draft["attempts"].pop(k_d, None)
    kept_t = {a["task"] for a in draft["attempts"].values()}
    for k_t in [k for k, t in draft["tasks"].items() if t["state"] in ("done", "dropped") and k not in kept_t]:
        draft["tasks"].pop(k_t, None)
    if force_notes and len(draft.get("notes") or []) > 5:
        draft["notes"] = list(draft["notes"])[-5:]


def _commit_journal(
    rd: pathlib.Path, state: Dict[str, Any], kind: str, delta: Dict[str, Any], *,
    now: int, op_id: str, gov_events: Optional[Sequence[Dict[str, Any]]] = None,
    fence: str = "", compact_terminal: bool = False, repo_cwd: Optional[str] = None,
) -> Dict[str, Any]:
    sp = state.get("sprint") or {"v": 1, "seq": 0, "head": "0" * 24}
    rec = {"schema": LEDGER_SCHEMA, "seq": int(sp.get("seq", 0)) + 1, "prev": str(sp.get("head") or ("0" * 24)),
           "op_id": op_id, "rev": int(state["rev"]) + 1, "epoch": int(state["epoch"]),
           "kind": kind, "ts": float(now), "delta": delta}
    rec["hash"] = _rec_hash(rec)
    marker = {"v": 1, "seq": rec["seq"], "head": rec["hash"], "stop_code": sp.get("stop_code"),
              "stop_mode": sp.get("stop_mode"), "stop_at": sp.get("stop_at"), "outbox": rec}
    stop_src = delta if kind == "STOP" else ((delta.get("clock") or {}) if kind == "CHECKPOINT" else {})
    if stop_src.get("stop_code"):
        marker.update({f: stop_src[f] for f in ("stop_code", "stop_mode", "stop_at")})

    def _pre(draft: Dict[str, Any]) -> None:
        draft["sprint"] = marker
        if compact_terminal or len(_canon(draft).encode("utf-8")) >= COMPACT_AT_BYTES:
            _compact_gov_state(draft, kind == "STOP")
        lim = _gov.MAX_STATE_BYTES - (4096 if kind == "DISPATCH" else 512)
        _req(len(_canon(draft).encode("utf-8")) <= lim, _gov.EXIT_GUARD, "HOLD_STATE_FULL")

    if gov_events:
        res = _gov._apply_locked(rd, state, fence, gov_events, repo_cwd=repo_cwd, now=now,
                                 allow_sprint=True, pre_commit=_pre)
        state = _gov._load_state(rd)
    else:
        draft = _copy(state)
        _pre(draft)
        draft["epoch_rev"] = int(state["epoch_rev"]) + 1
        _gov._commit_state(rd, draft, now, f"sprint_{kind.lower()}")
        state, res = draft, {"rev": draft["rev"], "status": draft["status"], "results": []}
    _append_ledger_rec(rd, rec)
    snap = _compact_snapshot(_read_ledger(rd))
    _sync_reservations(snap)
    _io.atomic_write_bytes(str(rd / "sprint.json"), (_canon(snap) + "\n").encode("utf-8"), mode=0o600)
    return {"state": state, "snap": snap, "apply": res}


def _reconcile_outbox(rd: pathlib.Path, state: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    recs, sp = _read_ledger(rd), state.get("sprint")
    _req(isinstance(sp, dict), _gov.EXIT_BAD_INPUT, "NOT_A_SPRINT_RUN")
    ob = sp.get("outbox")
    if isinstance(ob, dict):
        ob_seq = int(ob.get("seq", 0))
        if ob_seq == len(recs) + 1:
            _req(ob.get("prev") == (recs[-1]["hash"] if recs else "0" * 24) and ob.get("hash") == _rec_hash(ob),
                 _gov.EXIT_CORRUPT, "OUTBOX_CHAIN_MISMATCH")
            _append_ledger_rec(rd, ob)
            recs.append(ob)
        else:
            _req(1 <= ob_seq <= len(recs) and recs[ob_seq - 1].get("hash") == ob.get("hash"),
                 _gov.EXIT_CORRUPT, "OUTBOX_LEDGER_DIVERGENCE")
    exp_head = str(sp.get("head") or ("0" * 24))
    head_ok = (not recs and exp_head == "0" * 24) or (bool(recs) and recs[-1]["hash"] == exp_head)
    _req(len(recs) == int(sp.get("seq", 0)) and head_ok, _gov.EXIT_CORRUPT, "LEDGER_STATE_MISMATCH")
    snap = _compact_snapshot(recs)
    _sync_reservations(snap)
    sp_path = rd / "sprint.json"
    try:
        cur_h = _io.loads_json_strict(sp_path.read_text(encoding="utf-8")).get("head") if sp_path.is_file() else None
    except (OSError, ValueError, AttributeError):
        cur_h = None
    if cur_h != snap["head"]:
        _io.atomic_write_bytes(str(sp_path), (_canon(snap) + "\n").encode("utf-8"), mode=0o600)
    return (state, snap)


def _admit_candidates(
    snap: Dict[str, Any], raw_items: Sequence[Dict[str, Any]], enrolled_pools: Sequence[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    goal_key = str(snap.get("goal_key") or "")
    blocked = set(snap["done_sigs"]) | set(snap["exhausted_sigs"]) | set(snap["candidates"])
    pool_map = {str(p.get("id") or ""): p for p in enrolled_pools if isinstance(p, dict) and p.get("id")}
    accepted, rejected = [], []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        cid = str(raw.get("id") or raw.get("issue_id") or "").strip()
        kind = str(raw.get("kind") or raw.get("workload_class") or "code_edit").strip().lower()
        writes = [str(w) for w in (raw.get("writes") or raw.get("write_scope") or []) if str(w).strip()]
        target = str(raw.get("target") or (writes[0] if writes else "")).strip()
        issue_id, ev = str(raw.get("issue_id") or cid).strip(), str(raw.get("evidence") or "").strip()
        pool_id = str(raw.get("pool") or (next(iter(pool_map)) if pool_map else "default")).strip()
        pinfo = pool_map.get(pool_id) or {}
        tier = str(raw.get("tier") or "T3").upper()
        est_p = _finite(raw.get("est_spend_pp", 0.0) if raw.get("est_spend_pp") is not None else 0.0)
        est_t = _finite(raw.get("est_tokens", 0.0) if raw.get("est_tokens") is not None else 0.0)
        sig = candidate_signature(goal_key, kind, target, issue_id)
        no_lean = (tier in ("T1", "T2") or bool(raw.get("exclusive"))) and (
            str(pinfo.get("tier") or "").lower() == "lean")
        err = (
            "missing_evidence" if not ev else
            "goal_mismatch" if raw.get("goal_key") and str(raw["goal_key"]).strip().lower() != goal_key.lower() else
            "generic_audit" if (cid in GENERIC_AUDITS or kind == "generic_audit") and not raw.get("issue_id") else
            "missing_writes" if kind == "code_edit" and not writes else
            "missing_contract" if raw.get("read_only") and not isinstance(raw.get("output_contract"), dict) else
            "unknown_pool" if pool_map and pool_id not in pool_map else
            "invalid_estimate" if est_p is None or est_p < 0.0 or est_t is None or est_t < 0.0 else
            "unauthorized_paid" if pinfo.get("is_metered_paid") and not _strict_paid_ok(pinfo) else
            "tier_downgrade" if no_lean else
            "dup_or_done" if sig in blocked else ""
        )
        if err:
            rejected.append(f"{err}:{cid}")
            continue
        blocked.add(sig)
        accepted.append({
            "sig": sig, "id": cid[:48] or sig[:8], "kind": kind, "target": target, "issue_id": issue_id[:64],
            "writes": writes, "deps": [str(x) for x in (raw.get("deps") or [])], "pool": pool_id,
            "wk": _window_key(pinfo) if pinfo else "", "tier": tier, "claim": str(raw.get("claim") or "wrapper"),
            "evidence": _io.cjk_boundary_redact(ev)[:240], "est_spend_pp": est_p, "est_tokens": est_t,
            "soft_s": int(raw.get("soft_s") or 1800), "hard_s": int(raw.get("hard_s") or 5400),
            "grant": raw.get("grant"), "read_only": bool(raw.get("read_only", False)),
            "output_contract": raw.get("output_contract"),
        })
    return (accepted, rejected)


def _shutdown_events(state: Dict[str, Any], allow_close: bool = True) -> List[Dict[str, Any]]:
    cur, evs = state["status"], []
    live_t = {a["task"] for a in state["attempts"].values() if a["state"] in _gov.ACTIVE_ATTEMPT_STATES}
    if not live_t:
        evs.extend({"type": "drop", "id": k} for k, t in state["tasks"].items() if t["state"] == "open")
    if cur == "INIT":
        evs.append({"type": "transition", "to": "PAUSED"})
        cur = "PAUSED"
    if cur in ("WAVE0_IGNITED", "RAMPING", "STEERING", "PAUSED"):
        evs.append({"type": "transition", "to": "DRAINING"})
        cur = "DRAINING"
    if cur == "DRAINING" and not live_t and allow_close:
        evs.append({"type": "transition", "to": "CLOSED"})
    return evs


def _build_windows(enrolled: Sequence[Dict[str, Any]], user_floor: Optional[float], now_utc: float) -> Tuple[
    Dict[str, Dict[str, Any]], List[str]
]:
    wins: Dict[str, Dict[str, Any]] = {}
    warns = [f"CLAMPED_FLOOR:{user_floor}->{RESERVE_FLOOR_MIN}"] if (
        user_floor is not None and user_floor < RESERVE_FLOOR_MIN) else []
    for p in enrolled:
        wk = _window_key(p) if isinstance(p, dict) else ""
        if not wk or wk in wins:
            continue
        _req(not p.get("is_metered_paid") or _strict_paid_ok(p), _gov.EXIT_BAD_INPUT, f"UNAUTHORIZED_PAID_POOL:{wk}")
        rs_ts = _parse_iso_utc(p.get("reset_at") or p.get("resets_at"))
        prov = str(p.get("reset_provenance") or ("authoritative" if rs_ts else "missing_or_stale"))
        if rs_ts is not None and rs_ts <= now_utc:
            rs_ts, prov = None, "missing_or_stale"
        wins[wk] = {
            "pinned_reset_utc": rs_ts, "reset_prov": prov,
            "generation": str(p.get("generation") or p.get("epoch_id") or "").strip(),
            "last_rem_pct": _obs_rem(p), "last_telemetry_at": _parse_iso_utc(p.get("telemetry_at")),
            "effective_floor": max(RESERVE_FLOOR_MIN, float(p.get("reserve_pct") or 0.0),
                                   float(p.get("policy_stop_below_pct") or 0.0),
                                   float(user_floor if user_floor is not None else RESERVE_FLOOR_MIN)),
            "observed_spend_pp": 0.0, "reserved_pp": 0.0, "jump_hold_since": None, "jump_base_pct": None,
        }
    return (wins, warns)


def _finalize_pub(
    rd: pathlib.Path, repo_cwd: str, state: Dict[str, Any], pend: Dict[str, Any], fence: str, now_i: int,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    did, gd = pend["dispatch_id"], pend["receipt"]["gate_digest"]
    att, evs = state["attempts"].get(did), []
    if att and att["state"] in _gov.ACTIVE_ATTEMPT_STATES:
        evs.append({"type": "report", "dispatch_id": did, "report": {
            "schema": _gov.REPORT_SCHEMA, "dispatch_id": did, "outcome": "done",
            "summary": f"verified publish {pend['cand_oid'][:12]} gate={gd}", "files": [], "checks": [gd]}})
    if state["status"] == "INIT" and att:
        evs.append({"type": "transition", "to": "WAVE0_IGNITED"})
    elif state["status"] == "WAVE0_IGNITED":
        evs.extend(([] if state.get("plan_digest") else [{"type": "set", "field": "plan_digest", "value": gd}])
                   + [{"type": "transition", "to": "RAMPING"}])
    delta = {"dispatch_id": did, "task_id": pend["task_id"], "sig": pend["sig"],
             "cand_oid": pend["cand_oid"], "receipt": pend["receipt"]}
    res = _commit_journal(rd, state, "PUBLISHED", delta, now=now_i, op_id=f"pub-{did}",
                          gov_events=evs or None, fence=fence, compact_terminal=True, repo_cwd=repo_cwd)
    head_now, clean_now, _ = _git_state_clean(repo_cwd)
    if clean_now and head_now == pend["cand_oid"]:
        st2 = _gov._load_state(rd)
        st2["baseline"] = _gov._git_baseline(repo_cwd)
        _gov._commit_state(rd, st2, now_i, "sprint_baseline")
        return (st2, res["snap"])
    return (res["state"], res["snap"])


def _replay_and_verify(
    repo_cwd: str, wt: str, base_oid: str, exp_oid: str, info: Dict[str, Any],
    snap: Dict[str, Any], did: str, prep_tag: str = "",
) -> Tuple[str, Dict[str, Any], str]:
    if not _same_repo_wt(wt, repo_cwd):
        return ("fail", {}, "invalid_or_cross_repo_wt")
    kw = {"max_diff_lines": snap.get("max_diff_lines"), "forbidden_extra": snap.get("forbidden_prefixes") or [],
          "verify_cmds": snap.get("verify_cmds") or [], "dispatch_id": did,
          "test_timeout_s": int(snap.get("test_timeout_s") or DEFAULT_TEST_TIMEOUT_S)}
    if exp_oid == base_oid:
        ok, rec, why = _verify_candidate(wt, base_oid, info["writes"], **kw)
        return ("ok" if ok else "fail", rec, why)
    cand_oid, clean, why = _git_state_clean(wt)
    if not clean or not cand_oid or cand_oid == base_oid:
        return ("fail", {}, why or "empty_diff")
    if _git(wt, ["rev-list", "--parents", "-n", "1", cand_oid]).stdout.strip().split() != [cand_oid, base_oid]:
        return ("fail", {}, "requires_single_parent_on_base")
    tmp_wt = pathlib.Path(tempfile.mkdtemp(prefix="swarm-it-int-"))
    try:
        if _git(repo_cwd, ["worktree", "add", "--detach", str(tmp_wt), exp_oid]).returncode != 0:
            return ("fail", {}, "integration_wt_failed")
        if _git(str(tmp_wt), ["cherry-pick", "--no-edit", cand_oid]).returncode != 0:
            _git(str(tmp_wt), ["cherry-pick", "--abort"])
            return ("conflict", {}, "replay_conflict")
        ok, rec, why2 = _verify_candidate(str(tmp_wt), exp_oid, info["writes"], **kw)
        if ok:
            _git(repo_cwd, ["update-ref", f"refs/swarm-it/prepared/{prep_tag or did}", rec["cand_oid"]])
        return ("ok" if ok else "fail", rec, why2)
    finally:
        _git(repo_cwd, ["worktree", "remove", "--force", str(tmp_wt)])
        shutil.rmtree(tmp_wt, ignore_errors=True)


def _stop_commit(rd: pathlib.Path, state: Dict[str, Any], code: str, mode: str, reasons: List[str],
                 ts: float, fence: str, extra: Optional[Dict[str, Any]] = None,
                 repo_cwd: Optional[str] = None) -> Dict[str, Any]:
    return _commit_journal(
        rd, state, "STOP", {"stop_code": code, "stop_mode": mode, "stop_reasons": reasons, "stop_at": ts,
                            **(extra or {})},
        now=int(ts), op_id=f"stop-{state['rev']}", gov_events=_shutdown_events(state, bool(repo_cwd)) or None,
        fence=fence, compact_terminal=(mode == "DRAINING"), repo_cwd=repo_cwd)


def _read_stdin_obj() -> Dict[str, Any]:
    obj = _io.loads_json_strict(sys.stdin.read() or "{}")
    _req(isinstance(obj, dict), _gov.EXIT_BAD_INPUT, "stdin must be a JSON object")
    return obj


def _sprint_init(args: argparse.Namespace) -> Tuple[int, Dict[str, Any]]:
    _req(_io.fcntl is not None or _io.msvcrt is not None, _gov.EXIT_BAD_INPUT, "NO_KERNEL_LOCK_BACKEND")
    payload = _read_stdin_obj()
    repo_cwd, rd = str(pathlib.Path(args.repo_cwd).resolve()), pathlib.Path(args.run_dir).resolve()
    _req(not os.path.lexists(rd), _gov.EXIT_GUARD, "run_dir already exists")
    origin_oid, clean, why = _git_state_clean(repo_cwd)
    _req(origin_oid and clean, _gov.EXIT_BAD_INPUT, f"REPO_NOT_CLEAN:{why}")
    target_ref = str(args.target_ref or payload.get("target_ref") or "refs/heads/sprint-target").strip()
    _req(_REF_RE.match(target_ref) and not _target_ref_checked_out(repo_cwd, target_ref),
         _gov.EXIT_BAD_INPUT, "INVALID_OR_CHECKED_OUT_TARGET_REF")
    cur_ref = _resolve_ref(repo_cwd, target_ref)
    _req((cur_ref is None and _git(repo_cwd, ["update-ref", target_ref, origin_oid]).returncode == 0)
         or cur_ref == origin_oid, _gov.EXIT_BAD_INPUT, "TARGET_REF_INIT_FAILED")
    now_utc = float(payload["now_utc"]) if (_test_clock_ok() and payload.get("now_utc") is not None) else time.time()
    deadline = _parse_until(args.until, now_utc) if args.until else None
    enrolled = list(payload.get("enrolled_pools") or [])
    _req(args.max_spend_pct is None or ((_finite(args.max_spend_pct) or 0.0) > 0.0),
         _gov.EXIT_BAD_INPUT, "INVALID_MAX_SPEND_PCT")
    _req(args.stop_at_remaining_pct is None or (0.0 <= (_finite(args.stop_at_remaining_pct) or -1.0) <= 100.0),
         _gov.EXIT_BAD_INPUT, "INVALID_FLOOR_PCT")
    need_pools = bool(args.stop_on_reset or args.stop_at_remaining_pct is not None
                      or args.max_spend_pct is not None or args.max_tokens is not None)
    _req(not need_pools or bool(enrolled), _gov.EXIT_BAD_INPUT, "ENROLLED_POOLS_REQUIRED")
    if args.max_tokens is not None:
        metered = bool(enrolled) and all(bool(p.get("token_metered")) for p in enrolled if isinstance(p, dict))
        _req(args.max_tokens > 0 and (metered or args.allow_estimated_tokens),
             _gov.EXIT_BAD_INPUT, "UNMETERED_OR_INVALID_TOKEN_CAP")
    windows, warns = _build_windows(enrolled, args.stop_at_remaining_pct, now_utc)
    _req(not need_pools or bool(windows), _gov.EXIT_BAD_INPUT, "ENROLLED_POOLS_REQUIRED")
    if args.max_tokens is not None and args.allow_estimated_tokens:
        warns.append("ESTIMATED_TOKEN_CAP_ADVISORY")
    stop_pol = {
        "stop_on_reset": bool(args.stop_on_reset), "stop_on_jump_immediate": bool(args.stop_on_jump_immediate),
        "stop_at_remaining_pct": args.stop_at_remaining_pct, "max_spend_pct": args.max_spend_pct,
        "max_tokens": args.max_tokens, "allow_estimated_tokens": bool(args.allow_estimated_tokens),
        "max_telemetry_age_s": float((payload.get("stop_policy") or {}).get("max_telemetry_age_s", DEFAULT_MAX_AGE_S)),
    }
    clock_cp = {
        "init_utc": now_utc, "deadline_utc": deadline, "remaining_s": (deadline - now_utc) if deadline else None,
        "last_wall_utc": now_utc, "last_mono_s": time.monotonic(), "last_mono_epoch": _MONO_EP,
        "clock_hold_since": None, "telemetry_hold_since": None, "windows": windows,
        "observed_tokens": 0.0, "reserved_tokens": 0.0, "stop_code": None, "stop_mode": None,
        "stop_reasons": [], "stop_at": None,
    }
    marker = {"v": 1, "seq": 0, "head": "0" * 24, "stop_code": None, "stop_mode": None,
              "stop_at": None, "outbox": None}
    init_res = _gov.gov_init(str(rd), {"goal": payload.get("goal", "")}, lang=args.lang, repo_cwd=repo_cwd,
                             now_ts=int(now_utc), sprint_marker=marker)
    try:
        fence = init_res["fence"]
        init_delta = {
            "origin_oid": origin_oid, "expected_oid": origin_oid, "target_ref": target_ref, "policy": stop_pol,
            "clock": clock_cp, "goal_key": str(payload.get("goal_key") or _sha(str(payload.get("goal") or ""), 12)),
            "verify_cmds": list(payload.get("verify_cmds") or []), "enrolled_pools": enrolled, "warnings": warns,
            "test_timeout_s": int(payload.get("test_timeout_s") or DEFAULT_TEST_TIMEOUT_S),
            "max_diff_lines": payload.get("max_diff_lines"),
            "forbidden_prefixes": list(payload.get("forbidden_prefixes") or []),
            "max_empty_rounds": max(1, int(payload.get("max_empty_rounds") or DEFAULT_EMPTY_ROUNDS)),
        }
        with _io.file_lock(str(rd / "lock")):
            c = _commit_journal(rd, _gov._load_state(rd), "INIT", init_delta, now=int(now_utc),
                                op_id="init", fence=fence)
            accepted, rejected = _admit_candidates(c["snap"], payload.get("candidates") or [], enrolled)
            for i in range(0, len(accepted), 10):
                c = _commit_journal(rd, c["state"], "CANDIDATES", {"items": accepted[i:i + 10]},
                                    now=int(now_utc), op_id=f"init-c-{i}", fence=fence)
    except BaseException:
        shutil.rmtree(rd, ignore_errors=True)
        raise
    return (0, {"schema": SPRINT_SCHEMA, "run_id": init_res["run_id"], "epoch": init_res["epoch"],
                "rev": c["state"]["rev"], "status": c["state"]["status"], "fence": fence, "origin_oid": origin_oid,
                "target_ref": target_ref, "admitted": len(accepted), "rejected": rejected, "warnings": warns})


def _fail_cand(rd: pathlib.Path, state: Dict[str, Any], snap: Dict[str, Any], did: str, info: Dict[str, Any],
               why: str, wall_utc: float, fence: str, repo_cwd: str, clear_pend: bool = False) -> Dict[str, Any]:
    _del_prep_ref(repo_cwd, did)
    att_n = int(snap["sig_attempts"].get(info["sig"], 1))
    cd = None if att_n >= SIG_ATTEMPT_CAP else (wall_utc + COOLDOWNS_S[min(att_n - 1, 1)])
    rep = {"schema": _gov.REPORT_SCHEMA, "dispatch_id": did, "outcome": "failed",
           "summary": f"verify_rejected:{why}"[:200]}
    return _commit_journal(
        rd, state, "FAIL", {"dispatch_id": did, "sig": info["sig"], "reason": why,
                            "cooldown_until": cd, "exhaust": att_n >= SIG_ATTEMPT_CAP, "clear_pending": clear_pend},
        now=int(wall_utc), op_id=f"fail-{did}",
        gov_events=[{"type": "report", "dispatch_id": did, "report": rep}],
        fence=fence, compact_terminal=True, repo_cwd=repo_cwd)


def _stage_prep(rd: pathlib.Path, snap: Dict[str, Any], staged: Sequence[Dict[str, Any]],
                actions: List[Dict[str, Any]]) -> List[Tuple[str, Dict[str, Any], str]]:
    jobs: List[Tuple[str, Dict[str, Any], str]] = []
    for item in staged:
        did = str(item.get("dispatch_id") or "") if isinstance(item, dict) else ""
        info = snap["active_map"].get(did)
        if not info:
            continue
        try:
            cand = _gov._read_report_safe(pathlib.Path(item.get("candidate_path")
                                                       or rd / "attempts" / did / "candidate.json"))
            _req(cand.get("schema") == CANDIDATE_SCHEMA and cand.get("dispatch_id") == did,
                 _gov.EXIT_BAD_INPUT, "INVALID_CANDIDATE_SCHEMA")
            meta = {k: v for k, v in cand.items() if k != "worktree"}
            _req(_io.cjk_boundary_redact(_canon(meta)) == _canon(meta),
                 _gov.EXIT_BAD_INPUT, "CANDIDATE_LEAK_DETECTED")
            wt = str(item.get("worktree") or cand.get("worktree") or "")
            _req(wt and not any(ch in wt for ch in ("\x00", "\r", "\n")),
                 _gov.EXIT_BAD_INPUT, "INVALID_WORKTREE_PATH")
            jobs.append((did, info, wt))
        except _gov.GovError as exc:
            actions.append({"type": "candidate_rejected", "dispatch_id": did, "reason": exc.msg})
    return jobs


def _try_dispatch(
    rd: pathlib.Path, state: Dict[str, Any], snap: Dict[str, Any], cap_info: Dict[str, Any],
    wall_utc: float, fence: str, actions: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any], Optional[Dict[str, Any]], int, Dict[str, Any], bool]:
    target = int(cap_info.get("target", state.get("target", _gov.FANOUT_CAP)))
    slots = cap_info.get("slots") if isinstance(cap_info.get("slots"), dict) else state.get("slots", {})
    live_n, pol, clk = len(_gov._live_attempts(state)), (snap.get("policy") or {}), (snap.get("clock") or {})
    if state["status"] not in _gov.DISPATCH_STATES or _gov._must_reconcile(state):
        return (state, snap, None, target, slots, False)
    live_tids = {i.get("task_id") for i in snap["active_map"].values()}
    queued_runnable = False
    for sig in list(snap.get("queue") or []):
        cand = snap["candidates"].get(sig)
        if not cand:
            continue
        unmet = [d for d in (cand.get("deps") or []) if d not in snap["done_tasks"]]
        if unmet:
            if any(d in live_tids for d in unmet):
                queued_runnable = True
            else:
                actions.append({"type": "dead_dep_skipped", "sig": sig, "deps": unmet})
            continue
        if snap["cooldowns"].get(sig) is not None and wall_utc < float(snap["cooldowns"][sig]):
            queued_runnable = True
            continue
        queued_runnable = True
        allowed = min(target, int(slots.get(cand["kind"], 0)), int((cand.get("grant") or {}).get("slots", 5)),
                      _gov.WAVE0_CAP if state["status"] == "INIT" else _gov.FANOUT_CAP,
                      int(snap.get("adaptive_limit", _gov.FANOUT_CAP)))
        wk, wins = str(cand.get("wk") or ""), (clk.get("windows") or {})
        over_p = pol.get("max_spend_pct") is not None and wk in wins and (
            float(wins[wk].get("observed_spend_pp") or 0.0) + float(wins[wk].get("reserved_pp") or 0.0)
            + float(cand.get("est_spend_pp") or 0.0) >= float(pol["max_spend_pct"]))
        over_t = pol.get("max_tokens") is not None and (
            float(clk.get("observed_tokens") or 0.0) + float(clk.get("reserved_tokens") or 0.0)
            + float(cand.get("est_tokens") or 0.0) >= float(pol["max_tokens"]))
        if (0 if (over_p or over_t) else allowed) <= live_n:
            actions.append({"type": "slot_hold", "allowed": 0 if (over_p or over_t) else allowed, "live": live_n})
            break
        tid = f"s{int(snap['next_task_seq']):04d}"
        did = _gov._make_dispatch_id(state["run_id"], tid, 1)
        evs = [{"type": "set", "field": "slots", "value": slots},
               {"type": "task", "id": tid, "class": cand["kind"], "pool": cand["pool"], "claim": cand["claim"],
                "writes": cand["writes"], "deps": [], "soft_s": cand["soft_s"], "hard_s": cand["hard_s"],
                "grant": cand["grant"]}, {"type": "dispatch", "task": tid}]
        try:
            c = _commit_journal(rd, state, "DISPATCH", {
                "dispatch_id": did, "sig": sig, "task_id": tid, "base_oid": snap["expected_oid"],
                "writes": cand["writes"], "pool": cand["pool"], "wk": wk, "res_pp": cand.get("est_spend_pp", 0.0),
                "res_tok": cand.get("est_tokens", 0.0), "next_task_seq": int(snap["next_task_seq"]) + 1,
            }, now=int(wall_utc), op_id=f"disp-{tid}", gov_events=evs, fence=fence)
            state, snap = c["state"], c["snap"]
            if c["apply"]["results"][-1].get("spawn"):
                sp = {"dispatch_id": did, "task_id": tid, "sig": sig, "base_oid": snap["expected_oid"],
                      "writes": cand["writes"]}
                actions.append({"type": "dispatch", "dispatch_id": did, "spawn": True})
                return (state, snap, sp, target, slots, True)
        except _gov.GovError as exc:
            actions.append({"type": "dispatch_skipped", "sig": sig, "reason": exc.msg})
    return (state, snap, None, target, slots, queued_runnable)


def _refill_scan_action(repo_cwd: str, expected_oid: str) -> Dict[str, Any]:
    sc_rep = _pa.scan_repo_parallel(repo_cwd, max_commits=20)
    dt_pr = _git(repo_cwd, ["diff-tree", "--no-commit-id", "--name-only", "-r", expected_oid])
    return {
        "type": "refill_scan", "expected_oid": expected_oid,
        "changed_at_head": [ln.strip() for ln in dt_pr.stdout.splitlines() if ln.strip()][:10],
        "hotspots": [h.get("path") for h in (sc_rep.get("hotspots") or [])[:3] if h.get("path")],
        "disjoint_lanes": [ln.get("lane") for ln in (sc_rep.get("lanes") or [])
                           if ln.get("status") == "disjoint"][:5],
    }


def _sprint_tick(args: argparse.Namespace) -> Tuple[int, Dict[str, Any]]:
    _req(_io.fcntl is not None or _io.msvcrt is not None, _gov.EXIT_BAD_INPUT, "NO_KERNEL_LOCK_BACKEND")
    rd, payload = pathlib.Path(args.run_dir).resolve(), _read_stdin_obj()
    allow_tc = _test_clock_ok()
    w_in, m_in = payload.get("wall_utc"), payload.get("mono_s")
    clock = {"wall_utc": float(w_in) if (allow_tc and w_in is not None) else time.time(),
             "mono_s": float(m_in) if (allow_tc and m_in is not None) else time.monotonic(),
             "mono_epoch": _MONO_EP}
    now_i, repo_cwd = int(clock["wall_utc"]), (str(pathlib.Path(args.repo_cwd).resolve()) if args.repo_cwd else "")
    pub_lock = str(_git_common_dir(repo_cwd) / "swarm-it-pub.lock") if repo_cwd else str(rd / "pub_noop.lock")
    actions: List[Dict[str, Any]] = []
    obs = payload.get("observations") if isinstance(payload.get("observations"), dict) else {}

    with _io.file_lock(pub_lock), _io.file_lock(str(rd / "lock")):
        state = _gov._load_state(rd)
        _gov._check_fence(state, args.fence)
        _req(int(state["rev"]) == int(args.expect_rev), _gov.EXIT_FENCE,
             f"REV_CAS_MISMATCH:{state['rev']}!={args.expect_rev}")
        state, snap = _reconcile_outbox(rd, state)
        if state["sprint"].get("stop_code"):
            evs = _shutdown_events(state, bool(repo_cwd))
            if evs:
                _gov._apply_locked(rd, state, args.fence, evs, repo_cwd=repo_cwd or None,
                                   now=now_i, allow_sprint=True)
                state = _gov._load_state(rd)
            return (0, {"action": "stopped", "stop_code": state["sprint"]["stop_code"], "rev": state["rev"],
                        "status": state["status"], "spawn": False, "actions": []})
        pend, hold_drift = snap.get("pending_pub"), False
        if isinstance(pend, dict) and repo_cwd:
            cur_ref = _resolve_ref(repo_cwd, snap["target_ref"])
            if cur_ref == pend["cand_oid"]:
                _del_prep_ref(repo_cwd, str(pend.get("prep_tag") or pend["dispatch_id"]))
                state, snap = _finalize_pub(rd, repo_cwd, state, pend, args.fence, now_i)
                actions.append({"type": "recovered_publish", "cand_oid": pend["cand_oid"]})
            elif cur_ref != pend["base_oid"]:
                hold_drift = True
                actions.append({"type": "HOLD_REPO_DRIFT", "ref": cur_ref or "missing"})
        st_dec = evaluate_stop(snap["policy"], snap["clock"], obs, clock)
        if st_dec["action"] == "stop":
            c = _stop_commit(rd, state, st_dec["stop_code"], st_dec["stop_mode"],
                             st_dec["stop_reasons"], clock["wall_utc"], args.fence, repo_cwd=repo_cwd or None)
            return (0, {"action": "stop", "stop_code": st_dec["stop_code"], "stop_mode": st_dec["stop_mode"],
                        "stop_reasons": st_dec["stop_reasons"], "rev": c["state"]["rev"],
                        "status": c["state"]["status"], "spawn": False, "actions": actions})
        c = _commit_journal(rd, state, "CHECKPOINT", {"clock": st_dec["checkpoint"]}, now=now_i,
                            op_id=f"chk-{state['rev']}", fence=args.fence)
        state, snap, held = c["state"], c["snap"], (st_dec["action"] == "hold" or hold_drift)
        jobs = (_stage_prep(rd, snap, payload["staged"], actions)
                if (not held and repo_cwd and isinstance(payload.get("staged"), list)) else [])
        chk_rev, base_snap = int(state["rev"]), snap

    # Verify slow candidates outside locks so sprint-stop stays immediate.
    verified = [(d, i, *_replay_and_verify(repo_cwd, w, i["base_oid"], base_snap["expected_oid"],
                                             i, base_snap, d, f"{d}-{chk_rev}")) for d, i, w in jobs]
    if verified:
        if allow_tc and payload.get("post_verify_wall_utc") is not None:
            clock["wall_utc"] = float(payload["post_verify_wall_utc"])
        elif not (allow_tc and payload.get("wall_utc") is not None):
            clock.update(wall_utc=time.time(), mono_s=time.monotonic())
        now_i = int(clock["wall_utc"])

    with _io.file_lock(pub_lock), _io.file_lock(str(rd / "lock")):
        try:
            state = _gov._load_state(rd)
            _gov._check_fence(state, args.fence)
            state, snap = _reconcile_outbox(rd, state)
            _req(not state["sprint"].get("stop_code"), _gov.EXIT_OK, "STOPPED")
            _req(int(state["rev"]) == chk_rev, _gov.EXIT_FENCE, f"REV_CAS_MISMATCH:{state['rev']}!={chk_rev}")
        except BaseException as exc:
            for d_p, _, _, _, _ in verified:
                _del_prep_ref(repo_cwd, f"{d_p}-{chk_rev}")
            if isinstance(exc, _gov.GovError) and exc.code == _gov.EXIT_OK:
                return (0, {"action": "stopped", "stop_code": state["sprint"]["stop_code"], "rev": state["rev"],
                            "status": state["status"], "spawn": False, "actions": actions})
            raise
        published = False
        for did, info, vr, rec, why in verified:
            ptag = f"{did}-{chk_rev}"
            if published or held or (vr == "ok" and rec["base_oid"] != snap["expected_oid"]):
                _del_prep_ref(repo_cwd, ptag)
                actions.append({"type": "deferred_replay", "dispatch_id": did})
                continue
            if vr != "ok":
                c = _fail_cand(rd, state, snap, did, info, why, clock["wall_utc"], args.fence, repo_cwd)
                _del_prep_ref(repo_cwd, ptag)
                state, snap = c["state"], c["snap"]
                actions.append({"type": "verify_rejected", "dispatch_id": did, "reason": why})
                continue
            re_dec = evaluate_stop(snap["policy"], snap["clock"], obs, clock)
            if re_dec["action"] != "continue":
                _del_prep_ref(repo_cwd, ptag)
                held = True
                actions.append({"type": "publish_held", "reason": re_dec["stop_code"] or re_dec["hold_reasons"]})
                continue
            if _resolve_ref(repo_cwd, snap["target_ref"]) != snap["expected_oid"]:
                _del_prep_ref(repo_cwd, ptag)
                held = True
                actions.append({"type": "HOLD_REPO_DRIFT"})
                continue
            pend = {"dispatch_id": did, "prep_tag": ptag, "task_id": info["task_id"], "sig": info["sig"],
                    "base_oid": snap["expected_oid"], "cand_oid": rec["cand_oid"],
                    "receipt": rec, "op_id": f"prep-{did}"}
            c = _commit_journal(rd, state, "PREPARED", pend, now=now_i, op_id=pend["op_id"], fence=args.fence)
            state, snap = c["state"], c["snap"]
            upd = _git(repo_cwd, ["update-ref", snap["target_ref"], rec["cand_oid"], snap["expected_oid"]])
            if upd.returncode != 0 or _resolve_ref(repo_cwd, snap["target_ref"]) != rec["cand_oid"]:
                _del_prep_ref(repo_cwd, ptag)
                held = True
                actions.append({"type": "HOLD_REPO_DRIFT", "reason": "update_ref_cas_failed"})
                continue
            _del_prep_ref(repo_cwd, ptag)
            state, snap = _finalize_pub(rd, repo_cwd, state, pend, args.fence, now_i)
            published = True
            actions.append({"type": "published", "dispatch_id": did, "cand_oid": rec["cand_oid"]})
        scan_ok, incoming = bool(payload.get("scan_ok", True)), list(payload.get("candidates") or [])
        if published and repo_cwd and not held:
            try:
                actions.append(_refill_scan_action(repo_cwd, snap["expected_oid"]))
            except (OSError, ValueError, subprocess.TimeoutExpired):
                scan_ok = False
        accepted, rejected = _admit_candidates(snap, incoming, snap.get("enrolled_pools") or [])
        for i in range(0, len(accepted), 10):
            c = _commit_journal(rd, state, "CANDIDATES", {"items": accepted[i:i + 10]}, now=now_i,
                                op_id=f"cand-{state['rev']}-{i}", fence=args.fence)
            state, snap = c["state"], c["snap"]
        spawn_plan, target_cap, slots, q_run = (
            None, int(state.get("target", _gov.FANOUT_CAP)), state.get("slots", {}), bool(snap["queue"]))
        if not held:
            cap_i = payload.get("capacity") if isinstance(payload.get("capacity"), dict) else {}
            state, snap, spawn_plan, target_cap, slots, q_run = _try_dispatch(
                rd, state, snap, cap_i, clock["wall_utc"], args.fence, actions)
        no_pend = not snap["active_map"] and not spawn_plan and not accepted and not q_run
        slot_ok = target_cap > 0 and max([int(v) for v in (slots or {}).values()] or [0]) > 0
        last_r = _finite(snap.get("last_refill_at"))
        if (not held and scan_ok and slot_ok and no_pend and payload.get("refill_attempted", False)
                and (last_r is None or (clock["wall_utc"] - last_r) >= REFILL_MIN_INTERVAL_S)):
            empty_n = int(snap.get("empty_rounds", 0)) + 1
            c = _commit_journal(rd, state, "REFILL", {"empty_rounds": empty_n, "at": clock["wall_utc"]},
                                now=now_i, op_id=f"ref-{state['rev']}", fence=args.fence)
            state, snap = c["state"], c["snap"]
            if empty_n >= int(snap.get("max_empty_rounds", DEFAULT_EMPTY_ROUNDS)):
                c = _stop_commit(rd, state, "STOP_NO_VALUE_TASKS", "DRAINING",
                                 ["STOP_NO_VALUE_TASKS"], clock["wall_utc"], args.fence, repo_cwd=repo_cwd or None)
                return (0, {"action": "stop", "stop_code": "STOP_NO_VALUE_TASKS", "stop_mode": "DRAINING",
                            "rev": c["state"]["rev"], "status": c["state"]["status"], "spawn": False,
                            "actions": actions})
        return (0, {"action": "hold" if held else "ok", "rev": state["rev"], "status": state["status"],
                    "expected_oid": snap["expected_oid"], "spawn": bool(spawn_plan), "dispatch": spawn_plan,
                    "admitted": len(accepted), "rejected": rejected, "empty_rounds": snap["empty_rounds"],
                    "next_wake_s": st_dec["next_wake_s"], "actions": actions})


def _sprint_status(args: argparse.Namespace) -> Tuple[int, Dict[str, Any]]:
    rd = pathlib.Path(args.run_dir).resolve()
    rc, g_sum = _gov.gov_status(str(rd), fence=args.fence, wait_sec=args.wait, repo_cwd=args.repo_cwd)
    sp, snap = (_gov._load_state(rd).get("sprint") or {}), _compact_snapshot(_read_ledger(rd))
    wake = list(g_sum.get("wake") or []) + [
        f"candidate:{d}" for d in snap["active_map"] if (rd / "attempts" / d / "candidate.json").is_file()
    ] + ([f"stop:{sp['stop_code']}"] if sp.get("stop_code") else [])
    return (_gov.EXIT_WAKE if wake else rc, {
        **g_sum, "schema": SPRINT_SCHEMA, "stop_code": sp.get("stop_code"),
        "expected_oid": snap["expected_oid"], "origin_oid": snap["origin_oid"],
        "done_count": len(snap["done_tasks"]), "queue_len": len(snap["queue"]),
        "empty_rounds": snap["empty_rounds"], "wake": sorted(set(wake))})


def _sprint_stop(args: argparse.Namespace) -> Tuple[int, Dict[str, Any]]:
    _req(_io.fcntl is not None or _io.msvcrt is not None, _gov.EXIT_BAD_INPUT, "NO_KERNEL_LOCK_BACKEND")
    rd, now_f = pathlib.Path(args.run_dir).resolve(), float(time.time())
    with _io.file_lock(str(rd / "lock")):
        state = _gov._load_state(rd)
        _gov._check_fence(state, args.fence)
        _req(args.expect_rev is None or int(state["rev"]) == int(args.expect_rev),
             _gov.EXIT_FENCE, f"REV_CAS_MISMATCH:{state['rev']}!={args.expect_rev}")
        state, _ = _reconcile_outbox(rd, state)
        if state["sprint"].get("stop_code"):
            return (0, {"action": "stop", "already_stopped": True, "stop_code": state["sprint"]["stop_code"],
                        "rev": state["rev"], "status": state["status"]})
        c = _stop_commit(rd, state, "STOP_USER_REQUESTED", "IMMEDIATE_STOP", ["STOP_USER_REQUESTED"], now_f,
                         args.fence, {"reason": _io.cjk_boundary_redact(str(args.reason or ""))[:120]},
                         repo_cwd=str(pathlib.Path(args.repo_cwd).resolve()) if args.repo_cwd else None)
        return (0, {"action": "stop", "stop_code": "STOP_USER_REQUESTED", "stop_mode": "IMMEDIATE_STOP",
                    "rev": c["state"]["rev"], "status": c["state"]["status"]})


def dispatch(args: argparse.Namespace, _si: Any) -> int:
    try:
        rc, res = {
            "sprint-init": lambda: _sprint_init(args), "sprint-tick": lambda: _sprint_tick(args),
            "sprint-status": lambda: _sprint_status(args), "sprint-stop": lambda: _sprint_stop(args),
        }[args.action]()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return rc
    except TimeoutError as exc:
        print(json.dumps({"error": f"LOCK_TIMEOUT:{exc}", "code": _gov.EXIT_FENCE}), file=sys.stderr)
        return _gov.EXIT_FENCE
