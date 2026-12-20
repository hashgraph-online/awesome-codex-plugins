# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "httpx>=0.27", "pydantic>=2.6", "pyyaml>=6", "pymupdf>=1.24,<2", "openpyxl>=3.1"]
# ///
"""The passage behind each claim, chosen from its source's text rather than copied by hand.

    uv run --script passages.py list CLAIMS.yaml --cache-dir RUN/manuscript-reference-check/sources [--top 5]
        [--claim ID ...] [--json passages.json]
    uv run --script passages.py pick CLAIMS.yaml --cache-dir RUN/manuscript-reference-check/sources ID=N[,M] ...
    uv run --script passages.py find CLAIMS.yaml --cache-dir RUN/manuscript-reference-check/sources ID TERM [TERM ...]

`list` reads each claim's source as `support.py --fetch-only` left it in the cache (offline: nothing is fetched) and
gives, per claim, the source's sentences that share the most of the claim's words and numbers, best first, each with
its index in the source. `pick` writes the sentences chosen by index into the claim's `quote`, word for word: adjacent
sentences joined whole, sentences further apart joined by " ... " when they lie within the gap `support.py` allows,
and refused with their distance otherwise (quote such parts as separate claims). The claims file is written back with
every other field as it was; comments in a YAML file are not kept. Then run `support.py` on the claims as usual.
`find` gives every sentence of a claim's source that holds one of the terms (a word, a number, "Table 8"), case
aside, with its index for `pick` and the sentences either side, so a value can be looked for where the ranking missed
it.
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

app = typer.Typer(add_completion=False, no_args_is_help=True)
SUPPORT_PY = Path(__file__).resolve().parent / "support.py"
STOPWORDS = frozenset("""a an and are as at be been but by for from had has have in into is it its of on or that the
their these this those to was were which with we our than then there they not no also may can using used between
both such more most other only over after before during under while""".split())


def _support() -> ModuleType:
    spec = importlib.util.spec_from_file_location("passages_support", SUPPORT_PY)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["passages_support"] = module
    spec.loader.exec_module(module)
    return module


support = _support()


def sentences(text: str) -> list[str]:
    """The source's sentences, in order, whitespace collapsed (never across a blank line)."""
    out: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        flat = " ".join(block.split())
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\"“])", flat) if s.strip()]
    return out


def _terms(text: str) -> tuple[set[str], set[str]]:
    norm = support.normalise(support.strip_citations(text))
    words = {w for w in re.findall(r"[a-z][a-z0-9-]{2,}", norm) if w not in STOPWORDS}
    numbers = {raw for raw, _ in support.numbers_in(norm)}
    return words, numbers


def ranked(claim: str, source_sentences: list[str], top: int) -> list[dict[str, Any]]:
    """The sentences sharing the most of the claim's words (a shared number counts three), best first."""
    words, numbers = _terms(claim)
    scored = []
    for i, s in enumerate(source_sentences):
        w, n = _terms(s)
        score = len(words & w) + 3 * len(numbers & n)
        if score:
            scored.append((score, i, s, sorted(numbers & n)))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [{"index": i, "score": sc, "numbers": nums, "sentence": s} for sc, i, s, nums in scored[:top]]


def _source_text(claim: Any, base: Path, cache_dir: Path, shared: bool) -> tuple[Optional[str], str]:
    text, info = support.load_source(claim.source, base, None, cache_dir, shared)
    return text, (info.reason or "") if text is None else (info.scope or "")


