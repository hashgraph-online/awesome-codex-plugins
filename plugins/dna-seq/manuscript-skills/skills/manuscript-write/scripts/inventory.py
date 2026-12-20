# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12"]
# ///
"""List what a research repository holds for a paper: results, figures, the code that writes them, notes and drafts.

Reads only; runs nothing. For each results file it gives its columns and rows (CSV, TSV, JSON, JSON lines), for every
file the scripts and notebooks that name it (a producer: its file name appears in the code), and the last commit that
changed it when the folder is a git repository. It is the first step of manuscript-write: the findings are written from
this list, each number traced back to a file in it (stories.py check).

    uv run --script inventory.py ROOT                      # Markdown on stdout
    uv run --script inventory.py ROOT --json inventory.json --md inventory.md
    uv run --script inventory.py ROOT --max-files 5000     # a larger repository

Skipped: version control, environments and caches (.git, .venv, node_modules, __pycache__, .pytest_cache, ...),
and anything git ignores when ROOT is a git repository (only files git tracks or could track are listed). A file over
200 MB is listed with its size, never read.

Exit codes: 0 a list was written, 2 a usage error (ROOT is no folder).
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

import typer

app = typer.Typer(add_completion=False, help=__doc__.split("\n\n")[0])

KINDS: dict[str, set[str]] = {
    "table": {".csv", ".tsv", ".tab", ".parquet", ".feather", ".xlsx", ".xls", ".h5", ".hdf5", ".npz", ".rds"},
    "data": {".json", ".jsonl", ".ndjson", ".yaml", ".yml", ".toml", ".log", ".out", ".txt"},
    "figure": {".png", ".svg", ".pdf", ".jpg", ".jpeg", ".tif", ".tiff", ".eps", ".html"},
    "code": {".py", ".r", ".R", ".ipynb", ".sh", ".nf", ".smk", ".jl", ".m", ".rmd", ".Rmd", ".qmd", ".sql"},
    "text": {".md", ".tex", ".rst", ".docx", ".bib"},
}
SKIP_DIRS = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache",
             ".mypy_cache", ".ipynb_checkpoints", ".tox", ".cache", ".idea", ".vscode", ".worktrees", "site-packages"}
# A text file in one of these folders, or with one of these words in its name, is a note or a draft of the paper.
DRAFT_HINT = re.compile(r"(?i)(paper|manuscript|draft|notes?|report|results?|findings|record|claims|abstract|story)")
RESULTS_HINT = re.compile(r"(?i)(^|/)(results?|outputs?|reports?|benchmarks?|eval\w*|analysis|figures?|tables?|"
                          r"metrics|runs?)(/|$)")
MAX_READ = 200 * 1024 * 1024
MAX_ROWS_COUNTED = 2_000_000


def _git(root: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout if out.returncode == 0 else None


def files(root: Path, limit: int) -> list[Path]:
    """The files of ROOT, relative: what git lists (tracked and untracked, not ignored) in a repository, else a walk."""
    listed = _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    if listed is not None:
        paths = [Path(p) for p in listed.split("\0") if p]
    else:
        paths = []
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root)
            if p.is_file() and not any(part in SKIP_DIRS for part in rel.parts):
                paths.append(rel)
    paths = [p for p in paths if not any(part in SKIP_DIRS for part in p.parts) and (root / p).is_file()]
    return sorted(paths)[:limit]


def kind_of(path: Path) -> str:
    suffix = path.suffix if path.suffix in KINDS["code"] else path.suffix.lower()
    for kind, suffixes in KINDS.items():
        if suffix in suffixes:
            if kind == "text" and not (DRAFT_HINT.search(str(path)) or path.parent == Path(".")):
                return "doc"
            if kind == "data" and suffix in {".yaml", ".yml", ".toml", ".txt"} and not RESULTS_HINT.search(str(path)):
                return "config"
            if kind == "figure" and suffix in {".pdf", ".html"} and not RESULTS_HINT.search(str(path)):
                return "doc"
            return kind
    return "other"


def table_shape(path: Path) -> dict[str, object]:
    """Columns and rows of a delimited, JSON or JSON-lines file; nothing for a binary table."""
    suffix = path.suffix.lower()
    try:
        if suffix in {".csv", ".tsv", ".tab"}:
            with path.open(encoding="utf-8", errors="replace", newline="") as f:
                sample = f.read(65536)
                f.seek(0)
                delimiter = "\t" if suffix != ".csv" else ","
                try:
                    delimiter = csv.Sniffer().sniff(sample, delimiters=",\t;").delimiter
                except csv.Error:
                    pass
                reader = csv.reader(f, delimiter=delimiter)
                header = next(reader, [])
                rows = 0
                for rows, _ in enumerate(reader, 1):
                    if rows >= MAX_ROWS_COUNTED:
                        break
            return {"columns": header[:60], "n_columns": len(header), "rows": rows,
                    "rows_capped": rows >= MAX_ROWS_COUNTED}
        if suffix in {".jsonl", ".ndjson"}:
            with path.open(encoding="utf-8", errors="replace") as f:
                first = f.readline()
                rows = 1 + sum(1 for _ in f) if first.strip() else 0
            keys = list(json.loads(first).keys())[:60] if first.strip().startswith("{") else []
            return {"columns": keys, "n_columns": len(keys), "rows": rows}
        if suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, list):
                keys = list(data[0].keys())[:60] if data and isinstance(data[0], dict) else []
                return {"columns": keys, "n_columns": len(keys), "rows": len(data)}
            if isinstance(data, dict):
                return {"keys": list(data.keys())[:60], "n_keys": len(data)}
    except (OSError, ValueError, json.JSONDecodeError, StopIteration):
        return {"unreadable": True}
    return {}


def producers(root: Path, code: list[Path], targets: list[Path]) -> dict[str, list[str]]:
    """For each target, the code files whose text names it (its file name, or its stem when the stem is distinctive)."""
    texts = {}
    for c in code:
        try:
            if (root / c).stat().st_size <= 5 * 1024 * 1024:
                texts[str(c)] = (root / c).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    out: dict[str, list[str]] = {}
    for t in targets:
        names = {t.name}
        if len(t.stem) >= 8 and not t.stem.isdigit():
            names.add(t.stem)
        found = [c for c, text in texts.items() if c != str(t) and any(n in text for n in names)]
        # A name many folders share ("gaps.csv") is matched by the code that also names the file's own folder.
        folder = t.parent.name
        strong = [c for c in found if folder and folder not in (".", "output", "outputs", "results", "data")
                  and folder in texts[c]]
        out[str(t)] = sorted(strong or found)
    return out


def last_commits(root: Path, paths: list[Path]) -> dict[str, dict[str, str]]:
    """The last commit that changed each path, from one pass over the log."""
    log = _git(root, "log", "--name-only", "--format=\x1e%h\x1f%ad\x1f%s", "--date=short", "-n", "3000")
    if not log:
        return {}
    wanted = {str(p) for p in paths}
    out: dict[str, dict[str, str]] = {}
    for block in log.split("\x1e")[1:]:
        head, _, names = block.partition("\n")
        sha, date, subject = (head.split("\x1f") + ["", "", ""])[:3]
        for name in names.splitlines():
            name = name.strip()
            if name in wanted and name not in out:
                out[name] = {"commit": sha, "date": date, "subject": subject[:120]}
        if len(out) == len(wanted):
            break
    return out


def inventory(root: Path, limit: int = 2000) -> dict[str, object]:
    paths = files(root, limit)
    entries = []
    by_kind: dict[str, list[Path]] = {}
    for p in paths:
        by_kind.setdefault(kind_of(p), []).append(p)
    targets = by_kind.get("table", []) + by_kind.get("data", []) + by_kind.get("figure", [])
    made_by = producers(root, by_kind.get("code", []), targets)
    commits = last_commits(root, paths)
    for p in paths:
        kind = kind_of(p)
        if kind in ("other", "config"):
            continue
        size = (root / p).stat().st_size
        entry: dict[str, object] = {"path": str(p), "kind": kind, "bytes": size}
        if kind in ("table", "data") and size <= MAX_READ:
            entry.update(table_shape(root / p))
        if str(p) in made_by:
            entry["written_by"] = made_by[str(p)]
        if str(p) in commits:
            entry["last_commit"] = commits[str(p)]
        entries.append(entry)
    head = _git(root, "rev-parse", "--short", "HEAD")
    return {
        "root": root.name,
        "commit": head.strip() if head else None,
        "files_seen": len(paths),
        "capped": len(paths) >= limit,
        "counts": {k: sum(1 for e in entries if e["kind"] == k) for k in ("table", "data", "figure", "code", "text",
                                                                          "doc")},
        "entries": entries,
    }


def markdown(inv: dict[str, object]) -> str:
    entries: list[dict[str, object]] = inv["entries"]  # type: ignore[assignment]
    c = inv["counts"]  # type: ignore[index]
    out = [f"# What {inv['root']} holds" + (f" (at {inv['commit']})" if inv["commit"] else ""), "",
           f"{c['table']} tables, {c['data']} data and log files, {c['figure']} figures, {c['code']} scripts and "
           f"notebooks, {c['text']} notes and drafts."]
    if inv["capped"]:
        out.append(f"\nOnly the first {inv['files_seen']} files were read: raise --max-files for the rest.")
    sections = (("table", "Results tables"), ("data", "Data and logs"), ("figure", "Figures"),
                ("text", "Notes and drafts"), ("code", "Code"))
    for kind, title in sections:
        rows = [e for e in entries if e["kind"] == kind]
        if not rows:
            continue
        out += ["", f"## {title}", ""]
        if kind in ("table", "data"):
            out += ["| File | Shape | Written by | Last changed |", "|---|---|---|---|"]
        else:
            out += ["| File | Written by | Last changed |", "|---|---|---|"]
        for e in rows:
            shape = ""
            if "rows" in e:
                cols = ", ".join(str(x) for x in (e.get("columns") or [])[:8])  # type: ignore[union-attr]
                more = " …" if int(e.get("n_columns", 0)) > 8 else ""  # type: ignore[arg-type]
                shape = f"{e['rows']} rows; {cols}{more}" if cols else f"{e['rows']} rows"
            elif "keys" in e:
                shape = "keys: " + ", ".join(str(x) for x in e["keys"][:8])  # type: ignore[index]
            by = ", ".join(f"`{w}`" for w in (e.get("written_by") or [])[:3]) or "—"  # type: ignore[union-attr]
            lc = e.get("last_commit") or {}
            changed = f"{lc['date']} {lc['commit']}" if lc else "—"  # type: ignore[index]
            cells = [f"`{e['path']}`"] + ([shape.replace("|", "/")] if kind in ("table", "data") else []) + [by, changed]
            out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


@app.command()
def main(
    root: Path = typer.Argument(..., help="The research repository or folder."),
    json_out: Path | None = typer.Option(None, "--json", help="Write the list as JSON."),
    md_out: Path | None = typer.Option(None, "--md", help="Write the Markdown list to a file."),
    max_files: int = typer.Option(2000, "--max-files", help="Read at most this many files."),
) -> None:
    if not root.is_dir():
        typer.echo(f"not a folder: {root}", err=True)
        raise typer.Exit(2)
    inv = inventory(root.resolve(), max_files)
    text = markdown(inv)
    if json_out:
        json_out.write_text(json.dumps(inv, indent=2, ensure_ascii=False), encoding="utf-8")
    if md_out:
        md_out.write_text(text, encoding="utf-8")
    typer.echo(text, nl=False)


def _utf8_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


if __name__ == "__main__":
    _utf8_console()
    app()
