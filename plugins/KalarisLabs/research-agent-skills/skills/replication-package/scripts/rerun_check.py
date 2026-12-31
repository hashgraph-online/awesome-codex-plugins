#!/usr/bin/env python3
"""Audit a replication package: README structure, listed files exist, and (optionally) a clean rerun.

Static checks (always):
  - README.md (or README.txt/.pdf name present) exists and has the template sections
  - a LICENSE file exists
  - a master script exists (main.*, master.*, run_all.*, run.*, Makefile)
  - every path named in the README "List of tables and programs" table exists in the package
Rerun (only with --run): copy the package to a temporary folder (without .git), run the command there with a
timeout, then compare produced files against reference outputs.

Usage:
    python rerun_check.py pkg/                                    # static checks only
    python rerun_check.py pkg/ --json report.json
    python rerun_check.py pkg/ --run "python code/main.py" --timeout 900 --expected-dir pkg/expected_outputs
    python rerun_check.py pkg/ --run "python code/main.py" --expected-dir ref/ --tol 1e-8 --compare-glob "output/*.csv"

--run is split with shlex and executed without a shell. Only run commands from a package you trust.

Exit codes: 0 = all checks pass (and the rerun matched, if requested); 1 = a check failed or outputs differ;
2 = bad arguments or unreadable package.
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCHEMA = "rerun_check/1"
# Section headings of the Social Science Data Editors template README (see references/facts.yaml).
SECTIONS = {
    "overview": r"overview",
    "data availability": r"data availability",
    "dataset list": r"dataset list|data list|list of data",
    "computational requirements": r"computational requirements|software requirements",
    "description of programs": r"description of programs|programs/code|description of code",
    "instructions to replicators": r"instructions to replicators|instructions for replicat|how to replicate|instructions",
    "list of tables and programs": r"list of tables|tables and programs|figures and tables",
}
MASTER_RE = re.compile(r"^(main|master|run_all|runall|run|replicate|makefile)(\.[a-z0-9]+)?$", re.I)
SKIP = {".git", "__pycache__", ".venv", "node_modules"}
PATH_RE = re.compile(r"`([^`\s]+\.[A-Za-z0-9]{1,6})`|\b((?:[\w.-]+/)+[\w.-]+\.[A-Za-z0-9]{1,6})\b")


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_readme(pkg: Path) -> Path | None:
    for name in ("README.md", "README.txt", "README", "readme.md", "README.pdf"):
        if (pkg / name).is_file():
            return pkg / name
    return None


def sections_present(text: str) -> dict[str, bool]:
    heads = [m.group(1).strip().lower() for m in re.finditer(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", text, re.M)]
    return {name: any(re.search(pat, h) for h in heads) for name, pat in SECTIONS.items()}


def listed_paths(text: str) -> list[str]:
    """Paths named in the README section 'List of tables and programs' (table rows or bullets)."""
    m = re.search(r"^\s{0,3}#{1,6}\s+.*(?:list of tables|tables and programs).*$", text, re.I | re.M)
    if not m:
        return []
    rest = text[m.end():]
    nxt = re.search(r"^\s{0,3}#{1,6}\s+", rest, re.M)
    block = rest[: nxt.start()] if nxt else rest
    found = []
    for g in PATH_RE.findall(block):
        p = (g[0] or g[1]).strip("`")
        if p not in found:
            found.append(p)
    return found


def static_checks(pkg: Path) -> tuple[list[dict], dict]:
    findings: list[dict] = []
    info: dict = {}

    def add(level: str, code: str, msg: str) -> None:
        findings.append({"level": level, "code": code, "message": msg})

    readme = find_readme(pkg)
    info["readme"] = readme.name if readme else None
    if not readme:
        add("error", "no-readme", "no README.md/README.txt at the package root")
    elif readme.suffix.lower() == ".pdf":
        add("warning", "readme-pdf", "README is a PDF; sections and listed files cannot be checked, provide README.md too")
    else:
        text = readme.read_text(encoding="utf-8", errors="replace")
        present = sections_present(text)
        info["sections"] = present
        for name, ok in present.items():
            if not ok:
                add("error", "missing-section", f"README has no heading for: {name}")
        listed = listed_paths(text)
        info["listed_paths"] = listed
        if present.get("list of tables and programs") and not listed:
            add("warning", "no-listed-files", "the 'List of tables and programs' section names no file paths")
        root = pkg.resolve()
        for rel in listed:
            if Path(rel).is_absolute() or ".." in Path(rel).parts or not (root / rel).resolve().is_relative_to(root):
                add("error", "listed-file-outside-package", f"README lists {rel}, which is outside the package folder")
            elif not (pkg / rel).exists():
                add("error", "listed-file-missing", f"README lists {rel} but it is not in the package")
        for link in outside_symlinks(pkg):
            add("error", "symlink-outside-package", f"{link} is a symbolic link to a path outside the package")
    if not any(p.is_file() and p.name.upper().startswith(("LICENSE", "LICENCE", "COPYING")) for p in pkg.iterdir()):
        add("error", "no-license", "no LICENSE file at the package root")
    masters = sorted(p.name for p in pkg.iterdir() if p.is_file() and MASTER_RE.match(p.name))
    masters += sorted(f"{d.name}/{p.name}" for d in pkg.iterdir() if d.is_dir() and d.name not in SKIP
                      for p in d.iterdir() if p.is_file() and MASTER_RE.match(p.name))
    info["master_scripts"] = masters
    if not masters:
        add("error", "no-master-script", "no master script (main.*, master.*, run_all.*, run.*, Makefile)")
    return findings, info


def numeric_csv_equal(a: Path, b: Path, tol: float) -> bool:
    try:
        ra = list(csv.reader(a.read_text(encoding="utf-8", errors="replace").splitlines()))
        rb = list(csv.reader(b.read_text(encoding="utf-8", errors="replace").splitlines()))
    except OSError:
        return False
    if len(ra) != len(rb):
        return False
    for x, y in zip(ra, rb):
        if len(x) != len(y):
            return False
        for u, v in zip(x, y):
            if u == v:
                continue
            try:
                fu, fv = float(u), float(v)
            except ValueError:
                return False
            if not math.isclose(fu, fv, rel_tol=tol, abs_tol=tol):
                return False
    return True


def outside_symlinks(pkg: Path) -> list[str]:
    """Relative paths of symlinks in the package whose target resolves outside the package folder."""
    root, bad = pkg.resolve(), []
    for dirpath, dirnames, filenames in os.walk(pkg):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for name in [*dirnames, *filenames]:
            p = Path(dirpath) / name
            if p.is_symlink() and not p.resolve().is_relative_to(root):
                bad.append(p.relative_to(pkg).as_posix())
    return sorted(bad)


def copy_package(pkg: Path, dest: Path) -> None:
    """Copy the package into `dest` without ever dereferencing a link that leaves the package."""
    bad = outside_symlinks(pkg)
    if bad:
        raise ValueError(f"symbolic links point outside the package: {', '.join(bad)}")
    shutil.copytree(pkg, dest, ignore=shutil.ignore_patterns(*SKIP), symlinks=True)
    # A link that resolved inside the source may escape after relocation (for example, an absolute link).
    # Validate the copied tree before touching outputs or starting the rerun command.
    bad = outside_symlinks(dest)
    if bad:
        raise ValueError(f"copied symbolic links point outside the package: {', '.join(bad)}")


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill the command and every process it started."""
    if os.name == "posix":
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            proc.kill()
    else:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        proc.kill()


