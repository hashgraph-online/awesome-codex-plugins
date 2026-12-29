#!/usr/bin/env python3
"""Check a JOSS-style paper.md against the structural rules in references/facts.yaml.

Checks (structure only; it cannot judge whether the software is in scope or good):
  * YAML front matter exists and has title, tags, authors, affiliations, date, bibliography
  * every required section heading is present and non-empty
  * body word count (front matter, References and code blocks excluded) lies in the range
  * every [@key] citation exists in the .bib file, and every .bib entry carries a doi/url
  * AI usage disclosure names tools and says humans reviewed the output (or states no AI used)
  * placeholder text such as TODO, TBD, [INPUT NEEDED], lorem ipsum is absent

The word range, required sections and metadata keys are read from references/facts.yaml
values passed on the command line, with defaults copied from the JOSS documentation
(verified 2026-12-22, see facts.yaml). Re-check them at the JOSS paper-format documentation listed there.

Usage:
    python joss_check.py paper.md --bib paper.bib --json
    python joss_check.py paper.md --min-words 750 --max-words 1750

Exit codes: 0 = pass, 1 = at least one error, 2 = usage or input error. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

REQUIRED_SECTIONS = ["Summary", "Statement of need", "State of the field", "Software design",
                     "Research impact statement", "AI usage disclosure"]
EXPECTED_SECTIONS = ["Acknowledgements", "References"]
META_KEYS = ["title", "tags", "authors", "affiliations", "date", "bibliography"]
PLACEHOLDER = re.compile(r"\b(TODO|TBD|FIXME|lorem ipsum)\b|\[INPUT NEEDED[^\]]*\]|\[UNVERIFIED[^\]]*\]|XXX",
                         re.IGNORECASE)
CITE = re.compile(r"@([A-Za-z0-9_][A-Za-z0-9_:.#$%&+?<>~/-]*)")
BIB_ENTRY = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,(.*?)(?=\n@\w+\s*\{|\Z)", re.DOTALL)


def split_front_matter(text: str) -> tuple[str, str]:
    """Return (front matter text, body text). Front matter is the first --- block."""
    m = re.match(r"\A\s*---\s*\n(.*?)\n(?:---|\.\.\.)\s*\n", text, re.DOTALL)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def sections(body: str) -> dict[str, str]:
    """Map heading text (level 1-3, lower-cased) to the text under it."""
    out: dict[str, str] = {}
    parts = re.split(r"^(#{1,3})\s+(.+?)\s*#*\s*$", body, flags=re.MULTILINE)
    for i in range(1, len(parts) - 2, 3):
        out[parts[i + 1].strip().lower()] = parts[i + 2]
    return out


def count_words(body: str) -> int:
    """Count words in the body, excluding code blocks, the References section and HTML comments."""
    text = re.sub(r"```.*?```", " ", body, flags=re.DOTALL)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.DOTALL)
    m = re.search(r"^#{1,3}\s+references\s*$", text, flags=re.IGNORECASE | re.MULTILINE)
    if m:
        text = text[: m.start()]
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    return len(re.findall(r"\b[\w'’-]+\b", text))


def bib_keys(bib: str) -> dict[str, bool]:
    """Return {key: has_doi_or_url} for each BibTeX entry."""
    out = {}
    for m in BIB_ENTRY.finditer(bib):
        out[m.group(1)] = bool(re.search(r"\b(doi|url|eprint)\s*=", m.group(2), re.IGNORECASE))
    return out


def run_checks(text: str, bib: str | None, min_words: int, max_words: int) -> tuple[list[dict], dict]:
    """Return (findings, stats)."""
    findings: list[dict] = []

    def add(sev: str, code: str, msg: str) -> None:
        findings.append({"severity": sev, "code": code, "message": msg})

    front, body = split_front_matter(text)
    if not front:
        add("error", "no-front-matter", "paper must begin with a YAML block between --- lines")
    for key in META_KEYS:
        if front and not re.search(rf"^{key}\s*:", front, re.MULTILINE):
            add("error", "missing-metadata", f"front matter lacks '{key}:'")
    secs = sections(body)
    for name in REQUIRED_SECTIONS:
        content = secs.get(name.lower())
        if content is None:
            add("error", "missing-section", f"required section '{name}' not found as a #/##/### heading")
        elif len(content.split()) < (4 if name == "AI usage disclosure" else 15):
            add("error", "thin-section", f"section '{name}' is nearly empty")
    for name in EXPECTED_SECTIONS:
        if name.lower() not in secs:
            add("warning", "missing-section", f"expected section '{name}' not found")
    words = count_words(body)
    if words < min_words:
        add("error", "too-short", f"{words} words; range is {min_words}-{max_words}")
    elif words > max_words:
        add("error", "too-long", f"{words} words; range is {min_words}-{max_words}")
    ai = secs.get("ai usage disclosure", "")
    if ai:
        no_ai = re.search(r"\b(no|not|did not)\b[^.]{0,60}\b(generative )?(ai|llm|language model)", ai, re.IGNORECASE)
        if not no_ai:
            if not re.search(r"\b(review(ed)?|validated|verified|edited)\b", ai, re.IGNORECASE):
                add("error", "ai-no-review", "AI disclosure must state that humans reviewed and validated the output")
            if not re.search(r"\b(gpt|claude|gemini|copilot|llama|cursor|chatgpt|model|tool|v?\d+\.\d+)\b", ai,
                             re.IGNORECASE):
                add("error", "ai-no-tool", "AI disclosure must name the tools or models used, and where")
    for m in PLACEHOLDER.finditer(text):
        add("error", "placeholder", f"placeholder text left in paper: '{m.group(0)}'")
    cited = sorted(set(CITE.findall(body)))
    if bib is not None:
        keys = bib_keys(bib)
        for k in cited:
            k = k.rstrip(".,;:")
            if k not in keys:
                add("error", "cite-not-in-bib", f"[@{k}] is cited but absent from the .bib file")
        for k, has_id in keys.items():
            if not has_id:
                add("warning", "bib-no-doi", f"bib entry '{k}' has no doi/url/eprint; verify it with citation-verification")
        if not any(c in keys for c in cited):
            add("warning", "no-citations", "no [@key] citation matches the bib file")
    elif cited:
        add("warning", "no-bib-given", "citations found but --bib not given; keys not checked")
    stats = {"body_words": words, "citations": len(cited), "sections": sorted(secs)}
    return findings, stats


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paper", help="paper.md")
    ap.add_argument("--bib", help="paper.bib")
    ap.add_argument("--min-words", type=int, default=750)
    ap.add_argument("--max-words", type=int, default=1750)
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    path = Path(args.paper)
    failed_path = args.paper
    try:
        text = path.read_text(encoding="utf-8-sig")
        if args.bib:
            failed_path = args.bib
            bib = Path(args.bib).read_text(encoding="utf-8-sig")
        else:
            bib = None
    except UnicodeDecodeError:
        print(f"error: {failed_path} is not UTF-8; save it as UTF-8 and try again", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings, stats = run_checks(text, bib, args.min_words, args.max_words)
    errors = [f for f in findings if f["severity"] == "error"]
    report = {"tool": "joss_check", "status": "fail" if errors else "pass", "file": str(path),
              "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), **stats,
              "errors": len(errors), "warnings": len(findings) - len(errors), "findings": findings,
              "note": "Structure only. JOSS does not define exactly how words are counted; treat the count as approximate."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {stats['body_words']} words, {len(errors)} errors")
        for f in findings:
            print(f"  {f['severity']:7} {f['code']:18} {f['message']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
