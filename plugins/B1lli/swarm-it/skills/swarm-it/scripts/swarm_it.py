#!/usr/bin/env python3
"""swarm_it.py — Fast, host-safe, ROI-ranked multi-agent swarm planner.

Pure Python 3.9+ stdlib, zero third-party dependencies, privacy-preserving by default.
Two first-class modes:
  --mode speed  Minimize wall-clock time (makespan) with critical-path + LPT packing
                (supports --endless-quota with zero census required)
  --mode quota  Maximize verified ROI from expiring quotas before reset

Subcommands:
  capacity         Real-time host CPU/RAM/swap/disk headroom estimator (<200ms)
  quickstart       Stage-0 Wave-0 vanguard fast-start + parallel full-analysis commands
  census           Multi-pool quota/reset inventory + reserve-floor fallback hints
  profile          Read-only historical duration profiler (P25/P50/P75/P90/Max & tail)
  plan             6-gate parallelism check, critical-path/EV ranking & pool matching
  suggest-fillers  Read-only leftover-window zero-risk high-compounding filler generator
  pace             Interval burn-rate monitor & prompt-cache keepalive advisor (zero-token)
  report           Post-sprint ROI report (saved from expiry, waste rate, calibration ledger)
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import hashlib
import json
import math
import os
import pathlib
import platform
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from swarm_it_lib import goal_align as _ga  # noqa: E402
from swarm_it_lib import governor as _gov  # noqa: E402
from swarm_it_lib import io_safety as _io  # noqa: E402
from swarm_it_lib import ops as _ops  # noqa: E402
from swarm_it_lib import probes_2d as _p2d  # noqa: E402
from swarm_it_lib import resource_kernel as _rk  # noqa: E402

REMOTE_CLI_ENV = "SWARM_IT_REMOTE_CLI"
DEFAULT_RESERVE_HINT_PCT = 15.0
DEFAULT_IDLE_GAP_SEC = 1800.0
DEFAULT_BACKOFF_FACTOR = 0.8
DEFAULT_RECOVER_AFTER = 10
DEFAULT_RESERVE_PCT = 10.0
DEFAULT_BUFFER_RATIO = 0.15
DEFAULT_GOAL_MIN = 0.25
DEFAULT_WINDOW_MIN = 120.0
DEFAULT_EXPIRING_HORIZON_MIN = 360.0
DEFAULT_CACHE_KEEPALIVE_MIN = 50.0
DEFAULT_PACE_FAST_CHECK_MIN = 30.0
DEFAULT_DISK_FLOOR_GB = 18.0
DEFAULT_WAVE0_RATIO = 0.40
DEFAULT_WAVE0_MAX = 4
DEFAULT_LARGE_FILE_LINES = 400
DEFAULT_MAX_FILLERS = 6
DEFAULT_SCAN_MAX_FILES = 5000
DEFAULT_SCAN_MAX_BYTES = 2 * 1024 * 1024
LARGE_LINE_BYTES = 512 * 1024

WORKLOAD_PROFILES: Dict[str, Dict[str, float]] = {
    "remote_offload": {"cpu_cores": 0.05, "ram_gb": 0.05, "disk_gb": 0.05},
    "llm_io": {"cpu_cores": 0.35, "ram_gb": 0.45, "disk_gb": 0.10},
    "code_edit": {"cpu_cores": 0.80, "ram_gb": 1.00, "disk_gb": 0.50},
    "heavy_build": {"cpu_cores": 2.50, "ram_gb": 3.00, "disk_gb": 2.00},
    "browser_ui": {"cpu_cores": 2.00, "ram_gb": 2.50, "disk_gb": 0.50},
}

SECRET_KEY_TOKENS = (
    "secret",
    "token",
    "key",
    "password",
    "credential",
    "authorization",
    "cookie",
    "bearer",
    "webhook",
    "dsn",
)

TIER_ALLOWED_POOL_TIERS: Dict[str, Tuple[str, ...]] = {
    "T1": ("flagship",),
    "T2": ("flagship",),
    "T3": ("standard", "flagship"),
    "T4": ("lean", "standard", "flagship"),
}

POOL_TIER_ALLOWED_TASK_TIERS: Dict[str, Tuple[str, ...]] = {
    "flagship": ("T1", "T2", "T3", "T4"),
    "standard": ("T3", "T4"),
    "lean": ("T4",),
}

TIER_RANK: Dict[str, int] = {"lean": 0, "standard": 1, "flagship": 2}

INACTIVE_STATUSES = frozenset(
    {"done", "completed", "cancelled", "canceled", "stale", "dead", "blocked_external"}
)
COMPLETED_OUTCOME_STATUSES = frozenset(
    {"done", "completed", "complete", "succeeded", "success", "passed", "ok"}
)
WASTE_OUTCOME_STATUSES = frozenset(
    {"failed", "fail", "error", "timeout", "timed_out", "aborted", "cancelled", "canceled", "dropped", "stranded"}
)

# Starter empirical duration priors (p50_min, p90_min); override via `profile --custom-jsonl`
DEFAULT_CATEGORY_PRIORS: Dict[str, Tuple[float, float]] = {
    "lean_grade": (0.4, 0.8),
    "micro_qa": (1.3, 3.7),
    "cold_review": (1.7, 4.8),
    "fast_edit_or_check": (2.7, 8.4),
    "async_pack_review": (6.6, 11.3),
    "cloud_batch_pack": (6.5, 17.0),
    "research_or_audit": (7.5, 19.0),
    "code_fix_and_test": (9.8, 40.3),
    "deep_impl_or_debug": (13.4, 40.3),
    "doc_report_monitor": (17.1, 46.7),
    "blind_review_audit": (19.3, 90.3),
    "cluster_arch_design": (26.2, 75.8),
    "attribution_rca": (46.9, 116.3),
    "long_orchestration": (40.5, 219.2),
    "unknown": (10.0, 30.0),
}

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "node_modules",
        "dist",
        "build",
        ".next",
        ".nuxt",
        "target",
        ".venv",
        "venv",
        "env",
        "vendor",
        "coverage",
        "htmlcov",
        "holdout",
        ".parse_cache",
        ".terraform",
    }
)

SOURCE_EXTENSIONS = frozenset(
    {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".rb", ".sh"}
)
DOC_NAMES = frozenset({"readme.md", "contributing.md", "changelog.md", "architecture.md", "security.md"})
SKIP_SOURCE_NAMES = frozenset({"__init__.py", "setup.py", "conftest.py", "manage.py", "wsgi.py", "asgi.py"})
SENSITIVE_FILE_TOKENS = (".env", "secret", "credential", "password", "private_key", "id_rsa", "id_ed25519")
SENSITIVE_EXTS = frozenset({".pem", ".key", ".p12", ".pfx", ".keystore", ".crt", ".sqlite", ".db"})

_TS_RE = re.compile(r'"(?:created_at|timestamp)"\s*:\s*"([^"]+)"')
_TYPE_RE = re.compile(r'"type"\s*:\s*"([^"]+)"')
_MODEL_RE = re.compile(r'"model"\s*:\s*"([^"]+)"')
_IN_TOK_RE = re.compile(r'"input_tokens"\s*:\s*(\d+)')
_OUT_TOK_RE = re.compile(r'"output_tokens"\s*:\s*(\d+)')
_CACHE_TOK_RE = re.compile(r'"cache_read_tokens"\s*:\s*(\d+)')
_RL_BLOCK_RE = re.compile(r'"rate_limits"\s*:\s*\{')
_TODO_RE = re.compile(r"\bTODO\b")
_FIXME_RE = re.compile(r"\bFIXME\b")


# ---------------------------------------------------------------------------
# Time, privacy, and math helpers
# ---------------------------------------------------------------------------

def parse_ts(val: Any) -> Optional[float]:
    """Parse ISO-8601 string or epoch seconds/milliseconds to UTC epoch seconds."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        if not math.isfinite(f) or f <= 0:
            return None
        return f / 1000.0 if f > 1e11 else f
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        try:
            num = float(s)
            if math.isfinite(num) and num > 0:
                return num / 1000.0 if num > 1e11 else num
        except ValueError:
            pass
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            parsed = dt.datetime.fromisoformat(s)
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.timestamp()
    return None


def fmt_iso(ts: Optional[float]) -> Optional[str]:
    if ts is None:
        return None
    return dt.datetime.fromtimestamp(ts, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def percentile(sorted_vals: Sequence[float], p: float) -> float:
    """Linear-interpolated percentile for p in [0, 100]."""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * (p / 100.0)
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return float(sorted_vals[lo])
    frac = pos - lo
    return float(sorted_vals[lo]) * (1.0 - frac) + float(sorted_vals[hi]) * frac


def active_span_sec(
    timestamps: Sequence[float], idle_gap_sec: float = DEFAULT_IDLE_GAP_SEC
) -> Tuple[float, float]:
    """Return (active_duration_sec, wall_duration_sec) from unsorted timestamps."""
    if len(timestamps) < 2:
        return (0.0, 0.0)
    ordered = sorted(timestamps)
    wall = max(0.0, ordered[-1] - ordered[0])
    active = 0.0
    for prev, curr in zip(ordered, ordered[1:]):
        delta = curr - prev
        if 0.0 < delta <= idle_gap_sec:
            active += delta
    return (active, wall)


def normalize_model_family(name: Optional[str]) -> str:
    """Map raw model identifiers to coarse public family labels."""
    if not name:
        return "unknown"
    low = str(name).lower()
    if "opus" in low:
        return "claude-opus"
    if "sonnet" in low:
        return "claude-sonnet"
    if "haiku" in low:
        return "claude-haiku"
    if "flash" in low or "lite" in low:
        return "gemini-flash"
    if "gemini" in low:
        return "gemini-pro" if "pro" in low else "gemini-standard"
    if any(k in low for k in ("o3", "o1", "gpt-5")):
        return "openai-flagship"
    if re.search(r"\b(?:mini|nano)\b", low):
        return "openai-lean"
    if "codex" in low:
        return "codex"
    if "gpt" in low:
        return "openai-standard"
    if "claude" in low:
        return "claude-standard"
    return "other"


def infer_pool_tier(
    models: Sequence[str], explicit: Optional[str] = None, engine: Optional[str] = None
) -> str:
    if explicit:
        low = explicit.lower().strip()
        if low in TIER_RANK:
            return low
    joined = " ".join(str(m) for m in models).lower() + " " + str(engine or "").lower()
    has_flagship = any(k in joined for k in ("opus", "o3", "o1", "gpt-5", "gemini-pro", "flagship"))
    has_lean = any(k in joined for k in ("flash", "lite", "haiku", "lean")) or bool(
        re.search(r"\b(?:mini|nano)\b", joined)
    )
    if has_lean and not has_flagship:
        return "lean"
    if has_flagship:
        return "flagship"
    if "sonnet" in joined:
        return "standard"
    if any(k in joined for k in ("claude", "codex", "gemini-pro")):
        return "flagship"
    return "standard"


def normalize_task_tier(raw: Optional[str]) -> str:
    if not raw:
        return "T3"
    s = str(raw).upper().strip()
    for code in ("T1", "T2", "T3", "T4"):
        if s == code or s.startswith(code + "_"):
            return code
    return "T3"


def strip_sensitive_keys(obj: Any) -> Any:
    """Recursively drop keys that look like credentials/tokens/secrets."""
    allowed_token_keys = {
        "token_capacity_k",
        "est_tokens_k",
        "total_tokens",
        "tokens",
        "tokens_k",
        "completed_tokens_k",
        "wasted_tokens_k",
        "estimated_saved_tokens_k",
    }
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if any(tok in kl for tok in SECRET_KEY_TOKENS) and kl not in allowed_token_keys:
                continue
            out[k] = strip_sensitive_keys(v)
        return out
    if isinstance(obj, list):
        return [strip_sensitive_keys(x) for x in obj]
    return obj


def _portable_script_hint() -> str:
    """Return a non-personal path string for generated parallel-analysis commands."""
    raw = os.path.abspath(__file__)
    home = os.path.expanduser("~")
    if raw.startswith(home + os.sep):
        return "~" + raw[len(home) :]
    return "skills/swarm-it/scripts/swarm_it.py"


def atomic_write_text(path: str, text: str) -> None:
    _io.atomic_write_text_durable(path, text)


def _is_sensitive_path(rel_posix: str) -> bool:
    name = os.path.basename(rel_posix).lower()
    _, ext = os.path.splitext(name)
    if ext in SENSITIVE_EXTS:
        return True
    return any(tok in name for tok in SENSITIVE_FILE_TOKENS)


# ---------------------------------------------------------------------------
# Subcommand 1: Machine capacity estimator (`capacity`)
# ---------------------------------------------------------------------------

def infer_workload_class(task: Dict[str, Any], pool: Optional[Dict[str, Any]] = None) -> str:
    explicit = str(task.get("workload_class") or "").strip().lower()
    if explicit in WORKLOAD_PROFILES:
        return explicit
    if pool and not pool.get("supports_local", False) and pool.get("supports_remote", False):
        return "remote_offload"
    locks = " ".join(str(x).lower() for x in (task.get("verify_locks") or []))
    cat = str(task.get("category") or "").lower()
    if any(k in locks or k in cat for k in ("browser", "playwright", "puppeteer", "selenium", "chrome", "ui_test")):
        return "browser_ui"
    if any(k in locks or k in cat for k in ("docker", "e2e", "compile", "cargo", "xcode", "build", "db_mig")):
        return "heavy_build"
    if not task.get("read_only") and (task.get("write_scope") or task.get("requires_local_workspace")):
        return "code_edit"
    if cat in ("lean_grade", "async_pack_review", "cloud_batch_pack"):
        return "remote_offload"
    return "llm_io"


def _parse_macos_vm_stat(vm_out: str, total_ram_gb: float) -> float:
    m_pg = re.search(r"page size of (\d+) bytes", vm_out)
    page_size = int(m_pg.group(1)) if m_pg else 16384
    pages: Dict[str, int] = {}
    for ln in vm_out.splitlines():
        m = re.match(r"^\s*([^:]+):\s+(\d+)\.", ln)
        if m:
            pages[m.group(1).strip().lower()] = int(m.group(2))
    avail_pages = (
        pages.get("pages free", 0)
        + pages.get("pages inactive", 0)
        + pages.get("pages speculative", 0)
        + pages.get("pages purgeable", 0)
    )
    avail_gb = (avail_pages * page_size) / (1024.0 ** 3)
    return max(0.0, min(total_ram_gb, round(avail_gb, 2)))


def _parse_macos_swap_gb(swap_out: str) -> float:
    m = re.search(r"used\s*=\s*([0-9.]+)\s*([KMGTP]?)", swap_out, re.IGNORECASE)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = (m.group(2) or "M").upper()
    scale = {"K": 1.0 / (1024.0 ** 2), "M": 1.0 / 1024.0, "G": 1.0, "T": 1024.0}.get(
        unit, 1.0 / 1024.0
    )
    return round(val * scale, 2)


def _parse_linux_meminfo(meminfo_text: str) -> Tuple[float, float, float]:
    vals_kb: Dict[str, int] = {}
    for ln in meminfo_text.splitlines():
        m = re.match(r"^([^:]+):\s+(\d+)\s*kB", ln)
        if m:
            vals_kb[m.group(1).strip()] = int(m.group(2))
    tot = vals_kb.get("MemTotal", 0) / (1024.0 ** 2)
    avail = vals_kb.get("MemAvailable", vals_kb.get("MemFree", 0)) / (1024.0 ** 2)
    swap_tot = vals_kb.get("SwapTotal", 0)
    swap_free = vals_kb.get("SwapFree", swap_tot)
    swap_used = max(0, swap_tot - swap_free) / (1024.0 ** 2)
    return (round(tot, 2), round(avail, 2), round(swap_used, 2))


def _parse_ps_summary(ps_out: str) -> Dict[str, Any]:
    counts: Dict[str, int] = {"agent_cli": 0, "browser": 0, "build_runtime": 0, "container_vm": 0}
    cpu_hogs: List[Dict[str, Any]] = []
    for ln in ps_out.splitlines()[1:]:
        parts = ln.strip().split(None, 2)
        if len(parts) < 3:
            continue
        try:
            pcpu = float(parts[0])
            rss_kb = float(parts[1])
        except ValueError:
            continue
        base = os.path.basename(parts[2].strip()).lower()
        if any(k in base for k in ("claude", "codex", "antigravity")):
            counts["agent_cli"] += 1
        elif any(k in base for k in ("chrome", "chromium", "playwright", "puppeteer", "safari", "firefox")):
            counts["browser"] += 1
        elif any(k in base for k in ("docker", "qemu", "podman", "containerd")):
            counts["container_vm"] += 1
        elif any(k in base for k in ("python", "node", "bun", "cargo", "rustc", "pytest", "xcodebuild", "go")):
            counts["build_runtime"] += 1
        if pcpu >= 150.0:
            cpu_hogs.append({"proc": base[:32], "cpu_pct": round(pcpu, 1), "ram_gb": round(rss_kb / (1024.0 ** 2), 2)})
    cpu_hogs.sort(key=lambda x: -x["cpu_pct"])
    return {"active_process_counts": counts, "cpu_hogs": cpu_hogs[:5]}


def _run_cmd_text(cmd: Sequence[str], timeout_sec: float = 3.0) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, check=False)
        return r.stdout if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def compute_machine_capacity(
    *,
    cpu_cores: int,
    load_1m: float,
    load_5m: float,
    load_15m: float,
    total_ram_gb: float,
    avail_ram_gb: float,
    swap_used_gb: float,
    disk_free_gb: float,
    process_summary: Optional[Dict[str, Any]] = None,
    disk_floor_gb: float = DEFAULT_DISK_FLOOR_GB,
    wave0_ratio: float = DEFAULT_WAVE0_RATIO,
    wave0_max: int = DEFAULT_WAVE0_MAX,
    now_ts: Optional[float] = None,
    blocked_ewma: float = 0.0,
    swap_out_mbps: float = 0.0,
    prev_hog_samples: int = 0,
    volumes: Optional[Sequence[Dict[str, Any]]] = None,
    io_stress: Optional[float] = None,
    io_mode: str = "degraded_ledger_only",
) -> Dict[str, Any]:
    """Deterministic host headroom & safe incremental concurrency estimator."""
    now = now_ts if now_ts is not None else dt.datetime.now(dt.timezone.utc).timestamp()
    cores = max(1, int(cpu_cores))
    eff_load = round(0.6 * max(0.0, load_1m) + 0.4 * max(0.0, load_5m), 2)
    load_per_core = round(eff_load / cores, 3)

    reserve_cpu = max(2.0, round(cores * 0.20, 2))
    reserve_ram = max(3.0, round(total_ram_gb * 0.15, 2))
    usable_cpu = round(max(0.0, cores - reserve_cpu - eff_load), 2)
    usable_ram = round(max(0.0, avail_ram_gb - reserve_ram), 2)
    usable_disk = round(max(0.0, disk_free_gb - disk_floor_gb), 2)

    reasons: List[str] = []
    if disk_free_gb < disk_floor_gb:
        reasons.append(f"disk_below_floor:{disk_free_gb}GB<{disk_floor_gb}GB")
    if avail_ram_gb < 2.5:
        reasons.append(f"critical_low_ram:{avail_ram_gb}GB")
    elif avail_ram_gb < 4.5:
        reasons.append(f"low_ram:{avail_ram_gb}GB")
    if swap_used_gb >= 6.0:
        reasons.append(f"critical_swap:{swap_used_gb}GB")
    elif swap_used_gb >= 2.0:
        reasons.append(f"elevated_swap:{swap_used_gb}GB")
    if load_per_core >= 1.6:
        reasons.append(f"critical_cpu_load:{eff_load}/{cores}c")
    elif load_per_core >= 1.1:
        reasons.append(f"high_cpu_load:{eff_load}/{cores}c")

    ps = process_summary or {"active_process_counts": {}, "cpu_hogs": []}
    if ps.get("cpu_hogs"):
        reasons.append(f"cpu_hogs_detected:{len(ps['cpu_hogs'])}")

    eff_vols = list(volumes) if volumes else [
        {"role": "workspace", "free_gb": disk_free_gb,
         "total_gb": max(disk_free_gb * 2.0, 100.0), "floor_gb": disk_floor_gb}
    ]
    cap_2d = _p2d.evaluate_2d_capacity(
        cpu_cores=cores,
        load_1m=load_1m,
        load_5m=load_5m,
        total_ram_gb=total_ram_gb,
        avail_ram_gb=avail_ram_gb,
        swap_used_gb=swap_used_gb,
        blocked_ewma=blocked_ewma,
        swap_out_mbps=swap_out_mbps,
        hog_count=len(ps.get("cpu_hogs") or []),
        prev_hog_samples=prev_hog_samples,
        volumes=eff_vols,
        io_stress=io_stress,
        io_mode=io_mode,
    )
    allowed_2d = cap_2d["allowed_tiers"]
    disk_crit = cap_2d["disk"]["level"] == "critical"

    if disk_free_gb < disk_floor_gb or avail_ram_gb < 2.5 or swap_used_gb >= 6.0 or load_per_core >= 1.6:
        pressure = "critical"
    elif avail_ram_gb < 4.5 or swap_used_gb >= 2.0 or load_per_core >= 1.1 or disk_free_gb < (disk_floor_gb + 7.0):
        pressure = "high"
    elif avail_ram_gb < 7.0 or load_per_core >= 0.7:
        pressure = "moderate"
    else:
        pressure = "healthy"

    safe_workers: Dict[str, int] = {}
    for wclass, req in WORKLOAD_PROFILES.items():
        if wclass == "remote_offload":
            safe_workers[wclass] = min(16 if pressure == "critical" else 30, int(allowed_2d["C0"]))
            continue
        if pressure == "critical":
            safe_workers[wclass] = 0
            continue
        cpu_cap = int(math.floor(usable_cpu / req["cpu_cores"])) if req["cpu_cores"] > 0 else 0
        ram_cap = int(math.floor(usable_ram / req["ram_gb"])) if req["ram_gb"] > 0 else 0
        dsk_cap = int(math.floor(usable_disk / req["disk_gb"])) if req["disk_gb"] > 0 else 0
        cap = max(0, min(cpu_cap, ram_cap, dsk_cap))
        if pressure == "high":
            cap = min(cap, 2 if wclass == "llm_io" else (1 if wclass == "code_edit" else 0))
        if wclass == "heavy_build":
            cap = min(cap, int(allowed_2d["C2"]), int(allowed_2d["D2"]))
        elif wclass == "code_edit":
            cap = min(cap, int(allowed_2d["C1"]), int(allowed_2d["D2"] if disk_crit else allowed_2d["D1"]))
        elif wclass == "llm_io":
            cap = min(cap, int(allowed_2d["D0"]))
        safe_workers[wclass] = cap

    if pressure == "critical":
        wave0_local = 0
    elif pressure == "high":
        wave0_local = min(1, safe_workers["llm_io"])
    else:
        wave0_local = min(
            wave0_max,
            max(1 if safe_workers["llm_io"] >= 1 else 0, int(math.floor(safe_workers["llm_io"] * wave0_ratio))),
        )

    remote_overflow = pressure in ("high", "critical") or safe_workers["code_edit"] <= 1

    return {
        "schema_version": "swarm-it.capacity.v1",
        "generated_at": fmt_iso(now),
        "host": {
            "os": platform.system().lower(),
            "cpu_cores": cores,
            "load_1m": round(load_1m, 2),
            "load_5m": round(load_5m, 2),
            "load_15m": round(load_15m, 2),
            "effective_load": eff_load,
            "load_per_core": load_per_core,
            "total_ram_gb": round(total_ram_gb, 2),
            "avail_ram_gb": round(avail_ram_gb, 2),
            "swap_used_gb": round(swap_used_gb, 2),
            "disk_free_gb": round(disk_free_gb, 2),
            "disk_floor_gb": disk_floor_gb,
        },
        "headroom": {
            "usable_cpu_cores": usable_cpu,
            "usable_ram_gb": usable_ram,
            "usable_disk_gb": usable_disk,
            "reserve_cpu_cores": reserve_cpu,
            "reserve_ram_gb": reserve_ram,
        },
        "pressure_level": pressure,
        "capacity_2d": cap_2d,
        "reasons": reasons,
        "safe_additional_workers": safe_workers,
        "wave0_vanguard_budget": {
            "max_local_workers": wave0_local,
            "max_remote_workers": min(wave0_max, safe_workers["remote_offload"]),
            "cpu_budget_cores": round(usable_cpu * wave0_ratio, 2) if pressure != "critical" else 0.0,
            "ram_budget_gb": round(usable_ram * wave0_ratio, 2) if pressure != "critical" else 0.0,
        },
        "remote_overflow_recommended": remote_overflow,
        "processes": ps,
    }


