"""Missed-parallelism detection, DAG timing, and time-bottleneck hotspot localization."""

from __future__ import annotations

import collections
import math
import os
import pathlib
import re
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from .io_safety import cjk_boundary_redact, is_sensitive_filename, norm_rel_posix

SHARED_HOTSPOTS: Tuple[str, ...] = (
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    "cargo.lock",
    "poetry.lock",
    "uv.lock",
    "package.json",
    "pyproject.toml",
    "cargo.toml",
    "migrations",
    "router",
    "index.ts",
    "index.js",
)
_SKIP_SCAN_DIRS = frozenset(
    {
        ".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build",
        ".next", "target", ".pytest_cache", ".mypy_cache", ".tox", ".ruff_cache",
    }
)
_COMMIT_MARK = "@@@SWARM_IT_COMMIT@@@"

_SERIAL_RX = re.compile(r"^serialized_vs:([^(]+)\(([^)]*)\)")
_ISO_RX = re.compile(r"^isolated_vs:([^(]+)\(([^)]*)\)")
_LIGHT_CATS = frozenset(
    {
        "lean_grade",
        "micro_qa",
        "cold_review",
        "async_pack_review",
        "cloud_batch_pack",
        "research_or_audit",
    }
)
_BUILD_CATS = frozenset({"heavy_build", "browser_ui"})


