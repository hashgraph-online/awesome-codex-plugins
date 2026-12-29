"""Orthogonal 2D load probes (compute_tier x disk_tier), CLI discovery, and doctor."""

from __future__ import annotations

import datetime as dt
import math
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .io_safety import xdg_cache_dir, xdg_data_dir

COMPUTE_TIERS: Dict[str, Tuple[float, float]] = {
    "C0": (0.10, 0.20),
    "C1": (0.50, 0.70),
    "C2": (2.00, 3.00),
    "C3": (4.00, 6.00),
}

DISK_TIERS: Dict[str, Tuple[float, int, float, float]] = {
    # (peak_gb, inodes, rw_mbps, write_amplification)
    "D0": (0.00, 0, 0.0, 1.0),
    "D1": (0.20, 1000, 3.0, 1.1),
    "D2": (2.50, 40000, 30.0, 1.75),
    "D3": (10.0, 200000, 120.0, 2.75),
}

LEGACY_TO_2D: Dict[str, Tuple[str, str]] = {
    "remote_offload": ("C0", "D0"),
    "llm_io": ("C1", "D1"),
    "code_edit": ("C2", "D2"),
    "browser_ui": ("C3", "D1"),
    "heavy_build": ("C3", "D3"),
}

LEVEL_RANK = {"healthy": 0, "moderate": 1, "high": 2, "critical": 3}
APFS_SYNTHETIC_INODE_FLOOR = 1_000_000_000
HARD_DISK_STOP_GB = 2.0


def map_task_2d_tier(workload_class: str, *, scan_read_mbps: float = 0.0) -> Tuple[str, str]:
    """Map task workload to (compute_tier, disk_tier); large scans cannot masquerade as D0."""
    ct, dt_ = LEGACY_TO_2D.get(workload_class, ("C1", "D1"))
    if dt_ == "D0" and scan_read_mbps >= 20.0:
        dt_ = "D2"
    elif dt_ == "D0" and scan_read_mbps >= 2.0:
        dt_ = "D1"
    return (ct, dt_)


def compute_volume_floor_gb(total_gb: float, role: str = "workspace") -> float:
    if role == "tmp":
        return round(max(1.0, min(20.0, 0.10 * total_gb)), 2)
    return round(max(18.0, min(50.0, 0.03 * total_gb)), 2)


def _eval_compute_level(
    *,
    cores: int,
    load_1m: float,
    load_5m: float,
    blocked_ewma: float,
    total_ram_gb: float,
    avail_ram_gb: float,
    swap_used_gb: float,
    swap_out_mbps: float,
    hog_confirmed: bool,
) -> Tuple[str, List[str], float]:
    eff_load = 0.6 * max(0.0, load_1m) + 0.4 * max(0.0, load_5m)
    cpu_ratio = max(0.0, eff_load - max(0.0, blocked_ewma)) / max(1, cores)
    ram_pct = (avail_ram_gb / max(0.1, total_ram_gb)) * 100.0
    swap_pct = (swap_used_gb / max(0.1, total_ram_gb)) * 100.0

    reasons: List[str] = []
    level = "healthy"

    def _bump(target: str, why: str) -> None:
        nonlocal level
        reasons.append(why)
        if LEVEL_RANK[target] > LEVEL_RANK[level]:
            level = target

    if cpu_ratio >= 1.50:
        _bump("critical", f"cpu_ratio:{cpu_ratio:.2f}>=1.50")
    elif cpu_ratio >= 1.00:
        _bump("high", f"cpu_ratio:{cpu_ratio:.2f}>=1.00")
    elif cpu_ratio >= 0.70:
        _bump("moderate", f"cpu_ratio:{cpu_ratio:.2f}>=0.70")

    if ram_pct < 8.0 or avail_ram_gb < 2.0:
        _bump("critical", f"ram_avail:{ram_pct:.1f}%")
    elif ram_pct < 15.0:
        _bump("high", f"ram_avail:{ram_pct:.1f}%")
    elif ram_pct < 25.0:
        _bump("moderate", f"ram_avail:{ram_pct:.1f}%")

    if swap_out_mbps >= 30.0:
        _bump("critical", f"swap_out:{swap_out_mbps:.1f}MiB/s")
    elif swap_out_mbps >= 10.0:
        _bump("high", f"swap_out:{swap_out_mbps:.1f}MiB/s")
    elif swap_out_mbps >= 2.0 or swap_pct >= 25.0:
        _bump("moderate", f"swap_pressure:{swap_pct:.1f}%")

    if hog_confirmed and LEVEL_RANK[level] < LEVEL_RANK["high"]:
        nxt = "moderate" if level == "healthy" else "high"
        _bump(nxt, "cpu_hog_2sample_confirmed")

    return (level, reasons, round(cpu_ratio, 3))


