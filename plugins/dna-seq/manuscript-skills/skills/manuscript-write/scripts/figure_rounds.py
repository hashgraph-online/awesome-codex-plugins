# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Rounds of drawing and reviewing the planned figures, until a fresh reviewer finds nothing major left.

    uv run --script figure_rounds.py start write/outline.yaml --root REPO --into write/figure-rounds
    uv run --script figure_rounds.py check write/outline.yaml --root REPO --into write/figure-rounds

`start` opens the next round, `INTO/round-N/`: `sheet.md` lays out every figure and table the outline plans (its
`file`, under a caption made of its name and what it `shows`); manuscript-figures' `figures.py inventory` renders
and measures it into `printed/` (each figure at its printed width, `sheet.png` in colour, greyscale and as colour-blind
readers see it, `view.png` for details; text size, line width, resolution, empty space); a plan with `width: page`
is measured at the page's width (`printed-page/`), and a PDF or SVG drawn beside a raster image (figure-1.pdf by
figure-1.png) is measured in its place, since only a vector file's text size can be measured; `round.json` keeps each
file's digest; `review.yaml` is the worksheet a fresh reviewer fills, and `brief.md` tells them how. The worksheet
holds, per figure, the measured problems already written in (`source: measured`) and, from round 2, the earlier
round's open problems under `earlier:` to say fixed, open or wont of. Options after `--` go to the inventory
(`--column-mm 89 --min-pt 7`).

`check` reads the latest round's `review.yaml` and refuses it unfinished: a figure with no verdict (keep or change),
a problem with no `what`, no severity (blocker, major, minor, or none for a measured note the reviewer sets aside
with a `why`) or, unless minor or none, no `fix`; an earlier blocker or major with no status, or wont with no why.
It names a figure the earlier round asked to change whose file is unchanged since, and gives each problem the
reviewer wrote without an id one. Then it writes `INTO/rounds.json`
(every round's counts, each figure's history) and exits 0 when no blocker or major is open (done), 1 while one is
and rounds remain (draw again: the list), 2 when the last allowed round still leaves one (stop: hand them to the
authors with the figures).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import typer
import yaml

app = typer.Typer(add_completion=False, no_args_is_help=True)

FIGURES_PY = Path(__file__).resolve().parents[2] / "manuscript-figures" / "scripts" / "figures.py"
VERDICTS = ("keep", "change")
SEVERITIES = ("blocker", "major", "minor", "none")
OPEN = ("blocker", "major")
STATUSES = ("fixed", "open", "wont")
MAX_TABLE_ROWS = 40
MEASURED = ("size", "file", "table")  # the sheet cites nothing, so the inventory's citation notes say nothing here

BRIEF = """# Reviewing the figures, round {n}

You are a reader of the paper's venue seeing these figures for the first time. You did not draw them, and you change
no file but `review.yaml`.

For each figure and table in `review.yaml`, open `<its folder>/sheet.png` (as printed: colour, greyscale, as
colour-blind readers see it) and `view.png` (details); a table is read in `sheet.md`. `printed/figures.md` (and `printed-page/` for page-wide figures) lists what
was measured; a raster image's text size is not measured, so judge it on the sheet. Its citation counts read the
sheet, which cites nothing: ignore them (the draft's citations are checked by `draft.py trace`). Judge it as printed, against what its plan says it shows (the caption in `sheet.md`):

- does it make the one point its caption says, at a glance, and is that point visible in the data drawn?
- can every label, tick and legend be read at the printed size; are axes named with units; is anything cut off?
- does it still read in greyscale and to colour-blind readers; is colour used for meaning, not decoration?
- clutter, empty space, panels that could merge or go to the supplement, a better form (a table for a few numbers);
- a number on it that disagrees with its caption or another figure.

Write each problem under its figure: `what` (what a reader sees, quoting the figure's words), `severity` (blocker: it
misleads or cannot be read; major: a reader misses its point or works for it; minor: polish), and `fix` (the change to
the drawing, concrete enough to make without asking). A measured problem already written in gets a severity too, or
`none` with a `why` when the measurement misleads (a glyph outline, say). Set `verdict: keep` when nothing blocker
or major is left on it, else `change`. {earlier}
Then run `figure_rounds.py check` and fix what it refuses.
"""

EARLIER = ("Under `earlier:` are the problems the round before left open: for each, `status: fixed` when the figure "
           "no longer has it, `open` when it still does (write it again under `problems` only if it changed), or "
           "`wont` with a `why` when it should not be fixed.")


