#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pillow>=10", "pymupdf>=1.24,<2", "pyyaml>=6"]  # workspaces.py's and figures.py's
# ///
"""The reader panel's workspaces: one reading copy, each seat's folder and each seat's brief.

    uv run --script scripts/readers.py prepare PAPER --into RUN/manuscript-story/readers
        [--seat "clinician: a hospital physician who orders genetic tests"] ... [--model codex] ...
        [--figures-dir DIR]

The reading copy is the manuscript as a reader would get it: comments and revision marks out (as the referees'
copy), and bracketed draft notes out too ([TODO ...], [WHY?], [AUTHORS: ...], [TO FILL: ...], [status ...],
[citation needed]).
Everything removed is listed with its line in INTO/reading-copy.json, outside every seat's folder. Each seat gets
INTO/SEAT/ (INTO/SEAT@CLI/ for each --model) with `manuscript.md` (or `.tex`) and `figures/`, and the brief
INTO/briefs/SEAT.md: the "Prompt for a seat" of references/reader-panel.md with the seat's reader and reading
order, its folder, and the answer format of "What each seat returns". Without --seat the three default readers
read; a seat the authors name is "name: who the reader is", read whole in the order such a reader would.
Start each seat with its brief (`models.py run ... --expect answer.md` on another CLI). Nothing here reads the
paper for a seat; the outside reader's folder is comprehension.py's.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Annotated, Optional

import typer

SKILL = Path(__file__).resolve().parents[1]
PANEL = SKILL / "references" / "reader-panel.md"
WORKSPACES_PY = SKILL.parent / "manuscript-peer-review" / "scripts" / "workspaces.py"

DEFAULT_SEATS = {
    "skimmer": ("a busy researcher in the field deciding, from a preprint feed or a table of contents, whether to "
                "read on",
                "the title and the Abstract, then every figure with its caption and every table caption, then the "
                "first sentence of each paragraph and the Conclusion, in that order, and nothing else"),
    "potential-user": ("someone who could use the method, tool or result in their own work",
                       "the whole paper, in the order such a reader would, asking: what would I get, what would I "
                       "see, could I run or apply it, what would stop me"),
    "informed-outsider": ("a scientist from a neighbouring field, without the paper's own specialist training",
                          "the whole paper, noting every term, abbreviation or step that stopped you, and every "
                          "paragraph whose topic you could not have predicted from the one before"),
}
DRAFT_NOTE = re.compile(
    r"\[\s*(?:TODO|TBD|FIXME|XXX|WHY\b|NOTE\s*:|DRAFT\b|STATUS\b|AUTHORS?\s*:|TO FILL\s*:|Analysis needed\s*:|"
    r"CHECK\b|CITE\s*NEEDED|REF\s*NEEDED|CITATIONS?\s*NEEDED|REF(?:ERENCE)?S?\s*\?)[^\[\]\n]*\]", re.IGNORECASE)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
LATEX_COMMENT = re.compile(r"(?<!\\)%[^\n]*")

app = typer.Typer(add_completion=False, no_args_is_help=True)


@app.callback()
def main() -> None:
    """The reader panel's workspaces: `prepare` writes them."""


def workspaces_module() -> ModuleType:
    """manuscript-peer-review's workspaces.py: the referees' reading copy and figures, made the same way here."""
    spec = importlib.util.spec_from_file_location("_story_workspaces", WORKSPACES_PY)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def reading_copy(text: str, suffix: str) -> tuple[str, list[dict[str, object]]]:
    """The text a reader gets, and what was taken out of it, each with its kind, line and words."""
    comment = LATEX_COMMENT if suffix == ".tex" else HTML_COMMENT
    removed: list[dict[str, object]] = []
    for m in comment.finditer(text):
        kind = "revision mark" if re.match(r"(?:<!--|%)\s*@/?rev\b", m.group(0)) else "comment"
        removed.append({"kind": kind, "line": line_of(text, m.start()), "text": m.group(0)[:200]})
    cleaned = workspaces_module().without_comments(text, suffix)
    for m in DRAFT_NOTE.finditer(cleaned):
        removed.append({"kind": "draft note", "line": line_of(cleaned, m.start()), "text": m.group(0)[:200]})
    cleaned = DRAFT_NOTE.sub("", cleaned)
    cleaned = re.sub(r"[ \t]+([.,;:)])", r"\1", cleaned)  # "the result [TODO] ." -> "the result."
    cleaned = re.sub(r"(?m)^[ \t]+$", "", cleaned)
    return re.sub(r"\n{3,}", "\n\n", cleaned), removed


