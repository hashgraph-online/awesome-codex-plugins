#!/usr/bin/env python3
"""Build gate for a Lean 4 project: a proof only counts when all four checks pass.

1. `lake build` exits 0 and prints no `error:` and no "declaration uses `sorry`" (or 'sorry').
2. sorry_audit.py finds no blocking escape hatch in the sources.
3. `#print axioms` for every theorem lists only the standard axioms (propext, Classical.choice, Quot.sound).
4. (implicit) Lean and Lake exist; otherwise exit 2 with an install hint.

Use --build-log / --axioms-log to evaluate saved logs without Lean installed.
Exit codes: 0 = pass, 1 = check failed, 2 = usage error or Lean/Lake missing.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sorry_audit  # noqa: E402

STANDARD = {"propext", "Classical.choice", "Quot.sound"}
INSTALL_HINT = ("Lean 4 toolchain not found. Install elan from https://github.com/leanprover/elan "
                "(download a release or the installer script, read it, then run it), open a new shell, "
                "and check `lake --version`.")
# Lean 4.38 quotes it with backticks (declaration uses `sorry`); older releases used 'sorry'. Only warning
# lines count (Lake: "warning: F.lean:4:8: ...", lean: "F.lean:4:8: warning: ..."), not output that quotes it.
SORRY_WARN = re.compile(r"warning:.*declaration uses [`']?sorry[`']?")
ERROR_LINE = re.compile(r"(?m)^(?:.*?:\d+:\d+: )?error:|^error: ")
AXIOMS_LINE = re.compile(r"'([^']+)' depends on axioms:\s*\[([^\]]*)\]", re.S)
NO_AXIOMS = re.compile(r"'([^']+)' does not depend on any axioms")


def parse_build_log(log: str) -> dict:
    errors = [ln.strip() for ln in log.splitlines() if ERROR_LINE.search(ln)]
    sorries = [ln.strip() for ln in log.splitlines() if SORRY_WARN.search(ln)]
    return {"errors": errors[:20], "sorry_warnings": sorries[:20]}


def parse_axioms_log(log: str) -> dict:
    nonstd, seen = {}, 0
    for m in AXIOMS_LINE.finditer(log):
        seen += 1
        axioms = {a.strip() for a in m.group(2).replace("\n", " ").split(",") if a.strip()}
        extra = sorted(axioms - STANDARD)
        if extra:
            nonstd[m.group(1)] = extra
    seen += len(NO_AXIOMS.findall(log))
    return {"checked": seen, "nonstandard": nonstd}


def run(cmd: list[str], cwd: Path, timeout: int) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, f"timeout after {timeout}s: {' '.join(cmd)}"
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", help="directory containing lakefile and lean-toolchain")
    ap.add_argument("--import-module", action="append", default=[],
                    help="root module to import for the axiom check (repeatable), e.g. MyProject")
    ap.add_argument("--allow", default="", help="sorry_audit kinds to downgrade, e.g. unsafe")
    ap.add_argument("--timeout", type=int, default=1800, help="seconds per Lake command (default 1800)")
    ap.add_argument("--build-log", help="evaluate a saved `lake build` log instead of running it")
    ap.add_argument("--axioms-log", help="evaluate a saved axiom-check output instead of running it")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    proj = Path(args.project)
    if not proj.is_dir():
        print(f"not a directory: {proj}", file=sys.stderr)
        return 2
    offline = bool(args.build_log and args.axioms_log)
    if not offline and shutil.which("lake") is None:
        print(INSTALL_HINT, file=sys.stderr)
        return 2

    checks: dict[str, dict] = {}
    # 1. build
    if args.build_log:
        code, log = 0, Path(args.build_log).read_text(encoding="utf-8", errors="replace")
    else:
        code, log = run(["lake", "build"], proj, args.timeout)
    parsed = parse_build_log(log)
    checks["build"] = {"pass": code == 0 and not parsed["errors"] and not parsed["sorry_warnings"],
                       "exit_code": code, **parsed}
    # 2. static audit
    audit_args = [str(proj), "--json"]
    if args.allow:
        audit_args += ["--allow", args.allow]
    import tempfile
    axioms_file = (Path(tempfile.mkdtemp()) / "AxiomCheck.lean") if offline else proj / "AxiomCheck.lean"
    audit_args += ["--axioms-file", str(axioms_file)]
    for m in args.import_module:
        audit_args += ["--import-module", m]
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        arc = sorry_audit.main(audit_args)
    if arc == 2:
        print("sorry_audit could not run (no .lean files?)", file=sys.stderr)
        return 2
    audit = json.loads(buf.getvalue())
    checks["audit"] = {"pass": arc == 0, "blocking": audit["blocking"],
                       "findings": [f for f in audit["findings"] if f["blocking"]][:20]}
    # 3. axioms
    if args.axioms_log:
        alog = Path(args.axioms_log).read_text(encoding="utf-8", errors="replace")
    elif audit["theorems"] and args.import_module:
        acode, alog = run(["lake", "env", "lean", str(axioms_file)], proj, args.timeout)
        if acode != 0 and "depends on axioms" not in alog:
            alog += f"\n[lean exited {acode}]"
    else:
        alog = ""
    ax = parse_axioms_log(alog)
    if audit["theorems"] == 0:
        ax_ok, note = True, "no theorems found"
    elif not alog:
        ax_ok, note = False, "axiom check not run: pass --import-module ROOT or --axioms-log"
    else:
        ax_ok = not ax["nonstandard"] and ax["checked"] >= audit["theorems"]
        note = "" if ax_ok else "non-standard axioms or unchecked theorems"
    checks["axioms"] = {"pass": ax_ok, "theorems": audit["theorems"], "note": note, **ax}

    ok = all(c["pass"] for c in checks.values())
    if args.json:
        print(json.dumps({"status": "pass" if ok else "fail", "checks": checks}, indent=2))
    else:
        for name, c in checks.items():
            print(f"{name}: {'PASS' if c['pass'] else 'FAIL'}")
            for e in c.get("errors", [])[:5] + c.get("sorry_warnings", [])[:5]:
                print(f"  {e}")
            for f in c.get("findings", [])[:5]:
                print(f"  {f['file']}:{f['line']} {f['kind']}")
            if c.get("nonstandard"):
                print(f"  non-standard axioms: {c['nonstandard']}")
            if c.get("note"):
                print(f"  {c['note']}")
        print("GATE:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
