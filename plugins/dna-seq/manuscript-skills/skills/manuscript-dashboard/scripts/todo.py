# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pydantic>=2.6", "markdown-it-py>=3", "pyyaml>=6"]
# ///
"""The authors' to-do marks, read by the next run.

    uv run --script todo.py show paper.todo.json
    uv run --script todo.py merge paper.todo.json --from ../v0.7/paper.todo.json
    uv run --script todo.py edits paper.todo.json --text paper.md --output RUN/manuscript-improve/todo-edits.json
    uv run --script todo.py mark RUN D1 --mark approved --reason "Chose: ask TimeTree for permission"

The dashboard's To-do tab lists what a run leaves for the authors (each decision only they can make, each applied edit
that asks them something, each proposal, each open blocker or major problem nothing else answers), and they mark each
one approved (do it, or keep it) or redundant (drop it, and do not raise it again), with an optional reason. The tab
saves the marks beside the manuscript as STEM.todo.json, one file for every run of the paper.

`show` lists the marks by run, approved first.

`merge` brings another copy's marks into the file the next run reads, as the tab's **Load marks from a file** does:
every mark of both, the later of two on one item. A project in rounds needs it: `rounds.py open` copies the marks
file into the new round's folder, and marks the authors save in the previous round's dashboard after that stay in
the previous round's folder. It writes only when the other copy adds or replaces a mark, and never drops one: the
file keeps no record of a mark taken back, so a mark only this copy holds is kept and listed (`only_here`).

`edits` turns the marked edits into the list `runs.py apply RUN --skill S --edits EDITS.json --by NAME` takes, checked
against the manuscript as it is now (its clean text, without revision marks):

- an approved proposal whose text before is in the manuscript once becomes that edit (an addition goes after its
  anchor, joined as revise.py joins it); one whose text after is there already is done;
- an edit marked redundant whose text after is in the manuscript once (an applied edit the authors want undone, or a
  proposal they took over with the corrected version) is undone; one whose text after is not there was not made;
- an approved applied edit is kept, which needs nothing.

Nothing is guessed: an edit whose text is not in the manuscript exactly once is listed as not placed, with why. The
approved decisions and problems are listed for the stages (`for_the_stages`), since each needs judgement rather
than a replacement, and so is every approved item that carries the authors' note (an answer to an edit's question,
say); what was marked redundant is for the adjudication to dismiss, with the authors' reason, when
the new run raises it again (collect.py lists the word-for-word restatements). An existing output is refused.

`mark` records an answer the authors gave in conversation rather than in the tab or the Decisions pane: a decision
asked in a session of its own, or answered in their own words. The pane and the tab read only the marks file, so an
answer left in a chat keeps the decision open everywhere. It finds the item by its ID in the run's adjudicated
inventory, writes the mark beside the manuscript with what the item said, and keeps every other mark.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

import typer

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
sys.path.insert(1, str(HERE.parents[2] / "manuscript-improve" / "scripts"))
import collect  # noqa: E402
import dashboard as viz  # noqa: E402
import revise  # noqa: E402

app = typer.Typer(add_completion=False)
SAID = {"approved": "approved it", "redundant": "marked it redundant"}


def read_file(path: Path) -> viz.MarksFile:
    return viz.MarksFile.model_validate_json(path.read_text(encoding="utf-8"))


def file_text(found: viz.MarksFile) -> str:
    """The file as the To-do tab writes it: its marks oldest first, two-space indents, a final newline."""
    marks = sorted(found.marks, key=lambda m: m.marked_at)
    return json.dumps({"schema_version": 1, "manuscript": found.manuscript,
                       "marks": [m.model_dump(mode="json") for m in marks]}, ensure_ascii=False, indent=2) + "\n"


def read_marks(path: Path, runs: list[str] | None = None) -> list[viz.Mark]:
    found = read_file(path)
    if runs and (unknown := sorted(set(runs) - {m.run_id for m in found.marks})):
        raise ValueError(f"{path.name} has no marks from run {', '.join(unknown)}.")
    return [m for m in found.marks if not runs or m.run_id in runs]


def reason(mark: viz.Mark) -> str:
    said = f"The authors {SAID[mark.mark]} in the To-do list of run {mark.run_id}"
    return f"{said}: {mark.reason.strip()}" if mark.reason.strip() else f"{said}."


def is_made(before: str, after: str, text: str) -> bool:
    """Whether TEXT holds an edit as made: its text after, and its text before only inside that (an edit that adds
    to a sentence keeps the sentence)."""
    return bool(after) and after in text and (not before or before not in text or before in after)


def with_space(text: str, at: int, end: int) -> tuple[int, int]:
    """A passage to take out, widened to the space or line break that joined it to what precedes it."""
    return len(text[:at].rstrip(" \n")), end


def edit_for(mark: viz.Mark, text: str) -> tuple[dict | None, str]:
    """The edit a marked change asks for in TEXT, or None with what is so instead."""
    def once(passage: str) -> int | None:
        return text.index(passage) if passage and text.count(passage) == 1 else None

    before, after, anchor = mark.before or "", mark.after or "", mark.anchor or ""
    if mark.mark == "approved":
        if mark.kind == "question":
            return None, "kept: an applied edit, already in the text"
        if is_made(before, after, text) or (not after and before and before not in text):
            return None, "done: the text is already as the edit leaves it"
        if not before:  # an addition: after its anchor, joined as the corrected version joins it
            if (at := once(anchor)) is None:
                return None, "not placed: its anchor passage is not in the text exactly once"
            end, addition = revise.insertion_point(text, at + len(anchor), after)
            return {"before": text[at:end], "after": text[at:end] + addition}, "approved: added"
        if (at := once(before)) is None:
            return None, f"not placed: its text before is {'in the text more than once' if before in text else 'not in the text'}"
        if not after:  # a deletion, with the space that joined it
            start, end = with_space(text, at, at + len(before))
            return {"before": text[start:end], "after": ""}, "approved: deleted"
        return {"before": before, "after": after}, "approved: made"
    # Redundant: undo it where the text holds it; an edit never made needs nothing.
    if not after:
        return None, ("not made: its text before is still in the text" if before in text
                      else "not placed: a deletion cannot be undone without the passage it followed")
    if not is_made(before, after, text):
        return None, "not made: the text does not hold it"
    if (at := once(after)) is None:
        return None, "not placed: its text after is in the text more than once"
    if not before:  # an addition: take it out with the space or break that joined it
        start, end = with_space(text, at, at + len(after))
        return {"before": text[start:end], "after": ""}, "redundant: undone"
    return {"before": after, "after": before}, "redundant: undone"


@app.command()
def show(marks: Annotated[Path, typer.Argument(exists=True, dir_okay=False)]) -> None:
    """The marks by run, approved first, each with its reason."""
    try:
        found = read_marks(marks)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    for run in dict.fromkeys(m.run_id for m in found):
        mine = [m for m in found if m.run_id == run]
        typer.echo(f"Run {run}: {sum(m.mark == 'approved' for m in mine)} approved, {sum(m.mark == 'redundant' for m in mine)} redundant")
        for m in sorted(mine, key=lambda m: m.mark):
            typer.echo(f"  {m.mark:<9} {m.kind:<8} {m.id}: {m.summary}" + (f" ({m.reason.strip()})" if m.reason.strip() else ""))


@app.command()
def merge(into: Annotated[Path, typer.Argument(dir_okay=False, help="The marks file the next run reads; made when missing")],
          source: Annotated[Path, typer.Option("--from", exists=True, dir_okay=False,
                                               help="Another copy of the marks, such as the previous round's")]) -> None:
    """Every mark of both copies in INTO, the later of two on one item, as the tab's Load marks from a file."""
    try:
        theirs = read_file(source)
        here = read_file(into) if into.is_file() else viz.MarksFile(schema_version=1, manuscript=theirs.manuscript)
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    marks = {viz.mark_key(m.run_id, m.kind, m.id): m for m in here.marks}
    only_here = sorted(set(marks) - {viz.mark_key(m.run_id, m.kind, m.id) for m in theirs.marks})
    taken = []
    for m in theirs.marks:
        key = viz.mark_key(m.run_id, m.kind, m.id)
        if key not in marks or m.marked_at > marks[key].marked_at:
            marks[key] = m
            taken.append(key)
    if taken:
        merged = viz.MarksFile(schema_version=1, manuscript=here.manuscript or theirs.manuscript, marks=list(marks.values()))
        into.parent.mkdir(parents=True, exist_ok=True)
        into.write_text(file_text(merged), encoding="utf-8")
    typer.echo(json.dumps({"file": str(into.resolve()), "from": str(source.resolve()), "written": bool(taken),
                           "taken": taken, "marks": len(marks), "only_here": only_here}, ensure_ascii=False, indent=2))


