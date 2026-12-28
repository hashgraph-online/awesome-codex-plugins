#!/usr/bin/env python3
"""Record the computational environment (OS, CPU, RAM, GPU/CUDA, Python, packages, tools, git, lockfiles).

Writes a JSON record and a Markdown summary you can paste into a README or methods section.
Never records environment variables except a short allowlist, and never records the hostname
unless asked, so the output is safe to publish.

Usage:
    python capture_env.py --project . --json env/environment.json --md env/environment.md
    python capture_env.py --project . --probe-torch --expect-gpu      # fail (exit 1) if no NVIDIA GPU seen
    python capture_env.py --no-packages --json -                       # JSON to stdout, skip package list

Example (abridged):
    {"schema": "capture_env/1", "os": {"system": "Linux", ...}, "gpu": {"available": true,
     "gpus": [{"name": "NVIDIA A100-SXM4-80GB", "memory_total": "81920 MiB"}], "driver_version": "...",
     "cuda_version": "..."}, "python": {"version": "3.13.1", "packages": ["numpy==2.3.0", ...]}}

Exit codes: 0 = written; 1 = --expect-gpu given but no GPU detected; 2 = bad arguments or unwritable path.
"""

from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCHEMA = "capture_env/1"
ENV_ALLOWLIST = ("CONDA_DEFAULT_ENV", "VIRTUAL_ENV", "CUDA_VISIBLE_DEVICES", "SLURM_JOB_ID", "SLURM_CLUSTER_NAME",
                 "OMP_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONHASHSEED", "R_HOME")
LOCKFILES = ("uv.lock", "pylock.toml", "poetry.lock", "requirements.txt", "pyproject.toml", "environment.yml",
             "environment.yaml", "conda-lock.yml", "renv.lock", "DESCRIPTION", "Dockerfile", "Containerfile",
             "apptainer.def", "Singularity.def", "flake.nix", "flake.lock", "default.nix", "shell.nix",
             "Project.toml", "Manifest.toml", "install.R", "runtime.txt", "apt.txt", "CITATION.cff")
TOOLS = {"git": ["git", "--version"], "uv": ["uv", "--version"], "conda": ["conda", "--version"],
         "mamba": ["mamba", "--version"], "docker": ["docker", "--version"], "Rscript": ["Rscript", "--version"],
         "nvcc": ["nvcc", "--version"], "apptainer": ["apptainer", "--version"],
         "singularity": ["singularity", "--version"], "nix": ["nix", "--version"], "julia": ["julia", "--version"]}


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def _cmd(argv: list[str], cwd: str | None = None, timeout: float = 15) -> str | None:
    exe = shutil.which(argv[0])
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *argv[1:]], capture_output=True, text=True, timeout=timeout, cwd=cwd,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    out = (r.stdout or "") + (r.stderr or "")
    return out.strip() if r.returncode == 0 or out.strip() else None


def os_info() -> dict:
    info = {"system": platform.system(), "release": platform.release(), "version": platform.version(),
            "machine": platform.machine(), "platform": platform.platform()}
    osr = Path("/etc/os-release")
    if osr.is_file():
        m = re.search(r'^PRETTY_NAME="?([^"\n]+)', osr.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            info["distribution"] = m.group(1)
    if platform.system() == "Darwin":
        info["macos_version"] = platform.mac_ver()[0]
    return info


def cpu_info() -> dict:
    info: dict = {"logical_cores": os.cpu_count(), "processor": platform.processor() or None}
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        m = re.search(r"^model name\s*:\s*(.+)$", cpuinfo.read_text(encoding="utf-8", errors="replace"), re.M)
        if m:
            info["model"] = m.group(1).strip()
    elif platform.system() == "Darwin":
        info["model"] = _cmd(["sysctl", "-n", "machdep.cpu.brand_string"])
    return info


def memory_bytes() -> int | None:
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        m = re.search(r"^MemTotal:\s+(\d+) kB", meminfo.read_text(encoding="utf-8", errors="replace"), re.M)
        return int(m.group(1)) * 1024 if m else None
    if platform.system() == "Darwin":
        out = _cmd(["sysctl", "-n", "hw.memsize"])
        return int(out) if out and out.isdigit() else None
    if os.name == "nt":
        class MemStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        st = MemStatus()
        st.dwLength = ctypes.sizeof(MemStatus)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):  # type: ignore[attr-defined]
            return int(st.ullTotalPhys)
    return None


