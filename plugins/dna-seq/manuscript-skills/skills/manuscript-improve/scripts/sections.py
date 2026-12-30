# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12"]
# ///
"""A paper kept as several files (Markdown chapters, LaTeX \\input files, Quarto includes) run as one manuscript.

    uv run --script sections.py join FILE ... --out PAPER.md
    uv run --script sections.py split PAPER.md [--check]

`join` writes the files, in the order given, into one manuscript with a boundary line before each
(`<!-- @file sections/02-methods.md -->`, `% @file sections/02-methods.tex` in LaTeX), each file's text kept whole,
its comments and revision marks included, with the path relative to the joined file's folder. Run the workflow on
the joined file. `split` writes each part back to its own file, between its boundary and the next, so every edit
lands in the file it belongs to; `--check` only says which files would change. A boundary line an edit removed or
changed is refused, as is a part whose file is gone: nothing is written then.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Annotated

import typer

app = typer.Typer(add_completion=False, no_args_is_help=True)
BOUNDARY = re.compile(r"^(?:<!-- @file (?P<md>.+?) -->|% @file (?P<tex>.+?))[ \t]*$", re.M)


@app.callback()
def main() -> None:
    """Join a paper's files into one manuscript, and split the edited manuscript back."""


def boundary(rel: str, tex: bool) -> str:
    return f"% @file {rel}" if tex else f"<!-- @file {rel} -->"


@app.command()
def join(files: Annotated[list[Path], typer.Argument(exists=True, dir_okay=False, help="The paper's files, in order")],
         out: Annotated[Path, typer.Option("--out", help="The joined manuscript")]) -> None:
    """One manuscript from the paper's files, a boundary line before each."""
    if out.exists():
        raise typer.BadParameter(f"{out} exists; give a new file, or split it first.")
    tex = out.suffix.lower() == ".tex"
    parts = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        if BOUNDARY.search(text):
            raise typer.BadParameter(f"{path} already holds a boundary line; it is a joined file, not a part.")
        rel = Path(os.path.relpath(path.resolve(), out.resolve().parent)).as_posix()
        parts.append(boundary(rel, tex) + "\n" + text + ("" if text.endswith("\n") else "\n"))
    out.write_text("".join(parts), encoding="utf-8", newline="")
    typer.echo(json.dumps({"joined": str(out), "files": [str(p) for p in files]}, indent=2))


def parts_of(joined: Path) -> list[tuple[Path, str]]:
    text = joined.read_text(encoding="utf-8")
    marks = list(BOUNDARY.finditer(text))
    if not marks:
        raise typer.BadParameter(f"{joined} holds no boundary line: it was not made by `join`.")
    if text[:marks[0].start()].strip():
        raise typer.BadParameter(f"{joined} has text before its first boundary line; move it into a part.")
    parts = []
    for n, m in enumerate(marks):
        end = marks[n + 1].start() if n + 1 < len(marks) else len(text)
        path = (joined.resolve().parent / (m["md"] or m["tex"])).resolve()
        parts.append((path, text[m.end() + 1:end]))
    return parts


@app.command()
def split(joined: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          check: Annotated[bool, typer.Option("--check", help="Only say which files would change")] = False) -> None:
    """Each part of the joined manuscript back into its own file."""
    parts = parts_of(joined)
    if gone := [str(p) for p, _ in parts if not p.is_file()]:
        raise typer.BadParameter(f"No such file for a part: {', '.join(gone)}; nothing was written.")
    if len({p for p, _ in parts}) != len(parts):
        raise typer.BadParameter("A file is named by two boundary lines; nothing was written.")
    changed = [str(p) for p, text in parts if p.read_text(encoding="utf-8") != text]
    if not check:
        for path, text in parts:
            if str(path) in changed:
                path.write_text(text, encoding="utf-8", newline="")
    typer.echo(json.dumps({"changed": changed, "unchanged": len(parts) - len(changed), "written": not check},
                          indent=2))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
