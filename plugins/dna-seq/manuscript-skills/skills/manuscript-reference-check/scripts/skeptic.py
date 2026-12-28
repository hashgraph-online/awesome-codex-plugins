#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "httpx>=0.27", "pydantic>=2.6", "pyyaml>=6"]
# ///
"""The reference check's skeptic as a seat: its workspace, its brief, and its answers read back into the claims.

    uv run --script skeptic.py build RUN/manuscript-reference-check/claims.yaml \
        --work RUN/manuscript-reference-check [--cache-dir RUN/manuscript-reference-check/sources] [--include-other]
    uv run --script skeptic.py apply RUN/manuscript-reference-check/claims.yaml WORKSPACE/skeptic.json

`build` takes from the claims file (support.py's format, outcomes recorded by the reading) every `confirmed` claim
except those of priority `other` (claim-support.md: a `confirmed` on a load-bearing claim goes to the skeptic; a
sampled one too), and every `rejected` one for the second independent search. It writes a fresh workspace,
WORK/skeptic (WORK/skeptic.2 and on when one exists), holding only:

    claims.yaml     per claim: its id, the manuscript's sentence, the reference, what is asked (confirm, or search
                    the whole source again), and the source file to read; never the reading's quote or outcome
    sources/ID.txt  the source's text: whole when it is short (an abstract, a short page) or when the whole source is
                    to be searched, otherwise the passage the reading located with a paragraph either side
    README.md       what the files are

and the brief at WORK/briefs/skeptic.md (outside the workspace), filled from references/claim-support.md (the
skeptic's instructions and the rule for a `rejected`), naming the workspace by its absolute path and the answer file
`skeptic.json`. No other stage's output and no manuscript go in. It prints the workspace, the brief and the
`models.py run` command that starts the seat.

`apply` writes each answer's outcome into the claims file as `skeptic_outcome` (other fields and their order kept;
YAML comments are not), so support.py counts the claims at the skeptic's stricter outcome and lists them. A claims
file the run has already registered is left as it is: the answers go into the next attempt beside it
(claims.2.yaml), which the output names for support.py and for `runs.py add`.

Exit codes: 0 done; 1 nothing to send (no claim confirmed or rejected yet), or an answer file that does not parse or
names a claim the file lacks; 2 usage error or malformed claims file.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Annotated, Any, Optional

import typer
import yaml

HERE = Path(__file__).resolve().parent
CLAIM_SUPPORT = HERE.parent / "references" / "claim-support.md"
SHORT = 15_000  # characters: a source this short is given whole
REACH = 1_500  # characters either side of a located passage, widened to sentence ends
SENT = ("load-bearing", "abstract", "borrowed-number", "first-only", "sample", None)
ANSWER = "skeptic.json"

app = typer.Typer(add_completion=False, no_args_is_help=True)


def support() -> ModuleType:
    spec = importlib.util.spec_from_file_location("skeptic_support", HERE / "support.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["skeptic_support"] = module
    spec.loader.exec_module(module)
    return module


def instructions() -> str:
    """The skeptic's instructions and the rule for a rejected claim, as claim-support.md words them."""
    text = CLAIM_SUPPORT.read_text(encoding="utf-8")
    start = text.index("The skeptic's instructions:") + len("The skeptic's instructions:")
    end = text.index("## Traps to check for by name")
    return text[start:end].strip()


def excerpt(text: str, quote: Optional[str], mod: ModuleType) -> tuple[str, str]:
    """The text the skeptic reads, and how much of the source it is."""
    if len(text) <= SHORT or not quote:
        return text, "the whole source"
    norm = mod.normalise(text)
    found = mod.locate(quote, norm)
    if not found:
        return text, "the whole source (the reading's passage was not located in it)"
    start, end = (original_offset(text, at, mod) for at in found[:2])
    lo, hi = max(0, start - REACH), min(len(text), end + REACH)
    left = max(text.rfind(". ", 0, lo), text.rfind("\n", 0, lo))
    right = text.find(". ", hi)
    piece = text[left + 1 if left >= 0 else 0:right + 1 if right >= 0 else len(text)].strip()
    return piece, "a passage of the source with at least a paragraph either side"


def original_offset(text: str, at: int, mod: ModuleType) -> int:
    """The place in TEXT whose normalised prefix is AT characters long (normalising only shortens and folds)."""
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi) // 2
        if len(mod.normalise(text[:mid])) < at:
            lo = mid + 1
        else:
            hi = mid
    return lo


