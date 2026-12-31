# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Numbers the authors know lag the analysis, so a run does not count them against the paper.

    uv run --script lagging.py add paper.md --quote "12,431 genes passed the filter" --why "the rerun of 20 December moved it"
    uv run --script lagging.py list paper.md
    uv run --script lagging.py remove paper.md --quote "12,431 genes passed the filter"

A paper is often written while its analysis still runs: a count in the text is last week's, and the authors know the
rerun moved it. The referees and checks read the text as it stands and mark it down for the number. The authors list
such numbers in STEM.lagging.yaml beside the manuscript (where the To-do tab's STEM.todo.json lies), each with the
passage that holds it, word for word, and why it lags:

    numbers:
      - quote: 12,431 genes passed the filter
        why: the rerun of 20 December moved this count; the text follows in v0.6

`add` refuses a passage the manuscript does not hold exactly once, or one with no digit. `list` says, for each, whether
the manuscript still holds it; a passage it no longer holds was refreshed, and `remove` takes it out. The referee seats
never see the file (they read the paper alone); collect.py reads it, names the problems that quote a listed number
(`lagging` in its output) and shows each listed number as a limitation of the run, and the adjudication dismisses a
problem that rests on a listed number alone, with the authors' reason. A problem that only shares the sentence stays.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Annotated

import typer
import yaml

app = typer.Typer(add_completion=False, help=__doc__)

SUFFIX = ".lagging.yaml"
NUMBER = re.compile(r"\d(?:[\d,.]*\d)?")


def path_for(paper: Path) -> Path:
    """STEM.lagging.yaml beside the manuscript."""
    return paper.with_name(f"{paper.stem}{SUFFIX}")


def squash(text: str) -> str:
    return " ".join(text.split())


def numbers(text: str) -> set[str]:
    """The numbers a passage holds, thousands separators dropped: 12,431 and 12431 are one number."""
    return {n.replace(",", "") for n in NUMBER.findall(text)}


def read(path: Path) -> list[dict]:
    """The file's entries, each {quote, why}; ValueError on a file that is not in that shape."""
    if not path.is_file():
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict) or not isinstance(data.get("numbers", []), list):
        raise ValueError(f"{path.name} must hold `numbers:`, a list of entries with `quote` and `why`.")
    out = []
    for i, entry in enumerate(data.get("numbers") or [], 1):
        if not isinstance(entry, dict) or not str(entry.get("quote") or "").strip() or not str(entry.get("why") or "").strip():
            raise ValueError(f"{path.name}: entry {i} needs `quote` (the passage, word for word) and `why`.")
        if extra := set(entry) - {"quote", "why", "since"}:
            raise ValueError(f"{path.name}: entry {i} has fields it does not know: {', '.join(sorted(extra))}.")
        out.append({"quote": str(entry["quote"]), "why": str(entry["why"]),
                     **({"since": str(entry["since"])} if entry.get("since") else {})})
    return out


def write(path: Path, entries: list[dict]) -> None:
    path.write_text(yaml.safe_dump({"numbers": entries}, allow_unicode=True, sort_keys=False, width=1000),
                    encoding="utf-8")


def found(entry: dict, text: str) -> bool:
    return squash(entry["quote"]) in squash(text)


def touches(entry: dict, quotes: list[str]) -> bool:
    """Whether a problem quoting these passages is about the listed number: a quote inside the listed passage or
    holding it, or one that gives every number the passage gives."""
    listed, wanted = squash(entry["quote"]), numbers(entry["quote"])
    for quote in quotes:
        q = squash(quote)
        if q and (q in listed or listed in q or (wanted and wanted <= numbers(q))):
            return True
    return False


def finding_quotes(finding: dict) -> list[str]:
    return [q for q in [finding.get("quote") or ""] + [e.get("quote", "") for e in finding.get("evidence", [])] if q]


def report(entries: list[dict], text: str, findings: list[dict]) -> list[dict]:
    """For each listed number: whether the manuscript still holds it, and the open problems that quote it."""
    out = []
    for entry in entries:
        ids = [f["id"] for f in findings if f.get("assessment") != "dismissed" and touches(entry, finding_quotes(f))]
        out.append({**entry, "found": found(entry, text), "findings": ids})
    return out


def limitation(entry: dict) -> str:
    return (f"The authors say this number lags the analysis and changes when it is rerun, so the run did not count it "
            f"against the paper: “{squash(entry['quote'])}” ({entry['why'].rstrip('.')}).")


def _paper_text(paper: Path) -> str:
    return paper.read_text(encoding="utf-8")


def _echo(data: object) -> None:
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


@app.command()
def add(paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript")],
        quote: Annotated[str, typer.Option(help="The passage that holds the number, word for word")],
        why: Annotated[str, typer.Option(help="Why it lags: which rerun moved it, when the text follows")],
        since: Annotated[str, typer.Option(help="When the analysis moved (a date)")] = "") -> None:
    """List a number known to lag the analysis."""
    path = path_for(paper)
    try:
        entries = read(path)
    except ValueError as exc:
        typer.echo(f"{exc}\nNothing was written.", err=True)
        raise typer.Exit(1) from exc
    if not numbers(quote):
        typer.echo("The passage holds no number; give the words around the number that lags.", err=True)
        raise typer.Exit(1)
    count = squash(_paper_text(paper)).count(squash(quote))
    if count != 1:
        typer.echo(f"The manuscript holds that passage {count} times; give it word for word, long enough to occur "
                   "once.", err=True)
        raise typer.Exit(1)
    if any(squash(e["quote"]) == squash(quote) for e in entries):
        typer.echo(f"{path.name} lists that passage already.", err=True)
        raise typer.Exit(1)
    entries.append({"quote": squash(quote), "why": why.strip(), **({"since": since} if since else {})})
    write(path, entries)
    _echo({"file": str(path), "numbers": len(entries)})


@app.command("list")
def list_(paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript")]) -> None:
    """The listed numbers, and whether the manuscript still holds each."""
    path = path_for(paper)
    try:
        entries = read(path)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    text = _paper_text(paper)
    listed = [{**e, "found": found(e, text)} for e in entries]
    refreshed = [e["quote"] for e in listed if not e["found"]]
    _echo({"file": str(path), "numbers": listed,
           **({"refreshed": refreshed, "hint": "the manuscript no longer holds these passages; take each out with "
               "lagging.py remove PAPER --quote ..."} if refreshed else {})})


@app.command()
def remove(paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript")],
           quote: Annotated[str, typer.Option(help="The listed passage")]) -> None:
    """Take a number out of the list once the text gives the analysis's value."""
    path = path_for(paper)
    try:
        entries = read(path)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1) from exc
    kept = [e for e in entries if squash(e["quote"]) != squash(quote)]
    if len(kept) == len(entries):
        typer.echo(f"{path.name} does not list that passage.", err=True)
        raise typer.Exit(1)
    write(path, kept)
    _echo({"file": str(path), "numbers": len(kept)})


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    app()
