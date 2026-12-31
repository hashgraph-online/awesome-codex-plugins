#!/usr/bin/env python3
"""Check an HCI (CHI-style) paper draft in Markdown or LaTeX-flattened text against length and rigor rules.

Counts main-text words the way CHI describes it (excluding references, figure and table captions and
appendices), classifies the paper as short / typical / long / excessive, checks the abstract length, and
looks for the elements reviewers expect: a stated contribution type, participant and ethics details,
positionality for qualitative work, limitations, and anonymization problems.

The length thresholds and abstract cap are arguments; the defaults are the CHI 2027 values in
references/facts.yaml (verified 2026-12-22). Re-check them at the venue's current call before use.

Usage:
    python hci_check.py paper.md --json
    python hci_check.py paper.md --qualitative --max-abstract 150 --short 5000 --excessive 12000 --json
    python hci_check.py paper.md --camera-ready          # skips anonymization checks

Exit codes: 0 = pass, 1 = check failed, 2 = usage/input error. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

CONTRIBUTIONS = ["artifact", "technique", "understanding users", "empirical", "system", "tool", "architecture",
                 "methodology", "theory", "argument", "validation", "replication", "innovation", "dataset", "survey"]
IDENTIFYING = [
    (re.compile(r"\bgithub\.com/(?!anonymous)\S+", re.I), "named GitHub URL"),
    (re.compile(r"\b(our|my) (previous|prior|earlier) (work|paper|study)\b[^.]*\[\d+\]", re.I), "self-citation in first person"),
    (re.compile(r"\bORCID\b|\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b"), "ORCID"),
    (re.compile(r"\bthis work was (supported|funded) by\b", re.I), "funding acknowledgement in the body"),
    (re.compile(r"^\s*acknowledg(e)?ments?\s*$", re.I | re.M), "Acknowledgments section"),
    (re.compile(r"\bIRB (approval )?(number|no\.?|#)\s*\S+", re.I), "IRB number"),
]


def strip_sections(text: str) -> tuple[str, str]:
    """Return (abstract, main text) where main excludes references, captions, appendices and code."""
    t = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    abstract = ""
    m = re.search(r"^#{1,3}\s*abstract\s*$(.*?)(?=^#{1,3}\s)", t, re.I | re.M | re.S)
    if m:
        abstract = m.group(1)
    for pat in (r"^#{1,3}\s*(references|bibliography)\s*$", r"^#{1,3}\s*appendi(x|ces)\b.*$"):
        m = re.search(pat, t, re.I | re.M)
        if m:
            t = t[: m.start()]
    t = re.sub(r"^\s*(figure|fig\.|table)\s*\d+[.:].*$", " ", t, flags=re.I | re.M)
    t = re.sub(r"^#{1,3}\s*abstract\s*$.*?(?=^#{1,3}\s)", " ", t, flags=re.I | re.M | re.S)
    t = re.sub(r"^#{1,6}\s+", "", t, flags=re.M)
    return abstract, t


def words(t: str) -> int:
    """Count words."""
    return len(re.findall(r"\b[\w'’-]+\b", t))


def check(text: str, qualitative: bool, max_abstract: int, short: int, excessive: int,
          camera_ready: bool) -> tuple[list[dict], dict]:
    """Return (findings, stats)."""
    out: list[dict] = []

    def add(sev: str, code: str, msg: str) -> None:
        out.append({"severity": sev, "code": code, "message": msg})

    abstract, main = strip_sections(text)
    n, na = words(main), words(abstract)
    klass = "short" if n < short else "excessive" if n > excessive else "typical-or-long"
    if not abstract:
        add("error", "no-abstract", "no '# Abstract' section found")
    elif na > max_abstract:
        add("error", "abstract-too-long", f"abstract has {na} words; limit {max_abstract}")
    if klass == "excessive":
        add("error", "excessive-length", f"main text has {n} words, above {excessive}; needs strong justification or cutting")
    low = text.lower()
    if not any(c in low for c in CONTRIBUTIONS):
        add("error", "no-contribution-type", "no contribution type named (artifact, understanding users, system, method, theory, argument, replication...)")
    if not re.search(r"^#{1,3}\s*(limitations?|threats to validity)", text, re.I | re.M) and "limitation" not in low:
        add("error", "no-limitations", "no Limitations discussion found")
    if re.search(r"\b(participants?|interviews?|survey|user study)\b", low):
        if not re.search(r"\b(irb|ethics (board|committee|review)|ethical approval|consent)\b", low):
            add("error", "no-ethics", "human participants mentioned but no ethics approval or consent statement")
        if not re.search(r"\b(n\s*=\s*\d+|\d+\s+participants|\bP\d+\b)", text):
            add("error", "no-participant-count", "participants mentioned but no count (N = or 'k participants')")
        if not re.search(r"\b(recruit\w*|sampl\w+)\b", low):
            add("warning", "no-recruitment", "recruitment or sampling method not described")
    if qualitative and not re.search(r"\bpositionality\b|\bour (backgrounds?|perspectives?|identities)\b|\bauthor(s)?'? (background|stance)", low):
        add("error", "no-positionality", "qualitative work should state authors' positionality")
    if qualitative and not re.search(r"\b(thematic|grounded theory|affinity|open coding|inductive|codebook|inter-?rater|reflexive)\b", low):
        add("warning", "no-analysis-method", "qualitative analysis method not named")
    if not camera_ready:
        for pat, label in IDENTIFYING:
            if pat.search(text):
                add("error", "anonymization", f"possible identifying content: {label}")
    for m in re.finditer(r"\[(TODO|TBD|INPUT NEEDED[^\]]*|UNVERIFIED[^\]]*)\]|\bTODO\b", text):
        add("error", "placeholder", f"placeholder left: {m.group(0)}")
    return out, {"main_words": n, "abstract_words": na, "length_class": klass}


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paper")
    ap.add_argument("--qualitative", action="store_true")
    ap.add_argument("--max-abstract", type=int, default=150)
    ap.add_argument("--short", type=int, default=5000)
    ap.add_argument("--excessive", type=int, default=12000)
    ap.add_argument("--camera-ready", action="store_true", help="skip anonymization checks")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        text = Path(args.paper).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        print(f"error: {args.paper} is not UTF-8; save it as UTF-8 and try again", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings, stats = check(text, args.qualitative, args.max_abstract, args.short, args.excessive, args.camera_ready)
    errors = [f for f in findings if f["severity"] == "error"]
    report = {"tool": "hci_check", "status": "fail" if errors else "pass", "file": args.paper, **stats,
              "errors": len(errors), "warnings": len(findings) - len(errors), "findings": findings,
              "note": "Heuristic text checks. Word counting differs by tool; submit using the venue's own counting rules. Quality of the contribution is not judged."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {stats['main_words']} main words ({stats['length_class']}), abstract {stats['abstract_words']}, {len(errors)} errors")
        for f in findings:
            print(f"  {f['severity']:7} {f['code']:22} {f['message']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