def next_free(path: Path) -> Path:
    if not path.exists():
        return path
    n = 2
    while path.with_name(f"{path.name}.{n}").exists():
        n += 1
    return path.with_name(f"{path.name}.{n}")


BRIEF = """You are the skeptic of a reference check. For each claim in claims.yaml, a sentence of a manuscript and the
source it cites, decide whether the source carries the claim. Work only from the files in {workspace}: claims.yaml
and the source texts under sources/. Read nothing else, and do not search the web.

Each claim says what is asked:
- `confirm`: someone else read this source and found support. Read it yourself, as if for the first time.
- `search the whole source`: someone else found no support. Look anywhere in the source for support (results,
  tables, figure legends, methods, supplementary text), with search terms of your own.

The instructions:

{instructions}

The outcomes: `confirmed` (a passage located verbatim carries the claim as written: same quantity, direction,
population, conditions and strength), `partial` (the source supports a weaker, narrower or differently scoped claim,
or supports it only at second hand), `rejected` (the source does not say it, or says something else or the opposite),
`blocked` (the text you were given cannot settle it).

Write {workspace}/{answer}: a JSON list with one object per claim, in the order of claims.yaml:
{{"id": "C1", "outcome": "confirmed | partial | rejected | blocked", "quote": "the passage, copied verbatim from the
source text, that your outcome rests on (empty for rejected when none)", "where": "where in the source it sits",
"note": "one or two sentences: why, and for partial what the source does support"}}.
Then answer with one line: how many claims you read and how many you rated confirmed, partial, rejected, blocked.
"""


@app.command()
def build(
    claims: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The reading's claims file")],
    work: Annotated[Path, typer.Option(help="This skill's folder in the run (RUN/manuscript-reference-check)")],
    cache_dir: Annotated[Optional[Path], typer.Option(help="Where support.py kept the fetched texts")] = None,
    include_other: Annotated[bool, typer.Option("--include-other", help="Also send confirmed claims of priority "
                                                "other")] = False,
) -> None:
    """A fresh workspace and brief for the reference check's skeptic."""
    mod = support()
    try:
        items, base = mod.load_claims(claims)
    except mod.ClaimsFileError as exc:
        typer.echo(f"malformed claims file {claims}:\n  - " + "\n  - ".join(exc.problems), err=True)
        raise typer.Exit(2) from exc
    sent = [c for c in items if (c.outcome == "confirmed" and (include_other or c.priority in SENT))
            or c.outcome == "rejected"]
    if not sent:
        typer.echo("No claim is confirmed or rejected yet: record the reading's outcome on each claim first "
                   "(claim-support.md), then build the skeptic's workspace.", err=True)
        raise typer.Exit(1)
    cache = (cache_dir or mod.default_cache_dir()).expanduser()
    texts = mod.read_sources([c.source for c in sent], base, None, cache, True)
    work = work.expanduser().resolve()
    workspace = next_free(work / "skeptic")
    (workspace / "sources").mkdir(parents=True)
    listed, skipped = [], []
    for c in sent:
        text, _info = texts[c.source or ""]
        if not text:
            skipped.append({"id": c.id, "why": "no source text in the cache; run support.py --fetch-only first"})
            continue
        whole = c.outcome == "rejected"
        given, scope = (text, "the whole source") if whole else excerpt(text, c.quote, mod)
        name = re.sub(r"[^\w.-]+", "-", c.id) + ".txt"
        (workspace / "sources" / name).write_text(given, encoding="utf-8")
        listed.append({"id": c.id, "claim": c.claim, "reference": c.reference,
                       "asked": "search the whole source" if whole else "confirm",
                       "source": f"sources/{name}", "source_given": scope})
    if not listed:
        typer.echo("No claim to send has its source text in the cache: run support.py --fetch-only first.", err=True)
        raise typer.Exit(1)
    (workspace / "claims.yaml").write_text(yaml.safe_dump({"claims": listed}, sort_keys=False, allow_unicode=True,
                                                          width=110), encoding="utf-8")
    (workspace / "README.md").write_text(
        "# The skeptic's workspace\n\n- claims.yaml: the claims to read, each with what is asked and its source file.\n"
        "- sources/: each claim's source text, whole or the passage with a paragraph either side.\n"
        f"- {ANSWER}: your answers (you write it).\n", encoding="utf-8")
    briefs = work / "briefs"
    briefs.mkdir(parents=True, exist_ok=True)
    brief = briefs / f"{workspace.name}.md"  # skeptic.md, skeptic.2.md: one per workspace
    brief.write_text(BRIEF.format(workspace=workspace.as_posix(), instructions=instructions(), answer=ANSWER),
                     encoding="utf-8")
    models = HERE.parent.parent / "manuscript-other-models" / "scripts" / "models.py"
    command = (f"uv run --script {models} run HOST_CLI --workspace {workspace} "
               f"--brief {brief} --model MODEL --expect {ANSWER}")
    typer.echo(json.dumps({"workspace": str(workspace), "brief": str(brief), "claims": [x["id"] for x in listed],
                           "confirm": sum(x["asked"] == "confirm" for x in listed),
                           "search_again": sum(x["asked"] != "confirm" for x in listed), "skipped": skipped,
                           "start": command,
                           "register": f"runs.py add RUN --skill manuscript-reference-check --role brief "
                                       f"--file {brief}; after the seat: runs.py add RUN --skill "
                                       f"manuscript-reference-check --role seat --seat skeptic --isolation fresh-agent "
                                       f"--file {workspace / ANSWER}"}, indent=2, ensure_ascii=False))