def _pct(sorted_vals: Sequence[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * (p / 100.0)
    lo, hi = int(math.floor(pos)), int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def _norm(raw: str) -> str:
    s = str(raw).strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    return s.rstrip("/")


def _scopes_overlap(a_raw: str, b_raw: str) -> bool:
    a, b = _norm(a_raw), _norm(b_raw)
    if not a or not b:
        return False
    ab = a[:-3] if a.endswith("/**") else (a[:-2] if a.endswith("/*") else a)
    bb = b[:-3] if b.endswith("/**") else (b[:-2] if b.endswith("/*") else b)
    if ab == bb:
        return True
    if ab.startswith("repo:") and bb.startswith("repo:") and ab.split("/", 1)[0] != bb.split("/", 1)[0]:
        return False
    return ab.startswith(bb + "/") or bb.startswith(ab + "/")


def _has_pair_overlap(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    if set(a.get("verify_locks") or []) & set(b.get("verify_locks") or []):
        return True
    if a.get("human_review_group") and a.get("human_review_group") == b.get("human_review_group"):
        if min(int(a.get("human_review_cap", 1)), int(b.get("human_review_cap", 1))) <= 1:
            return True
    wa, wb = list(a.get("write_scope") or []), list(b.get("write_scope") or [])
    ra, rb = list(a.get("read_scope") or []), list(b.get("read_scope") or [])
    if any(_scopes_overlap(x, y) for x in wa for y in wb):
        return True
    if not a.get("allow_stale_read") and any(_scopes_overlap(x, y) for x in ra for y in wb):
        return True
    if not b.get("allow_stale_read") and any(_scopes_overlap(x, y) for x in rb for y in wa):
        return True
    return False


def _solve_dag(
    by_id: Dict[str, Dict[str, Any]],
    edges: Dict[str, List[Tuple[str, str]]],
    *,
    dur_override: Optional[Dict[str, float]] = None,
    skip_edges: Optional[Set[Tuple[str, str]]] = None,
) -> Tuple[float, Dict[str, Dict[str, Any]], List[str]]:
    skip = skip_edges or set()
    memo: Dict[str, Tuple[float, float, Optional[str], str]] = {}
    visiting: Set[str] = set()

    def _visit(tid: str) -> Tuple[float, float, Optional[str], str]:
        if tid in memo:
            return memo[tid]
        visiting.add(tid)
        own = float(dur_override[tid]) if (dur_override and tid in dur_override) else float(
            by_id[tid].get("p90_min") or 0.0
        )
        best_s, best_u, best_k = 0.0, None, "root"
        for u, kind in edges.get(tid, ()):
            if u not in by_id or u in visiting or (tid, u) in skip:
                continue
            _, u_eft, _, _ = _visit(u)
            if u_eft > best_s or (u_eft == best_s and best_u is not None and (kind == "dep" and best_k != "dep")):
                best_s, best_u, best_k = u_eft, u, kind
        visiting.discard(tid)
        memo[tid] = (round(best_s, 3), round(best_s + own, 3), best_u, best_k)
        return memo[tid]

    for tid in sorted(by_id):
        _visit(tid)
    makespan = max((v[1] for v in memo.values()), default=0.0)
    lft: Dict[str, float] = {tid: makespan for tid in by_id}
    order = sorted(by_id, key=lambda t: memo[t][1], reverse=True)
    for tid in order:
        own = float(dur_override[tid]) if (dur_override and tid in dur_override) else float(
            by_id[tid].get("p90_min") or 0.0
        )
        lst = max(0.0, lft[tid] - own)
        for u, _ in edges.get(tid, ()):
            if u in by_id and (tid, u) not in skip:
                lft[u] = min(lft[u], lst)

    cp_ids: List[str] = []
    if by_id:
        cur: Optional[str] = max(sorted(by_id), key=lambda t: (memo[t][1], memo[t][0], t))
        seen: Set[str] = set()
        while cur and cur not in seen:
            seen.add(cur)
            cp_ids.append(cur)
            cur = memo[cur][2]
        cp_ids.reverse()

    info: Dict[str, Dict[str, Any]] = {}
    for tid in by_id:
        est, eft, pred, pkind = memo[tid]
        own = float(dur_override[tid]) if (dur_override and tid in dur_override) else float(
            by_id[tid].get("p90_min") or 0.0
        )
        slack = round(max(0.0, lft[tid] - eft), 2)
        info[tid] = {
            "est": round(est, 2),
            "eft": round(eft, 2),
            "own": round(own, 2),
            "pred": pred,
            "pred_kind": pkind,
            "slack": slack,
            "on_cp": slack <= 1e-3,
        }
    return (round(makespan, 2), info, cp_ids)


def _unlock_action_for(reason: str, is_read_only: bool) -> str:
    low = reason.lower()
    if "read_write_hazard" in low:
        return "allow_stale_read" if is_read_only else "pin_snapshot_or_split_scope"
    if "shared_verify_lock" in low:
        return "split_verify_lock"
    if "shared_human_review" in low:
        return "split_review_group"
    return "split_write_scope"


def _collect_hotspots(
    rows: Sequence[Dict[str, Any]],
    raw_by_id: Dict[str, Dict[str, Any]],
    static_warnings: Sequence[Dict[str, Any]],
    hit_fn: Any,
    edges_full: Dict[str, List[Tuple[str, str]]],
    by_id: Dict[str, Dict[str, Any]],
    base_makespan: float,
    cp_set: Set[str],
    serial_pairs: Sequence[Tuple[str, str, str]],
) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    static_names = [str(w.get("hotspot") or "") for w in static_warnings]
    for w in static_warnings:
        entries.append(
            {
                "hotspot": str(w.get("hotspot") or ""),
                "kind": "manifest",
                "tasks": sorted(set(w.get("tasks") or [])),
                "action": str(w.get("action") or "serialize_merge"),
            }
        )
    by_path: Dict[str, Set[str]] = {}
    by_lock: Dict[str, Set[str]] = {}
    by_rev: Dict[str, Set[str]] = {}
    for r in rows:
        tid = str(r["id"])
        rt = raw_by_id.get(tid, r)
        for wp in (r.get("write_scope") or []):
            nw = _norm(wp)
            if nw and nw != ".":
                by_path.setdefault(nw, set()).add(tid)
        for lk in (rt.get("verify_locks") or []):
            by_lock.setdefault(str(lk), set()).add(tid)
        rg = rt.get("human_review_group")
        if rg:
            by_rev.setdefault(str(rg), set()).add(tid)
    for path, tids in sorted(by_path.items()):
        if len(tids) < 2 or any(hit_fn(path, sn) for sn in static_names if sn):
            continue
        is_dir = any(
            str(wp).replace("\\", "/").endswith("/") and _norm(wp) == path
            for tid in tids for wp in (by_id[tid].get("write_scope") or [])
        )
        entries.append(
            {
                "hotspot": path,
                "kind": "dir_write" if is_dir else "file_write",
                "tasks": sorted(tids),
                "action": "narrow_scope_to_files" if is_dir else "split_write_scope",
            }
        )
    for lk, tids in sorted(by_lock.items()):
        if len(tids) >= 2:
            entries.append(
                {"hotspot": f"lock:{lk}", "kind": "verify_lock", "tasks": sorted(tids), "action": "split_verify_lock"}
            )
    for rg, tids in sorted(by_rev.items()):
        if len(tids) >= 2:
            entries.append(
                {
                    "hotspot": f"review:{rg}",
                    "kind": "review_group",
                    "tasks": sorted(tids),
                    "action": "split_review_group",
                }
            )

    out: List[Dict[str, Any]] = []
    for e in entries:
        tset = set(e["tasks"])
        hs_edges = {(tid, u) for tid, u, rsn in serial_pairs if tid in tset and u in tset and (
            e["kind"] in ("manifest", "file_write", "dir_write")
            and any(_scopes_overlap(wp, e["hotspot"]) or hit_fn(wp, e["hotspot"]) for wp in (
                (by_id[tid].get("write_scope") or []) + (raw_by_id.get(tid, {}).get("read_scope") or [])
            ))
            or (e["kind"] == "verify_lock" and e["hotspot"][5:] in rsn)
            or (e["kind"] == "review_group" and e["hotspot"][7:] in rsn)
        )}
        blockers = {u for _, u in hs_edges}
        chain_wait = round(sum(float(by_id[u].get("p90_min") or 0.0) for u in blockers), 1)
        if hs_edges:
            alt_ms, _, _ = _solve_dag(by_id, edges_full, skip_edges=hs_edges)
            cp_saved = round(max(0.0, base_makespan - alt_ms), 1)
        else:
            cp_saved = 0.0
        out.append(
            {
                **e,
                "task_count": len(e["tasks"]),
                "serial_wait_min": chain_wait,
                "makespan_saved_min": cp_saved,
                "on_critical_path": cp_saved > 0.0 or (len(tset & cp_set) >= 2),
            }
        )
    out.sort(key=lambda x: (-int(x["on_critical_path"]), -x["makespan_saved_min"], -x["serial_wait_min"], x["hotspot"]))
    return out


def annotate_plan(
    plan: Dict[str, Any],
    tasks: Optional[Sequence[Dict[str, Any]]] = None,
    *,
    hit_fn: Optional[Any] = None,
) -> None:
    """Attach serialized_after, DAG timing, missed_parallelism, and bottlenecks to plan."""
    rows = list(plan.get("execution_plan") or [])
    by_id = {str(r["id"]): r for r in rows}
    raw_by_id = {str(t.get("id") or ""): t for t in (tasks or ())}
    if hit_fn is None:
        hit_fn = lambda wp, hs: _scopes_overlap(wp, hs) or _norm(wp).rsplit("/", 1)[-1].lower() == hs.lower()

    serial_pairs: List[Tuple[str, str, str]] = []
    iso_tasks: Set[str] = set()
    edges_full: Dict[str, List[Tuple[str, str]]] = {}
    edges_dep: Dict[str, List[Tuple[str, str]]] = {}
    for r in rows:
        tid = str(r["id"])
        ser_deps: Dict[str, str] = {}
        for note in (r.get("conflict_notes") or []):
            s = str(note)
            m = _SERIAL_RX.match(s)
            if m and m.group(1) in by_id:
                ser_deps[m.group(1)] = m.group(2)
            elif _ISO_RX.match(s):
                iso_tasks.add(tid)
        r["serialized_after"] = sorted(ser_deps)
        dep_list = [u for u in (r.get("depends_on") or []) if u in by_id]
        edges_dep[tid] = [(u, "dep") for u in dep_list]
        full = [(u, "dep") for u in dep_list]
        for u in r["serialized_after"]:
            serial_pairs.append((tid, u, ser_deps[u]))
            if u not in dep_list:
                full.append((u, "conflict"))
        edges_full[tid] = full

    if not rows:
        plan["schedule_metrics"] = {
            "sequential_p90_min": 0.0,
            "wave_barrier_p90_min": 0.0,
            "dag_only_p90_min": 0.0,
            "makespan_p90_min": 0.0,
            "independent_floor_p90_min": 0.0,
            "speedup_vs_sequential": 1.0,
            "barrier_waste_min": 0.0,
            "conflict_overhead_min": 0.0,
            "peak_parallelism": 0,
        }
        plan["missed_parallelism"] = {
            "status": "max_parallel",
            "releasable_concurrency": 0,
            "estimated_savable_min": 0.0,
            "items": [],
        }
        plan["bottlenecks"] = {
            "duration_distribution": {"count": 0, "sum_p90_min": 0.0, "p50_min": 0.0, "p90_min": 0.0, "max_min": 0.0},
            "critical_path_tasks": [],
            "hotspots": [],
            "ranked_bottlenecks": [],
            "top_bottleneck": None,
            "host_throttle_note": None,
        }
        if isinstance(plan.get("summary"), dict):
            plan["summary"]["conflict_serialized_tasks"] = 0
        return

    makespan, sched, cp_ids = _solve_dag(by_id, edges_full)
    dag_ms, _, _ = _solve_dag(by_id, edges_dep)
    cp_set = set(cp_ids)
    plan["estimated_critical_path_p90_min"] = round(
        max(float(plan.get("estimated_critical_path_p90_min") or 0.0), makespan), 1
    )
    eff_ms = max(makespan, float(plan["estimated_critical_path_p90_min"]))

    p90s = sorted(float(r.get("p90_min") or 0.0) for r in rows)
    seq_ms = round(sum(p90s), 1)
    ind_floor = round(max(p90s), 1)
    by_wave: Dict[int, List[Dict[str, Any]]] = {}
    for r in rows:
        info = sched[str(r["id"])]
        r["earliest_start_min"] = info["est"]
        r["earliest_finish_min"] = info["eft"]
        r["slack_min"] = info["slack"]
        r["on_critical_path"] = str(r["id"]) in cp_set
        r["share_of_makespan_pct"] = round((info["own"] / eff_ms) * 100.0, 1) if eff_ms > 0 else 0.0
        by_wave.setdefault(int(r.get("wave", 0)), []).append(r)

    wave_end: Dict[int, float] = {}
    wave_barrier_ms = 0.0
    for w in sorted(by_wave):
        w_rows = by_wave[w]
        w_ids = {str(x["id"]) for x in w_rows}
        w_sub_by = {str(x["id"]): x for x in w_rows}
        w_sub_edges = {
            str(x["id"]): [(u, "conflict") for u in (x.get("serialized_after") or []) if u in w_ids]
            for x in w_rows
        }
        w_dur, _, _ = _solve_dag(w_sub_by, w_sub_edges)
        wave_barrier_ms += w_dur
        wave_end[w] = max(sched[str(x["id"])]["eft"] for x in w_rows)

    points = sorted({info["est"] for info in sched.values()})
    peak_par = max(
        (sum(1 for info in sched.values() if info["est"] <= pt < info["eft"]) for pt in points),
        default=len(rows),
    )

    # Missed parallelism detection
    items: List[Dict[str, Any]] = []
    for tid, u, rsn in serial_pairs:
        rt = raw_by_id.get(tid, by_id[tid])
        alt_ms, alt_sched, _ = _solve_dag(by_id, edges_full, skip_edges={(tid, u)})
        wait_m = round(max(0.0, sched[tid]["est"] - alt_sched[tid]["est"]), 1)
        items.append(
            {
                "kind": "conflict_serialized",
                "task": tid,
                "blocked_by": [u],
                "reason": rsn,
                "unlock_action": _unlock_action_for(rsn, bool(rt.get("read_only"))),
                "wait_min": wait_m,
                "makespan_saved_min": round(max(0.0, makespan - alt_ms), 1),
                "on_critical_path": tid in cp_set and u in cp_set,
            }
        )

    for r in rows:
        tid = str(r["id"])
        rt = raw_by_id.get(tid, r)
        for u in (r.get("depends_on") or []):
            if u not in by_id or rt.get("hard_dep") or rt.get("data_dep"):
                continue
            ut = raw_by_id.get(u, by_id[u])
            if _has_pair_overlap(rt, ut):
                continue
            r_ws, u_ws = list(rt.get("write_scope") or []), list(ut.get("write_scope") or [])
            r_rs = list(rt.get("read_scope") or [])
            if rt.get("read_only") and not r_rs and str(ut.get("category") or "") in _BUILD_CATS:
                continue
            if not ((r_ws and u_ws) or (r_rs and u_ws)):
                continue
            alt_ms, alt_sched, _ = _solve_dag(by_id, edges_full, skip_edges={(tid, u)})
            items.append(
                {
                    "kind": "disjoint_dep_candidate",
                    "task": tid,
                    "blocked_by": [u],
                    "reason": "disjoint_scope_dep",
                    "unlock_action": "verify_and_drop_dep_if_independent",
                    "wait_min": round(max(0.0, sched[tid]["est"] - alt_sched[tid]["est"]), 1),
                    "makespan_saved_min": round(max(0.0, makespan - alt_ms), 1),
                    "on_critical_path": tid in cp_set and u in cp_set,
                }
            )

        w_idx = int(r.get("wave", 0))
        if w_idx >= 1:
            prev_end = max((v for wk, v in wave_end.items() if wk < w_idx), default=0.0)
            gap = round(prev_end - sched[tid]["est"], 1)
            if gap >= 1.0:
                items.append(
                    {
                        "kind": "wave_barrier_delay",
                        "task": tid,
                        "blocked_by": [f"wave:{w_idx - 1}"],
                        "reason": f"coarse_wave_barrier:{gap}m",
                        "unlock_action": "release_on_dep_done",
                        "wait_min": gap,
                        "makespan_saved_min": 0.0,
                        "on_critical_path": False,
                    }
                )

        if not rt.get("read_only") and not (r.get("write_scope") or []):
            items.append(
                {
                    "kind": "missing_write_scope",
                    "task": tid,
                    "blocked_by": [],
                    "reason": "unannotated_write_scope",
                    "unlock_action": "annotate_file_level_write_scope",
                    "wait_min": 0.0,
                    "makespan_saved_min": 0.0,
                    "on_critical_path": tid in cp_set,
                }
            )
        has_dir = any(str(wp).replace("\\", "/").endswith("/") for wp in (r.get("write_scope") or []))
        if has_dir and (r["serialized_after"] or tid in iso_tasks):
            items.append(
                {
                    "kind": "coarse_dir_scope",
                    "task": tid,
                    "blocked_by": list(r["serialized_after"]),
                    "reason": "dir_level_scope_overlap",
                    "unlock_action": "narrow_scope_to_files",
                    "wait_min": 0.0,
                    "makespan_saved_min": 0.0,
                    "on_critical_path": tid in cp_set,
                }
            )
        cat = str(r.get("category") or "")
        if cat in _LIGHT_CATS and r.get("workload_class") == "code_edit":
            items.append(
                {
                    "kind": "workload_misclass_risk",
                    "task": tid,
                    "blocked_by": [],
                    "reason": f"{cat}_classified_as_code_edit",
                    "unlock_action": "mark_read_only_or_remote_offload",
                    "wait_min": 0.0,
                    "makespan_saved_min": 0.0,
                    "on_critical_path": False,
                }
            )
        if any("deferred_by_host_capacity" in str(n) for n in (r.get("conflict_notes") or [])):
            items.append(
                {
                    "kind": "host_capacity_deferred",
                    "task": tid,
                    "blocked_by": ["host_capacity"],
                    "reason": "local_headroom_exhausted",
                    "unlock_action": "offload_remote_or_wait_headroom",
                    "wait_min": 0.0,
                    "makespan_saved_min": 0.0,
                    "on_critical_path": tid in cp_set,
                }
            )

    items.sort(key=lambda x: (-x["makespan_saved_min"], -x["wait_min"], x["kind"], x["task"]))
    unlockable_tasks = {
        x["task"] for x in items if x["kind"] in ("conflict_serialized", "disjoint_dep_candidate")
    }
    savable_est = round(max(0.0, makespan - min(dag_ms, makespan)), 1)
    for x in items:
        if x["kind"] == "disjoint_dep_candidate" and x["makespan_saved_min"] > savable_est:
            savable_est = x["makespan_saved_min"]

    hotspots = _collect_hotspots(
        rows, raw_by_id, plan.get("shared_hotspot_warnings") or [], hit_fn,
        edges_full, by_id, makespan, cp_set, serial_pairs,
    )
    cp_chain = [
        {
            "id": tid,
            "p90_min": sched[tid]["own"],
            "start_min": sched[tid]["est"],
            "finish_min": sched[tid]["eft"],
            "edge_from_prev": "root" if idx == 0 else sched[tid]["pred_kind"],
            "share_of_makespan_pct": round((sched[tid]["own"] / eff_ms) * 100.0, 1) if eff_ms > 0 else 0.0,
        }
        for idx, tid in enumerate(cp_ids)
    ]

    p50_plan = round(_pct(p90s, 50.0), 1)
    tail_tasks = [
        {"id": str(r["id"]), "p90_min": float(r.get("p90_min") or 0.0), "tail_ratio": float(r.get("tail_ratio") or 1.0)}
        for r in rows
        if float(r.get("tail_ratio") or 1.0) >= 2.5
        or float(r.get("p90_min") or 0.0) >= 45.0
        or (len(rows) >= 3 and float(r.get("p90_min") or 0.0) >= max(10.0, 2.0 * p50_plan))
    ]
    tail_tasks.sort(key=lambda x: (-x["p90_min"], x["id"]))

    ranked: List[Dict[str, Any]] = []
    for tid in cp_ids:
        own = sched[tid]["own"]
        if len(rows) == 1:
            ranked.append(
                {
                    "id": tid,
                    "kind": "single_task_floor",
                    "share_of_makespan_pct": 100.0,
                    "makespan_saved_min": 0.0,
                    "action": "none_single_task",
                }
            )
            continue
        alt_ms, _, _ = _solve_dag(by_id, edges_full, dur_override={tid: own * 0.5})
        ranked.append(
            {
                "id": tid,
                "kind": "critical_tail_task",
                "share_of_makespan_pct": round((own / eff_ms) * 100.0, 1) if eff_ms > 0 else 0.0,
                "makespan_saved_min": round(max(0.0, makespan - alt_ms), 1),
                "action": "split_or_accelerate_task",
            }
        )
    for hs in hotspots:
        if hs["makespan_saved_min"] > 0.0:
            ranked.append(
                {
                    "id": hs["hotspot"],
                    "kind": f"hotspot_{hs['kind']}",
                    "share_of_makespan_pct": round((hs["serial_wait_min"] / eff_ms) * 100.0, 1) if eff_ms > 0 else 0.0,
                    "makespan_saved_min": hs["makespan_saved_min"],
                    "action": hs["action"],
                }
            )
    for it in items:
        if it["kind"] == "disjoint_dep_candidate" and it["makespan_saved_min"] > 0.0:
            ranked.append(
                {
                    "id": f"{it['blocked_by'][0]}->{it['task']}",
                    "kind": "disjoint_dep_candidate",
                    "share_of_makespan_pct": round((it["wait_min"] / eff_ms) * 100.0, 1) if eff_ms > 0 else 0.0,
                    "makespan_saved_min": it["makespan_saved_min"],
                    "action": it["unlock_action"],
                }
            )
    ranked.sort(key=lambda x: (-x["makespan_saved_min"], -x["share_of_makespan_pct"], x["id"]))

    hc = plan.get("host_capacity") or {}
    sm = plan.get("summary") or {}
    deferred_host = [it["task"] for it in items if it["kind"] == "host_capacity_deferred"]
    throttle_note: Optional[str] = None
    if deferred_host:
        pressure = str(hc.get("pressure_level") or "unknown")
        remote_ok = sum(
            1 for r in rows
            if raw_by_id.get(str(r["id"]), r).get("read_only") or r.get("workload_class") == "remote_offload"
        )
        if int(sm.get("p0_burst", 0)) == 0 and pressure in ("high", "critical"):
            lead = f"Host pressure '{pressure}' gated local P0-BURST to 0 ({len(deferred_host)} deferred)"
        else:
            lead = f"Host capacity deferred {len(deferred_host)}/{len(rows)} tasks (pressure '{pressure}')"
        throttle_note = f"{lead}; {remote_ok}/{len(rows)} tasks are read-only/remote-offload eligible."

    plan["schedule_metrics"] = {
        "sequential_p90_min": seq_ms,
        "wave_barrier_p90_min": round(wave_barrier_ms, 1),
        "dag_only_p90_min": round(dag_ms, 1),
        "makespan_p90_min": round(makespan, 1),
        "independent_floor_p90_min": ind_floor,
        "speedup_vs_sequential": round(seq_ms / makespan, 2) if makespan > 0 else 1.0,
        "barrier_waste_min": round(max(0.0, wave_barrier_ms - makespan), 1),
        "conflict_overhead_min": round(max(0.0, makespan - dag_ms), 1),
        "peak_parallelism": peak_par,
    }
    plan["missed_parallelism"] = {
        "status": "max_parallel" if not items else "missed_parallelism_found",
        "releasable_concurrency": len(unlockable_tasks),
        "estimated_savable_min": savable_est,
        "items": items,
    }
    plan["bottlenecks"] = {
        "duration_distribution": {
            "count": len(p90s),
            "sum_p90_min": seq_ms,
            "p50_min": p50_plan,
            "p90_min": round(_pct(p90s, 90.0), 1),
            "max_min": ind_floor,
            "tail_tasks": tail_tasks,
        },
        "critical_path_tasks": cp_chain,
        "hotspots": hotspots,
        "ranked_bottlenecks": ranked[:8],
        "top_bottleneck": ranked[0] if ranked else None,
        "host_throttle_note": throttle_note,
    }
    if isinstance(plan.get("summary"), dict):
        plan["summary"]["conflict_serialized_tasks"] = sum(1 for r in rows if r.get("serialized_after"))
        plan["summary"]["missed_parallelism_items"] = len(items)


def render_audit_md(plan: Dict[str, Any]) -> List[str]:
    """Render concise Missed Parallelism and Time Bottlenecks Markdown sections."""
    out: List[str] = []
    sm = plan.get("schedule_metrics") or {}
    mp = plan.get("missed_parallelism") or {}
    bn = plan.get("bottlenecks") or {}
    if mp:
        out.extend(
            [
                "",
                "## Missed Parallelism",
                f"- Makespan P90: seq **{sm.get('sequential_p90_min', 0.0)}m** -> "
                f"plan **{sm.get('makespan_p90_min', 0.0)}m** "
                f"(**{sm.get('speedup_vs_sequential', 1.0)}x**, DAG-only **{sm.get('dag_only_p90_min', 0.0)}m**, "
                f"barrier waste **{sm.get('barrier_waste_min', 0.0)}m**, "
                f"conflict overhead **{sm.get('conflict_overhead_min', 0.0)}m**)",
                f"- Status: `{mp.get('status', 'max_parallel')}` | "
                f"Releasable concurrency: **+{mp.get('releasable_concurrency', 0)}** | "
                f"Est. savable: **{mp.get('estimated_savable_min', 0.0)}m**",
            ]
        )
        shown = [it for it in (mp.get("items") or []) if it["kind"] != "host_capacity_deferred"]
        deferred = [it["task"] for it in (mp.get("items") or []) if it["kind"] == "host_capacity_deferred"]
        for it in shown[:8]:
            blk = ",".join(it.get("blocked_by") or []) or "-"
            out.append(
                f"- `{it['kind']}` `{it['task']}` (vs `{blk}`, {it['reason']}): "
                f"wait `{it['wait_min']}m`, CP saved `{it['makespan_saved_min']}m` -> `{it['unlock_action']}`"
            )
        if deferred:
            out.append(
                f"- `host_capacity_deferred` ({len(deferred)} tasks: "
                f"{', '.join(f'`{t}`' for t in deferred[:5])}) -> `offload_remote_or_wait_headroom`"
            )
    if bn and bn.get("critical_path_tasks"):
        dd = bn.get("duration_distribution") or {}
        chain = " -> ".join(
            f"`{c['id']}`({c['p90_min']}m)" for c in bn["critical_path_tasks"]
        )
        out.extend(
            [
                "",
                "## Time Bottlenecks & Hotspots",
                f"- Duration P50/P90/Max: **{dd.get('p50_min', 0.0)}m** / "
                f"**{dd.get('p90_min', 0.0)}m** / **{dd.get('max_min', 0.0)}m**",
                f"- Critical path: {chain}",
            ]
        )
        top = bn.get("top_bottleneck")
        if top:
            out.append(
                f"- #1 Bottleneck: `{top['id']}` (`{top['kind']}`, "
                f"{top['share_of_makespan_pct']}% of makespan, "
                f"savable **{top['makespan_saved_min']}m**) -> `{top['action']}`"
            )
        for hs in (bn.get("hotspots") or [])[:5]:
            out.append(
                f"- Hotspot `{hs['hotspot']}` (`{hs['kind']}`, {hs['task_count']} tasks, "
                f"chain wait `{hs['serial_wait_min']}m`, CP saved `{hs['makespan_saved_min']}m`) -> `{hs['action']}`"
            )
        if bn.get("host_throttle_note"):
            out.append(f"- Host throttle: {bn['host_throttle_note']}")
    return out


def _is_safe_scan_rel(rel: str) -> Optional[str]:
    norm = norm_rel_posix(str(rel).strip())
    if not norm or norm.startswith(("/", "../")) or norm == "..":
        return None
    parts = [p for p in norm.split("/") if p]
    if not parts:
        return None
    for seg in parts:
        if seg in _SKIP_SCAN_DIRS or is_sensitive_filename(seg.lower()):
            return None
    return "/".join(parts)


def _is_static_hotspot(rel: str) -> bool:
    low = rel.lower()
    base = low.rsplit("/", 1)[-1]
    stem = base.rsplit(".", 1)[0]
    for hs in SHARED_HOTSPOTS:
        if base == hs or (hs == "router" and stem in ("router", "routes")):
            return True
        if f"/{hs}/" in f"/{low}/" or low.startswith(hs + "/"):
            return True
    return False


def _run_git_ro(root: pathlib.Path, args: Sequence[str], timeout: float = 2.5) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(root), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        check=False,
    )


def _collect_shallow_files(root: pathlib.Path, limit: int = 500) -> List[str]:
    found: List[str] = []
    try:
        entries = sorted(root.iterdir(), key=lambda p: p.name)
    except OSError:
        return []
    for entry in entries:
        if entry.is_symlink() or entry.name in _SKIP_SCAN_DIRS or is_sensitive_filename(entry.name.lower()):
            continue
        if entry.is_file():
            safe = _is_safe_scan_rel(entry.name)
            if safe:
                found.append(safe)
        elif entry.is_dir():
            try:
                children = sorted(entry.iterdir(), key=lambda p: p.name)
            except OSError:
                continue
            for ch in children:
                if ch.is_symlink() or ch.name in _SKIP_SCAN_DIRS or is_sensitive_filename(ch.name.lower()):
                    continue
                if ch.is_file():
                    safe = _is_safe_scan_rel(f"{entry.name}/{ch.name}")
                    if safe:
                        found.append(safe)
                elif ch.is_dir():
                    safe = _is_safe_scan_rel(f"{entry.name}/{ch.name}/.keep")
                    if safe:
                        found.append(f"{entry.name}/{ch.name}")
                if len(found) >= limit:
                    return found
        if len(found) >= limit:
            break
    return found


def _parse_commit_files(raw: str) -> List[List[str]]:
    commits: List[List[str]] = []
    cur: Set[str] = set()
    started = False
    for line in raw.splitlines():
        if line.strip() == _COMMIT_MARK:
            if started:
                commits.append(sorted(cur))
            cur = set()
            started = True
            continue
        if not started:
            continue
        safe = _is_safe_scan_rel(line)
        if safe:
            cur.add(safe)
    if started:
        commits.append(sorted(cur))
    return commits


def _bucket_lane(rel: str, drill_top: Optional[str]) -> str:
    if "/" not in rel:
        return "(root)/"
    top, rest = rel.split("/", 1)
    if drill_top and top == drill_top and "/" in rest:
        sub = rest.split("/", 1)[0]
        return f"{top}/{sub}/"
    return f"{top}/"


def _shorten_path(path: str, width: int = 34) -> str:
    if len(path) <= width:
        return path
    parts = path.split("/")
    if len(parts) >= 3:
        tail = "/".join(parts[-2:])
        cand = f".../{tail}"
        if len(cand) <= width:
            return cand
    return "..." + path[-(width - 3):]


def _bar(val: int, peak: int, width: int = 10) -> str:
    if peak <= 0 or val <= 0:
        return "\u2591" * width
    filled = max(1, min(width, int(round((val / float(peak)) * width))))
    return "\u2588" * filled + "\u2591" * (width - filled)


def scan_repo_parallel(
    repo_root: str,
    *,
    capacity: Optional[Dict[str, Any]] = None,
    max_commits: int = 40,
    mode: str = "speed",
    max_hotspots: int = 5,
    max_lanes: int = 6,
    harvest_info: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Read-only zero-config git repo scan for hotspots, disjoint lanes, and host parallelism."""
    t0 = time.monotonic()
    root = pathlib.Path(repo_root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        raise ValueError(f"repo path not found or not a directory: {cjk_boundary_redact(root.name or '.')}")

    repo_label = cjk_boundary_redact(root.name or "repo")
    status = "ok"
    commits: List[List[str]] = []
    tracked_files: List[str] = []

    try:
        top_proc = _run_git_ro(root, ["rev-parse", "--show-toplevel"])
    except (OSError, subprocess.TimeoutExpired):
        top_proc = None

    is_git = top_proc is not None and top_proc.returncode == 0
    if is_git:
        try:
            log_proc = _run_git_ro(
                root,
                ["log", f"-n{max(1, int(max_commits))}", "--name-only", f"--pretty=format:{_COMMIT_MARK}"],
            )
            if log_proc.returncode == 0:
                commits = _parse_commit_files(log_proc.stdout)
                if not commits:
                    status = "empty_repo"
            else:
                status = "empty_repo"
            ls_proc = _run_git_ro(root, ["ls-files", "-z"])
            if ls_proc.returncode == 0:
                tracked_files = sorted(
                    {s for raw in ls_proc.stdout.split("\0") if (s := _is_safe_scan_rel(raw))}
                )
        except (OSError, subprocess.TimeoutExpired):
            status = "empty_repo"
        if not tracked_files:
            tracked_files = _collect_shallow_files(root)
    else:
        status = "not_a_git_repo"
        tracked_files = _collect_shallow_files(root)

    tracked_set = set(tracked_files)
    touch_count: collections.Counter[str] = collections.Counter()
    co_commits: collections.Counter[str] = collections.Counter()
    pair_counts: collections.Counter[Tuple[str, str]] = collections.Counter()
    for cfiles in commits:
        active = [f for f in cfiles if not tracked_set or f in tracked_set]
        for fp in active:
            touch_count[fp] += 1
            if len(active) >= 2:
                co_commits[fp] += 1
        if 2 <= len(active) <= 25:
            for idx, fa in enumerate(active):
                for fb in active[idx + 1:]:
                    pair_counts[(fa, fb)] += 1

    ranked_files = sorted(
        touch_count.keys(),
        key=lambda f: (-co_commits[f], -touch_count[f], -int(_is_static_hotspot(f)), f),
    )
    hotspots: List[Dict[str, Any]] = [
        {
            "path": fp,
            "commits": int(touch_count[fp]),
            "co_changes": int(co_commits[fp]),
            "static_hotspot": _is_static_hotspot(fp),
        }
        for fp in ranked_files[:max(1, int(max_hotspots))]
    ]
    top_hs_paths = [h["path"] for h in hotspots[:3]]
    top_hs_set = set(top_hs_paths)

    co_pairs = [
        {"a": fa, "b": fb, "count": int(cnt)}
        for (fa, fb), cnt in sorted(pair_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        if cnt >= 2
    ]

    # Single-directory repos (e.g. src/*) drill down one level to reveal real disjoint lanes
    non_root_tops = {f.split("/", 1)[0] for f in tracked_files if "/" in f}
    drill_top: Optional[str] = None
    if len(non_root_tops) == 1:
        sole = next(iter(non_root_tops))
        subs = {f.split("/", 2)[1] for f in tracked_files if f.startswith(sole + "/") and f.count("/") >= 2}
        if len(subs) >= 2:
            drill_top = sole

    lane_files: Dict[str, Set[str]] = collections.defaultdict(set)
    for fp in tracked_files:
        lane_files[_bucket_lane(fp, drill_top)].add(fp)
    lane_commits: collections.Counter[str] = collections.Counter()
    for cfiles in commits:
        touched_lanes = {_bucket_lane(fp, drill_top) for fp in cfiles if not tracked_set or fp in tracked_set}
        for ln in touched_lanes:
            lane_commits[ln] += 1

    lanes: List[Dict[str, Any]] = []
    for ln, fset in lane_files.items():
        hs_in = sorted(fp for fp in fset if fp in top_hs_set)
        is_caution = bool(hs_in) or ln == "(root)/" and bool(top_hs_set & fset)
        lanes.append(
            {
                "lane": ln,
                "files": len(fset),
                "recent_commits": int(lane_commits[ln]),
                "hotspots_inside": hs_in,
                "status": "caution" if is_caution else "disjoint",
                "advice": "pin_file_scope" if is_caution else "parallel_safe",
            }
        )
    lanes.sort(key=lambda x: (x["status"] != "disjoint", -x["recent_commits"], -x["files"], x["lane"]))
    disjoint_lanes = [x for x in lanes if x["status"] == "disjoint"]
    caution_lanes = [x for x in lanes if x["status"] != "disjoint"]
    disjoint_count = len(disjoint_lanes)
    caution_count = len(caution_lanes)
    lane_cap = disjoint_count + (1 if caution_count else 0)
    lim_l = max(1, int(max_lanes))
    picked_lanes = (disjoint_lanes[:max(1, lim_l - 2)] + caution_lanes[:2]) if caution_lanes else disjoint_lanes[:lim_l]
    if len(picked_lanes) < lim_l:
        picked_lanes.extend(x for x in lanes if x not in picked_lanes)
    picked_lanes = picked_lanes[:lim_l]

    cap = capacity or {}
    host = cap.get("host") or {}
    c2d = cap.get("capacity_2d") or {}
    comp = c2d.get("compute") or {}
    disk = c2d.get("disk") or {}
    saw = cap.get("safe_additional_workers") or {}
    w0 = cap.get("wave0_vanguard_budget") or {}
    host_local = int(saw.get("code_edit", 0))
    host_remote = int(w0.get("max_remote_workers", saw.get("remote_offload", 0)))
    safe_local_now = min(host_local, max(1, lane_cap)) if host_local > 0 and lane_cap > 0 else 0
    pressure = str(cap.get("pressure_level") or "unknown")
    remote_rec = bool(cap.get("remote_overflow_recommended", False))

    avoid_files = top_hs_paths[:3]
    if safe_local_now > 0:
        hint = (
            f"Run up to {safe_local_now} parallel local agent(s) across disjoint lanes; "
            + (f"avoid concurrent edits to {', '.join(avoid_files)}." if avoid_files else "keep scopes disjoint.")
        )
    elif remote_rec and lane_cap > 0:
        hint = (
            f"Host {pressure}: 0 extra local code_edit slots right now. Offload up to "
            f"{min(max(1, lane_cap), max(1, host_remote))} remote agent(s) across {disjoint_count} disjoint lane(s)."
        )
    elif status in ("empty_repo", "not_a_git_repo") and not tracked_files:
        hint = "No files detected yet. Initialize a git repo with modules to unlock hotspot & lane analysis."
    else:
        hint = (
            f"Host {pressure}: pause new local edits until headroom clears; "
            f"{disjoint_count} disjoint lane(s) are ready once capacity opens."
        )

    eff_mode = "speed" if str(mode).lower().strip() == "speed" else "quota"
    next_cmds = [
        f"swarm_it.py plan --tasks tasks.json --mode {eff_mode}"
        + (" --endless-quota" if eff_mode == "speed" else " --census census.json")
        + " --auto-capacity --dry-run",
        "swarm_it.py verify-scope --repo . --write-scope <lane>",
    ]
    elapsed_ms = round((time.monotonic() - t0) * 1000.0, 1)
    out: Dict[str, Any] = {
        "schema_version": "swarm-it.repo-scan.v1",
        "repo": repo_label,
        "status": status,
        "commits_scanned": len(commits),
        "max_commits": max(1, int(max_commits)),
        "files_scanned": len(tracked_files),
        "elapsed_ms": elapsed_ms,
        "mode": eff_mode,
        "pressure_level": pressure,
        "capacity_2d_summary": {
            "compute_level": str(comp.get("level") or pressure),
            "disk_level": str(disk.get("level") or "unknown"),
            "cpu_cores": int(host.get("cpu_cores", 0)),
            "effective_load": float(host.get("effective_load", 0.0)),
            "disk_free_gb": float(host.get("disk_free_gb", 0.0)),
        },
        "host_local_code_edit": host_local,
        "host_remote_overflow": host_remote,
        "remote_overflow_recommended": remote_rec,
        "safe_parallel_agents_local": safe_local_now,
        "disjoint_lane_count": disjoint_count,
        "hotspots": hotspots,
        "co_change_pairs": co_pairs,
        "lanes": picked_lanes,
        "total_lanes": len(lanes),
        "avoid_concurrent": avoid_files,
        "speedup_hint": hint,
        "next_commands": next_cmds,
    }
    if harvest_info is not None:
        out["harvest"] = harvest_info
    return out


def render_repo_scan_card(scan: Dict[str, Any]) -> str:
    """Compact Unicode terminal diagnostic card (<=78 cols, zero home paths/secrets/dashes)."""
    w = 74

    def _box(text: str = "") -> str:
        clean = cjk_boundary_redact(text.replace("\u2014", "-").replace("\u2013", "-"))
        if len(clean) > w:
            clean = clean[:w - 3] + "..."
        return f"\u2502 {clean:<{w}} \u2502"

    top = "\u256d" + "\u2500" * (w + 2) + "\u256e"
    mid = "\u251c" + "\u2500" * (w + 2) + "\u2524"
    bot = "\u2570" + "\u2500" * (w + 2) + "\u256f"

    c2 = scan.get("capacity_2d_summary") or {}
    c_lvl = str(c2.get("compute_level", "unknown")).upper()
    d_lvl = str(c2.get("disk_level", "unknown")).upper()
    cores = c2.get("cpu_cores", 0)
    eff_l = c2.get("effective_load", 0.0)
    disk_g = c2.get("disk_free_gb", 0.0)
    commits = scan.get("commits_scanned", 0)
    files = scan.get("files_scanned", 0)
    elapsed = scan.get("elapsed_ms", 0.0)

    hdr_left = f"swarm-it repo scan | {scan.get('repo', 'repo')}"
    hdr_right = f"{commits} commits | {files} files | {elapsed:.0f}ms"
    gap = max(1, w - len(hdr_left) - len(hdr_right))
    lines = [
        top,
        _box(hdr_left + (" " * gap) + hdr_right),
        mid,
        _box(f"HOST 2D    compute: {c_lvl:<8} ({eff_l:.1f}/{cores}c)   disk: {d_lvl:<8} ({disk_g:.1f}G free)"),
        _box(
            f"PARALLEL   local now: {scan.get('safe_parallel_agents_local', 0)} code_edit"
            f"  |  disjoint lanes: {scan.get('disjoint_lane_count', 0)}"
            f"  |  remote: +{scan.get('host_remote_overflow', 0)}"
        ),
        mid,
        _box("HOTSPOT FILES (high merge-collision risk; serialize or pin scope)"),
    ]

    hotspots = scan.get("hotspots") or []
    if hotspots:
        peak = max(1, max(int(h.get("commits", 0)) for h in hotspots))
        for idx, hs in enumerate(hotspots[:5], 1):
            p = _shorten_path(str(hs["path"]), 33)
            c = int(hs.get("commits", 0))
            co = int(hs.get("co_changes", 0))
            bar = _bar(c, peak, 10)
            lines.append(_box(f" {idx}. {p:<33} {c:>2}c ({co:>2} co)  {bar}"))
        pairs = scan.get("co_change_pairs") or []
        if pairs:
            pr = pairs[0]
            pa = _shorten_path(str(pr["a"]), 22)
            pb = _shorten_path(str(pr["b"]), 22)
            lines.append(_box(f" Co-edit: {pa} <-> {pb} ({pr['count']}x together)"))
    else:
        note = (
            "No git history yet (empty repo); showing directory lanes below."
            if scan.get("status") == "empty_repo"
            else "Not a git repo; showing directory lanes below (init git for hotspots)."
        )
        lines.append(_box(f" {note}"))

    lines.append(mid)
    lines.append(_box("PARALLEL LANES (disjoint modules safe to run side by side)"))
    lanes = scan.get("lanes") or []
    safe_lanes = [ln for ln in lanes if ln["status"] == "disjoint"]
    lock_lanes = [ln for ln in lanes if ln["status"] != "disjoint"]
    shown_lanes = (safe_lanes[:4] + lock_lanes[:2]) if lock_lanes else safe_lanes[:6]
    if len(shown_lanes) < 6:
        extras = [ln for ln in (safe_lanes[4:] + lock_lanes[2:]) if ln not in shown_lanes]
        shown_lanes.extend(extras[:6 - len(shown_lanes)])
    if shown_lanes:
        for ln in shown_lanes:
            tag = "SAFE" if ln["status"] == "disjoint" else "LOCK"
            name = _shorten_path(str(ln["lane"]), 24)
            fc = int(ln.get("files", 0))
            rc = int(ln.get("recent_commits", 0))
            adv = "parallel ok" if ln["status"] == "disjoint" else "pin file write_scope"
            lines.append(_box(f" [{tag}] {name:<24} {fc:>4} files  {rc:>2}c  {adv}"))
    else:
        lines.append(_box(" (no module directories detected yet)"))

    lines.append(mid)
    avoid = scan.get("avoid_concurrent") or []
    if avoid:
        av_s = ", ".join(x.rsplit("/", 1)[-1] for x in avoid[:3])
        lines.append(_box(f"AVOID      concurrent edits: {av_s}"))
    eff_m = scan.get("mode", "speed")
    next_short = f"swarm_it.py plan --tasks tasks.json --mode {eff_m} --dry-run"
    if len(next_short) > w - 11:
        next_short = f"swarm_it.py plan --mode {eff_m} --auto-capacity --dry-run"
    lines.append(_box(f"NEXT       {next_short}"))
    if scan.get("safe_parallel_agents_local", 0) == 0 and scan.get("remote_overflow_recommended"):
        r_cap = scan.get("host_remote_overflow", 0)
        p_lvl = scan.get("pressure_level", "high")
        lines.append(_box(f"TIP        Host {p_lvl}: pause local edits; offload up to +{r_cap} remote."))
    elif scan.get("safe_parallel_agents_local", 0) > 0:
        n_loc = scan.get("safe_parallel_agents_local", 0)
        lines.append(_box(f"TIP        Safe to launch {n_loc} parallel local agent(s) on [SAFE] lanes."))
    lines.append(bot)
    return "\n".join(lines) + "\n"


def dispatch_quickstart(args: Any, si: Any) -> int:
    """Handle both legacy `quickstart --tasks` and zero-config repo scan card."""
    if args.tasks:
        try:
            tasks, gc_inline, _ = si.load_tasks_with_contract(args.tasks)
            gc_use = si._load_gc_sidecar(args.goal_contract, gc_inline)
            cap_data = si._read_opt_json(args.capacity)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        data = si.run_quickstart(
            tasks,
            capacity=cap_data,
            mode=args.mode,
            window_min=args.window_min,
            reserve_buffer_ratio=max(0.0, min(0.8, args.reserve_buffer_ratio)),
            goal_min=max(0.0, min(1.0, args.goal_min)),
            max_wave0=max(1, args.max_wave0),
            tasks_path_hint=args.tasks,
            goal_contract=gc_use,
            harvest_mode=args.harvest,
            repo_root=args.repo,
        )
        si._emit_output(data, si.render_quickstart_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    target = args.scan_repo or args.repo or "."
    try:
        cap_data = si._read_opt_json(args.capacity)
        cap_use = cap_data if cap_data is not None else si.probe_machine_capacity(wave0_max=max(1, args.max_wave0))
        harvest_info = si._ga.harvest_goal_signals(target, mode="fast") if args.harvest == "fast" else None
        scan = scan_repo_parallel(
            target,
            capacity=cap_use,
            mode=args.mode,
            harvest_info=harvest_info,
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    si._emit_output(scan, render_repo_scan_card(scan), args.fmt, args.out_json, args.out_md)
    return 0