@app.command()
def edits(marks: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
          text: Annotated[Path, typer.Option("--text", exists=True, dir_okay=False, help="The manuscript as it is now")],
          output: Annotated[Path, typer.Option("--output", help="The EDITS.json for runs.py apply")],
          run: Annotated[list[str] | None, typer.Option("--run", help="Only this run's marks; repeatable")] = None) -> None:
    """The marked edits as the list runs.py apply takes, and the approved decisions and problems for the stages."""
    if output.exists():
        raise typer.BadParameter(f"{output.name} exists; write the next attempt as {viz.next_attempt(output, folder=False).name}.")
    try:
        found = read_marks(marks, run)
        clean = viz.revision_marks(text.read_text(encoding="utf-8"), text.suffix.lower(), text)[0]
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    made, outcomes, stages = [], [], []
    for mark in found:
        key = viz.mark_key(mark.run_id, mark.kind, mark.id)
        # An approved decision or problem needs a stage's judgement; so does a note on an approved edit (an answer to its
        # question, say).
        if mark.mark == "approved" and (mark.kind not in viz.CHANGE_KINDS or mark.reason.strip()):
            stages.append({"mark": key, "kind": mark.kind, "summary": mark.summary, "section": mark.section,
                           "action": mark.action, "note": mark.reason, "finding_ids": mark.finding_ids})
        if mark.kind not in viz.CHANGE_KINDS:
            continue
        edit, outcome = edit_for(mark, clean)
        outcomes.append({"mark": key, "outcome": outcome})
        if edit is not None:  # runs.py apply makes them in order, so the next is checked against this one's result
            made.append({**edit, "reason": reason(mark), "section": mark.section})
            clean = clean.replace(edit["before"], edit["after"], 1)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(made, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    typer.echo(json.dumps({"output": str(output.resolve()), "edits": len(made), "changes": outcomes,
                           "for_the_stages": stages}, ensure_ascii=False, indent=2))


def stage_decisions(run: Path) -> list[dict]:
    """The decisions the stages' own findings.json files hold, before the dashboard stage has adjudicated them: each under
    its stage's ID, which the adjudicated decision that links it takes the mark from (dashboard.own_mark)."""
    items = []
    for folder in sorted(p for p in run.glob("manuscript-*") if p.is_dir() and p.name not in collect.OWN):
        path = collect.newest_findings(folder)
        if path is None:
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"{path} does not read as JSON ({exc}).") from exc
        for f in (doc.get("findings") if isinstance(doc, dict) else None) or []:
            if isinstance(f, dict) and f.get("decision") is True and f.get("id") and f.get("summary"):
                items.append({"kind": "decision", "id": str(f["id"]), "summary": str(f["summary"]),
                              "section": str(f.get("section") or ""), "category": "", "quote": f.get("quote"),
                              "action": str(f.get("action") or ""), "before": None, "after": None, "anchor": None,
                              "finding_ids": [str(f["id"])], "stage": folder.name})
    return items


