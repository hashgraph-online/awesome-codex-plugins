"""Offline completeness/hold check. Never performs a test or connects to a service."""
import json
import math
import sys

MAX_BYTES = 64 * 1024
CHECKS = (
    "environment_authorization", "traffic_isolation", "transaction_mix",
    "dataset_and_cache_shape", "baseline", "load_generator_capacity",
    "saturation_metrics", "observability", "stop_conditions",
    "recovery_and_rollback", "repeatability", "data_integrity",
)
TESTS = ("smoke", "load", "stress", "soak")
WORKLOAD = ("total_users", "peak_concurrent_users", "target_arrivals_per_second", "target_requests_per_second")
TARGETS = ("p95_ms", "p99_ms", "max_error_rate_percent", "min_throughput_rps")
OBSERVED = ("peak_concurrent_users", "arrivals_per_second", "requests_per_second",
            "p95_ms", "p99_ms", "error_rate_percent", "successful_throughput_rps",
            "duration_seconds", "sample_count")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def numeric(value, *, zero=False):
    return type(value) in (int, float) and math.isfinite(value) and (value >= 0 if zero else value > 0)


def exact(value, fields):
    return isinstance(value, dict) and set(value) == set(fields)


def rows_status(rows, required, mode, *, optional=()):
    if not exact(rows, required):
        return 2
    state = 0
    for name in required:
        row = rows[name]
        if not exact(row, ("status", "evidence")) or not isinstance(row["evidence"], str) or not row["evidence"].strip() or len(row["evidence"]) > 2000:
            state = max(state, 2)
            continue
        if row["status"] == "hold":
            state = 10
        elif row["status"] == "not_applicable" and name in optional:
            continue
        elif row["status"] != ("planned" if mode == "plan" else "observed"):
            state = max(state, 2)
    return state


def check(document):
    if not isinstance(document, dict) or document.get("mode") not in ("plan", "observed"):
        return 2
    mode = document["mode"]
    required = ("mode", "environment", "workload", "targets", "checks", "test_types")
    if mode == "observed":
        required += ("observed",)
    if not exact(document, required):
        return 2
    env = document["environment"]
    if env not in ("synthetic_isolated", "approved_isolated"):
        return 10 if isinstance(env, str) else 2
    workload = document["workload"]
    targets = document["targets"]
    if not exact(workload, WORKLOAD) or not exact(targets, TARGETS):
        return 2
    if not all(numeric(workload[key]) for key in WORKLOAD):
        return 2
    if any(type(workload[key]) is not int for key in WORKLOAD[:2]) or workload["peak_concurrent_users"] > workload["total_users"]:
        return 2
    if not all(numeric(targets[key], zero=(key == "max_error_rate_percent")) for key in TARGETS):
        return 2
    if targets["max_error_rate_percent"] > 100 or targets["p99_ms"] < targets["p95_ms"] or targets["min_throughput_rps"] > workload["target_requests_per_second"]:
        return 2
    result = max(rows_status(document["checks"], CHECKS, mode),
                 rows_status(document["test_types"], TESTS, mode, optional=("stress", "soak")))
    if mode == "observed":
        o = document["observed"]
        if not exact(o, OBSERVED) or not all(numeric(o[k], zero=k == "error_rate_percent") for k in OBSERVED):
            return max(result, 2)
        if type(o["peak_concurrent_users"]) is not int or type(o["sample_count"]) is not int or o["error_rate_percent"] > 100 or o["p99_ms"] < o["p95_ms"] or o["successful_throughput_rps"] > o["requests_per_second"]:
            return max(result, 2)
        if (o["peak_concurrent_users"] < workload["peak_concurrent_users"] or
                o["arrivals_per_second"] < workload["target_arrivals_per_second"] or
                o["requests_per_second"] < workload["target_requests_per_second"] or
                o["p95_ms"] > targets["p95_ms"] or o["p99_ms"] > targets["p99_ms"] or
                o["error_rate_percent"] > targets["max_error_rate_percent"] or
                o["successful_throughput_rps"] < targets["min_throughput_rps"]):
            result = 10
    return result


def main():
    mode = None
    try:
        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("oversized")
        data = json.loads(raw, object_pairs_hook=unique_object, parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        code = check(data)
        if code == 0:
            mode = data["mode"]
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        code = 2
    if code == 0:
        print("PLAN CHECKLIST COMPLETE (not measured evidence or execution approval)" if mode == "plan" else
              "OBSERVED CHECKLIST COMPLETE (reported evidence only; not independent verification or capacity proof)")
    else:
        print({2: "INCOMPLETE", 10: "HOLD"}[code])
    return code


if __name__ == "__main__":
    sys.exit(main())