def figure_plans(outline: dict) -> dict[str, dict]:
    plans = outline.get("figures") or {}
    return {str(k): v for k, v in plans.items() if isinstance(v, dict)} if isinstance(plans, dict) else {}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def digest(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def rounds_of(into: Path) -> list[Path]:
    found = [p for p in into.glob("round-*") if p.is_dir() and re.fullmatch(r"round-\d+", p.name)]
    return sorted(found, key=lambda p: int(p.name.split("-")[1]))


def csv_table(path: Path) -> str:
    rows = list(csv.reader(io.StringIO(path.read_text(encoding="utf-8"))))
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows[: MAX_TABLE_ROWS + 1]]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n".join(lines)


def table_body(path: Path) -> str:
    """A table file's pipe table: a CSV converted, a Markdown file's table lines (its own caption left out)."""
    if path.suffix.lower() in (".csv", ".tsv"):
        return csv_table(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    return "\n".join(line for line in lines if line.lstrip().startswith("|"))


VECTOR = (".pdf", ".svg", ".eps")


def measured_file(file: Path) -> Path:
    """The file to render and measure: a vector twin beside a raster image (figure-1.pdf by figure-1.png), whose text
    size and line widths can be measured, else the file itself."""
    if file.suffix.lower() in VECTOR:
        return file
    return next((file.with_suffix(s) for s in VECTOR if file.with_suffix(s).is_file()), file)


def is_page(plan: dict) -> bool:
    return str(plan.get("width") or "column").strip().lower() in ("page", "full", "wide", "double")


def sheet_markdown(plans: dict[str, dict], root: Path, sheet_dir: Path) -> str:
    out = ["# The planned figures and tables", ""]
    for name, plan in plans.items():
        caption = f"{name}. {' '.join(str(plan.get('shows') or '').split())}"
        file = measured_file(root / str(plan.get("file") or ""))
        if name.lower().startswith("table"):
            out += [f"**{caption}**", "", table_body(file) if file.is_file() else "(not drawn)", ""]
        else:
            rel = Path(_relative(file, sheet_dir)).as_posix() if file.is_file() else "missing.png"
            out += [f"![{caption}]({rel})", ""]
    return "\n".join(out)


def _relative(path: Path, start: Path) -> str:
    import os
    return os.path.relpath(path.resolve(), start.resolve())


def _option(args: list[str], name: str, default: str) -> str:
    for i, a in enumerate(args):
        if a == name and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(name + "="):
            return a.split("=", 1)[1]
    return default


def _without(args: list[str], name: str) -> list[str]:
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a == name:
            skip = True
        elif not a.startswith(name + "="):
            out.append(a)
    return out


def run_inventory(sheet: Path, out: Path, extra: list[str]) -> subprocess.CompletedProcess:
    cmd = ["uv", "run", "--script", str(FIGURES_PY), "inventory", str(sheet), "--output-dir", str(out), *extra]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")


def _load(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else None
    return data if isinstance(data, dict) else {}


def open_problems(review: dict) -> list[dict]:
    """The problems a review leaves open: its own blocker or major ones, and earlier ones it says are still open."""
    out = []
    for name, entry in (review.get("figures") or {}).items():
        entry = entry or {}
        for p in entry.get("problems") or []:
            if isinstance(p, dict) and p.get("severity") in OPEN:
                out.append({"figure": name, **{k: p.get(k) for k in ("id", "what", "severity", "fix")}})
        for e in entry.get("earlier") or []:
            if isinstance(e, dict) and e.get("status") == "open" and e.get("severity") in OPEN:
                if not any(o.get("id") == e.get("id") for o in out):
                    out.append({"figure": name, **{k: e.get(k) for k in ("id", "what", "severity", "fix")}})
    return out


@app.command(context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
def start(ctx: typer.Context, outline_file: Path = typer.Argument(..., metavar="OUTLINE"),
          root: Path = typer.Option(..., "--root"), into: Path = typer.Option(..., "--into")) -> None:
    """Open the next round: the sheet, the figures rendered and measured as printed, the reviewer's worksheet."""
    root = root.resolve()
    plans = figure_plans(_load(outline_file))
    if not plans:
        typer.echo(f"{outline_file} plans no figures or tables (figures:)")
        raise typer.Exit(1)
    previous = rounds_of(into)
    n = int(previous[-1].name.split("-")[1]) + 1 if previous else 1
    if previous and review_problems(_load(previous[-1] / "review.yaml"), round_plans(previous[-1], plans)):
        typer.echo(f"{previous[-1] / 'review.yaml'} is not finished: its reviewer fills it and `check` passes it first")
        raise typer.Exit(1)
    here = into / f"round-{n}"
    here.mkdir(parents=True)
    ignore = into / ".gitignore"
    if not ignore.is_file():  # the renders are made again from the figures; the reviews are the record
        ignore.write_text("round-*/printed/\nround-*/printed-page/\n", encoding="utf-8")
    extra = list(ctx.args)
    page_mm = _option(extra, "--page-mm", "178")
    column = {k: v for k, v in plans.items() if not is_page(v)}
    page = {k: v for k, v in plans.items() if is_page(v)}
    measured: dict = {"items": [], "findings": []}
    for group, sheet_name, out_name, widths in ((column, "sheet.md", "printed", []),
                                                (page, "sheet-page.md", "printed-page", ["--column-mm", page_mm])):
        if not group:
            continue
        sheet = here / sheet_name
        sheet.write_text(sheet_markdown(group, root, here), encoding="utf-8")
        done = run_inventory(sheet, here / out_name, [*_without(extra, "--column-mm"), *widths] if widths else extra)
        if done.returncode != 0:
            typer.echo(f"figures.py inventory failed:\n{done.stdout}{done.stderr}")
            raise typer.Exit(1)
        got = json.loads((here / out_name / "figures.json").read_text(encoding="utf-8"))
        for r in got.get("items", []):
            for f in r.get("files", []):
                for key in ("view", "sheet", "column"):
                    if key in f:
                        f[key] = f"{out_name}/{f[key]}"
        measured["items"] += got.get("items", [])
        measured["findings"] += got.get("findings", [])
    folders = {r["id"]: (r["files"][0]["view"].rsplit("/", 1)[0] if r.get("files") and "view" in r["files"][0] else None)
               for r in measured.get("items", [])}
    notes: dict[str, list[str]] = {}
    for f in measured.get("findings", []):
        if f.get("figure") and f.get("check") in MEASURED:
            notes.setdefault(str(f["figure"]), []).append(f["note"])
    before = _load(previous[-1] / "review.yaml") if previous else {}
    figures, record = {}, {}
    for name, plan in plans.items():
        file = root / str(plan.get("file") or "")
        record[name] = {"file": plan.get("file"), "sha256": digest(file)}
        problems = [{"id": f"R{n}-{slug(name)}-{k}", "what": note, "source": "measured", "severity": "", "fix": ""}
                    for k, note in enumerate(notes.get(name, []), 1)]
        entry = {"folder": folders.get(name), "verdict": "", "problems": problems}
        earlier = [{**{k: p.get(k) for k in ("id", "what", "severity", "fix")}, "status": "", "why": ""}
                   for p in open_problems(before) if p["figure"] == name]
        if earlier:
            entry["earlier"] = earlier
        figures[name] = entry
    (here / "round.json").write_text(json.dumps({"round": n, "files": record}, indent=2), encoding="utf-8")
    (here / "review.yaml").write_text(yaml.safe_dump({"round": n, "figures": figures}, sort_keys=False,
                                                     allow_unicode=True, width=120), encoding="utf-8")
    (here / "brief.md").write_text(BRIEF.format(n=n, earlier=EARLIER if previous else ""), encoding="utf-8")
    typer.echo(json.dumps({"round": n, "folder": str(here), "figures": len(plans),
                           "measured_problems": sum(len(v) for v in notes.values()),
                           "earlier_open": sum(len(v.get("earlier", [])) for v in figures.values())}, indent=2))
    typer.echo(f"next: a fresh reviewer fills {here / 'review.yaml'} by {here / 'brief.md'}, then `check`")


def round_plans(folder: Path, plans: dict[str, dict]) -> dict[str, dict]:
    """The figures a round laid out (its round.json), which the outline may have renamed or dropped since."""
    record = folder / "round.json"
    if not record.is_file():
        return plans
    names = json.loads(record.read_text(encoding="utf-8")).get("files") or {}
    return {k: plans.get(k, {}) for k in names}


def name_problems(review: dict, n: int) -> bool:
    """Give each problem the reviewer wrote without an id one (R2-figure-1-own-1), so the next round can answer it."""
    changed = False
    for name, entry in (review.get("figures") or {}).items():
        mine = [p for p in (entry or {}).get("problems") or [] if isinstance(p, dict) and not p.get("id")]
        for k, p in enumerate(mine, 1):
            p["id"] = f"R{n}-{slug(name)}-own-{k}"
            changed = True
    return changed


def review_problems(review: dict, plans: dict[str, dict]) -> list[str]:
    out = []
    figures = review.get("figures") or {}
    for name in plans:
        if name not in figures:
            out.append(f"{name}: not in review.yaml")
    for name, entry in figures.items():
        entry = entry or {}
        if entry.get("verdict") not in VERDICTS:
            out.append(f"{name}: verdict must be one of {', '.join(VERDICTS)}")
        for p in entry.get("problems") or []:
            pid = p.get("id") or "a problem"
            if not str(p.get("what") or "").strip():
                out.append(f"{name}, {pid}: no what")
            sev = p.get("severity")
            if sev not in SEVERITIES:
                out.append(f"{name}, {pid}: severity must be one of {', '.join(SEVERITIES)}")
            elif sev == "none" and not str(p.get("why") or "").strip():
                out.append(f"{name}, {pid}: severity none needs a why")
            elif sev == "none" and p.get("source") != "measured":
                out.append(f"{name}, {pid}: only a measured problem is set aside with severity none")
            elif sev in OPEN and not str(p.get("fix") or "").strip():
                out.append(f"{name}, {pid}: a {sev} problem needs a fix")
        for e in entry.get("earlier") or []:
            if e.get("status") not in STATUSES:
                out.append(f"{name}, earlier {e.get('id')}: status must be one of {', '.join(STATUSES)}")
            elif e.get("status") == "wont" and not str(e.get("why") or "").strip():
                out.append(f"{name}, earlier {e.get('id')}: wont needs a why")
        if entry.get("verdict") == "keep" and any(p.get("severity") in OPEN for p in entry.get("problems") or []):
            out.append(f"{name}: verdict keep with a blocker or major problem open")
    return out


@app.command()
def check(outline_file: Path = typer.Argument(..., metavar="OUTLINE"), root: Path = typer.Option(..., "--root"),
          into: Path = typer.Option(..., "--into"), max_rounds: int = typer.Option(3, "--max-rounds")) -> None:
    """Check the latest round's review; say done, draw again, or stop; write rounds.json."""
    plans = figure_plans(_load(outline_file))
    rounds = rounds_of(into)
    if not rounds:
        typer.echo(f"no round under {into}: run start first")
        raise typer.Exit(1)
    last = rounds[-1]
    plans = round_plans(last, plans)
    review = _load(last / "review.yaml")
    if name_problems(review, int(last.name.split("-")[1])):
        (last / "review.yaml").write_text(yaml.safe_dump(review, sort_keys=False, allow_unicode=True, width=120),
                                          encoding="utf-8")
    problems = review_problems(review, plans)
    if len(rounds) > 1:
        then = json.loads((rounds[-2] / "round.json").read_text(encoding="utf-8"))["files"]
        now = json.loads((last / "round.json").read_text(encoding="utf-8"))["files"]
        asked = (_load(rounds[-2] / "review.yaml").get("figures") or {})
        for name, entry in asked.items():
            if (entry or {}).get("verdict") == "change" and name in now and now[name]["sha256"] == then.get(name, {}).get("sha256"):
                problems.append(f"{name}: round {len(rounds) - 1} asked for a change and its file is unchanged since: "
                                "draw it again, or answer each earlier problem as wont with a why")
    if problems:
        typer.echo("\n".join(f"- {p}" for p in problems))
        raise typer.Exit(1)
    history = []
    for r in rounds:
        rv = _load(r / "review.yaml")
        figs = rv.get("figures") or {}
        history.append({"round": int(r.name.split("-")[1]),
                        "verdicts": {k: (v or {}).get("verdict") for k, v in figs.items()},
                        "problems": {s: sum(1 for v in figs.values() for p in (v or {}).get("problems") or []
                                            if p.get("severity") == s) for s in SEVERITIES},
                        "open": len(open_problems(rv)) if (r / "review.yaml").is_file() else None})
    left = open_problems(review)
    state = "done" if not left else "stop" if len(rounds) >= max_rounds else "draw again"
    (into / "rounds.json").write_text(json.dumps({"state": state, "rounds": history, "open": left}, indent=2,
                                                 ensure_ascii=False), encoding="utf-8")
    if state == "done":
        typer.echo(f"done: no blocker or major problem open after {len(rounds)} round(s)")
        return
    typer.echo(("stop: the last allowed round still leaves these; show them to the authors with the figures"
                if state == "stop" else f"draw again: fix these in the drawing scripts, redraw, then start round {len(rounds) + 1}"))
    for p in left:
        typer.echo(f"- {p['figure']} ({p['severity']}, {p['id']}): {p['what']} -> {p.get('fix') or ''}")
    raise typer.Exit(2 if state == "stop" else 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    app()
