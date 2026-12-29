#!/usr/bin/env python3
"""Generate an sbatch script and validate it against partition limits the user supplied.

Slurm sites differ: partition names, time limits, memory and GPU caps are local policy. This script never
guesses them. Pass a limits file (JSON) copied from the cluster's documentation or `scontrol show partition`
output, or pass --allow-unchecked to write the script with limits marked UNVERIFIED.

Usage:
    python make_sbatch.py --name train --partition gpu --time 12:00:00 --cpus 8 --mem 32G --gpus 1 \\
        --limits limits.json --command "python train.py --seed 1" --out job.sbatch
    python make_sbatch.py --name sweep --partition cpu --time 01:00:00 --cpus 2 --mem 4G --array 1-20%5 \\
        --limits limits.json --command 'python run.py --index "$SLURM_ARRAY_TASK_ID"' --json -

limits.json example (all keys optional; omitted key = not checked):
    {"gpu": {"max_time": "48:00:00", "max_cpus_per_task": 16, "max_mem": "128G", "max_gpus": 4, "max_nodes": 2,
             "max_array_size": 1000}}

Exit codes: 0 = script written and within limits (or --allow-unchecked); 1 = a request exceeds a limit;
2 = bad arguments, missing limits file, or unknown partition in the limits file.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

SCHEMA = "make_sbatch/1"
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
MEM_RE = re.compile(r"^(\d+(?:\.\d+)?)([KMGT]?)$", re.I)
MEM_MB = {"": 1.0, "K": 1 / 1024, "M": 1.0, "G": 1024.0, "T": 1024.0 * 1024}
ARRAY_RE = re.compile(r"^(\d+)(?:-(\d+))?(?::(\d+))?(?:%(\d+))?$|^(\d+(?:,\d+)+)(?:%(\d+))?$")
TIME_RE = re.compile(r"^(?:(\d+)-)?(\d+)(?::(\d+))?(?::(\d+))?$")


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


class InputError(ValueError):
    pass


def parse_time(text: str) -> int:
    """Slurm time (MM, MM:SS, HH:MM:SS, D-HH, D-HH:MM, D-HH:MM:SS) to seconds."""
    m = TIME_RE.match(text.strip())
    if not m or not any(m.groups()[1:]):
        raise InputError(f"bad time {text!r}; use HH:MM:SS or D-HH:MM:SS")
    days, a, b, c = m.groups()
    a, b, c = int(a), int(b) if b is not None else None, int(c) if c is not None else None
    if days is not None:  # D-HH[:MM[:SS]]
        sec = int(days) * 86400 + a * 3600 + (b or 0) * 60 + (c or 0)
    elif b is None:  # MM
        sec = a * 60
    elif c is None:  # MM:SS
        sec = a * 60 + b
    else:  # HH:MM:SS
        sec = a * 3600 + b * 60 + c
    if sec <= 0:
        raise InputError("time must be greater than zero")
    return sec


def parse_mem_mb(text: str) -> float:
    m = MEM_RE.match(str(text).strip())
    if not m:
        raise InputError(f"bad memory {text!r}; use e.g. 16G or 4096M")
    return float(m.group(1)) * MEM_MB[m.group(2).upper()]


def array_size(spec: str) -> int:
    m = ARRAY_RE.match(spec)
    if not m:
        raise InputError(f"bad array spec {spec!r}; use 1-20, 1-20%5, 0-100:10 or 1,3,7")
    if m.group(5):
        return len(m.group(5).split(","))
    lo, hi, step = int(m.group(1)), m.group(2), m.group(3)
    hi = int(hi) if hi is not None else lo
    step = int(step) if step else 1
    if hi < lo or step < 1:
        raise InputError(f"bad array range in {spec!r}")
    return (hi - lo) // step + 1


def fmt_seconds(sec: int) -> str:
    d, rem = divmod(sec, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    return f"{d}-{h:02d}:{m:02d}:{s:02d}" if d else f"{h:02d}:{m:02d}:{s:02d}"


def check_limits(args: argparse.Namespace, limits: dict) -> list[dict]:
    """Return findings: {key, requested, limit}. Only limits present in the file are checked."""
    out: list[dict] = []

    def over(key: str, requested, limit, shown_req=None, shown_lim=None) -> None:
        out.append({"key": key, "requested": shown_req or requested, "limit": shown_lim or limit})

    if "max_time" in limits and parse_time(args.time) > parse_time(str(limits["max_time"])):
        over("time", args.time, limits["max_time"])
    if "max_cpus_per_task" in limits and args.cpus > int(limits["max_cpus_per_task"]):
        over("cpus_per_task", args.cpus, limits["max_cpus_per_task"])
    if "max_mem" in limits and parse_mem_mb(args.mem) > parse_mem_mb(str(limits["max_mem"])):
        over("mem", args.mem, limits["max_mem"])
    if "max_gpus" in limits and args.gpus > int(limits["max_gpus"]):
        over("gpus", args.gpus, limits["max_gpus"])
    if "max_nodes" in limits and args.nodes > int(limits["max_nodes"]):
        over("nodes", args.nodes, limits["max_nodes"])
    if args.array and "max_array_size" in limits and array_size(args.array) > int(limits["max_array_size"]):
        over("array_size", array_size(args.array), limits["max_array_size"])
    return out


def build_script(args: argparse.Namespace, limits_checked: bool) -> str:
    log_id = "%x_%A_%a" if args.array else "%x_%j"
    lines = ["#!/bin/bash",
             f"#SBATCH --job-name={args.name}",
             f"#SBATCH --partition={args.partition}",
             f"#SBATCH --time={args.time}",
             f"#SBATCH --nodes={args.nodes}",
             f"#SBATCH --ntasks={args.ntasks}",
             f"#SBATCH --cpus-per-task={args.cpus}",
             f"#SBATCH --mem={args.mem}"]
    if args.gpus:
        gres = f"gpu:{args.gpu_type}:{args.gpus}" if args.gpu_type else f"gpu:{args.gpus}"
        lines.append(f"#SBATCH --gres={gres}")
    if args.array:
        lines.append(f"#SBATCH --array={args.array}")
    if args.account:
        lines.append(f"#SBATCH --account={args.account}")
    if args.qos:
        lines.append(f"#SBATCH --qos={args.qos}")
    lines += [f"#SBATCH --output={args.log_dir}/{log_id}.out",
              f"#SBATCH --error={args.log_dir}/{log_id}.err"]
    if not limits_checked:
        lines.append("# WARNING: partition limits were NOT checked (--allow-unchecked). Status: UNVERIFIED.")
    lines += ["", "set -euo pipefail", f"mkdir -p {shlex.quote(args.log_dir)}"]
    for mod in args.module:
        lines.append(f"module load {shlex.quote(mod)}")
    lines += ['echo "job=$SLURM_JOB_ID host=$(hostname) start=$(date -u +%FT%TZ)"', args.command,
              'echo "end=$(date -u +%FT%TZ)"', ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--partition", required=True)
    ap.add_argument("--time", required=True, help="wall-time limit, HH:MM:SS or D-HH:MM:SS")
    ap.add_argument("--cpus", type=int, default=1, help="cpus per task")
    ap.add_argument("--mem", required=True, help="memory per node, e.g. 16G")
    ap.add_argument("--nodes", type=int, default=1)
    ap.add_argument("--ntasks", type=int, default=1)
    ap.add_argument("--gpus", type=int, default=0)
    ap.add_argument("--gpu-type", help="GRES GPU type string exactly as the site names it")
    ap.add_argument("--array", help="array spec, e.g. 1-20%%5")
    ap.add_argument("--account")
    ap.add_argument("--qos")
    ap.add_argument("--module", action="append", default=[], help="module to load (repeatable)")
    ap.add_argument("--command", required=True, help="the command the job runs")
    ap.add_argument("--log-dir", default="logs")
    ap.add_argument("--limits", help="JSON file of per-partition limits supplied by the user")
    ap.add_argument("--allow-unchecked", action="store_true", help="write the script without checking limits")
    ap.add_argument("--out", help="write the sbatch script here (default: do not write)")
    ap.add_argument("--json", help="write the JSON report to this path, or - for stdout")
    args = ap.parse_args(argv)

    try:
        if not NAME_RE.match(args.name):
            raise InputError("name must be 1-64 chars of letters, digits, _ . -")
        if min(args.cpus, args.nodes, args.ntasks) < 1 or args.gpus < 0:
            raise InputError("cpus, nodes and ntasks must be >= 1 and gpus >= 0")
        if args.gpu_type and not args.gpus:
            raise InputError("--gpu-type needs --gpus")
        if not args.command.strip():
            raise InputError("empty command")
        parse_time(args.time)
        parse_mem_mb(args.mem)
        if args.array:
            array_size(args.array)
        limits_checked, findings, partition_limits = False, [], {}
        if args.limits:
            try:
                table = json.loads(Path(args.limits).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise InputError(f"cannot read limits file: {exc}") from exc
            if not isinstance(table, dict) or not all(isinstance(v, dict) for v in table.values()):
                raise InputError("limits file must be a JSON object mapping partition name -> {limit: value}")
            if args.partition not in table:
                raise InputError(f"partition {args.partition!r} not in limits file (has: {', '.join(table) or 'none'}); "
                                 "do not guess limits, add the partition from the cluster docs")
            partition_limits = table[args.partition]
            findings = check_limits(args, partition_limits)
            limits_checked = True
        elif not args.allow_unchecked:
            raise InputError("no --limits file. Partition limits are site policy and must come from the user or the "
                             "cluster docs. Pass --limits, or --allow-unchecked to mark limits UNVERIFIED.")
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    ok = not findings
    report = {"schema": SCHEMA, "ok": ok, "limits_checked": limits_checked, "partition": args.partition,
              "requested": {"time": args.time, "time_seconds": parse_time(args.time), "cpus_per_task": args.cpus,
                            "mem_mb": parse_mem_mb(args.mem), "gpus": args.gpus, "nodes": args.nodes,
                            "array_size": array_size(args.array) if args.array else None},
              "limits_used": partition_limits, "findings": findings, "script_path": args.out if ok else None}
    if ok:
        script = build_script(args, limits_checked)
        if args.out:
            try:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(script, encoding="utf-8", newline="\n")
            except OSError as exc:
                print(f"cannot write script: {exc}", file=sys.stderr)
                return 2
        report["script"] = script
    if args.json == "-":
        print(json.dumps(report, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        status = "ok" if ok else "EXCEEDS LIMITS"
        print(f"{status}: partition={args.partition} limits_checked={limits_checked}"
              + (f" wrote {args.out}" if ok and args.out else ""))
        for f in findings:
            print(f"  {f['key']}: requested {f['requested']} > limit {f['limit']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
