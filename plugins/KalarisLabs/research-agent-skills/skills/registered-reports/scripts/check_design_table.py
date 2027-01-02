#!/usr/bin/env python3
"""Validate a registered-report study design table (question -> hypothesis -> test -> interpretation).

The design table links each research question to its hypothesis, sampling plan, analysis
plan, the rationale for the test's sensitivity, the interpretation of each possible
outcome, and the theory that could be shown wrong. This script checks the table's
structure and catches the mistakes that most often get Stage 1 protocols sent back.
It cannot judge whether the science is sound.

Input: CSV with a header row, or JSON (a list of row objects). Column names are matched
case-insensitively; accepted names:
    id, question, hypothesis, sampling_plan, analysis_plan, rationale (or sensitivity_rationale),
    interpretation, theory, results (Stage 2 only)

Usage:
    python check_design_table.py design.csv --json
    python check_design_table.py design.csv --estimation --json           # no hypotheses
    python check_design_table.py design.csv --non-inferential --json      # no statistical sampling plan
    python check_design_table.py stage2.csv --stage 2 --stage1 approved.csv --manuscript stage2.md --json

Exit codes: 0 = no errors (warnings allowed unless --strict), 1 = errors found,
2 = usage or input error. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

ALIASES = {
    "id": "id", "row": "id", "question": "question", "research question": "question",
    "hypothesis": "hypothesis", "hypotheses": "hypothesis",
    "sampling plan": "sampling_plan", "sampling_plan": "sampling_plan",
    "analysis plan": "analysis_plan", "analysis_plan": "analysis_plan",
    "rationale": "rationale", "sensitivity_rationale": "rationale",
    "rationale for deciding the sensitivity of the test for confirming or disconfirming the hypothesis": "rationale",
    "interpretation": "interpretation", "interpretation given different outcomes": "interpretation",
    "theory": "theory", "theory that could be shown wrong by the outcomes": "theory",
    "results": "results",
}
DIRECTION = re.compile(r"\b(higher|lower|greater|less|more|fewer|larger|smaller|increase[sd]?|decrease[sd]?|"
                       r"above|below|within|between|positive(ly)?|negative(ly)?|faster|slower|exceed[s]?|equivalen\w*|no (meaningful )?difference|"
                       r"at least|at most|correlat\w+ (positively|negatively))\b|[<>≤≥]", re.IGNORECASE)
VAGUE = re.compile(r"\b(affect|influence|impact|be related to|differ(ently)?|play a role|be associated with)\b",
                   re.IGNORECASE)
SAMPLING_METHOD = re.compile(r"\b(power|alpha|α|bayes factor|bfda|rope|precision|equivalence|sesoi|"
                             r"smallest effect|credible interval|confidence interval|sequential)\b", re.IGNORECASE)
SUPPORT = re.compile(r"\b(support\w*|confirm\w*|consistent with)\b", re.IGNORECASE)
NONSUPPORT = re.compile(r"\b(not support\w*|disconfirm\w*|falsif\w*|refut\w*|inconclusive|contradict\w*|"
                        r"no evidence|evidence (of|for) absence|otherwise|fail\w* to)\b", re.IGNORECASE)
TEST_WORDS = re.compile(r"\b(test|t-test|anova|regression|model|bayes|correlation|chi|wilcoxon|mann|tost|"
                        r"equivalence|estimate|meta-analy\w*|mixed|glm|lmm|thematic|coding|analysis|ci|"
                        r"confidence interval|credible interval|proportion|interval)\b", re.IGNORECASE)


def load_rows(path: Path) -> list[dict]:
    """Read CSV or JSON rows and map column names to canonical keys."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("rows", [])
        if not isinstance(data, list):
            raise ValueError("JSON must be a list of rows or {\"rows\": [...]}")
        raw_rows = data
    else:
        raw_rows = list(csv.DictReader(text.splitlines()))
    rows = []
    for raw in raw_rows:
        if not isinstance(raw, dict):
            raise ValueError("each row must be an object")
        row = {}
        for key, value in raw.items():
            canon = ALIASES.get(str(key or "").strip().lower().replace("-", " ").rstrip(":"))
            if canon is None:
                canon = ALIASES.get(str(key or "").strip().lower())
            if canon:
                row[canon] = "" if value is None else str(value).strip()
        rows.append(row)
    if not rows:
        raise ValueError("design table has no rows")
    return rows


def norm(text: str) -> str:
    """Normalize text for Stage 1 vs Stage 2 comparison (whitespace and case only)."""
    return re.sub(r"\s+", " ", text or "").strip().lower()


