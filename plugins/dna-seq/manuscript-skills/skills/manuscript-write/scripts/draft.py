# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Lock the outline of the chosen story, then check the draft written from it: every number traced, every gap marked.

    uv run --script draft.py outline FINDINGS.yaml STORIES.yaml OUTLINE.yaml --root REPO          # check and lock
    uv run --script draft.py trace DRAFT.md FINDINGS.yaml --root REPO --outline OUTLINE.yaml \
        --numbers NUMBERS.json                                                                   # exit 1 on a problem

`outline` reads OUTLINE.yaml (references/drafting.md): the story's id and one entry per paragraph, each with its
`section` (Introduction, Results, Discussion, Methods; an Abstract is optional), the one sentence it `says`, and for a
Results paragraph the `claims` it carries (row numbers of the story's matrix, from 1) and its `figure`. It fails on a
missing section, a paragraph that says nothing or more than one sentence, a Results paragraph that carries no claim,
a claim no paragraph carries, a claim row the story does not have, and a story `stories.yaml` lacks; a Results
paragraph with no figure or table is listed, not failed. A paragraph carrying a claim the matrix marks "needs analysis"
is listed as a gap the draft must mark. On no problem it writes OUTLINE.lock.json beside the outline: the outline's
digest, so the draft can show it was written from this outline.

`trace` reads the draft and lists:
- each number of the body (not a year, a reference list, a heading's numbering, a citation, a pointer such as
  "Figure 2" or "Table S4", or a number inside a word such as GRCh38) that no finding names and no file a finding
  names holds, as written or rounded at the precision written: untraced, a failure. In the Methods, a number no file
  holds (a parameter, a version) is listed to check by hand, not failed.
- each gap: a bracket that opens `[Analysis needed:` (no digits inside, so the integrity check's placeholder scan
  reads it as an unfinished fill-in), with its line; and each paragraph the outline says carries a "needs analysis"
  claim but whose text has no gap marker, as a failure.
- with --outline, an outline changed since it was locked: a failure (lock it again with `outline`).
With --numbers it writes NUMBERS.json: each traced number, its line, its sentence, the finding or file it came from.

Exit codes: 0 no problem (written), 1 a problem, 2 a usage error.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import typer
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stories as st  # noqa: E402  (this skill's own script, beside this one)

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__.split("\n\n")[0])

SECTIONS = ("Introduction", "Results", "Discussion", "Methods")
GAP = re.compile(r"\[Analysis needed:([^\[\]\n]*)\]", re.IGNORECASE)
POINTER = re.compile(r"\b(?:Supplementary\s+|Suppl\.\s+|Extended\s+Data\s+)?(?:Fig(?:ure)?s?\.?|Tables?|Notes?|Boxe?s?|"
                     r"Sections?|Eq(?:uation)?s?\.?|Steps?|Claims?|Panels?)\s+S?\d+[A-Za-z]?(?:\s*[-–,]\s*S?\d+[A-Za-z]?)*",
                     re.IGNORECASE)
CITATION = re.compile(r"\[\d+(?:\s*[-–,]\s*\d+)*\]|<sup>[\d,\s–-]+</sup>|\^\d+(?:[,–-]\d+)*\^")
BACK = re.compile(r"(?i)^(references?|bibliography|acknowledg\w*|funding|author contributions?|competing interests?|"
                  r"data availability|code availability)\b")
BODY_NUMBER = re.compile(r"(?<![\w.,−-])[-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?%?(?![\w])|(?<![\w.,−-])[-−]?\d+(?:\.\d+)?%?(?![\w.]\d|\w)")
YEAR = re.compile(r"^(?:19|20)\d{2}$")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _lock_path(outline: Path) -> Path:
    return outline.with_name(outline.stem + ".lock.json")