def _eval_inode_status(
    f_files: Optional[int], f_ffree: Optional[int]
) -> Tuple[str, Optional[float], str]:
    """Detect APFS synthetic inode counts so we never false-alarm inode exhaustion."""
    if f_files is None or f_ffree is None or f_files <= 0:
        return ("not_applicable", None, "healthy")
    if f_files >= APFS_SYNTHETIC_INODE_FLOOR:
        return ("synthetic_skip", None, "healthy")
    pct = round(max(0.0, min(100.0, (f_ffree / f_files) * 100.0)), 2)
    if pct < 5.0:
        lvl = "critical"
    elif pct < 10.0:
        lvl = "high"
    elif pct < 20.0:
        lvl = "moderate"
    else:
        lvl = "healthy"
    return ("real", pct, lvl)


def _eval_space_level(free_gb: float, floor_gb: float) -> str:
    if free_gb < floor_gb:
        return "critical"
    if free_gb < floor_gb * 1.5:
        return "high"
    if free_gb < floor_gb * 2.0:
        return "moderate"
    return "healthy"


def _eval_io_level(io_stress: Optional[float]) -> str:
    if io_stress is None:
        return "unknown"
    if io_stress >= 0.90:
        return "critical"
    if io_stress >= 0.75:
        return "high"
    if io_stress >= 0.50:
        return "moderate"
    return "healthy"


