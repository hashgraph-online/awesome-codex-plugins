"""Predeclare matched skill trials and summarise observations without running a model."""

from __future__ import annotations

from hashlib import sha256
import json
import re
from statistics import median


def _text(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable() and bool(value.strip())


def design(spec: dict) -> dict:
    """Pin both arms, the measurement rule and the unrelated controls before any runs."""
    fields = {"model", "budget", "baseline", "candidate", "target", "unrelated", "repeats", "criterion"}
    if not isinstance(spec, dict) or set(spec) != fields:
        raise ValueError(f"A trial design needs exactly {', '.join(sorted(fields))}.")
    if not all(_text(spec[key]) for key in ("model", "criterion")):
        raise ValueError("Specify the model and the criterion for a passing result.")
    for arm in ("baseline", "candidate"):
        digest = spec[arm]
        if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError(f"Supply the SHA-256 digest of the {arm} instructions.")
    if spec["baseline"] == spec["candidate"]:
        raise ValueError("Use different instruction digests for the two arms.")
    if type(spec["budget"]) is not int or not 0 < spec["budget"] <= 10**9:
        raise ValueError("The token budget per run must be a positive integer up to one billion.")
    repeats = spec["repeats"]
    if type(repeats) is not int or not 2 <= repeats <= 100:
        raise ValueError("Choose 2 to 100 repetitions.")
    for group in ("target", "unrelated"):
        tasks = spec[group]
        if not isinstance(tasks, list) or not tasks or not all(map(_text, tasks)):
            raise ValueError(f"Supply at least one named {group} task.")
    tasks = spec["target"] + spec["unrelated"]
    if len(tasks) != len(set(tasks)) or len(tasks) * repeats > 2000:
        raise ValueError("Use unique task names and at most 2000 pairs.")

    signature = sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
    rows = []
    for repeat in range(1, repeats + 1):
        for index, task in enumerate(tasks):
            arms = ("baseline", "candidate")
            if (repeat + index) % 2 == 0:
                arms = arms[::-1]
            for arm in arms:
                rows.append({"design": signature, "task": task, "repeat": repeat, "arm": arm,
                             "digest": spec[arm], "model": spec["model"], "budget": spec["budget"]})
    return {"runs": rows, "criterion": spec["criterion"]}


def _key(row: dict) -> tuple[str, int, str]:
    if (not isinstance(row, dict) or not _text(row.get("task")) or not _text(row.get("arm"))
            or type(row.get("repeat")) is not int):
        raise ValueError("Each result must identify a task, repetition and arm.")
    return row["task"], row["repeat"], row["arm"]


def _paired_summary(pairs: list[tuple[dict, dict]]) -> dict:
    wins = sum(right["passed"] and not left["passed"] for left, right in pairs)
    losses = sum(left["passed"] and not right["passed"] for left, right in pairs)
    summary = {
        "wins": wins, "losses": losses, "ties": len(pairs) - wins - losses,
        "both_failed": sum(not a["passed"] and not b["passed"] for a, b in pairs),
        "extra_activations": sum(a["loaded"] == [] and b["loaded"] != [] for a, b in pairs),
    }
    for metric in ("tokens", "seconds"):
        deltas = [right[metric] - left[metric] for left, right in pairs]
        summary[metric + "_median_delta"] = median(deltas) if deltas else None
    return summary


def compare(spec: dict, observed: list) -> dict:
    assigned = {_key(item): item for item in design(spec)["runs"]}
    if not isinstance(observed, list):
        raise ValueError("Supply an array of trial results.")
    seen = set()
    valid = {}
    over_budget = unverified = 0
    controls = set(spec["unrelated"])
    for row in observed:
        key = _key(row)
        plan = assigned.get(key)
        if key in seen or not plan or any(row.get(k) != v for k, v in plan.items()):
            raise ValueError("Duplicate or mismatched trial. Keep the original design and assignment.")
        seen.add(key)
        if (type(row.get("passed")) is not bool or type(row.get("tokens")) is not int
                or not 0 <= row["tokens"] <= 10**12 or type(row.get("seconds")) not in (int, float)
                or not 0 <= row["seconds"] <= 10**8):
            raise ValueError("Each observed trial needs a boolean passed and valid tokens and seconds.")
        idle_control = row["task"] in controls and row.get("loaded") == []
        if row["tokens"] > plan["budget"]:
            over_budget += 1
        elif not idle_control and row.get("loaded") != plan["digest"]:
            unverified += 1
        else:
            valid[key] = row

    def summary(group):
        pairs = []
        for task in spec[group]:
            for repeat in range(1, spec["repeats"] + 1):
                left = valid.get((task, repeat, "baseline"))
                right = valid.get((task, repeat, "candidate"))
                if left and right:
                    pairs.append((left, right))
        return _paired_summary(pairs)

    target, unrelated = summary("target"), summary("unrelated")
    status = "inconclusive"
    if target["losses"] or unrelated["losses"]:
        status = "regression"
    elif (len(valid) == len(assigned) and target["wins"] >= 2
          and not unrelated["both_failed"] and not unrelated["extra_activations"]
          and unrelated["tokens_median_delta"] <= 0 and unrelated["seconds_median_delta"] <= 0):
        status = "improved"
    return {"assigned": len(assigned), "observed": len(seen), "excluded": len(seen) - len(valid),
            "over_budget": over_budget, "unverified": unverified,
            "missing": len(assigned) - len(seen), "target": target, "unrelated": unrelated,
            "status": status, "basis": "reported paired trials"}
