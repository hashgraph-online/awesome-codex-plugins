#!/usr/bin/env python3
"""Build a file inventory (path, size, SHA-256, format) for the "Data Records" section or a software review.

The inventory is generated from the files on disk, so file names, counts and checksums in the
paper come from this output and never from memory. It also reports which project-hygiene files a
software paper needs (LICENSE, README, tests, CITATION.cff, tagged release is checked by hand).

Usage:
    python inventory_from_repo.py path/to/dataset_or_repo --json
    python inventory_from_repo.py path/to/dataset --csv inventory.csv --max-files 5000

Exit codes: 0 = inventory written, 1 = hygiene problems found (empty files, no LICENSE), 2 = usage/input error.
Standard library only; never reads file contents beyond hashing.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".idea", ".vscode"}
HYGIENE = {
    "license": ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"),
    "readme": ("README.md", "README.rst", "README.txt", "README"),
    "citation": ("CITATION.cff",),
    "changelog": ("CHANGELOG.md", "CHANGES.md", "NEWS.md"),
    "contributing": ("CONTRIBUTING.md",),
}


def sha256_of(path: Path) -> str:
    """Stream a file through SHA-256."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inventory(root: Path, max_files: int) -> tuple[list[dict], bool]:
    """Return (rows, truncated)."""
    rows: list[dict] = []
    truncated = False
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts) or not p.is_file():
            continue
        if len(rows) >= max_files:
            truncated = True
            break
        rows.append({"path": p.relative_to(root).as_posix(), "bytes": p.stat().st_size,
                     "format": p.suffix.lower().lstrip(".") or "(none)", "sha256": sha256_of(p)})
    return rows, truncated


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="dataset or repository directory")
    ap.add_argument("--csv", help="also write the inventory to this CSV file")
    ap.add_argument("--max-files", type=int, default=10000)
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    root = Path(args.root)
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2
    rows, truncated = inventory(root, args.max_files)
    names = {r["path"].split("/")[0] for r in rows if "/" not in r["path"]}
    hygiene = {k: any(n in names for n in v) for k, v in HYGIENE.items()}
    hygiene["tests_dir"] = any(r["path"].split("/")[0].lower() in {"test", "tests"} for r in rows)
    empty = [r["path"] for r in rows if r["bytes"] == 0]
    formats: dict[str, int] = {}
    for r in rows:
        formats[r["format"]] = formats.get(r["format"], 0) + 1
    problems = []
    if not hygiene["license"]:
        problems.append("no LICENSE file at the top level")
    if empty:
        problems.append(f"{len(empty)} empty file(s)")
    if truncated:
        problems.append(f"inventory truncated at {args.max_files} files")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["path", "bytes", "format", "sha256"])
            w.writeheader()
            w.writerows(rows)
    report = {"tool": "inventory_from_repo", "status": "fail" if problems else "pass", "root": str(root),
              "files": len(rows), "total_bytes": sum(r["bytes"] for r in rows), "formats": formats,
              "hygiene": hygiene, "empty_files": empty, "problems": problems, "rows": rows,
              "note": "Release tags, archive DOIs and licence compatibility are not checked; verify them at the source."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {len(rows)} files, {report['total_bytes']} bytes, formats {formats}")
        print("hygiene:", ", ".join(f"{k}={'yes' if v else 'NO'}" for k, v in hygiene.items()))
        for p in problems:
            print("  problem:", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
