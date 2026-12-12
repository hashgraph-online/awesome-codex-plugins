"""Check declared states at shot boundaries. No rendering or external dependencies."""
import argparse
import json
import sys
from pathlib import Path


def check(data):
    shots = data.get("shots") if isinstance(data, dict) else None
    if not isinstance(shots, list) or not shots:
        return ["expected a non-empty shots array"]
    errors, ids = [], set()
    previous = None
    for index, shot in enumerate(shots, 1):
        if not isinstance(shot, dict):
            errors.append(f"row {index}: expected an object")
            continue
        key = str(shot.get("id", "")).strip()
        if not key or key in ids or shot.get("id") is None:
            errors.append(f"row {index}: missing or duplicate id {key!r}")
        ids.add(key)
        c = shot.get("continuity")
        if not isinstance(c, dict):
            errors.append(f"{key}: missing continuity")
            previous = None
            continue
        start, end, reasons = c.get("in"), c.get("out"), c.get("cut", {})
        if not all(isinstance(s, dict) and s and
                   all(k.strip() and isinstance(v, str) and v.strip() for k, v in s.items())
                   for s in (start, end)):
            errors.append(f"{key}: in and out need named non-empty string states")
            previous = None
            continue
        if start.keys() != end.keys():
            errors.append(f"{key}: track the same keys in and out, use 'offscreen' for absence")
        if not isinstance(reasons, dict):
            errors.append(f"{key}: cut must map changed keys to reasons")
            reasons = {}
        changed = set()
        if previous:
            last, state = previous
            for k in sorted(state.keys() | start.keys()):
                if state.get(k) != start.get(k):
                    changed.add(k)
                    if k not in start or k not in state:
                        errors.append(f"{last} -> {key}: missing tracked key {k}")
                    elif not isinstance(reasons.get(k), str) or not reasons[k].strip():
                        errors.append(f"{last} -> {key}: {k}: {state[k]!r} -> {start[k]!r} without cut reason")
        for k in sorted(reasons.keys() - changed):
            errors.append(f"{key}: stale cut reason for {k}")
        previous = key, end
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        doc = json.loads(args.file.read_text(encoding="utf8"))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    issues = check(doc)
    if issues:
        sys.exit("\n".join(issues))
    print(f"PASS {len(doc['shots'])} declared shots. Inspect the rendered joins separately.")