def run_command(argv: list[str], cwd: Path, timeout: float) -> subprocess.CompletedProcess:
    """subprocess.run with a timeout that also stops child processes (own process group / session)."""
    kwargs: dict = {"start_new_session": True} if os.name == "posix" else {
        "creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
    proc = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            encoding="utf-8", errors="replace", **kwargs)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        raise
    return subprocess.CompletedProcess(argv, proc.returncode, out, err)


def rerun(pkg: Path, command: str, timeout: float, expected: Path | None, tol: float, patterns: list[str]) -> dict:
    res: dict = {"command": command, "status": None, "exit_code": None, "seconds": None, "comparisons": []}
    argv = shlex.split(command, posix=(sys.platform != "win32"))
    argv = [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "\"'" else t for t in argv]  # Windows keeps quotes
    if not argv:
        raise ValueError("empty --run command")
    with tempfile.TemporaryDirectory(prefix="rerun_") as tmp:
        work = Path(tmp) / "pkg"
        copy_package(pkg, work)
        if expected is not None:
            # Old outputs must not count as rebuilt: remove every reference path from the copy so the command has to
            # recreate it (a command that does nothing then shows up as "missing").
            for ref in expected.rglob("*"):
                rel = ref.relative_to(expected).as_posix()
                if ref.is_file() and (not patterns or any(fnmatch.fnmatch(rel, pat) for pat in patterns)):
                    stale = work / rel
                    if stale.is_file() or stale.is_symlink():
                        stale.unlink()
        t0 = time.monotonic()
        try:
            proc = run_command(argv, work, timeout)
            res.update(exit_code=proc.returncode, status="ok" if proc.returncode == 0 else "command_failed",
                       stderr_tail=proc.stderr.strip().splitlines()[-10:], stdout_tail=proc.stdout.strip().splitlines()[-5:])
        except subprocess.TimeoutExpired:
            res["status"] = "timeout"
        except OSError as exc:
            res.update(status="cannot_start", error=str(exc))
        res["seconds"] = round(time.monotonic() - t0, 2)
        if expected is not None and res["status"] == "ok":
            for ref in sorted(p for p in expected.rglob("*") if p.is_file()):
                rel = ref.relative_to(expected).as_posix()
                if patterns and not any(fnmatch.fnmatch(rel, pat) for pat in patterns):
                    continue
                got = work / rel
                if not got.is_file():
                    res["comparisons"].append({"path": rel, "result": "missing"})
                elif sha256(got) == sha256(ref):
                    res["comparisons"].append({"path": rel, "result": "identical"})
                elif ref.suffix.lower() == ".csv" and numeric_csv_equal(got, ref, tol):
                    res["comparisons"].append({"path": rel, "result": "within_tolerance"})
                else:
                    res["comparisons"].append({"path": rel, "result": "different"})
    res["matched"] = res["status"] == "ok" and all(c["result"] in ("identical", "within_tolerance")
                                                    for c in res["comparisons"])
    if expected is not None and res["status"] == "ok" and not res["comparisons"]:
        res["matched"] = False
        res["status"] = "no_reference_files"
    return res


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("package", help="replication package root folder")
    ap.add_argument("--run", help="command that regenerates the results, run inside a temporary copy")
    ap.add_argument("--timeout", type=float, default=1800, help="seconds before the rerun is killed (default 1800)")
    ap.add_argument("--expected-dir", help="folder of reference outputs, paths relative to the package root")
    ap.add_argument("--compare-glob", action="append", default=[], help="only compare reference files matching this glob")
    ap.add_argument("--tol", type=float, default=1e-9, help="relative/absolute tolerance for numeric CSV cells")
    ap.add_argument("--json", help="write the JSON report to this path, or - for stdout")
    args = ap.parse_args(argv)
    pkg = Path(args.package)
    if not pkg.is_dir():
        print(f"package folder not found: {pkg}", file=sys.stderr)
        return 2
    if args.expected_dir and not Path(args.expected_dir).is_dir():
        print(f"expected-dir not found: {args.expected_dir}", file=sys.stderr)
        return 2
    if args.expected_dir and not args.run:
        print("--expected-dir needs --run", file=sys.stderr)
        return 2
    findings, info = static_checks(pkg.resolve())
    report: dict = {"schema": SCHEMA, "package": str(pkg.resolve()), "static": info, "findings": findings, "rerun": None}
    ok = not any(f["level"] == "error" for f in findings)
    if args.run:
        try:
            report["rerun"] = rerun(pkg.resolve(), args.run, args.timeout,
                                    Path(args.expected_dir).resolve() if args.expected_dir else None, args.tol,
                                    args.compare_glob)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        r = report["rerun"]
        ok = ok and r["status"] == "ok" and (args.expected_dir is None or r["matched"])
    report["ok"] = ok
    if args.json == "-":
        print(json.dumps(report, indent=2))
    else:
        if args.json:
            Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"ok={ok} readme={info['readme']} masters={info['master_scripts']}")
        for f in findings:
            print(f"  [{f['level']}] {f['code']}: {f['message']}")
        if report["rerun"]:
            r = report["rerun"]
            print(f"  rerun: {r['status']} exit={r['exit_code']} {r['seconds']}s")
            for c in r["comparisons"]:
                if c["result"] not in ("identical", "within_tolerance"):
                    print(f"    {c['result']}: {c['path']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
