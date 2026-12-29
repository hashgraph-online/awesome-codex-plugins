"""P0/P1 UX helpers: hotspots, dry-run blast radius, verify-scope, report --card, pace guards."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from .io_safety import cjk_boundary_redact, is_sensitive_filename, norm_rel_posix

CACHE_CLIFF_MIN = 55.0
SAFE_CACHE_CEILING_MIN = 50.0
CLOCK_GAP_SEC = 90.0

SHARED_HOTSPOTS: Tuple[str, ...] = (
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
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

_FORBIDDEN_DEFAULT_PREFIXES = (".github/workflows/", "infra/", "migrations/")


def _hit_hotspot(wp: str, hs: str) -> bool:
    low = wp.replace("\\", "/").lower()
    base = low.rsplit("/", 1)[-1]
    return (
        base == hs
        or (hs == "router" and base.rsplit(".", 1)[0] in ("router", "routes"))
        or f"/{hs}/" in f"/{low}/"
        or low.startswith(hs + "/")
    )


def detect_shared_hotspots(tasks: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Flag shared hotspot files/dirs (lockfiles, migrations, routers, barrels) touched by tasks."""
    touched_by: Dict[str, List[str]] = {}
    for t in tasks:
        tid = str(t.get("id") or "")
        for wp in (t.get("write_scope") or []):
            for hs in SHARED_HOTSPOTS:
                if _hit_hotspot(str(wp), hs):
                    touched_by.setdefault(hs, []).append(tid)
    warnings: List[Dict[str, Any]] = []
    for hs, tids in sorted(touched_by.items()):
        uniq = sorted(set(tids))
        if len(uniq) >= 2 or hs in ("migrations", "package-lock.json", "pnpm-lock.yaml", "cargo.lock"):
            warnings.append({"hotspot": hs, "tasks": uniq, "action": "serialize_merge"})
    return warnings


def compute_merge_order(plan: Dict[str, Any]) -> List[str]:
    """Recommend topological merge order (wave, subwave, non-hotspot before hotspot)."""
    rows = list(plan.get("execution_plan") or [])
    hotspots = {w["hotspot"] for w in (plan.get("shared_hotspot_warnings") or [])}

    def _touches_hotspot(item: Dict[str, Any]) -> int:
        return int(any(_hit_hotspot(str(wp), h) for wp in (item.get("write_scope") or []) for h in hotspots))

    ordered = sorted(
        rows,
        key=lambda x: (
            int(x.get("wave", 0)),
            int(x.get("subwave", 0)),
            _touches_hotspot(x),
            str(x.get("id") or ""),
        ),
    )
    return [str(x["id"]) for x in ordered]


def annotate_conflict_deps(plan: Dict[str, Any]) -> None:
    """Attach per-conflict release edges (`serialized_after`) and adjust critical path P90."""
    rows = list(plan.get("execution_plan") or [])
    by_id = {str(r["id"]): r for r in rows}
    rx = re.compile(r"^serialized_vs:([^(]+)\(")
    for r in rows:
        deps = {m.group(1) for n in (r.get("conflict_notes") or []) for m in [rx.match(str(n))] if m}
        r["serialized_after"] = sorted(d for d in deps if d in by_id)
    memo: Dict[str, float] = {}

    def _cp(tid: str, seen: Set[str]) -> float:
        if tid in memo:
            return memo[tid]
        r = by_id[tid]
        own = float(r.get("p90_min") or 0.0)
        ups = [u for u in set(r.get("depends_on") or []) | set(r.get("serialized_after") or []) if u in by_id]
        best = max((_cp(u, seen | {tid}) for u in ups if u not in seen), default=0.0)
        memo[tid] = round(own + best, 2)
        return memo[tid]

    eff_cp = max((_cp(tid, set()) for tid in by_id), default=0.0)
    plan["estimated_critical_path_p90_min"] = round(
        max(float(plan.get("estimated_critical_path_p90_min") or 0.0), eff_cp), 1
    )
    if isinstance(plan.get("summary"), dict):
        plan["summary"]["conflict_serialized_tasks"] = sum(
            1 for r in rows if r.get("serialized_after")
        )


