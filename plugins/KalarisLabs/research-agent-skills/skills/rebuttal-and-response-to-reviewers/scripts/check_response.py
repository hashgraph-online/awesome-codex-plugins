#!/usr/bin/env python3
"""Split reviewer comments into numbered points and check that a response answers every one.

Two subcommands:

  skeleton  Read the reviews as pasted from the decision letter or OpenReview, split them into
            atomic comments (R1.1, R1.2, R2.1 ...) and print a response skeleton in Markdown.
  check     Check a filled response against the comments: every ID answered, every answer
            followed by a manuscript change with a location (or "No change:" plus a reason),
            no TODO left, no number that is not in the reviews or your results notes, length
            within the venue limit, and no defensive or flattering stock phrases.

Usage:
    python check_response.py skeleton reviews.txt > response.md
    python check_response.py check response.md --reviews reviews.txt --facts results.txt
    python check_response.py check response.md --reviews reviews.txt --max-chars 5000 --json

Reviews format: a line such as "Reviewer 1", "Referee #2", "R3:" or "Reviewer 2, Comment 3" starts a
reviewer; inside a reviewer, numbered items ("1.", "2)", "Comment 3:") or blank-line paragraphs are
separate comments. Response format: one block per comment headed by its ID (e.g. "### R1.1" or
"Reviewer 1, Comment 1"), containing "Response:" and "Change:" lines.

Exit codes: 0 pass, 1 check failed, 2 bad input. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

REVIEWER = re.compile(r"^\s*[#*_\s]*(?:reviewer|referee)\s*#?\s*(\d+)\b|^\s*[#*_\s]*R(\d+)\s*[:.)]?\s*(?:$|[A-Z])", re.I)
REV_COMMENT = re.compile(r"(?:reviewer|referee)\s*#?\s*(\d+)\s*[,.;:-]?\s*(?:comment|point|query)\s*#?\s*(\d+)", re.I)
ITEM = re.compile(r"^\s*(?:\(?(\d+)[.)]|(?:comment|point)\s*#?\s*(\d+)\s*[:.)-]?)\s+", re.I)
BLOCK_ID = re.compile(r"^\s*[#*_>\s]*(?:(R)(\d+)\.(\d+)\b|(?:reviewer|referee)\s*#?\s*(\d+)\s*[,.;:-]?\s*"
                      r"(?:comment|point)\s*#?\s*(\d+))", re.I | re.M)
LOCATION = re.compile(r"\b(sections?|sec\.|\u00a7|pages?|p\.|pp\.|lines?|l\.|table|tab\.|fig(?:ure)?s?\.?|eq(?:uation)?\.?|"
                      r"appendix|supplement\w*|paragraph|caption|abstract|introduction|methods|results|discussion)",
                      re.I)
NO_CHANGE = re.compile(r"no change\s*[:\u2014-]\s*(.+)", re.I | re.S)
TODO = re.compile(r"\[\s*TODO|\bTODO\b|\bTBD\b|\?\?\?")
PLACEHOLDER = re.compile(r"\[(?:to fill|fill in|placeholder|add )[^\]]*\]", re.I)
LOCATION_NUM = re.compile(r"\b(?:R\d+\.\d+|(?:sections?|sec\.|\u00a7|pages?|p\.|pp\.|lines?|l\.|table|tab\.|"
                          r"fig(?:ure)?s?\.?|eq(?:uation)?\.?|appendix|comment|point|reviewer|referee|R)\s*[A-Z]?[\d.,\u2013-]+)",
                          re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
STOCK = ["failed to understand", "misunderstood", "clearly", "obviously", "as stated in the paper", "the reviewer is wrong",
         "insightful comment", "excellent suggestion", "excellent point", "great point", "we are deeply grateful",
         "we sincerely thank", "invaluable", "substantially strengthened", "significantly improved the manuscript"]


def split_reviews(text: str) -> list[dict]:
    """Split pasted reviews into atomic comments with IDs R<reviewer>.<n>."""
    comments: list[dict] = []
    reviewer, buf, n = None, [], 0

    def flush() -> None:
        nonlocal buf, n
        body = " ".join(" ".join(buf).split())
        if reviewer is not None and body:
            n += 1
            comments.append({"id": f"R{reviewer}.{n}", "reviewer": reviewer, "text": body})
        buf = []

    for line in text.splitlines():
        rc = REV_COMMENT.search(line)
        rv = REVIEWER.match(line)
        if rc:
            flush()
            new_rev = int(rc.group(1))
            if new_rev != reviewer:
                reviewer, n = new_rev, 0
            n = int(rc.group(2)) - 1
            rest = line[rc.end():].strip(" :'\"\u201c\u201d")
            buf = [rest] if rest else []
            continue
        if rv:
            flush()
            reviewer, n = int(rv.group(1) or rv.group(2)), 0
            rest = REVIEWER.sub("", line, count=1).strip(" :-")
            buf = [rest] if rest and len(rest.split()) > 3 else []
            continue
        if reviewer is None:
            continue
        if not line.strip():
            flush()
        elif ITEM.match(line):
            flush()
            buf = [ITEM.sub("", line, count=1)]
        else:
            buf.append(line.strip())
    flush()
    return comments


def skeleton(comments: list[dict]) -> str:
    """Render a response skeleton for every comment."""
    out = []
    for c in comments:
        out.append(f"### {c['id']}\n\n> {c['text']}\n\n**Response:** [TODO: answer in the first sentence]\n\n"
                   f"**Change:** [TODO: quote the new text with its location (Section, page, line), "
                   f"or write \"No change: <reason>\"]\n")
    return "\n".join(out)


def parse_blocks(text: str) -> dict[str, str]:
    """Map each comment ID in a response to the text of its block."""
    marks = []
    for m in BLOCK_ID.finditer(text):
        rid = f"R{m.group(2)}.{m.group(3)}" if m.group(1) else f"R{m.group(4)}.{m.group(5)}"
        marks.append((m.start(), m.end(), rid))
    blocks: dict[str, str] = {}
    for i, (_, end, rid) in enumerate(marks):
        stop = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        blocks[rid] = blocks.get(rid, "") + text[end:stop]
    return blocks


def field(block: str, name: str) -> str | None:
    """Return the text after 'Name:' up to the next field label, or None if absent."""
    m = re.search(rf"(?im)^[\s*_>]*{name}\s*[:*_]+\s*(.*?)(?=^[\s*_>]*(?:response|change|changes in manuscript)\s*[:*_]|\Z)",
                  block, re.S)
    return m.group(1).strip(" *_\n") if m else None


def numbers(text: str) -> set[str]:
    """Normalised numbers in a text, ignoring comment IDs and manuscript locations."""
    text = LOCATION_NUM.sub(" ", text)
    out = set()
    for m in NUMBER.finditer(text):
        tok = m.group(0).rstrip(".,")
        if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", tok):
            tok = tok.replace(",", "")
        if "." in tok:
            tok = tok.rstrip("0").rstrip(".") or "0"
        out.update(tok.split(",") if "," in tok else [tok])
    return out


def check(response: str, comments: list[dict], facts: str, opts: dict) -> dict:
    """Check coverage, changes, placeholders, numbers, length and tone."""
    findings: list[dict] = []

    def add(sev: str, code: str, msg: str, cid: str = "") -> None:
        findings.append({"severity": sev, "code": code, "id": cid, "message": msg})

    blocks = parse_blocks(response)
    expected = [c["id"] for c in comments]
    for cid in expected:
        if cid not in blocks:
            add("error", "unanswered", "no response block for this comment", cid)
    for cid in blocks:
        if expected and cid not in expected:
            add("warning", "unknown-id", "response block for an ID that is not in the reviews (check numbering)", cid)

    allowed = numbers(facts) | numbers(" ".join(c["text"] for c in comments))
    for cid, block in blocks.items():
        resp, change = field(block, "response"), field(block, "change") or field(block, "changes in manuscript")
        if not resp or TODO.search(resp):
            add("error", "empty-response", "Response is missing or still TODO", cid)
        if change is None or TODO.search(change):
            add("error", "no-change-line", "Change line is missing or still TODO", cid)
        else:
            nc = NO_CHANGE.search(change)
            if nc and len(nc.group(1).split()) < 5:
                add("error", "no-change-unjustified", "'No change' needs a reason of at least five words", cid)
            elif not nc and not LOCATION.search(change):
                add("error", "change-without-location", "Change must name a location (Section, page, line, Table, Fig.)", cid)
        if PLACEHOLDER.search(block):
            add("info", "placeholder", "placeholder left for the authors to fill (expected when a fact is unknown)", cid)
        extra = sorted(numbers(block) - allowed, key=lambda s: (len(s), s))
        if extra and (facts or comments):
            add("error", "untraceable-number", f"numbers not in the reviews or results notes: {', '.join(extra)}. "
                                               "Use a [to fill: ...] placeholder instead", cid)
        low = block.lower()
        stock = [s for s in STOCK if s in low]
        if stock:
            add("warning", "tone", f"defensive or flattering stock phrase: {', '.join(stock)}", cid)
    if TODO.search(response):
        add("error", "todo-left", "TODO/TBD/??? left in the response")

    chars, words = len(response.strip()), len(response.split())
    if opts.get("max_chars") and chars > opts["max_chars"]:
        add("error", "over-char-limit", f"{chars} characters; limit {opts['max_chars']}")
    if opts.get("max_words") and words > opts["max_words"]:
        add("error", "over-word-limit", f"{words} words; limit {opts['max_words']}")

    by_rev: dict[int, list[int]] = {}
    for c in comments:
        by_rev.setdefault(c["reviewer"], [0, 0])
        by_rev[c["reviewer"]][0] += 1
        by_rev[c["reviewer"]][1] += c["id"] in blocks
    return {"comments": len(expected), "answered": sum(1 for c in expected if c in blocks),
            "coverage_by_reviewer": {f"R{k}": f"{v[1]}/{v[0]}" for k, v in sorted(by_rev.items())},
            "characters": chars, "words": words, "findings": findings,
            "ok": not any(f["severity"] == "error" for f in findings)}


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("skeleton", help="split reviews into numbered comments and print a response skeleton")
    s.add_argument("reviews", type=Path)
    s.add_argument("--json", action="store_true", help="print the comment list as JSON instead")
    c = sub.add_parser("check", help="check a response against the reviews")
    c.add_argument("response", type=Path)
    c.add_argument("--reviews", type=Path, help="the reviews (same file given to skeleton)")
    c.add_argument("--facts", type=Path, help="your results notes: every number in the response must appear here or in the reviews")
    c.add_argument("--max-chars", type=int)
    c.add_argument("--max-words", type=int)
    c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "skeleton":
            comments = split_reviews(args.reviews.read_text(encoding="utf-8-sig"))
            if not comments:
                print("error: no reviewer headings found (expected lines like 'Reviewer 1' or 'R2:')", file=sys.stderr)
                return 2
            print(json.dumps(comments, indent=2, ensure_ascii=False) if args.json else skeleton(comments))
            return 0
        response = args.response.read_text(encoding="utf-8-sig")
        comments = split_reviews(args.reviews.read_text(encoding="utf-8-sig")) if args.reviews else []
        facts = args.facts.read_text(encoding="utf-8-sig") if args.facts else ""
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.reviews and not comments:
        print("error: no comments found in --reviews (expected lines like 'Reviewer 1' or 'R2:')", file=sys.stderr)
        return 2

    rep = check(response, comments, facts, {"max_chars": args.max_chars, "max_words": args.max_words})
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        for f in rep["findings"]:
            print(f"{f['severity']:<7} {f['id'] or '-':<6} {f['code']}: {f['message']}")
        cov = ", ".join(f"{k} {v}" for k, v in rep["coverage_by_reviewer"].items())
        print(f"\n{rep['answered']}/{rep['comments']} comments answered ({cov or 'no reviews given'}); "
              f"{rep['characters']} chars, {rep['words']} words: {'PASS' if rep['ok'] else 'FAIL'}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
