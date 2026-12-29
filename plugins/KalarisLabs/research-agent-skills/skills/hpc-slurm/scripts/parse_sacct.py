#!/usr/bin/env python3
"""Summarise `sacct` output: which jobs failed, why, and how much of the request was actually used.

Create the input on the cluster with parsable output and a header (do not use --noheader):
    sacct -j 12345 -P -o JobID,JobName,Partition,State,ExitCode,Elapsed,ElapsedRaw,Timelimit,ReqMem,AllocCPUS,MaxRSS
    sacct -S 2026-12-01 -P -o JobID,JobName,Partition,State,ExitCode,ElapsedRaw,Timelimit,ReqMem,AllocCPUS,MaxRSS > acct.txt

Usage:
    python parse_sacct.py acct.txt            # text summary
    python parse_sacct.py acct.txt --json -   # JSON to stdout
    cat acct.txt | python parse_sacct.py -    # from stdin

Job steps (JobID like 123.batch) are folded into their parent: MaxRSS becomes the largest step value.
Needed columns: JobID, State. Optional: JobName, Partition, ExitCode, ElapsedRaw, Timelimit, ReqMem,
AllocCPUS, MaxRSS. Missing optional columns turn the matching checks off, they are not guessed.

Exit codes: 0 = every job COMPLETED; 1 = at least one job did not complete; 2 = unreadable or malformed input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA = "parse_sacct/1"
UNIT = {"K": 1 / 1024, "M": 1.0, "G": 1024.0, "T": 1024.0 * 1024, "": 1 / 1024}
PARENT_RE = re.compile(r"^(\d+(?:_\d+|_\[[^\]]+\])?(?:\+\d+)?)(?:\.(.+))?$")
ADVICE = {
    "TIMEOUT": "Hit its time limit. Add checkpointing/restart or request more time, within the partition limit.",
    "OUT_OF_MEMORY": "Killed for memory. Request more memory (compare MaxRSS with ReqMem) or reduce the data per task.",
    "FAILED": "Non-zero exit. Read the job's .err file and the ExitCode; fix the command, not the resources.",
    "CANCELLED": "Cancelled by a user or an administrator. Check who cancelled before resubmitting.",
    "NODE_FAIL": "Node failure. Resubmit unchanged; if it repeats, report the node to cluster support.",
    "PREEMPTED": "Preempted by higher priority work. Resubmit, or use a non-preemptible partition if allowed.",
    "PENDING": "Not started yet.",
    "RUNNING": "Still running; efficiency is not final.",
}


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def parse_size_mb(text: str, cpus: int | None = None) -> float | None:
    """sacct memory: '1234K' (MaxRSS) or '4000Mn' / '4Gc' (ReqMem: n = per node, c = per cpu)."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)([KMGT]?)([nc]?)\s*", text or "", re.I)
    if not m:
        return None
    mb = float(m.group(1)) * UNIT[m.group(2).upper()]
    if m.group(3).lower() == "c":
        if not cpus:
            return None
        mb *= cpus
    return mb


def parse_slurm_time(text: str) -> int | None:
    """Timelimit/Elapsed such as 1-02:00:00, 02:00:00, 30:00; UNLIMITED/Partition_Limit give None."""
    m = re.fullmatch(r"(?:(\d+)-)?(\d+):(\d+)(?::(\d+))?", (text or "").strip())
    if not m:
        return None
    days, a, b, c = m.groups()
    sec = int(days or 0) * 86400
    sec += (int(a) * 3600 + int(b) * 60 + int(c)) if c is not None else (int(a) * 60 + int(b))
    return sec


def parse_table(text: str) -> list[dict]:
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise ValueError("need a header line and at least one row (run sacct with -P and without --noheader)")
    header = [h.strip() for h in lines[0].split("|")]
    if "JobID" not in header or "State" not in header:
        raise ValueError(f"header must contain JobID and State; got {header}")
    rows = []
    for ln in lines[1:]:
        cells = [c.strip() for c in ln.split("|")]
        if len(cells) < len(header):
            cells += [""] * (len(header) - len(cells))
        rows.append(dict(zip(header, cells)))
    return rows