def _sentences(text: str) -> int:
    protected = re.sub(r"\b(?:e\.g|i\.e|et al|vs|Fig|Figs|cf|approx|ca)\.", "x", text.strip())
    return len([s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", protected) if s.strip()])


def outline_problems(outline: dict, story: dict | None, story_id: str) -> tuple[list[str], list[str], list[str]]:
    """(problems, notes, gaps): what fails, what is only listed, and the paragraphs that must carry a gap marker."""
    problems: list[str] = []
    notes: list[str] = []
    gaps: list[str] = []
    if story is None:
        return [f"stories.yaml has no story {story_id}"], notes, gaps
    paras = [p for p in outline.get("paragraphs") or [] if isinstance(p, dict)]
    if not paras:
        return ["the outline has no paragraphs"], notes, gaps
    present = {str(p.get("section") or "").strip().title() for p in paras}
    for s in SECTIONS:
        if s not in present:
            problems.append(f"no {s} paragraph")
    matrix = story.get("matrix") or []
    carried: set[int] = set()
    for n, p in enumerate(paras, 1):
        section = str(p.get("section") or "").strip().title()
        where = f"paragraph {n} ({section or 'no section'})"
        says = str(p.get("says") or "").strip()
        if not says:
            problems.append(f"{where}: says nothing; write the one sentence it says")
        elif _sentences(says) > 1:
            problems.append(f"{where}: says more than one sentence; split the paragraph or its point")
        claims = [c for c in p.get("claims") or []]
        for c in claims:
            if not isinstance(c, int) or not 1 <= c <= len(matrix):
                problems.append(f"{where}: claim {c} is no row of {story_id}'s matrix (1 to {len(matrix)})")
                continue
            carried.add(c)
            if matrix[c - 1].get("status") == "needs analysis":
                gaps.append(f"{where}: carries claim {c}, which needs an analysis: mark it [Analysis needed: ...]")
        if section == "Results":
            if not claims:
                problems.append(f"{where}: a Results paragraph carries no claim of the story")
            if not p.get("figure"):
                notes.append(f"{where}: names no figure or table")
    for c in range(1, len(matrix) + 1):
        if c not in carried:
            problems.append(f"claim {c} of {story_id} ({matrix[c - 1].get('claim')}) is in no paragraph")
    return problems, notes, gaps


@app.command()
def outline(findings: Path, stories: Path, outline_file: Path = typer.Argument(..., metavar="OUTLINE"),
            root: Path = typer.Option(..., "--root")) -> None:
    """Check the outline against the chosen story and lock it."""
    fs, ss, problems = st.problems_of(findings, stories, root.resolve(), 2, 4)
    data = st._load(outline_file) or {}
    if not isinstance(data, dict):
        raise typer.BadParameter(f"{outline_file}: expected a mapping with story and paragraphs")
    sid = str(data.get("story") or "")
    story = next((s for s in ss if str(s.get("id")) == sid), None)
    more, notes, gaps = outline_problems(data, story, sid)
    problems += more
    for n in notes:
        typer.echo(f"note: {n}")
    for g in gaps:
        typer.echo(f"gap: {g}")
    if problems:
        for p in problems:
            typer.echo(f"- {p}", err=True)
        raise typer.Exit(1)
    _lock_path(outline_file).write_text(json.dumps({"outline": outline_file.name, "story": sid,
                                                    "digest": _digest(outline_file)}, indent=2), encoding="utf-8")
    typer.echo(f"outline locked: {_lock_path(outline_file)}")


def _body_lines(text: str) -> list[tuple[int, str, str]]:
    """(line number, section, line) for the body: comments, code, tables' rules, headings and back matter left out."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.DOTALL)
    out, section, back, fence = [], "", False, False
    for n, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        heading = re.match(r"^#{1,6}\s+(?:\d+(?:\.\d+)*\.?\s+)?(.*\S)", line)
        if heading:
            title = heading.group(1).strip()
            back = bool(BACK.match(title))
            for s in SECTIONS + ("Abstract",):
                if title.lower().startswith(s.lower()):
                    section = s
            continue
        if back or not line.strip() or re.match(r"^\s*\|?\s*:?-{3,}", line):
            continue
        out.append((n, section, line))
    return out


def draft_numbers(text: str) -> list[tuple[int, str, str, str]]:
    """(line, section, number, the line) for every number of the body a reader takes as a result."""
    found = []
    for n, section, line in _body_lines(text):
        clean = GAP.sub(" ", line)
        clean = POINTER.sub(" ", clean)
        clean = CITATION.sub(" ", clean)
        clean = re.sub(r"\]\([^)]*\)|https?://\S+|`[^`]*`", " ", clean)
        for m in BODY_NUMBER.finditer(clean):
            value = m.group(0)
            if YEAR.match(value):
                continue
            found.append((n, section, value, line.strip()))
    return found


def _known(findings: list[dict], root: Path) -> tuple[list[tuple[str, str]], list[Path]]:
    values = [(str(num["value"]), str(f.get("id"))) for f in findings for num in f.get("numbers") or []
              if isinstance(num, dict) and "value" in num]
    files = sorted({(root / str(num["file"])).resolve() for f in findings for num in f.get("numbers") or []
                    if isinstance(num, dict) and num.get("file")})
    return values, [p for p in files if p.is_relative_to(root) and p.is_file()]


def trace_draft(text: str, findings: list[dict], root: Path) -> dict[str, list[dict]]:
    values, files = _known(findings, root)
    traced, untraced, by_hand = [], [], []
    for line, section, value, sentence in draft_numbers(text):
        d = st._decimal(value)
        source = None
        if d is not None:
            for v, fid in values:
                vd = st._decimal(v)
                if vd is not None and (vd == d or st._matches(value, vd)):
                    source = fid
                    break
            if source is None:
                for f in files:
                    if any(st._matches(value, x) for x in st.numbers_in(f)):
                        source = str(f.relative_to(root))
                        break
        row = {"value": value, "line": line, "section": section, "sentence": sentence[:300]}
        if source:
            traced.append({**row, "from": source})
        elif section == "Methods":
            by_hand.append(row)
        else:
            untraced.append(row)
    gaps = [{"line": n, "gap": m.group(1).strip()} for n, _, line in _body_lines(text) for m in GAP.finditer(line)]
    return {"traced": traced, "untraced": untraced, "by_hand": by_hand, "gaps": gaps}


def _paragraph_has_gap(text: str, says: str) -> bool | None:
    """Whether the draft paragraph closest to an outline sentence carries a gap marker (None: no paragraph found)."""
    want = set(re.findall(r"[a-z]{4,}", says.lower()))
    best, best_score = None, 0.0
    for para in re.split(r"\n\s*\n", text):
        words = set(re.findall(r"[a-z]{4,}", para.lower()))
        if not words or not want:
            continue
        score = len(want & words) / len(want)
        if score > best_score:
            best, best_score = para, score
    if best is None or best_score < 0.5:
        return None
    return bool(GAP.search(best))


@app.command()
def trace(draft: Path, findings: Path, root: Path = typer.Option(..., "--root"),
          outline_file: Path | None = typer.Option(None, "--outline"),
          stories: Path | None = typer.Option(None, "--stories", help="Needed with --outline to find the gaps."),
          numbers: Path | None = typer.Option(None, "--numbers", help="Write NUMBERS.json here."),
          json_out: Path | None = typer.Option(None, "--json")) -> None:
    """Check the draft: every number traced, every gap marked, written from the locked outline."""
    root = root.resolve()
    fs = st._items(st._load(findings), "findings")
    text = draft.read_text(encoding="utf-8")
    report = trace_draft(text, fs, root)
    problems = [f"line {u['line']}: {u['value']} is in no finding and no results file: {u['sentence'][:120]}"
                for u in report["untraced"]]
    if outline_file is not None:
        lock = _lock_path(outline_file)
        if not lock.is_file():
            problems.append(f"{outline_file} was never locked: run draft.py outline first")
        elif json.loads(lock.read_text(encoding="utf-8")).get("digest") != _digest(outline_file):
            problems.append(f"{outline_file} changed since it was locked: lock it again before drafting from it")
        if stories is not None:
            data = st._load(outline_file) or {}
            ss = st._items(st._load(stories), "stories")
            sid = str(data.get("story") or "")
            story = next((s for s in ss if str(s.get("id")) == sid), None)
            _, _, gaps = outline_problems(data, story, sid)
            paras = [p for p in data.get("paragraphs") or [] if isinstance(p, dict)]
            matrix = (story or {}).get("matrix") or []
            for n, p in enumerate(paras, 1):
                if any(isinstance(c, int) and 1 <= c <= len(matrix) and matrix[c - 1].get("status") == "needs analysis"
                       for c in p.get("claims") or []):
                    has = _paragraph_has_gap(text, str(p.get("says") or ""))
                    if has is False:
                        problems.append(f"outline paragraph {n} carries a claim that needs an analysis, and its "
                                        "paragraph in the draft has no [Analysis needed: ...] marker")
                    elif has is None:
                        problems.append(f"outline paragraph {n} ({str(p.get('says'))[:80]}) is not in the draft")
    report["problems"] = [{"problem": p} for p in problems]
    if numbers:
        numbers.write_text(json.dumps(report["traced"], indent=2, ensure_ascii=False), encoding="utf-8")
    if json_out:
        json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    typer.echo(f"{len(report['traced'])} numbers traced, {len(report['untraced'])} untraced, "
               f"{len(report['by_hand'])} in the Methods to check by hand, {len(report['gaps'])} gaps marked")
    for b in report["by_hand"]:
        typer.echo(f"check by hand: line {b['line']}: {b['value']}")
    for g in report["gaps"]:
        typer.echo(f"gap: line {g['line']}: {g['gap']}")
    if problems:
        for p in problems:
            typer.echo(f"- {p}", err=True)
        raise typer.Exit(1)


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
