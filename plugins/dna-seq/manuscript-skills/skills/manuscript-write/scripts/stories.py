# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6"]
# ///
"""Check the findings and the candidate stories of manuscript-write, show them side by side, and record the choice.

A finding is one result in one sentence, each of its numbers traced to the file it came from. A story is a plot made
of findings: an And-But-Therefore sentence, a title, the findings in order and those it leaves out, its
claims-evidence matrix, the analyses it still needs, its readers and its weakest link. Formats and the method:
references/stories.md.

    uv run --script stories.py check FINDINGS.yaml STORIES.yaml --root REPO    # exit 1 on a problem
    uv run --script stories.py show FINDINGS.yaml STORIES.yaml --md stories.md  # side by side, for the authors
    uv run --script stories.py choose FINDINGS.yaml STORIES.yaml --story S2 --by authors \
        --why "the authors' words" --out CLAIMS.md                              # the claim plan

`check` (also run first by `show` and `choose`, which refuse on a problem):
- a finding has an id (F1, F2, ...), a statement, and each number a `value` and a `file` under --root that holds it:
  the value as written, or a number in the file that rounds to it at the value's own precision (0.62 matches 0.6213;
  a percentage also matches its fraction, 62% matching 0.6213). A number with no file, or a file that lacks it, fails:
  no number is written from memory.
- two to four stories (`--min`, `--max`), each with an id (S1, ...), an And-But-Therefore sentence (`abt`, with "but"
  and "therefore" or "so"), a title, its findings in order, every other finding accounted for in `left_out` with
  where it goes (supplement, another paper, dropped), a matrix whose rows name findings that exist and a status
  (supported, partly, needs analysis), a supported row backed by at least one finding, each "needs analysis" row met
  by a `todo` entry with `for_claim` its row number (from 1), `why` (comparison, control, baseline, replication,
  mechanism, or another reason in words) and `if_negative` (what a negative result does to the story), and a
  `weakest_link`.
- a story whose `selected_on` names a held-out or test result is flagged: a story chosen for its best number is
  post-hoc selection, and the claim plan says so.

Exit codes: 0 no problem (for show and choose: written), 1 a problem, 2 a usage error.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import typer
import yaml

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__.split("\n\n")[0])

STATUSES = ("supported", "partly", "needs analysis")
WHERE = ("supplement", "another paper", "dropped")
WHY = ("comparison", "control", "baseline", "replication", "mechanism")
NUMBER = re.compile(r"[-−+]?\d{1,3}(?:,\d{3})+(?![\d,])(?:\.\d+)?|[-−+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
# In a CSV a comma separates fields, never thousands.
PLAIN_NUMBER = re.compile(r"[-−+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
MAX_READ = 50 * 1024 * 1024


def _load(path: Path) -> object:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise typer.BadParameter(f"{path}: {exc}") from exc


def _items(data: object, key: str) -> list[dict]:
    if isinstance(data, dict):
        data = data.get(key, [])
    return [x for x in (data or []) if isinstance(x, dict)] if isinstance(data, list) else []


def _decimal(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace("−", "-").replace(",", "").rstrip("%"))
    except InvalidOperation:
        return None


def _matches(value: str, found: Decimal) -> bool:
    """Whether a number found in a file is the value as written: equal, or equal once rounded to its precision."""
    want = _decimal(value)
    if want is None:
        return False
    exponent = want.as_tuple().exponent
    places = Decimal(1).scaleb(exponent if isinstance(exponent, int) else 0)
    candidates = [found]
    if value.strip().endswith("%"):
        candidates.append(found * 100)
    for c in candidates:
        try:
            if c == want or c.quantize(places) == want:
                return True
        except InvalidOperation:
            continue
    return False


_cache: dict[Path, list[Decimal]] = {}


def numbers_in(path: Path) -> list[Decimal]:
    if path not in _cache:
        text = path.read_text(encoding="utf-8", errors="replace") if path.stat().st_size <= MAX_READ else ""
        found = []
        rx = PLAIN_NUMBER if path.suffix.lower() == ".csv" else NUMBER
        for m in rx.finditer(text):
            d = _decimal(m.group(0))
            if d is not None and d.is_finite():
                found.append(d)
        _cache[path] = found
    return _cache[path]


def check_findings(findings: list[dict], root: Path) -> list[str]:
    problems = []
    seen = set()
    for n, f in enumerate(findings, 1):
        fid = str(f.get("id") or "")
        where = fid or f"finding {n}"
        if not re.fullmatch(r"F\d+", fid):
            problems.append(f"{where}: needs an id F1, F2, ...")
        if fid in seen:
            problems.append(f"{where}: id used twice")
        seen.add(fid)
        if not str(f.get("statement") or "").strip():
            problems.append(f"{where}: needs a statement, the result in one sentence")
        for k, num in enumerate(f.get("numbers") or [], 1):
            if not isinstance(num, dict) or "value" not in num:
                problems.append(f"{where}: number {k} needs a value and the file it came from")
                continue
            value, file = str(num["value"]), num.get("file")
            if not file:
                problems.append(f"{where}: {value} names no file; no number is written from memory")
                continue
            path = (root / str(file)).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                problems.append(f"{where}: {value}: no file {file} under the repository")
                continue
            if not any(_matches(value, d) for d in numbers_in(path)):
                problems.append(f"{where}: {value} is not in {file}, as written or rounded")
    return problems


def _claims_word(abt: str) -> bool:
    words = set(re.findall(r"[a-z]+", abt.lower()))
    return "but" in words and bool(words & {"therefore", "so", "thus", "hence"})


def check_stories(stories: list[dict], findings: list[dict], least: int = 2, most: int = 4) -> list[str]:
    problems = []
    ids = {str(f.get("id")) for f in findings}
    if not least <= len(stories) <= most:
        problems.append(f"{len(stories)} stories: write {least} to {most}, so the authors choose between real options")
    seen = set()
    for n, s in enumerate(stories, 1):
        sid = str(s.get("id") or "")
        where = sid or f"story {n}"
        if not re.fullmatch(r"S\d+", sid):
            problems.append(f"{where}: needs an id S1, S2, ...")
        if sid in seen:
            problems.append(f"{where}: id used twice")
        seen.add(sid)
        if not _claims_word(str(s.get("abt") or "")):
            problems.append(f"{where}: its abt must read And-But-Therefore (a 'but' and a 'therefore' or 'so')")
        if not str(s.get("title") or "").strip():
            problems.append(f"{where}: needs a draft title carrying its one central contribution")
        used = [str(x) for x in s.get("findings") or []]
        if not used:
            problems.append(f"{where}: strings no findings together")
        for x in used:
            if x not in ids:
                problems.append(f"{where}: uses {x}, which is no finding")
        left = {}
        for item in s.get("left_out") or []:
            if not isinstance(item, dict) or str(item.get("where")) not in WHERE:
                problems.append(f"{where}: each left_out entry names a finding and where it goes ({', '.join(WHERE)})")
                continue
            left[str(item.get("finding"))] = item["where"]
        for x in sorted(ids - set(used) - set(left), key=lambda i: int(i[1:]) if i[1:].isdigit() else 0):
            problems.append(f"{where}: says nothing of {x}: use it or put it in left_out with where it goes")
        for x in sorted(set(used) & set(left)):
            problems.append(f"{where}: both uses and leaves out {x}")
        matrix = [r for r in s.get("matrix") or [] if isinstance(r, dict)]
        if not matrix:
            problems.append(f"{where}: needs its claims-evidence matrix")
        todo = [t for t in s.get("todo") or [] if isinstance(t, dict)]
        for r_n, row in enumerate(matrix, 1):
            status = str(row.get("status"))
            if not str(row.get("claim") or "").strip():
                problems.append(f"{where}: matrix row {r_n} states no claim")
            if status not in STATUSES:
                problems.append(f"{where}: matrix row {r_n}: status is one of {', '.join(STATUSES)}")
            evidence = [str(e) for e in row.get("evidence") or []]
            for e in evidence:
                if e not in ids:
                    problems.append(f"{where}: matrix row {r_n} cites {e}, which is no finding")
            if status in ("supported", "partly") and not evidence:
                problems.append(f"{where}: matrix row {r_n} is {status} with no finding behind it")
            if status == "needs analysis" and not any(t.get("for_claim") == r_n for t in todo):
                problems.append(f"{where}: matrix row {r_n} needs an analysis no todo entry names (for_claim: {r_n})")
        for t_n, t in enumerate(todo, 1):
            if not str(t.get("analysis") or "").strip():
                problems.append(f"{where}: todo {t_n} names no analysis")
            if not str(t.get("why") or "").strip():
                problems.append(f"{where}: todo {t_n}: why the story needs it ({', '.join(WHY)}, or in words)")
            if not str(t.get("if_negative") or "").strip():
                problems.append(f"{where}: todo {t_n}: say what a negative result does to the story")
        if not str(s.get("weakest_link") or "").strip():
            problems.append(f"{where}: name its weakest link, the claim that rests on the least")
    return problems


def _posthoc(story: dict) -> bool:
    return bool(re.search(r"(?i)\b(held[- ]out|test(?:ing)? set|test split|validation set)\b",
                          str(story.get("selected_on") or "")))


def problems_of(findings_path: Path, stories_path: Path, root: Path, least: int, most: int
                ) -> tuple[list[dict], list[dict], list[str]]:
    findings = _items(_load(findings_path), "findings")
    stories = _items(_load(stories_path), "stories")
    if not findings:
        return findings, stories, [f"{findings_path}: no findings"]
    return findings, stories, check_findings(findings, root) + check_stories(stories, findings, least, most)


def _finding_text(findings: list[dict], fid: str) -> str:
    f = next((f for f in findings if str(f.get("id")) == fid), {})
    return str(f.get("statement") or "")


def show_markdown(findings: list[dict], stories: list[dict]) -> str:
    out = ["# The candidate stories", "",
           f"{len(stories)} stories from {len(findings)} findings. Each is a different paper: the findings it strings "
           "together, what it leaves out, what it still needs.", ""]
    out += ["| | " + " | ".join(str(s["id"]) for s in stories) + " |", "|---|" + "---|" * len(stories)]
    rows = (("Title", lambda s: s.get("title")), ("And, But, Therefore", lambda s: s.get("abt")),
            ("Findings used", lambda s: ", ".join(str(x) for x in s.get("findings") or [])),
            ("Left out", lambda s: ", ".join(f"{i.get('finding')} ({i.get('where')})" for i in s.get("left_out") or [])
             or "—"),
            ("Claims supported", lambda s: sum(1 for r in s.get("matrix") or [] if r.get("status") == "supported")),
            ("Analyses still needed", lambda s: len(s.get("todo") or [])),
            ("Readers", lambda s: s.get("readers") or "—"), ("Weakest link", lambda s: s.get("weakest_link")))
    for name, get in rows:
        cells = []
        for s in stories:
            value = get(s)
            cells.append(("—" if value in (None, "") else str(value)).replace("|", "/").replace("\n", " "))
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    for s in stories:
        out += ["", f"## {s['id']}: {s.get('title')}", "", f"*{s.get('abt')}*", ""]
        if _posthoc(s):
            out += [f"Chosen on {s.get('selected_on')}: a story picked for a held-out or test result is post-hoc "
                    "selection; say so if it is chosen.", ""]
        out += ["| # | Claim | Evidence | Status | Section |", "|---|---|---|---|---|"]
        for n, r in enumerate(s.get("matrix") or [], 1):
            ev = ", ".join(str(e) for e in r.get("evidence") or []) or "—"
            out.append(f"| {n} | {str(r.get('claim')).replace('|', '/')} | {ev} | {r.get('status')} | "
                       f"{r.get('section') or '—'} |")
        todo = s.get("todo") or []
        if todo:
            out += ["", "Still to run:", ""]
            for t in todo:
                cost = f" Cost: {t['cost']}." if t.get("cost") else ""
                out.append(f"- **{t.get('analysis')}** (for claim {t.get('for_claim')}; {t.get('why')}). "
                           f"If negative: {t.get('if_negative')}.{cost}")
        out += ["", f"Weakest link: {s.get('weakest_link')}"]
    out += ["", "## The findings", ""] + [f"- **{f.get('id')}** {f.get('statement')}" for f in findings]
    return "\n".join(out) + "\n"


def claims_markdown(findings: list[dict], stories: list[dict], chosen: dict, by: str, why: str) -> str:
    out = ["# Claim plan", "",
           f"Story {chosen['id']}, chosen by {'the authors' if by == 'authors' else 'manuscript-write in automatic mode'}"
           f" on {date.today().isoformat()}: {why}", "", f"**{chosen.get('title')}**", "", f"*{chosen.get('abt')}*", ""]
    if _posthoc(chosen):
        out += [f"Chosen on {chosen.get('selected_on')}, a held-out or test result: post-hoc selection, to be said in "
                "the paper or replaced by a result fixed in advance.", ""]
    out += ["## Claims", "", "| # | Claim | Evidence | Status | Section |", "|---|---|---|---|---|"]
    for n, r in enumerate(chosen.get("matrix") or [], 1):
        ev = "; ".join(f"{e}: {_finding_text(findings, str(e))}" for e in r.get("evidence") or []) or "—"
        out.append(f"| {n} | {str(r.get('claim')).replace('|', '/')} | {ev.replace('|', '/')} | {r.get('status')} | "
                   f"{r.get('section') or '—'} |")
    out += ["", "## Analyses still needed", ""]
    out += [f"- [ ] {t.get('analysis')} (claim {t.get('for_claim')}; {t.get('why')}). If negative: {t.get('if_negative')}."
            + (f" Cost: {t['cost']}." if t.get("cost") else "") for t in chosen.get("todo") or []] or ["None."]
    out += ["", "## Left out", ""]
    out += [f"- {i.get('finding')} ({i.get('where')}): {_finding_text(findings, str(i.get('finding')))}"
            for i in chosen.get("left_out") or []] or ["Nothing."]
    out += ["", f"Weakest link: {chosen.get('weakest_link')}", "", "## The other stories", ""]
    for s in stories:
        if s is chosen:
            continue
        out.append(f"- {s['id']}, *{s.get('title')}*: {s.get('abt')} It would still need "
                   f"{len(s.get('todo') or [])} analyses; weakest link: {s.get('weakest_link')}")
    return "\n".join(out) + "\n"


def _refuse_on(problems: list[str]) -> None:
    if problems:
        for p in problems:
            typer.echo(f"- {p}", err=True)
        raise typer.Exit(1)


@app.command()
def check(findings: Path, stories: Path, root: Path = typer.Option(..., "--root", help="The research repository."),
          least: int = typer.Option(2, "--min"), most: int = typer.Option(4, "--max"),
          json_out: Path | None = typer.Option(None, "--json")) -> None:
    """Check the findings (every number traced) and the stories."""
    _, _, problems = problems_of(findings, stories, root.resolve(), least, most)
    if json_out:
        json_out.write_text(json.dumps({"problems": problems}, indent=2, ensure_ascii=False), encoding="utf-8")
    if problems:
        _refuse_on(problems)
    typer.echo("no problem")


@app.command()
def show(findings: Path, stories: Path, root: Path = typer.Option(..., "--root"),
         md_out: Path | None = typer.Option(None, "--md")) -> None:
    """The stories side by side, for the authors to choose (interview) or for the record (automatic)."""
    fs, ss, problems = problems_of(findings, stories, root.resolve(), 2, 4)
    _refuse_on(problems)
    text = show_markdown(fs, ss)
    if md_out:
        md_out.write_text(text, encoding="utf-8")
    typer.echo(text, nl=False)


@app.command()
def choose(findings: Path, stories: Path, story: str = typer.Option(..., "--story"),
           by: str = typer.Option(..., "--by", help="authors (interview) or automatic"),
           why: str = typer.Option(..., "--why", help="The authors' words, or the automatic mode's reason."),
           root: Path = typer.Option(..., "--root"), out: Path = typer.Option(..., "--out")) -> None:
    """Write the claim plan for the chosen story, the others kept beside it."""
    if by not in ("authors", "automatic"):
        raise typer.BadParameter("--by is authors or automatic")
    if not why.strip():
        raise typer.BadParameter("--why: say why this story, in the authors' words or the automatic mode's reason")
    fs, ss, problems = problems_of(findings, stories, root.resolve(), 2, 4)
    _refuse_on(problems)
    chosen = next((s for s in ss if str(s.get("id")) == story), None)
    if chosen is None:
        raise typer.BadParameter(f"no story {story}; the stories are {', '.join(str(s.get('id')) for s in ss)}")
    out.write_text(claims_markdown(fs, ss, chosen, by, why), encoding="utf-8")
    typer.echo(f"claim plan written: {out}")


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