def summarise(rows: list[dict]) -> dict:
    jobs: dict[str, dict] = {}
    for row in rows:
        m = PARENT_RE.match(row["JobID"])
        if not m:
            continue
        jid, step = m.group(1), m.group(2)
        job = jobs.setdefault(jid, {"job_id": jid, "steps": [], "max_rss_mb": None})
        if step is None:
            job["row"] = row
        else:
            job["steps"].append(step)
            rss = parse_size_mb(row.get("MaxRSS", ""))
            if rss is not None:
                job["max_rss_mb"] = max(job["max_rss_mb"] or 0.0, rss)
    out, cpu_hours = [], 0.0
    for jid, job in jobs.items():
        row = job.get("row")
        if row is None:  # steps only: parent row filtered out by the user's sacct options
            continue
        state = row["State"].split()[0].upper()  # "CANCELLED by 1000" -> CANCELLED
        cpus = int(row["AllocCPUS"]) if row.get("AllocCPUS", "").isdigit() else None
        elapsed = int(row["ElapsedRaw"]) if row.get("ElapsedRaw", "").isdigit() else parse_slurm_time(row.get("Elapsed", ""))
        limit = parse_slurm_time(row.get("Timelimit", ""))
        req_mb = parse_size_mb(row.get("ReqMem", ""), cpus)
        rss_row = parse_size_mb(row.get("MaxRSS", ""))
        rss = max(x for x in (job["max_rss_mb"], rss_row) if x is not None) if (
            job["max_rss_mb"] is not None or rss_row is not None) else None
        entry = {"job_id": jid, "name": row.get("JobName") or None, "partition": row.get("Partition") or None,
                 "state": state, "exit_code": row.get("ExitCode") or None, "elapsed_s": elapsed,
                 "timelimit_s": limit, "alloc_cpus": cpus, "req_mem_mb": req_mb, "max_rss_mb": rss,
                 "time_used_fraction": round(elapsed / limit, 3) if elapsed is not None and limit else None,
                 "mem_used_fraction": round(rss / req_mb, 3) if rss is not None and req_mb else None,
                 "advice": ADVICE.get(state)}
        if elapsed is not None and cpus:
            cpu_hours += elapsed * cpus / 3600
        out.append(entry)
    states: dict[str, int] = {}
    for e in out:
        states[e["state"]] = states.get(e["state"], 0) + 1
    over = [e["job_id"] for e in out if e["state"] == "COMPLETED" and (e["mem_used_fraction"] or 1) < 0.25
            and e["req_mem_mb"]]
    return {"schema": SCHEMA, "n_jobs": len(out), "states": states, "all_completed": bool(out) and set(states) == {"COMPLETED"},
            "cpu_hours": round(cpu_hours, 2), "overprovisioned_memory": over, "jobs": out}


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("input", help="sacct -P output file, or - for stdin")
    ap.add_argument("--json", help="write the JSON summary to this path, or - for stdout")
    args = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8", errors="replace")
        summary = summarise(parse_table(text))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not summary["n_jobs"]:
        print("error: no parent job rows found (did sacct filter out the allocation rows?)", file=sys.stderr)
        return 2
    if args.json == "-":
        print(json.dumps(summary, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"{summary['n_jobs']} jobs, states {summary['states']}, {summary['cpu_hours']} cpu-hours")
        for e in summary["jobs"]:
            if e["state"] != "COMPLETED":
                print(f"  {e['job_id']} {e['state']} exit={e['exit_code']}: {e['advice']}")
        if summary["overprovisioned_memory"]:
            print("  memory used < 25% of request for: " + ", ".join(summary["overprovisioned_memory"]))
    return 0 if summary["all_completed"] else 1


if __name__ == "__main__":
    sys.exit(main())
