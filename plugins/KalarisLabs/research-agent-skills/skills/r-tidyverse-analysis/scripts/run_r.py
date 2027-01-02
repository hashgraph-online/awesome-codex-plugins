#!/usr/bin/env python3
"""Run an R script non-interactively with Rscript and record what happened as JSON.

This is the stable bridge that other skills call (meta-analysis, mixed-effects-models,
bayesian-workflow-stan, causal-inference-panel, replication-package). Interface "run_r/1"
is documented in references/run_r_interface.md; do not change field names without bumping it.

Usage:
    python run_r.py --check                                  # is Rscript available? which R version?
    python run_r.py analysis.R --project . --out-dir outputs --json outputs/run.json
    python run_r.py analysis.R --timeout 600 -- --input data/clean.csv   # args after -- go to R

Example result (abridged):
    {"schema": "run_r/1", "ok": true, "status": "ok", "exit_code": 0, "r_version": "4.6.2",
     "outputs": [{"path": "table1.csv", "bytes": 812, "sha256": "..."}], ...}

Exit codes: 0 = script ran and exited 0; 1 = R error or timeout; 2 = Rscript missing or bad input.
The R process gets RUN_R_OUT_DIR (absolute path of --out-dir); scripts should write every output there.
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

SCHEMA = "run_r/1"
TAIL = 40
INSTALL_HINT = ("Rscript not found. Install R from https://cran.r-project.org/ (or `rig add release`), "
                "make sure Rscript is on PATH, or pass --rscript PATH / set RSCRIPT=PATH.")


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def find_rscript(explicit: str | None) -> str | None:
    """Return a usable Rscript path: --rscript, $RSCRIPT, PATH, then common install folders."""
    for cand in (explicit, os.environ.get("RSCRIPT")):
        if cand:
            p = shutil.which(cand) or (cand if Path(cand).is_file() else None)
            return p  # explicit choice: never silently fall back to another R
    found = shutil.which("Rscript")
    if found:
        return found
    patterns = [r"C:\Program Files\R\R-*\bin\Rscript.exe", r"C:\Program Files\R\R-*\bin\x64\Rscript.exe",
                "/Library/Frameworks/R.framework/Resources/bin/Rscript", "/opt/homebrew/bin/Rscript",
                "/usr/local/bin/Rscript", "/usr/bin/Rscript"]
    hits: list[str] = []
    for pat in patterns:
        hits.extend(sorted(glob.glob(pat)))
    return hits[-1] if hits else None


def r_version(rscript: str) -> str | None:
    """Parse the version from `Rscript --version` (R prints it on stderr)."""
    try:
        r = subprocess.run([rscript, "--version"], capture_output=True, text=True, timeout=30,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"(\d+\.\d+\.\d+)", (r.stdout or "") + (r.stderr or ""))
    return m.group(1) if m else None


def _snapshot(folder: Path) -> dict[str, tuple[int, int]]:
    if not folder.is_dir():
        return {}
    return {str(p): (p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob("*") if p.is_file()}


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill Rscript and the R process it spawned (Rscript is a launcher on every OS)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, timeout=30)
        else:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


def _tail(text: str, n: int = TAIL) -> list[str]:
    return text.splitlines()[-n:]


def run(args: argparse.Namespace) -> tuple[int, dict]:
    started = dt.datetime.now(dt.timezone.utc)
    result: dict = {"schema": SCHEMA, "ok": False, "status": "bad_input", "started_utc": started.isoformat(),
                    "rscript": None, "r_version": None, "script": None, "args": list(args.r_args),
                    "cwd": None, "command": None, "exit_code": None, "timed_out": False, "duration_s": 0.0,
                    "stdout_file": None, "stderr_file": None, "stdout_tail": [], "stderr_tail": [],
                    "r_errors": [], "renv": None, "outputs": [], "message": ""}
    rscript = find_rscript(args.rscript)
    result["rscript"] = rscript
    if not rscript:
        result.update(status="rscript_missing", message=INSTALL_HINT)
        return 2, result
    result["r_version"] = r_version(rscript)
    if args.check:
        result.update(ok=True, status="ok", message="Rscript found")
        return 0, result

    if not args.script:
        result["message"] = "no R script given (use --check to only test for Rscript)"
        return 2, result
    script = Path(args.script).resolve()
    project = Path(args.project).resolve() if args.project else script.parent
    if not script.is_file():
        result["message"] = f"script not found: {script}"
        return 2, result
    if not project.is_dir():
        result["message"] = f"project directory not found: {project}"
        return 2, result
    out_dir = Path(args.out_dir).resolve() if args.out_dir else project / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    log_dir = Path(args.log_dir).resolve() if args.log_dir else out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    has_lock = (project / "renv.lock").is_file()
    has_activate = (project / "renv" / "activate.R").is_file()
    result["renv"] = {"lockfile": has_lock, "activate_script": has_activate,
                      "vanilla_skips_renv": bool(args.vanilla and has_activate)}

    cmd = [rscript] + (["--vanilla"] if args.vanilla else []) + [str(script)] + list(args.r_args)
    result.update(script=str(script), cwd=str(project), command=cmd)
    env = dict(os.environ, RUN_R_OUT_DIR=str(out_dir), R_INTERACTIVE="FALSE")
    before = _snapshot(out_dir)
    stem = script.stem
    out_f, err_f = log_dir / f"{stem}.stdout.txt", log_dir / f"{stem}.stderr.txt"
    t0 = time.monotonic()
    popen_kw: dict = {"cwd": str(project), "env": env, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
    if os.name != "nt":
        popen_kw["start_new_session"] = True
    try:
        proc = subprocess.Popen(cmd, **popen_kw)
    except OSError as exc:
        result.update(status="rscript_missing", message=f"could not start Rscript: {exc}. {INSTALL_HINT}")
        return 2, result
    try:
        out_b, err_b = proc.communicate(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        out_b, err_b = proc.communicate()
        result["timed_out"] = True
    result["duration_s"] = round(time.monotonic() - t0, 3)
    out_s = (out_b or b"").decode("utf-8", errors="replace")
    err_s = (err_b or b"").decode("utf-8", errors="replace")
    out_f.write_text(out_s, encoding="utf-8")
    err_f.write_text(err_s, encoding="utf-8")
    result.update(exit_code=proc.returncode, stdout_file=str(out_f), stderr_file=str(err_f),
                  stdout_tail=_tail(out_s), stderr_tail=_tail(err_s),
                  # R errors go to stderr; a package build that fails inside install.packages()/renv::install()
                  # prints "ERROR: ..." (e.g. "ERROR: configuration failed for package 'fs'") to stdout. Those
                  # count only when the run failed, and have their own 5 slots so many stderr lines cannot hide them.
                  r_errors=[ln for ln in err_s.splitlines() if ln.startswith(("Error", "Execution halted"))][:20]
                  + ([ln for ln in out_s.splitlines() if ln.startswith("ERROR:")][:5] if proc.returncode not in (0, None) else []))

    after = _snapshot(out_dir)
    logs = {str(out_f), str(err_f)}
    changed = sorted(p for p, sig in after.items() if before.get(p) != sig and p not in logs)
    result["outputs"] = [{"path": Path(p).relative_to(out_dir).as_posix(), "bytes": Path(p).stat().st_size,
                          "sha256": _sha256(Path(p))} for p in changed]

    if result["timed_out"]:
        result.update(status="timeout", message=f"killed after {args.timeout}s; outputs may be partial")
        return 1, result
    if proc.returncode != 0:
        result.update(status="r_error", message=f"Rscript exited {proc.returncode}; read stderr_tail/r_errors")
        return 1, result
    result.update(ok=True, status="ok", message=f"{len(result['outputs'])} output file(s) written")
    return 0, result


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="Arguments after `--` are passed to the R script (commandArgs(TRUE)).")
    ap.add_argument("script", nargs="?", help="path to the .R file to run")
    ap.add_argument("--check", action="store_true", help="only report whether Rscript exists and its R version")
    ap.add_argument("--project", help="working directory for R (default: the script's folder); renv activates here")
    ap.add_argument("--out-dir", help="where the script writes outputs (default: <project>/outputs)")
    ap.add_argument("--log-dir", help="where stdout/stderr are saved (default: <out-dir>/logs)")
    ap.add_argument("--timeout", type=float, default=1800, help="seconds before the R process tree is killed")
    ap.add_argument("--rscript", help="explicit Rscript path (no fallback if it is wrong)")
    ap.add_argument("--vanilla", action="store_true",
                    help="pass --vanilla (WARNING: skips .Rprofile, so renv does NOT activate)")
    ap.add_argument("--json", help="also write the result JSON to this file")
    argv = list(sys.argv[1:] if argv is None else argv)
    r_args: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, r_args = argv[:i], argv[i + 1:]
    args = ap.parse_args(argv)
    args.r_args = r_args
    if args.timeout <= 0:
        ap.error("--timeout must be positive")
    code, result = run(args)
    text = json.dumps(result, indent=2)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(text + "\n", encoding="utf-8")
    print(text)
    if code == 2 and result["status"] == "rscript_missing":
        print(INSTALL_HINT, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
