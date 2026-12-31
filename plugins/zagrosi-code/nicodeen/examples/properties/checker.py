"""Check every reachable pair of chart state and scheduler model state."""
from collections import deque
import json
import sys


def step(last, action):
    today = "2027-01-15" if action == "next_month" else "2026-12-15"
    if last == today:
        return last, "already_checked"
    if action == "early":
        return last, "before_schedule"
    if action == "fail":
        return last, "failed"
    return today, "checked"


def check(spec):
    pending = deque([(spec["initial"], None, [], [])])
    seen = set()
    while pending:
        state, last, history, observations = pending.popleft()
        if (state, last) in seen:
            continue
        seen.add((state, last))
        for action, (target, expected) in spec["states"][state].items():
            stamp, actual = step(last, action)
            if actual != expected:
                return {"result": "counterexample", "history": history + [action], "observed": observations + [actual]}
            pending.append((target, stamp, history + [action], observations + [actual]))
    return {"result": "checked"}


if __name__ == "__main__":
    print(json.dumps({"tool": "scheduler_product", "version": "1.0", "property": "one_success_per_date",
                      **check(json.load(sys.stdin))}))
