"""Offline completeness checker; does not execute or approve changes."""
import json
import sys

MAX_BYTES = 262144
REQUIRED = (
    "scope", "preexisting_changes", "approval_boundary", "version_evidence",
    "test_evidence", "observed_vs_proposed", "independent_review", "privacy",
    "confirmed_outcomes", "uncertain_writes",
)
OPTIONAL = ("rollback_release", "ux_accessibility")
CHECKS = REQUIRED + OPTIONAL


def evaluate(doc):
    if not isinstance(doc, dict) or set(doc) != {"checks"}:
        return 2, "INCOMPLETE: expected checks object"
    checks = doc["checks"]
    if not isinstance(checks, dict) or set(checks) - set(CHECKS):
        return 2, "INCOMPLETE: invalid checks object"
    missing, hold = [], []
    for name in CHECKS:
        check = checks.get(name)
        allowed = ("pass", "hold", "unknown", "not_applicable") if name in OPTIONAL else ("pass", "hold", "unknown")
        if not isinstance(check, dict) or set(check) != {"status", "evidence"}:
            missing.append(name)
            continue
        status, evidence = check["status"], check["evidence"]
        if status == "hold":
            hold.append(name)
        if status not in allowed or not isinstance(evidence, str) or not evidence.strip() or status == "unknown":
            missing.append(name)
    if hold:
        message = "HOLD: " + ", ".join(hold)
        if missing:
            message += "; incomplete: " + ", ".join(missing)
        return 10, message
    if missing:
        return 2, "INCOMPLETE: " + ", ".join(missing)
    return 0, "CHECKLIST COMPLETE: not verification or approval"


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized input")
        doc = json.loads(raw, object_pairs_hook=unique_pairs)
        code, message = evaluate(doc)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        code, message = 2, "INCOMPLETE: invalid or oversized input"
    print(message)
    return code


if __name__ == "__main__":
    sys.exit(main())