def _refuse(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(2)


def _claims(path: Path) -> tuple[list[Any], Path]:
    try:
        return support.load_claims(path)
    except support.ClaimsFileError as exc:
        _refuse(f"malformed claims file {path}:\n" + "\n".join(f"  - {p}" for p in exc.problems))
        raise


@app.command("list")
def list_passages(claims_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
                  cache_dir: Annotated[Path, typer.Option(help="Where support.py --fetch-only kept the texts")],
                  top: Annotated[int, typer.Option(help="Sentences per claim")] = 5,
                  claim: Annotated[Optional[list[str]], typer.Option(help="Only this claim ID; repeatable")] = None,
                  shared_cache: Annotated[bool, typer.Option()] = True,
                  json_out: Annotated[Optional[Path], typer.Option("--json")] = None) -> None:
    """Per claim, the source's sentences that best match it, with their index."""
    claims, base = _claims(claims_file)
    out, lines = [], []
    for c in claims:
        if claim and c.id not in claim:
            continue
        text, scope = _source_text(c, base, cache_dir.expanduser(), shared_cache)
        if text is None:
            out.append({"id": c.id, "source": c.source, "scope": None, "why": scope, "passages": []})
            lines += [f"## {c.id}: no text ({scope or 'not in the cache: run support.py --fetch-only first'})", ""]
            continue
        found = ranked(c.claim, sentences(text), top)
        out.append({"id": c.id, "source": c.source, "scope": scope, "passages": found})
        lines += [f"## {c.id} ({scope}): {c.claim}", ""]
        lines += [f"- [{p['index']}] ({p['score']}) {p['sentence']}" for p in found] or ["- no sentence shares its words"]
        lines.append("")
    if json_out:
        json_out.write_text(json.dumps({"claims": out}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    typer.echo("\n".join(lines))


@app.command()
def find(claims_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
         claim_id: Annotated[str, typer.Argument(help="The claim whose source to search")],
         terms: Annotated[list[str], typer.Argument(help="Words, numbers or phrases to find")],
         cache_dir: Annotated[Path, typer.Option(help="Where support.py --fetch-only kept the texts")],
         context: Annotated[int, typer.Option(help="Sentences shown either side")] = 1,
         limit: Annotated[int, typer.Option(help="At most this many hits per term")] = 20,
         shared_cache: Annotated[bool, typer.Option()] = True) -> None:
    """Every sentence of a claim's source holding a term, with its index and the sentences around it."""
    claims, base = _claims(claims_file)
    c = next((c for c in claims if c.id == claim_id), None)
    if c is None:
        _refuse(f"No claim {claim_id} in {claims_file.name}.")
    text, scope = _source_text(c, base, cache_dir.expanduser(), shared_cache)
    if text is None:
        _refuse(f"{claim_id}: no text ({scope or 'not in the cache: run support.py --fetch-only first'}).")
    found = sentences(text)
    lines = [f"## {claim_id} ({scope}): {c.claim}", ""]
    for term in terms:
        pattern = re.compile(r"(?<![\w.])" + r"\s+".join(map(re.escape, term.split())) + r"(?![\w])", re.IGNORECASE)
        hits = [i for i, s in enumerate(found) if pattern.search(s)]
        lines.append(f"### {term!r}: {len(hits)} sentence(s)" + (f", the first {limit} shown" if len(hits) > limit else ""))
        for i in hits[:limit]:
            around = range(max(0, i - context), min(len(found), i + context + 1))
            lines.append("- " + " ".join(f"**[{j}] {found[j]}**" if j == i else f"[{j}] {found[j]}" for j in around))
        lines.append("")
    typer.echo("\n".join(lines))


def joined(source_sentences: list[str], picks: list[int]) -> str:
    """The chosen sentences as one quote: adjacent ones whole, the rest joined by ' ... ' within support.py's gap."""
    picks = sorted(set(picks))
    parts = [source_sentences[picks[0]]]
    for prev, cur in zip(picks, picks[1:]):
        between = " ".join(source_sentences[prev + 1:cur])
        if not between:
            parts[-1] += " " + source_sentences[cur]
        elif len(between) > support.MAX_ELLIPSIS_GAP:
            raise ValueError(f"sentences {prev} and {cur} lie {len(between.split())} words apart, more than a joined "
                             f"quote may skip: quote them as separate claims")
        else:
            parts.append(source_sentences[cur])
    return " ... ".join(parts)


@app.command()
def pick(claims_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
         choices: Annotated[list[str], typer.Argument(help="ID=N or ID=N,M: the sentence indices `list` gave")],
         cache_dir: Annotated[Path, typer.Option(help="Where support.py --fetch-only kept the texts")],
         shared_cache: Annotated[bool, typer.Option()] = True) -> None:
    """Write the chosen sentences into each claim's quote, word for word."""
    claims, base = _claims(claims_file)
    by_id = {c.id: c for c in claims}
    quotes: dict[str, str] = {}
    for choice in choices:
        m = re.fullmatch(r"([^=\s]+)=(\d+(?:,\d+)*)", choice.strip())
        if not m:
            _refuse(f"'{choice}' is not ID=N or ID=N,M")
        cid, picks = m.group(1), [int(x) for x in m.group(2).split(",")]
        if cid not in by_id:
            _refuse(f"no claim has the ID {cid}")
        text, why = _source_text(by_id[cid], base, cache_dir.expanduser(), shared_cache)
        if text is None:
            _refuse(f"{cid}: no text for its source ({why or 'not in the cache: run support.py --fetch-only first'})")
        said = sentences(text)
        if bad := [n for n in picks if not 0 <= n < len(said)]:
            _refuse(f"{cid}: the source has sentences 0 to {len(said) - 1}, not {', '.join(map(str, bad))}")
        try:
            quotes[cid] = joined(said, picks)
        except ValueError as exc:
            _refuse(f"{cid}: {exc}")
    raw = claims_file.read_text(encoding="utf-8")
    is_json = claims_file.suffix.lower() == ".json"
    data = json.loads(raw) if is_json else yaml.safe_load(raw)
    items = data.get("claims") if isinstance(data, dict) else data
    for item in items:
        if isinstance(item, dict) and str(item.get("id")) in quotes:
            item["quote"] = quotes[str(item["id"])]
    claims_file.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n" if is_json else
                           yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    typer.echo(json.dumps({"written": claims_file.name, "quotes": quotes}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
