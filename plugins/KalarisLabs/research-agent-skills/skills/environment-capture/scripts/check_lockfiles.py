#!/usr/bin/env python3
"""Check that a project's environment is actually pinned: lockfiles exist and specs are not floating.

Checks (offline, no package managers needed):
  pyproject.toml   -> needs uv.lock, pylock.toml or poetry.lock; warns if the lock is older than pyproject.toml
  requirements*.txt -> every requirement pinned with == (or a direct URL); flags >=, ~=, bare names
  environment.yml  -> needs conda-lock.yml or an explicit *.lock; warns on unversioned dependencies
  *.R / DESCRIPTION -> needs renv.lock
  Dockerfile       -> FROM without a tag or with :latest is an error; a tag without @sha256 digest is a warning
  flake.nix        -> needs flake.lock

Usage:
    python check_lockfiles.py .                 # text report
    python check_lockfiles.py . --json          # JSON report

Example (--json, abridged):
    {"ok": false, "findings": [{"level": "error", "file": "requirements.txt", "line": 3,
     "code": "unpinned", "message": "pandas>=2.0 is not pinned with =="}]}

Exit codes: 0 = no errors (warnings allowed); 1 = at least one error; 2 = folder missing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "renv", "__pycache__", ".tox", "site-packages"}


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


class Report:
    def __init__(self, root: Path):
        self.root = root
        self.findings: list[dict] = []

    def add(self, level: str, path: Path | str, code: str, message: str, line: int | None = None) -> None:
        rel = path.relative_to(self.root).as_posix() if isinstance(path, Path) else path
        self.findings.append({"level": level, "file": rel, "line": line, "code": code, "message": message})


def _files(root: Path, pattern: str) -> list[Path]:
    return sorted(p for p in root.rglob(pattern) if not (set(p.relative_to(root).parts) & SKIP_DIRS))


def check_python(root: Path, rep: Report) -> None:
    pyproject = root / "pyproject.toml"
    locks = [root / n for n in ("uv.lock", "pylock.toml", "poetry.lock") if (root / n).is_file()]
    if pyproject.is_file():
        if not locks and not list(root.glob("requirements*.txt")):
            rep.add("error", pyproject, "no-python-lock",
                    "pyproject.toml without uv.lock / pylock.toml / poetry.lock; run `uv lock` and commit uv.lock")
        for lock in locks:
            if lock.stat().st_mtime < pyproject.stat().st_mtime:
                rep.add("warning", lock, "lock-older-than-spec",
                        f"{lock.name} is older than pyproject.toml; confirm with `uv run --locked` (fails if stale)")
    for req in _files(root, "requirements*.txt"):
        for i, raw in enumerate(req.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = raw.split(" #", 1)[0].strip()
            if not line or line.startswith(("#", "-", "--")):
                continue
            line = line.split(";", 1)[0].strip()  # environment markers
            if " @ " in line or line.startswith(("http://", "https://", "git+")):
                continue
            if re.search(r"===?\s*[\w.!+*-]+", line) and not re.search(r"[<>~!]=|[<>]", line):
                if "*" in line:
                    rep.add("error", req, "wildcard-pin", f"{line} uses a wildcard version", i)
                continue
            rep.add("error", req, "unpinned", f"{line} is not pinned with ==", i)


def check_conda(root: Path, rep: Report) -> None:
    for env in [root / "environment.yml", root / "environment.yaml"]:
        if not env.is_file():
            continue
        has_lock = (root / "conda-lock.yml").is_file() or any(root.glob("*.conda-lock.yml")) or \
            any(root.glob("conda-*.lock"))
        if not has_lock:
            rep.add("error", env, "no-conda-lock",
                    "environment.yml without conda-lock.yml; run `conda-lock -f environment.yml -p linux-64`")
        in_deps = False
        for i, raw in enumerate(env.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if re.match(r"^dependencies\s*:", raw):
                in_deps = True
                continue
            if in_deps and re.match(r"^\S", raw):
                in_deps = False
            m = re.match(r"^\s+-\s+([A-Za-z0-9_.\-]+(?:::[A-Za-z0-9_.\-]+)?)\s*$", raw)
            if in_deps and m and m.group(1) not in ("pip",):
                rep.add("warning", env, "conda-unversioned", f"{m.group(1)} has no version in environment.yml", i)


def check_r(root: Path, rep: Report) -> None:
    r_files = _files(root, "*.R") + _files(root, "*.Rmd") + _files(root, "*.qmd")
    if (r_files or (root / "DESCRIPTION").is_file()) and not (root / "renv.lock").is_file():
        rep.add("error", "renv.lock", "no-renv-lock",
                f"{len(r_files)} R/Rmd/qmd file(s) but no renv.lock; run renv::init() then renv::snapshot()")


def check_docker(root: Path, rep: Report) -> None:
    for df in _files(root, "Dockerfile") + _files(root, "Containerfile") + _files(root, "*.Dockerfile"):
        for i, raw in enumerate(df.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            m = re.match(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)", raw, re.I)
            if not m:
                continue
            image = m.group(1)
            if image.lower() == "scratch" or "$" in image:
                continue
            name_part = image.split("@", 1)[0]
            tag = name_part.rsplit(":", 1)[1] if ":" in name_part.rsplit("/", 1)[-1] else None
            if "@sha256:" in image:
                continue
            if tag is None or tag == "latest":
                rep.add("error", df, "floating-base-image", f"FROM {image} floats; use a version tag plus @sha256 digest", i)
            else:
                rep.add("warning", df, "tag-without-digest",
                        f"FROM {image} pins a tag only; tags can be re-pushed, add @sha256:<digest>", i)


def check_nix(root: Path, rep: Report) -> None:
    if (root / "flake.nix").is_file() and not (root / "flake.lock").is_file():
        rep.add("error", "flake.nix", "no-flake-lock", "flake.nix without flake.lock; run `nix flake lock` and commit it")


def run_checks(root: Path) -> dict:
    rep = Report(root)
    for fn in (check_python, check_conda, check_r, check_docker, check_nix):
        fn(root, rep)
    specs = [n for n in ("pyproject.toml", "requirements.txt", "environment.yml", "renv.lock", "Dockerfile",
                         "flake.nix", "uv.lock", "conda-lock.yml", "flake.lock") if (root / n).is_file()]
    if not specs and not rep.findings:
        rep.add("error", ".", "no-environment-spec", "no environment specification or lockfile found at the project root")
    return {"root": str(root), "found": specs, "findings": rep.findings,
            "ok": not any(f["level"] == "error" for f in rep.findings)}


def main(argv: list[str] | None = None) -> int:
    _utf8()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("project", nargs="?", default=".", help="project root folder")
    ap.add_argument("--json", action="store_true", help="print JSON")
    args = ap.parse_args(argv)
    root = Path(args.project).resolve()
    if not root.is_dir():
        print(f"folder not found: {root}", file=sys.stderr)
        return 2
    rep = run_checks(root)
    if args.json:
        print(json.dumps(rep, indent=2))
    else:
        print(f"found: {', '.join(rep['found']) or 'nothing'} | ok={rep['ok']}")
        for f in rep["findings"]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"  [{f['level']}] {loc} {f['code']}: {f['message']}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
