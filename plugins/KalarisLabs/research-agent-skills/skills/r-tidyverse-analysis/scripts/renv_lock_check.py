#!/usr/bin/env python3
"""Check an renv.lock file without needing R: R version, packages, sources, required packages.

Usage:
    python renv_lock_check.py renv.lock
    python renv_lock_check.py renv.lock --require dplyr,tidyr,modelsummary --expect-r 4.6 --json

Example output (--json, abridged):
    {"r_version": "4.6.2", "packages": 41, "findings": [{"level": "error", "code": "missing-package",
     "message": "required package not in lockfile: marginaleffects"}], "ok": false}

Exit codes: 0 = no errors; 1 = at least one error finding; 2 = file missing or not valid JSON.
Warnings (local/unknown sources, no repositories) never change the exit code on their own.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

NON_REPRO_SOURCES = {"local", "unknown"}


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def check(lock: dict, require: list[str], expect_r: str | None) -> dict:
    findings: list[dict] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    r_block = lock.get("R") if isinstance(lock.get("R"), dict) else {}
    r_ver = r_block.get("Version")
    if not r_ver:
        add("error", "no-r-version", "lockfile has no R.Version; regenerate with renv::snapshot()")
    elif expect_r and not (r_ver == expect_r or r_ver.startswith(expect_r.rstrip(".") + ".")):
        add("error", "r-version-mismatch", f"lockfile records R {r_ver}, expected {expect_r}")
    repos = r_block.get("Repositories") or []
    if not repos:
        add("warning", "no-repositories", "no R.Repositories recorded; restore may use a different CRAN mirror")

    pkgs = lock.get("Packages")
    if not isinstance(pkgs, dict):
        add("error", "no-packages", "lockfile has no Packages object")
        pkgs = {}
    for name, rec in sorted(pkgs.items()):
        if not isinstance(rec, dict) or not rec.get("Version"):
            add("error", "no-version", f"package {name} has no Version")
            continue
        src = str(rec.get("Source", "")).lower()
        if src in NON_REPRO_SOURCES:
            add("warning", "non-reproducible-source",
                f"{name} {rec['Version']} has Source={rec.get('Source')}; others cannot reinstall it")
    lower = {k.lower(): k for k in pkgs}
    for req in require:
        if req.lower() not in lower:
            add("error", "missing-package", f"required package not in lockfile: {req}")

    return {"r_version": r_ver, "repositories": [r.get("URL") for r in repos if isinstance(r, dict)],
            "packages": len(pkgs),
            "versions": {k: v.get("Version") for k, v in sorted(pkgs.items()) if isinstance(v, dict)},
            "findings": findings, "ok": not any(f["level"] == "error" for f in findings)}


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("lockfile", help="path to renv.lock")
    ap.add_argument("--require", default="", help="comma-separated packages that must be locked")
    ap.add_argument("--expect-r", help="R version prefix the lockfile must record, e.g. 4.6 or 4.6.2")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    args = ap.parse_args(argv)
    path = Path(args.lockfile)
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"lockfile not found: {path}", file=sys.stderr)
        return 2
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"not a valid renv.lock (JSON): {exc}", file=sys.stderr)
        return 2
    if not isinstance(lock, dict):
        print("not a valid renv.lock: top level is not an object", file=sys.stderr)
        return 2
    rep = check(lock, [p.strip() for p in args.require.split(",") if p.strip()], args.expect_r)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"R {rep['r_version']} | {rep['packages']} packages | ok={rep['ok']}")
        for f in rep["findings"]:
            print(f"  [{f['level']}] {f['code']}: {f['message']}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