def _dedupe_space_groups(volumes: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Collapse volumes sharing identical APFS/btrfs container free+total space."""
    groups: List[Dict[str, Any]] = []
    for vol in volumes:
        tot = float(vol.get("total_gb", 0.0) or 0.0)
        free = float(vol.get("free_gb", 0.0) or 0.0)
        dev = vol.get("st_dev")
        matched = None
        for g in groups:
            if dev is not None and g.get("st_dev") == dev:
                matched = g
                break
            g_tot = g["total_gb"]
            g_free = g["free_gb"]
            if g_tot > 0 and tot > 0 and abs(g_tot - tot) / g_tot < 0.005:
                if abs(g_free - free) / max(1.0, g_free) < 0.01:
                    matched = g
                    break
        if matched is None:
            gid = f"sg-{len(groups) + 1}"
            vol["space_group"] = gid
            groups.append({"id": gid, "st_dev": dev, "total_gb": tot, "free_gb": free, "roles": list(vol["roles"])})
        else:
            vol["space_group"] = matched["id"]
            for r in vol["roles"]:
                if r not in matched["roles"]:
                    matched["roles"].append(r)
    return list(volumes)


def evaluate_2d_capacity(
    *,
    cpu_cores: int,
    load_1m: float,
    load_5m: float,
    total_ram_gb: float,
    avail_ram_gb: float,
    swap_used_gb: float = 0.0,
    blocked_ewma: float = 0.0,
    swap_out_mbps: float = 0.0,
    hog_count: int = 0,
    prev_hog_samples: int = 0,
    volumes: Optional[Sequence[Dict[str, Any]]] = None,
    io_stress: Optional[float] = None,
    io_mode: str = "degraded_ledger_only",
) -> Dict[str, Any]:
    """Compute orthogonal (compute_level, disk_level) with independent throttling."""
    hog_samples = (prev_hog_samples + 1) if hog_count > 0 else 0
    hog_confirmed = hog_samples >= 2

    c_level, c_reasons, cpu_ratio = _eval_compute_level(
        cores=cpu_cores,
        load_1m=load_1m,
        load_5m=load_5m,
        blocked_ewma=blocked_ewma,
        total_ram_gb=total_ram_gb,
        avail_ram_gb=avail_ram_gb,
        swap_used_gb=swap_used_gb,
        swap_out_mbps=swap_out_mbps,
        hog_confirmed=hog_confirmed,
    )

    vol_list: List[Dict[str, Any]] = []
    for raw in (volumes or []):
        role = str(raw.get("role") or "workspace")
        free_gb = float(raw.get("free_gb", 0.0))
        total_gb = float(raw.get("total_gb", max(free_gb, 1.0)))
        floor_gb = float(raw.get("floor_gb") or compute_volume_floor_gb(total_gb, role))
        inode_mode, inode_pct, inode_lvl = _eval_inode_status(raw.get("f_files"), raw.get("f_ffree"))
        space_lvl = _eval_space_level(free_gb, floor_gb)
        v_io = raw.get("io_stress", io_stress)
        io_lvl = _eval_io_level(v_io)
        ram_backed = bool(raw.get("ram_backed", False))
        overall_v = max(
            (space_lvl, inode_lvl, "healthy" if io_lvl == "unknown" else io_lvl),
            key=lambda x: LEVEL_RANK[x],
        )
        vol_list.append(
            {
                "roles": [role],
                "st_dev": raw.get("st_dev"),
                "io_group": str(raw.get("io_group") or f"io-{len(vol_list) + 1}"),
                "total_gb": round(total_gb, 2),
                "free_gb": round(free_gb, 2),
                "floor_gb": round(floor_gb, 2),
                "inode_mode": inode_mode,
                "inode_free_pct": inode_pct,
                "space_level": space_lvl,
                "inode_level": inode_lvl,
                "io_level": io_lvl,
                "level": overall_v,
                "ram_backed": ram_backed,
                "double_count_ram": ram_backed,
            }
        )

    vol_list = _dedupe_space_groups(vol_list)
    if vol_list:
        d_level = max((v["level"] for v in vol_list), key=lambda x: LEVEL_RANK[x])
        ws_free = min((v["free_gb"] for v in vol_list), default=0.0)
        io_unknown = any(v["io_level"] == "unknown" for v in vol_list)
    else:
        d_level = "healthy"
        ws_free = 100.0
        io_unknown = True

    d_reasons: List[str] = []
    for v in vol_list:
        if v["space_level"] != "healthy":
            d_reasons.append(f"{v['space_group']}:space={v['space_level']}")
        if v["inode_level"] != "healthy":
            d_reasons.append(f"{v['space_group']}:inode={v['inode_level']}")
        if v["io_level"] not in ("healthy", "unknown"):
            d_reasons.append(f"{v['space_group']}:io={v['io_level']}")
        if v["ram_backed"]:
            d_reasons.append(f"{v['space_group']}:tmpfs_double_accounted")

    allowed_2d = _orthogonal_limits(c_level, d_level, ws_free, io_unknown)
    compat_pressure = max((c_level, d_level), key=lambda x: LEVEL_RANK[x])

    return {
        "compute": {
            "level": c_level,
            "cpu_ratio": cpu_ratio,
            "blocked_ewma": round(blocked_ewma, 2),
            "swap_out_mbps": round(swap_out_mbps, 2),
            "hog_samples": hog_samples,
            "hog_confirmed": hog_confirmed,
            "reasons": c_reasons,
        },
        "disk": {
            "level": d_level,
            "io_mode": io_mode,
            "volumes": vol_list,
            "reasons": d_reasons,
        },
        "allowed_tiers": allowed_2d,
        "compat_pressure_level": compat_pressure,
    }


def _orthogonal_limits(
    compute_level: str, disk_level: str, min_free_gb: float, io_unknown: bool
) -> Dict[str, int]:
    """Orthogonal throttling matrix: D_CRITICAL keeps C0/D0 (and D1 if >2GB) running."""
    c_allow = {
        "healthy": {"C0": 30, "C1": 12, "C2": 6, "C3": 3},
        "moderate": {"C0": 30, "C1": 8, "C2": 4, "C3": 2},
        "high": {"C0": 30, "C1": 4, "C2": 1, "C3": 0},
        "critical": {"C0": 16, "C1": 0, "C2": 0, "C3": 0},
    }[compute_level]
    d_allow = {
        "healthy": {"D0": 30, "D1": 16, "D2": 6, "D3": 3},
        "moderate": {"D0": 30, "D1": 12, "D2": 4, "D3": 1},
        "high": {"D0": 30, "D1": 8, "D2": 1, "D3": 0},
        "critical": {"D0": 30, "D1": 4 if min_free_gb > HARD_DISK_STOP_GB else 0, "D2": 0, "D3": 0},
    }[disk_level]
    if io_unknown and d_allow["D3"] > 1:
        d_allow["D3"] = 1
    return {**c_allow, **d_allow}


def can_admit_2d(cap_2d: Dict[str, Any], compute_tier: str, disk_tier: str) -> Tuple[bool, str]:
    limits = cap_2d.get("allowed_tiers") or {}
    if int(limits.get(compute_tier, 0)) <= 0:
        return (False, f"compute_throttled:{compute_tier}")
    if int(limits.get(disk_tier, 0)) <= 0:
        return (False, f"disk_throttled:{disk_tier}")
    return (True, "ok")


def probe_linux_procs_blocked() -> float:
    if not os.path.isfile("/proc/stat"):
        return 0.0
    try:
        for ln in pathlib.Path("/proc/stat").read_text(encoding="utf-8", errors="replace").splitlines():
            if ln.startswith("procs_blocked "):
                return float(ln.split()[1])
    except (OSError, ValueError, IndexError):
        return 0.0
    return 0.0


def probe_linux_io_stress() -> Tuple[Optional[float], str]:
    psi_path = "/proc/pressure/io"
    if os.path.isfile(psi_path):
        try:
            text = pathlib.Path(psi_path).read_text(encoding="utf-8", errors="replace")
            for ln in text.splitlines():
                if ln.startswith("some "):
                    for tok in ln.split():
                        if tok.startswith("avg10="):
                            return (min(1.0, float(tok.split("=", 1)[1]) / 100.0), "linux_psi")
        except (OSError, ValueError):
            pass
    return (None, "degraded_ledger_only")


def probe_volumes(paths: Optional[Sequence[Tuple[str, str]]] = None) -> List[Dict[str, Any]]:
    targets = list(paths) if paths else [("workspace", os.getcwd()), ("tmp", tempfile.gettempdir())]
    out: List[Dict[str, Any]] = []
    for role, raw_p in targets:
        p = os.path.realpath(os.path.expanduser(raw_p))
        while p and not os.path.exists(p):
            parent = os.path.dirname(p)
            if parent == p:
                break
            p = parent
        if not p:
            continue
        try:
            du = shutil.disk_usage(p)
            st = os.stat(p)
            f_files: Optional[int] = None
            f_ffree: Optional[int] = None
            if hasattr(os, "statvfs"):
                sv = os.statvfs(p)
                f_files = int(sv.f_files)
                f_ffree = int(sv.f_ffree)
            tot_gb = du.total / (1024.0 ** 3)
            free_gb = du.free / (1024.0 ** 3)
            ram_backed = p.startswith("/dev/shm")
            if not ram_backed and platform.system().lower() == "linux" and os.path.isfile("/proc/mounts"):
                try:
                    for mln in pathlib.Path("/proc/mounts").read_text(encoding="utf-8", errors="replace").splitlines():
                        parts = mln.split()
                        if len(parts) >= 3 and parts[1] == p and parts[2] == "tmpfs":
                            ram_backed = True
                            break
                except OSError:
                    pass
            out.append(
                {
                    "role": role,
                    "st_dev": int(st.st_dev),
                    "total_gb": tot_gb,
                    "free_gb": free_gb,
                    "f_files": f_files,
                    "f_ffree": f_ffree,
                    "ram_backed": ram_backed,
                }
            )
        except OSError:
            continue
    return out


def discover_local_clis() -> List[Dict[str, Any]]:
    """4-state discovery (installed, auth_present, quota_trust, execution_authorized); zero secret reads."""
    specs = (
        ("claude", ("ANTHROPIC_API_KEY",), ("~/.claude",), "flagship"),
        ("codex", ("OPENAI_API_KEY",), ("~/.codex",), "flagship"),
        ("gemini", ("GEMINI_API_KEY", "GOOGLE_API_KEY"), ("~/.gemini",), "standard"),
    )
    results: List[Dict[str, Any]] = []
    for bin_name, env_vars, dir_hints, tier in specs:
        found = shutil.which(bin_name)
        installed = bool(found)
        env_key_present = any(bool(os.environ.get(ev)) for ev in env_vars)
        local_dir_present = any(os.path.isdir(os.path.expanduser(d)) for d in dir_hints)
        auth_present = env_key_present or local_dir_present
        if env_key_present:
            billing = "unknown_api_env_present"
        elif local_dir_present:
            billing = "subscription_or_local"
        else:
            billing = "unknown"
        if not installed:
            trust = "none"
        elif bin_name in ("codex", "claude") and local_dir_present:
            trust = "medium"
        else:
            trust = "low"
        results.append(
            {
                "cli": bin_name,
                "installed": installed,
                "auth_present": auth_present,
                "billing": billing,
                "quota_trust": trust,
                "execution_authorized": False,
                "model_tier": tier,
                "note": "API env var detected; paid use requires explicit authorization."
                if env_key_present
                else ("Ready for local discovery." if installed else "Not installed."),
            }
        )
    return results


def _probe_sleep_inhibitor() -> Dict[str, Any]:
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        ok = bool(shutil.which("caffeinate"))
        return {"tool": "caffeinate", "available": ok, "hint": "caffeinate -dimsu <cmd>" if ok else "unavailable"}
    if sys_name == "linux":
        ok = bool(shutil.which("systemd-inhibit"))
        return {
            "tool": "systemd-inhibit",
            "available": ok,
            "hint": "systemd-inhibit --what=idle:sleep <cmd>" if ok else "unavailable",
        }
    return {"tool": "none", "available": False, "hint": "Keep host awake during AFK runs."}


def _dir_writable(path: pathlib.Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        return os.access(str(path), os.W_OK)
    except OSError:
        return False


def safe_getloadavg() -> Tuple[float, float, float]:
    """Cross-platform loadavg wrapper; returns (0.0, 0.0, 0.0) when unavailable (e.g. Windows)."""
    fn = getattr(os, "getloadavg", None)
    if fn is None:
        return (0.0, 0.0, 0.0)
    try:
        vals = fn()
        return (float(vals[0]), float(vals[1]), float(vals[2]))
    except OSError:
        return (0.0, 0.0, 0.0)


def probe_windows_ram_gb() -> Tuple[float, float]:
    """Return (total_ram_gb, avail_ram_gb) via Win32 GlobalMemoryStatusEx, or safe fallback."""
    try:
        import ctypes

        class _MemStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_uint32),
                ("dwMemoryLoad", ctypes.c_uint32),
                ("ullTotalPhys", ctypes.c_uint64),
                ("ullAvailPhys", ctypes.c_uint64),
                ("ullTotalPageFile", ctypes.c_uint64),
                ("ullAvailPageFile", ctypes.c_uint64),
                ("ullTotalVirtual", ctypes.c_uint64),
                ("ullAvailVirtual", ctypes.c_uint64),
                ("ullAvailExtendedVirtual", ctypes.c_uint64),
            ]

        ms = _MemStatus()
        ms.dwLength = ctypes.sizeof(_MemStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):  # type: ignore[attr-defined]
            gib = 1024.0 ** 3
            return (round(ms.ullTotalPhys / gib, 2), round(ms.ullAvailPhys / gib, 2))
    except (OSError, AttributeError, ValueError):
        pass
    return (16.0, 8.0)


def run_doctor(capacity_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """<300ms one-shot environment, CLI, permission, sleep-inhibitor, and 2D headroom check."""
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    py_ok = sys.version_info >= (3, 9)
    git_ok = bool(shutil.which("git"))
    git_ver = ""
    if git_ok:
        try:
            r = subprocess.run(["git", "--version"], capture_output=True, text=True, timeout=0.5, check=False)
            git_ver = r.stdout.strip() if r.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            git_ver = ""

    clis = discover_local_clis()
    sleep_info = _probe_sleep_inhibitor()
    cache_ok = _dir_writable(xdg_cache_dir())
    data_ok = _dir_writable(xdg_data_dir())

    if capacity_data is None:
        vols = probe_volumes()
        io_val, io_mode = probe_linux_io_stress()
        l1, l5, _ = safe_getloadavg()
        tot_ram, avail_ram = probe_windows_ram_gb() if platform.system().lower() == "windows" else (16.0, 8.0)
        cap_2d = evaluate_2d_capacity(
            cpu_cores=os.cpu_count() or 4,
            load_1m=l1,
            load_5m=l5,
            total_ram_gb=tot_ram,
            avail_ram_gb=avail_ram,
            blocked_ewma=probe_linux_procs_blocked(),
            volumes=vols,
            io_stress=io_val,
            io_mode=io_mode,
        )
    else:
        cap_2d = capacity_data.get("capacity_2d") or {}

    c_lvl = (cap_2d.get("compute") or {}).get("level", "unknown")
    d_lvl = (cap_2d.get("disk") or {}).get("level", "unknown")
    any_cli = any(c["installed"] for c in clis)
    healthy_host = c_lvl != "critical" and d_lvl != "critical"
    status = "ok" if (py_ok and git_ok and cache_ok and data_ok and healthy_host) else "warn"
    return {
        "schema_version": "swarm-it.doctor.v1",
        "generated_at": now,
        "status": status,
        "python": {"version": platform.python_version(), "supported": py_ok},
        "git": {"installed": git_ok, "version": git_ver},
        "clis": clis,
        "any_cli_installed": any_cli,
        "sleep_inhibitor": sleep_info,
        "xdg": {"cache_writable": cache_ok, "data_writable": data_ok},
        "host_2d": {"compute_level": c_lvl, "disk_level": d_lvl},
        "privacy_note": "Boolean presence checks only; zero credential values or home paths emitted.",
    }


def render_doctor_md(doc: Dict[str, Any]) -> str:
    lines = [
        "# Swarm-It Doctor",
        "",
        f"- Status: **`{doc['status'].upper()}`** | Python `{doc['python']['version']}` "
        f"(>=3.9: `{doc['python']['supported']}`) | Git: `{doc['git']['installed']}`",
        f"- Host 2D: compute=`{doc['host_2d']['compute_level']}`, disk=`{doc['host_2d']['disk_level']}` | "
        f"XDG writable: cache=`{doc['xdg']['cache_writable']}`, data=`{doc['xdg']['data_writable']}`",
        f"- Sleep inhibitor: `{doc['sleep_inhibitor']['tool']}` (`{doc['sleep_inhibitor']['available']}`) — "
        f"{doc['sleep_inhibitor']['hint']}",
        "",
        "| CLI | Installed | Auth Present | Billing | Quota Trust |",
        "| :--- | :---: | :---: | :--- | :---: |",
    ]
    for c in doc["clis"]:
        lines.append(
            f"| `{c['cli']}` | `{c['installed']}` | `{c['auth_present']}` | `{c['billing']}` | `{c['quota_trust']}` |"
        )
    return "\n".join(lines) + "\n"