@app.command()
def apply(
    claims: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The reading's claims file")],
    answers: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The skeptic's skeptic.json")],
) -> None:
    """Write each skeptic answer's outcome into the claims file as skeptic_outcome."""
    mod = support()
    try:
        got = json.loads(answers.read_text(encoding="utf-8"))
    except ValueError as exc:
        typer.echo(f"{answers} is not JSON: {exc}", err=True)
        raise typer.Exit(1) from exc
    got = got.get("answers", []) if isinstance(got, dict) else got
    raw = claims.read_text(encoding="utf-8")
    data = json.loads(raw) if claims.suffix.lower() == ".json" else yaml.safe_load(raw)
    items = data.get("claims") if isinstance(data, dict) else data
    by_id = {str(c.get("id")): c for c in items if isinstance(c, dict)}
    problems, applied = [], []
    for a in got:
        cid = str(a.get("id")) if isinstance(a, dict) else None
        if cid not in by_id:
            problems.append(f"The skeptic answers {cid}, which the claims file does not have.")
        elif a.get("outcome") not in mod.OUTCOMES:
            problems.append(f"{cid}: the outcome '{a.get('outcome')}' is none of {', '.join(mod.OUTCOMES)}.")
        else:
            by_id[cid]["skeptic_outcome"] = a["outcome"]
            applied.append({"id": cid, "reading": by_id[cid].get("outcome"), "skeptic": a["outcome"]})
    if problems:
        typer.echo("\n".join(problems), err=True)
        raise typer.Exit(1)
    target = next_attempt(claims) if registered(claims) else claims
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n" if claims.suffix.lower() == ".json"
                      else yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    stricter = [x for x in applied if x["reading"] in mod.STRICTNESS and x["skeptic"] in mod.STRICTNESS
                and mod.STRICTNESS[x["skeptic"]] > mod.STRICTNESS[x["reading"]]]
    typer.echo(json.dumps({"claims": str(target), "applied": applied, "stricter": stricter,
                           "next": f"run support.py again on {target.name}: it counts these claims at the skeptic's "
                                   "stricter outcome" + (f"; register {target.name} with runs.py add (the registered "
                                                         f"{claims.name} is left as it was)" if target != claims else "")},
                          indent=2, ensure_ascii=False))


def registered(path: Path) -> bool:
    """Whether a run (a run.json in a folder above PATH) has registered PATH as one of its files: a registered file
    is never written over, or `runs.py finish` refuses the run."""
    resolved = path.resolve()
    for folder in list(resolved.parents)[:3]:
        record = folder / "run.json"
        if not record.is_file():
            continue
        try:
            data = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return any(isinstance(item, dict) and (folder / str(item.get("path") or "")).resolve() == resolved
                   for entry in (data.get("skills") or {}).values() if isinstance(entry, dict)
                   for item in entry.get("artifacts") or [])
    return False


def next_attempt(path: Path) -> Path:
    """claims.yaml -> claims.2.yaml (claims.3.yaml, ... while one exists)."""
    stem = re.sub(r"\.\d+$", "", path.stem)
    n = 2
    while (candidate := path.with_name(f"{stem}.{n}{path.suffix}")).exists():
        n += 1
    return candidate


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