def render_plan_notes(plan: Dict[str, Any]) -> List[str]:
    """Render conflict-release, hotspot, and warning lines for Markdown plan output."""
    out: List[str] = []
    ser = [r for r in (plan.get("execution_plan") or []) if r.get("serialized_after")]
    hs = list(plan.get("shared_hotspot_warnings") or [])
    if ser or hs:
        out.extend(["", "## Conflict & Hotspot Notes"])
        for r in ser:
            out.append(f"- `{r['id']}` waits on: {', '.join(f'`{x}`' for x in r['serialized_after'])}")
        for w in hs:
            out.append(f"- Hotspot `{w['hotspot']}`: {', '.join(f'`{x}`' for x in w['tasks'])} -> `{w['action']}`")
    if plan.get("warnings"):
        out.extend(["", f"- Warnings: {', '.join(plan['warnings'])}"])
    return out


def render_dry_run_card(plan: Dict[str, Any]) -> str:
    """Blast-radius preflight card for `plan --dry-run`."""
    rows = list(plan.get("execution_plan") or [])
    held = list(plan.get("hold_list") or [])
    hs = list(plan.get("shared_hotspot_warnings") or [])
    order = list(plan.get("merge_order") or [])
    lines = [
        "# Swarm-It Dry-Run Blast Radius",
        "",
        f"- Mode: **`{plan.get('mode', 'quota').upper()}`** | Profile: **`{plan.get('profile', 'default')}`** | "
        f"Planned: **{len(rows)}** | Held: **{len(held)}**",
        f"- Recommended merge order: " + (", ".join(f"`{x}`" for x in order) if order else "*(none)*"),
        "",
        "| Task | Pool | Tier | Allowed Write Scope | WS | P90 (m) |",
        "| :--- | :--- | :---: | :--- | :---: | ---: |",
    ]
    for p in rows:
        ws_list = ", ".join(p.get("write_scope") or []) or "(read-only)"
        lines.append(
            f"| `{p['id']}` | `{p['assigned_pool']}` | `{p['tier']}` | `{ws_list}` | "
            f"`{p['workspace_mode']}` | {p['p90_min']} |"
        )
    if hs:
        lines.extend(["", "## Shared Hotspot Warnings"])
        for w in hs:
            lines.append(f"- `{w['hotspot']}` touched by {', '.join(w['tasks'])} -> `{w['action']}`")
    if held:
        lines.extend(["", "## Held / Blocked Before Launch"])
        for h in held:
            lines.append(f"- `{h['id']}`: `{h['reason']}`")
    return "\n".join(lines) + "\n"


def _scope_matches(path: str, allowed_scopes: Sequence[str]) -> bool:
    p = norm_rel_posix(path)
    if not p or p == ".." or p.startswith(("../", "/")):
        return False
    for raw in allowed_scopes:
        rs = str(raw).strip().replace("\\", "/")
        if rs and not rs.startswith("/") and all(seg == "." for seg in rs.split("/") if seg):
            return True
        s = norm_rel_posix(raw)
        if not s:
            continue
        if s.endswith("/**"):
            s = s[:-3]
        elif s.endswith("/*"):
            s = s[:-2]
        if p == s or p.startswith(s + "/"):
            return True
    return False


def _count_untracked_lines(root: pathlib.Path, rels: Sequence[str]) -> int:
    total = 0
    for rel in rels:
        fp = root / rel
        if fp.is_symlink() or not fp.is_file():
            continue
        try:
            blob = fp.read_bytes()[:1_048_576]
        except OSError:
            continue
        if b"\x00" in blob:
            continue
        total += len(blob.splitlines())
    return total


def _fail_scope(reason: str, base_ref: str) -> Dict[str, Any]:
    return {
        "schema_version": "swarm-it.verify-scope.v1",
        "verdict": "BLOCK",
        "reason": reason,
        "base_ref": base_ref,
        "changed_files": [],
        "violations": [reason],
        "total_lines_changed": 0,
    }


