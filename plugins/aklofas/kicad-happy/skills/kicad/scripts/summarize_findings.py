#!/usr/bin/env python3
"""Cross-run finding summary.

Reads the analyzer outputs (`schematic.json`, `pcb.json`, ...) in the current run (resolved from the
analysis/manifest.json), groups findings by rule_id, and prints the top
N lines sorted by (severity rank, count).

Usage:
    summarize_findings.py <analysis-dir>
    summarize_findings.py <analysis-dir> --top 10
    summarize_findings.py <analysis-dir> --severity error
    summarize_findings.py <analysis-dir> --run 2026-04-14_1939

Works cross-platform: no symlinks, paths are resolved via the manifest
and os.path.join. Python 3.10+ stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kicad_core.fileio import json_load  # noqa: E402
from kicad_core.cli import add_only_deterministic_arg
from analysis_cache import get_run, reviewed_overlay, CANONICAL_OUTPUTS
from finding_schema import VALID_CONFIDENCES, VALID_EVIDENCE_SOURCES

_SEV_RANK = {"error": 0, "high": 0, "critical": 0,
             "warning": 1, "medium": 1,
             "info": 2}


def _resolve_run_dir(
        analysis_dir: str, run_override: str | None,
) -> "tuple[str, str, int]":
    """Return (run_dir_path, run_id, manifest_version)."""
    manifest_path = os.path.join(analysis_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise SystemExit(
            f"error: no manifest.json in {analysis_dir!r} — "
            "run an analyzer with --analysis-dir first")
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json_load(f)
    except (OSError, ValueError) as e:
        raise SystemExit(f"error: cannot read {manifest_path!r}: {e}")
    if not isinstance(manifest, dict):
        raise SystemExit(f"error: {manifest_path!r} is not a JSON object")
    run_id = run_override or manifest.get("current")
    run = get_run(analysis_dir, run_id, manifest)
    if run is None:
        raise SystemExit(
            f"error: manifest has no run {run_id!r}")
    path = run[0]
    if not os.path.isdir(path):
        raise SystemExit(
            f"error: run directory missing on disk: {path!r}")
    try:
        manifest_version = int(manifest.get("version", 1))
    except (TypeError, ValueError):
        raise SystemExit(f"error: {manifest_path!r}: version is not an integer")
    return path, run_id, manifest_version


def _resolve_analyzer_json(run_dir: str, name: str, only_deterministic: bool) -> str:
    """Return the path to the analyzer JSON to load for a given filename.

    When only_deterministic is False, check for a merged/ sibling directory
    and prefer it if present. Falls back to the raw run_dir path.
    """
    raw = os.path.join(run_dir, name)
    if not only_deterministic:
        overlay = reviewed_overlay(raw)
        if overlay:
            return overlay
    return raw


def _collect(run_dir: str, only_deterministic: bool = True) -> tuple[list[dict], dict[str, int]]:
    """Walk analyzer JSONs once; return (findings, {rule_id: assessment count}).

    Assessments have no severity: they are informational context emitted by
    detectors (e.g. thermal TH-DET).
    """
    from collections import Counter
    findings: list[dict] = []
    counter: Counter = Counter()
    known = set(CANONICAL_OUTPUTS.values())
    for name in sorted(os.listdir(run_dir)):
        if not name.endswith(".json"):
            continue
        if name not in known:
            print(f"Warning: skipping {name}: not an output the analysis cache writes "
                  f"(expected one of {sorted(known)})", file=sys.stderr)
            continue
        full = _resolve_analyzer_json(run_dir, name, only_deterministic)
        try:
            with open(full, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError, RecursionError) as e:
            print(f"Warning: skipping {full}: {e}", file=sys.stderr)
            continue
        if not isinstance(data, dict):
            print(f"Warning: skipping {full}: not a JSON object", file=sys.stderr)
            continue
        raw_findings, raw_assessments = data.get("findings"), data.get("assessments")
        for finding in raw_findings if isinstance(raw_findings, list) else []:
            if isinstance(finding, dict):
                finding.setdefault("_source_file", name)
                findings.append(finding)
        for a in raw_assessments if isinstance(raw_assessments, list) else []:
            if isinstance(a, dict):
                rid = a.get("rule_id") or "(unknown)"
                counter[rid] += 1
    return findings, dict(counter)


def _print_assessments_table(by_rule: dict[str, int]) -> None:
    if not by_rule:
        return
    total = sum(by_rule.values())
    print("")
    print(f"## Assessments (informational) — {total} across "
          f"{len(by_rule)} rule groups")
    print(f"{'rule_id':<14} {'count':>5}")
    print("-" * 22)
    for rid, count in sorted(by_rule.items(),
                             key=lambda x: (-x[1], x[0])):
        print(f"{rid:<14} {count:>5}")


def _norm(s: str) -> str:
    """Normalise a severity string to one of: error, warning, info."""
    s = (s or "").lower()
    if s in ("critical", "high", "error"):
        return "error"
    if s in ("medium", "warning", "warn"):
        return "warning"
    return "info"


_KNOWN_SEVERITIES = frozenset(
    ("critical", "high", "error", "warning", "medium", "warn", "info"))


def _filter_severity(findings: list[dict], severity: str | None) -> list[dict]:
    if not severity:
        return findings
    if severity.lower() not in _KNOWN_SEVERITIES:
        raise SystemExit(
            f"error: unknown --severity {severity!r} — "
            "accepted: error/high/critical, warning/medium/warn, info")
    want = _norm(severity)
    return [f for f in findings if _norm(f.get("severity", "info")) == want]


# Per-finding trust filters. The vocabularies are finding_schema's; `datasheet_backed`
# is accepted as the spelling used by the trust_summary keys.
_KNOWN_CONFIDENCES = frozenset(VALID_CONFIDENCES) | {"datasheet_backed"}
_KNOWN_EVIDENCE_SOURCES = frozenset(VALID_EVIDENCE_SOURCES)


def _filter_confidence(findings: list[dict], confidence: str | None) -> list[dict]:
    if not confidence:
        return findings
    if confidence not in _KNOWN_CONFIDENCES:
        raise SystemExit(
            f"error: unknown --confidence {confidence!r} — "
            f"accepted: {', '.join(sorted(_KNOWN_CONFIDENCES))}")
    want = confidence.replace("_", "-")
    return [f for f in findings if f.get("confidence") == want]


def _filter_evidence_source(findings: list[dict], src: str | None) -> list[dict]:
    if not src:
        return findings
    if src not in _KNOWN_EVIDENCE_SOURCES:
        raise SystemExit(
            f"error: unknown --evidence-source {src!r} — "
            f"accepted: {', '.join(sorted(_KNOWN_EVIDENCE_SOURCES))}")
    return [f for f in findings if f.get("evidence_source") == src]


def _aggregate(findings: list[dict]) -> list[dict]:
    groups: dict[tuple, dict] = defaultdict(
        lambda: {"rule_id": "", "severity": "info", "count": 0,
                 "examples": [], "detectors": set(), "source_files": set(),
                 "by_confidence": {"deterministic": 0, "heuristic": 0, "datasheet_backed": 0},
                 "deep_review_confidence": {"high": 0, "medium": 0, "low": 0}})
    for f in findings:
        rid = f.get("rule_id") or "(unknown)"
        sev_norm = (f.get("severity") or "info").lower()
        if sev_norm in ("critical", "high"):
            sev_norm = "error"
        elif sev_norm in ("medium", "warn"):
            sev_norm = "warning"
        key = (rid, sev_norm)
        g = groups[key]
        g["rule_id"] = rid
        g["severity"] = sev_norm
        g["count"] += 1
        if len(g["examples"]) < 3:
            g["examples"].append(f.get("summary") or "")
        g["detectors"].add(f.get("detector") or "")
        g["source_files"].add(f.get("_source_file") or "")
        conf = f.get("confidence", "")
        if not isinstance(conf, str):
            conf = ""
        conf_key = conf.replace("-", "_")
        if conf_key in g["by_confidence"]:
            g["by_confidence"][conf_key] += 1
        elif conf in g["deep_review_confidence"]:
            g["deep_review_confidence"][conf] += 1

    rows = []
    for (rid, sev), g in groups.items():
        rows.append({
            "rule_id": rid,
            "severity": sev,
            "count": g["count"],
            "detectors": sorted(x for x in g["detectors"] if x),
            "sources": sorted(x for x in g["source_files"] if x),
            "examples": g["examples"],
            "by_confidence": dict(g["by_confidence"]),
            "deep_review_confidence": dict(g["deep_review_confidence"]),
        })
    rows.sort(key=lambda r: (_SEV_RANK.get(r["severity"], 99), -r["count"], r["rule_id"]))
    return rows


def _print_table(rows: list[dict], top: int | None) -> None:
    if not rows:
        print("# No findings.")
        return
    print(f"# {len(rows)} rule groups across "
          f"{sum(r['count'] for r in rows)} findings")
    print(f"{'rule_id':<21} {'severity':<9} {'count':>5}  {'det':>4} {'heu':>4} {'ds':>3} {'dr':>4}  example")
    print("-" * 105)
    shown = rows[:top] if top else rows
    for r in shown:
        bc = r.get("by_confidence", {})
        det = bc.get("deterministic", 0)
        heu = bc.get("heuristic", 0)
        ds = bc.get("datasheet_backed", 0)
        dr = sum(r.get("deep_review_confidence", {}).values())
        rule_id = r['rule_id']
        if "deep_review.json" in r.get("sources", []):
            rule_id = f"dr:{rule_id}"
        ex = r["examples"][0][:50] if r["examples"] else ""
        print(f"{rule_id:<21} {r['severity']:<9} {r['count']:>5}  {det:>4} {heu:>4} {ds:>3} {dr:>4}  {ex}")
    if top and len(rows) > top:
        print(f"# …({len(rows) - top} more groups omitted — use --top 0 to show all)")


def _aggregate_by_confidence(findings: list[dict]) -> list[dict]:
    """Group findings by confidence level."""
    buckets: dict[str, dict] = {}
    for f in findings:
        conf = f.get("confidence", "(unknown)")
        if conf not in buckets:
            buckets[conf] = {"confidence": conf, "count": 0,
                             "top_rules": defaultdict(int),
                             "severities": {"error": 0, "warning": 0, "info": 0}}
        b = buckets[conf]
        b["count"] += 1
        rid = f.get("rule_id") or "(unknown)"
        b["top_rules"][rid] += 1
        sev_norm = _norm(f.get("severity", "info"))
        b["severities"][sev_norm] = b["severities"].get(sev_norm, 0) + 1

    rows = []
    for conf, b in sorted(buckets.items(), key=lambda x: -x[1]["count"]):
        top_rules = sorted(b["top_rules"].items(), key=lambda x: -x[1])[:3]
        rows.append({
            "confidence": conf,
            "count": b["count"],
            "severities": b["severities"],
            "top_rules": [{"rule_id": r, "count": c} for r, c in top_rules],
        })
    return rows


def _print_confidence_table(rows: list[dict]) -> None:
    if not rows:
        print("# No findings.")
        return
    total = sum(r["count"] for r in rows)
    print(f"# {total} findings by confidence level")
    print(f"{'confidence':<18} {'count':>5} {'pct':>5}  {'error':>5} {'warn':>4} {'info':>4}  top rules")
    print("-" * 90)
    for r in rows:
        pct = round(100 * r["count"] / total) if total else 0
        s = r["severities"]
        top = ", ".join(f"{t['rule_id']}({t['count']})" for t in r["top_rules"])
        print(f"{r['confidence']:<18} {r['count']:>5} {pct:>4}%  "
              f"{s.get('error',0):>5} {s.get('warning',0):>4} {s.get('info',0):>4}  {top}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("analysis_dir", help="Path to the analysis/ directory")
    ap.add_argument("--top", type=int, default=20,
                    help="Show only the top N rule groups (0 = all). "
                         "Default 20.")
    ap.add_argument("--severity",
                    help=("Filter to a single severity bucket. Accepts any "
                          "of: high/critical/error (all → error), "
                          "warning/medium/warn (→ warning), info. "
                          "Raises if the value is unrecognised."))
    ap.add_argument("--confidence",
                    help=("Filter to a single confidence level. "
                          "Accepts: deterministic, heuristic, "
                          "datasheet-backed (or datasheet_backed). "
                          "Combines with --severity / "
                          "--evidence-source via AND."))
    ap.add_argument("--evidence-source",
                    help=("Filter to a single evidence_source. "
                          "Accepts: datasheet, topology, heuristic_rule, "
                          "symbol_footprint, bom, geometry, api_lookup. "
                          "Combines with --severity / --confidence via AND."))
    ap.add_argument("--run",
                    help="Run ID override (defaults to manifest.current).")
    ap.add_argument("--json", action="store_true",
                    help="Emit the aggregated table as JSON instead of text.")
    ap.add_argument("--by-confidence", action="store_true",
                    help="Group findings by confidence level instead of rule_id.")
    add_only_deterministic_arg(ap, consumer=True)
    ap.add_argument("--no-deep-review", action="store_true",
                    help="Exclude analysis/deep_review.json from the summary.")
    args = ap.parse_args(argv)

    run_dir, run_id, manifest_version = _resolve_run_dir(args.analysis_dir, args.run)
    findings, assessments_by_rule = _collect(run_dir, only_deterministic=args.only_deterministic)

    deep_review_counts = None
    if not args.no_deep_review:
        dr_path = os.path.join(args.analysis_dir, "deep_review.json")
        if os.path.isfile(dr_path):
            try:
                with open(dr_path, "r", encoding="utf-8") as f:
                    dr = json.load(f)
            except (OSError, ValueError, RecursionError) as e:
                print(f"Warning: skipping unreadable {dr_path}: {e}", file=sys.stderr)
                dr = {}
            if not isinstance(dr, dict):
                print(f"Warning: skipping {dr_path}: not a JSON object", file=sys.stderr)
                dr = {}
            included = 0
            dr_findings = dr.get("findings")
            for finding in dr_findings if isinstance(dr_findings, list) else []:
                if not isinstance(finding, dict):
                    continue
                row = dict(finding)
                # deep_review findings group by category where detector
                # findings group by rule_id
                row["rule_id"] = row.get("category") or "(uncategorized)"
                row["_source_file"] = "deep_review.json"
                findings.append(row)
                included += 1
            deep_review_counts = {
                "included": included,
                "quarantined": len(dr.get("quarantined") or []),
            }

    findings = _filter_severity(findings, args.severity)
    findings = _filter_confidence(findings, args.confidence)
    findings = _filter_evidence_source(findings, args.evidence_source)
    assessment_total = sum(assessments_by_rule.values())
    if args.by_confidence:
        conf_rows = _aggregate_by_confidence(findings)
        if args.json:
            payload = {
                "schema": "summarize_findings/1",
                "run_dir": run_dir,
                "run_id": run_id,
                "manifest_version": manifest_version,
                "mode": "by_confidence",
                "rows": conf_rows,
                "assessments_by_rule_id": assessments_by_rule,
                "assessment_total": assessment_total,
            }
            json.dump(payload, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            print(f"# Run: {run_dir}")
            _print_confidence_table(conf_rows)
            _print_assessments_table(assessments_by_rule)
        return 0

    rows = _aggregate(findings)

    if args.json:
        severity_totals: dict[str, int] = {"error": 0, "warning": 0, "info": 0}
        for r in rows:
            severity_totals[r["severity"]] = (
                severity_totals.get(r["severity"], 0) + r["count"])
        confidence_totals: dict[str, int] = {}
        for r in rows:
            for k, v in r.get("by_confidence", {}).items():
                confidence_totals[k] = confidence_totals.get(k, 0) + v
        payload = {
            "schema": "summarize_findings/1",
            "run_dir": run_dir,
            "run_id": run_id,
            "manifest_version": manifest_version,
            "totals": {
                "findings": sum(r["count"] for r in rows),
                "rule_groups": len(rows),
                "by_severity": severity_totals,
                "by_confidence": confidence_totals,
            },
            "rows": rows,
            "assessments_by_rule_id": assessments_by_rule,
            "assessment_total": assessment_total,
        }
        if deep_review_counts is not None:
            payload["deep_review"] = deep_review_counts
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(f"# Run: {run_dir}")
        top = None if args.top == 0 else args.top
        _print_table(rows, top)
        _print_assessments_table(assessments_by_rule)
        if deep_review_counts is not None:
            q = deep_review_counts["quarantined"]
            if q:
                print(f"deep_review: {q} quarantined (unverified) "
                      "— see analysis/deep_review.json")
    return 0


if __name__ == "__main__":
    from kicad_core.cli import utf8_stdio
    utf8_stdio()
    sys.exit(main())