def probe_machine_capacity(
    *,
    disk_path: str = "~",
    disk_floor_gb: float = DEFAULT_DISK_FLOOR_GB,
    wave0_ratio: float = DEFAULT_WAVE0_RATIO,
    wave0_max: int = DEFAULT_WAVE0_MAX,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Read-only live host probe (<200ms) for macOS and Linux."""
    sys_name = platform.system().lower()
    cores = os.cpu_count() or 4
    l1, l5, l15 = _p2d.safe_getloadavg()

    total_ram_gb = 16.0
    avail_ram_gb = 8.0
    swap_used_gb = 0.0

    if sys_name == "darwin":
        phys = _run_cmd_text(["sysctl", "-n", "hw.physicalcpu"]).strip()
        if phys.isdigit() and int(phys) > 0:
            cores = int(phys)
        mem_b = _run_cmd_text(["sysctl", "-n", "hw.memsize"]).strip()
        if mem_b.isdigit() and int(mem_b) > 0:
            total_ram_gb = round(int(mem_b) / (1024.0 ** 3), 2)
        vm_out = _run_cmd_text(["vm_stat"])
        if vm_out:
            avail_ram_gb = _parse_macos_vm_stat(vm_out, total_ram_gb)
        swap_out = _run_cmd_text(["sysctl", "vm.swapusage"])
        if swap_out:
            swap_used_gb = _parse_macos_swap_gb(swap_out)
    elif os.path.isfile("/proc/meminfo"):
        try:
            mem_text = pathlib.Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace")
            total_ram_gb, avail_ram_gb, swap_used_gb = _parse_linux_meminfo(mem_text)
        except OSError:
            pass
    elif sys_name == "windows":
        total_ram_gb, avail_ram_gb = _p2d.probe_windows_ram_gb()

    expanded = os.path.expanduser(disk_path)
    try:
        du = shutil.disk_usage(expanded if os.path.exists(expanded) else os.path.abspath(os.sep))
        disk_free_gb = round(du.free / (1024.0 ** 3), 2)
    except OSError:
        disk_free_gb = 50.0

    ps_out = "" if sys_name == "windows" else _run_cmd_text(["ps", "-eo", "pcpu,rss,comm"])
    ps_summary = _parse_ps_summary(ps_out) if ps_out else {"active_process_counts": {}, "cpu_hogs": []}
    blocked_ewma = _p2d.probe_linux_procs_blocked()
    io_stress, io_mode = _p2d.probe_linux_io_stress()
    vols = _p2d.probe_volumes([("workspace", expanded)])

    return compute_machine_capacity(
        cpu_cores=cores,
        load_1m=l1,
        load_5m=l5,
        load_15m=l15,
        total_ram_gb=total_ram_gb,
        avail_ram_gb=avail_ram_gb,
        swap_used_gb=swap_used_gb,
        disk_free_gb=disk_free_gb,
        process_summary=ps_summary,
        disk_floor_gb=disk_floor_gb,
        wave0_ratio=wave0_ratio,
        wave0_max=wave0_max,
        now_ts=now_ts,
        blocked_ewma=blocked_ewma,
        volumes=vols,
        io_stress=io_stress,
        io_mode=io_mode,
    )


def render_capacity_md(cap: Dict[str, Any]) -> str:
    h = cap["host"]
    hr = cap["headroom"]
    sw = cap["safe_additional_workers"]
    w0 = cap["wave0_vanguard_budget"]
    lines = [
        "# Swarm-It Host Capacity Estimate",
        "",
        f"- Generated: `{cap['generated_at']}` | Pressure: **`{cap['pressure_level'].upper()}`** | "
        f"Remote overflow recommended: **`{cap['remote_overflow_recommended']}`**",
        f"- Host: **{h['cpu_cores']}c** (load `{h['load_1m']}/{h['load_5m']}/{h['load_15m']}`, "
        f"eff `{h['effective_load']}`, `{h['load_per_core']}x/core`) | "
        f"RAM **{h['avail_ram_gb']}/{h['total_ram_gb']} GB** free (swap `{h['swap_used_gb']} GB`) | "
        f"Disk **{h['disk_free_gb']} GB** free (floor `{h['disk_floor_gb']} GB`)",
        f"- Usable headroom (20% CPU + 15% RAM reserved): **{hr['usable_cpu_cores']}c**, "
        f"**{hr['usable_ram_gb']} GB RAM**, **{hr['usable_disk_gb']} GB disk**",
        f"- Wave-0 budget (max 40%): up to **{w0['max_local_workers']} local** + "
        f"**{w0['max_remote_workers']} remote** vanguard tasks",
        "",
        "| Workload Class | Est CPU/Worker | Est RAM/Worker | Safe Additional Workers |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for wclass, req in WORKLOAD_PROFILES.items():
        lines.append(f"| `{wclass}` | {req['cpu_cores']}c | {req['ram_gb']} GB | **{sw.get(wclass, 0)}** |")
    if cap["reasons"]:
        lines.extend(["", f"- Signals: {', '.join(cap['reasons'])}"])
    hogs = (cap.get("processes") or {}).get("cpu_hogs") or []
    if hogs:
        hog_str = ", ".join(f"`{x['proc']}` ({x['cpu_pct']}% CPU, {x['ram_gb']}GB)" for x in hogs)
        lines.append(f"- Active CPU hogs (>=150%): {hog_str}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 2: Historical duration profiler (`profile`)
# ---------------------------------------------------------------------------

def classify_session_category(
    duration_min: float,
    steps: int,
    tool_calls: int,
    user_turns: int,
    has_subagent: bool,
    model_family: str,
) -> str:
    """Classify a session structurally without storing or inspecting prompt text."""
    if has_subagent or (steps >= 80 and duration_min >= 25.0):
        return "long_orchestration"
    if duration_min <= 3.0 and tool_calls <= 4 and user_turns <= 2:
        return "micro_qa"
    if duration_min <= 12.0 and tool_calls <= 20:
        if any(k in model_family for k in ("lean", "flash", "haiku")) or tool_calls <= 6:
            return "fast_edit_or_check"
        return "research_or_audit"
    if tool_calls >= 12 and duration_min >= 12.0:
        return "deep_impl_or_debug"
    if duration_min <= 20.0:
        return "research_or_audit"
    return "deep_impl_or_debug"


def _parse_antigravity_file(path: str, idle_gap_sec: float) -> Optional[Dict[str, Any]]:
    timestamps: List[float] = []
    steps = 0
    user_turns = 0
    tool_calls = 0
    has_subagent = False
    tokens = 0
    models: collections.Counter[str] = collections.Counter()
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if not ln.strip():
                    continue
                steps += 1
                if len(ln) > LARGE_LINE_BYTES:
                    m_ts = _TS_RE.search(ln)
                    if m_ts:
                        ts = parse_ts(m_ts.group(1))
                        if ts:
                            timestamps.append(ts)
                    m_tp = _TYPE_RE.search(ln)
                    if m_tp and m_tp.group(1) == "USER_INPUT":
                        user_turns += 1
                    m_md = _MODEL_RE.search(ln)
                    if m_md:
                        models[normalize_model_family(m_md.group(1))] += 1
                    for rx in (_IN_TOK_RE, _OUT_TOK_RE, _CACHE_TOK_RE):
                        m_tk = rx.search(ln)
                        if m_tk:
                            tokens += int(m_tk.group(1))
                    if "invoke_subagent" in ln or '"swarm"' in ln:
                        has_subagent = True
                    continue
                try:
                    obj = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                ts = parse_ts(obj.get("created_at") or obj.get("timestamp"))
                if ts:
                    timestamps.append(ts)
                if obj.get("type") == "USER_INPUT":
                    user_turns += 1
                if obj.get("model"):
                    models[normalize_model_family(obj.get("model"))] += 1
                for tk_key in ("input_tokens", "output_tokens", "cache_read_tokens"):
                    val = obj.get(tk_key)
                    if isinstance(val, (int, float)) and val > 0:
                        tokens += int(val)
                tcs = obj.get("tool_calls")
                if isinstance(tcs, list):
                    tool_calls += len(tcs)
                    for tc in tcs:
                        if isinstance(tc, dict):
                            nm = str(tc.get("name") or tc.get("function") or "")
                            if nm in ("invoke_subagent", "swarm", "run_workflow"):
                                has_subagent = True
    except OSError:
        return None
    if len(timestamps) < 2:
        return None
    active_sec, wall_sec = active_span_sec(timestamps, idle_gap_sec)
    if active_sec < 1.0:
        return None
    top_model = models.most_common(1)[0][0] if models else "unknown"
    dur_min = active_sec / 60.0
    return {
        "source": "antigravity",
        "duration_min": dur_min,
        "wall_min": wall_sec / 60.0,
        "tokens": tokens,
        "steps": steps,
        "tool_calls": tool_calls,
        "model_family": top_model,
        "category": classify_session_category(dur_min, steps, tool_calls, user_turns, has_subagent, top_model),
        "ended_at": max(timestamps),
    }


def _parse_claude_file(path: str, idle_gap_sec: float) -> Optional[Dict[str, Any]]:
    timestamps: List[float] = []
    steps = 0
    user_turns = 0
    tool_calls = 0
    has_subagent = False
    tokens = 0
    models: collections.Counter[str] = collections.Counter()
    exact_active_sec: Optional[float] = None
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if not ln.strip():
                    continue
                steps += 1
                if len(ln) > LARGE_LINE_BYTES:
                    m_ts = _TS_RE.search(ln)
                    if m_ts:
                        ts = parse_ts(m_ts.group(1))
                        if ts:
                            timestamps.append(ts)
                    continue
                try:
                    obj = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                tp = obj.get("type")
                if tp == "cost-state":
                    td = obj.get("totalDuration")
                    if isinstance(td, (int, float)) and td > 0:
                        exact_active_sec = float(td) / 1000.0
                    mu = obj.get("modelUsage")
                    if isinstance(mu, dict):
                        for mk, mv in mu.items():
                            models[normalize_model_family(mk)] += 1
                            if isinstance(mv, dict):
                                for tk_key in (
                                    "inputTokens",
                                    "outputTokens",
                                    "cacheReadInputTokens",
                                    "cacheCreationInputTokens",
                                ):
                                    tv = mv.get(tk_key)
                                    if isinstance(tv, (int, float)) and tv > 0:
                                        tokens += int(tv)
                    st = parse_ts(obj.get("startTime"))
                    if st:
                        timestamps.append(st)
                    continue
                ts = parse_ts(obj.get("timestamp") or obj.get("created_at"))
                if ts:
                    timestamps.append(ts)
                if tp == "user":
                    user_turns += 1
                elif tp == "assistant":
                    rm = obj.get("requestedModel")
                    if rm:
                        models[normalize_model_family(rm)] += 1
                    msg = obj.get("message")
                    if isinstance(msg, dict):
                        content = msg.get("content")
                        if isinstance(content, list):
                            for blk in content:
                                if isinstance(blk, dict) and blk.get("type") == "tool_use":
                                    tool_calls += 1
                                    if blk.get("name") in ("Agent", "Task"):
                                        has_subagent = True
                        if tokens == 0 and isinstance(msg.get("usage"), dict):
                            u = msg["usage"]
                            for uk in ("input_tokens", "output_tokens", "cache_read_input_tokens"):
                                uv = u.get(uk)
                                if isinstance(uv, (int, float)) and uv > 0:
                                    tokens += int(uv)
    except OSError:
        return None
    active_sec, wall_sec = active_span_sec(timestamps, idle_gap_sec)
    if exact_active_sec is not None and exact_active_sec >= 1.0:
        dur_sec = exact_active_sec
    elif active_sec >= 1.0:
        dur_sec = active_sec
    else:
        return None
    top_model = models.most_common(1)[0][0] if models else "claude-sonnet"
    dur_min = dur_sec / 60.0
    return {
        "source": "claude",
        "duration_min": dur_min,
        "wall_min": max(wall_sec / 60.0, dur_min),
        "tokens": tokens,
        "steps": steps,
        "tool_calls": tool_calls,
        "model_family": top_model,
        "category": classify_session_category(dur_min, steps, tool_calls, user_turns, has_subagent, top_model),
        "ended_at": max(timestamps) if timestamps else None,
    }


def _parse_codex_file(path: str, idle_gap_sec: float) -> Optional[Dict[str, Any]]:
    timestamps: List[float] = []
    steps = 0
    user_turns = 0
    tool_calls = 0
    has_subagent = False
    max_total_tokens = 0
    model_family = "codex"
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                if not ln.strip():
                    continue
                steps += 1
                if len(ln) > LARGE_LINE_BYTES:
                    m_ts = _TS_RE.search(ln)
                    if m_ts:
                        ts = parse_ts(m_ts.group(1))
                        if ts:
                            timestamps.append(ts)
                    continue
                try:
                    obj = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                ts = parse_ts(obj.get("timestamp"))
                if ts:
                    timestamps.append(ts)
                tp = obj.get("type")
                payload = obj.get("payload")
                if not isinstance(payload, dict):
                    continue
                if tp in ("session_meta", "turn_context") and payload.get("model"):
                    model_family = normalize_model_family(payload.get("model"))
                elif tp == "event_msg":
                    pt = payload.get("type")
                    if pt == "task_started":
                        user_turns += 1
                    elif pt == "token_count":
                        info = payload.get("info")
                        if isinstance(info, dict):
                            usage = info.get("total_token_usage")
                            if isinstance(usage, dict):
                                tot = usage.get("total_tokens")
                                if isinstance(tot, (int, float)) and int(tot) > max_total_tokens:
                                    max_total_tokens = int(tot)
                elif tp == "response_item":
                    pt = payload.get("type")
                    if pt in ("function_call", "custom_tool_call"):
                        tool_calls += 1
                        if "spawn_agent" in str(payload.get("name") or ""):
                            has_subagent = True
    except OSError:
        return None
    if len(timestamps) < 2:
        return None
    active_sec, wall_sec = active_span_sec(timestamps, idle_gap_sec)
    if active_sec < 1.0:
        return None
    dur_min = active_sec / 60.0
    return {
        "source": "codex",
        "duration_min": dur_min,
        "wall_min": wall_sec / 60.0,
        "tokens": max_total_tokens,
        "steps": steps,
        "tool_calls": tool_calls,
        "model_family": model_family,
        "category": classify_session_category(dur_min, steps, tool_calls, user_turns, has_subagent, model_family),
        "ended_at": max(timestamps),
    }


def _extract_record_duration_min(obj: Dict[str, Any]) -> Optional[float]:
    for key in ("duration_min", "actual_min"):
        if isinstance(obj.get(key), (int, float)) and float(obj[key]) > 0:
            return float(obj[key])
    if isinstance(obj.get("duration_sec"), (int, float)) and float(obj["duration_sec"]) > 0:
        return float(obj["duration_sec"]) / 60.0
    s_ts = parse_ts(obj.get("started_at"))
    e_ts = parse_ts(obj.get("ended_at"))
    if s_ts is not None and e_ts is not None and e_ts > s_ts:
        return (e_ts - s_ts) / 60.0
    return None


def _parse_custom_jsonl(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    obj = json.loads(ln)
                except json.JSONDecodeError:
                    continue
                if not isinstance(obj, dict):
                    continue
                dur_min = _extract_record_duration_min(obj)
                if dur_min is None or dur_min <= 0:
                    continue
                tokens = obj.get("tokens")
                tok_val = int(tokens) if isinstance(tokens, (int, float)) and tokens > 0 else 0
                if tok_val == 0 and isinstance(obj.get("tokens_k"), (int, float)) and obj["tokens_k"] > 0:
                    tok_val = int(round(float(obj["tokens_k"]) * 1000.0))
                cat = str(obj.get("category") or obj.get("task_type") or "unknown").strip() or "unknown"
                mf = normalize_model_family(obj.get("model"))
                records.append(
                    {
                        "source": str(obj.get("source") or "custom"),
                        "duration_min": dur_min,
                        "wall_min": (
                            float(obj["wall_min"]) if isinstance(obj.get("wall_min"), (int, float)) else dur_min
                        ),
                        "tokens": tok_val,
                        "steps": int(obj.get("steps", 0) or 0),
                        "tool_calls": int(obj.get("tool_calls", 0) or 0),
                        "model_family": mf,
                        "category": cat,
                        "ended_at": parse_ts(obj.get("ended_at") or obj.get("created_at")),
                    }
                )
    except OSError:
        return []
    return records


def summarize_durations(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    if not records:
        return {
            "count": 0,
            "p25_min": 0.0,
            "p50_min": 0.0,
            "p75_min": 0.0,
            "p90_min": 0.0,
            "max_min": 0.0,
            "mean_min": 0.0,
            "tail_ratio": 0.0,
            "tail_class": "insufficient_data",
            "recommended_lane": "fast",
            "p50_tokens": 0,
            "p90_tokens": 0,
        }
    durs = sorted(float(r["duration_min"]) for r in records)
    toks = sorted(int(r["tokens"]) for r in records if int(r.get("tokens", 0)) > 0)
    p25 = percentile(durs, 25)
    p50 = percentile(durs, 50)
    p75 = percentile(durs, 75)
    p90 = percentile(durs, 90)
    tail_ratio = round(p90 / p50, 2) if p50 > 0 else 0.0
    if tail_ratio >= 3.0:
        tail_class = "heavy_tail"
    elif tail_ratio >= 1.8:
        tail_class = "moderate"
    else:
        tail_class = "tight"
    lane = "tail" if (p90 >= 45.0 or (p90 >= 15.0 and tail_ratio >= 2.5)) else "fast"
    return {
        "count": len(durs),
        "p25_min": round(p25, 2),
        "p50_min": round(p50, 2),
        "p75_min": round(p75, 2),
        "p90_min": round(p90, 2),
        "max_min": round(durs[-1], 2),
        "mean_min": round(sum(durs) / len(durs), 2),
        "tail_ratio": tail_ratio,
        "tail_class": tail_class,
        "recommended_lane": lane,
        "p50_tokens": int(round(percentile(toks, 50))) if toks else 0,
        "p90_tokens": int(round(percentile(toks, 90))) if toks else 0,
    }


def _collect_recent_files(pattern: str, cutoff_ts: Optional[float], max_files: int) -> List[str]:
    paths = glob.glob(os.path.expanduser(pattern), recursive=True)
    dated: List[Tuple[float, str]] = []
    for p in paths:
        try:
            mt = os.path.getmtime(p)
        except OSError:
            continue
        if cutoff_ts is not None and mt < cutoff_ts:
            continue
        dated.append((mt, p))
    dated.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in dated[:max_files]]


def run_profile(
    sources: Sequence[str],
    *,
    custom_jsonl: Sequence[str] = (),
    recent_days: Optional[float] = 30.0,
    max_files_per_source: int = 200,
    idle_gap_sec: float = DEFAULT_IDLE_GAP_SEC,
    now_ts: Optional[float] = None,
    antigravity_glob: str = "~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl",
    claude_glob: Optional[str] = None,
    codex_glob: Optional[str] = None,
) -> Dict[str, Any]:
    now = now_ts if now_ts is not None else dt.datetime.now(dt.timezone.utc).timestamp()
    cutoff = (now - recent_days * 86400.0) if (recent_days is not None and recent_days > 0) else None
    src_set = {s.strip().lower() for s in sources if s.strip()}

    records: List[Dict[str, Any]] = []
    scanned_counts: Dict[str, int] = {}

    if "antigravity" in src_set:
        files = _collect_recent_files(antigravity_glob, cutoff, max_files_per_source)
        scanned_counts["antigravity"] = len(files)
        for fp in files:
            rec = _parse_antigravity_file(fp, idle_gap_sec)
            if rec:
                records.append(rec)

    if "claude" in src_set:
        files = _collect_recent_files(
            claude_glob or os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude", "projects/*/*.jsonl"),
            cutoff, max_files_per_source,
        )
        scanned_counts["claude"] = len(files)
        for fp in files:
            rec = _parse_claude_file(fp, idle_gap_sec)
            if rec:
                records.append(rec)

    if "codex" in src_set:
        files = _collect_recent_files(
            codex_glob or os.path.join(os.environ.get("CODEX_HOME") or "~/.codex", "sessions/**/*.jsonl"),
            cutoff, max_files_per_source,
        )
        scanned_counts["codex"] = len(files)
        for fp in files:
            rec = _parse_codex_file(fp, idle_gap_sec)
            if rec:
                records.append(rec)

    if custom_jsonl:
        custom_recs = 0
        for cp in custom_jsonl:
            parsed = _parse_custom_jsonl(cp)
            records.extend(parsed)
            custom_recs += len(parsed)
        scanned_counts["custom_jsonl_records"] = custom_recs

    by_cat: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_src: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    by_model: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in records:
        by_cat[r["category"]].append(r)
        by_src[r["source"]].append(r)
        by_model[r["model_family"]].append(r)

    return {
        "schema_version": "swarm-it.profile.v1",
        "generated_at": fmt_iso(now),
        "params": {
            "sources": sorted(src_set),
            "recent_days": recent_days,
            "max_files_per_source": max_files_per_source,
            "idle_gap_sec": idle_gap_sec,
        },
        "scanned_files": scanned_counts,
        "sample_count": len(records),
        "overall": summarize_durations(records),
        "by_category": {k: summarize_durations(v) for k, v in sorted(by_cat.items())},
        "by_source": {k: summarize_durations(v) for k, v in sorted(by_src.items())},
        "by_model_family": {k: summarize_durations(v) for k, v in sorted(by_model.items())},
        "privacy_note": "Aggregate numeric stats only; no prompts, file paths, cwd, or credentials.",
    }


def render_profile_md(profile: Dict[str, Any]) -> str:
    ov = profile["overall"]
    lines = [
        "# Swarm-It Duration Profile",
        "",
        f"- Generated: `{profile['generated_at']}` | Samples: **{profile['sample_count']}** | "
        f"Idle gap cap: `{profile['params']['idle_gap_sec']}s`",
        f"- Overall: P25 `{ov['p25_min']}m` | P50 `{ov['p50_min']}m` | P75 `{ov['p75_min']}m` | "
        f"P90 `{ov['p90_min']}m` | Max `{ov['max_min']}m` | Tail `{ov['tail_ratio']}x` ({ov['tail_class']})",
        "",
        "## By Category",
        "",
        "| Category | N | P25 (m) | P50 (m) | P75 (m) | P90 (m) | Max (m) | Tail (P90/P50) | Lane |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for cat, st in profile["by_category"].items():
        lines.append(
            f"| `{cat}` | {st['count']} | {st['p25_min']} | {st['p50_min']} | {st['p75_min']} | "
            f"{st['p90_min']} | {st['max_min']} | {st['tail_ratio']}x | `{st['recommended_lane']}` |"
        )
    lines.extend(
        [
            "",
            "## By Source",
            "",
            "| Source | N | P50 (m) | P90 (m) | Max (m) | Tail | P50 Tokens | P90 Tokens |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for src, st in profile["by_source"].items():
        lines.append(
            f"| `{src}` | {st['count']} | {st['p50_min']} | {st['p90_min']} | {st['max_min']} | "
            f"{st['tail_ratio']}x | {st['p50_tokens']} | {st['p90_tokens']} |"
        )
    if ov["max_min"] > 360.0:
        lines.extend(
            [
                "",
                "- Note: `max_min > 360m` detected — long-running listeners may inflate `long_orchestration`; "
                "lower `--idle-gap-sec` or feed `--custom-jsonl` for tighter calibration.",
            ]
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 3: Multi-pool quota census (`census`)
# ---------------------------------------------------------------------------

def _enrich_pool(raw: Dict[str, Any], now_ts: float, default_reserve_pct: float) -> Dict[str, Any]:
    pool = strip_sensitive_keys(dict(raw))
    pid = str(pool.get("id") or "unnamed-pool")
    provider = str(pool.get("provider") or "custom")
    models = pool.get("models") if isinstance(pool.get("models"), list) else []
    model_tier = infer_pool_tier(models, pool.get("model_tier"), pool.get("engine"))
    online = bool(pool.get("online", True))
    blocked = bool(pool.get("blocked", False))
    block_reason = pool.get("block_reason")
    authorized_paid = bool(pool.get("authorized_paid", False))
    is_metered_paid = bool(pool.get("is_metered_paid", False))

    rem = pool.get("remaining_pct")
    used = pool.get("used_pct")
    remaining_pct: Optional[float]
    if isinstance(rem, (int, float)):
        remaining_pct = max(0.0, min(100.0, float(rem)))
    elif isinstance(used, (int, float)):
        remaining_pct = max(0.0, min(100.0, 100.0 - float(used)))
    else:
        remaining_pct = None

    policy_floor = float(pool.get("policy_stop_below_pct", 0.0) or 0.0)
    reserve_pct = max(
        default_reserve_pct,
        float(pool.get("reserve_pct", default_reserve_pct) or 0.0),
        policy_floor,
    )

    reset_ts = parse_ts(pool.get("reset_at") or pool.get("resets_at"))
    reset_passed_stale = False
    minutes_to_reset: Optional[float] = None
    if reset_ts is not None:
        raw_delta_min = (reset_ts - now_ts) / 60.0
        if raw_delta_min < -1.0:
            reset_passed_stale = True
            minutes_to_reset = None
        else:
            minutes_to_reset = max(0.0, raw_delta_min)
    elif isinstance(pool.get("minutes_to_reset"), (int, float)):
        minutes_to_reset = max(0.0, float(pool["minutes_to_reset"]))
        reset_ts = now_ts + minutes_to_reset * 60.0

    usable_pct: Optional[float] = None
    if remaining_pct is not None:
        usable_pct = round(max(0.0, remaining_pct - reserve_pct), 2)

    target_burn_pct_per_hr: Optional[float] = None
    if usable_pct is not None and minutes_to_reset is not None and minutes_to_reset > 0:
        target_burn_pct_per_hr = round(usable_pct / (minutes_to_reset / 60.0), 2)

    is_expiring = bool(pool.get("is_expiring", False))
    if (
        minutes_to_reset is not None
        and minutes_to_reset <= DEFAULT_EXPIRING_HORIZON_MIN
        and (usable_pct or 0.0) >= 10.0
    ):
        is_expiring = True

    urgency_factor = 1.0
    if usable_pct is not None and usable_pct > 0 and minutes_to_reset is not None:
        if minutes_to_reset <= 120.0:
            urgency_factor = 2.0
        elif minutes_to_reset <= DEFAULT_EXPIRING_HORIZON_MIN:
            urgency_factor = 1.5
        elif minutes_to_reset <= 1440.0 and usable_pct >= 30.0:
            urgency_factor = 1.25

    status_reasons: List[str] = []
    if not online:
        status_reasons.append("offline")
    if blocked:
        status_reasons.append(str(block_reason or "dispatch_blocked"))
    if is_metered_paid and not authorized_paid:
        status_reasons.append("paid_not_authorized")
    if remaining_pct is None:
        status_reasons.append("unknown_quota")
    elif usable_pct is not None and usable_pct <= 0.0:
        status_reasons.append("at_or_below_reserve")
    if reset_passed_stale:
        status_reasons.append("stale")
    elif minutes_to_reset is not None and minutes_to_reset <= 0.0:
        status_reasons.append("reset_imminent_or_passed")

    eligible = len(status_reasons) == 0

    default_init = 2 if model_tier == "flagship" else (4 if model_tier == "standard" else 6)
    init_conc = max(1, int(pool.get("initial_concurrency", default_init)))
    max_conc = max(init_conc, int(pool.get("max_concurrency", init_conc * 2)))
    if not eligible:
        rec_init, rec_max = 0, 0
    elif minutes_to_reset is not None and minutes_to_reset <= 180.0 and (usable_pct or 0.0) >= 25.0:
        rec_init, rec_max = min(max_conc, init_conc + 1), max_conc
    else:
        rec_init, rec_max = init_conc, max_conc

    price_mult = max(0.1, float(pool.get("peak_hour_multiplier", pool.get("price_factor", 1.0)) or 1.0))
    return {
        "id": pid,
        "provider": provider,
        "source": str(pool.get("source") or "manual"),
        "pool_type": str(pool.get("pool_type") or ("cli" if provider.startswith("local-") else "pool")),
        "model_tier": model_tier,
        "models": [str(m) for m in models],
        "online": online,
        "eligible": eligible,
        "status": "eligible" if eligible else "unavailable",
        "reasons": status_reasons,
        "remaining_pct": round(remaining_pct, 2) if remaining_pct is not None else None,
        "reserve_pct": round(reserve_pct, 2),
        "usable_pct": usable_pct,
        "reset_at": fmt_iso(reset_ts),
        "minutes_to_reset": round(minutes_to_reset, 1) if minutes_to_reset is not None else None,
        "target_burn_pct_per_hr": target_burn_pct_per_hr,
        "is_expiring": is_expiring,
        "urgency_factor": urgency_factor,
        "supports_local": bool(pool.get("supports_local", provider in ("antigravity", "local-codex", "local-claude"))),
        "supports_remote": bool(pool.get("supports_remote", provider in ("remote-queue", "remote-worker", "api"))),
        "authorized_paid": authorized_paid,
        "is_metered_paid": is_metered_paid,
        "peak_hour_multiplier": price_mult,
        "price_factor": price_mult,
        "queue_wait_p90_min": max(0.0, float(pool.get("queue_wait_p90_min", 0.0) or 0.0)),
        "token_capacity_k": float(pool.get("token_capacity_k", 3000.0)),
        "concurrency_advice": {
            "initial": rec_init,
            "max": rec_max,
            "tail_slots": max(1, rec_init // 3) if rec_init > 0 else 0,
            "backoff_factor": DEFAULT_BACKOFF_FACTOR,
            "recover_after": DEFAULT_RECOVER_AFTER,
        },
        "telemetry_at": pool.get("telemetry_at"),
    }


def parse_remote_queue_payload(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract non-secret pool records from a compatible queue CLI's JSON status output."""
    pools: List[Dict[str, Any]] = []
    global_policy = payload.get("global_policy") if isinstance(payload.get("global_policy"), dict) else {}
    global_stop = float(global_policy.get("stop_dispatch_below_pct", DEFAULT_RESERVE_PCT) or DEFAULT_RESERVE_PCT)
    global_paused = bool(global_policy.get("dispatch_paused", False))

    for m in payload.get("machines", []) if isinstance(payload.get("machines"), list) else []:
        if not isinstance(m, dict):
            continue
        mid = str(m.get("id") or m.get("name") or "node-a")
        online = bool(m.get("online", False))
        meta = m.get("metadata") if isinstance(m.get("metadata"), dict) else {}
        ap = meta.get("agent_profile") if isinstance(meta.get("agent_profile"), dict) else {}
        wk = meta.get("worker") if isinstance(meta.get("worker"), dict) else {}
        engine = str(ap.get("harness") or wk.get("engine") or "")
        dg = m.get("dispatch_gate") if isinstance(m.get("dispatch_gate"), dict) else {}
        qp = m.get("quota_policy") if isinstance(m.get("quota_policy"), dict) else {}
        blocked = bool(dg.get("blocked", False)) or bool(qp.get("dispatch_paused", False)) or global_paused
        block_reason = dg.get("reason") or ("dispatch_paused" if (qp.get("dispatch_paused") or global_paused) else None)
        stop_pct = max(global_stop, float(dg.get("effective_stop_below_pct", global_stop) or global_stop))
        raw_max = meta.get("max_concurrent", m.get("max_concurrent"))
        raw_avail = meta.get("available_slots", m.get("available_slots", dg.get("available_slots")))
        raw_act = meta.get("active_claims", 0)
        mc = int(raw_max) if isinstance(raw_max, (int, float)) and not isinstance(raw_max, bool) else None
        av = int(raw_avail) if isinstance(raw_avail, (int, float)) and not isinstance(raw_avail, bool) else None
        act = int(raw_act) if isinstance(raw_act, (int, float)) and not isinstance(raw_act, bool) else 0
        eff_av = max(0, av) if av is not None else (max(0, mc - max(0, act)) if mc is not None else None)
        if mc is not None or eff_av is not None:
            r_max = max(0, mc if mc is not None else int(eff_av or 0))
            r_init = min(r_max, int(eff_av)) if eff_av is not None else min(2, r_max)
            blocked = blocked or r_max == 0 or (eff_av is not None and eff_av <= 0)
        else:
            r_init, r_max = 2, 4

        quotas = m.get("quotas") if isinstance(m.get("quotas"), list) else []
        if not quotas and isinstance(m.get("quota"), dict):
            quotas = [m["quota"]]
        if not quotas:
            rem = dg.get("remaining_pct")
            used = dg.get("used_pct")
            if rem is not None or used is not None or online:
                pools.append(
                    {
                        "id": f"remote-{mid}",
                        "provider": "remote-queue",
                        "source": "queue_cli",
                        "engine": engine or str(dg.get("provider") or "claude-opus"),
                        "models": [str(dg.get("provider") or engine or "claude-opus")],
                        "online": online,
                        "blocked": blocked,
                        "block_reason": block_reason,
                        "remaining_pct": rem,
                        "used_pct": used,
                        "reset_at": dg.get("reset_at"),
                        "policy_stop_below_pct": stop_pct,
                        "supports_local": False,
                        "supports_remote": True,
                        "initial_concurrency": r_init,
                        "max_concurrency": r_max,
                    }
                )
            continue

        for q in quotas:
            if not isinstance(q, dict):
                continue
            prov = str(q.get("provider") or engine or "claude-opus")
            q_blocked = (
                blocked
                or bool(q.get("blocked", False))
                or str(q.get("status") or "").lower() in ("exhausted", "blocked")
            )
            rem = q.get("remaining_pct")
            used = q.get("used_pct") if q.get("used_pct") is not None else q.get("used_percent")
            pools.append(
                {
                    "id": f"remote-{mid}-{prov}",
                    "provider": "remote-queue",
                    "source": "queue_cli",
                    "engine": prov,
                    "models": [prov],
                    "online": online,
                    "blocked": q_blocked,
                    "block_reason": block_reason if blocked else (q.get("status") if q_blocked else None),
                    "remaining_pct": rem,
                    "used_pct": used,
                    "reset_at": q.get("reset_at") or q.get("resets_at") or dg.get("reset_at"),
                    "policy_stop_below_pct": stop_pct,
                    "supports_local": False,
                    "supports_remote": True,
                    "initial_concurrency": r_init,
                    "max_concurrency": r_max,
                    "telemetry_at": q.get("updated_at") or m.get("last_seen_at"),
                }
            )
    return pools


def probe_remote_queue_quota(mb_cli: str, timeout_sec: float = 10.0) -> Tuple[List[Dict[str, Any]], List[str]]:
    if not mb_cli:
        return ([], [])
    expanded = os.path.expanduser(mb_cli)
    if not os.path.isfile(expanded):
        return ([], ["queue_cli_not_found"])
    low = expanded.lower()
    cmd = (
        ["node", expanded, "quota", "status"]
        if low.endswith((".js", ".mjs", ".cjs"))
        else ([sys.executable, "-B", expanded, "quota", "status"] if low.endswith(".py")
              else [expanded, "quota", "status"])
    )
    try:
        proc = subprocess.run(_io.wrap_win_cmd(cmd), capture_output=True, text=True, timeout=timeout_sec, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ([], [f"queue_probe_failed:{type(exc).__name__}"])
    if proc.returncode != 0:
        return ([], [f"queue_probe_exit_{proc.returncode}"])
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return ([], ["queue_probe_invalid_json"])
    if not isinstance(payload, dict):
        return ([], ["queue_probe_unexpected_shape"])
    return (parse_remote_queue_payload(payload), [])


def probe_local_codex_quota(
    codex_glob: Optional[str] = None, max_files: int = 15
) -> List[Dict[str, Any]]:
    files = _collect_recent_files(
        codex_glob or os.path.join(os.environ.get("CODEX_HOME") or "~/.codex", "sessions/**/*.jsonl"),
        None, max_files,
    )
    latest_ts = -1.0
    latest_rl: Optional[Dict[str, Any]] = None
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                for ln in f:
                    if '"rate_limits"' not in ln or not _RL_BLOCK_RE.search(ln):
                        continue
                    try:
                        obj = json.loads(ln)
                    except json.JSONDecodeError:
                        continue
                    payload = obj.get("payload")
                    if not isinstance(payload, dict) or payload.get("type") != "token_count":
                        continue
                    rl = payload.get("rate_limits")
                    if not isinstance(rl, dict):
                        continue
                    ts = parse_ts(obj.get("timestamp")) or 0.0
                    if ts >= latest_ts:
                        latest_ts = ts
                        latest_rl = rl
        except OSError:
            continue
    if latest_rl is None:
        return []

    pools: List[Dict[str, Any]] = []
    reached = latest_rl.get("rate_limit_reached_type")
    for win_name in ("primary", "secondary"):
        win = latest_rl.get(win_name)
        if not isinstance(win, dict):
            continue
        used = win.get("used_percent")
        if not isinstance(used, (int, float)):
            continue
        pools.append(
            {
                "id": f"local-codex-{win_name}",
                "provider": "local-codex",
                "pool_type": "cli",
                "source": "codex_telemetry",
                "engine": "codex",
                "models": ["codex", "gpt-5"],
                "model_tier": "flagship",
                "online": True,
                "blocked": bool(reached),
                "block_reason": str(reached) if reached else None,
                "used_pct": float(used),
                "remaining_pct": max(0.0, 100.0 - float(used)),
                "reset_at": win.get("resets_at"),
                "window_minutes": win.get("window_minutes"),
                "supports_local": True,
                "supports_remote": False,
                "initial_concurrency": 2,
                "max_concurrency": 4,
                "telemetry_at": fmt_iso(latest_ts) if latest_ts > 0 else None,
            }
        )
    return pools


def probe_local_claude_quota(
    claude_glob: Optional[str] = None, max_files: int = 15
) -> List[Dict[str, Any]]:
    files = _collect_recent_files(
        claude_glob or os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude", "projects/*/*.jsonl"),
        None, max_files,
    )
    latest_ts = -1.0
    latest_evt: Optional[Dict[str, Any]] = None
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8", errors="replace") as f:
                for ln in f:
                    if "rate_limit" not in ln:
                        continue
                    try:
                        obj = json.loads(ln)
                    except json.JSONDecodeError:
                        continue
                    if obj.get("type") != "rate_limit_event":
                        continue
                    ts = parse_ts(obj.get("timestamp")) or 0.0
                    if ts >= latest_ts:
                        latest_ts = ts
                        latest_evt = obj
        except OSError:
            continue
    if latest_evt is None:
        return []
    info = latest_evt.get("rate_limit_info") if isinstance(latest_evt.get("rate_limit_info"), dict) else latest_evt
    util = info.get("utilization")
    rem_pct = max(0.0, (1.0 - float(util)) * 100.0) if isinstance(util, (int, float)) else None
    blocked = str(info.get("status") or "").lower() in ("rejected", "rate_limited", "exhausted")
    return [
        {
            "id": "local-claude",
            "provider": "local-claude",
            "pool_type": "cli",
            "source": "claude_telemetry",
            "model_tier": "flagship",
            "models": ["claude-opus"],
            "online": True,
            "blocked": blocked,
            "block_reason": str(info.get("status")) if blocked else None,
            "remaining_pct": rem_pct,
            "reset_at": info.get("resetsAt") or info.get("resets_at"),
            "supports_local": True,
            "supports_remote": False,
            "telemetry_at": fmt_iso(latest_ts) if latest_ts > 0 else None,
        }
    ]


def load_pools_json(path: str) -> List[Dict[str, Any]]:
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict) and isinstance(raw.get("pools"), list):
        items = raw["pools"]
    else:
        raise ValueError("pools JSON must be a list or an object with a 'pools' list")
    return [dict(x, source=x.get("source") or "pools_json") for x in items if isinstance(x, dict)]


def _is_cli_reserve_triggered(
    raw: Dict[str, Any], enriched: Dict[str, Any], reserve_hint_pct: float
) -> bool:
    provider = str(enriched.get("provider") or "").lower()
    is_cli = (
        enriched.get("pool_type") == "cli"
        or provider.startswith("local-")
        or provider.endswith("-cli")
        or "codex" in provider
        or "claude" in provider
    )
    if not is_cli:
        return False
    reasons = enriched.get("reasons") or []
    if "at_or_below_reserve" in reasons or bool(raw.get("blocked")):
        return True
    if any(tok in str(r).lower() for r in reasons for tok in ("limit", "429", "block", "exhaust")):
        return True
    usable = enriched.get("usable_pct")
    return isinstance(usable, (int, float)) and float(usable) <= reserve_hint_pct


def run_census(
    *,
    remote_cli: Optional[str] = None,
    skip_remote: bool = False,
    skip_local: bool = False,
    pools_json: Optional[str] = None,
    reserve_pct: float = DEFAULT_RESERVE_PCT,
    reserve_hint_pct: float = DEFAULT_RESERVE_HINT_PCT,
    now_ts: Optional[float] = None,
    codex_glob: Optional[str] = None,
    claude_glob: Optional[str] = None,
) -> Dict[str, Any]:
    now = now_ts if now_ts is not None else dt.datetime.now(dt.timezone.utc).timestamp()
    warnings: List[str] = []
    merged: Dict[str, Dict[str, Any]] = {}

    eff_remote_cli = remote_cli if remote_cli is not None else os.environ.get(REMOTE_CLI_ENV, "")
    if not skip_remote and eff_remote_cli:
        rm_pools, rm_warn = probe_remote_queue_quota(eff_remote_cli)
        warnings.extend(rm_warn)
        for p in rm_pools:
            merged[str(p["id"])] = p

    if not skip_local:
        for p in probe_local_codex_quota(codex_glob):
            merged[str(p["id"])] = p
        for p in probe_local_claude_quota(claude_glob):
            merged[str(p["id"])] = p

    if pools_json:
        for p in load_pools_json(pools_json):
            pid = str(p.get("id") or f"custom-{len(merged) + 1}")
            merged[pid] = p

    pools: List[Dict[str, Any]] = []
    fallback_hints: List[str] = []
    for raw in merged.values():
        enriched = _enrich_pool(raw, now, reserve_pct)
        pools.append(enriched)
        if _is_cli_reserve_triggered(raw, enriched, reserve_hint_pct):
            usable_str = f"{enriched['usable_pct']}%" if enriched["usable_pct"] is not None else "unknown"
            fallback_hints.append(
                f"Pool '{enriched['id']}' is touching/approaching reserve floor "
                f"(usable: {usable_str}, reserve: {enriched['reserve_pct']}%). "
                "Consider routing independent tasks to a remote worker pool or external desktop client "
                "instead of draining reserve quota. (Advisory only; zero subprocesses invoked.)"
            )

    pools.sort(
        key=lambda p: (
            0 if p["eligible"] else 1,
            p["minutes_to_reset"] if p["minutes_to_reset"] is not None else 1e9,
            -(p["usable_pct"] or 0.0),
        )
    )
    fallback_hints.sort()
    eligible = [p for p in pools if p["eligible"]]
    expiring = [p for p in eligible if p["is_expiring"]]
    return {
        "schema_version": "swarm-it.census.v1",
        "generated_at": fmt_iso(now),
        "reserve_pct_default": reserve_pct,
        "policies": {
            "no_reset_forever": True,
            "allow_unapproved_paid": False,
            "default_reserve_pct": reserve_pct,
            "reserve_hint_pct": reserve_hint_pct,
        },
        "summary": {
            "total_pools": len(pools),
            "eligible_pools": len(eligible),
            "expiring_pools": len(expiring),
            "total_recommended_concurrency": sum(p["concurrency_advice"]["initial"] for p in eligible),
            "total_max_concurrency": sum(p["concurrency_advice"]["max"] for p in eligible),
        },
        "warnings": warnings,
        "fallback_hints": fallback_hints,
        "pools": pools,
    }


def render_census_md(census: Dict[str, Any]) -> str:
    sm = census["summary"]
    lines = [
        "# Swarm-It Multi-Pool Census",
        "",
        f"- Generated: `{census['generated_at']}` | Eligible: **{sm['eligible_pools']}/{sm['total_pools']}** | "
        f"Expiring soon: **{sm['expiring_pools']}** | Concurrency (init/max): "
        f"`{sm['total_recommended_concurrency']}/{sm['total_max_concurrency']}` | "
        f"Guardrails: `NO_RESET_FOREVER`, reserve `{census['reserve_pct_default']}%`",
        "",
        "| Pool ID | Tier | Status | Remaining | Usable | Reset In | Burn/hr | Price | Conc | Notes |",
        "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :---: | :--- |",
    ]
    for p in census["pools"]:
        rem = f"{p['remaining_pct']}%" if p["remaining_pct"] is not None else "?"
        use = f"{p['usable_pct']}%" if p["usable_pct"] is not None else "?"
        rst = (
            f"{p['minutes_to_reset']}m"
            if p["minutes_to_reset"] is not None
            else ("stale" if "stale" in p["reasons"] else "?")
        )
        brn = f"{p['target_burn_pct_per_hr']}%" if p["target_burn_pct_per_hr"] is not None else "-"
        prc = f"{p['peak_hour_multiplier']}x"
        cc = f"{p['concurrency_advice']['initial']}/{p['concurrency_advice']['max']}"
        notes = ",".join(p["reasons"]) if p["reasons"] else ("EXPIRING" if p["is_expiring"] else "ok")
        lines.append(
            f"| `{p['id']}` | `{p['model_tier']}` | `{p['status']}` | {rem} | {use} | "
            f"{rst} | {brn} | {prc} | {cc} | {notes} |"
        )
    if census["warnings"]:
        lines.extend(["", f"- Warnings: {', '.join(census['warnings'])}"])
    if census.get("fallback_hints"):
        lines.extend(["", *[f"- Fallback hint: {h}" for h in census["fallback_hints"]]])
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Conflict detection, DAG cycle check, duration resolution
# ---------------------------------------------------------------------------

def _norm_scope(s: str) -> str:
    out = s.strip().replace("\\", "/")
    while out.startswith("./"):
        out = out[2:]
    return out.rstrip("/")


def _scope_looks_like_file(s: str) -> bool:
    base = s.rsplit("/", 1)[-1]
    return ("." in base and not base.startswith(".") and not s.endswith("/")) and ("*" not in s)


def _scopes_overlap(a_raw: str, b_raw: str) -> Tuple[bool, bool]:
    """Return (overlaps, exact_or_non_glob_file_collision)."""
    a = _norm_scope(a_raw)
    b = _norm_scope(b_raw)
    if not a or not b:
        return (False, False)
    if a == b:
        return (True, True)
    a_base = a[:-3] if a.endswith("/**") else (a[:-2] if a.endswith("/*") else a)
    b_base = b[:-3] if b.endswith("/**") else (b[:-2] if b.endswith("/*") else b)
    if a_base == b_base:
        return (True, True)
    if a_base.startswith("repo:") and b_base.startswith("repo:"):
        if a_base.split("/", 1)[0] != b_base.split("/", 1)[0]:
            return (False, False)
    if a_base.startswith(b_base + "/") or b_base.startswith(a_base + "/"):
        exact_file = _scope_looks_like_file(a_base) and _scope_looks_like_file(b_base)
        return (True, exact_file)
    return (False, False)


def _pair_conflict(a: Dict[str, Any], b: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    """Return ('none'|'isolate'|'serial', reason) for two tasks in the same wave."""
    shared_locks = sorted(set(a.get("verify_locks") or []) & set(b.get("verify_locks") or []))
    if shared_locks:
        return ("serial", f"shared_verify_lock:{shared_locks[0]}")

    hr_a = a.get("human_review_group")
    hr_b = b.get("human_review_group")
    if hr_a and hr_b and hr_a == hr_b:
        cap = min(int(a.get("human_review_cap", 1)), int(b.get("human_review_cap", 1)))
        if cap <= 1:
            return ("serial", f"shared_human_review:{hr_a}")

    wa = a.get("write_scope") or []
    wb = b.get("write_scope") or []
    ra = a.get("read_scope") or []
    rb = b.get("read_scope") or []
    iso_ok = bool(a.get("isolatable", True)) and bool(b.get("isolatable", True))

    need_isolate = False
    for sa in wa:
        for sb in wb:
            ov, exact = _scopes_overlap(sa, sb)
            if ov:
                if exact or not iso_ok:
                    return ("serial", f"write_collision:{_norm_scope(sa)}")
                need_isolate = True

    if not bool(a.get("allow_stale_read", False)):
        for sa in ra:
            for sb in wb:
                ov, _ = _scopes_overlap(sa, sb)
                if ov:
                    return ("serial", f"read_write_hazard:{_norm_scope(sa)}")
    if not bool(b.get("allow_stale_read", False)):
        for sb in rb:
            for sa in wa:
                ov, _ = _scopes_overlap(sb, sa)
                if ov:
                    return ("serial", f"read_write_hazard:{_norm_scope(sb)}")

    if need_isolate:
        return ("isolate", "overlapping_dir_isolatable")
    return ("none", None)


def _find_cycle_nodes(task_ids: Sequence[str], deps_map: Dict[str, List[str]]) -> Set[str]:
    id_set = set(task_ids)
    indeg: Dict[str, int] = {tid: 0 for tid in task_ids}
    adj: Dict[str, List[str]] = {tid: [] for tid in task_ids}
    for tid in task_ids:
        for dep in deps_map.get(tid, []):
            if dep in id_set:
                adj[dep].append(tid)
                indeg[tid] += 1
    q = collections.deque(tid for tid, d in indeg.items() if d == 0)
    visited = 0
    while q:
        u = q.popleft()
        visited += 1
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    if visited == len(task_ids):
        return set()
    return {tid for tid, d in indeg.items() if d > 0}


def _resolve_duration(task: Dict[str, Any], profile: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    cat = str(task.get("category") or "unknown")
    source = "default_prior"
    p50, p90 = DEFAULT_CATEGORY_PRIORS.get(cat, DEFAULT_CATEGORY_PRIORS["unknown"])
    if profile:
        by_cat = profile.get("by_category") if isinstance(profile.get("by_category"), dict) else {}
        if cat in by_cat and int(by_cat[cat].get("count", 0)) >= 3:
            p50 = float(by_cat[cat]["p50_min"])
            p90 = float(by_cat[cat]["p90_min"])
            source = f"profile:{cat}"
        elif isinstance(profile.get("overall"), dict) and int(profile["overall"].get("count", 0)) >= 3:
            p50 = float(profile["overall"]["p50_min"])
            p90 = float(profile["overall"]["p90_min"])
            source = "profile:overall"
    if isinstance(task.get("p50_min"), (int, float)) and task["p50_min"] > 0:
        p50 = float(task["p50_min"])
        source = "task_override"
    if isinstance(task.get("p90_min"), (int, float)) and task["p90_min"] > 0:
        p90 = max(p50, float(task["p90_min"]))
        source = "task_override"
    elif p90 < p50:
        p90 = p50
    tail_ratio = round(p90 / p50, 2) if p50 > 0 else 1.0
    lane = str(task.get("lane") or "").lower()
    if lane not in ("fast", "tail"):
        lane = "tail" if (p90 >= 45.0 or (p90 >= 15.0 and tail_ratio >= 2.5)) else "fast"
    return {
        "p50_min": round(p50, 2),
        "p90_min": round(p90, 2),
        "tail_ratio": tail_ratio,
        "lane": lane,
        "duration_source": source,
    }


def load_tasks_json(path: str) -> List[Dict[str, Any]]:
    tasks, _, _ = _ga.load_tasks_document(path)
    return tasks


def load_tasks_with_contract(path: str) -> Tuple[List[Dict[str, Any]], Optional[Dict[str, Any]], List[str]]:
    return _ga.load_tasks_document(path)


def _load_jsonl_dicts(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                rows.append(obj)
    return rows


# ---------------------------------------------------------------------------
# Subcommand 4: Stage-0 fast ignition (`quickstart`)
# ---------------------------------------------------------------------------

def _norm_task(raw: Dict[str, Any], tid: str) -> Dict[str, Any]:
    item = dict(raw)
    item["id"] = tid
    item["tier"] = normalize_task_tier(item.get("tier"))
    item["depends_on"] = [str(d) for d in (item.get("depends_on") or []) if d]
    item["write_scope"] = [] if item.get("read_only") else [str(s) for s in (item.get("write_scope") or []) if s]
    item["read_scope"] = [str(s) for s in (item.get("read_scope") or []) if s]
    item["verify_locks"] = [str(v) for v in (item.get("verify_locks") or []) if v]
    return item


def run_quickstart(
    tasks_raw: Sequence[Dict[str, Any]],
    *,
    capacity: Optional[Dict[str, Any]] = None,
    mode: str = "speed",
    window_min: Optional[float] = None,
    reserve_buffer_ratio: float = DEFAULT_BUFFER_RATIO,
    goal_min: float = DEFAULT_GOAL_MIN,
    max_wave0: int = DEFAULT_WAVE0_MAX,
    tasks_path_hint: str = "tasks.json",
    goal_contract: Optional[Dict[str, Any]] = None,
    harvest_mode: str = "off",
    repo_root: str = ".",
) -> Dict[str, Any]:
    """<0.5s vanguard picker: launch safe high-EV Wave-0 now while deep analysis runs in parallel."""
    eff_mode = "speed" if str(mode).lower().strip() == "speed" else "quota"
    cap = capacity if capacity is not None else probe_machine_capacity(wave0_max=max_wave0)
    goal_eval = _ga.evaluate_goodhart_rules(tasks_raw, goal_contract)
    harvest_info = _ga.harvest_goal_signals(repo_root, mode=harvest_mode) if harvest_mode == "fast" else None
    w0_budget = cap["wave0_vanguard_budget"]
    rem_cpu = float(w0_budget["cpu_budget_cores"])
    rem_ram = float(w0_budget["ram_budget_gb"])
    rem_local_slots = min(max_wave0, int(w0_budget["max_local_workers"]))
    rem_remote_slots = min(max_wave0, int(w0_budget["max_remote_workers"]))
    fit_limit = round(window_min * max(0.05, 1.0 - reserve_buffer_ratio), 2) if window_min is not None else None

    # Precompute downstream dependent count so speed mode unlocks critical-path roots immediately
    downstream_count: collections.Counter[str] = collections.Counter()
    for raw in tasks_raw:
        for dep in (raw.get("depends_on") or []):
            if dep:
                downstream_count[str(dep)] += 1

    candidates: List[Tuple[Tuple[int, int, float, float, str], Dict[str, Any], Dict[str, Any], str]] = []
    deferred: List[Dict[str, Any]] = []
    seen: Set[str] = set()

    for idx, raw in enumerate(tasks_raw):
        tid = str(raw.get("id") or f"task-{idx + 1}")
        if tid in seen:
            continue
        seen.add(tid)
        t = _norm_task(raw, tid)
        di = _resolve_duration(t, None)
        wclass = infer_workload_class(t, None)

        status = str(t.get("status") or "ready").lower().strip()
        hg = _rk.hard_gate_reasons(t)
        if hg:
            r0 = hg[0]
            deferred.append({"id": tid, "reason": "red_line_guard" if r0.startswith("red_line_") else r0})
            continue
        w0_ok, w0_reason = _ga.wave0_safe_filter(t, goal_eval)
        if not w0_ok:
            deferred.append({"id": tid, "reason": str(w0_reason or "goal_contract_hold")})
            continue
        if status in INACTIVE_STATUSES:
            deferred.append({"id": tid, "reason": f"inactive_status:{status}"})
            continue
        ev = float(t.get("ev", 1.0))
        ga = float(t.get("goal_alignment", 1.0))
        if ev <= 0.0 or ga < goal_min:
            deferred.append({"id": tid, "reason": "low_ev_or_goal_alignment"})
            continue
        if t["depends_on"]:
            deferred.append({"id": tid, "reason": "has_upstream_dependencies"})
            continue
        if fit_limit is not None and di["p90_min"] > fit_limit:
            deferred.append({"id": tid, "reason": "p90_exceeds_window_wait_for_full_plan"})
            continue
        if wclass in ("heavy_build", "browser_ui") and cap["pressure_level"] in ("high", "critical"):
            deferred.append({"id": tid, "reason": "host_pressure_defer_heavy_to_full_plan"})
            continue

        eff_t = max(0.5, 0.5 * di["p50_min"] + 0.5 * di["p90_min"])
        urgency = max(0.1, float(t.get("urgency", 1.0)))
        if eff_mode == "speed":
            fanout_boost = 1.0 + 0.5 * downstream_count[tid]
            fast_score = round((ev * ga * urgency * fanout_boost) / eff_t, 4)
            fanout_rank = -downstream_count[tid]
            safety_rank = 0 if (t.get("read_only") or wclass == "remote_offload" or not t["write_scope"]) else 1
            candidates.append(((fanout_rank, safety_rank, -fast_score, -di["p90_min"], tid), t, di, wclass))
        else:
            fast_score = round((ev * ga * urgency) / eff_t, 4)
            safety_rank = 0 if (t.get("read_only") or wclass == "remote_offload" or not t["write_scope"]) else 1
            candidates.append(((safety_rank, 0, -fast_score, di["p90_min"], tid), t, di, wclass))

    candidates.sort(key=lambda x: x[0])

    wave0_picks: List[Dict[str, Any]] = []
    chosen_raw: List[Dict[str, Any]] = []

    for (_, _, neg_score, _, _), t, di, wclass in candidates:
        if len(wave0_picks) >= max_wave0:
            deferred.append({"id": t["id"], "reason": "wave0_cap_reached_queued_for_wave1"})
            continue
        conflict_hit = None
        ws_mode = "inherit"
        for other in chosen_raw:
            verdict, reason = _pair_conflict(t, other)
            if verdict == "serial":
                conflict_hit = f"wave0_conflict_vs:{other['id']}({reason})"
                break
            if verdict == "isolate":
                ws_mode = "share"
        if conflict_hit:
            deferred.append({"id": t["id"], "reason": conflict_hit})
            continue

        req = WORKLOAD_PROFILES[wclass]
        if wclass == "remote_offload":
            if rem_remote_slots <= 0:
                deferred.append({"id": t["id"], "reason": "wave0_remote_slot_full"})
                continue
            rem_remote_slots -= 1
        else:
            if rem_local_slots <= 0 or req["cpu_cores"] > rem_cpu or req["ram_gb"] > rem_ram:
                deferred.append({"id": t["id"], "reason": "wave0_headroom_reserved_for_analysis"})
                continue
            rem_local_slots -= 1
            rem_cpu = round(rem_cpu - req["cpu_cores"], 2)
            rem_ram = round(rem_ram - req["ram_gb"], 2)

        chosen_raw.append(t)
        wave0_picks.append(
            {
                "id": t["id"],
                "title": str(t.get("title") or t["id"]),
                "tier": t["tier"],
                "workload_class": wclass,
                "workspace_mode": ws_mode,
                "fast_score": round(-neg_score, 4),
                "p50_min": di["p50_min"],
                "p90_min": di["p90_min"],
                "est_cpu_cores": req["cpu_cores"],
                "est_ram_gb": req["ram_gb"],
                "read_only": bool(t.get("read_only", False)),
            }
        )

    running_csv = ",".join(p["id"] for p in wave0_picks)
    script_ref = _portable_script_hint()
    mode_flag = f"--mode {eff_mode}" + (" --endless-quota" if eff_mode == "speed" else "")
    parallel_cmds = [
        f"PYTHONDONTWRITEBYTECODE=1 python3 -B {script_ref} profile "
        "--sources codex,claude,antigravity --out-json profile.json",
        f"PYTHONDONTWRITEBYTECODE=1 python3 -B {script_ref} census --out-json census.json",
        f"PYTHONDONTWRITEBYTECODE=1 python3 -B {script_ref} plan --tasks {tasks_path_hint} "
        f"{mode_flag} --census census.json --profile profile.json --auto-capacity"
        + (f" --running-tasks {running_csv}" if running_csv else "")
        + " --out-json plan.json --out-md plan.md",
    ]

    out_qs: Dict[str, Any] = {
        "schema_version": "swarm-it.quickstart.v1",
        "generated_at": cap["generated_at"],
        "mode": eff_mode,
        "pressure_level": cap["pressure_level"],
        "remote_overflow_recommended": cap["remote_overflow_recommended"],
        "machine_capacity": cap,
        "wave0_launch_now": wave0_picks,
        "deferred_to_full_plan": deferred,
        "parallel_analysis_commands": parallel_cmds,
    }
    if goal_eval["active"] or harvest_info is not None:
        out_qs["goal"] = {
            "contract_hash": goal_eval["contract_hash"],
            "effective_status": goal_eval["effective_status"],
            "findings": goal_eval["findings"],
            "holds": goal_eval["holds"],
            "draft_lines": _ga.render_goal_draft_lines(goal_contract, goal_eval),
            "harvest": harvest_info,
        }
    return out_qs


def render_quickstart_md(qs: Dict[str, Any]) -> str:
    cap = qs["machine_capacity"]
    h = cap["host"]
    lines = [
        "# Swarm-It Stage-0 Fast Ignition",
        "",
        f"- Mode: **`{qs.get('mode', 'speed').upper()}`** | Host pressure: **`{qs['pressure_level'].upper()}`** "
        f"({h['cpu_cores']}c, eff load `{h['effective_load']}`, "
        f"RAM free `{h['avail_ram_gb']}/{h['total_ram_gb']} GB`, Disk free `{h['disk_free_gb']} GB`)",
        f"- **Track A — Launch NOW (`Wave-0` Vanguard)**: **{len(qs['wave0_launch_now'])}** tasks | "
        f"Deferred to full plan: **{len(qs['deferred_to_full_plan'])}**",
        "",
        "## Track A: Fire Immediately (Zero-Collision Vanguard)",
        "",
        "| Task | Tier | Workload | WS | P50/P90 (m) | CPU/RAM | Fast Score |",
        "| :--- | :---: | :--- | :---: | :---: | :---: | ---: |",
    ]
    for p in qs["wave0_launch_now"]:
        lines.append(
            f"| `{p['id']}` | `{p['tier']}` | `{p['workload_class']}` | `{p['workspace_mode']}` | "
            f"{p['p50_min']}/{p['p90_min']} | {p['est_cpu_cores']}c / {p['est_ram_gb']}GB | {p['fast_score']} |"
        )
    if not qs["wave0_launch_now"]:
        lines.append(
            "| *(none — host critical or all tasks gated/dependent; run Track B first)* | - | - | - | - | - | - |"
        )
    lines.extend(
        [
            "",
            "## Track B: Run Full Analysis in Parallel Right Now",
            "",
            "```bash",
            *qs["parallel_analysis_commands"],
            "```",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 5: 6-gate parallel planner (`plan`)
# ---------------------------------------------------------------------------

def _virtual_unlimited_pools() -> List[Dict[str, Any]]:
    """Synthesize unconstrained local+remote virtual pools for --endless-quota speed sprints."""
    out: List[Dict[str, Any]] = []
    for tier, init_c, max_c in (("flagship", 6, 12), ("standard", 8, 16), ("lean", 12, 24)):
        out.append(
            {
                "id": f"unlimited-{tier}",
                "provider": "endless",
                "source": "virtual_endless",
                "model_tier": tier,
                "online": True,
                "eligible": True,
                "status": "eligible",
                "reasons": [],
                "remaining_pct": 100.0,
                "reserve_pct": 0.0,
                "usable_pct": 100.0,
                "minutes_to_reset": None,
                "is_expiring": False,
                "supports_local": True,
                "supports_remote": True,
                "peak_hour_multiplier": 1.0,
                "price_factor": 1.0,
                "queue_wait_p90_min": 0.0,
                "token_capacity_k": 1_000_000.0,
                "concurrency_advice": {
                    "initial": init_c,
                    "max": max_c,
                    "tail_slots": max(1, init_c // 3),
                    "backoff_factor": DEFAULT_BACKOFF_FACTOR,
                    "recover_after": DEFAULT_RECOVER_AFTER,
                },
            }
        )
    return out


def run_plan(
    tasks_raw: Sequence[Dict[str, Any]],
    *,
    census: Optional[Dict[str, Any]] = None,
    profile: Optional[Dict[str, Any]] = None,
    capacity: Optional[Dict[str, Any]] = None,
    running_task_ids: Sequence[str] = (),
    mode: Optional[str] = None,
    endless_quota: bool = False,
    window_min: Optional[float] = None,
    reserve_buffer_ratio: float = DEFAULT_BUFFER_RATIO,
    goal_min: float = DEFAULT_GOAL_MIN,
    max_burst_tasks: Optional[int] = None,
    goal_contract: Optional[Dict[str, Any]] = None,
    profile_name: Optional[str] = None,
    extra_resources: Sequence[Any] = (),
) -> Dict[str, Any]:
    eff_mode_in = mode.lower().strip() if mode else None
    eff_mode = "speed" if eff_mode_in == "speed" else "quota"
    # Validate explicit --profile vs --mode compatibility upfront (raises ValueError on conflict)
    if profile_name and profile_name != "auto":
        _rk.resolve_profile(profile_name, eff_mode_in, [], tasks_raw)
    goal_eval = _ga.evaluate_goodhart_rules(tasks_raw, goal_contract)
    warnings: List[str] = []
    running_set: Set[str] = {str(x).strip() for x in running_task_ids if str(x).strip()}
    tasks: List[Dict[str, Any]] = []
    seen_ids: Set[str] = set()
    for idx, t in enumerate(tasks_raw):
        tid = str(t.get("id") or f"task-{idx + 1}")
        if tid in seen_ids:
            warnings.append(f"duplicate_task_id:{tid}")
            continue
        seen_ids.add(tid)
        tasks.append(_norm_task(t, tid))

    by_id = {t["id"]: t for t in tasks}
    deps_map = {t["id"]: t["depends_on"] for t in tasks}
    running_objs = [by_id[tid] for tid in sorted(running_set) if tid in by_id]

    pools: List[Dict[str, Any]] = []
    if census and isinstance(census.get("pools"), list):
        pools = [dict(p) for p in census["pools"] if isinstance(p, dict)]
    eligible_pools = [p for p in pools if p.get("eligible")]
    if endless_quota and not eligible_pools:
        eligible_pools = _virtual_unlimited_pools()
        warnings.append("endless_quota_virtual_pools_active")
    elif not eligible_pools:
        warnings.append("no_eligible_pools_in_census")

    enforce_window = True
    if window_min is not None:
        horizon_min = max(1.0, float(window_min))
        horizon_source = "explicit_deadline" if eff_mode == "speed" else "explicit_flag"
    elif eff_mode == "speed" and endless_quota:
        horizon_min = 1e6
        horizon_source = "unbounded_speed_sprint"
        enforce_window = False
    else:
        expiring_mins = [
            float(p["minutes_to_reset"])
            for p in eligible_pools
            if p.get("is_expiring") and isinstance(p.get("minutes_to_reset"), (int, float))
        ]
        all_mins = [
            float(p["minutes_to_reset"])
            for p in eligible_pools
            if isinstance(p.get("minutes_to_reset"), (int, float))
        ]
        if expiring_mins:
            horizon_min = max(1.0, min(expiring_mins))
            horizon_source = "soonest_expiring_pool"
        elif all_mins:
            horizon_min = max(1.0, min(all_mins))
            horizon_source = "soonest_pool_reset"
        elif eff_mode == "speed":
            horizon_min = 1e6
            horizon_source = "unbounded_speed_sprint"
            enforce_window = False
        else:
            horizon_min = DEFAULT_WINDOW_MIN
            horizon_source = "default_120m"

    fit_limit_min = round(horizon_min * max(0.05, 1.0 - reserve_buffer_ratio), 2) if enforce_window else 1e6
    hold_reasons: Dict[str, str] = {}

    # Gate 1 & Gate 2: Goal, red lines, and hard gates mounted
    for t in tasks:
        tid = t["id"]
        if tid in running_set:
            continue
        status = str(t.get("status") or "ready").lower().strip()
        hg = _rk.hard_gate_reasons(t)
        if hg:
            hold_reasons[tid] = hg[0]
        elif status in INACTIVE_STATUSES:
            hold_reasons[tid] = f"inactive_status:{status}"
        elif float(t.get("ev", 1.0)) <= 0.0:
            hold_reasons[tid] = "non_positive_ev"
        elif float(t.get("goal_alignment", 1.0)) < goal_min:
            hold_reasons[tid] = "low_goal_alignment"
        if tid not in hold_reasons and tid in goal_eval["holds"]:
            hold_reasons[tid] = goal_eval["holds"][tid]

    def min_queue_wait_for_task(t: Dict[str, Any]) -> float:
        task_q = max(0.0, float(t.get("queue_wait_p90_min", 0.0) or 0.0))
        allowed = set(TIER_ALLOWED_POOL_TIERS.get(t["tier"], ("standard", "flagship")))
        need_local = bool(t.get("requires_local_workspace", False))
        compat_q = [
            float(p.get("queue_wait_p90_min", 0.0) or 0.0)
            for p in eligible_pools
            if p.get("model_tier") in allowed and (not need_local or p.get("supports_local", False))
        ]
        if not compat_q:
            return task_q
        return max(task_q, min(compat_q))

    # Gate 5: Duration resolution & window fit (split-horizon per compatible pool when window_min unset)
    dur_info: Dict[str, Dict[str, Any]] = {}
    fit_info: Dict[str, Dict[str, Any]] = {}
    keep_ratio = max(0.05, 1.0 - reserve_buffer_ratio)
    for t in tasks:
        tid = t["id"]
        di = _resolve_duration(t, profile)
        q_wait = min_queue_wait_for_task(t)
        di["queue_wait_p90_min"] = round(q_wait, 2)
        dur_info[tid] = di
        total_p90 = di["p90_min"] + q_wait
        total_p50 = di["p50_min"] + q_wait
        t_fit = fit_limit_min
        if window_min is None and enforce_window and not endless_quota and eligible_pools:
            allowed_t = set(TIER_ALLOWED_POOL_TIERS.get(t["tier"], ("standard", "flagship")))
            need_loc = bool(t.get("requires_local_workspace", False))
            compat_r = [
                float(p["minutes_to_reset"]) for p in eligible_pools
                if p.get("model_tier") in allowed_t
                and (not need_loc or p.get("supports_local", False))
                and isinstance(p.get("minutes_to_reset"), (int, float))
            ]
            if compat_r:
                t_fit = round(max(compat_r) * keep_ratio, 2)
        splittable = bool(t.get("splittable", False))
        if not enforce_window or total_p90 <= t_fit:
            util = (total_p90 / t_fit) if (enforce_window and t_fit > 0) else 0.0
            fit_info[tid] = {"window_fit": "FIT", "fit_score": round(1.0 + 0.2 * min(1.0, util), 3)}
        elif splittable and total_p50 <= t_fit:
            chunks = max(2, int(math.ceil(di["p90_min"] / max(1.0, (t_fit - q_wait) * 0.8))))
            fit_info[tid] = {
                "window_fit": "SPLIT_REQUIRED",
                "fit_score": 0.75,
                "suggested_chunks": chunks,
                "max_chunk_min": round(max(1.0, (t_fit - q_wait) * 0.8), 1),
            }
        else:
            fit_info[tid] = {"window_fit": "EXCEEDS_WINDOW", "fit_score": 0.0}
            hold_reasons.setdefault(tid, "tail_exceeds_reset_window")

    # Unified multi-dimensional resource kernel admission (runs BEFORE pool allocation)
    uni_resources: List[_rk.Res] = []
    for p in eligible_pools:
        rst_m = p.get("minutes_to_reset")
        rem_raw, res_raw = p.get("remaining_pct"), p.get("reserve_pct")
        uni_resources.append(
            _rk.Res(
                id=f"agent_quota:{p['id']}",
                kind="renewable_rate",
                unit="%",
                have=float(rem_raw) if rem_raw is not None else 100.0,
                cap=100.0,
                hard_floor=float(res_raw) if res_raw is not None else DEFAULT_RESERVE_PCT,
                forecast=0.0,
                reset_in=float(rst_m) * 60.0 if isinstance(rst_m, (int, float)) else float("inf"),
                window=21600.0,
                unlimited=bool(endless_quota and p.get("source") == "virtual_endless"),
            )
        )
    if enforce_window:
        uni_resources.append(
            _rk.Res(
                id="wall_clock",
                kind="deadline_window",
                unit="sec",
                have=horizon_min * 60.0,
                cap=max(horizon_min * 60.0, 3600.0),
                hard_floor=0.0,
                forecast=round(max((dur_info[t["id"]]["p90_min"] for t in tasks), default=0.0) * 60.0, 1),
            )
        )
    if capacity and isinstance(capacity.get("headroom"), dict):
        uni_resources.append(
            _rk.Res(
                id="compute:cpu",
                kind="capacity_gauge",
                unit="cores",
                have=float(capacity["headroom"].get("usable_cpu_cores", 0.0)),
                cap=max(1.0, float(capacity["host"].get("cpu_cores", 1))),
                hard_floor=0.0,
                forecast=0.0,
            )
        )
    uni_resources.extend(extra_resources)
    uni_tasks = [
        {**t, "allow_p4": True}
        if (not t.get("assertions") and not t.get("allow_p4") and float(t.get("ev", 1.0)) >= 1.5
            and float(t.get("goal_alignment", 1.0)) >= goal_min)
        else t
        for t in tasks
    ]
    rk_mode = eff_mode_in if profile_name else (eff_mode_in or eff_mode)
    uni_res = _rk.evaluate_unified_plan(
        uni_tasks, uni_resources, explicit_profile=profile_name, mode=rk_mode,
    )
    uni_by_id = {d["id"]: d for d in uni_res["decisions"]}
    for tid, ud in uni_by_id.items():
        if not ud["run"] and tid not in running_set:
            hold_reasons.setdefault(tid, ud["blocked_by"][0] if ud["blocked_by"] else "unified_kernel_hold")

    # Gate 4: DAG cycle & missing upstream check
    for tid in sorted(_find_cycle_nodes([t["id"] for t in tasks], deps_map)):
        hold_reasons[tid] = "dependency_cycle"

    for t in tasks:
        tid = t["id"]
        for dep in t["depends_on"]:
            if dep not in by_id:
                warnings.append(f"missing_upstream:{tid}->{dep}")
                hold_reasons.setdefault(tid, f"missing_upstream:{dep}")

    changed = True
    while changed:
        changed = False
        for t in tasks:
            tid = t["id"]
            if tid in hold_reasons:
                continue
            for dep in t["depends_on"]:
                if dep in hold_reasons:
                    hold_reasons[tid] = f"blocked_by_upstream:{dep}"
                    changed = True
                    break

    active_ids = [t["id"] for t in tasks if t["id"] not in hold_reasons and t["id"] not in running_set]
    active_set = set(active_ids)

    wave_of: Dict[str, int] = {tid: 0 for tid in running_set}

    def calc_wave(tid: str) -> int:
        if tid in wave_of:
            return wave_of[tid]
        ups = [d for d in deps_map.get(tid, []) if d in active_set or d in running_set]
        w = 0 if not ups else (1 + max(calc_wave(u) for u in ups))
        wave_of[tid] = w
        return w

    for tid in active_ids:
        calc_wave(tid)

    def pool_scarcity_for_tier(tier: str) -> float:
        allowed = set(TIER_ALLOWED_POOL_TIERS.get(tier, ("standard", "flagship")))
        compat = [p for p in eligible_pools if p.get("model_tier") in allowed]
        if not compat:
            return 1.2
        if any(p.get("is_expiring") and (p.get("usable_pct") or 0.0) >= 20.0 for p in compat):
            return 0.7
        if max((p.get("usable_pct") or 0.0) for p in compat) < 20.0:
            return 1.5
        return 1.0

    # Critical-path downstream P90 length (drives min-makespan ordering in speed mode)
    children_map: Dict[str, List[str]] = collections.defaultdict(list)
    for tid in active_ids:
        for dep in deps_map.get(tid, []):
            if dep in active_set:
                children_map[dep].append(tid)

    cp_cache: Dict[str, float] = {}

    def calc_cp(tid: str) -> float:
        if tid in cp_cache:
            return cp_cache[tid]
        own = dur_info[tid]["p90_min"]
        child_best = max((calc_cp(c) for c in children_map.get(tid, [])), default=0.0)
        cp_cache[tid] = round(own + child_best, 2)
        return cp_cache[tid]

    for tid in active_ids:
        calc_cp(tid)

    # Priority score: speed mode maximizes EV/min along critical path; quota mode uses EV/WSJF with token scarcity
    scored: Dict[str, float] = {}
    for tid in active_ids:
        t = by_id[tid]
        di = dur_info[tid]
        fi = fit_info[tid]
        ev = float(t.get("ev", 1.0)) * float(t.get("goal_alignment", 1.0))
        urgency = max(0.1, float(t.get("urgency", 1.0)))
        eff_time = max(0.5, 0.5 * di["p50_min"] + 0.5 * di["p90_min"])
        if eff_mode == "speed":
            cp_boost = max(1.0, cp_cache[tid] / max(1.0, di["p90_min"]))
            scored[tid] = round((ev * urgency * cp_boost * fi["fit_score"]) / eff_time, 4)
        else:
            est_tok_k = max(10.0, float(t.get("est_tokens_k", 100.0)))
            tok_cost = max(0.1, est_tok_k / 100.0) * pool_scarcity_for_tier(t["tier"])
            scored[tid] = round((ev * urgency * fi["fit_score"]) / (eff_time * tok_cost), 4)

    # Gate 3: Write scope, read-after-write, verify locks, human review group
    wave_groups: Dict[int, List[str]] = collections.defaultdict(list)
    for tid in active_ids:
        wave_groups[wave_of[tid]].append(tid)

    subwave_of: Dict[str, int] = {}
    workspace_mode_of: Dict[str, str] = {tid: "inherit" for tid in active_ids}
    conflict_notes: Dict[str, List[str]] = collections.defaultdict(list)

    for w_idx in sorted(wave_groups.keys()):
        if eff_mode == "speed":
            # Min-makespan heuristic: longest critical path first, then EV/min score, then LPT
            members = sorted(
                wave_groups[w_idx],
                key=lambda tid: (-cp_cache[tid], -scored[tid], -dur_info[tid]["p90_min"], tid),
            )
        else:
            members = sorted(
                wave_groups[w_idx],
                key=lambda tid: (-scored[tid], -dur_info[tid]["p90_min"], tid),
            )
        subwaves: List[List[str]] = []
        if w_idx == 0 and running_objs:
            subwaves.append([r["id"] for r in running_objs])
        for tid in members:
            placed = False
            for sw_idx, sw_list in enumerate(subwaves):
                has_serial = False
                need_iso = False
                for other in sw_list:
                    verdict, reason = _pair_conflict(by_id[tid], by_id[other])
                    if verdict == "serial":
                        has_serial = True
                        conflict_notes[tid].append(f"serialized_vs:{other}({reason})")
                        break
                    if verdict == "isolate":
                        need_iso = True
                        conflict_notes[tid].append(f"isolated_vs:{other}({reason})")
                if not has_serial:
                    sw_list.append(tid)
                    subwave_of[tid] = sw_idx
                    if need_iso:
                        workspace_mode_of[tid] = "share"
                        for other in sw_list:
                            if other != tid and other not in running_set:
                                v2, _ = _pair_conflict(by_id[tid], by_id[other])
                                if v2 == "isolate":
                                    workspace_mode_of[other] = "share"
                    placed = True
                    break
            if not placed:
                subwaves.append([tid])
                subwave_of[tid] = len(subwaves) - 1

    # Gate 6: Host capacity & pool assignment with peak-hour avoidance + tier integrity
    host_cpu_rem: Optional[float] = None
    host_ram_rem: Optional[float] = None
    host_pressure: Optional[str] = None
    if capacity and isinstance(capacity.get("headroom"), dict):
        host_pressure = str(capacity.get("pressure_level") or "healthy")
        host_cpu_rem = float(capacity["headroom"].get("usable_cpu_cores", 0.0))
        host_ram_rem = float(capacity["headroom"].get("usable_ram_gb", 0.0))
        for ro in running_objs:
            rw = infer_workload_class(ro, None)
            if rw != "remote_offload":
                req = WORKLOAD_PROFILES[rw]
                host_cpu_rem = round(max(0.0, host_cpu_rem - req["cpu_cores"]), 2)
                host_ram_rem = round(max(0.0, host_ram_rem - req["ram_gb"]), 2)
        if host_pressure in ("high", "critical"):
            warnings.append(f"host_pressure_{host_pressure}_prefer_remote_offload")

    pool_state = {
        p["id"]: {
            "pool": p,
            "budget_pct": float(p.get("usable_pct") or 0.0),
            "cap_k": max(100.0, float(p.get("token_capacity_k") or 3000.0)),
            "slots_used": 0,
            "slots_limit": max(1, int(p.get("concurrency_advice", {}).get("initial", 1) or 1)),
            "assigned_tasks": [],
        }
        for p in eligible_pools
    }

    def pick_pool(
        t: Dict[str, Any], di: Dict[str, Any], is_first_burst: bool
    ) -> Tuple[Optional[str], float, Optional[str]]:
        if not eligible_pools:
            return (None, 0.0, "no_eligible_pool")
        allowed = TIER_ALLOWED_POOL_TIERS.get(t["tier"], ("standard", "flagship"))
        need_local = bool(t.get("requires_local_workspace", False))
        splittable = bool(t.get("splittable", False))
        task_q = max(0.0, float(t.get("queue_wait_p90_min", 0.0) or 0.0))
        req_exec_min = di["p50_min"] if splittable else di["p90_min"]
        urgency = float(t.get("urgency", 1.0))
        prefer_remote = bool(host_pressure in ("high", "critical") and not need_local)

        pref_pool = (uni_by_id.get(t["id"]) or {}).get("option")
        opt_pids = {str(o.get("pool_id")) for o in (t.get("options") or []) if isinstance(o, dict)}
        restrict_opt = bool(opt_pids & set(pool_state))
        if restrict_opt and pref_pool not in pool_state:
            return (None, 0.0, "no_compatible_pool_capacity")
        candidates: List[Tuple[Tuple[int, int, int, int, int, float, float, float], str, float]] = []
        for pid, st in pool_state.items():
            if restrict_opt and pid != pref_pool:
                continue
            p = st["pool"]
            ptier = p.get("model_tier", "standard")
            if ptier not in allowed:
                continue
            if need_local and not p.get("supports_local", False):
                continue
            rst = p.get("minutes_to_reset")
            q_wait = max(task_q, float(p.get("queue_wait_p90_min", 0.0) or 0.0))
            p_fit = (
                fit_limit_min
                if window_min is not None
                else (float(rst) * keep_ratio if isinstance(rst, (int, float)) else fit_limit_min)
            )
            if enforce_window and (req_exec_min + q_wait) > p_fit:
                continue
            if not endless_quota and isinstance(rst, (int, float)) and rst < (req_exec_min + q_wait):
                continue
            est_pct = (
                0.0
                if endless_quota
                else (
                    float(t["est_pool_pct"])
                    if isinstance(t.get("est_pool_pct"), (int, float))
                    else round((max(10.0, float(t.get("est_tokens_k", 100.0))) / st["cap_k"]) * 100.0, 2)
                )
            )
            if not endless_quota and st["budget_pct"] < est_pct:
                continue
            price_mult = float(p.get("peak_hour_multiplier", p.get("price_factor", 1.0)) or 1.0)
            if eff_mode == "speed" or endless_quota:
                peak_penalty = 0
            else:
                peak_penalty = 1 if (price_mult > 1.0 and urgency < 1.5) else 0
            remote_pref = 0 if (not prefer_remote or (p.get("supports_remote") and not p.get("supports_local"))) else 1
            opt_pref = 0 if (pref_pool and pid == pref_pool) else 1
            tier_pref = allowed.index(ptier)
            slot_pref = 0 if (not is_first_burst or st["slots_used"] < st["slots_limit"]) else 1
            exp_key = (
                (float(rst) if isinstance(rst, (int, float)) else 1e9)
                if p.get("is_expiring")
                else (1e6 + (float(rst) if isinstance(rst, (int, float)) else 1e6))
            )
            if eff_mode == "speed":
                candidates.append(
                    ((opt_pref, remote_pref, slot_pref, q_wait, tier_pref, -st["budget_pct"], 0.0, 0.0), pid, est_pct)
                )
            else:
                candidates.append(
                    (
                        (opt_pref, remote_pref, peak_penalty, tier_pref, slot_pref,
                         price_mult, exp_key, -st["budget_pct"]),
                        pid,
                        est_pct,
                    )
                )

        if not candidates:
            return (None, 0.0, "no_compatible_pool_capacity")
        candidates.sort(key=lambda x: x[0])
        return (candidates[0][1], candidates[0][2], None)

    if eff_mode == "speed":
        ordered_active = sorted(
            active_ids, key=lambda tid: (wave_of[tid], subwave_of[tid], -cp_cache[tid], -scored[tid], tid)
        )
    else:
        ordered_active = sorted(active_ids, key=lambda tid: (wave_of[tid], subwave_of[tid], -scored[tid], tid))
    planned_tasks: List[Dict[str, Any]] = []
    burst_count = 0
    scores_sorted = sorted(scored.values(), reverse=True)
    p2_threshold = scores_sorted[int(len(scores_sorted) * 0.75)] if len(scores_sorted) >= 4 else 0.0

    for tid in ordered_active:
        t = by_id[tid]
        di = dur_info[tid]
        fi = fit_info[tid]
        w_idx = wave_of[tid]
        sw_idx = subwave_of[tid]
        is_w0 = w_idx == 0 and sw_idx == 0
        pid, est_pct, pool_err = pick_pool(t, di, is_w0)
        if pool_err is not None or pid is None:
            hold_reasons[tid] = pool_err or "no_eligible_pool"
            continue
        st = pool_state[pid]
        p_mult = float(st["pool"].get("peak_hour_multiplier", st["pool"].get("price_factor", 1.0)) or 1.0)
        if eff_mode == "quota" and not endless_quota and p_mult > 1.0 and float(t.get("urgency", 1.0)) < 1.5:
            conflict_notes[tid].append(f"assigned_peak_pool:{p_mult}x")
        wclass = infer_workload_class(t, st["pool"])
        wreq = WORKLOAD_PROFILES[wclass]
        host_fits_burst = True
        if is_w0 and host_cpu_rem is not None and host_ram_rem is not None and wclass != "remote_offload":
            if host_pressure == "critical" or wreq["cpu_cores"] > host_cpu_rem or wreq["ram_gb"] > host_ram_rem:
                host_fits_burst = False
                conflict_notes[tid].append(
                    f"deferred_by_host_capacity({host_pressure}:cpu={host_cpu_rem}c,ram={host_ram_rem}GB)"
                )
        if not endless_quota:
            st["budget_pct"] = round(st["budget_pct"] - est_pct, 2)
        slot_avail = (endless_quota or st["slots_used"] < st["slots_limit"]) and host_fits_burst
        if is_w0 and slot_avail:
            st["slots_used"] += 1
            if host_cpu_rem is not None and host_ram_rem is not None and wclass != "remote_offload":
                host_cpu_rem = round(max(0.0, host_cpu_rem - wreq["cpu_cores"]), 2)
                host_ram_rem = round(max(0.0, host_ram_rem - wreq["ram_gb"]), 2)
        st["assigned_tasks"].append(tid)

        ev_val = float(t.get("ev", 1.0)) * float(t.get("goal_alignment", 1.0))
        if fi["window_fit"] == "SPLIT_REQUIRED":
            bucket = "P1-WAVE"
        elif is_w0 and slot_avail and (max_burst_tasks is None or burst_count < max_burst_tasks):
            if len(scores_sorted) >= 4 and scored[tid] < p2_threshold and ev_val < 4.0:
                bucket = "P2-FILLER"
            else:
                bucket = "P0-BURST"
                burst_count += 1
        elif scored[tid] < p2_threshold and len(scores_sorted) >= 4 and ev_val < 4.0:
            bucket = "P2-FILLER"
        else:
            bucket = "P1-WAVE"

        planned_tasks.append(
            {
                "id": tid,
                "title": str(t.get("title") or tid),
                "category": str(t.get("category") or "unknown"),
                "tier": t["tier"],
                "bucket": bucket,
                "wave": w_idx,
                "subwave": sw_idx,
                "lane": di["lane"],
                "workload_class": wclass,
                "workspace_mode": workspace_mode_of[tid],
                "assigned_pool": pid,
                "est_pool_pct": est_pct,
                "roi_score": scored[tid],
                "critical_path_p90_min": cp_cache[tid],
                "ev": round(float(t.get("ev", 1.0)), 2),
                "p50_min": di["p50_min"],
                "p90_min": di["p90_min"],
                "queue_wait_p90_min": di["queue_wait_p90_min"],
                "tail_ratio": di["tail_ratio"],
                "duration_source": di["duration_source"],
                "window_fit": fi["window_fit"],
                "split_plan": {k: v for k, v in fi.items() if k in ("suggested_chunks", "max_chunk_min")} or None,
                "depends_on": t["depends_on"],
                "write_scope": t["write_scope"],
                "conflict_notes": conflict_notes.get(tid, []),
            }
        )

    held_tasks = [
        {
            "id": t["id"],
            "title": str(t.get("title") or t["id"]),
            "tier": t["tier"],
            "bucket": "HOLD",
            "reason": hold_reasons[t["id"]],
            "p50_min": dur_info[t["id"]]["p50_min"],
            "p90_min": dur_info[t["id"]]["p90_min"],
            "window_fit": fit_info[t["id"]]["window_fit"],
        }
        for t in tasks
        if t["id"] in hold_reasons
    ]

    pool_summary = [
        {
            "id": pid,
            "model_tier": st["pool"].get("model_tier"),
            "initial_usable_pct": st["pool"].get("usable_pct"),
            "remaining_usable_pct": st["budget_pct"],
            "peak_hour_multiplier": st["pool"].get("peak_hour_multiplier", 1.0),
            "assigned_count": len(st["assigned_tasks"]),
            "assigned_tasks": st["assigned_tasks"],
            "concurrency_advice": st["pool"].get("concurrency_advice"),
        }
        for pid, st in pool_state.items()
    ]

    buckets = collections.Counter(p["bucket"] for p in planned_tasks)
    buckets["HOLD"] = len(held_tasks)

    for pt in planned_tasks:
        ud = uni_by_id.get(pt["id"])
        if ud:
            pt["priority_band"] = ud["band"]
            pt["goal_class"] = ud["goal_class"]
            pt["unified_utility"] = ud["utility"]

    hotspots = _ops.detect_shared_hotspots(tasks)
    plan_out: Dict[str, Any] = {
        "schema_version": "swarm-it.plan.v1",
        "mode": eff_mode,
        "profile": uni_res["profile"],
        "profile_source": uni_res["profile_source"],
        "lane_mode": uni_res["lane_mode"],
        "directives": uni_res["directives"],
        "plain_human_mode": uni_res["plain_human_mode"],
        "endless_quota": endless_quota,
        "horizon_min": round(horizon_min, 1) if enforce_window else None,
        "horizon_source": horizon_source,
        "reserve_buffer_ratio": reserve_buffer_ratio,
        "fit_limit_min": fit_limit_min if enforce_window else None,
        "estimated_critical_path_p90_min": round(max(cp_cache.values(), default=0.0), 1),
        "running_tasks": sorted(running_set),
        "host_capacity": {
            "pressure_level": host_pressure,
            "remaining_cpu_cores": host_cpu_rem,
            "remaining_ram_gb": host_ram_rem,
        }
        if capacity
        else None,
        "summary": {
            "total_tasks": len(tasks),
            "already_running": len(running_objs),
            "p0_burst": buckets.get("P0-BURST", 0),
            "p1_wave": buckets.get("P1-WAVE", 0),
            "p2_filler": buckets.get("P2-FILLER", 0),
            "hold": buckets.get("HOLD", 0),
            "fast_lane_tasks": sum(1 for p in planned_tasks if p["lane"] == "fast"),
            "tail_lane_tasks": sum(1 for p in planned_tasks if p["lane"] == "tail"),
        },
        "warnings": sorted(set(warnings + uni_res["alerts"])),
        "shared_hotspot_warnings": hotspots,
        "execution_plan": planned_tasks,
        "hold_list": held_tasks,
        "pool_allocation": pool_summary,
    }
    _ops.annotate_conflict_deps(plan_out)
    plan_out["merge_order"] = _ops.compute_merge_order(plan_out)
    if goal_eval["active"]:
        plan_out["goal"] = {
            "contract_hash": goal_eval["contract_hash"],
            "effective_status": goal_eval["effective_status"],
            "revision": goal_eval["revision"],
            "findings": goal_eval["findings"],
            "holds": goal_eval["holds"],
            "g2_holds": goal_eval["g2_holds"],
            "draft_lines": _ga.render_goal_draft_lines(goal_contract, goal_eval),
        }
    return plan_out


def render_plan_md(plan: Dict[str, Any]) -> str:
    sm = plan["summary"]
    horizon_str = (
        f"**{plan['horizon_min']}m** (`{plan['horizon_source']}`) | "
        f"Safe fit limit (buffer `{int(plan['reserve_buffer_ratio'] * 100)}%`): **{plan['fit_limit_min']}m**"
        if plan.get("horizon_min") is not None
        else f"**unbounded** (`{plan['horizon_source']}`)"
    )
    lines = [
        "# Swarm Execution Plan",
        "",
        f"- Mode: **`{plan.get('mode', 'quota').upper()}`** (endless quota: `{plan.get('endless_quota', False)}`) | "
        f"Critical path P90: **{plan.get('estimated_critical_path_p90_min', 0.0)}m**",
        f"- Horizon: {horizon_str}",
        f"- Tasks: **{sm['total_tasks']}** total -> "
        f"`P0-BURST` **{sm['p0_burst']}** | `P1-WAVE` **{sm['p1_wave']}** | "
        f"`P2-FILLER` **{sm['p2_filler']}** | `HOLD` **{sm['hold']}**",
        f"- Lanes: Fast **{sm['fast_lane_tasks']}** | Tail **{sm['tail_lane_tasks']}** (`0.8x` backoff on 429)",
        "",
        "## Execution Order",
        "",
        "| Bucket | Wave.Sub | Task | Tier | Pool | WS | Lane | P50/P90 (m) | Fit | ROI | Est % |",
        "| :--- | :---: | :--- | :---: | :--- | :---: | :---: | :---: | :--- | ---: | ---: |",
    ]
    for p in plan["execution_plan"]:
        lines.append(
            f"| `{p['bucket']}` | `{p['wave']}.{p['subwave']}` | `{p['id']}` | `{p['tier']}` | "
            f"`{p['assigned_pool']}` | `{p['workspace_mode']}` | `{p['lane']}` | "
            f"{p['p50_min']}/{p['p90_min']} | `{p['window_fit']}` | {p['roi_score']} | {p['est_pool_pct']}% |"
        )
    if plan["pool_allocation"]:
        lines.extend(
            [
                "",
                "## Pool Allocation",
                "",
                "| Pool | Tier | Price | Usable Start | Usable Left | Assigned Tasks | Backoff |",
                "| :--- | :--- | ---: | ---: | ---: | :--- | :---: |",
            ]
        )
        for pa in plan["pool_allocation"]:
            tlist = ", ".join(f"`{x}`" for x in pa["assigned_tasks"]) if pa["assigned_tasks"] else "-"
            lines.append(
                f"| `{pa['id']}` | `{pa['model_tier']}` | {pa['peak_hour_multiplier']}x | "
                f"{pa['initial_usable_pct']}% | {pa['remaining_usable_pct']}% | {tlist} | `0.8x` |"
            )
    if plan["hold_list"]:
        lines.extend(
            [
                "",
                "## HOLD / Gated Out",
                "",
                "| Task | Tier | Reason | P50/P90 (m) | Fit |",
                "| :--- | :---: | :--- | :---: | :--- |",
            ]
        )
        for h in plan["hold_list"]:
            lines.append(
                f"| `{h['id']}` | `{h['tier']}` | `{h['reason']}` | "
                f"{h['p50_min']}/{h['p90_min']} | `{h['window_fit']}` |"
            )
    notes = _ops.render_plan_notes(plan)
    if notes:
        lines.extend(notes)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 6: Leftover-window zero-risk filler generator (`suggest-fillers`)
# ---------------------------------------------------------------------------

def _is_test_file(rel_posix: str) -> bool:
    low = rel_posix.lower()
    parts = low.split("/")
    base = parts[-1]
    if any(p in ("test", "tests", "__tests__", "spec", "specs") for p in parts[:-1]):
        return True
    return (
        base.startswith("test_")
        or base.endswith("_test.py")
        or base.endswith("_test.go")
        or base.endswith("_test.rs")
        or ".test." in base
        or ".spec." in base
    )


def _normalize_module_stem(rel_posix: str) -> str:
    base = os.path.basename(rel_posix).lower()
    for suf in (".test.tsx", ".test.ts", ".test.jsx", ".test.js", ".spec.tsx", ".spec.ts", ".spec.jsx", ".spec.js"):
        if base.endswith(suf):
            return base[: -len(suf)]
    stem, _ = os.path.splitext(base)
    if stem.startswith("test_"):
        stem = stem[5:]
    if stem.endswith("_test"):
        stem = stem[:-5]
    return stem


def _scan_repo_structure(
    repo_root: str,
    *,
    large_file_lines: int = DEFAULT_LARGE_FILE_LINES,
    structure_only: bool = False,
    max_files: int = DEFAULT_SCAN_MAX_FILES,
) -> Dict[str, Any]:
    """Read-only structural scan. Never stores, prints, or emits code body or secrets."""
    root = pathlib.Path(repo_root).resolve()
    source_files: List[Dict[str, Any]] = []
    test_stems: Set[str] = set()
    doc_files: Set[str] = set()
    has_docs_dir = False
    scanned = 0
    skipped_sensitive = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS and not d.startswith("."))
        rel_dir = pathlib.Path(dirpath).relative_to(root).as_posix()
        if rel_dir == "docs" or any(p == "docs" for p in rel_dir.split("/")):
            has_docs_dir = True
        for fn in sorted(filenames):
            if scanned >= max_files:
                break
            rel_posix = fn if rel_dir == "." else f"{rel_dir}/{fn}"
            if _is_sensitive_path(rel_posix):
                skipped_sensitive += 1
                continue
            low_name = fn.lower()
            if rel_dir == "." and low_name in DOC_NAMES:
                doc_files.add(low_name)
            _, ext = os.path.splitext(low_name)
            if ext not in SOURCE_EXTENSIONS:
                continue
            scanned += 1
            if _is_test_file(rel_posix):
                test_stems.add(_normalize_module_stem(rel_posix))
                continue
            if low_name in SKIP_SOURCE_NAMES or low_name.endswith(".d.ts"):
                continue

            line_count = 0
            todo_count = 0
            fixme_count = 0
            full_path = os.path.join(dirpath, fn)
            try:
                st = os.stat(full_path)
                if st.st_size <= DEFAULT_SCAN_MAX_BYTES:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        for ln in f:
                            line_count += 1
                            if not structure_only:
                                if "TODO" in ln and _TODO_RE.search(ln):
                                    todo_count += 1
                                if "FIXME" in ln and _FIXME_RE.search(ln):
                                    fixme_count += 1
            except OSError:
                continue

            source_files.append(
                {
                    "path": rel_posix,
                    "stem": _normalize_module_stem(rel_posix),
                    "lines": line_count,
                    "todo_count": todo_count,
                    "fixme_count": fixme_count,
                    "is_large": line_count >= large_file_lines,
                }
            )
        if scanned >= max_files:
            break

    untested = [sf for sf in source_files if sf["stem"] not in test_stems]
    untested.sort(key=lambda x: (-x["lines"], x["path"]))
    large_files = sorted((sf for sf in source_files if sf["is_large"]), key=lambda x: (-x["lines"], x["path"]))
    todo_files = sorted(
        (sf for sf in source_files if (sf["todo_count"] + sf["fixme_count"]) > 0),
        key=lambda x: (-(x["todo_count"] + x["fixme_count"]), -x["lines"], x["path"]),
    )
    missing_docs = [d for d in ("readme.md", "contributing.md", "changelog.md") if d not in doc_files]

    return {
        "repo_label": root.name or ".",
        "files_scanned": scanned,
        "source_count": len(source_files),
        "test_stems_count": len(test_stems),
        "skipped_sensitive": skipped_sensitive,
        "has_docs_dir": has_docs_dir,
        "missing_docs": missing_docs,
        "untested_files": untested,
        "large_files": large_files,
        "todo_files": todo_files,
        "total_todo_markers": sum(sf["todo_count"] for sf in source_files),
        "total_fixme_markers": sum(sf["fixme_count"] for sf in source_files),
    }


def _slugify(val: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", val.lower()).strip("-")[:36] or "item"


def suggest_fillers(
    repo_root: str = ".",
    *,
    window_min: float = 25.0,
    tier: str = "flagship",
    reserve_buffer_ratio: float = DEFAULT_BUFFER_RATIO,
    max_fillers: int = DEFAULT_MAX_FILLERS,
    large_file_lines: int = DEFAULT_LARGE_FILE_LINES,
    structure_only: bool = False,
) -> Dict[str, Any]:
    """Generate zero-merge-risk, high-compounding P2-FILLER tasks for a leftover window."""
    norm_tier = tier.lower().strip()
    if norm_tier not in POOL_TIER_ALLOWED_TASK_TIERS:
        norm_tier = "flagship"
    allowed_task_tiers = set(POOL_TIER_ALLOWED_TASK_TIERS[norm_tier])
    fit_limit_min = round(max(0.5, window_min) * max(0.05, 1.0 - reserve_buffer_ratio), 2)
    scan = _scan_repo_structure(
        repo_root, large_file_lines=large_file_lines, structure_only=structure_only
    )

    raw_candidates: List[Dict[str, Any]] = []

    # 1. High-compounding untested module tests (isolated new test proposal, no prod edits)
    for sf in scan["untested_files"][:3]:
        p50, p90, t_tier = (4.0, 9.0, "T3") if sf["lines"] <= 300 else (6.0, 14.0, "T3")
        raw_candidates.append(
            {
                "id": f"filler-test-{_slugify(sf['stem'])}",
                "title": f"Draft isolated unit tests for untested module {sf['path']} ({sf['lines']} lines)",
                "tier": t_tier,
                "category": "fast_edit_or_check",
                "workload_class": "code_edit",
                "ev": 4.2 if sf["lines"] >= 150 else 3.2,
                "goal_alignment": 0.85,
                "urgency": 0.8,
                "est_tokens_k": 90 if sf["lines"] <= 300 else 150,
                "p50_min": p50,
                "p90_min": p90,
                "read_only": False,
                "write_scope": [f"tests/test_{_slugify(sf['stem'])}_filler.py"],
                "read_scope": [sf["path"]],
                "isolatable": True,
                "splittable": True,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "low_isolated",
                "filler_rationale": "Closes a test-coverage gap without modifying production source files.",
            }
        )

    # 2. Large-file decomposition blueprint (read-only, zero merge risk)
    for sf in scan["large_files"][:2]:
        raw_candidates.append(
            {
                "id": f"filler-blueprint-{_slugify(sf['stem'])}",
                "title": f"Read-only refactor blueprint for large module {sf['path']} ({sf['lines']} lines)",
                "tier": "T2" if norm_tier == "flagship" else "T3",
                "category": "cold_review",
                "workload_class": "llm_io",
                "ev": 3.8,
                "goal_alignment": 0.8,
                "urgency": 0.7,
                "est_tokens_k": 80,
                "p50_min": 3.0,
                "p90_min": 7.5,
                "read_only": True,
                "write_scope": [],
                "read_scope": [sf["path"]],
                "isolatable": True,
                "splittable": False,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "none",
                "filler_rationale": "Produces an actionable module-splitting plan with zero code churn.",
            }
        )

    # 3. TODO / FIXME triage index (counts only, read-only)
    if scan["todo_files"]:
        total_markers = scan["total_todo_markers"] + scan["total_fixme_markers"]
        top_paths = [sf["path"] for sf in scan["todo_files"][:3]]
        raw_candidates.append(
            {
                "id": "filler-todo-triage",
                "title": (
                    f"Read-only TODO/FIXME triage across {len(scan['todo_files'])} files "
                    f"({total_markers} markers)"
                ),
                "tier": "T4",
                "category": "micro_qa",
                "workload_class": "llm_io",
                "ev": 2.6 if total_markers >= 3 else 1.9,
                "goal_alignment": 0.75,
                "urgency": 0.6,
                "est_tokens_k": 45,
                "p50_min": 1.8,
                "p90_min": 4.5,
                "read_only": True,
                "write_scope": [],
                "read_scope": top_paths,
                "isolatable": True,
                "splittable": False,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "none",
                "filler_rationale": "Surfaces forgotten bugs and stale debt markers with zero merge risk.",
            }
        )

    # 4. Missing documentation outlines (read-only)
    if "readme.md" in scan["missing_docs"]:
        raw_candidates.append(
            {
                "id": "filler-doc-readme-outline",
                "title": "Draft README.md quickstart and architecture outline (read-only proposal)",
                "tier": "T4",
                "category": "micro_qa",
                "workload_class": "llm_io",
                "ev": 3.0,
                "goal_alignment": 0.8,
                "urgency": 0.65,
                "est_tokens_k": 40,
                "p50_min": 1.8,
                "p90_min": 4.5,
                "read_only": True,
                "write_scope": [],
                "read_scope": [],
                "isolatable": True,
                "splittable": False,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "none",
                "filler_rationale": "High-leverage onboarding improvement without altering code.",
            }
        )
    elif ("contributing.md" in scan["missing_docs"] or not scan["has_docs_dir"]) and scan["source_count"] >= 3:
        gap = "CONTRIBUTING.md" if "contributing.md" in scan["missing_docs"] else "docs/ index"
        raw_candidates.append(
            {
                "id": "filler-doc-gap-checklist",
                "title": f"Draft {gap} checklist from repository layout (read-only proposal)",
                "tier": "T4",
                "category": "micro_qa",
                "workload_class": "llm_io",
                "ev": 2.1,
                "goal_alignment": 0.7,
                "urgency": 0.55,
                "est_tokens_k": 35,
                "p50_min": 1.5,
                "p90_min": 3.8,
                "read_only": True,
                "write_scope": [],
                "read_scope": [],
                "isolatable": True,
                "splittable": False,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "none",
                "filler_rationale": "Fills a lightweight documentation gap; safe to stop anytime.",
            }
        )

    # 5. Flagship adversarial edge-case cold-read (only when flagship window >= 12m)
    if norm_tier == "flagship" and scan["source_count"] >= 3 and fit_limit_min >= 12.0:
        raw_candidates.append(
            {
                "id": "filler-flagship-cold-audit",
                "title": "Read-only adversarial edge-case & failure-mode audit of largest modules",
                "tier": "T2",
                "category": "research_or_audit",
                "workload_class": "llm_io",
                "ev": 4.5,
                "goal_alignment": 0.9,
                "urgency": 0.75,
                "est_tokens_k": 140,
                "p50_min": 6.0,
                "p90_min": 12.0,
                "read_only": True,
                "write_scope": [],
                "read_scope": [sf["path"] for sf in scan["large_files"][:2]],
                "isolatable": True,
                "splittable": False,
                "gates_mounted": True,
                "depends_on": [],
                "stop_anytime": True,
                "merge_risk": "none",
                "filler_rationale": "Best use of a spare flagship window: catches silent bugs with zero merge risk.",
            }
        )

    selected: List[Dict[str, Any]] = []
    skipped: List[Dict[str, str]] = []
    for c in raw_candidates:
        if c["tier"] not in allowed_task_tiers:
            skipped.append({"id": c["id"], "reason": f"tier_mismatch:{c['tier']}_vs_{norm_tier}"})
            continue
        if float(c["p90_min"]) > fit_limit_min:
            skipped.append({"id": c["id"], "reason": f"exceeds_fit_limit:{c['p90_min']}m>{fit_limit_min}m"})
            continue
        selected.append(c)

    selected.sort(
        key=lambda x: (
            0 if x["merge_risk"] == "none" else 1,
            -round((x["ev"] * x["goal_alignment"]) / max(0.5, x["p90_min"]), 4),
            x["id"],
        )
    )
    selected = selected[: max(1, max_fillers)]

    if not selected:
        recommendation = "leave_unspent"
        message = (
            "No high-value, zero-risk filler fits this leftover window and tier. "
            "Leave expiring quota unspent rather than generating low-value code bloat."
        )
    else:
        recommendation = "run_fillers"
        message = (
            f"Found {len(selected)} stop-anytime filler task(s) fitting <= {fit_limit_min}m "
            f"on tier '{norm_tier}'. Feed this JSON directly into `plan --tasks <file>`."
        )

    return {
        "schema_version": "swarm-it.fillers.v1",
        "window_min": round(window_min, 1),
        "fit_limit_min": fit_limit_min,
        "tier": norm_tier,
        "recommendation": recommendation,
        "message": message,
        "repo_summary": {
            "repo_label": scan["repo_label"],
            "files_scanned": scan["files_scanned"],
            "source_count": scan["source_count"],
            "test_stems_count": scan["test_stems_count"],
            "untested_count": len(scan["untested_files"]),
            "large_file_count": len(scan["large_files"]),
            "todo_file_count": len(scan["todo_files"]),
            "total_todo_markers": scan["total_todo_markers"],
            "total_fixme_markers": scan["total_fixme_markers"],
            "missing_docs": scan["missing_docs"],
            "skipped_sensitive": scan["skipped_sensitive"],
            "structure_only": structure_only,
        },
        "tasks": selected,
        "skipped_candidates": skipped,
        "privacy_note": "Read-only layout and integer marker counts only; zero source code bodies or secrets emitted.",
    }


def render_fillers_md(data: Dict[str, Any]) -> str:
    rs = data["repo_summary"]
    lines = [
        "# Swarm-It Leftover-Window Fillers (`P2-FILLER`)",
        "",
        f"- Repo: `{rs['repo_label']}` | Window: **{data['window_min']}m** "
        f"(fit limit **{data['fit_limit_min']}m**) | Tier: **`{data['tier']}`**",
        f"- Scan: `{rs['source_count']}` source files, `{rs['untested_count']}` untested, "
        f"`{rs['large_file_count']}` large, `{rs['total_todo_markers']}` TODO / `{rs['total_fixme_markers']}` FIXME "
        f"(skipped `{rs['skipped_sensitive']}` sensitive files)",
        f"- Recommendation: **`{data['recommendation']}`** — {data['message']}",
        "",
    ]
    if data["tasks"]:
        lines.extend(
            [
                "| ID | Tier | P50/P90 (m) | Merge Risk | EV | Task |",
                "| :--- | :---: | :---: | :---: | ---: | :--- |",
            ]
        )
        for t in data["tasks"]:
            lines.append(
                f"| `{t['id']}` | `{t['tier']}` | {t['p50_min']}/{t['p90_min']} | "
                f"`{t['merge_risk']}` | {t['ev']} | {t['title']} |"
            )
    else:
        lines.append("> Leave expiring quota unspent rather than creating unnecessary code churn.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 7: Dynamic interval burn-rate monitor & cache keepalive (`pace`)
# ---------------------------------------------------------------------------

def run_pace(
    prev_census: Dict[str, Any],
    curr_census: Dict[str, Any],
    *,
    elapsed_min: Optional[float] = None,
    cache_keepalive_min: float = DEFAULT_CACHE_KEEPALIVE_MIN,
    stall_burn_floor_pct: float = 0.1,
    under_ratio: float = 0.75,
    over_ratio: float = 1.25,
    allow_cache_cliff: bool = False,
    delivery_ratio: Optional[float] = None,
    expected_interval_min: Optional[float] = None,
    wall_elapsed_sec: Optional[float] = None,
    mono_elapsed_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """Compare two census snapshots to detect burn-rate drift, stalls, and cache keepalive."""
    eff_keepalive, clamp_warning = _ops.clamp_cache_interval(
        cache_keepalive_min, allow_cache_cliff=allow_cache_cliff
    )
    cache_keepalive_min = eff_keepalive
    if elapsed_min is not None and elapsed_min > 0:
        eff_elapsed = float(elapsed_min)
        elapsed_source = "explicit_flag"
    else:
        t0 = parse_ts(prev_census.get("generated_at"))
        t1 = parse_ts(curr_census.get("generated_at"))
        if t0 is not None and t1 is not None and t1 > t0:
            eff_elapsed = (t1 - t0) / 60.0
            elapsed_source = "census_timestamps"
        else:
            eff_elapsed = 30.0
            elapsed_source = "default_30m_fallback"

    prev_map = {str(p.get("id")): p for p in (prev_census.get("pools") or []) if isinstance(p, dict)}
    curr_map = {str(p.get("id")): p for p in (curr_census.get("pools") or []) if isinstance(p, dict)}
    elapsed_hr = max(eff_elapsed / 60.0, 1.0 / 60.0)

    pool_reports: List[Dict[str, Any]] = []
    min_reset_min: Optional[float] = None
    directives_seen: List[str] = []

    for pid in sorted(set(prev_map.keys()) & set(curr_map.keys())):
        bp = prev_map[pid]
        cp = curr_map[pid]
        b_rem = bp.get("remaining_pct")
        c_rem = cp.get("remaining_pct")
        if not isinstance(b_rem, (int, float)) or not isinstance(c_rem, (int, float)):
            continue
        b_rem_f = float(b_rem)
        c_rem_f = float(c_rem)
        c_reserve = float(cp.get("reserve_pct", DEFAULT_RESERVE_PCT) or DEFAULT_RESERVE_PCT)
        c_usable = (
            float(cp["usable_pct"])
            if isinstance(cp.get("usable_pct"), (int, float))
            else max(0.0, c_rem_f - c_reserve)
        )
        c_rst = cp.get("minutes_to_reset")
        if isinstance(c_rst, (int, float)):
            min_reset_min = float(c_rst) if min_reset_min is None else min(min_reset_min, float(c_rst))

        # Target burn rate based on starting usable quota and starting time to reset
        target_rate = bp.get("target_burn_pct_per_hr")
        if not isinstance(target_rate, (int, float)):
            b_usable = (
                float(bp["usable_pct"])
                if isinstance(bp.get("usable_pct"), (int, float))
                else max(0.0, b_rem_f - c_reserve)
            )
            b_rst = bp.get("minutes_to_reset")
            if isinstance(b_rst, (int, float)) and float(b_rst) > 0:
                target_rate = round(b_usable / (float(b_rst) / 60.0), 2)
            else:
                target_rate = None

        if cp.get("eligible") is False:
            reset_up = c_rem_f > (b_rem_f + 5.0)
            if not reset_up:
                pool_reports.append(
                    {
                        "id": pid,
                        "action": "UNAVAILABLE",
                        "advice": (
                            "Pool is currently ineligible/gated (offline, blocked, stale, unauthorized, "
                            "or at reserve); skipped from burn pacing."
                        ),
                        "before_remaining_pct": round(b_rem_f, 2),
                        "after_remaining_pct": round(c_rem_f, 2),
                        "usable_pct": round(c_usable, 2),
                        "minutes_to_reset": round(float(c_rst), 1) if isinstance(c_rst, (int, float)) else None,
                        "actual_burned_pct": round(max(0.0, b_rem_f - c_rem_f), 2),
                        "actual_burn_pct_per_hr": 0.0,
                        "target_burn_pct_per_hr": (
                            round(float(target_rate), 2) if isinstance(target_rate, (int, float)) else None
                        ),
                        "burn_ratio": None,
                        "projected_usable_left_at_reset_pct": None,
                        "minutes_until_reserve_hit": None,
                    }
                )
                continue
        reset_detected = c_rem_f > (b_rem_f + 5.0)
        if reset_detected:
            actual_burned = 0.0
            actual_rate = 0.0
            burn_ratio = None
            proj_at_reset = round(c_usable, 2)
            min_to_reserve = None
            action = "RESET_DETECTED"
            advice = "Remaining quota jumped upward (>5%); verify fresh window before ramping concurrency."
        elif c_usable <= 0.0:
            actual_burned = round(max(0.0, b_rem_f - c_rem_f), 2)
            actual_rate = round(actual_burned / elapsed_hr, 2)
            burn_ratio = round(actual_rate / float(target_rate), 2) if (target_rate and target_rate > 0) else None
            proj_at_reset = 0.0
            min_to_reserve = 0.0
            action = "EXHAUSTED_OR_RESERVE"
            advice = "Pool reached reserve floor; stop dispatching here and offload to healthy or remote pools."
        else:
            actual_burned = round(max(0.0, b_rem_f - c_rem_f), 2)
            actual_rate = round(actual_burned / elapsed_hr, 2)
            burn_ratio = round(actual_rate / float(target_rate), 2) if (target_rate and target_rate > 0) else None
            rem_hr = (float(c_rst) / 60.0) if isinstance(c_rst, (int, float)) else None
            proj_at_reset = round(max(0.0, c_usable - actual_rate * rem_hr), 2) if rem_hr is not None else None
            min_to_reserve = round((c_usable / actual_rate) * 60.0, 1) if actual_rate > 0.01 else None

            if (
                actual_burned <= stall_burn_floor_pct
                and eff_elapsed >= 10.0
                and c_usable >= 10.0
                and (target_rate is not None and float(target_rate) >= 5.0)
            ):
                action = "POOL_STALLED_REBALANCE"
                advice = (
                    "Virtually zero burn while quota is expiring; "
                    "check for hung workers, 429s, or auth expiry and rebalance."
                )
            elif (
                (burn_ratio is not None and burn_ratio > over_ratio)
                or (
                    min_to_reserve is not None
                    and isinstance(c_rst, (int, float))
                    and min_to_reserve < float(c_rst) * 0.85
                )
            ):
                action = "OVER_BURNING_THROTTLE"
                advice = (
                    "Burning faster than sustainable pace; "
                    "apply 0.8x concurrency backoff or defer non-urgent P2 work."
                )
            elif (
                c_usable >= 10.0
                and isinstance(c_rst, (int, float))
                and burn_ratio is not None
                and burn_ratio < under_ratio
            ):
                action = "UNDER_BURNING_RAMP_UP"
                advice = (
                    "Under target burn rate; launch next ready wave "
                    "or run `suggest-fillers` for spare-window work."
                )
            else:
                action = "ON_TRACK"
                advice = "Burn rate aligns with reset horizon; maintain current concurrency."

        directives_seen.append(action)
        pool_reports.append(
            {
                "id": pid,
                "action": action,
                "advice": advice,
                "before_remaining_pct": round(b_rem_f, 2),
                "after_remaining_pct": round(c_rem_f, 2),
                "usable_pct": round(c_usable, 2),
                "minutes_to_reset": round(float(c_rst), 1) if isinstance(c_rst, (int, float)) else None,
                "actual_burned_pct": actual_burned,
                "actual_burn_pct_per_hr": actual_rate,
                "target_burn_pct_per_hr": (
                    round(float(target_rate), 2) if isinstance(target_rate, (int, float)) else None
                ),
                "burn_ratio": burn_ratio,
                "projected_usable_left_at_reset_pct": proj_at_reset,
                "minutes_until_reserve_hit": min_to_reserve,
            }
        )

    burn_deltas = [
        (p["burn_ratio"] - 1.0) for p in pool_reports if isinstance(p.get("burn_ratio"), (int, float))
    ]
    max_burn_delta = max(burn_deltas) if burn_deltas else None
    extra = _ops.evaluate_pace_extra_signals(
        burn_delta=max_burn_delta,
        delivery_ratio=delivery_ratio,
        wall_elapsed_sec=wall_elapsed_sec,
        mono_elapsed_sec=mono_elapsed_sec,
        expected_interval_min=expected_interval_min,
        actual_elapsed_min=eff_elapsed,
    )
    priority_order = (
        "POOL_STALLED_REBALANCE",
        "OVER_BURNING_THROTTLE",
        "UNDER_BURNING_RAMP_UP",
        "RESET_DETECTED",
        "EXHAUSTED_OR_RESERVE",
        "ON_TRACK",
    )
    overall_action = next((a for a in priority_order if a in directives_seen), "ON_TRACK")
    if extra["thrashing_burn"]:
        overall_action = "THRASHING_BURN"
    elif extra["clock_gap"] and overall_action == "UNDER_BURNING_RAMP_UP":
        overall_action = "CLOCK_GAP"
    elif extra["delivery_lag"] and overall_action in ("UNDER_BURNING_RAMP_UP", "ON_TRACK"):
        overall_action = "DELIVERY_LAG"
    cache_keepalive_due = eff_elapsed >= cache_keepalive_min
    wake_monitor = overall_action != "ON_TRACK" or cache_keepalive_due
    if (
        (min_reset_min is not None and min_reset_min <= 180.0)
        or overall_action not in ("ON_TRACK", "EXHAUSTED_OR_RESERVE")
    ):
        next_check_min = int(DEFAULT_PACE_FAST_CHECK_MIN)
    else:
        next_check_min = int(cache_keepalive_min)

    pace_out: Dict[str, Any] = {
        "schema_version": "swarm-it.pace.v1",
        "generated_at": curr_census.get("generated_at") or fmt_iso(dt.datetime.now(dt.timezone.utc).timestamp()),
        "elapsed_min": round(eff_elapsed, 1),
        "elapsed_source": elapsed_source,
        "overall_action": overall_action,
        "wake_monitor_session": wake_monitor,
        "cache_keepalive_due": cache_keepalive_due,
        "cache_keepalive_limit_min": cache_keepalive_min,
        "backoff_factor": DEFAULT_BACKOFF_FACTOR,
        "signals": extra,
        "recommended_next_check_min": next_check_min,
        "cache_note": (
            f"Check every {int(DEFAULT_PACE_FAST_CHECK_MIN)}m or {int(cache_keepalive_min)}m "
            "(avoid 60m intervals — they frequently cross 1-hour prompt-cache TTL and cause cache misses)."
        ),
        "pools": pool_reports,
    }
    if clamp_warning:
        pace_out["warnings"] = [clamp_warning]
    return pace_out


def render_pace_md(pace: Dict[str, Any]) -> str:
    lines = [
        "# Swarm-It Dynamic Pace Check",
        "",
        f"- Elapsed: **{pace['elapsed_min']}m** (`{pace['elapsed_source']}`) | "
        f"Overall action: **`{pace['overall_action']}`** | "
        f"Wake monitor session: **`{pace['wake_monitor_session']}`**",
        f"- Recommended next check: **`{pace['recommended_next_check_min']}m`** "
        f"(cache keepalive due: `{pace['cache_keepalive_due']}`)",
        f"- Cache tip: {pace['cache_note']}",
        "",
        "| Pool ID | Action | Before -> After | Burn/hr (act/tgt) | Ratio | Reset In | Advice |",
        "| :--- | :--- | :---: | :---: | ---: | ---: | :--- |",
    ]
    for p in pace["pools"]:
        tgt = f"{p['target_burn_pct_per_hr']}%" if p["target_burn_pct_per_hr"] is not None else "-"
        ratio = f"{p['burn_ratio']}x" if p["burn_ratio"] is not None else "-"
        rst = f"{p['minutes_to_reset']}m" if p["minutes_to_reset"] is not None else "-"
        lines.append(
            f"| `{p['id']}` | `{p['action']}` | {p['before_remaining_pct']}% -> {p['after_remaining_pct']}% | "
            f"{p['actual_burn_pct_per_hr']}% / {tgt} | {ratio} | {rst} | {p['advice']} |"
        )
    if not pace["pools"]:
        lines.append("| *(no overlapping pools with numeric remaining_pct)* | - | - | - | - | - | - |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Subcommand 8: ROI report & self-calibration ledger (`report`)
# ---------------------------------------------------------------------------

def _classify_outcome_status(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s in COMPLETED_OUTCOME_STATUSES:
        return "completed"
    if s in WASTE_OUTCOME_STATUSES:
        if "timeout" in s or "timed_out" in s:
            return "timeout"
        if "abort" in s or "cancel" in s or "drop" in s or "strand" in s:
            return "aborted"
        return "failed"
    return "other"


def _compute_saved_from_expiry(
    before_census: Optional[Dict[str, Any]],
    after_census: Optional[Dict[str, Any]],
    expiring_horizon_min: float,
) -> Dict[str, Any]:
    if not before_census:
        return {
            "available": False,
            "expiring_pct_saved": 0.0,
            "estimated_saved_tokens_k": 0.0,
            "total_pct_burned": 0.0,
            "reset_detected_pools": [],
            "pools": [],
        }
    before_pools = {str(p.get("id")): p for p in (before_census.get("pools") or []) if isinstance(p, dict)}
    after_pools = (
        {str(p.get("id")): p for p in (after_census.get("pools") or []) if isinstance(p, dict)}
        if after_census
        else {}
    )
    pool_rows: List[Dict[str, Any]] = []
    reset_pools: List[str] = []
    exp_saved_pct = 0.0
    exp_saved_tok_k = 0.0
    total_burned_pct = 0.0

    for pid, bp in sorted(before_pools.items()):
        b_rem = bp.get("remaining_pct")
        if not isinstance(b_rem, (int, float)):
            continue
        rst = bp.get("minutes_to_reset")
        is_exp = bool(bp.get("is_expiring")) or (isinstance(rst, (int, float)) and float(rst) <= expiring_horizon_min)
        if pid not in after_pools:
            continue
        ap = after_pools[pid]
        a_rem = ap.get("remaining_pct")
        if not isinstance(a_rem, (int, float)):
            continue
        if float(a_rem) > float(b_rem) + 5.0:
            reset_pools.append(pid)
            pool_rows.append(
                {
                    "id": pid,
                    "is_expiring": is_exp,
                    "before_remaining_pct": round(float(b_rem), 2),
                    "after_remaining_pct": round(float(a_rem), 2),
                    "burned_pct": None,
                    "estimated_saved_tokens_k": None,
                    "note": "reset_detected_during_sprint",
                }
            )
            continue
        burned = round(max(0.0, float(b_rem) - float(a_rem)), 2)
        cap_k = max(0.0, float(bp.get("token_capacity_k", 3000.0) or 3000.0))
        saved_k = round(cap_k * (burned / 100.0), 1)
        total_burned_pct += burned
        if is_exp:
            exp_saved_pct += burned
            exp_saved_tok_k += saved_k
        pool_rows.append(
            {
                "id": pid,
                "is_expiring": is_exp,
                "before_remaining_pct": round(float(b_rem), 2),
                "after_remaining_pct": round(float(a_rem), 2),
                "burned_pct": burned,
                "estimated_saved_tokens_k": saved_k if is_exp else 0.0,
                "note": "saved_from_expiry" if (is_exp and burned > 0) else "regular_burn",
            }
        )

    return {
        "available": bool(after_census),
        "expiring_pct_saved": round(exp_saved_pct, 2),
        "estimated_saved_tokens_k": round(exp_saved_tok_k, 1),
        "total_pct_burned": round(total_burned_pct, 2),
        "reset_detected_pools": reset_pools,
        "pools": pool_rows,
    }


def _append_sanitized_ledger(ledger_path: str, entries: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    p = pathlib.Path(ledger_path)
    existing_hashes: Set[str] = set()
    if p.exists():
        for row in _load_jsonl_dicts(str(p)):
            rh = row.get("record_hash")
            if isinstance(rh, str) and rh:
                existing_hashes.add(rh)
    p.parent.mkdir(parents=True, exist_ok=True)
    appended = 0
    skipped = 0
    new_lines: List[str] = []
    for ent in entries:
        rh = ent["record_hash"]
        if rh in existing_hashes:
            skipped += 1
            continue
        new_lines.append(json.dumps(ent, ensure_ascii=False, sort_keys=True))
        existing_hashes.add(rh)
        appended += 1
    if new_lines:
        _io.append_jsonl_locked(str(p), new_lines)
    return {"path": os.path.basename(str(p)), "appended": appended, "skipped_duplicates": skipped}


def run_report(
    outcomes: Sequence[Dict[str, Any]],
    *,
    before_census: Optional[Dict[str, Any]] = None,
    after_census: Optional[Dict[str, Any]] = None,
    plan: Optional[Dict[str, Any]] = None,
    expiring_horizon_min: float = DEFAULT_EXPIRING_HORIZON_MIN,
    append_ledger_path: Optional[str] = None,
    now_ts: Optional[float] = None,
    artifacts_dir: Optional[str] = None,
) -> Dict[str, Any]:
    now = now_ts if now_ts is not None else dt.datetime.now(dt.timezone.utc).timestamp()
    plan_map: Dict[str, Dict[str, Any]] = {}
    if plan and isinstance(plan.get("execution_plan"), list):
        for pt in plan["execution_plan"]:
            if isinstance(pt, dict) and pt.get("id"):
                plan_map[str(pt["id"])] = pt

    counts: collections.Counter[str] = collections.Counter()
    completed_ev = 0.0
    wasted_ev = 0.0
    completed_tok_k = 0.0
    wasted_tok_k = 0.0

    calib_pairs: List[Dict[str, Any]] = []
    ledger_entries: List[Dict[str, Any]] = []

    for row in outcomes:
        tid = str(row.get("id") or "")
        pm = plan_map.get(tid, {})
        bucket = _classify_outcome_status(row.get("status", "completed"))
        if bucket == "completed" and row.get("output_contract"):
            ok, bad_bucket, _ = _io.verify_output_contract(row, base_dir=artifacts_dir)
            if not ok:
                bucket = bad_bucket
        counts[bucket] += 1

        ev = float(row["ev"]) if isinstance(row.get("ev"), (int, float)) else float(pm.get("ev", 0.0) or 0.0)
        tok_k = 0.0
        if isinstance(row.get("tokens_k"), (int, float)) and float(row["tokens_k"]) > 0:
            tok_k = float(row["tokens_k"])
        elif isinstance(row.get("tokens"), (int, float)) and float(row["tokens"]) > 0:
            tok_k = float(row["tokens"]) / 1000.0

        if bucket == "completed":
            completed_ev += ev
            completed_tok_k += tok_k
        elif bucket in ("failed", "timeout", "aborted", "invalid_output"):
            wasted_ev += ev
            wasted_tok_k += tok_k

        actual_min = _extract_record_duration_min(row)
        category = (
            str(row.get("category") or row.get("task_type") or pm.get("category") or "unknown").strip() or "unknown"
        )
        model_fam = normalize_model_family(row.get("model"))
        ended_iso = fmt_iso(parse_ts(row.get("ended_at") or row.get("created_at"))) or fmt_iso(now)

        pred_p50 = row.get("pred_p50_min", row.get("p50_min", pm.get("p50_min")))
        pred_p90 = row.get("pred_p90_min", row.get("p90_min", pm.get("p90_min")))

        if bucket == "completed" and actual_min is not None and actual_min > 0:
            if (
                isinstance(pred_p50, (int, float))
                and isinstance(pred_p90, (int, float))
                and pred_p50 > 0
                and pred_p90 > 0
            ):
                calib_pairs.append(
                    {
                        "category": category,
                        "actual_min": float(actual_min),
                        "pred_p50_min": float(pred_p50),
                        "pred_p90_min": float(pred_p90),
                    }
                )
            raw_key = f"{category}|{round(actual_min, 2)}|{int(round(tok_k * 1000))}|{model_fam}|{ended_iso}"
            rec_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()[:12]
            ledger_entries.append(
                {
                    "source": "ledger",
                    "category": category,
                    "duration_min": round(float(actual_min), 2),
                    "tokens": int(round(tok_k * 1000)),
                    "model": model_fam,
                    "outcome_status": "completed",
                    "ended_at": ended_iso,
                    "record_hash": rec_hash,
                }
            )

    total = len(outcomes)
    completed = counts["completed"]
    waste_count = counts["failed"] + counts["timeout"] + counts["aborted"] + counts["invalid_output"]
    completion_rate = round((completed / total) * 100.0, 1) if total > 0 else 0.0
    waste_rate = round((waste_count / total) * 100.0, 1) if total > 0 else 0.0
    total_ev = completed_ev + wasted_ev
    ev_realization = round((completed_ev / total_ev) * 100.0, 1) if total_ev > 0 else 0.0
    total_tok_k = completed_tok_k + wasted_tok_k
    tok_waste_rate = round((wasted_tok_k / total_tok_k) * 100.0, 1) if total_tok_k > 0 else 0.0

    def summarize_calib(items: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
        if not items:
            return {
                "sample_count": 0,
                "p50_mae_min": 0.0,
                "p50_bias_min": 0.0,
                "p50_mape_pct": 0.0,
                "p90_coverage_pct": 0.0,
                "p90_overrun_count": 0,
                "verdict": "insufficient_samples",
            }
        n = len(items)
        mae = sum(abs(x["actual_min"] - x["pred_p50_min"]) for x in items) / n
        bias = sum(x["actual_min"] - x["pred_p50_min"] for x in items) / n
        mape = sum(abs(x["actual_min"] - x["pred_p50_min"]) / max(0.1, x["pred_p50_min"]) for x in items) / n * 100.0
        within_p90 = sum(1 for x in items if x["actual_min"] <= x["pred_p90_min"])
        cov = (within_p90 / n) * 100.0
        overruns = n - within_p90
        if n < 3:
            verdict = "insufficient_samples"
        elif cov < 80.0:
            verdict = "underestimated_p90"
        elif n < 10:
            verdict = "insufficient_samples"
        elif cov > 97.0:
            verdict = "overly_conservative"
        else:
            verdict = "well_calibrated"
        return {
            "sample_count": n,
            "p50_mae_min": round(mae, 2),
            "p50_bias_min": round(bias, 2),
            "p50_mape_pct": round(mape, 1),
            "p90_coverage_pct": round(cov, 1),
            "p90_overrun_count": overruns,
            "verdict": verdict,
        }

    by_cat_pairs: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for cp in calib_pairs:
        by_cat_pairs[cp["category"]].append(cp)

    saved = _compute_saved_from_expiry(before_census, after_census, expiring_horizon_min)
    ledger_info = _append_sanitized_ledger(append_ledger_path, ledger_entries) if append_ledger_path else None

    return {
        "schema_version": "swarm-it.report.v1",
        "generated_at": fmt_iso(now),
        "saved_from_expiry": saved,
        "outcomes_summary": {
            "total": total,
            "completed": completed,
            "failed": counts["failed"],
            "timeout": counts["timeout"],
            "aborted": counts["aborted"],
            "invalid_output": counts["invalid_output"],
            "other": counts["other"],
            "completion_rate_pct": completion_rate,
            "waste_rate_pct": waste_rate,
            "completed_ev": round(completed_ev, 2),
            "wasted_ev": round(wasted_ev, 2),
            "ev_realization_pct": ev_realization,
            "completed_tokens_k": round(completed_tok_k, 1),
            "wasted_tokens_k": round(wasted_tok_k, 1),
            "token_waste_rate_pct": tok_waste_rate,
        },
        "calibration": {
            **summarize_calib(calib_pairs),
            "by_category": {k: summarize_calib(v) for k, v in sorted(by_cat_pairs.items())},
        },
        "ledger_update": ledger_info,
        "privacy_note": (
            "Ledger appends sanitized numeric duration/model-family records only; "
            "no task IDs, titles, or prompts."
        ),
    }


def render_report_md(rep: Dict[str, Any]) -> str:
    sv = rep["saved_from_expiry"]
    os_ = rep["outcomes_summary"]
    cal = rep["calibration"]
    lines = [
        "# Swarm-It Sprint ROI Report",
        "",
        f"- Generated: `{rep['generated_at']}`",
        f"- Completion rate: **{os_['completion_rate_pct']}%** (`{os_['completed']}/{os_['total']}`) | "
        f"Waste rate: **{os_['waste_rate_pct']}%** (failed `{os_['failed']}`, "
        f"timeout `{os_['timeout']}`, aborted `{os_['aborted']}`)",
        f"- EV realization: **{os_['ev_realization_pct']}%** "
        f"(`{os_['completed_ev']}` delivered / `{os_['wasted_ev']}` wasted) | "
        f"Token waste rate: **{os_['token_waste_rate_pct']}%** "
        f"(`{os_['wasted_tokens_k']}k` wasted / `{os_['completed_tokens_k']}k` completed)",
    ]
    if sv["available"]:
        lines.append(
            f"- **Saved from expiry**: **{sv['expiring_pct_saved']}%** expiring quota "
            f"(~`{sv['estimated_saved_tokens_k']}k` tokens) "
            f"| Total quota burned: `{sv['total_pct_burned']}%`"
        )
        if sv["reset_detected_pools"]:
            lines.append(f"- Reset rollover detected (excluded from burn): {', '.join(sv['reset_detected_pools'])}")
    else:
        lines.append("- Saved from expiry: *(pass both `--before-census` and `--after-census` to compute pool deltas)*")

    lines.extend(
        [
            "",
            "## Duration Calibration (Actual vs Predicted P50/P90)",
            "",
            f"- Samples: **{cal['sample_count']}** | P50 MAE: `{cal['p50_mae_min']}m` "
            f"(bias `{cal['p50_bias_min']:+}m`, "
            f"MAPE `{cal['p50_mape_pct']}%`) | P90 coverage: **{cal['p90_coverage_pct']}%** "
            f"(overruns: `{cal['p90_overrun_count']}`) | Verdict: **`{cal['verdict']}`**",
        ]
    )
    if cal["by_category"]:
        lines.extend(
            [
                "",
                "| Category | N | P50 MAE (m) | P50 Bias (m) | P90 Coverage | Overruns | Verdict |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        )
        for cat, st in cal["by_category"].items():
            lines.append(
                f"| `{cat}` | {st['sample_count']} | {st['p50_mae_min']} | {st['p50_bias_min']:+} | "
                f"{st['p90_coverage_pct']}% | {st['p90_overrun_count']} | `{st['verdict']}` |"
            )
    if sv["pools"]:
        lines.extend(
            [
                "",
                "## Pool Quota Delta",
                "",
                "| Pool | Expiring | Before | After | Burned | Saved Est (k) | Note |",
                "| :--- | :---: | ---: | ---: | ---: | ---: | :--- |",
            ]
        )
        for p in sv["pools"]:
            brn = f"{p['burned_pct']}%" if p["burned_pct"] is not None else "-"
            stk = f"{p['estimated_saved_tokens_k']}k" if p["estimated_saved_tokens_k"] is not None else "-"
            lines.append(
                f"| `{p['id']}` | `{p['is_expiring']}` | {p['before_remaining_pct']}% | "
                f"{p['after_remaining_pct']}% | {brn} | {stk} | `{p['note']}` |"
            )
    if rep.get("ledger_update"):
        lu = rep["ledger_update"]
        lines.extend(
            [
                "",
                f"- Calibration ledger updated: `{lu['path']}` "
                f"(+{lu['appended']} added, {lu['skipped_duplicates']} duplicates skipped)",
            ]
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _emit_output(
    data: Dict[str, Any],
    md_text: str,
    fmt: str,
    out_json: Optional[str],
    out_md: Optional[str],
) -> None:
    if out_json:
        atomic_write_text(out_json, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    if out_md:
        atomic_write_text(out_md, md_text)
    if fmt == "json":
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif fmt == "md":
        print(md_text, end="")
    else:
        print(md_text, end="")
        if not out_json:
            print("\n```json")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            print("```")


def _add_out_args(p: argparse.ArgumentParser, default: str = "md") -> None:
    p.add_argument("--format", dest="fmt", choices=("md", "json", "both"), default=default)
    p.add_argument("--out-json", default=None)
    p.add_argument("--out-md", default=None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="swarm_it",
        description="Fast, host-safe, ROI-ranked multi-agent swarm planner (speed & quota modes).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cap = sub.add_parser("capacity", help="Estimate local CPU/RAM/swap/disk headroom & safe concurrency (<200ms).")
    p_cap.add_argument("--disk-path", default="~")
    p_cap.add_argument("--disk-floor-gb", type=float, default=DEFAULT_DISK_FLOOR_GB)
    p_cap.add_argument("--wave0-ratio", type=float, default=DEFAULT_WAVE0_RATIO)
    p_cap.add_argument("--wave0-max", type=int, default=DEFAULT_WAVE0_MAX)
    p_cap.add_argument("--now", dest="now_iso", default=None)
    _add_out_args(p_cap)

    p_qs = sub.add_parser("quickstart", help="Stage-0 fast ignition: pick Wave-0 tasks + parallel analysis commands.")
    p_qs.add_argument("--tasks", required=True, help="Path to tasks JSON.")
    p_qs.add_argument("--capacity", default=None, help="Optional pre-probed capacity JSON.")
    p_qs.add_argument(
        "--mode",
        choices=("speed", "quota"),
        default="speed",
        help="Optimization mode: min-makespan speed or expiring quota harvest.",
    )
    p_qs.add_argument("--goal-contract", default=None, help="Optional goal_contract.v1 JSON path.")
    p_qs.add_argument("--harvest", choices=("off", "fast"), default="off", help="Optional L1 anchor harvest.")
    p_qs.add_argument("--repo", default=".", help="Repo root for --harvest fast.")
    p_qs.add_argument("--window-min", type=float, default=None)
    p_qs.add_argument("--reserve-buffer-ratio", type=float, default=DEFAULT_BUFFER_RATIO)
    p_qs.add_argument("--goal-min", type=float, default=DEFAULT_GOAL_MIN)
    p_qs.add_argument("--max-wave0", type=int, default=DEFAULT_WAVE0_MAX)
    _add_out_args(p_qs)

    p_cen = sub.add_parser("census", help="Inventory multi-pool quotas, reset windows, and reserve fallback hints.")
    p_cen.add_argument(
        "--remote-cli",
        default=None,
        help=f"Optional external fleet/queue CLI (defaults to ${REMOTE_CLI_ENV}).",
    )
    p_cen.add_argument("--skip-remote", action="store_true", help="Skip optional external queue CLI probe.")
    p_cen.add_argument("--skip-local", action="store_true")
    p_cen.add_argument("--pools-json", default=None)
    p_cen.add_argument("--reserve-pct", type=float, default=DEFAULT_RESERVE_PCT)
    p_cen.add_argument("--reserve-hint-pct", type=float, default=DEFAULT_RESERVE_HINT_PCT)
    p_cen.add_argument("--now", dest="now_iso", default=None)
    _add_out_args(p_cen)

    p_prof = sub.add_parser("profile", help="Profile historical session durations (read-only).")
    p_prof.add_argument("--sources", default="codex,claude,antigravity", help="Comma-separated sources.")
    p_prof.add_argument("--custom-jsonl", action="append", default=[], help="Extra JSONL files of duration records.")
    p_prof.add_argument("--recent-days", type=float, default=30.0)
    p_prof.add_argument("--max-files-per-source", type=int, default=200)
    p_prof.add_argument("--idle-gap-sec", type=float, default=DEFAULT_IDLE_GAP_SEC)
    p_prof.add_argument("--now", dest="now_iso", default=None)
    _add_out_args(p_prof)

    p_plan = sub.add_parser("plan", help="Run 6-gate parallelism check, EV/LPT ranking, and pool assignment.")
    p_plan.add_argument("--tasks", required=True, help="Path to tasks JSON.")
    p_plan.add_argument("--census", default=None, help="Path to census JSON.")
    p_plan.add_argument("--profile", default=None, help="Path to profile JSON.")
    p_plan.add_argument("--capacity", default=None, help="Path to capacity JSON.")
    p_plan.add_argument("--auto-capacity", action="store_true")
    p_plan.add_argument("--running-tasks", default="", help="Comma-separated Wave-0 task IDs in flight.")
    p_plan.add_argument(
        "--mode",
        choices=("speed", "quota"),
        default=None,
        help="Optimization mode: 'speed' (min makespan) or 'quota' (expiring harvest).",
    )
    p_plan.add_argument(
        "--resource-profile",
        default=None,
        help="Unified resource profile name or 'auto'.",
    )
    p_plan.add_argument(
        "--resource",
        action="append",
        default=[],
        help="Override/register resource ID=HAVE/CAP[,floor=N,reset=S,kind=K,unit=U].",
    )
    p_plan.add_argument("--goal-contract", default=None, help="Optional sidecar goal_contract.v1 JSON.")
    p_plan.add_argument("--goal-strict", action="store_true", help="Exit 3 on critical/block goal findings.")
    p_plan.add_argument("--dry-run", action="store_true", help="Render blast-radius contract card.")
    p_plan.add_argument(
        "--endless-quota",
        action="store_true",
        help="Ignore quota exhaustion caps & peak penalties (keeps host/conflict/quality gates).",
    )
    p_plan.add_argument("--window-min", type=float, default=None)
    p_plan.add_argument("--reserve-buffer-ratio", type=float, default=DEFAULT_BUFFER_RATIO)
    p_plan.add_argument("--goal-min", type=float, default=DEFAULT_GOAL_MIN)
    p_plan.add_argument("--max-burst-tasks", type=int, default=None)
    _add_out_args(p_plan)

    p_fil = sub.add_parser(
        "suggest-fillers",
        help="Generate zero-risk high-compounding P2-FILLER tasks for spare windows.",
    )
    p_fil.add_argument("--repo", default=".", help="Target repository directory (read-only scan).")
    p_fil.add_argument("--window-min", type=float, default=25.0)
    p_fil.add_argument("--tier", choices=("flagship", "standard", "lean"), default="flagship")
    p_fil.add_argument("--reserve-buffer-ratio", type=float, default=DEFAULT_BUFFER_RATIO)
    p_fil.add_argument("--max-fillers", type=int, default=DEFAULT_MAX_FILLERS)
    p_fil.add_argument("--large-file-lines", type=int, default=DEFAULT_LARGE_FILE_LINES)
    p_fil.add_argument("--structure-only", action="store_true", help="Skip integer TODO/FIXME marker counting.")
    _add_out_args(p_fil)

    p_pace = sub.add_parser(
        "pace",
        help="Compare two census snapshots to detect burn-rate drift & cache keepalive.",
    )
    p_pace.add_argument("--prev-census", required=True, help="Previous checkpoint census JSON.")
    p_pace.add_argument("--curr-census", required=True, help="Current census JSON.")
    p_pace.add_argument("--elapsed-min", type=float, default=None, help="Override elapsed minutes between snapshots.")
    p_pace.add_argument("--cache-keepalive-min", type=float, default=DEFAULT_CACHE_KEEPALIVE_MIN)
    p_pace.add_argument("--allow-cache-cliff", action="store_true", help="Allow >=55m intervals without 50m clamp.")
    p_pace.add_argument("--delivery-ratio", type=float, default=None, help="Verified EV done / planned EV due.")
    p_pace.add_argument("--expected-interval-min", type=float, default=None, help="Expected poll interval.")
    _add_out_args(p_pace)

    p_rep = sub.add_parser("report", help="Compute sprint ROI report and optionally append calibrated duration ledger.")
    p_rep.add_argument("--outcomes", required=True, help="Path to outcomes JSONL.")
    p_rep.add_argument("--before-census", default=None, help="Pre-sprint census JSON.")
    p_rep.add_argument("--after-census", default=None, help="Post-sprint census JSON.")
    p_rep.add_argument("--plan", default=None, help="Optional plan JSON to backfill predictions by task id.")
    p_rep.add_argument("--expiring-horizon-min", type=float, default=DEFAULT_EXPIRING_HORIZON_MIN)
    p_rep.add_argument("--append-ledger", default=None, help="Append sanitized durations to JSONL ledger.")
    p_rep.add_argument("--artifacts-dir", default=None, help="Base dir for output_contract verification.")
    p_rep.add_argument("--card", action="store_true", help="Emit zero-leak shareable battle card.")
    p_rep.add_argument("--scope-violations", type=int, default=0, help="Count shown on --card.")
    p_rep.add_argument("--now", dest="now_iso", default=None)
    _add_out_args(p_rep)

    p_doc = sub.add_parser("doctor", help="Fast environment, CLI, permission, sleep, and 2D headroom check.")
    _add_out_args(p_doc)

    p_vs = sub.add_parser("verify-scope", help="0-token git diff audit against allowed write_scope.")
    p_vs.add_argument("--repo", default=".", help="Git repo directory.")
    p_vs.add_argument("--write-scope", action="append", default=[], help="Allowed path/prefix (repeatable).")
    p_vs.add_argument("--base-ref", default="HEAD", help="Git ref to diff against.")
    p_vs.add_argument("--max-diff-lines", type=int, default=None, help="Optional changed-line budget.")
    p_vs.add_argument("--forbidden", action="append", default=[], help="Extra forbidden prefix.")
    p_vs.add_argument("--strict", action="store_true", help="Exit 3 when verdict is not PASS.")
    _add_out_args(p_vs)

    p_exp = sub.add_parser("explain", help="Explain unified resource decisions for a task (zero-leak).")
    p_exp.add_argument("--tasks", required=True, help="Path to tasks JSON.")
    p_exp.add_argument("--task-id", required=True, help="Task ID to explain.")
    p_exp.add_argument("--profile", default=None, help="Profile name or 'auto'.")
    p_exp.add_argument("--mode", choices=("speed", "quota"), default=None)
    p_exp.add_argument("--resource", action="append", default=[], help="Resource spec ID=HAVE/CAP[,...].")
    _add_out_args(p_exp, default="json")

    p_gov = sub.add_parser("governor", help="CAS-fenced Swarm Governor control plane.")
    p_gov.add_argument("action", choices=("decide", "init", "apply", "status", "handoff"))
    p_gov.add_argument("--run-dir", default=None, help="Governor run directory.")
    p_gov.add_argument("--fence", default=None, help="Private fence from init/handoff --accept.")
    p_gov.add_argument("--lang", default="auto", help="Preferred language tag metadata.")
    p_gov.add_argument("--wait", type=int, default=0, help="Seconds to wait (0..3000) in status.")
    p_gov.add_argument("--accept", type=int, default=None, help="Accept handoff CAS epoch.")
    p_gov.add_argument("--takeover", default=None, help="Takeover reason when prior governor is dead.")
    p_gov.add_argument("--repo-cwd", default=None, help="Repo dir for baseline drift check.")

    return parser


def _dispatch_governor_cli(args: argparse.Namespace) -> int:
    try:
        if args.action == "decide":
            payload = _io.loads_json_strict(sys.stdin.read() or "{}")
            print(json.dumps(_gov.gov_decide(payload), ensure_ascii=False, indent=2))
            return 0
        if not args.run_dir:
            print("error: --run-dir required", file=sys.stderr)
            return _gov.EXIT_BAD_INPUT
        if args.action == "init":
            payload = _io.loads_json_strict(sys.stdin.read() or "{}")
            res = _gov.gov_init(args.run_dir, payload, lang=args.lang, repo_cwd=args.repo_cwd)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        if args.action == "apply":
            raw = _io.loads_json_strict(sys.stdin.read())
            events = raw if isinstance(raw, list) else [raw]
            res = _gov.gov_apply(args.run_dir, args.fence or "", events, repo_cwd=args.repo_cwd)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        if args.action == "status":
            rc, res = _gov.gov_status(
                args.run_dir, fence=args.fence, wait_sec=args.wait, repo_cwd=args.repo_cwd
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return rc
        if args.action == "handoff":
            res = _gov.gov_handoff(
                args.run_dir,
                fence=args.fence,
                accept_epoch=args.accept,
                takeover_reason=args.takeover,
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
    except _gov.GovError as exc:
        print(json.dumps({"error": exc.msg, "code": exc.code}), file=sys.stderr)
        return exc.code
    except ValueError as exc:
        print(json.dumps({"error": str(exc), "code": _gov.EXIT_BAD_INPUT}), file=sys.stderr)
        return _gov.EXIT_BAD_INPUT
    return _gov.EXIT_BAD_INPUT


def _load_gc_sidecar(path_str: Optional[str], inline: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not path_str:
        return inline
    gc = _io.read_json_strict(path_str)
    errs = _ga.validate_goal_contract(gc) if isinstance(gc, dict) else ["$: expected object"]
    if errs:
        raise ValueError("invalid goal_contract: " + "; ".join(errs))
    return gc


def _read_opt_json(path_str: Optional[str]) -> Optional[Dict[str, Any]]:
    if not path_str:
        return None
    data = _io.read_json_strict(path_str)
    if not isinstance(data, dict):
        raise ValueError(f"{path_str}: expected JSON object")
    return data


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "capacity":
        now_ts = parse_ts(args.now_iso) if args.now_iso else None
        data = probe_machine_capacity(
            disk_path=args.disk_path,
            disk_floor_gb=max(1.0, args.disk_floor_gb),
            wave0_ratio=max(0.1, min(0.8, args.wave0_ratio)),
            wave0_max=max(1, args.wave0_max),
            now_ts=now_ts,
        )
        _emit_output(data, render_capacity_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "quickstart":
        try:
            tasks, gc_inline, _ = load_tasks_with_contract(args.tasks)
            gc_use = _load_gc_sidecar(args.goal_contract, gc_inline)
            cap_data = _read_opt_json(args.capacity)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        data = run_quickstart(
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
        _emit_output(data, render_quickstart_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "census":
        now_ts = parse_ts(args.now_iso) if args.now_iso else None
        data = run_census(
            remote_cli=args.remote_cli,
            skip_remote=args.skip_remote,
            skip_local=args.skip_local,
            pools_json=args.pools_json,
            reserve_pct=max(0.0, min(95.0, args.reserve_pct)),
            reserve_hint_pct=max(0.0, min(95.0, args.reserve_hint_pct)),
            now_ts=now_ts,
        )
        _emit_output(data, render_census_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "profile":
        now_ts = parse_ts(args.now_iso) if args.now_iso else None
        data = run_profile(
            [s for s in args.sources.split(",")],
            custom_jsonl=args.custom_jsonl,
            recent_days=args.recent_days if args.recent_days > 0 else None,
            max_files_per_source=max(1, args.max_files_per_source),
            idle_gap_sec=max(60.0, args.idle_gap_sec),
            now_ts=now_ts,
        )
        _emit_output(data, render_profile_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "plan":
        try:
            tasks, gc_inline, _ = load_tasks_with_contract(args.tasks)
            gc_use = _load_gc_sidecar(args.goal_contract, gc_inline)
            extra_res = [_rk.parse_resource_spec(s) for s in args.resource]
            census_data = _read_opt_json(args.census)
            profile_data = _read_opt_json(args.profile)
            cap_data = _read_opt_json(args.capacity) if args.capacity else (
                probe_machine_capacity() if args.auto_capacity else None
            )
            running_ids = [s.strip() for s in args.running_tasks.split(",") if s.strip()]
            data = run_plan(
                tasks,
                census=census_data,
                profile=profile_data,
                capacity=cap_data,
                running_task_ids=running_ids,
                mode=args.mode,
                endless_quota=args.endless_quota,
                window_min=args.window_min,
                reserve_buffer_ratio=max(0.0, min(0.8, args.reserve_buffer_ratio)),
                goal_min=max(0.0, min(1.0, args.goal_min)),
                max_burst_tasks=args.max_burst_tasks,
                goal_contract=gc_use,
                profile_name=args.resource_profile,
                extra_resources=extra_res,
            )
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        md_out = _ops.render_dry_run_card(data) if args.dry_run else render_plan_md(data)
        _emit_output(data, md_out, args.fmt, args.out_json, args.out_md)
        if args.goal_strict and data.get("goal"):
            bad = [f for f in data["goal"]["findings"] if f["severity"] in ("critical", "block")]
            if bad:
                return 3
        return 0

    if args.cmd == "suggest-fillers":
        data = suggest_fillers(
            args.repo,
            window_min=max(1.0, args.window_min),
            tier=args.tier,
            reserve_buffer_ratio=max(0.0, min(0.8, args.reserve_buffer_ratio)),
            max_fillers=max(1, args.max_fillers),
            large_file_lines=max(50, args.large_file_lines),
            structure_only=args.structure_only,
        )
        _emit_output(data, render_fillers_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "pace":
        try:
            prev_data = _io.read_json_strict(args.prev_census)
            curr_data = _io.read_json_strict(args.curr_census)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        data = run_pace(
            prev_data,
            curr_data,
            elapsed_min=args.elapsed_min,
            cache_keepalive_min=max(5.0, args.cache_keepalive_min),
            allow_cache_cliff=args.allow_cache_cliff,
            delivery_ratio=args.delivery_ratio,
            expected_interval_min=args.expected_interval_min,
        )
        _emit_output(data, render_pace_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "report":
        try:
            outcomes = _load_jsonl_dicts(args.outcomes)
            before_data = _read_opt_json(args.before_census)
            after_data = _read_opt_json(args.after_census)
            plan_data = _read_opt_json(args.plan)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        now_ts = parse_ts(args.now_iso) if args.now_iso else None
        data = run_report(
            outcomes,
            before_census=before_data,
            after_census=after_data,
            plan=plan_data,
            expiring_horizon_min=max(1.0, args.expiring_horizon_min),
            append_ledger_path=args.append_ledger,
            now_ts=now_ts,
            artifacts_dir=args.artifacts_dir,
        )
        if args.card:
            md_out = _ops.render_report_card(data, plan_data, scope_violations=args.scope_violations)
        else:
            md_out = render_report_md(data)
        _emit_output(data, md_out, args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "doctor":
        data = _p2d.run_doctor()
        _emit_output(data, _p2d.render_doctor_md(data), args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "verify-scope":
        data = _ops.run_verify_scope(
            args.repo,
            args.write_scope,
            base_ref=args.base_ref,
            max_diff_lines=args.max_diff_lines,
            forbidden_prefixes=args.forbidden,
        )
        _emit_output(data, _ops.render_verify_scope_md(data), args.fmt, args.out_json, args.out_md)
        return 3 if (args.strict and data["verdict"] != "PASS") else 0

    if args.cmd == "explain":
        try:
            tasks, _, _ = load_tasks_with_contract(args.tasks)
            resources = [_rk.parse_resource_spec(s) for s in args.resource]
            uni = _rk.evaluate_unified_plan(tasks, resources, explicit_profile=args.profile, mode=args.mode)
        except (OSError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        exp = _rk.explain_task(uni, args.task_id)
        if exp is None:
            print(f"error: unknown task id '{args.task_id}'", file=sys.stderr)
            return 2
        md_exp = f"# Explain `{args.task_id}`\n\n- Band: `{exp['band']}` | Class: `{exp['goal_class']}`\n"
        _emit_output(exp, md_exp, args.fmt, args.out_json, args.out_md)
        return 0

    if args.cmd == "governor":
        return _dispatch_governor_cli(args)

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
