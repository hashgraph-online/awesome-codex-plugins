"""Grade a caller-supplied JSON trace using the package's assess.evaluate(trace)."""

import json
import os
import re
import runpy
import sys
from pathlib import Path


TESTS = Path(__file__).resolve().parent
OUT = Path(os.environ.get("GENESIS_OUT", "/logs/verifier"))


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def read_checks():
    checks = read_json(TESTS / "checks.json")["checks"]
    if not isinstance(checks, list) or not checks:
        raise ValueError("checks.json must declare checks")
    ids = set()
    for check in checks:
        check_id = check["id"]
        if not isinstance(check_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", check_id) or check_id in ids:
            raise ValueError("invalid or repeated check ID")
        if check["role"] not in ("gating", "diagnostic") or check.get("kind", "verifier") != "verifier":
            raise ValueError("the trace reader supports gating and diagnostic verifier checks")
        ids.add(check_id)
    return checks


def assess(checks):
    try:
        path = Path(read_json(TESTS / "trace-input.json")["path"])
        if not path.is_absolute():
            raise ValueError("the trace path must be absolute")
        trace = read_json(path)
        if not isinstance(trace, dict):
            raise ValueError("the trace must be a JSON object")
        # Only the frozen verifier package may supply sibling imports (e.g. shared.reader).
        sys.path.append(str(TESTS))
        evaluate = runpy.run_path(str(TESTS / "assess.py"))["evaluate"]
        answers = evaluate(trace)
        if not isinstance(answers, dict) or answers.keys() - {check["id"] for check in checks}:
            raise ValueError("evaluate must return a mapping keyed by declared check IDs")
    except (Exception, SystemExit) as error:
        return {check["id"]: ("unknown", f"Could not assess the trace: {type(error).__name__}: {error}")
                for check in checks}

    results = {}
    for check in checks:
        check_id = check["id"]
        value = answers.get(check_id)
        if (isinstance(value, (tuple, list)) and len(value) == 2 and
                value[0] in ("pass", "fail", "unknown") and isinstance(value[1], str) and value[1].strip()):
            results[check_id] = value
        else:
            results[check_id] = ("unknown", f"Missing or invalid result for {check_id}")
    return results


def write_json(name, value):
    (OUT / name).write_text(json.dumps(value, ensure_ascii=True) + "\n", encoding="utf-8")


def main():
    try:
        checks = read_checks()
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Could not read verifier checks: {error}", file=sys.stderr)
        checks = []

    results = assess(checks) if checks else {}
    rows, business, gating = [], [], []
    for check in checks:
        check_id = check["id"]
        result, evidence = results[check_id]
        row = {"id": check_id, "result": result, "evidence": evidence}
        rows.append(row)
        label = check.get("then")
        business.append({**row, "name": label if isinstance(label, str) and label.strip() else check_id})
        if check["role"] == "gating":
            gating.append(result)

    verdict = "unknown"
    if "fail" in gating:
        verdict = "fail"
    elif gating and all(result == "pass" for result in gating):
        verdict = "pass"
    reward = int(verdict == "pass")
    OUT.mkdir(parents=True, exist_ok=True)
    write_json("check-results.json", {"results": rows})
    write_json("business.json", {"checks": business, "verdict": verdict})
    write_json("reward.json", {"reward": reward})
    (OUT / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
