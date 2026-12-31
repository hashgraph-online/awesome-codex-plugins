# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pyyaml>=6", "httpx>=0.27", "pydantic>=2.6"]  # the last two: scan.py reads the reference list
# ///
"""Draw a seeded random sample of the cited sentences the claim-support check did not choose by priority.

The priority classes (claims the conclusions rest on, the Abstract, borrowed numbers, priority and absence claims,
claims another skill flagged) are always checked in full. The other cited sentences are many and look alike; a
random sample of them, checked like the rest, gives an estimate for the ones left unchecked, which support.py
reports with its interval. The draw is seeded (by default from the manuscript's own sha256), so anyone can repeat it.

    uv run --script sample_claims.py PAPER.md --claims claims.yaml --out claims-sample.yaml [--size 10] [--seed 7]
    uv run --script sample_claims.py PAPER.md --claims claims.yaml --count       # the coverage counts only
    uv run --script sample_claims.py PAPER.md [--claims claims.yaml] --all --out cited.yaml   # every cited sentence

With --all nothing is drawn: every cited sentence is written as a claim (`priority: all`, ids A1, A2, ...), less
those the --claims file already holds, for a check of every one (a short paper, or a reading that wants them all);
the file has no `sample` block, since nothing is left to estimate.

The output is a claims file of its own: each drawn sentence as a claim (`priority: sample`, ids S1, S2, ...) with
its location and citation markers, and a `sample` block (seed, how many cited sentences the manuscript has, how
many the priority claims took, how many were left, how many were drawn). Locate each sentence's passage in its
source and fill `quote` and `source` as for any claim, run support.py on it, then record the reading's outcome in
`outcome` (confirmed, partial, rejected or blocked).

Each claim's `source` is filled from the reference list (read by scan.py, offline): the identifier of the one work the
sentence cites, or, where it cites several, `sources` maps each marker to its identifier; put the marker whose passage
you quote in `source` ("[27]") and support.py and passages.py read that work.

Cited sentences are found with the claim guard's sentence splitter and citation patterns (manuscript-prose-edit's
guard.py): numbered "[12]", author-year "(Duncan et al., 2019)", narrative "Duncan et al. (2019)", LaTeX `\\cite{}`
and Pandoc `[@key]`. A range is every number it spans: "[14-17]", "[14]–[17]" and "[14]-[17]" are [14], [15], [16]
and [17]. The reference list itself is not counted. A sentence already in the claims file (its `claim`
holds the sentence, or the sentence holds it) is a priority claim, not a candidate.

Exit codes: 0 written; 2 usage error (no cited sentence left to draw from, an output that exists).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import re
import sys
import unicodedata
from pathlib import Path
from typing import Annotated, Any, Optional

import typer
import yaml

app = typer.Typer(add_completion=False, no_args_is_help=True)

GUARD = Path(__file__).resolve().parents[2] / "manuscript-prose-edit" / "scripts" / "guard.py"
REFERENCE_LIST = re.compile(r"^(?:references|bibliography|literature cited|works cited|reference list)$", re.IGNORECASE)
DEFAULT_SIZE = 10


def _guard() -> Any:
    if "sample_guard" not in sys.modules:
        spec = importlib.util.spec_from_file_location("sample_guard", GUARD)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules["sample_guard"] = module  # dataclasses resolve their module through sys.modules
        spec.loader.exec_module(module)
    return sys.modules["sample_guard"]


def folded(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(re.sub(r"[^\w%.]+", " ", text).split())


# Two bracketed numbers joined by a dash: a range written as its two ends ("[14]–[17]").
BRACKET_RANGE = re.compile(r"\[(\d+)\]\s*[-–—]\s*\[(\d+)\]")
MAX_RANGE = 50


def range_markers(sentence: str) -> set[str]:
    """The numbers a range written as two bracketed ends spans, its ends included: "[14]–[17]" gives [14] to [17]."""
    out: set[str] = set()
    for m in BRACKET_RANGE.finditer(sentence):
        low, high = int(m.group(1)), int(m.group(2))
        if 0 < high - low <= MAX_RANGE:
            out.update(f"[{n}]" for n in range(low, high + 1))
    return out


def _marker_order(marker: str) -> tuple[int, int, str]:
    m = re.fullmatch(r"\[(\d+)\]", marker)
    return (0, int(m.group(1)), "") if m else (1, 0, marker)


SCAN = Path(__file__).resolve().parents[2] / "manuscript-integrity-check" / "scripts" / "scan.py"


def identifiers(manuscript: Path) -> dict[str, str]:
    """Each citation marker's identifier, from the manuscript's own reference list (or its .bib): "[27]" for a numbered
    entry, "@key" for a BibTeX one, "surname year" for the author-year styles, left out where two entries share it."""
    if "sample_scan" not in sys.modules:
        spec = importlib.util.spec_from_file_location("sample_scan", SCAN)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules["sample_scan"] = module
        spec.loader.exec_module(module)
    try:
        refs = sys.modules["sample_scan"].check_references(manuscript, False, False).references
    except (OSError, ValueError):
        return {}
    lines = manuscript.read_text(encoding="utf-8").splitlines()
    out: dict[str, str] = {}
    twice: set[str] = set()
    for ref in refs:
        found = (f"doi:{ref.doi}" if ref.doi else f"pmid:{ref.pmid}" if ref.pmid else f"arxiv:{ref.arxiv}" if ref.arxiv
                 else None)
        if not found:
            continue
        printed = lines[ref.line - 1] if not ref._bib_file and 0 < ref.line <= len(lines) else ""
        number = re.match(r"\s*\[?(\d{1,3})(?:[.)\]]|\s)", printed) or re.match(r"\s*\[?(\d{1,3})(?:[.)\]]|\s)", ref.text)
        year = re.search(r"\b((?:19|20)\d{2}[a-z]?)\b", ref.text)
        name = re.search(r"[^\W\d_][\w'’-]+", ref.text)
        keys = ([f"[{number.group(1)}]"] if number else []) + ([f"@{ref._bib_key}"] if ref._bib_key else [])
        if name and year:
            keys.append(f"{name.group().casefold()} {year.group(1)}")
        for key in keys:
            if out.setdefault(key, found) != found:
                twice.add(key)
    return {k: v for k, v in out.items() if k not in twice}


def marker_source(marker: str, known: dict[str, str]) -> Optional[str]:
    if marker in known:
        return known[marker]
    if key := re.search(r"@([\w:.-]+)", marker) or re.fullmatch(r"\\?cite[a-z]*\{?([\w:.-]+)\}?", marker):
        return known.get(f"@{key.group(1)}")
    name, year = re.search(r"[^\W\d_][\w'’-]+", marker), re.search(r"\b(?:19|20)\d{2}[a-z]?\b", marker)
    return known.get(f"{name.group().casefold()} {year.group()}") if name and year else None


def with_sources(entry: dict, markers: list[str], known: dict[str, str]) -> dict:
    found = {m: s for m in markers if (s := marker_source(m, known))}
    if len(markers) == 1 and found:
        return {**entry, "source": found[markers[0]]}
    return {**entry, "sources": found} if found else entry


def cited_sentences(text: str) -> list[dict]:
    """Every sentence of the manuscript that carries a citation, in reading order, with its line, section and
    citation markers; the reference list is left out."""
    guard = _guard()
    title = guard.document_title(text)
    out = []
    for s in guard.segment(text):
        top = guard._top_section(s, title) or ""
        numbered = guard.NUMBERED_HEADING.match(top)
        if REFERENCE_LIST.match((numbered.group(2) if numbered else top).strip()):
            continue
        plain = s.text  # guard.sentence_tokens leaves value lists out, as scan.py does
        markers = sorted(set(guard.sentence_tokens(plain)["citation"]) | range_markers(plain), key=_marker_order)
        if markers:
            section = s.section[len(title) + 3:] if title and s.section.startswith(title + " > ") else s.section
            out.append({"line": s.line, "section": section.replace(" > ", ", "), "sentence": s.text,
                        "markers": markers})
    return out


def chosen_claims(path: Optional[Path]) -> list[str]:
    """The sentences of a claims file, folded, so that the priority claims are not drawn again."""
    if path is None:
        return []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.suffix.lower() != ".json" else \
        json.loads(path.read_text(encoding="utf-8"))
    items = data.get("claims") if isinstance(data, dict) else data
    return [folded(str(c.get("claim") or "")) for c in items or [] if isinstance(c, dict) and c.get("claim")]


def is_chosen(sentence: str, chosen: list[str]) -> bool:
    s = folded(sentence)
    return any(c and (c in s or s in c) and min(len(c), len(s)) >= 20 for c in chosen)


def draw(text: str, chosen: list[str], size: int, seed: int) -> tuple[list[dict], dict]:
    """The drawn sentences, in reading order, and the counts behind them."""
    cited = cited_sentences(text)
    rest = [c for c in cited if not is_chosen(c["sentence"], chosen)]
    picked = sorted(random.Random(seed).sample(range(len(rest)), min(size, len(rest))))
    counts = {"seed": seed, "cited_sentences": len(cited), "by_priority": len(cited) - len(rest),
              "population": len(rest), "drawn": len(picked)}
    return [rest[i] for i in picked], counts


def every_cited(text: str, chosen: list[str]) -> tuple[list[dict], dict]:
    """Every cited sentence the claims file does not already hold, in reading order, and the counts."""
    cited = cited_sentences(text)
    rest = [c for c in cited if not is_chosen(c["sentence"], chosen)]
    return rest, {"cited_sentences": len(cited), "by_priority": len(cited) - len(rest), "listed": len(rest)}


def claim_entries(manuscript: Path, found: list[dict], prefix: str, priority: str) -> list[dict]:
    known = identifiers(manuscript)
    return [with_sources({"id": f"{prefix}{n}", "location": f"{manuscript.name}:{d['line']}" + (f" ({d['section']})" if d["section"] else ""),
             "claim": d["sentence"], "reference": "; ".join(d["markers"]), "priority": priority},
                         d["markers"], known)
            for n, d in enumerate(found, 1)]


def write_all(manuscript: Path, text: str, chosen: list[str], out: Optional[Path], count: bool) -> None:
    found, counts = every_cited(text, chosen)
    if count:
        typer.echo(json.dumps(counts, indent=2))
        return
    if out is None:
        raise typer.BadParameter("give --out for the claims file, or --count for the counts only")
    if out.exists():
        raise typer.BadParameter(f"{out} exists; write the next attempt under a new name.")
    if not found:
        raise typer.BadParameter("every cited sentence is already in the claims file: there is nothing to list")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# Every cited sentence of the manuscript the claims file did not already hold. For each one,\n"
                   "# locate the passage, fill quote (and source, with the marker quoted, where sources lists several),\n"
                   "# then run support.py.\n"
                   + yaml.safe_dump({"claims": claim_entries(manuscript, found, "A", "all")}, sort_keys=False,
                                    allow_unicode=True), encoding="utf-8")
    typer.echo(json.dumps({"out": str(out.resolve()), **counts}, indent=2))


@app.command()
def main(
    manuscript: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript (Markdown, LaTeX or text)")],
    claims: Annotated[Optional[Path], typer.Option(exists=True, dir_okay=False,
                                                   help="The claims file with the priority claims")] = None,
    out: Annotated[Optional[Path], typer.Option(help="Where to write the sample's claims file")] = None,
    size: Annotated[int, typer.Option(min=1, help="How many sentences to draw")] = DEFAULT_SIZE,
    seed: Annotated[Optional[int], typer.Option(help="The seed; default: from the manuscript's sha256")] = None,
    count: Annotated[bool, typer.Option("--count", help="Print the coverage counts and write nothing")] = False,
    every: Annotated[bool, typer.Option("--all", help="List every cited sentence (less those --claims holds) "
                                                      "instead of drawing a sample")] = False,
) -> None:
    text = manuscript.read_text(encoding="utf-8")
    if every:
        write_all(manuscript, text, chosen_claims(claims), out, count)
        return
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    seed = int(sha[:8], 16) if seed is None else seed
    drawn, counts = draw(text, chosen_claims(claims), size, seed)
    if count:
        typer.echo(json.dumps({k: v for k, v in counts.items() if k not in ("seed", "drawn")}, indent=2))
        return
    if out is None:
        raise typer.BadParameter("give --out for the sample's claims file, or --count for the counts only")
    if out.exists():
        raise typer.BadParameter(f"{out} exists; write the next attempt under a new name.")
    if not drawn:
        raise typer.BadParameter("every cited sentence is already a priority claim: there is nothing to sample")
    sample = {"manuscript": manuscript.name, "manuscript_sha256": sha, **counts}
    entries = claim_entries(manuscript, drawn, "S", "sample")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# A seeded random sample of the cited sentences the priority classes did not take. For each one,\n"
                   "# locate the passage, fill quote (and source, with the marker quoted, where sources lists several),\n"
                   "# run support.py, then record outcome.\n"
                   + yaml.safe_dump({"sample": sample, "claims": entries}, sort_keys=False, allow_unicode=True),
                   encoding="utf-8")
    typer.echo(json.dumps({"out": str(out.resolve()), **counts}, indent=2))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