def run_items(run: Path) -> tuple[viz.Inventory | None, list[dict]]:
    """The run's adjudicated inventory and its to-do items, with the corrected version's questions where it has one;
    before the dashboard stage, no inventory and the decisions of the stages' own findings."""
    found = run / "manuscript-dashboard" / "findings.json"
    if not found.is_file():
        return None, stage_decisions(run)
    data = viz.Inventory.model_validate_json(found.read_text(encoding="utf-8"))
    folder = viz.newest_attempt(run / "manuscript-improve" / "revision", folder=True)
    revision = None
    if folder and (folder / "revision.json").is_file():
        revision = json.loads((folder / "revision.json").read_text(encoding="utf-8"))
    return data, viz.todo_items(data, revision)


@app.command()
def mark(run: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="The run folder")],
         item: Annotated[str, typer.Argument(help="The item's ID as the Decisions pane and the To-do tab show it: D1, JA-8")],
         verdict: Annotated[str, typer.Option("--mark", help="approved: the authors chose a change (an option, or the "
                                              "suggestion); redundant: they leave the text as it is")],
         said: Annotated[str, typer.Option("--reason", help="The authors' answer in their words, or the option they "
                                           "chose; the next run's stages take it as their note")] = "",
         kind: Annotated[str | None, typer.Option("--kind", help="decision, question, proposal or problem, where one "
                                                  "ID names two items")] = None) -> None:
    """Record an answer the authors gave in conversation, as the To-do tab and the Decisions pane would.

    A decision answered in a chat (asked in a session of its own, or written in the authors' words) is answered only
    once it is marked: the pane and the tab read the marks file and nothing else. Writes STEM.todo.json beside the
    manuscript, keeping every other mark; a later mark on the same item replaces this run's earlier one."""
    if verdict not in ("approved", "redundant"):
        raise typer.BadParameter("--mark is approved or redundant.")
    try:
        data = json.loads((run / "run.json").read_text(encoding="utf-8"))
        inventory, items = run_items(run)
        run_id = inventory.run_id if inventory else str(data["run_id"])
    except (ValueError, OSError, KeyError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    hits = [i for i in items if i["id"] == item and (kind is None or i["kind"] == kind)]
    if not hits:
        known = ", ".join(i["id"] for i in items if i["kind"] == "decision")
        raise typer.BadParameter(f"Run {run_id} leaves the authors no {kind or 'item'} {item}; its decisions "
                                 f"are {known or 'none'}."
                                 + ("" if inventory else " The dashboard stage has not run, so these are the stages' "
                                    "own decisions, under their stages' IDs."))
    if len(hits) > 1 and inventory is None:
        raise typer.BadParameter(f"{item} is a decision of {' and of '.join(i['stage'] for i in hits)}; mark it once the "
                                 "dashboard stage has given each its own ID.")
    if len(hits) > 1:
        raise typer.BadParameter(f"{item} names a {' and a '.join(i['kind'] for i in hits)}; say which with --kind.")
    one = hits[0]
    path = collect.marks_path(data, None)
    if path is None:
        raise typer.BadParameter(f"{run}/run.json names no manuscript, so there is no marks file beside it.")
    try:
        found = read_file(path) if path.is_file() else viz.MarksFile(schema_version=1, manuscript=Path(data["inputs"][0]["original"]).name)
    except (ValueError, OSError) as exc:  # a file the tab or the pane could not read either: never written over
        raise typer.BadParameter(f"{path}: the marks file does not read ({exc}); it is never written over.") from exc
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")  # as the pane writes it
    new = viz.Mark(run_id=run_id, kind=one["kind"], id=one["id"], mark=verdict, reason=said.strip(),
                   marked_at=now, summary=one["summary"], section=one["section"], category=one["category"],
                   quote=one["quote"], action=one["action"], before=one["before"], after=one["after"],
                   anchor=one["anchor"], finding_ids=one["finding_ids"])
    key = viz.mark_key(new.run_id, new.kind, new.id)
    was = next((m for m in found.marks if viz.mark_key(m.run_id, m.kind, m.id) == key), None)
    marks = [m for m in found.marks if viz.mark_key(m.run_id, m.kind, m.id) != key] + [new]
    path.write_text(file_text(viz.MarksFile(schema_version=1, manuscript=found.manuscript, marks=marks)), encoding="utf-8")
    typer.echo(json.dumps({"file": str(path.resolve()), "marked": key, "mark": verdict, "summary": new.summary,
                           "replaced": was.mark if was else None, "marks": len(marks)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