def panel_parts() -> tuple[str, str]:
    """The seat prompt and the answer format, as references/reader-panel.md gives them."""
    text = PANEL.read_text(encoding="utf-8")
    prompt = re.search(r"^## Prompt for a seat\n+((?:>.*\n?)+)", text, re.M)
    answer = re.search(r"^## What each seat returns\n+```yaml\n(.*?)```", text, re.M | re.S)
    if not prompt or not answer:
        raise typer.BadParameter("references/reader-panel.md has no seat prompt or answer format to fill.")
    quoted = " ".join(line[1:].strip() for line in prompt.group(1).splitlines())
    return quoted, answer.group(1)


def seat_brief(prompt: str, answer: str, who: str, order: str, workspace: Path, document: str) -> str:
    filled = prompt.replace("[seat brief]", who).replace("[reading order for the seat]", f"reading {order}")
    if "[" in re.sub(r"`[^`]*`|\([^)]*\)", "", filled):
        raise typer.BadParameter("The seat prompt in references/reader-panel.md has a field this script does not fill.")
    return (f"Work only from the files in {workspace.resolve()}: the paper is `{document}`, its figures are in "
            f"`figures/`.\n\n{filled}\n\nWrite your answer as `answer.md` in that folder, in this format:\n\n"
            f"```yaml\n{answer}```\n")


def seats_of(given: list[str]) -> dict[str, tuple[str, str]]:
    if not given:
        return dict(DEFAULT_SEATS)
    seats = {}
    for item in given:
        name, sep, who = item.partition(":")
        key = re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")
        if not key:
            raise typer.BadParameter(f"--seat {item!r} names no reader: give \"name: who the reader is\".")
        if key in DEFAULT_SEATS and not sep:
            seats[key] = DEFAULT_SEATS[key]
            continue
        if not who.strip():
            raise typer.BadParameter(f"--seat {item!r}: say who the reader is after the colon.")
        seats[key] = (who.strip(), "the whole paper, in the order such a reader would")
    return seats


@app.command()
def prepare(
    paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript, Markdown or LaTeX")],
    into: Annotated[Path, typer.Option("--into", help="The panel's folder, e.g. RUN/manuscript-story/readers")],
    seat: Annotated[Optional[list[str]], typer.Option("--seat", help="\"name: who the reader is\", or a default "
                                                      "seat's name; repeat. Default: the three default readers")] = None,
    model: Annotated[Optional[list[str]], typer.Option("--model", help="Another CLI each seat also reads on "
                                                       "(codex, gemini), as SEAT@CLI; repeat")] = None,
    figures_dir: Annotated[Optional[list[Path]], typer.Option("--figures-dir", exists=True, file_okay=False,
                                                              help="A folder of figure images the text does not "
                                                                   "link, named by number; repeatable")] = None,
    width: Annotated[int, typer.Option(help="Width of each figure image, pixels")] = 1600,
) -> None:
    """Write the reading copy (and what it left out), each seat's folder with the paper and its figures, and each
    seat's brief. Never writes over an earlier panel's folder."""
    if into.exists() and any(into.iterdir()):
        raise typer.BadParameter(f"{into} already holds a panel; give a fresh folder (readers.2).")
    seats = seats_of(list(seat or []))
    suffix = paper.suffix.lower()
    document = "manuscript.tex" if suffix == ".tex" else "manuscript.md"
    text, removed = reading_copy(paper.read_bytes().decode("utf-8", errors="replace"), suffix)
    prompt, answer = panel_parts()
    into.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    built = []
    with tempfile.TemporaryDirectory(prefix="reader-figures-") as scratch:
        figures = Path(scratch) / "figures"
        with contextlib.redirect_stdout(io.StringIO()):
            workspaces_module().render_figures([paper], figures, width, warnings, figures_dir)
        for key, (who, order) in seats.items():
            for cli in [None, *dict.fromkeys(model or [])]:
                name = key + (f"@{cli}" if cli else "")
                workspace = into / name
                workspace.mkdir()
                (workspace / document).write_text(text, encoding="utf-8")
                shutil.copytree(figures, workspace / "figures")
                brief = into / "briefs" / f"{name}.md"
                brief.parent.mkdir(exist_ok=True)
                brief.write_text(seat_brief(prompt, answer, who, order, workspace, document), encoding="utf-8")
                built.append({"seat": key, "model": cli, "workspace": str(workspace.resolve()),
                              "brief": str(brief.resolve())})
    (into / "reading-copy.json").write_text(json.dumps({"paper": paper.name, "removed": removed}, indent=2,
                                                       ensure_ascii=False) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for item in removed:
        counts[str(item["kind"])] = counts.get(str(item["kind"]), 0) + 1
    typer.echo(json.dumps({"seats": built, "removed": counts, "removed_list": str((into / "reading-copy.json").resolve()),
                           "warnings": warnings}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