def parse_nvidia_smi_q(text: str) -> dict:
    """Parse `nvidia-smi -q` text. Newer drivers rename Driver/CUDA Version to KMD / CUDA UMD Version."""
    def first(*labels: str) -> str | None:
        for label in labels:
            m = re.search(rf"^\s*{re.escape(label)}\s*:\s*(.+?)\s*$", text, re.M)
            if m:
                return m.group(1)
        return None

    gpus = []
    for block in re.split(r"^GPU [0-9A-Fa-f:.]+\s*$", text, flags=re.M)[1:]:
        name = re.search(r"^\s*Product Name\s*:\s*(.+?)\s*$", block, re.M)
        mem = re.search(r"FB Memory Usage\s*\n\s*Total\s*:\s*(.+?)\s*$", block, re.M)
        gpus.append({"name": name.group(1) if name else None, "memory_total": mem.group(1) if mem else None})
    return {"driver_version": first("KMD Version", "Driver Version"),
            "cuda_version": first("CUDA UMD Version", "CUDA Version"), "gpus": gpus}


def gpu_info(probe_torch: bool) -> dict:
    info: dict = {"available": False, "source": None, "gpus": [], "driver_version": None, "cuda_version": None}
    smi = _cmd(["nvidia-smi", "-q"], timeout=30)
    if smi:
        parsed = parse_nvidia_smi_q(smi)
        info.update(parsed, source="nvidia-smi -q", available=bool(parsed["gpus"]))
    nvcc = _cmd(["nvcc", "--version"])
    if nvcc:
        m = re.search(r"release (\d+\.\d+)", nvcc)
        info["nvcc_release"] = m.group(1) if m else None
    if probe_torch:
        try:
            import torch  # type: ignore[import-not-found]
        except ImportError:
            info["torch"] = None
        else:
            info["torch"] = {"version": torch.__version__, "built_cuda": getattr(torch.version, "cuda", None),
                             "cuda_available": bool(torch.cuda.is_available()),
                             "device_count": int(torch.cuda.device_count()) if torch.cuda.is_available() else 0}
            if not info["available"] and info["torch"]["cuda_available"]:
                info["available"], info["source"] = True, "torch"
    return info


def python_info(with_packages: bool) -> dict:
    info: dict = {"version": platform.python_version(), "implementation": platform.python_implementation(),
                  "executable": sys.executable, "prefix": sys.prefix,
                  "in_virtualenv": sys.prefix != getattr(sys, "base_prefix", sys.prefix)}
    if with_packages:
        from importlib import metadata
        pkgs = {}
        for d in metadata.distributions():
            name = d.metadata.get("Name")
            if name:
                pkgs[name.lower()] = f"{name}=={d.version}"
        info["packages"] = [pkgs[k] for k in sorted(pkgs)]
    return info


def git_info(project: Path) -> dict | None:
    head = _cmd(["git", "rev-parse", "HEAD"], cwd=str(project))
    if not head or not re.fullmatch(r"[0-9a-f]{40,64}", head.splitlines()[0]):
        return None
    status = _cmd(["git", "status", "--porcelain"], cwd=str(project)) or ""
    branch = (_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(project)) or "").splitlines()
    return {"commit": head.splitlines()[0], "dirty": bool(status.strip()), "branch": branch[0] if branch else None}


def tool_versions() -> dict:
    out = {}
    for name, argv in TOOLS.items():
        text = _cmd(argv)
        out[name] = text.splitlines()[0][:200] if text else None
        if name == "nvcc" and text:
            m = re.search(r"release [^\n]+", text)
            out[name] = m.group(0) if m else out[name]
    return out


