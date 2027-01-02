"""Compare the same application workload on two snapshots, without retaining its output."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from statistics import median

from ..changes import change_snapshot, provenance
from ..core import output
from ..core.throwaway import ThrowawayFolder
from ..testing import mutation_workspace, project_copy, python_in_copy
from . import run_counts

COUNTERS = ("queries", "network_calls", "memory_bytes")


class WorkloadFailed(ValueError):
    """A workload that did not end well, with the end of what it printed."""

    def __init__(self, why: str, said: str) -> None:
        super().__init__(f"The workload failed, {why}")
        self.why, self.said = why, said


def _number(value):
    return type(value) in (int, float) and 0 <= value <= 10**15 and math.isfinite(value)


def _fingerprint(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def _sample(root, folder, args, budgets, shared, changed):
    result = change_snapshot.probe(folder, args.argv[1:], args.timeout, project=root, shared=shared, changed=changed)
    if why := run_counts.failure(result, args.timeout, folder):
        raise WorkloadFailed(why, run_counts.last_words(result))
    if result.get("stdout_truncated"):
        raise ValueError("The workload printed more than its output limit.")
    try:
        data = json.loads(result["stdout"])
    except ValueError:
        data = None
    if (not isinstance(data, dict) or not isinstance(data.get("workload"), str)
            or not data["workload"].strip() or "result" not in data):
        raise ValueError("The workload must emit JSON with a workload ID and a result.")
    for key in budgets:
        if type(data.get(key)) is not int or not _number(data[key]):
            raise ValueError(f"Expected a non-negative integer for {key}.")
    elapsed = data.get("elapsed_ms", result["seconds"] * 1000)
    if not _number(elapsed):
        raise ValueError("Elapsed milliseconds must be finite and non-negative.")
    return {"workload": _fingerprint(data["workload"]), "result": _fingerprint(data["result"]),
            "ms": elapsed, "clock": "application" if "elapsed_ms" in data else "process",
            **{key: data[key] for key in budgets}}


def _time(before, after, limit):
    samples = [[sample["ms"] for sample in side] for side in (before, after)]
    a, b = map(median, samples)
    noisy = (not a or len({item["clock"] for item in before + after}) != 1
             or any(max(side) - min(side) > median(side) * 0.1 for side in samples))
    status = ("inconclusive" if noisy else "observed" if limit is None else
              "regression" if b > a * (1 + limit / 100) else "passed")
    return {"before_ms": a, "after_ms": b, "limit_pct": limit, "status": status}


def _compare(args):
    root = provenance.repo_root(Path(args.target_dir))
    base, head = (change_snapshot.read(root, ref) for ref in (args.base, args.head))
    return compare_snapshots(root, args, base, head)


def compare_snapshots(root, args, base, head):
    """Compare a pinned pair, also used by the trusted check scheduler. Both run with the packages that are installed in the project."""
    budgets = {key: getattr(args, "max_" + key) for key in COUNTERS if getattr(args, "max_" + key, None) is not None}
    limit = args.max_slowdown_pct
    if not budgets and limit is None:
        raise ValueError("Declare a query, network, memory or timing budget.")
    if not all(_number(value) for value in [*budgets.values(), *([] if limit is None else [limit])]):
        raise ValueError("Budgets must be finite and non-negative.")
    if not 3 <= args.runs <= 25 or args.argv[:1] != ["--"] or len(args.argv) < 2:
        raise ValueError("Supply 3 to 25 runs and a trusted workload command after --.")
    before, after = [], []
    with ThrowawayFolder(prefix="nicodeen-perf-") as directory:
        pair = [(Path(directory) / "base", before), (Path(directory) / "candidate", after)]
        for snapshot, (folder, _) in zip((base, head), pair):
            snapshot.materialize(folder)
            mutation_workspace.link_packages(root, folder)
        shared, note = project_copy.keep_apart(root, args.argv[1:], pair[0][0])
        changed = change_snapshot.changed(root, base, head)
        for i in range(args.runs):
            for folder, samples in (pair if i % 2 == 0 else reversed(pair)):
                samples.append(_sample(root, folder, args, budgets, shared, changed))
        note = python_in_copy.doubt(note, [folder for folder, _ in pair], changed)
    report = {"version": 1, "base": base.revision, "head": head.revision, "digest": head.digest(),
              "command": _fingerprint(args.argv[1:]), "workload": before[0]["workload"], "runs": args.runs, **({"note": note} if note else {})}
    if len({(row["workload"], row["result"]) for row in before + after}) != 1:
        return {**report, "status": "mismatch", "equivalent": False}
    counters = {}
    for key, maximum in budgets.items():
        a, b = ({row[key] for row in samples} for samples in (before, after))
        stable = len(a) == len(b) == 1 or key == "memory_bytes"  # A peak differs a little from run to run: the highest one counts.
        counters[key] = {"before": max(a), "after": max(b), "limit": maximum,
                         "status": "inconclusive" if not stable else "regression" if max(b) > maximum else "passed"}
    timing = _time(before, after, limit)
    statuses = {row["status"] for row in counters.values()}
    if limit is not None:
        statuses.add(timing["status"])
    status = "regression" if "regression" in statuses else "inconclusive" if "inconclusive" in statuses else "passed"
    return {**report, "status": status, "equivalent": True, "counters": counters, "timing": timing}


def packet(path: Path, target: Path) -> str:
    """Only render known labels and numeric observations from the supplied local report."""
    if not path.is_file() or path.stat().st_size > 16384:
        raise ValueError("Supply a small JSON performance report.")
    data = json.loads(path.read_bytes())
    outcomes = ("passed", "regression", "inconclusive", "mismatch")
    if not isinstance(data, dict) or data.get("version") != 1 or data.get("status") not in outcomes:
        raise ValueError("Invalid performance comparison.")
    snapshot = change_snapshot.read(provenance.repo_root(target))
    if snapshot.gaps or data.get("digest") != snapshot.digest():
        return "Application performance is stale. Rerun the workload against this checkout."
    if data["status"] == "mismatch":
        return "Application results differed. Cost comparison withheld."
    parts = []
    if not isinstance(data.get("counters"), dict) or data.get("equivalent") is not True:
        raise ValueError("Missing workload equivalence or counter data.")
    for key, row in data["counters"].items():
        if (key not in COUNTERS or not isinstance(row, dict) or row.get("status") not in outcomes
                or not all(type(row.get(k)) is int and _number(row[k]) for k in ("before", "after", "limit"))):
            raise ValueError("Invalid performance counter.")
        parts.append(f"{key.replace('_', ' ')} {row['before']} → {row['after']} (limit {row['limit']}, {row['status']})")
    clock = data.get("timing")
    if (not isinstance(clock, dict) or clock.get("status") not in (*outcomes, "observed")
            or not all(_number(clock.get(k)) for k in ("before_ms", "after_ms"))):
        raise ValueError("Invalid timing observation.")
    parts.append(f"median {clock['before_ms']} → {clock['after_ms']} ms ({clock['status']})")
    return f"Local performance report ({data['status']}). " + ", ".join(parts) + "."


def _text(report):
    lines = [f"Performance {report['status']} · {report['base']} → {report['head']}", *([report["note"]] if "note" in report else [])]
    if not report["equivalent"]:
        return lines + ["Workload or output changed. No comparison is valid."]
    for key, row in report["counters"].items():
        lines.append(f"{key}: {row['before']} → {row['after']} (limit {row['limit']}, {row['status']})")
    timing = report["timing"]
    lines.append(f"Median ms: {timing['before_ms']} → {timing['after_ms']} ({timing['status']})")
    return lines


def run(args):
    try:
        report = _compare(args)
    except (ValueError, OSError, RecursionError) as exc:
        said = {"output": exc.said} if isinstance(exc, WorkloadFailed) else {}
        return output.print_json({"success": False, "status": "error", "error": str(exc), **said}, 1)
    success = report["status"] == "passed"
    return output.print_json({"success": success, **report}, 0 if success else 1, text=_text)