def check(rows: list[dict], *, estimation: bool, non_inferential: bool, stage: int,
          stage1: list[dict] | None, manuscript: str | None) -> list[dict]:
    """Return findings (each with severity error or warning)."""
    findings: list[dict] = []

    def add(sev: str, code: str, row: int | None, msg: str) -> None:
        findings.append({"severity": sev, "code": code, "row": row, "message": msg})

    required = ["question", "analysis_plan", "interpretation"]
    if not estimation:
        required += ["hypothesis"]
    if not non_inferential and not estimation:
        required += ["sampling_plan", "rationale"]
    if stage == 2:
        required += ["results"]
    present = set().union(*(r.keys() for r in rows))
    for col in required:
        if col not in present:
            add("error", "missing-column", None, f"column '{col}' is required for this design")
    if "theory" not in present:
        add("warning", "no-theory-column", None,
            "no 'theory that could be shown wrong' column; add it if the study tests a theory")

    ids = [r.get("id", "") for r in rows]
    seen = set()
    for i, rid in enumerate(ids, 1):
        if rid and rid in seen:
            add("error", "duplicate-id", i, f"row id '{rid}' is used twice")
        seen.add(rid)

    for i, r in enumerate(rows, 1):
        for col in required:
            if col in present and not r.get(col):
                add("error", "empty-cell", i, f"'{col}' is empty")
        hyp = r.get("hypothesis", "")
        if hyp and not estimation:
            if not DIRECTION.search(hyp):
                add("error", "no-direction", i,
                    "hypothesis states no direction or bound (e.g. 'higher than', 'equivalent within ±d')")
            elif VAGUE.search(hyp) and not re.search(r"\d", hyp):
                add("warning", "vague-hypothesis", i,
                    "hypothesis uses a vague verb and no number; name the variable, direction and effect size")
        samp = r.get("sampling_plan", "")
        if samp and not non_inferential:
            if not re.search(r"\d", samp):
                add("error", "sampling-no-number", i, "sampling plan gives no sample size or numeric target")
            if not SAMPLING_METHOD.search(samp):
                add("warning", "sampling-no-method", i,
                    "sampling plan names no method (power analysis, BFDA, ROPE, precision, sequential design)")
        ana = r.get("analysis_plan", "")
        if ana and not TEST_WORDS.search(ana):
            add("warning", "analysis-no-test", i, "analysis plan does not name a test or model")
        interp = r.get("interpretation", "")
        if interp and not estimation:
            if not (SUPPORT.search(interp) and NONSUPPORT.search(interp)):
                add("error", "one-sided-interpretation", i,
                    "interpretation must say what each outcome means: support AND non-support/inconclusive")
        rat = r.get("rationale", "")
        if rat and not re.search(r"\d|sesoi|smallest effect|prior|meta-analy|pilot", rat, re.IGNORECASE):
            add("warning", "rationale-unsourced", i,
                "sensitivity rationale gives no effect size or source (pilot, meta-analysis, SESOI)")

    if stage == 2 and stage1 is not None:
        frozen = ["question", "hypothesis", "sampling_plan", "analysis_plan"]
        if len(stage1) != len(rows):
            add("error", "row-count-changed", None,
                f"Stage 1 table has {len(stage1)} rows, Stage 2 has {len(rows)}")
        for i, (a, b) in enumerate(zip(stage1, rows), 1):
            for col in frozen:
                if col in a and norm(a.get(col, "")) != norm(b.get(col, "")):
                    add("error", "changed-after-ipa", i,
                        f"'{col}' differs from the approved Stage 1 table; report it as a deviation instead")

    if manuscript is not None:
        for i, rid in enumerate(ids, 1):
            if rid and not re.search(rf"(?<![A-Za-z0-9]){re.escape(rid)}(?![A-Za-z0-9])", manuscript):
                add("error", "id-not-in-manuscript", i, f"row id '{rid}' never appears in the manuscript")
        if stage == 2 and re.search(r"exploratory|unregistered|post[- ]hoc", manuscript, re.IGNORECASE) is None:
            add("warning", "no-exploratory-label", None,
                "no 'Exploratory' or 'Unregistered analyses' label found; add one if any unplanned analysis is reported")
    elif not any(ids):
        add("warning", "no-ids", None, "rows have no ids (Q1/H1...); ids let the manuscript cite each row")
    return findings


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("table", help="design table (.csv or .json)")
    ap.add_argument("--stage", type=int, choices=(1, 2), default=1)
    ap.add_argument("--stage1", help="approved Stage 1 table, for Stage 2 drift checks")
    ap.add_argument("--manuscript", help="Markdown manuscript; every row id must appear in it")
    ap.add_argument("--estimation", action="store_true", help="study estimates quantities without hypotheses")
    ap.add_argument("--non-inferential", action="store_true", help="no inferential statistics (e.g. qualitative)")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--json", action="store_true", help="print the JSON report")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        path = Path(args.table)
        rows = load_rows(path)
        stage1 = load_rows(Path(args.stage1)) if args.stage1 else None
        manuscript = Path(args.manuscript).read_text(encoding="utf-8-sig") if args.manuscript else None
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.stage == 2 and stage1 is None:
        print("note: --stage 2 without --stage1 skips the Stage 1 drift check", file=sys.stderr)
    findings = check(rows, estimation=args.estimation, non_inferential=args.non_inferential,
                     stage=args.stage, stage1=stage1, manuscript=manuscript)
    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    failed = bool(errors) or (args.strict and bool(warnings))
    report = {"tool": "check_design_table", "status": "fail" if failed else "pass", "file": str(path),
              "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "rows": len(rows), "stage": args.stage,
              "errors": len(errors), "warnings": len(warnings), "findings": findings,
              "note": "Structural check only; it does not judge whether hypotheses, tests or sample sizes are sound."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {len(rows)} rows, {len(errors)} errors, {len(warnings)} warnings")
        for f in findings:
            where = f"row {f['row']}" if f["row"] else "table"
            print(f"  {f['severity']:7} {f['code']:26} {where}: {f['message']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
