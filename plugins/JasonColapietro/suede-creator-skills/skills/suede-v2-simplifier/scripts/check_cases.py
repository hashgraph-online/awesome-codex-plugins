"""Compare deterministic JSON outcomes without printing potentially sensitive values."""
import argparse
import json
from pathlib import Path
import sys


def distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("nonfinite number")


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct,
                      parse_constant=reject_constant)
    if not isinstance(data, dict) or not data or not all(k.strip() for k in data):
        raise ValueError("expected a nonempty object keyed by case ID")
    return {key: json.dumps(value, allow_nan=False, sort_keys=True)
            for key, value in data.items()}


def check(expected, observed):
    mismatches = sorted(k for k in expected.keys() & observed.keys() if expected[k] != observed[k])
    return {"missing": sorted(expected.keys() - observed.keys()),
            "unexpected": sorted(observed.keys() - expected.keys()), "mismatches": mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("expected", "before", "after"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    expected = load(args.expected)
    baseline = check(expected, load(args.before))
    candidate = check(expected, load(args.after))
    ok = not any(baseline.values()) and not any(candidate.values())
    print(json.dumps(dict(cases=len(expected), before=baseline, after=candidate,
                          matched=ok), indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Cannot compare cases: {exc}", file=sys.stderr)
        sys.exit(2)