def run_verify_scope(
    repo_root: str,
    write_scope: Sequence[str],
    *,
    base_ref: str = "HEAD",
    max_diff_lines: Optional[int] = None,
    forbidden_prefixes: Sequence[str] = (),
) -> Dict[str, Any]:
    """0-token git diff audit checking whether edits stayed inside write_scope."""
    if not base_ref or base_ref.startswith("-"):
        return _fail_scope("invalid_base_ref", base_ref)
    root = pathlib.Path(repo_root).resolve()
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    gbase = ["git", "-c", "core.quotepath=false", "-C", str(root)]
    try:
        diff_names = subprocess.run(
            [*gbase, "diff", "--name-only", "--no-renames", "-z", base_ref, "--"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5.0, env=env, check=False,
        )
        untracked = subprocess.run(
            [*gbase, "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5.0, env=env, check=False,
        )
        numstat = subprocess.run(
            [*gbase, "diff", "--numstat", "--no-renames", "-z", base_ref, "--"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5.0, env=env, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return _fail_scope("git_diff_failed", base_ref)
    if diff_names.returncode != 0 or untracked.returncode != 0 or numstat.returncode != 0:
        return _fail_scope("git_diff_failed", base_ref)
    untracked_list = [p for p in untracked.stdout.split("\0") if p]
    changed = sorted({p for p in diff_names.stdout.split("\0") if p} | set(untracked_list))
    total_lines = _count_untracked_lines(root, untracked_list)
    for ln in numstat.stdout.split("\0"):
        parts = ln.split("\t", 2)
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            total_lines += int(parts[0]) + int(parts[1])

    forbid = [
        norm_rel_posix(p).lower()
        for p in (forbidden_prefixes or _FORBIDDEN_DEFAULT_PREFIXES)
        if norm_rel_posix(p)
    ]
    out_of_scope: List[str] = []
    forbidden_hits: List[str] = []
    sensitive_hits: List[str] = []

    for fp in changed:
        norm = norm_rel_posix(fp)
        low = norm.lower()
        if any(is_sensitive_filename(seg) for seg in low.split("/") if seg):
            sensitive_hits.append(norm)
        if any(low == pref or low.startswith(pref + "/") for pref in forbid):
            forbidden_hits.append(norm)
        if not write_scope or not _scope_matches(norm, write_scope):
            out_of_scope.append(norm)

    budget_exceeded = max_diff_lines is not None and total_lines > int(max_diff_lines)
    if sensitive_hits or forbidden_hits:
        verdict = "BLOCK"
    elif out_of_scope or budget_exceeded:
        verdict = "DRIFT"
    else:
        verdict = "PASS"

    return {
        "schema_version": "swarm-it.verify-scope.v1",
        "verdict": verdict,
        "base_ref": base_ref,
        "changed_files": changed,
        "out_of_scope": out_of_scope,
        "forbidden_hits": forbidden_hits,
        "sensitive_hits": sensitive_hits,
        "total_lines_changed": total_lines,
        "max_diff_lines": max_diff_lines,
        "budget_exceeded": budget_exceeded,
    }


def render_verify_scope_md(res: Dict[str, Any]) -> str:
    lines = [
        "# Swarm-It Scope Verification",
        "",
        f"- Verdict: **`{res['verdict']}`** | Changed files: **{len(res['changed_files'])}** | "
        f"Diff lines: **{res['total_lines_changed']}**",
    ]
    if res.get("sensitive_hits"):
        lines.append(f"- Sensitive hits (BLOCK): {', '.join(f'`{x}`' for x in res['sensitive_hits'])}")
    if res.get("forbidden_hits"):
        lines.append(f"- Forbidden hits (BLOCK): {', '.join(f'`{x}`' for x in res['forbidden_hits'])}")
    if res.get("out_of_scope"):
        lines.append(f"- Out of scope (DRIFT): {', '.join(f'`{x}`' for x in res['out_of_scope'])}")
    if res.get("budget_exceeded"):
        lines.append(f"- Line budget exceeded: {res['total_lines_changed']} > {res['max_diff_lines']}")
    return "\n".join(lines) + "\n"


def clamp_cache_interval(interval_min: float, *, allow_cache_cliff: bool = False) -> Tuple[float, Optional[str]]:
    """Clamp >=55m (e.g. 60m) to 50m to prevent 1-hour prompt-cache TTL cliff unless overridden."""
    val = float(interval_min)
    if val >= CACHE_CLIFF_MIN and not allow_cache_cliff:
        return (
            SAFE_CACHE_CEILING_MIN,
            f"Clamped {val:g}m -> {SAFE_CACHE_CEILING_MIN:g}m to avoid 1h prompt-cache cliff "
            "(pass --allow-cache-cliff to override).",
        )
    return (val, None)


def evaluate_pace_extra_signals(
    *,
    burn_delta: Optional[float],
    delivery_ratio: Optional[float],
    wall_elapsed_sec: Optional[float] = None,
    mono_elapsed_sec: Optional[float] = None,
    expected_interval_min: Optional[float] = None,
    actual_elapsed_min: float = 0.0,
) -> Dict[str, Any]:
    """Detect CLOCK_GAP (sleep/wake), THRASHING_BURN, and DELIVERY_LAG (never masked by UNDER)."""
    clock_gap = False
    if wall_elapsed_sec is not None and mono_elapsed_sec is not None:
        if (wall_elapsed_sec - mono_elapsed_sec) > CLOCK_GAP_SEC:
            clock_gap = True
    if expected_interval_min is not None and expected_interval_min > 0:
        if actual_elapsed_min > expected_interval_min * 2.0:
            clock_gap = True

    thrashing = (
        burn_delta is not None
        and delivery_ratio is not None
        and burn_delta > 0.05
        and delivery_ratio < 0.60
    )
    delivery_lag = delivery_ratio is not None and delivery_ratio < 0.75
    return {
        "clock_gap": clock_gap,
        "thrashing_burn": thrashing,
        "delivery_lag": delivery_lag,
        "suppress_ramp_up": clock_gap or thrashing or delivery_lag,
    }


def render_report_card(
    report: Dict[str, Any],
    plan: Optional[Dict[str, Any]] = None,
    *,
    scope_violations: int = 0,
) -> str:
    """Zero-leak shareable ASCII/Unicode battle card (zero paths, repo names, or secrets)."""
    os_ = report.get("outcomes_summary") or {}
    sv = report.get("saved_from_expiry") or {}
    completed = int(os_.get("completed", 0))
    total = int(os_.get("total", 0))
    ev_pct = float(os_.get("ev_realization_pct", 0.0))
    saved_pct = float(sv.get("expiring_pct_saved", 0.0)) if sv.get("available") else 0.0

    # Derive sequential vs parallel wall estimate from plan critical path if available
    cp_min = float((plan or {}).get("estimated_critical_path_p90_min", 0.0) or 0.0)
    seq_min = sum(float(x.get("p90_min", 0.0)) for x in ((plan or {}).get("execution_plan") or []))
    if seq_min > 0 and cp_min > 0:
        speedup = round(seq_min / max(1.0, cp_min), 1)
        par_bars = max(1, int(round((cp_min / seq_min) * 16)))
        timeline_lines = [
            f"  Sequential  | {'#' * 16} | {seq_min:.0f}m",
            f"  Swarm-It    | {'#' * par_bars}{'.' * (16 - par_bars)} | {cp_min:.0f}m ({speedup}x faster)",
        ]
        footer_speed = f"{speedup}x faster"
    else:
        timeline_lines = [f"  Completed   | {completed}/{total} tasks ({ev_pct:.1f}% EV realized)"]
        footer_speed = f"{completed}/{total} tasks"

    raw = "\n".join(
        [
            "+----------------------------------------------+",
            "|              SWARM-IT SPRINT CARD            |",
            "+----------------------------------------------+",
            *timeline_lines,
            f"  EV realized : {ev_pct:.1f}%  |  Waste rate: {float(os_.get('waste_rate_pct', 0.0)):.1f}%",
            f"  Quota saved : {saved_pct:.1f}%  |  Scope violations: {int(scope_violations)}",
            "+----------------------------------------------+",
            f"PR footer: Orchestrated with swarm-it ({footer_speed}, {saved_pct:.0f}% expiring quota saved, "
            f"{int(scope_violations)} scope violations).",
        ]
    )
    # Strip any accidental email/path if ever injected into upstream numbers/labels
    return cjk_boundary_redact(re.sub(r"https?://\S+", "", raw)) + "\n"
