#!/usr/bin/env python3
"""Static audit of Lean 4 sources for proof escape hatches.

Finds `sorry`, `admit`, `axiom`, `native_decide`, `unsafe`, `implemented_by`, `extern`,
`trustEvalAsAxioms` and `#exit`, ignoring comments and string literals. Optionally writes a Lean
file of `#print axioms` commands for every theorem/lemma so build_gate.py can check the kernel's view.

Exit codes: 0 = no blocking finding, 1 = blocking finding, 2 = usage/input error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# kind -> (regex on comment/string-stripped code, blocking)
PATTERNS = {
    "sorry": (re.compile(r"(?<![\w'.])sorry(?![\w'])"), True),
    "admit": (re.compile(r"(?<![\w'.])admit(?![\w'])"), True),
    "axiom": (re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*axiom\s"), True),
    "native_decide": (re.compile(r"(?<![\w'.])native_decide(?![\w'])"), True),
    "trustEvalAsAxioms": (re.compile(r"trustEvalAsAxioms"), True),
    "exit": (re.compile(r"(?m)^\s*#exit\b"), True),
    "unsafe": (re.compile(r"(?<![\w'.])unsafe(?![\w'])"), False),
    "implemented_by": (re.compile(r"implemented_by|@\[extern"), False),
    "opaque": (re.compile(r"(?m)^\s*(?:(?:private|protected|noncomputable)\s+)*opaque\s"), False),
}
DECL = re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*"
                  r"(?:theorem|lemma)\s+([^\s:({\[]+)")
NAMESPACE = re.compile(r"(?m)^\s*(namespace|end)\b\s*([\w.']*)")


def strip_code(text: str) -> str:
    """Blank out comments and string literals, preserving line numbers and length."""
    out, i, n = [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth += 1
                    j += 2
                elif text.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            out.append("".join(ch if ch == "\n" else " " for ch in text[i:j]))
            i = j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            out.append("".join(ch if ch == "\n" else " " for ch in text[i:j]))
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def audit_text(text: str, path: str = "<text>") -> list[dict]:
    code = strip_code(text)
    findings = []
    for kind, (rx, blocking) in PATTERNS.items():
        for m in rx.finditer(code):
            line = code.count("\n", 0, m.start()) + 1
            findings.append({"file": path, "line": line, "kind": kind, "blocking": blocking,
                             "text": text.splitlines()[line - 1].strip()[:160]})
    return sorted(findings, key=lambda f: (f["file"], f["line"]))


def theorem_names(text: str) -> list[str]:
    """Fully qualified names of theorems/lemmas, tracking namespace/end blocks."""
    code, stack, names = strip_code(text), [], []
    events = [(m.start(), "ns", m) for m in NAMESPACE.finditer(code)]
    events += [(m.start(), "decl", m) for m in DECL.finditer(code)]
    for _, kind, m in sorted(events, key=lambda e: e[0]):
        if kind == "ns":
            if m.group(1) == "namespace":
                stack.append(m.group(2))
            elif stack:
                stack.pop()
        else:
            nm = m.group(1)
            if nm.startswith("_root_."):
                names.append(nm[7:])
            else:
                names.append(".".join([s for s in stack if s] + [nm]))
    return names


def collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            files += sorted(f for f in p.rglob("*.lean") if ".lake" not in f.parts)
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(str(p))
    return files


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help=".lean files or directories (.lake is skipped)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--allow", default="", help="comma list of kinds to downgrade to non-blocking, e.g. unsafe")
    ap.add_argument("--axioms-file", help="write a Lean file of `#print axioms` lines for every theorem")
    ap.add_argument("--import-module", action="append", default=[],
                    help="module to import in --axioms-file (repeatable), e.g. MyProject.Main")
    args = ap.parse_args(argv)
    allow = {k for k in args.allow.split(",") if k}
    bad = allow - set(PATTERNS)
    if bad:
        print(f"unknown kinds in --allow: {sorted(bad)}; valid: {sorted(PATTERNS)}", file=sys.stderr)
        return 2
    try:
        files = collect(args.paths)
    except FileNotFoundError as e:
        print(f"not found: {e}", file=sys.stderr)
        return 2
    if not files:
        print("no .lean files found", file=sys.stderr)
        return 2
    findings, names = [], []
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        for item in audit_text(text, str(f)):
            if item["kind"] in allow:
                item["blocking"] = False
            findings.append(item)
        names += theorem_names(text)
    blocking = [f for f in findings if f["blocking"]]
    if args.axioms_file:
        lines = [f"import {m}" for m in args.import_module] + [f"#print axioms {n}" for n in names]
        Path(args.axioms_file).write_text("\n".join(lines) + "\n", encoding="utf-8")
    result = {"files": len(files), "theorems": len(names), "findings": findings,
              "blocking": len(blocking), "status": "fail" if blocking else "pass"}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for f in findings:
            tag = "BLOCK" if f["blocking"] else "note "
            print(f"{tag} {f['file']}:{f['line']} {f['kind']}: {f['text']}")
        print(f"{result['status'].upper()}: {len(files)} files, {len(names)} theorems, {len(blocking)} blocking")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
