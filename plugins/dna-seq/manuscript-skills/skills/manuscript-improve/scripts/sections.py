# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12"]
# ///
"""A paper kept as several files (Markdown chapters, LaTeX \\input files, Quarto includes) run as one manuscript.

    uv run --script sections.py join FILE ... --out PAPER.md
    uv run --script sections.py split PAPER.md [--check]
    uv run --script sections.py carry RUN FILE ... [--check]

`join` writes the files, in the order given, into one manuscript with a boundary line before each
(`<!-- @file sections/02-methods.md -->`, `% @file sections/02-methods.tex` in LaTeX), each file's text kept whole,
its comments and revision marks included, with the path relative to the joined file's folder. Run the workflow on
the joined file. `split` writes each part back to its own file, between its boundary and the next, so every edit
lands in the file it belongs to; `--check` only says which files would change. A boundary line an edit removed or
changed is refused, as is a part whose file is gone: nothing is written then.

`carry` is for a project whose own script assembles the manuscript (numbering, generated tables): the run edits
the assembled file, and `carry` puts each recorded edit (`RUN/*/changes/`, in the order recorded) into the section
file that holds its before-text once; the rest are listed, and it exits 1 while any is left.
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


CHANGE = re.compile(r"# (.*?)\n\nReason: (.*?)\n\n(?:Comment: (.*?)\n\n)?## Before\n\n(.*)\n\n## After\n\n(.*)\Z", re.S)


def recorded_edits(run: Path) -> list[dict]:
    """The run's change records on its main manuscript, in the order they were recorded: section, before (None for
    an addition), after (None for a deletion), and the record's path."""
    data = json.loads((run / "run.json").read_text(encoding="utf-8"))
    found = []
    for skill, entry in (data.get("skills") or {}).items():
        for n, change in enumerate(entry.get("changes") or [], 1):
            if change.get("document"):  # a supplement's edit: not the assembled file's
                continue
            parts = CHANGE.match((run / change["path"]).read_text(encoding="utf-8"))
            if not parts:
                continue
            section, _, _, before, after = parts.groups()
            trim = (lambda t: t) if change.get("exact") else (lambda t: t.strip("\n"))
            found.append({"id": f"{skill.removeprefix('manuscript-')}.C{n}", "section": section,
                          "record": change["path"], "at": change.get("recorded_at") or "",
                          "before": None if before.strip() == "(No previous block.)" else trim(before),
                          "after": None if after.strip() == "(Block removed.)" else trim(after)})
    return sorted(found, key=lambda e: e["at"])  # a stable sort: records without a time keep their stage's order


@app.command()
def carry(run: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="The run folder (holds run.json)")],
          files: Annotated[list[Path], typer.Argument(exists=True, dir_okay=False,
                                                      help="The section files the project's own script assembles")],
          check: Annotated[bool, typer.Option("--check", help="Only say where each edit would go")] = False) -> None:
    """A run on a manuscript the project's own script assembles: carry each recorded edit into the section file that
    holds its before-text once, in the order the run made them. An edit whose before-text no file holds, or several
    places hold, and an addition (no before-text), are listed with their record for the authors; nothing is guessed.
    An edit a file already reads as its after-text is said as carried."""
    texts = {p: p.read_text(encoding="utf-8") for p in files}
    carried, already, left = [], [], []
    for e in recorded_edits(run):
        row = {"id": e["id"], "section": e["section"], "record": e["record"]}
        if e["before"] is None or not e["before"].strip():
            left.append(row | {"why": "an addition: no before-text says where it goes"})
            continue
        places = [(p, t.count(e["before"])) for p, t in texts.items() if e["before"] in t]
        count = sum(n for _, n in places)
        if count == 1:
            path = places[0][0]
            texts[path] = texts[path].replace(e["before"], e["after"] or "", 1)
            carried.append(row | {"file": str(path)})
        elif count == 0 and e["after"] and sum(t.count(e["after"]) for t in texts.values()) == 1:
            already.append(row)
        else:
            left.append(row | {"why": "its before-text is in none of the files" if count == 0 else
                               f"its before-text is in {count} places"
                               + (f" ({', '.join(sorted({p.name for p, _ in places}))})" if places else "")})
    changed = [p for p, t in texts.items() if t != p.read_text(encoding="utf-8")]
    if not check:
        for path in changed:
            path.write_text(texts[path], encoding="utf-8", newline="")
    typer.echo(json.dumps({"carried": carried, "already": already, "left": left,
                           "changed": [str(p) for p in changed], "written": not check}, indent=2, ensure_ascii=False))
    raise typer.Exit(1 if left else 0)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
