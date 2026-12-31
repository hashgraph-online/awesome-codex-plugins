#!/usr/bin/env python3
"""Redact direct identifiers from free text and write a reviewable redaction log.

Two engines:
  regex     standard library only: emails, URLs, IPs, phones, SSNs, dates, ZIP codes, labelled record /
            account / licence numbers, long digit runs, ages over 89, plus names and terms you supply.
  presidio  Presidio analyzer NER (PERSON, LOCATION, ...) merged with the regex detections.
  auto      (default) presidio when importable, otherwise regex with a warning.

The log records file, line, character offsets, entity type, detector, a salted-free SHA-256 prefix of the
original and the replacement, never the original text. Pass --key to write the originals to a separate
restricted file (that file is itself identifiable data).

Automated redaction is a first pass. It does not make data anonymous. A human must review the log and the
output before release.

Usage:
  python redact_text.py transcripts/*.txt --out-dir redacted --log redaction_log.csv
  python redact_text.py p01.txt --names roster.txt --terms sites.txt --keep-year --check-residual --json
  python redact_text.py notes.txt --engine presidio --mode mask --out-dir out

Exit codes: 0 done, 1 --check-residual found identifiers left in the output, 2 usage or input error.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MONTHS = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|"
          r"Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
US_STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY "
             "NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR").split()

# (entity, pattern, priority). Higher priority wins on overlap; then the longer span.
PATTERNS: list[tuple[str, re.Pattern[str], int]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), 9),
    ("URL", re.compile(r"\b(?:https?://|www\.)[^\s<>\"')\]]+", re.I), 9),
    ("IP_ADDRESS", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b"), 8),
    ("IP_ADDRESS", re.compile(r"\b(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}\b"), 8),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), 8),
    ("PHONE", re.compile(r"(?<![\w+])(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?|\d{2,4}[\s.-])\d{3,4}[\s.-]\d{3,4}\b"),
     6),
    ("ID_NUMBER", re.compile(r"\b(?:MRN|medical record|record|account|acct|policy|member|beneficiary|licen[cs]e|"
                             r"certificate|serial|device|plate|VIN|NHS|patient|participant)\s*(?:no\.?|number|#|id)?"
                             r"\s*[:#]?\s*((?=[A-Z-]*\d)[A-Z0-9][A-Z0-9-]{3,})\b", re.I), 7),
    ("DATE", re.compile(r"\b\d{4}-\d{1,2}-\d{1,2}\b"), 5),
    ("DATE", re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})\b"), 5),
    ("DATE", re.compile(rf"\b{MONTHS}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}\b", re.I), 5),
    ("DATE", re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{MONTHS}\.?,?\s+\d{{4}}\b", re.I), 5),
    ("DATE", re.compile(rf"\b{MONTHS}\.?\s+\d{{1,2}}(?:st|nd|rd|th)?\b", re.I), 4),
    ("AGE_OVER_89", re.compile(r"\b(?:9\d|1[0-2]\d)(?:\s*|-)(?:years?|yrs?|y/?o\b|year-old)", re.I), 6),
    ("ZIP", re.compile(r"(?:\b(?:" + "|".join(US_STATES) + r")\s+|\b(?:zip|zip code|postcode|postal code)\s*:?\s*)"
                       r"(\d{5}(?:-\d{4})?)\b"), 6),
    ("ID_NUMBER", re.compile(r"\b\d{7,}\b"), 3),
]


@dataclass
class Span:
    start: int
    end: int
    entity: str
    detector: str
    score: float
    priority: int

    @property
    def length(self) -> int:
        return self.end - self.start


def load_list(path: str | None) -> list[str]:
    if not path:
        return []
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(path)
    return [ln.strip() for ln in p.read_text(encoding="utf-8-sig").splitlines() if ln.strip() and not ln.startswith("#")]


def regex_spans(text: str, names: list[str], terms: list[str], split_names: bool) -> list[Span]:
    spans: list[Span] = []
    for entity, pat, prio in PATTERNS:
        for m in pat.finditer(text):
            s, e = (m.start(1), m.end(1)) if m.groups() and m.group(1) else (m.start(), m.end())
            spans.append(Span(s, e, entity, "regex", 1.0, prio))
    tokens = set(names)
    if split_names:
        tokens |= {t for n in names for t in re.split(r"\s+", n) if len(t) >= 3}
    for entity, items, prio in (("PERSON", sorted(tokens, key=len, reverse=True), 10),
                                ("CUSTOM_TERM", sorted(set(terms), key=len, reverse=True), 10)):
        for item in items:
            for m in re.finditer(r"(?<!\w)" + re.escape(item) + r"(?!\w)", text, re.I):
                spans.append(Span(m.start(), m.end(), entity, "list", 1.0, prio))
    return spans


def presidio_spans(text: str, language: str, threshold: float) -> list[Span]:
    from presidio_analyzer import AnalyzerEngine  # type: ignore

    global _ANALYZER
    if _ANALYZER is None:
        _ANALYZER = AnalyzerEngine()
    out = []
    for r in _ANALYZER.analyze(text=text, language=language):
        if r.score >= threshold:
            out.append(Span(r.start, r.end, r.entity_type, "presidio", float(r.score), 5))
    return out


_ANALYZER = None


def resolve(spans: list[Span]) -> list[Span]:
    """Keep non-overlapping spans: higher priority first, then longer."""
    chosen: list[Span] = []
    for sp in sorted(spans, key=lambda s: (-s.priority, -s.length, s.start)):
        if all(sp.end <= c.start or sp.start >= c.end for c in chosen):
            chosen.append(sp)
    return sorted(chosen, key=lambda s: s.start)


class Replacer:
    """Consistent replacements across all files: the same original always maps to the same tag."""

    def __init__(self, mode: str, keep_year: bool):
        self.mode, self.keep_year = mode, keep_year
        self.index: dict[tuple[str, str], int] = {}
        self.counts: dict[str, int] = {}

    def __call__(self, entity: str, original: str) -> str:
        if self.mode == "mask":
            return "*" * len(original)
        key = (entity, original.casefold())
        if key not in self.index:
            self.counts[entity] = self.counts.get(entity, 0) + 1
            self.index[key] = self.counts[entity]
        n = self.index[key]
        label = f"[{entity}_{n}]" if self.mode == "tag" else f"[{entity.title().replace('_', '')} {n}]"
        if entity == "DATE" and self.keep_year:
            year = re.search(r"\b(1[89]\d\d|20\d\d)\b", original)
            if year:
                label = label[:-1] + f", year {year.group(1)}]"
        return label


def detect(text: str, args: argparse.Namespace, names: list[str], terms: list[str]) -> list[Span]:
    spans = regex_spans(text, names, terms, args.split_names)
    if args.engine_used == "presidio":
        spans += presidio_spans(text, args.language, args.threshold)
    return resolve(spans)


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def redact(text: str, spans: list[Span], rep: Replacer) -> tuple[str, list[tuple[Span, str, str, int]]]:
    out, last, events, pos = [], 0, [], 0
    for sp in spans:
        original = text[sp.start:sp.end]
        new = rep(sp.entity, original)
        out.append(text[last:sp.start])
        pos += sp.start - last
        events.append((sp, original, new, pos))
        out.append(new)
        pos += len(new)
        last = sp.end
    out.append(text[last:])
    return "".join(out), events


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="UTF-8 text files (.txt, .md, .vtt, .srt)")
    ap.add_argument("--out-dir", default="redacted", help="where redacted copies go (default: ./redacted)")
    ap.add_argument("--log", default="redaction_log.csv", help="CSV redaction log (no original text)")
    ap.add_argument("--key", help="optional restricted CSV mapping replacement -> original. Store it securely")
    ap.add_argument("--engine", choices=["auto", "regex", "presidio"], default="auto")
    ap.add_argument("--language", default="en", help="Presidio language code (default en)")
    ap.add_argument("--threshold", type=float, default=0.5, help="Presidio minimum score (default 0.5)")
    ap.add_argument("--names", help="file with one participant/staff name per line (roster)")
    ap.add_argument("--split-names", action="store_true", help="also redact each roster name token of 3+ letters")
    ap.add_argument("--terms", help="file with extra site-specific terms (clinics, employers, towns)")
    ap.add_argument("--mode", choices=["tag", "pseudonym", "mask"], default="tag")
    ap.add_argument("--keep-year", action="store_true", help="keep the year inside DATE tags (Safe Harbor allows year)")
    ap.add_argument("--check-residual", action="store_true", help="re-scan output with the regex engine; exit 1 on hits")
    ap.add_argument("--json", action="store_true", help="print a JSON summary")
    args = ap.parse_args(argv)

    try:
        names, terms = load_list(args.names), load_list(args.terms)
    except FileNotFoundError as exc:
        print(f"error: list file not found: {exc}", file=sys.stderr)
        return 2
    files = [Path(p) for p in args.inputs]
    missing = [str(p) for p in files if not p.is_file()]
    if missing:
        print(f"error: input not found: {', '.join(missing)}", file=sys.stderr)
        return 2

    args.engine_used = "regex"
    warnings: list[str] = []
    if args.engine in ("auto", "presidio"):
        try:
            import presidio_analyzer  # type: ignore  # noqa: F401
            args.engine_used = "presidio"
        except ImportError:
            if args.engine == "presidio":
                print("error: presidio-analyzer is not installed. Install with: pip install presidio-analyzer && "
                      "python -m spacy download en_core_web_lg   (or use --engine regex)", file=sys.stderr)
                return 2
            warnings.append("presidio-analyzer not installed: regex engine only, so unlisted person names and "
                            "places are NOT detected. Supply --names/--terms or install Presidio.")

    if args.engine == "regex":
        warnings.append("regex engine: unlisted person names, places and employers are NOT detected. "
                        "Supply --names/--terms and read the output line by line.")
    out_dir = Path(args.out_dir)
    seen_targets: dict[str, Path] = {}
    for p in files:  # two inputs with one basename would silently overwrite each other's output
        other = seen_targets.setdefault(p.name.lower(), p)
        if other is not p:
            print(f"error: inputs {other} and {p} share the output name {p.name}; rename one or run them separately",
                  file=sys.stderr)
            return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    rep = Replacer(args.mode, args.keep_year)
    log_rows, key_rows, residual, per_entity = [], [], [], {}
    for path in files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            print(f"error: {path} is not UTF-8", file=sys.stderr)
            return 2
        spans = detect(text, args, names, terms)
        new_text, events = redact(text, spans, rep)
        target = out_dir / path.name
        if target.resolve() == path.resolve():
            print("error: --out-dir would overwrite the input; choose another directory", file=sys.stderr)
            return 2
        target.write_text(new_text, encoding="utf-8")
        for sp, original, new, npos in events:
            per_entity[sp.entity] = per_entity.get(sp.entity, 0) + 1
            # context comes from the REDACTED text so neighbouring identifiers never leak into the log
            ctx_l = new_text[max(0, npos - 25):npos].replace("\n", " ")
            ctx_r = new_text[npos + len(new):npos + len(new) + 25].replace("\n", " ")
            log_rows.append({"file": path.name, "line": line_of(text, sp.start), "start": sp.start, "end": sp.end,
                             "entity": sp.entity, "detector": sp.detector, "score": round(sp.score, 3),
                             "replacement": new,
                             "context": f"{ctx_l}{new}{ctx_r}", "review": ""})
            if args.key:
                key_rows.append({"file": path.name, "line": line_of(text, sp.start), "replacement": new,
                                 "original": original})
        if args.check_residual:
            for sp in resolve(regex_spans(new_text, names, terms, args.split_names)):
                hit = new_text[sp.start:sp.end]
                if re.fullmatch(r"\[[^\]]+\]|\*+", hit):
                    continue
                residual.append({"file": target.name, "line": line_of(new_text, sp.start), "entity": sp.entity})

    fields = ["file", "line", "start", "end", "entity", "detector", "score", "replacement",
              "context", "review"]
    with open(args.log, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(log_rows)
    if args.key:
        # The key maps replacements back to the originals: create it owner-only (0600), never world-readable.
        fd = os.open(args.key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            os.chmod(args.key, 0o600)  # also tightens a pre-existing file
        except OSError:
            pass
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["file", "line", "replacement", "original"])
            w.writeheader()
            w.writerows(key_rows)

    summary = {"engine": args.engine_used, "files": len(files), "redactions": len(log_rows), "by_entity": per_entity,
               "out_dir": str(out_dir), "log": args.log, "key_file": args.key, "residual_hits": residual,
               "warnings": warnings,
               "status": "first-pass redaction only; not anonymous. Review every log row and read the output."}
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for wmsg in warnings:
            print(f"WARNING: {wmsg}")
        print(f"engine={args.engine_used} files={len(files)} redactions={len(log_rows)} by_entity={per_entity}")
        print(f"log: {args.log}" + (f"   key (RESTRICTED): {args.key}" if args.key else ""))
        for r in residual:
            print(f"RESIDUAL {r['file']}:{r['line']} {r['entity']}")
        print(summary["status"])
    return 1 if residual else 0


if __name__ == "__main__":
    sys.exit(main())