def capture(project: Path, with_packages: bool, probe_torch: bool, include_hostname: bool) -> dict:
    mem = memory_bytes()
    rec = {"schema": SCHEMA, "captured_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "os": os_info(), "cpu": cpu_info(),
           "memory": {"total_bytes": mem, "total_gib": round(mem / 2**30, 1) if mem else None},
           "gpu": gpu_info(probe_torch), "python": python_info(with_packages), "tools": tool_versions(),
           "git": git_info(project),
           "lockfiles": sorted(n for n in LOCKFILES if (project / n).is_file()),
           "env": {k: os.environ[k] for k in ENV_ALLOWLIST if k in os.environ}}
    if include_hostname:
        rec["hostname"] = platform.node()
    return rec


def to_markdown(rec: dict) -> str:
    g, c, o = rec["gpu"], rec["cpu"], rec["os"]
    gpus = ", ".join(f"{x['name']} ({x['memory_total']})" for x in g["gpus"]) or "none detected"
    lines = ["# Computational environment", "",
             f"Captured {rec['captured_utc']} with capture_env.py (schema {rec['schema']}).", "",
             "| Item | Value |", "|---|---|",
             f"| OS | {o.get('distribution') or o['platform']} ({o['machine']}) |",
             f"| CPU | {c.get('model') or c.get('processor') or 'unknown'}, {c['logical_cores']} logical cores |",
             f"| RAM | {rec['memory']['total_gib']} GiB |",
             f"| GPU | {gpus} |",
             f"| NVIDIA driver / CUDA (driver) | {g.get('driver_version')} / {g.get('cuda_version')} |",
             f"| Python | {rec['python']['version']} ({rec['python']['implementation']}) |"]
    for name, ver in rec["tools"].items():
        if ver:
            lines.append(f"| {name} | {ver} |")
    if rec["git"]:
        dirty = " (uncommitted changes!)" if rec["git"]["dirty"] else ""
        lines.append(f"| git commit | {rec['git']['commit']}{dirty} |")
    lines += ["", "Lockfiles present: " + (", ".join(rec["lockfiles"]) or "none"), ""]
    if "packages" in rec["python"]:
        lines.append(f"Python packages: {len(rec['python']['packages'])} (full list in the JSON record).")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", default=".", help="project folder (git and lockfile detection)")
    ap.add_argument("--json", default="environment.json", help="JSON output path, or - for stdout")
    ap.add_argument("--md", help="Markdown summary output path")
    ap.add_argument("--no-packages", action="store_true", help="skip the installed Python package list")
    ap.add_argument("--probe-torch", action="store_true", help="import torch (if installed) to record its CUDA build")
    ap.add_argument("--include-hostname", action="store_true", help="record the hostname (off by default)")
    ap.add_argument("--expect-gpu", action="store_true", help="exit 1 if no GPU is detected")
    args = ap.parse_args(argv)
    project = Path(args.project)
    if not project.is_dir():
        print(f"project folder not found: {project}", file=sys.stderr)
        return 2
    rec = capture(project.resolve(), not args.no_packages, args.probe_torch, args.include_hostname)
    text = json.dumps(rec, indent=2)
    try:
        if args.json == "-":
            print(text)
        else:
            Path(args.json).parent.mkdir(parents=True, exist_ok=True)
            Path(args.json).write_text(text + "\n", encoding="utf-8")
            print(f"wrote {args.json}")
        if args.md:
            Path(args.md).parent.mkdir(parents=True, exist_ok=True)
            Path(args.md).write_text(to_markdown(rec), encoding="utf-8")
            print(f"wrote {args.md}")
    except OSError as exc:
        print(f"cannot write output: {exc}", file=sys.stderr)
        return 2
    if args.expect_gpu and not rec["gpu"]["available"]:
        print("no GPU detected (nvidia-smi absent or listed no GPUs)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
