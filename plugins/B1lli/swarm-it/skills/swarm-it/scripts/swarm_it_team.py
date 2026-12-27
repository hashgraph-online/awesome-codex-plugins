#!/usr/bin/env python3
"""swarm_it_team.py: Optional Git-based team federation companion for swarm-it.

Pure Python 3.9+ stdlib + git CLI. Zero daemons, zero central servers, zero
credential sharing. Integrates with `swarm_it.py census` via SWARM_IT_REMOTE_CLI
(`[script, "quota", "status"]` reading SWARM_IT_TEAM_REPO).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import secrets
import subprocess
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

sys.dont_write_bytecode = True

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from swarm_it_lib.team_store import (  # noqa: E402, F401
    BLOCK_TOTAL_SEC, BLOCK_WINDOW_SEC, DEFAULT_AUTO_FETCH_TIMEOUT_SEC, DEFAULT_AUTO_SYNC_SEC,
    DEFAULT_FETCH_TIMEOUT_SEC, DEFAULT_LEASE_SEC, DEFAULT_MAX_CONCURRENT, DEFAULT_MAX_TASKS,
    DEFAULT_REF, DEFAULT_TASK_BUDGET_PCT, DEFAULT_VERIFY_TIMEOUT_SEC, HEARTBEAT_REF,
    MAX_ALIGN_PACK_BYTES,
    MAX_LEASE_SEC, PROTO_VERSION, QA_MAX_QUESTIONS, RESERVE_FLOOR_BP, RESERVE_FLOOR_PCT,
    TEAM_SCHEMA, TeamError, _ALIGN_FIELDS, _CONTRACT_KEYS, _CTRL_RE, _HEX_RE,
    _LOCAL_QUOTA_SOURCES, _MODEL_TIERS, _SAFE_ARG_RE, _SHA256_RE, _SIZE_BUDGET_PCT,
    _TASK_KEYS, _TIERS, _TOKEN_RE, _any_scope_collision, _build_commit, _canonical_scope_str,
    _check_branch_name, _check_branch_prefix, _check_clean_str, _check_dag_acyclic, _check_id,
    _check_keys, _check_oid_or_ref, _claim_blocks_others, _compute_quota_bp, _encode_json,
    _fetch_tip_locked, _fmt_iso, _git, _has_origin, _has_sensitive_segment, _io, _is_int,
    _is_num, _is_str_list, _is_sync_cache_stale, _load_policy, _load_state, _local_dir,
    _local_tip, _member_outstanding_bp, _member_task_counts, _now_ts, _ops, _parse_scope,
    _parse_ts, _policy_path, _promote_pending_receipt, _public_provider_label, _push_cas,
    _read_json_opt, _read_receipt, _redact_json_strings, _require, _require_v2_peers,
    _resolve_ctx, _resolve_git_dir, _resolve_repo_arg, _sanitize_text, _save_policy,
    _scopes_collide, _sync_age_sec, _sync_meta_path, _task_repo_and_scopes, _to_bp,
    _transact, _unlink_quiet, _validate_acceptance, _validate_telemetry, _withdrawn_flag,
    _write_receipt, diff_risk_reasons, load_verify_profiles, make_cap_record,
    read_brief_object, read_heartbeats, resolve_base_oid_for_submit, review_receipt_path,
    run_verify_profile, task_has_v2_fields, verify_base_oid_trusted, verify_commit_in_repo,
)


def _shell_arg(val: str) -> str:
    return val if _SAFE_ARG_RE.match(val) else "'" + val.replace("'", "'\\''") + "'"


def _render_join_command(remote: Optional[str]) -> str:
    return (
        f"PYTHONDONTWRITEBYTECODE=1 python3 -B <skill_dir>/scripts/swarm_it_team.py join "
        f"--remote {_shell_arg(remote) if remote else '<git-url>'} "
        "--member <member-id> --opt-in --auto-quota "
        "--reserve-pct 20 --max-contribution-pct 40 --allowed-repo <repo-id>"
    )


def _team_policy_params(state: Dict[str, Any]) -> Tuple[int, int, int, int]:
    team = state.get("team") or {}
    if team:
        _require(not team.get("authorized_paid"), "PAID_FORBIDDEN", "team.json enables authorized_paid", 3)
        _require(team.get("reset_policy") == "NO_RESET_FOREVER", "BAD_TEAM_POLICY",
                 "team.json reset_policy must be NO_RESET_FOREVER", 3)
    floor_bp = max(RESERVE_FLOOR_BP, _to_bp(team.get("reserve_floor_pct", RESERVE_FLOOR_PCT), "floor", mode="ceil"))
    return (
        floor_bp,
        max(60, min(MAX_LEASE_SEC, int(team.get("default_lease_sec", DEFAULT_LEASE_SEC)))),
        max(0, min(3600, int(team.get("clock_skew_sec", 300)))),
        max(60, int(team.get("heartbeat_ttl_sec", 21600))),
    )


def _probe_local_quota(
    pool_id: Optional[str], *, reserve_pct: float, now_iso: Optional[str] = None
) -> Tuple[float, Optional[str], str, str, str]:
    script = pathlib.Path(__file__).resolve().parent / "swarm_it.py"
    _require(script.is_file(), "AUTO_QUOTA_UNAVAILABLE", "swarm_it.py missing; pass --remaining-pct <N>")
    cmd = [sys.executable, "-B", str(script), "census", "--skip-remote",
           "--reserve-pct", str(max(RESERVE_FLOOR_PCT, reserve_pct)), "--format", "json"]
    if now_iso:
        cmd.extend(["--now", now_iso])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10.0,
                              env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"), check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise TeamError("AUTO_QUOTA_UNAVAILABLE", f"local census failed ({type(exc).__name__})", 2) from exc
    _require(proc.returncode == 0, "AUTO_QUOTA_UNAVAILABLE",
             f"local census exit {proc.returncode}; pass --remaining-pct <N>")
    payload = _io.loads_json_strict(proc.stdout)
    pools = [
        p for p in (payload.get("pools") if isinstance(payload, dict) else None) or []
        if isinstance(p, dict) and str(p.get("source") or "") in _LOCAL_QUOTA_SOURCES
    ]
    if pool_id:
        pools = [p for p in pools if p.get("id") == pool_id]
        _require(pools, "AUTO_QUOTA_UNAVAILABLE", f"local pool '{pool_id}' not found; pass --remaining-pct <N>")
    elig = [
        p for p in pools if bool(p.get("eligible")) and _is_num(p.get("remaining_pct"))
        and "stale" not in (p.get("reasons") or []) and not bool(p.get("is_metered_paid"))
    ]
    hint = ",".join(str(r) for p in pools for r in (p.get("reasons") or []) if r) or "none_detected"
    _require(elig, "AUTO_QUOTA_UNAVAILABLE", f"no eligible local quota ({hint}); pass --remaining-pct <N>")
    best = max(elig, key=lambda p: (float(p.get("usable_pct") or 0.0), float(p["remaining_pct"])))
    raw_prov = str(best.get("provider") or "codex")
    auto_prov = _check_id(raw_prov[6:] if raw_prov.startswith("local-") else raw_prov, "provider")
    tier = str(best.get("model_tier") or "flagship")
    rst = str(best["reset_at"]) if isinstance(best.get("reset_at"), str) else None
    return (float(best["remaining_pct"]), rst, auto_prov, tier if tier in _MODEL_TIERS else "flagship", str(best["id"]))


def _verdict_matches(
    ver: Optional[Dict[str, Any]], claim_or_res: Optional[Dict[str, Any]],
    *, commit_oid: Optional[str] = None, require_pass: bool = False,
) -> bool:
    return bool(
        ver and claim_or_res and (not require_pass or ver.get("verdict") == "PASS")
        and (commit_oid is None or ver.get("commit_oid") == commit_oid)
        and ver.get("claim_id") == claim_or_res.get("claim_id")
        and int(ver.get("epoch", -1)) == int(claim_or_res.get("epoch", -2))
    )


def _is_dep_satisfied(dep_id: str, state: Dict[str, Any]) -> bool:
    res, ver = state["results"].get(dep_id), state["verdicts"].get(dep_id)
    return bool(
        res and ver and res.get("status") == "completed" and ver.get("contract_ok")
        and ver.get("verifier") != res.get("member_id")
        and _verdict_matches(ver, res, commit_oid=str(res.get("commit_oid") or ""), require_pass=True)
    )


def _member_allowed_for_task(member: Dict[str, Any], task: Dict[str, Any]) -> Tuple[bool, str]:
    repo_id, scopes = _task_repo_and_scopes(task)
    missing = sorted(({repo_id} | {s[0] for s in scopes}) - set(member.get("allowed_repos") or []))
    if missing:
        return (False, f"repo_not_allowed:{missing[0]}")
    bp = str(task.get("branch_prefix") or "")
    ok_p = any(bp == p or bp.startswith(p) for p in (member.get("allowed_branch_prefixes") or []) if p.endswith("/"))
    return (True, "ok") if ok_p else (False, f"branch_prefix_not_allowed:{bp}")


def _build_quota_status(
    team_repo: Optional[str], *, sync: bool = False, auto_sync: bool = False, now_iso: Optional[str] = None,
    preloaded_state: Optional[Dict[str, Any]] = None, cache_stale_override: Optional[bool] = None,
) -> Dict[str, Any]:
    gp = {"stop_dispatch_below_pct": RESERVE_FLOOR_PCT, "dispatch_paused": False}
    rp = _resolve_repo_arg(team_repo).expanduser()
    if not rp.exists():
        return {"global_policy": gp, "machines": []}
    try:
        git_dir = _resolve_git_dir(rp)
    except TeamError:
        return {"global_policy": gp, "machines": []}
    now, local_pol = _now_ts(now_iso), _read_json_opt(_policy_path(git_dir)) or {}
    ref = str(local_pol.get("ref") or DEFAULT_REF)
    local_wd, local_mid = _withdrawn_flag(git_dir).is_file(), str(local_pol.get("member_id") or "")
    cache_stale = bool(cache_stale_override) if cache_stale_override is not None else False
    if preloaded_state is not None:
        state = preloaded_state
    else:
        has_orig = _has_origin(git_dir)
        age = _sync_age_sec(git_dir, ref, polled=True) if (auto_sync and has_orig and not sync) else None
        if has_orig and (sync or (auto_sync and (age is None or age > DEFAULT_AUTO_SYNC_SEC))):
            ft = DEFAULT_FETCH_TIMEOUT_SEC if sync else DEFAULT_AUTO_FETCH_TIMEOUT_SEC
            try:
                tip = _fetch_tip_locked(git_dir, ref, timeout_sec=ft,
                                        lock_timeout_sec=(10.0 if sync else ft), polled=True)
            except (TeamError, TimeoutError, OSError):
                tip, cache_stale = _local_tip(git_dir, ref), True
        else:
            tip = _local_tip(git_dir, ref)
            cache_stale = _is_sync_cache_stale(git_dir, ref, tip) if now_iso is None else cache_stale
        state = _load_state(git_dir, tip)
    try:
        floor_bp, _, skew_sec, ttl_sec = _team_policy_params(state)
    except TeamError:
        return {"global_policy": {**gp, "dispatch_paused": True}, "machines": []}
    machines: List[Dict[str, Any]] = []
    for mid in sorted(state["members"]):
        m = state["members"][mid]
        opt_in = bool(m.get("opt_in")) and m.get("status") == "active" and not (local_wd and mid == local_mid)
        upd_ts = _parse_ts(m.get("updated_at"))
        is_stale = upd_ts is None or (now - upd_ts) > ttl_sec or cache_stale
        active_cnt, total_cnt = _member_task_counts(state["claims"], mid, now, skew_sec)
        out_bp = _member_outstanding_bp(state["claims"], mid, now, skew_sec)
        cap_blk = total_cnt >= int(m["max_tasks"]) or active_cnt >= int(m["max_concurrent"])
        m_reason = ("withdrawn" if not opt_in else ("stale_cache" if cache_stale else (
            "stale_member" if is_stale else ("task_cap_reached" if cap_blk else None))))
        quotas_out, best_usable, best_reset = [], 0.0, None
        for q in m.get("quotas") or []:
            try:
                _, _, _, usable_bp, q_reasons = _compute_quota_bp(q, outstanding_bp=out_bp, floor_bp=floor_bp)
            except TeamError:
                q_reasons, usable_bp = ["invalid_quota"], 0
            if bool(m.get("authorized_paid")):
                q_reasons.append("paid_not_allowed")
            raw_rst, exp_ts = q.get("reset_at"), _parse_ts(q.get("expires_at"))
            if raw_rst is not None and ((_parse_ts(raw_rst) or 0.0) <= now):
                q_reasons.append("reset_passed_stale")
            if exp_ts is None or exp_ts <= now:
                q_reasons.append("offer_expired")
            usable_pct, blocked = round(usable_bp / 100.0, 2), bool(m_reason) or bool(q_reasons)
            m_tier = str(q.get("model_tier") or "standard")
            quotas_out.append({
                "provider": _public_provider_label(str(q.get("provider") or "codex"), m_tier),
                "model_tier": m_tier,
                "status": "exhausted" if usable_pct <= 0.0 else ("blocked" if blocked else "eligible"),
                "blocked": blocked,
                "remaining_pct": round(RESERVE_FLOOR_PCT + usable_pct, 2) if (not blocked and usable_pct > 0) else 0.0,
                "reset_at": raw_rst, "updated_at": q.get("measured_at") or m.get("updated_at"),
            })
            if not blocked and usable_pct > best_usable:
                best_usable, best_reset = usable_pct, raw_rst
        gate_blk = bool(m_reason) or best_usable <= 0.0
        machines.append({
            "id": mid, "online": opt_in and not is_stale, "last_seen_at": m.get("updated_at"),
            "metadata": {
                "view": "shared", "allowed_repos": list(m["allowed_repos"]),
                "allowed_branch_prefixes": list(m["allowed_branch_prefixes"]),
                "active_claims": active_cnt, "max_concurrent": int(m["max_concurrent"]),
            },
            "dispatch_gate": {
                "blocked": gate_blk, "reason": m_reason or ("no_shared_quota" if best_usable <= 0.0 else None),
                "effective_stop_below_pct": RESERVE_FLOOR_PCT,
                "remaining_pct": round(RESERVE_FLOOR_PCT + best_usable, 2) if not gate_blk else 0.0,
                "reset_at": best_reset,
            },
            "quota_policy": {"dispatch_paused": not opt_in}, "quotas": quotas_out,
        })
    return {"global_policy": gp, "machines": machines}


def _resolve_work_repo(pol: Dict[str, Any], repo_id: str, override: Optional[str] = None) -> Optional[pathlib.Path]:
    raw = override or (pol.get("repo_map") or {}).get(repo_id)
    return pathlib.Path(str(raw)).expanduser().resolve() if raw else None


def _load_json_arg(raw: str) -> Any:
    p = pathlib.Path(raw[1:] if raw.startswith("@") else raw)
    is_fp = raw.startswith("@") or (len(raw) < 260 and "\n" not in raw and not raw.strip().startswith("{")
                                    and p.is_file())
    return _io.read_json_strict(str(p)) if is_fp else _io.loads_json_strict(raw)


def _settle_member_usage(
    state: Dict[str, Any], mid: str, used_bp: int, *, after_bp: Optional[int] = None
) -> Optional[Tuple[str, bytes]]:
    member = state["members"].get(mid)
    new_qs = [dict(q) for q in ((member or {}).get("quotas") or []) if isinstance(q, dict)]
    if not member or not new_qs or (used_bp <= 0 and after_bp is None):
        return None
    cur_bp = _to_bp(new_qs[0].get("contributed_pct", 0.0), "contributed_pct", mode="ceil")
    rem_bp = _to_bp(new_qs[0].get("remaining_pct", 0.0), "remaining_pct", mode="floor")
    new_rem = max(0, rem_bp - max(0, used_bp))
    new_qs[0]["contributed_pct"] = min(10000, cur_bp + max(0, used_bp)) / 100.0
    new_qs[0]["remaining_pct"] = (min(new_rem, max(0, after_bp)) if after_bp is not None else new_rem) / 100.0
    return (f"members/{mid}.json", _encode_json(dict(member, quotas=new_qs), bucket="members", name=mid))


def _auth_reviewers(task: Dict[str, Any]) -> Set[str]:
    return {str(task["submitter"])} | {str(r) for r in (task.get("reviewers") or [])}


def _all_v2_peers(state: Dict[str, Any]) -> bool:
    return not any(
        m.get("opt_in") and m.get("status") == "active"
        and int((state.get("caps", {}).get(mid) or {}).get("proto", 1)) < PROTO_VERSION
        for mid, m in state["members"].items()
    )


def _check_brief_if_present(
    task: Dict[str, Any], wp: Optional[pathlib.Path]
) -> None:
    if task.get("brief_ref") and task.get("brief_sha256") and wp and wp.is_dir():
        read_brief_object(wp, str(task["brief_ref"]), str(task["brief_path"]),
                          expected_sha256=str(task["brief_sha256"]))


# ---------------------------------------------------------------------------
# Subcommands: init / advertise / join / withdraw / submit
# ---------------------------------------------------------------------------

def cmd_init(args: argparse.Namespace) -> Dict[str, Any]:
    rp = _resolve_repo_arg(args.team_repo).expanduser().resolve()
    member_id = _check_id(args.member, "member_id")
    explicit_tid = _check_id(args.team_id, "team_id") if args.team_id is not None else None
    full_ref = f"refs/heads/{_check_branch_name(args.ref.removeprefix('refs/heads/'))}"
    _require(full_ref != HEARTBEAT_REF, "BAD_REF", "coordination ref cannot collide with heartbeat branch")
    if not rp.exists():
        rp.mkdir(parents=True, exist_ok=True)
        _git(None, ["init", "--bare", str(rp)], check=True)
    git_dir = _resolve_git_dir(rp)
    if args.remote:
        _require(not (_CTRL_RE.search(args.remote) or args.remote.startswith("-")
                      or args.remote.lower().startswith(("ext::", "fd::"))),
                 "BAD_REMOTE", "unsafe remote URL or path")
        _git(git_dir, ["remote", "set-url" if _has_origin(git_dir) else "add", "origin", "--", args.remote], check=True)
    prev_pol = _read_json_opt(_policy_path(git_dir)) or {}
    repo_map = dict(prev_pol.get("repo_map") or {})
    for spec in args.repo_map or []:
        _require("=" in spec, "BAD_REPO_MAP", "expected alias=path")
        alias, path_s = spec.split("=", 1)
        repo_map[_check_id(alias, "repo alias")] = str(pathlib.Path(path_s).expanduser().resolve())
    trusted = ([_check_id(x, "submitter") for x in args.trusted_submitter]
               if args.trusted_submitter else list(prev_pol.get("trusted_submitters") or []))

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        if state["team"] is not None:
            rtid = str(state["team"]["team_id"])
            _require(explicit_tid in (None, rtid), "TEAM_ID_MISMATCH",
                     f"remote team_id is {rtid}, not {explicit_tid}", 3)
            return ({}, {"team_created": False, "team_id": rtid})
        _require(not state["unknown_files"], "NOT_A_TEAM_REPO", "refusing to init over non-empty project branch", 3)
        eff_tid = explicit_tid or "default-team"
        team_obj = {
            "schema": TEAM_SCHEMA, "team_id": eff_tid, "ref": full_ref, "reserve_floor_pct": RESERVE_FLOOR_PCT,
            "authorized_paid": False, "reset_policy": "NO_RESET_FOREVER",
            "default_lease_sec": DEFAULT_LEASE_SEC, "clock_skew_sec": 300, "heartbeat_ttl_sec": 21600,
        }
        return ({"team.json": _encode_json(team_obj, bucket="team", name="team")},
                {"team_created": True, "team_id": eff_tid})

    tip, meta = _transact(
        git_dir, full_ref, _mutate, "swarm-team: init",
        on_commit=lambda m: _save_policy(git_dir, {
            "schema": TEAM_SCHEMA, "team_id": m["team_id"], "member_id": member_id,
            "ref": full_ref, "repo_map": repo_map, "trusted_submitters": trusted,
        }),
    )
    res: Dict[str, Any] = {"ok": True, "team_repo": str(rp), "member_id": member_id, "tip": tip,
                           "join_command": _render_join_command(args.remote), **meta}
    if args.remote and str(args.remote).lower().startswith("file://"):
        res["join_note"] = "Local file:// remote only works on this machine; use an SSH or HTTPS URL for teammates."
    return res


def _parse_adv_opts(args: argparse.Namespace, *, default_prefix: Optional[str] = None) -> Dict[str, Any]:
    _require(args.opt_in, "OPT_IN_REQUIRED", "explicit --opt-in required (use withdraw to revoke)", 3)
    _require(not args.authorized_paid, "PAID_FORBIDDEN", "team federation forbids authorized_paid metered pools", 3)
    raw_prefs = list(args.allowed_branch_prefix or []) or ([default_prefix] if default_prefix else [])
    allowed_repos = sorted({_check_id(r, "allowed_repo") for r in (args.allowed_repo or [])})
    prefixes = sorted({_check_branch_prefix(p) for p in raw_prefs})
    _require(allowed_repos and prefixes, "EMPTY_ALLOWLIST",
             "at least one --allowed-repo and --allowed-branch-prefix required")
    eff_res_bp = max(RESERVE_FLOOR_BP, _to_bp(args.reserve_pct, "reserve_pct", mode="ceil"))
    max_c_bp = _to_bp(args.max_contribution_pct, "max_contribution_pct", mode="floor")
    _require(not (args.auto_quota and args.remaining_pct is not None),
             "BAD_INPUT", "pass either --auto-quota or --remaining-pct, not both")
    _require(not (args.auto_pool and not args.auto_quota), "BAD_INPUT", "--auto-pool requires --auto-quota")
    if args.auto_quota:
        rem_pct, auto_rst, auto_prov, auto_tier, pid = _probe_local_quota(
            args.auto_pool, reserve_pct=eff_res_bp / 100.0, now_iso=args.now)
        quota_src, raw_rst = f"auto:{pid}", args.reset_at if args.reset_at is not None else auto_rst
        prov, tier = _check_id(args.provider or auto_prov, "provider"), args.model_tier or auto_tier
    else:
        _require(args.remaining_pct is not None, "BAD_INPUT", "pass --auto-quota or --remaining-pct <N>")
        rem_pct, quota_src, raw_rst = args.remaining_pct, "manual", args.reset_at
        prov, tier = _check_id(args.provider or "codex", "provider"), args.model_tier or "flagship"
    _require(tier in _MODEL_TIERS, "BAD_TIER", f"invalid model_tier: {tier}")
    norm_rst = None
    if raw_rst is not None:
        pr = _parse_ts(raw_rst)
        _require(pr is not None, "BAD_TIMESTAMP", "invalid --reset-at timestamp")
        norm_rst = _fmt_iso(pr)  # type: ignore[arg-type]
    return {
        "allowed_repos": allowed_repos, "prefixes": prefixes, "eff_res_bp": eff_res_bp,
        "rem_bp_in": _to_bp(rem_pct, "remaining_pct", mode="floor"), "max_c_bp": max_c_bp,
        "init_contrib_bp": (_to_bp(args.contributed_pct, "contributed_pct", mode="ceil")
                            if args.contributed_pct is not None else None),
        "norm_rst": norm_rst, "ttl_min": max(5, min(1440, int(args.ttl_min))),
        "prov": prov, "tier": tier, "quota_src": quota_src,
    }


def cmd_advertise(args: argparse.Namespace, *, parsed_opts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    opts = parsed_opts or _parse_adv_opts(args)
    git_dir, pol, mid, ref = _resolve_ctx(args.team_repo, args.member)
    started_ns, wf = time.time_ns(), _withdrawn_flag(git_dir)

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        _require(not (mid == pol.get("member_id") and wf.exists() and wf.stat().st_mtime_ns > started_ns),
                 "WITHDRAWN", "withdrawal occurred during advertise", 3)
        now = _now_ts(args.now)
        now_iso = _fmt_iso(now)
        floor_bp, _, skew_sec, _ = _team_policy_params(state)
        prev = state["members"].get(mid) or {}
        prev_q = next((q for q in (prev.get("quotas") or []) if isinstance(q, dict)), {})
        prev_c_bp = _to_bp(prev_q.get("contributed_pct", 0.0), "contributed_pct", mode="ceil") if prev_q else 0
        prev_rst = _parse_ts(prev_q.get("reset_at"))
        eff_rst = opts["norm_rst"] if opts["norm_rst"] is not None else prev_q.get("reset_at")
        new_rst = _parse_ts(eff_rst)
        _require(not (prev_c_bp > 0 and prev_rst is not None and now < prev_rst
                      and (new_rst is None or new_rst < prev_rst)),
                 "NO_RESET_FOREVER", "cannot pull reset_at earlier during active window", 3)
        init_c = opts["init_contrib_bp"]
        _require(not (init_c is not None and init_c < prev_c_bp
                      and (prev_rst is None or new_rst is None or now < prev_rst or new_rst <= prev_rst)),
                 "NO_RESET_FOREVER", "cannot lower contributed_pct before prior reset expires", 3)
        q_obj = {
            "provider": opts["prov"], "model_tier": opts["tier"], "remaining_pct": opts["rem_bp_in"] / 100.0,
            "reserve_pct": max(opts["eff_res_bp"], floor_bp) / 100.0,
            "max_contribution_pct": opts["max_c_bp"] / 100.0,
            "contributed_pct": (prev_c_bp if init_c is None else init_c) / 100.0,
            "reset_at": eff_rst, "measured_at": now_iso, "expires_at": _fmt_iso(now + opts["ttl_min"] * 60),
            "is_metered_paid": False, "authorized_paid": False,
        }
        m_obj = {
            "schema": TEAM_SCHEMA, "member_id": mid, "epoch": int(prev.get("epoch", 0)) + 1, "opt_in": True,
            "status": "active", "authorized_paid": False, "updated_at": now_iso,
            "max_tasks": max(1, int(args.max_tasks)), "max_concurrent": max(1, int(args.max_concurrent)),
            "allowed_repos": opts["allowed_repos"], "allowed_branch_prefixes": opts["prefixes"], "quotas": [q_obj],
        }
        _, _, _, usable_bp, q_reasons = _compute_quota_bp(
            q_obj, outstanding_bp=_member_outstanding_bp(state["claims"], mid, now, skew_sec), floor_bp=floor_bp)
        return (
            {f"members/{mid}.json": _encode_json(m_obj, bucket="members", name=mid),
             f"caps/{mid}.json": _encode_json(make_cap_record(mid, now_iso), bucket="caps", name=mid)},
            {"member_id": mid, "epoch": m_obj["epoch"], "provider": opts["prov"], "proto": PROTO_VERSION,
             "remaining_pct": q_obj["remaining_pct"], "quota_source": opts["quota_src"],
             "effective_reserve_pct": q_obj["reserve_pct"], "usable_shared_pct": round(usable_bp / 100.0, 2),
             "reasons": q_reasons},
        )

    def _clear_wd(_m: Any) -> None:
        if wf.exists() and mid == pol.get("member_id") and wf.stat().st_mtime_ns <= started_ns:
            _unlink_quiet(wf)

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: advertise {mid}", on_commit=_clear_wd)
    return {"ok": True, "tip": tip, **meta}


def cmd_join(args: argparse.Namespace) -> Dict[str, Any]:
    opts = _parse_adv_opts(args, default_prefix="team/")
    ir = cmd_init(args)
    return {**cmd_advertise(args, parsed_opts=opts), "team_repo": ir["team_repo"],
            "team_id": ir["team_id"], "team_created": ir["team_created"], "join_command": ir["join_command"]}


def cmd_withdraw(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, pol, mid, ref = _resolve_ctx(args.team_repo, args.member)
    if mid == pol.get("member_id"):
        _io.atomic_write_text_durable(str(_withdrawn_flag(git_dir)), _fmt_iso(_now_ts(args.now)) + "\n", mode=0o600)
    rel_inflight = args.in_flight == "release"

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        now_iso, prev = _fmt_iso(_now_ts(args.now)), state["members"].get(mid) or {}
        m_obj = {
            "schema": TEAM_SCHEMA, "member_id": mid, "epoch": int(prev.get("epoch", 0)) + 1, "opt_in": False,
            "status": "withdrawn", "authorized_paid": False, "updated_at": now_iso,
            "max_tasks": int(prev.get("max_tasks", 0)), "max_concurrent": 0,
            "allowed_repos": [], "allowed_branch_prefixes": [], "quotas": list(prev.get("quotas") or []),
        }
        updates: Dict[str, Optional[bytes]] = {f"members/{mid}.json": _encode_json(m_obj, bucket="members", name=mid)}
        released, kept = [], []
        for tid, cl in sorted(state["claims"].items()):
            if cl.get("member_id") == mid and cl.get("state") == "active":
                if rel_inflight:
                    updates[f"claims/{tid}.json"] = _encode_json(
                        dict(cl, state="released", released_at=now_iso), bucket="claims", name=tid)
                    released.append(tid)
                else:
                    kept.append(tid)
        return (updates, {"epoch": m_obj["epoch"], "released_tasks": released, "kept_tasks": kept})

    try:
        tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: withdraw {mid}")
    except TeamError as exc:
        return {"ok": False, "member_id": mid, "status": "LOCAL_ONLY", "error": exc.code, "message": exc.message}
    return {"ok": True, "member_id": mid, "status": "withdrawn", "tip": tip, **meta}


def _parse_acceptance_arg(raw: str) -> Dict[str, Any]:
    s = raw.strip()
    if s.startswith("{"):
        obj = _io.loads_json_strict(s)
        return obj if isinstance(obj, dict) else {}
    parts = s.split(":", 2)
    _require(len(parts) >= 2, "BAD_ACCEPTANCE", "acceptance expects id:text[:check] or JSON object")
    out: Dict[str, Any] = {"id": parts[0].strip(), "text": parts[1].strip()}
    if len(parts) == 3 and parts[2].strip():
        out["check"] = parts[2].strip()
    return out


def _validate_task_dict(
    raw: Dict[str, Any], default_submitter: str, now_iso: str, *, repo_dir: Optional[pathlib.Path] = None
) -> Dict[str, Any]:
    _check_keys(raw, _TASK_KEYS, "task")
    tid = _check_id(raw.get("task_id"), "task_id")
    submitter = _check_id(raw.get("submitter") or default_submitter, "submitter")
    repo_id = _check_id(raw.get("repo"), "task.repo")
    base_ref = _check_oid_or_ref(str(raw.get("base_ref") or "main"), "base_ref")
    b_pref = _check_branch_prefix(str(raw.get("branch_prefix") or "team/"))
    raw_scopes = [] if raw.get("write_scope") is None else raw.get("write_scope")
    raw_deps = [] if raw.get("depends_on") is None else raw.get("depends_on")
    _require(isinstance(raw_scopes, list) and isinstance(raw_deps, list),
             "BAD_SCHEMA", f"task {tid}: write_scope/depends_on must be lists")
    clean_deps = sorted({_check_id(d, "depends_on") for d in raw_deps})
    _require(tid not in clean_deps, "DAG_CYCLE", f"task {tid} cannot depend on itself", 3)
    tier, size = str(raw.get("tier") or "T3").upper(), str(raw.get("size") or "M").upper()
    _require(tier in _TIERS and size in _SIZE_BUDGET_PCT and _is_int(raw.get("priority", 50)),
             "BAD_SCHEMA", f"task {tid}: invalid tier/size/priority")
    budget_bp = _to_bp(raw.get("budget_pct", _SIZE_BUDGET_PCT[size]), "budget_pct", lo=1, hi=10000, mode="ceil")
    brief_path = str(raw.get("brief_path") or "")
    if brief_path:
        brief_path = _check_clean_str(brief_path, "brief_path", max_len=240)
        _require(_io.is_safe_rel_path(brief_path) and not _has_sensitive_segment(brief_path),
                 "BAD_BRIEF_PATH", f"task {tid}: unsafe brief_path")
    contract = raw.get("output_contract")
    if contract is not None:
        _check_keys(contract, _CONTRACT_KEYS, f"task.{tid}.output_contract")
        _redact_json_strings(contract, f"task.{tid}.output_contract")
        _require("min_bytes" not in contract or (_is_int(contract["min_bytes"]) and contract["min_bytes"] >= 0),
                 "BAD_CONTRACT", f"task {tid}: min_bytes must be non-negative int")
        for ef in (contract.get("expected_files") or []):
            _require(isinstance(ef, str) and _io.is_safe_rel_path(ef) and not _has_sensitive_segment(ef),
                     "BAD_CONTRACT", f"task {tid}: unsafe expected_files entry")
    max_lines = raw.get("max_diff_lines")
    _require(max_lines is None or (_is_int(max_lines) and max_lines >= 1),
             "BAD_SCHEMA", f"task {tid}: max_diff_lines must be positive int")
    out: Dict[str, Any] = {
        "schema": TEAM_SCHEMA, "task_id": tid, "submitter": submitter, "repo": repo_id, "base_ref": base_ref,
        "branch_prefix": b_pref, "write_scope": [_canonical_scope_str(str(s), repo_id) for s in raw_scopes],
        "depends_on": clean_deps, "tier": tier, "priority": max(1, min(100, int(raw.get("priority", 50)))),
        "size": size, "budget_pct": budget_bp / 100.0,
        "prefer": _check_id(raw["prefer"], "prefer") if raw.get("prefer") else None,
        "output_contract": contract, "max_diff_lines": max_lines, "brief_path": brief_path,
        "summary": _check_clean_str(str(raw.get("summary") or f"Task {tid}"), "summary", max_len=200),
        "allow_gitlinks": bool(raw.get("allow_gitlinks", False)), "created_at": now_iso,
    }
    base_oid = resolve_base_oid_for_submit(repo_dir, base_ref) if repo_dir is not None else raw.get("base_oid")
    if base_oid is not None:
        _require(isinstance(base_oid, str) and _HEX_RE.match(base_oid), "BAD_OID", f"task {tid}: invalid base_oid")
        out["base_oid"] = base_oid
    if raw.get("goal") is not None:
        out["goal"] = _check_clean_str(raw["goal"], "goal", max_len=600)
    if raw.get("acceptance") is not None:
        acc = raw["acceptance"]
        _require(_validate_acceptance(acc), "BAD_ACCEPTANCE", f"task {tid}: invalid acceptance list")
        for it in acc:
            _check_clean_str(it["text"], "acceptance.text", max_len=400)
        out["acceptance"] = acc
    if raw.get("non_goals") is not None:
        ng = raw["non_goals"]
        _require(_is_str_list(ng) and len(ng) <= 8, "BAD_INPUT", f"task {tid}: non_goals must be <=8 strings")
        out["non_goals"] = [_check_clean_str(x, "non_goals", max_len=240) for x in ng]
    if repo_dir is not None and brief_path and base_oid:
        out["brief_ref"], out["brief_sha256"] = base_oid, read_brief_object(repo_dir, base_oid, brief_path)[0]
    elif raw.get("brief_ref") is not None or raw.get("brief_sha256") is not None:
        b_ref, b_sha = raw.get("brief_ref"), raw.get("brief_sha256")
        _require(isinstance(b_ref, str) and _HEX_RE.match(b_ref) and isinstance(b_sha, str)
                 and _SHA256_RE.match(b_sha) and brief_path,
                 "BAD_BRIEF", f"task {tid}: brief_ref, brief_sha256, and brief_path required together")
        out["brief_ref"], out["brief_sha256"] = b_ref, b_sha
    if raw.get("verify_profile") is not None:
        out["verify_profile"] = _check_id(raw["verify_profile"], "verify_profile")
    if raw.get("reviewers") is not None:
        revs = raw["reviewers"]
        _require(isinstance(revs, list) and len(revs) <= 3, "BAD_INPUT", f"task {tid}: reviewers must be <=3 IDs")
        out["reviewers"] = sorted({_check_id(r, "reviewer") for r in revs})
    pack = {k: out[k] for k in _ALIGN_FIELDS if k in out and out[k] is not None}
    _require(not pack or len(json.dumps(pack, sort_keys=True).encode("utf-8")) <= MAX_ALIGN_PACK_BYTES,
             "PACK_TOO_LARGE", f"task {tid}: alignment pack exceeds 32 KiB")
    return out


def cmd_submit(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, submitter, ref = _resolve_ctx(args.team_repo, args.submitter, key="submitter")
    now_iso = _fmt_iso(_now_ts(args.now))
    repo_dir = pathlib.Path(args.repo_dir).expanduser().resolve() if args.repo_dir else None
    batch: List[Dict[str, Any]] = []
    if args.tasks:
        doc = _io.read_json_strict(args.tasks)
        raw_items = _check_keys(doc, {"tasks"}, "tasks").get("tasks") if isinstance(doc, dict) else doc
        _require(isinstance(raw_items, list) and raw_items,
                 "BAD_SCHEMA", "tasks JSON must be non-empty list or {'tasks': [...]}")
        for item in raw_items:
            _require(isinstance(item, dict), "BAD_SCHEMA", "each task must be an object")
            ni = dict(item)
            if "id" in ni:
                _require("task_id" not in ni or ni["id"] == ni["task_id"],
                         "BAD_SCHEMA", "conflicting 'id' and 'task_id' fields")
                ni["task_id"] = ni.pop("id")
            batch.append(_validate_task_dict(ni, submitter, now_iso, repo_dir=repo_dir))
    else:
        b_pct = args.budget_pct if args.budget_pct is not None else _SIZE_BUDGET_PCT[args.size]
        raw_s: Dict[str, Any] = {
            "task_id": args.task_id, "submitter": submitter, "repo": args.repo, "base_ref": args.base_ref,
            "branch_prefix": args.branch_prefix, "write_scope": list(args.write_scope or []),
            "depends_on": list(args.depends_on or []), "tier": args.tier, "priority": args.priority,
            "size": args.size, "budget_pct": b_pct, "prefer": args.prefer, "summary": args.summary,
            "brief_path": args.brief_path or "", "max_diff_lines": args.max_diff_lines,
        }
        for key, val in (("goal", args.goal), ("verify_profile", args.verify_profile),
                         ("non_goals", list(args.non_goal) if args.non_goal else None),
                         ("reviewers", list(args.reviewer) if args.reviewer else None),
                         ("acceptance", [_parse_acceptance_arg(x) for x in args.acceptance]
                          if args.acceptance else None)):
            if val is not None:
                raw_s[key] = val
        batch.append(_validate_task_dict(raw_s, submitter, now_iso, repo_dir=repo_dir))
    needs_v2 = any(task_has_v2_fields(t) for t in batch)

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        if needs_v2:
            _require_v2_peers(state)
        merged, updates, ids = dict(state["tasks"]), {}, []
        for t in batch:
            tid = t["task_id"]
            _require(tid not in merged, "TASK_EXISTS", f"task {tid} already exists or is duplicated in batch", 3)
            merged[tid], updates[f"tasks/{tid}.json"] = t, _encode_json(t, bucket="tasks", name=tid)
            ids.append(tid)
        for t in batch:
            miss = [d for d in t["depends_on"] if d not in merged]
            _require(not miss, "MISSING_DEP", f"task {t['task_id']} depends on unknown task {miss[0] if miss else ''}")
        _check_dag_acyclic(merged)
        return (updates, {"submitted": ids})

    tip, meta = _transact(git_dir, ref, _mutate, "swarm-team: submit tasks")
    return {"ok": True, "tip": tip, **meta}


# ---------------------------------------------------------------------------
# Subcommands: claim / release / block / answer
# ---------------------------------------------------------------------------

def _evaluate_claim_candidate(
    state: Dict[str, Any], tid: str, mid: str, now: float, floor_bp: int, skew_sec: int,
    ttl_sec: int, lease_sec: int, receipt: Optional[Dict[str, Any]], pending_rec: Optional[Dict[str, Any]],
    trusted_submitters: Set[str], *, allow_renewal: bool = True, fixed_claim_id: Optional[str] = None,
    base_oid: Optional[str] = None, work_repo: Optional[pathlib.Path] = None,
) -> Tuple[Optional[Dict[str, Any]], str, Optional[Tuple[str, int]]]:
    task, member = state["tasks"].get(tid), state["members"].get(mid)
    if not task:
        return (None, "TASK_NOT_FOUND", None)
    if trusted_submitters and task.get("submitter") not in trusted_submitters:
        return (None, "UNTRUSTED_SUBMITTER", None)
    if not member or not member.get("opt_in") or member.get("status") != "active":
        return (None, "WITHDRAWN", None)
    if bool(member.get("authorized_paid")):
        return (None, "PAID_NOT_ALLOWED", None)
    upd_ts = _parse_ts(member.get("updated_at"))
    if upd_ts is None or (now - upd_ts) > ttl_sec:
        return (None, "STALE_MEMBER", None)
    ok_allow, allow_reason = _member_allowed_for_task(member, task)
    if not ok_allow:
        return (None, allow_reason, None)
    bad_dep = next((d for d in (task.get("depends_on") or []) if not _is_dep_satisfied(d, state)), None)
    if bad_dep:
        return (None, f"DEP_NOT_VERIFIED:{bad_dep}", None)
    locked_base = task.get("base_oid")
    eff_base = base_oid or locked_base
    if locked_base and base_oid and base_oid != locked_base:
        return (None, "BASE_OID_MISMATCH", None)
    if not locked_base and eff_base and work_repo is not None and work_repo.is_dir():
        if not verify_base_oid_trusted(work_repo, str(task.get("base_ref") or ""), eff_base):
            return (None, "BASE_OID_NOT_ON_BASE_REF", None)
    existing, ev_raw = state["claims"].get(tid), state["verdicts"].get(tid)
    cur_ver = ev_raw if _verdict_matches(ev_raw, existing) else None
    if existing and existing.get("state") == "done" and (not cur_ver or cur_ver.get("verdict") == "PASS"):
        return (None, "ALREADY_COMPLETED", None)
    next_epoch, claim_id, is_renewal = 1, fixed_claim_id or secrets.token_hex(16), False
    takeover_settle: Optional[Tuple[str, int]] = None
    prev_branch = prev_commit_oid = None
    if existing:
        next_epoch = int(existing["epoch"]) + 1
        if existing.get("state") == "active":
            exp_ts = _parse_ts(existing.get("expires_at")) or 0.0
            if (pending_rec and pending_rec.get("claim_id") == existing.get("claim_id")
                    and existing.get("member_id") == mid and now <= exp_ts):
                return (dict(existing), "adopted", None)
            if (allow_renewal and receipt and receipt.get("claim_id") == existing.get("claim_id")
                    and existing.get("member_id") == mid and now <= exp_ts):
                if existing.get("wait") is not None:
                    return (None, "BLOCKED_AWAITING_ANSWER", None)
                is_renewal, next_epoch, claim_id = True, int(existing["epoch"]), str(existing["claim_id"])
            elif existing.get("member_id") == mid and now <= (exp_ts + skew_sec) and not allow_renewal:
                return (None, "ALREADY_OWNED", None)
            elif now <= (exp_ts + skew_sec):
                return (None, "ALREADY_CLAIMED", None)
            else:
                usf = existing.get("used_bp_so_far")
                takeover_settle = (str(existing["member_id"]), int(usf if usf is not None else existing["reserved_bp"]))
        elif existing.get("state") == "done" and cur_ver and cur_ver.get("verdict") == "REQUEST_CHANGES":
            pr = state["results"].get(tid)
            if pr and _verdict_matches(cur_ver, pr):
                prev_branch, prev_commit_oid = str(existing["branch"]), str(pr["commit_oid"])
                eff_base = locked_base or existing.get("base_oid") or eff_base
    my_scopes = _task_repo_and_scopes(task)[1]
    for oid, oc in state["claims"].items():
        if oid == tid or not (_claim_blocks_others(oc, now, skew_sec)
                              or (oc.get("state") == "done" and not _verdict_matches(state["verdicts"].get(oid), oc))):
            continue
        ot = state["tasks"].get(oid)
        hit = _any_scope_collision(my_scopes, _task_repo_and_scopes(ot)[1]) if ot else None
        if hit:
            return (None, f"SCOPE_COLLISION:{oid}:{hit}", None)
    active_cnt, total_cnt = _member_task_counts(state["claims"], mid, now, skew_sec)
    if not is_renewal and (active_cnt >= int(member["max_concurrent"]) or total_cnt >= int(member["max_tasks"])):
        return (None, "CONCURRENCY_CAP" if active_cnt >= int(member["max_concurrent"]) else "TASK_CAP", None)
    out_bp = _member_outstanding_bp(state["claims"], mid, now, skew_sec)
    out_bp = max(0, out_bp - int(existing["reserved_bp"])) if (is_renewal and existing) else out_bp
    budget_bp = _to_bp(task.get("budget_pct", DEFAULT_TASK_BUDGET_PCT), "budget_pct", lo=1, hi=10000, mode="ceil")
    if not (member.get("quotas") or []):
        return (None, "NO_QUOTA_OFFER", None)
    max_usable, saw_tier_ok = 0, False
    for q in member["quotas"]:
        if str(task.get("tier") or "T3").upper() in ("T1", "T2") and q.get("model_tier") != "flagship":
            continue
        saw_tier_ok = True
        rst_ts, exp_ts = _parse_ts(q.get("reset_at")), _parse_ts(q.get("expires_at"))
        if (q.get("reset_at") is not None and (rst_ts is None or rst_ts <= now)) or exp_ts is None or exp_ts <= now:
            continue
        try:
            _, _, _, u_bp, q_reasons = _compute_quota_bp(q, outstanding_bp=out_bp, floor_bp=floor_bp)
        except TeamError:
            continue
        if not any(r in ("paid_not_allowed", "at_or_below_reserve") for r in q_reasons):
            max_usable = max(max_usable, u_bp)
    if not saw_tier_ok or budget_bp > max_usable:
        return (None, "TIER_MISMATCH" if not saw_tier_ok else "INSUFFICIENT_QUOTA", None)
    if is_renewal and existing:
        renewed = dict(existing, expires_at=_fmt_iso(now + lease_sec))
        if _all_v2_peers(state):
            renewed["lease_sec"] = lease_sec
        return (renewed, "renewed", None)
    cl_obj: Dict[str, Any] = {
        "schema": TEAM_SCHEMA, "task_id": tid, "claim_id": claim_id, "epoch": next_epoch, "member_id": mid,
        "member_epoch": int(member["epoch"]), "state": "active", "claimed_at": _fmt_iso(now),
        "expires_at": _fmt_iso(now + lease_sec),
        "branch": _check_branch_name(f"{task['branch_prefix']}{tid}-e{next_epoch}"), "reserved_bp": budget_bp,
    }
    if _all_v2_peers(state):
        cl_obj["lease_sec"] = lease_sec
    if eff_base:
        cl_obj["base_oid"] = eff_base
    if prev_branch and prev_commit_oid:
        cl_obj["prev_branch"], cl_obj["prev_commit_oid"] = prev_branch, prev_commit_oid
    return (cl_obj, "claimed", takeover_settle)


def _assemble_packet(
    state: Dict[str, Any], pol: Dict[str, Any], claim: Dict[str, Any], repo_override: Optional[str]
) -> Dict[str, Any]:
    tid, task = str(claim["task_id"]), state["tasks"][str(claim["task_id"])]
    wp = _resolve_work_repo(pol, str(task["repo"]), repo_override)
    reasons, brief_info = [], None
    if task.get("brief_path"):
        sha_ok: Optional[bool] = None
        if task.get("brief_ref") and task.get("brief_sha256") and wp and wp.is_dir():
            try:
                _check_brief_if_present(task, wp)
                sha_ok = True
            except TeamError as exc:
                sha_ok = False
                reasons.append(exc.code)
        brief_info = {"ref": task.get("brief_ref"), "path": task["brief_path"], "sha256_ok": sha_ok}
    ver, qa_doc = state["verdicts"].get(tid), state.get("qa", {}).get(tid) or {}
    rework = ({"epoch": int(claim["epoch"]), "commit_oid": claim["prev_commit_oid"], "reason": ver.get("reason", "")}
              if claim.get("prev_commit_oid") and ver and ver.get("verdict") == "REQUEST_CHANGES" else None)
    base_oid = claim.get("base_oid") or task.get("base_oid")
    return {
        "schema_version": "swarm-it.task-packet.v1", "ready": not reasons, "reasons": reasons, "task": task,
        "work": {"repo_path": str(wp) if wp else None, "base_oid": base_oid,
                 "start_oid": claim.get("prev_commit_oid") or base_oid, "branch": claim["branch"]},
        "brief": brief_info, "rework": rework,
        "qa": list(qa_doc.get("items") or []) if qa_doc.get("claim_id") == claim["claim_id"] else [],
    }


def cmd_claim(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, pol, mid, ref = _resolve_ctx(args.team_repo, args.member)
    trusted = set(pol.get("trusted_submitters") or [])
    target_tid = None if args.next else _check_id(args.task_id, "task_id")
    _require(not args.base_oid or _HEX_RE.match(args.base_oid), "BAD_OID", "base_oid must be a full hex SHA")
    repo_override, attempt_tokens = args.repo_dir, {}
    if target_tid:
        pt = _load_state(git_dir, _local_tip(git_dir, ref))["tasks"].get(target_tid)
        if pt:
            _check_brief_if_present(pt, _resolve_work_repo(pol, str(pt["repo"]), repo_override))

    def _check_wd() -> None:
        _require(not (_withdrawn_flag(git_dir).is_file() and mid == pol.get("member_id")),
                 "WITHDRAWN", "local kill switch active; run advertise --opt-in first", 3)

    _check_wd()

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        _check_wd()
        now = _now_ts(args.now)
        floor_bp, def_lease, skew_sec, ttl_sec = _team_policy_params(state)
        lease_sec = max(60, min(MAX_LEASE_SEC, int(args.lease_sec if args.lease_sec is not None else def_lease)))
        cand_ids = [target_tid] if target_tid is not None else [
            str(t["task_id"]) for t in sorted(
                state["tasks"].values(),
                key=lambda t: (0 if t.get("prefer") == mid else 1, -int(t["priority"]), str(t["task_id"])),
            )
        ]
        last_reason = "NO_ELIGIBLE_TASK"
        for tid in cand_ids:
            tok = attempt_tokens.setdefault(tid, secrets.token_hex(16))
            tr = state["tasks"].get(tid) or {}
            wp = _resolve_work_repo(pol, str(tr.get("repo") or ""), repo_override) if tr else None
            if target_tid is None:
                try:
                    _check_brief_if_present(tr, wp)
                except TeamError as exc:
                    last_reason = exc.code
                    continue
            cl, st_txt, settle = _evaluate_claim_candidate(
                state, tid, mid, now, floor_bp, skew_sec, ttl_sec, lease_sec,
                _read_receipt(git_dir, tid), _read_receipt(git_dir, tid, pending=True), trusted,
                allow_renewal=(target_tid is not None), fixed_claim_id=tok, base_oid=args.base_oid, work_repo=wp,
            )
            if cl is None:
                last_reason = st_txt
                _require(target_tid is None, st_txt, f"cannot claim {tid}: {st_txt}", 3)
                continue
            if st_txt == "adopted":
                return ({}, {"status": "claimed", "claim": cl, "adopted": True})
            updates: Dict[str, Optional[bytes]] = {f"claims/{tid}.json": _encode_json(cl, bucket="claims", name=tid)}
            su = _settle_member_usage(state, settle[0], settle[1]) if settle else None
            if su:
                updates[su[0]] = su[1]
            return (updates, {"status": st_txt, "claim": cl})
        raise TeamError("NO_ELIGIBLE_TASK", f"no claimable task ({last_reason})", 3)

    written_pending: Set[str] = set()
    pend_dir = _local_dir(git_dir) / "receipts"

    def _pre_push(meta: Dict[str, Any]) -> None:
        _check_wd()
        ptid = str(meta["claim"]["task_id"])
        _write_receipt(git_dir, ptid, meta["claim"], pending=True)
        written_pending.add(ptid)

    def _on_commit(meta: Dict[str, Any]) -> None:
        wtid = str(meta["claim"]["task_id"])
        _promote_pending_receipt(git_dir, wtid, meta["claim"])
        for ptid in written_pending - {wtid}:
            _unlink_quiet(pend_dir / f"{ptid}.pending.json")

    try:
        tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: claim {target_tid or 'next'}",
                              pre_push=_pre_push, on_commit=_on_commit)
    except TeamError as exc:
        if exc.code not in ("GIT_TIMEOUT", "GIT_ERROR", "CAS_CONTENTION"):
            for ptid in written_pending:
                _unlink_quiet(pend_dir / f"{ptid}.pending.json")
        raise
    return {"ok": True, "tip": tip, **meta, "packet": _assemble_packet(_load_state(git_dir, tip), pol,
                                                                        meta["claim"], repo_override)}


def cmd_release(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, mid, ref = _resolve_ctx(args.team_repo, args.member)
    tid = _check_id(args.task_id, "task_id")
    claim_id = args.claim_id or (_read_receipt(git_dir, tid) or {}).get("claim_id")

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        now_iso, claim = _fmt_iso(_now_ts(args.now)), state["claims"].get(tid)
        _require(claim is not None, "NO_ACTIVE_CLAIM", f"no active claim for {tid}", 3)
        _require(claim["member_id"] == mid and (not claim_id or claim["claim_id"] == claim_id),  # type: ignore[index]
                 "FENCED", f"claim ownership mismatch for {tid}", 3)
        if claim["state"] == "released":  # type: ignore[index]
            return ({}, {"released": tid, "epoch": claim["epoch"], "idempotent": True})  # type: ignore[index]
        _require(claim["state"] == "active", "NO_ACTIVE_CLAIM", f"no active claim for {tid}", 3)  # type: ignore[index]
        new_c = dict(claim, state="released", released_at=now_iso)  # type: ignore[arg-type]
        new_c.pop("wait", None)
        return ({f"claims/{tid}.json": _encode_json(new_c, bucket="claims", name=tid)},
                {"released": tid, "epoch": new_c["epoch"]})

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: release {tid}")
    return {"ok": True, "tip": tip, **meta}


def cmd_block(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, mid, ref = _resolve_ctx(args.team_repo, args.member)
    tid = _check_id(args.task_id, "task_id")
    question = _check_clean_str(args.question, "question", max_len=500)
    options = [_check_clean_str(o, "option", max_len=120) for o in (args.option or [])]
    _require(len(options) <= 6, "BAD_INPUT", "at most 6 options allowed")
    used_bp = _to_bp(args.used_pct, "used_pct", mode="ceil") if args.used_pct is not None else None
    rec = _read_receipt(git_dir, tid) or {}

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        _require_v2_peers(state)
        now = _now_ts(args.now)
        now_iso, task, claim = _fmt_iso(now), state["tasks"].get(tid), state["claims"].get(tid)
        _require(task and claim and claim.get("state") == "active", "NO_ACTIVE_CLAIM", f"no active claim {tid}", 3)
        _require(claim["member_id"] == mid and (not rec.get("claim_id") or rec["claim_id"] == claim["claim_id"]),
                 "FENCED", "claim ownership mismatch", 3)
        _require(now <= (_parse_ts(claim.get("expires_at")) or 0.0), "LEASE_LOST", "claim expired before block", 3)
        _require(claim.get("wait") is None, "ALREADY_BLOCKED", "claim already awaiting answer", 3)
        _require(_auth_reviewers(task) - {mid}, "NO_ELIGIBLE_ANSWERER", "no reviewer other than claimant", 3)
        frozen = int(claim.get("frozen_sec") or 0)
        window = min(BLOCK_WINDOW_SEC, BLOCK_TOTAL_SEC - frozen)
        _require(window >= 60, "BLOCK_BUDGET_EXHAUSTED", "cumulative block freeze budget exhausted", 3)
        qp = state.get("qa", {}).get(tid)
        items = list(qp.get("items") or []) if qp and qp.get("claim_id") == claim["claim_id"] else []
        _require(len(items) < QA_MAX_QUESTIONS, "QA_LIMIT_REACHED", f"max {QA_MAX_QUESTIONS} questions", 3)
        seq = int(claim.get("qa_seq") or 0) + 1
        items.append({"qa_seq": seq, "asked_by": mid, "question": question, "options": options, "asked_at": now_iso})
        qa_obj = {"schema": TEAM_SCHEMA, "task_id": tid, "claim_id": claim["claim_id"],
                  "epoch": int(claim["epoch"]), "items": items}
        new_c = dict(claim, expires_at=_fmt_iso(now + window), wait={"qa_seq": seq, "blocked_at": now_iso},
                     qa_seq=seq, frozen_sec=frozen, lease_sec=int(claim.get("lease_sec") or DEFAULT_LEASE_SEC))
        if used_bp is not None:
            new_c["used_bp_so_far"] = used_bp
        return ({f"claims/{tid}.json": _encode_json(new_c, bucket="claims", name=tid),
                 f"qa/{tid}.json": _encode_json(qa_obj, bucket="qa", name=tid)},
                {"task_id": tid, "qa_seq": seq, "claim_id": claim["claim_id"], "epoch": claim["epoch"],
                 "frozen_until": new_c["expires_at"]})

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: block {tid}")
    return {"ok": True, "tip": tip, "status": "blocked", **meta}


def cmd_answer(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, mid, ref = _resolve_ctx(args.team_repo, args.member)
    tid, reply = _check_id(args.task_id, "task_id"), _check_clean_str(args.reply, "reply", max_len=1000)

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        _require_v2_peers(state)
        now = _now_ts(args.now)
        now_iso, def_lease = _fmt_iso(now), _team_policy_params(state)[1]
        task, claim, qa_doc = state["tasks"].get(tid), state["claims"].get(tid), state.get("qa", {}).get(tid)
        _require(task and qa_doc and qa_doc.get("items"), "NO_OPEN_QUESTION", f"no question for {tid}", 3)
        _require(mid in _auth_reviewers(task), "UNAUTHORIZED_ANSWER", f"{mid} is not submitter or reviewer", 3)
        _require(not claim or mid != claim.get("member_id"), "SELF_ANSWER_FORBIDDEN", "claimant cannot self-answer", 3)
        items = [dict(it) for it in qa_doc["items"]]
        latest = items[-1]
        _require(args.qa_seq is None or int(args.qa_seq) == int(latest["qa_seq"]),
                 "STALE_ANSWER", f"latest qa_seq is {latest['qa_seq']}, not {args.qa_seq}", 3)
        if latest.get("reply") is not None:
            _require(latest["reply"] == reply, "ALREADY_ANSWERED", f"question {latest['qa_seq']} already answered", 3)
            return ({}, {"task_id": tid, "qa_seq": latest["qa_seq"], "idempotent": True,
                         "lease_revived": bool(latest.get("lease_revived"))})
        revived, updates = False, {}
        if (claim and claim.get("state") == "active" and claim.get("claim_id") == qa_doc["claim_id"]
                and isinstance(claim.get("wait"), dict) and int(claim["wait"]["qa_seq"]) == int(latest["qa_seq"])
                and now <= (_parse_ts(claim.get("expires_at")) or 0.0)):
            b_ts = _parse_ts(claim["wait"]["blocked_at"]) or now
            new_c = dict(claim, expires_at=_fmt_iso(now + max(int(claim.get("lease_sec") or def_lease), def_lease)),
                         frozen_sec=int(claim.get("frozen_sec") or 0) + int(max(0.0, now - b_ts)))
            new_c.pop("wait", None)
            updates[f"claims/{tid}.json"] = _encode_json(new_c, bucket="claims", name=tid)
            revived = True
        latest.update({"answered_by": mid, "reply": reply, "answered_at": now_iso, "lease_revived": revived})
        items[-1] = latest
        updates[f"qa/{tid}.json"] = _encode_json(dict(qa_doc, items=items), bucket="qa", name=tid)
        return (updates, {"task_id": tid, "qa_seq": latest["qa_seq"], "lease_revived": revived})

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: answer {tid}")
    return {"ok": True, "tip": tip, **meta}


# ---------------------------------------------------------------------------
# Subcommands: complete / review / verify / status
# ---------------------------------------------------------------------------

def cmd_complete(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, mid, ref = _resolve_ctx(args.team_repo, args.member)
    tid, rec = _check_id(args.task_id, "task_id"), _read_receipt(git_dir, _check_id(args.task_id, "task_id")) or {}
    claim_id = args.claim_id or rec.get("claim_id")
    epoch = args.epoch if args.epoch is not None else rec.get("epoch")
    _require(claim_id and _TOKEN_RE.match(str(claim_id)), "MISSING_CLAIM_ID", "valid --claim-id or receipt required", 3)
    _require(epoch is not None, "MISSING_EPOCH", "valid --epoch or receipt required", 3)
    commit_oid = _check_clean_str(args.commit, "commit", 64)
    _require(_HEX_RE.match(commit_oid), "BAD_OID", "commit must be a full hex SHA")
    telemetry = _load_json_arg(args.telemetry_json) if args.telemetry_json else None
    _require(telemetry is None or _validate_telemetry(telemetry), "BAD_TELEMETRY", "invalid telemetry payload")
    _require(not args.profile_sha256 or _SHA256_RE.match(args.profile_sha256),
             "BAD_HASH", "profile_sha256 must be 64-hex")
    exp_used_bp = _to_bp(args.used_pct, "used_pct", mode="ceil") if args.used_pct is not None else None
    summary, status = _check_clean_str(args.summary or f"Completed {tid}", "summary", max_len=240), args.status
    local_check = None
    if args.repo_dir:
        st_pre = _load_state(git_dir, _local_tip(git_dir, ref))
        tp, cp = st_pre["tasks"].get(tid), st_pre["claims"].get(tid)
        if tp and cp:
            local_check = verify_commit_in_repo(
                pathlib.Path(args.repo_dir).expanduser().resolve(), tp, commit_oid,
                pinned_base_oid=cp.get("base_oid"), allow_gitlinks=bool(tp.get("allow_gitlinks", False)))

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        if telemetry is not None or args.profile_sha256 is not None:
            _require_v2_peers(state)
        now = _now_ts(args.now)
        now_iso, claim, task = _fmt_iso(now), state["claims"].get(tid), state["tasks"].get(tid)
        _require(task and claim, "TASK_OR_CLAIM_MISSING", f"missing task or claim for {tid}", 3)
        reserved_bp = int(claim["reserved_bp"])
        after_bp = (_to_bp(telemetry["quota_pct_after"], "quota_pct_after", mode="floor")
                    if telemetry is not None and _is_num(telemetry.get("quota_pct_after")) else None)
        if exp_used_bp is not None:
            used_bp = exp_used_bp
        elif telemetry is not None:
            d = telemetry.get("quota_delta_pct")
            used_bp = (reserved_bp if telemetry.get("quota_delta_confounded") or not _is_num(d) or float(d) < 0
                       else max(_to_bp(d, "quota_delta_pct", mode="ceil"), min(100, reserved_bp)))
        else:
            used_bp = reserved_bp
        pr = state["results"].get(tid)
        if (pr and pr.get("claim_id") == claim_id and int(pr.get("epoch", -1)) == int(epoch)
                and pr.get("commit_oid") == commit_oid and pr.get("member_id") == mid
                and pr.get("status") == status and pr.get("used_pct") == (used_bp / 100.0)
                and claim.get("claim_id") == claim_id):
            return ({}, {"result": pr, "idempotent": True})
        _require(claim.get("state") == "active" and claim.get("member_id") == mid
                 and claim.get("claim_id") == claim_id and int(claim["epoch"]) == int(epoch)
                 and now <= (_parse_ts(claim.get("expires_at")) or 0.0),
                 "LEASE_LOST", f"fencing or expiry mismatch for {tid}", 3)
        _require(not (status == "completed" and claim.get("wait") is not None),
                 "BLOCKED_AWAITING_ANSWER", "cannot complete while awaiting answer", 3)
        scope_v, contract_ok, ch_files, total_ch, pinned_base = "UNVERIFIED", False, [], 0, claim.get("base_oid") or ""
        if args.repo_dir:
            chk = local_check or verify_commit_in_repo(
                pathlib.Path(args.repo_dir).expanduser().resolve(), task, commit_oid,
                pinned_base_oid=claim.get("base_oid"), allow_gitlinks=bool(task.get("allow_gitlinks", False)))
            scope_v, contract_ok, ch_files, total_ch, reason, pinned_base = chk
            _require(not (status == "completed" and scope_v == "BLOCK"),
                     "VERIFY_BLOCKED", f"local completion check blocked: {reason}", 3)
        tkey = "completed_at" if status == "completed" else "released_at"
        new_c = dict(claim, state=("done" if status == "completed" else "released"),
                     used_pct=used_bp / 100.0, **{tkey: now_iso})
        new_c.pop("wait", None)
        res_obj: Dict[str, Any] = {
            "schema": TEAM_SCHEMA, "task_id": tid, "claim_id": claim_id, "epoch": int(epoch), "member_id": mid,
            "branch": str(claim["branch"]), "commit_oid": commit_oid, "status": status, "completed_at": now_iso,
            "used_pct": used_bp / 100.0, "scope_verdict": scope_v, "contract_ok": contract_ok,
            "changed_files": ch_files, "changed_files_total": total_ch, "summary": summary,
        }
        if pinned_base:
            res_obj["base_oid"] = pinned_base
        if telemetry is not None:
            res_obj["telemetry"] = telemetry
        if args.profile_sha256 is not None:
            res_obj["profile_sha256"] = args.profile_sha256
        updates: Dict[str, Optional[bytes]] = {
            f"claims/{tid}.json": _encode_json(new_c, bucket="claims", name=tid),
            f"results/{tid}.json": _encode_json(res_obj, bucket="results", name=tid),
        }
        su = _settle_member_usage(state, mid, used_bp, after_bp=after_bp)
        if su:
            updates[su[0]] = su[1]
        return (updates, {"result": res_obj})

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: complete {tid}")
    return {"ok": True, "tip": tip, **meta}


def cmd_review(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, reviewer, ref = _resolve_ctx(args.team_repo, args.member)
    tid, repo_dir = _check_id(args.task_id, "task_id"), pathlib.Path(args.repo_dir).expanduser().resolve()
    state = _load_state(git_dir, _fetch_tip_locked(git_dir, ref))
    task, res, claim = state["tasks"].get(tid), state["results"].get(tid), state["claims"].get(tid)
    _require(task and res and claim, "MISSING_RESULT", f"missing task, claim, or result for {tid}", 3)
    _require(res["claim_id"] == claim["claim_id"] and int(res["epoch"]) == int(claim["epoch"]),
             "FENCED", "result does not match current claim epoch", 3)
    commit_oid = str(res["commit_oid"])
    mech_v, contract_ok, ch_files, total_ch, mech_reason, base_oid = verify_commit_in_repo(
        repo_dir, task, commit_oid, pinned_base_oid=claim.get("base_oid") or res.get("base_oid"),
        allow_gitlinks=bool(task.get("allow_gitlinks", False)))
    acc_items = task.get("acceptance") or []
    if mech_v == "BLOCK":
        return {"ok": False, "error": "MECH_BLOCKED", "task_id": tid, "epoch": int(res["epoch"]),
                "commit_oid": commit_oid, "mech_verdict": mech_v, "mech_reason": mech_reason,
                "profile_status": "skipped", "checks": {it["id"]: "skipped" for it in acc_items}}
    profiles, prof_name = load_verify_profiles(git_dir), task.get("verify_profile")
    _require(not prof_name or prof_name in profiles, "PROFILE_UNKNOWN", f"local verify_profile missing: {prof_name}", 3)
    prof_cfg = profiles.get(prof_name) if prof_name else None
    for it in acc_items:
        _require(not it.get("check") or it["check"] in profiles,
                 "PROFILE_UNKNOWN", f"local check profile missing: {it.get('check')}", 3)
    rd = _git(None, ["diff", "--raw", "-z", "--no-renames", "--ignore-submodules=none", base_oid, commit_oid, "--"],
              work_tree=repo_dir, check=False)
    raw_parts = [p for p in rd.stdout.split(b"\x00") if p] if rd.returncode == 0 else []
    gpaths = (prof_cfg or {}).get("gate_paths") or []
    risk_reasons = diff_risk_reasons(repo_dir, base_oid, commit_oid, gpaths, raw_parts)
    needs_ack, diff_acked = bool(risk_reasons), bool(args.ack_diff and args.ack_diff == commit_oid)
    if needs_ack and not diff_acked:
        return {"ok": False, "error": "DIFF_ACK_REQUIRED", "task_id": tid, "commit_oid": commit_oid,
                "needs_human_diff_review": True, "risk_reasons": risk_reasons, "mech_verdict": mech_v}
    prof_res, checks = None, {it["id"]: "skipped" for it in acc_items}
    run_tests = bool(args.run_local_tests or prof_cfg or any(it.get("check") for it in acc_items))
    if run_tests and (prof_cfg or any(it.get("check") for it in acc_items)):
        created_wt = False
        with tempfile.TemporaryDirectory(prefix="swarm-rev-wt-") as wt_tmp:
            wt_p = pathlib.Path(wt_tmp) / "wt"
            try:
                _git(None, ["worktree", "add", "--detach", "--", str(wt_p), commit_oid],
                     work_tree=repo_dir, timeout_sec=DEFAULT_VERIFY_TIMEOUT_SEC, check=True)
                created_wt = True
                prof_res = run_verify_profile(prof_cfg, str(task["repo"]), wt_p) if prof_cfg else None
                for it in acc_items:
                    if it.get("check"):
                        checks[it["id"]] = run_verify_profile(profiles[it["check"]], str(task["repo"]), wt_p)["status"]
            finally:
                if created_wt:
                    _git(None, ["worktree", "remove", "--force", "--force", "--", str(wt_p)],
                         work_tree=repo_dir, timeout_sec=15.0, check=False)
    receipt = {
        "task_id": tid, "claim_id": res["claim_id"], "epoch": int(res["epoch"]), "commit_oid": commit_oid,
        "base_oid": base_oid, "reviewer": reviewer, "mech_verdict": mech_v, "mech_reason": mech_reason,
        "contract_ok": contract_ok, "changed_files": ch_files, "changed_files_total": total_ch,
        "profile": prof_name, "profile_status": prof_res["status"] if prof_res else "skipped",
        "profile_sha256": prof_res["profile_sha256"] if prof_res else None,
        "profile_tail": prof_res["tail"] if prof_res else "", "checks": checks,
        "needs_human_diff_review": needs_ack, "risk_reasons": risk_reasons, "diff_acked": diff_acked,
        "reviewed_at": _fmt_iso(_now_ts(args.now)),
    }
    _io.atomic_write_text_durable(str(review_receipt_path(git_dir, tid, int(res["epoch"]))),
                                  json.dumps(receipt, indent=2) + "\n", mode=0o600)
    return {"ok": True, "goal": task.get("goal"), "non_goals": task.get("non_goals"),
            "acceptance": acc_items, "telemetry": res.get("telemetry"), **receipt}


def cmd_verify(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, verifier, ref = _resolve_ctx(args.team_repo, args.verifier, key="verifier")
    tid, repo_dir = _check_id(args.task_id, "task_id"), pathlib.Path(args.repo_dir).expanduser().resolve()
    pre_tip = _fetch_tip_locked(git_dir, ref)
    pre_state = _load_state(git_dir, pre_tip)
    task, res, claim = pre_state["tasks"].get(tid), pre_state["results"].get(tid), pre_state["claims"].get(tid)
    _require(task and res and claim, "MISSING_RESULT", f"missing task, claim, or result for {tid}", 3)
    _require(res["claim_id"] == claim["claim_id"] and int(res["epoch"]) == int(claim["epoch"]),
             "FENCED", "result does not match current claim epoch", 3)
    _require(verifier != claim.get("member_id"), "SELF_VERIFY_FORBIDDEN", "cannot verify own result", 3)
    _require(args.verdict is None or verifier in _auth_reviewers(task),
             "UNAUTHORIZED_VERDICT", f"{verifier} cannot issue explicit verdict", 3)
    prev_v = pre_state["verdicts"].get(tid)
    if _verdict_matches(prev_v, res, commit_oid=str(res["commit_oid"]), require_pass=True):
        _require(args.verdict != "request_changes", "PASS_IMMUTABLE", "PASS verdict is immutable", 3)
        return {"ok": True, "tip": pre_tip, "verdict": prev_v, "idempotent": True}
    needs_explicit = bool(task.get("acceptance") or task.get("verify_profile"))
    _require(args.verdict is not None or not needs_explicit,
             "EXPLICIT_VERDICT_REQUIRED", "pass --verdict pass|request_changes")
    target_cid, target_ep, target_oid = str(res["claim_id"]), int(res["epoch"]), str(res["commit_oid"])
    attested = sorted({_check_id(x, "attest") for x in (args.attest or [])})
    checks_out, diff_acked = None, None
    if args.verdict == "request_changes":
        _require(args.reason and args.reason.strip(), "REASON_REQUIRED", "--reason required for request_changes")
        safe_reason = _check_clean_str(args.reason, "reason", max_len=1000)
        verdict, contract_ok, ch_files, total_ch, base_oid = (
            "REQUEST_CHANGES", bool(res.get("contract_ok")), list(res.get("changed_files") or []),
            int(res.get("changed_files_total") or 0), str(claim.get("base_oid") or res.get("base_oid") or ""),
        )
    elif res.get("status") != "completed":
        verdict, contract_ok, ch_files, total_ch, safe_reason, base_oid = (
            "BLOCK", False, [], 0, "result_not_completed", "")
    else:
        verdict, contract_ok, ch_files, total_ch, safe_reason, base_oid = verify_commit_in_repo(
            repo_dir, task, target_oid, pinned_base_oid=claim.get("base_oid") or res.get("base_oid"),
            allow_gitlinks=bool(task.get("allow_gitlinks", False)))
        if args.verdict == "pass" and verdict == "PASS" and needs_explicit:
            rr = _read_json_opt(review_receipt_path(git_dir, tid, target_ep))
            _require(rr and rr.get("claim_id") == target_cid and int(rr.get("epoch", -1)) == target_ep
                     and rr.get("commit_oid") == target_oid,
                     "REVIEW_REQUIRED", "run 'review' on this commit before verify --verdict pass", 3)
            _require(not rr.get("needs_human_diff_review") or rr.get("diff_acked"),
                     "DIFF_ACK_REQUIRED", "acknowledge risky diff via review --ack-diff first", 3)
            _require(not task.get("verify_profile") or rr.get("profile_status") == "pass",
                     "PROFILE_FAILED", f"verify_profile status is {rr.get('profile_status')}", 3)
            checks_out, diff_acked = dict(rr.get("checks") or {}), bool(rr.get("diff_acked"))
            for it in (task.get("acceptance") or []):
                aid, cst = it["id"], checks_out.get(it["id"])
                _require(cst != "fail", "CHECK_FAILED", f"acceptance {aid} failed; --attest cannot override", 3)
                _require(cst == "pass" or aid in attested, "ATTEST_REQUIRED", f"attest required for {aid}", 3)

    def _mutate(state: Dict[str, Any]) -> Tuple[Dict[str, Optional[bytes]], Dict[str, Any]]:
        if verdict == "REQUEST_CHANGES" or checks_out is not None:
            _require_v2_peers(state)
        cur_r, cur_c = state["results"].get(tid), state["claims"].get(tid)
        _require(cur_r and cur_c and cur_r.get("claim_id") == target_cid and int(cur_r["epoch"]) == target_ep
                 and cur_r.get("commit_oid") == target_oid and cur_c.get("claim_id") == target_cid,
                 "FENCED", "result changed during verification; rerun verify", 3)
        cur_v = state["verdicts"].get(tid)
        if _verdict_matches(cur_v, cur_r, commit_oid=target_oid, require_pass=True):
            _require(verdict != "REQUEST_CHANGES", "PASS_IMMUTABLE", "PASS verdict is immutable", 3)
            return ({}, {"verdict": cur_v, "idempotent": True})
        ver_obj: Dict[str, Any] = {
            "schema": TEAM_SCHEMA, "task_id": tid, "claim_id": target_cid, "epoch": target_ep,
            "commit_oid": target_oid, "verifier": verifier, "verdict": verdict, "contract_ok": contract_ok,
            "changed_files": ch_files, "changed_files_total": total_ch,
            "verified_at": _fmt_iso(_now_ts(args.now)), "reason": safe_reason,
        }
        if base_oid:
            ver_obj["base_oid"] = base_oid
        if checks_out is not None:
            ver_obj["checks"] = checks_out
        if attested:
            ver_obj["attested"] = attested
        if diff_acked is not None:
            ver_obj["diff_acked"] = diff_acked
        return ({f"verdicts/{tid}.json": _encode_json(ver_obj, bucket="verdicts", name=tid)}, {"verdict": ver_obj})

    tip, meta = _transact(git_dir, ref, _mutate, f"swarm-team: verify {tid}")
    return {"ok": meta["verdict"]["verdict"] in ("PASS", "REQUEST_CHANGES"), "tip": tip, **meta}


def cmd_status(args: argparse.Namespace) -> Dict[str, Any]:
    git_dir, _, _, ref = _resolve_ctx(args.team_repo)
    tip = _fetch_tip_locked(git_dir, ref) if args.sync else _local_tip(git_dir, ref)
    cache_stale = False if (args.sync or args.now is not None) else _is_sync_cache_stale(git_dir, ref, tip)
    state = _load_state(git_dir, tip)
    qstat = _build_quota_status(args.team_repo, sync=False, now_iso=args.now,
                                preloaded_state=state, cache_stale_override=cache_stale)
    hbs, hb_note = read_heartbeats(git_dir, state["claims"], sync=args.sync)
    return {
        "ok": True, "schema_version": "swarm-it.team-status.v1", "tip": tip, "team": state["team"],
        "local_withdrawn": _withdrawn_flag(git_dir).is_file(), "members": qstat["machines"],
        "tasks": sorted(state["tasks"].values(), key=lambda t: str(t["task_id"])),
        "claims": sorted(state["claims"].values(), key=lambda c: str(c["task_id"])),
        "results": sorted(state["results"].values(), key=lambda r: str(r["task_id"])),
        "verdicts": sorted(state["verdicts"].values(), key=lambda v: str(v["task_id"])),
        "qa": sorted(state["qa"].values(), key=lambda q: str(q["task_id"])),
        "heartbeats": hbs, "heartbeats_note": hb_note, "ignored_entries": state["ignored"],
    }


def _render_status_md(data: Dict[str, Any]) -> str:
    lines = [
        "# Swarm-It Team Status", "",
        f"- Tip: `{data.get('tip') or 'empty'}` | Local withdrawn: **`{data['local_withdrawn']}`** "
        f"| Heartbeats: `{data.get('heartbeats_note', 'missing')}`", "",
        "## Members", "| Member | Online | Blocked | Reason | Shared Rem | Repos |",
        "| :--- | :---: | :---: | :--- | ---: | :--- |",
    ]
    for m in data["members"]:
        dg = m["dispatch_gate"]
        lines.append(f"| `{m['id']}` | `{m['online']}` | `{dg['blocked']}` | `{dg['reason'] or 'ok'}` | "
                     f"{dg['remaining_pct']}% | `{','.join(m['metadata']['allowed_repos']) or '-'}` |")
    lines.extend(["", "## Tasks"])
    claims, verdicts = {c["task_id"]: c for c in data["claims"]}, {v["task_id"]: v for v in data["verdicts"]}
    hbs = {h["task_id"]: h for h in data.get("heartbeats") or []}
    for t in data["tasks"]:
        tid, c, v, hb = t["task_id"], claims.get(t["task_id"]), verdicts.get(t["task_id"]), hbs.get(t["task_id"])
        st = (f"blocked(qa#{c['wait']['qa_seq']})" if c and c.get("wait")
              else (f"{c['state']}({c['member_id']},e{c['epoch']})" if c else "open"))
        hb_s = f" hb=`{hb['phase']}`" if hb and not hb.get("stale") else ""
        lines.append(f"- `{tid}` [{t['repo']}] tier=`{t['tier']}` state=`{st}` "
                     f"verdict=`{v['verdict'] if v else '-'}`{hb_s}")
    return "\n".join(lines) + "\n"


def _render_review_md(data: Dict[str, Any]) -> str:
    if not data.get("ok"):
        return f"# Review Blocked ({data.get('error')})\n- Commit: `{data.get('commit_oid')}`\n"
    lines = [
        f"# Review: `{data['task_id']}` (epoch {data['epoch']})",
        f"- Commit: `{data['commit_oid']}` | Mech: `{data['mech_verdict']}` | Profile: `{data['profile_status']}`",
        f"- Goal: {data.get('goal') or '-'}",
    ]
    for it in data.get("acceptance") or []:
        lines.append(f"- [{data['checks'].get(it['id'], 'skipped')}] `{it['id']}`: {it['text']}")
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="swarm_it_team.py", description="Git-based opt-in team federation for swarm-it.")
    sub = p.add_subparsers(dest="cmd", required=True)
    req, flg, app = {"required": True}, {"action": "store_true"}, {"action": "append"}
    init_opts = (("--team-repo", {}), ("--member", req), ("--team-id", {"default": None}),
                 ("--ref", {"default": "main"}), ("--remote", {"default": None}),
                 ("--repo-map", app), ("--trusted-submitter", app))
    adv_opts = (
        ("--opt-in", flg), ("--authorized-paid", flg), ("--auto-quota", flg), ("--auto-pool", {}),
        ("--provider", {"default": None}), ("--model-tier", {"default": None, "choices": sorted(_MODEL_TIERS)}),
        ("--remaining-pct", {"type": float, "default": None}), ("--reserve-pct", {"type": float, "default": 10.0}),
        ("--max-contribution-pct", {"type": float, "required": True}), ("--contributed-pct", {"type": float}),
        ("--max-tasks", {"type": int, "default": DEFAULT_MAX_TASKS}),
        ("--max-concurrent", {"type": int, "default": DEFAULT_MAX_CONCURRENT}),
        ("--allowed-repo", {**app, "required": True}), ("--reset-at", {}),
        ("--ttl-min", {"type": int, "default": 360}), ("--now", {}),
    )
    specs = (
        ("init", "Initialize or join a Git team coordination repo.", init_opts),
        ("join", "One-step init + opt-in advertise (defaults prefix to team/).",
         (*init_opts, *adv_opts, ("--allowed-branch-prefix", app))),
        ("advertise", "Opt in and publish expiring shared quota offer.",
         (("--team-repo", {}), ("--member", {}), *adv_opts, ("--allowed-branch-prefix", {**app, "required": True}))),
        ("withdraw", "Immediately revoke shared availability.",
         (("--team-repo", {}), ("--member", {}),
          ("--in-flight", {"choices": ("keep", "release"), "default": "keep"}), ("--now", {}))),
        ("quota", "SWARM_IT_REMOTE_CLI quota adapter.",
         (("action", {"choices": ("status",)}), ("--team-repo", {}), ("--sync", flg), ("--no-sync", flg),
          ("--now", {}))),
        ("submit", "Submit immutable task(s) with DAG, scope, and optional alignment pack.", (
            ("--team-repo", {}), ("--submitter", {}), ("--tasks", {}), ("--task-id", {}), ("--repo", {}),
            ("--repo-dir", {}), ("--base-ref", {"default": "main"}), ("--branch-prefix", {"default": "team/"}),
            ("--write-scope", app), ("--depends-on", app), ("--tier", {"default": "T3"}),
            ("--priority", {"type": int, "default": 50}), ("--size", {"default": "M", "choices": ("S", "M", "L")}),
            ("--budget-pct", {"type": float}), ("--prefer", {}), ("--brief-path", {}),
            ("--max-diff-lines", {"type": int}), ("--summary", {}), ("--goal", {}), ("--acceptance", app),
            ("--non-goal", app), ("--verify-profile", {}), ("--reviewer", app), ("--now", {}),
        )),
        ("release", "Release an active claim owned by this member.",
         (("--team-repo", {}), ("--member", {}), ("--task-id", req), ("--claim-id", {}), ("--now", {}))),
        ("block", "Freeze active lease and ask an asynchronous question.", (
            ("--team-repo", {}), ("--member", {}), ("--task-id", req), ("--question", req),
            ("--option", app), ("--used-pct", {"type": float, "default": None}), ("--now", {}),
        )),
        ("answer", "Answer the latest blocked question for a task.", (
            ("--team-repo", {}), ("--member", {}), ("--task-id", req), ("--qa-seq", {"type": int, "default": None}),
            ("--reply", req), ("--now", {}),
        )),
        ("complete", "Submit fenced completion result and settle quota.", (
            ("--team-repo", {}), ("--member", {}), ("--task-id", req), ("--claim-id", {}), ("--epoch", {"type": int}),
            ("--commit", req), ("--used-pct", {"type": float, "default": None}),
            ("--status", {"choices": ("completed", "failed", "blocked"), "default": "completed"}),
            ("--repo-dir", {}), ("--summary", {}), ("--telemetry-json", {}), ("--profile-sha256", {}), ("--now", {}),
        )),
        ("review", "Read-only mechanical check + local allowlisted tests + receipt.", (
            ("--team-repo", {}), ("--member", {}), ("--task-id", req), ("--repo-dir", req),
            ("--run-local-tests", flg), ("--ack-diff", {}),
            ("--format", {"dest": "fmt", "choices": ("json", "md"), "default": "json"}), ("--now", {}),
        )),
        ("verify", "Independently verify result commit and record verdict.", (
            ("--team-repo", {}), ("--verifier", {}), ("--task-id", req), ("--repo-dir", req),
            ("--verdict", {"choices": ("pass", "request_changes"), "default": None}), ("--reason", {}),
            ("--attest", app), ("--format", {"dest": "fmt", "choices": ("json", "md"), "default": "json"}),
            ("--now", {}),
        )),
        ("status", "Show team coordination state.", (
            ("--team-repo", {}), ("--sync", flg),
            ("--format", {"dest": "fmt", "choices": ("json", "md"), "default": "json"}), ("--now", {}),
        )),
    )
    for name, help_txt, opts in specs:
        sp = sub.add_parser(name, help=help_txt)
        for flag, kw in opts:
            eff = dict(kw)
            if eff.get("action") == "append" and "default" not in eff:
                eff["default"] = []
            sp.add_argument(flag, **eff)
    p_cl = sub.add_parser("claim", help="CAS-claim a task or renew an existing lease.")
    p_cl.add_argument("--team-repo", default=None)
    p_cl.add_argument("--member", default=None)
    grp = p_cl.add_mutually_exclusive_group(required=True)
    grp.add_argument("--task-id", default=None)
    grp.add_argument("--next", action="store_true")
    p_cl.add_argument("--lease-sec", type=int, default=None)
    p_cl.add_argument("--base-oid", default=None)
    p_cl.add_argument("--repo-dir", default=None)
    p_cl.add_argument("--now", default=None)
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "quota":
            res = _build_quota_status(args.team_repo, sync=(args.sync and not args.no_sync),
                                      auto_sync=(not args.sync and not args.no_sync), now_iso=args.now)
            print(json.dumps(res, indent=2))
            return 0
        handlers = {
            "init": cmd_init, "join": cmd_join, "advertise": cmd_advertise, "withdraw": cmd_withdraw,
            "submit": cmd_submit, "claim": cmd_claim, "release": cmd_release, "block": cmd_block,
            "answer": cmd_answer, "complete": cmd_complete, "review": cmd_review, "verify": cmd_verify,
            "status": cmd_status,
        }
        res = handlers[args.cmd](args)
        if args.cmd == "status" and args.fmt == "md":
            print(_render_status_md(res), end="")
        elif args.cmd == "review" and args.fmt == "md":
            print(_render_review_md(res), end="")
        else:
            print(json.dumps(res, indent=2))
        return 0 if res.get("ok", True) else 3
    except TeamError as exc:
        print(json.dumps({"ok": False, "error": exc.code, "message": exc.message}), file=sys.stderr)
        return exc.exit_code
    except (ValueError, TimeoutError, OSError) as exc:
        print(json.dumps({"ok": False, "error": "RUNTIME_ERROR", "message": _sanitize_text(str(exc), 240)}),
              file=sys.stderr)
        return 4 if isinstance(exc, (TimeoutError, OSError)) else 2


if __name__ == "__main__":
    raise SystemExit(main())
