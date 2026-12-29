#!/usr/bin/env python3
"""Probe the current machine (macOS, Windows, Linux) for Anime Mode capabilities.

Reports OS, CPU/RAM, Apple Silicon or NVIDIA VRAM tier, installed tools, and
tailored plain-English recommendations from anime/tools.json so an agent can
ask the user before installing any optional anime tool or GPU model.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

CATALOG_PATH = Path(__file__).resolve().parent.parent / "anime" / "tools.json"


def load_catalog() -> list[dict[str, Any]]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _run(cmd: list[str], timeout: int = 5) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.stdout.strip() if p.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def detect_os() -> str:
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        return "macos"
    if sys_name == "windows":
        return "windows"
    if sys_name == "linux":
        try:
            with open("/proc/version", encoding="utf-8") as fh:
                if "microsoft" in fh.read().lower():
                    return "wsl"
        except OSError:
            pass
        return "linux"
    return "unknown"


def detect_ram_gb(os_name: str) -> float:
    if os_name == "macos":
        out = _run(["sysctl", "-n", "hw.memsize"])
        if out.isdigit():
            return round(int(out) / (1024 ** 3), 1)
    elif os_name in ("linux", "wsl"):
        try:
            with open("/proc/meminfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("MemTotal:"):
                        return round(int(line.split()[1]) / (1024 ** 2), 1)
        except OSError:
            pass
    elif os_name == "windows":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        if out.isdigit():
            return round(int(out) / (1024 ** 3), 1)
    return 0.0


def detect_gpu(os_name: str, arch: str, ram_gb: float) -> dict[str, Any]:
    smi = shutil.which("nvidia-smi")
    if smi:
        out = _run([smi, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
        if out:
            best_name, best_gb = "", 0.0
            for line in out.splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 2:
                    m = re.search(r"(\d+(?:\.\d+)?)", parts[1])
                    gb = round(float(m.group(1)) / 1024.0, 1) if m else 0.0
                    if gb >= best_gb:
                        best_name, best_gb = parts[0], gb
            if best_name:
                return {"vendor": "nvidia", "name": best_name, "vram_gb": best_gb, "apple_silicon": False}

    if os_name == "macos" and arch in ("arm64", "aarch64"):
        chip = _run(["sysctl", "-n", "machdep.cpu.brand_string"]) or "Apple Silicon"
        return {"vendor": "apple", "name": chip, "vram_gb": 0.0, "unified_ram_gb": ram_gb, "apple_silicon": True}

    return {"vendor": "none", "name": "No dedicated NVIDIA GPU detected", "vram_gb": 0.0, "apple_silicon": False}


def classify_lane(os_name: str, gpu: dict[str, Any]) -> str:
    if gpu.get("vendor") == "nvidia":
        vram = float(gpu.get("vram_gb", 0.0))
        if vram >= 72:
            return "gpu-80gb"
        if vram >= 22:
            return "gpu-24gb"
        if vram >= 11:
            return "gpu-12-16gb"
        if vram >= 5.5:
            return "gpu-6-8gb"
        return "cpu"
    if os_name == "macos" and gpu.get("apple_silicon"):
        return "apple-silicon"
    return "cpu"


def evaluate_tools(os_name: str, gpu: dict[str, Any], ram_gb: float) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    vram = float(gpu.get("vram_gb", 0.0))
    is_nvidia = gpu.get("vendor") == "nvidia"
    is_apple = bool(gpu.get("apple_silicon"))
    compatible, skip = [], []

    for tool in load_catalog():
        reasons = []
        if os_name not in tool["os"]:
            reasons.append(f"supported on {', '.join(tool['os'])} only")
        elif tool["nvidia_only"] and not is_nvidia:
            reasons.append("requires an NVIDIA CUDA graphics card")
        elif tool["min_vram_gb"] > 0:
            if is_nvidia:
                if vram < tool["min_vram_gb"]:
                    reasons.append(f"needs >= {tool['min_vram_gb']} GB NVIDIA VRAM (found {vram:.1f} GB)")
            elif is_apple and tool.get("apple_silicon_ok"):
                need_ram = max(16, tool["min_vram_gb"] * 2)
                if ram_gb and ram_gb < need_ram:
                    reasons.append(f"needs >= {need_ram} GB unified RAM on Apple Silicon")
            elif tool["id"] == "video2x" and os_name in ("windows", "linux", "wsl"):
                pass  # Video2X runs on Vulkan GPU or AVX2 CPU
            else:
                reasons.append(f"needs a GPU with >= {tool['min_vram_gb']} GB VRAM")

        os_key = "linux" if os_name in ("linux", "wsl", "unknown") else os_name
        entry = {
            "id": tool["id"], "name": tool["name"], "dept": tool["dept"],
            "size": tool["size"], "cost": tool["cost"], "license": tool["license"],
            "commercial": tool["commercial"], "summary": tool["summary"],
            "install": tool["install"].get(os_key, tool["install"]["linux"]),
        }
        if reasons:
            entry["skip_reason"] = "; ".join(reasons)
            skip.append(entry)
        else:
            compatible.append(entry)
    return compatible, skip


def detect_commands() -> dict[str, str]:
    cmds = {n: (shutil.which(n) or "") for n in ("node", "ffmpeg", "ffprobe", "git", "python3", "python", "uv", "conda", "video2x")}
    blender = shutil.which("blender") or ("/Applications/Blender.app/Contents/MacOS/Blender" if os.path.exists("/Applications/Blender.app/Contents/MacOS/Blender") else "")
    cmds["blender"] = blender
    return cmds


def build_report(sim_os: str | None = None, sim_vram: float | None = None,
                 sim_apple: bool = False, sim_ram: float | None = None) -> dict[str, Any]:
    os_name = sim_os or detect_os()
    arch = "arm64" if sim_apple else platform.machine().lower()
    ram_gb = sim_ram if sim_ram is not None else detect_ram_gb(os_name)
    if sim_vram is not None:
        gpu = {"vendor": "nvidia", "name": f"Simulated NVIDIA {sim_vram:g}GB", "vram_gb": sim_vram, "apple_silicon": False}
    elif sim_apple:
        gpu = {"vendor": "apple", "name": "Simulated Apple Silicon", "vram_gb": 0.0, "unified_ram_gb": ram_gb or 16.0, "apple_silicon": True}
    elif sim_os is not None:
        gpu = {"vendor": "none", "name": "Simulated CPU-only", "vram_gb": 0.0, "apple_silicon": False}
    else:
        gpu = detect_gpu(os_name, arch, ram_gb)

    lane = classify_lane(os_name, gpu)
    compatible, skip = evaluate_tools(os_name, gpu, ram_gb)
    return {
        "os": os_name, "arch": arch, "ram_gb": ram_gb, "gpu": gpu,
        "lane": lane, "commands": detect_commands(), "compatible": compatible, "skip": skip,
    }


def format_human(report: dict[str, Any]) -> str:
    g = report["gpu"]
    gpu_desc = f"{g['name']} ({g['vram_gb']} GB VRAM)" if g["vendor"] == "nvidia" else (
        f"{g['name']} ({report['ram_gb']} GB unified RAM)" if g.get("apple_silicon") else g["name"]
    )
    lines = [
        f"brief2mp4 anime probe ({report['os']}, {report['arch']})",
        f"  Hardware lane : {report['lane']}",
        f"  GPU / compute : {gpu_desc}",
        "",
        "Ready now & optional tools that fit THIS computer (ask the user before installing):",
    ]
    for item in report["compatible"]:
        lines.append(f"  - [{item['id']}] {item['name']} | {item['size']} | {item['license']} | {item['cost']}")
        lines.append(f"      {item['summary']}")
    if report["skip"]:
        lines += ["", "Tools to skip on THIS computer:"]
        for item in report["skip"]:
            lines.append(f"  - [{item['id']}] {item['name']}: {item['skip_reason']}")
    lines += ["", "Run with --tool <id> for exact install commands on this OS, or --json for structured output."]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Detect OS/GPU anime lane and list tailored optional tools.")
    ap.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    ap.add_argument("--tool", help="Print OS-specific install & license details for one tool id.")
    ap.add_argument("--simulate-os", choices=["macos", "windows", "linux", "wsl"], help="Simulate an OS (for testing).")
    ap.add_argument("--simulate-vram", type=float, help="Simulate an NVIDIA GPU with N GB VRAM.")
    ap.add_argument("--simulate-apple-silicon", action="store_true", help="Simulate Apple Silicon Mac.")
    ap.add_argument("--simulate-ram", type=float, help="Simulate system RAM in GB.")
    args = ap.parse_args(argv)

    report = build_report(args.simulate_os, args.simulate_vram, args.simulate_apple_silicon, args.simulate_ram)
    if args.tool:
        all_items = {t["id"]: t for t in report["compatible"] + report["skip"]}
        if args.tool not in all_items:
            sys.stderr.write(f"unknown tool id: {args.tool}\n")
            return 2
        item = all_items[args.tool]
        if args.json:
            print(json.dumps(item, indent=2))
        else:
            print(f"{item['name']} ({item['id']})")
            print(f"  Department : {item['dept']}\n  Size       : {item['size']}\n  Cost       : {item['cost']}")
            print(f"  License    : {item['license']} (Commercial: {item['commercial']})")
            if "skip_reason" in item:
                print(f"  Fit warning: {item['skip_reason']}")
            print(f"  Install ({report['os']}): {item['install']}")
        return 0

    print(json.dumps(report, indent=2) if args.json else format_human(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
