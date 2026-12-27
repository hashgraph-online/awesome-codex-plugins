#!/usr/bin/env python3
"""Trace every reported number in a manuscript back to a number in analysis output files.

Extracts decimal numbers and percentages from the manuscript (skipping years, citation brackets, URLs, DOIs,
section numbers) and looks each one up, after rounding to the decimals as written, in numbers found in the output
files (CSV, JSON, TXT, LOG). Untraced numbers are listed; they are never "assumed fine".
Standard library only. Exit 0 = all traced, 1 = some untraced, 2 = usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

NUM = re.compile(r"(?<![\w.])([-\u2212+]?(?:\d+\.\d+|\.\d+|\d+(?=\s?%)))(\s?%)?")
SKIP_CONTEXT = re.compile(r"(https?://\S+|doi:\S+|10\.\d{4,}/\S+|\[[\d,\s\u2013-]+\]|\b(?:19|20)\d{2}[a-z]?\b)", re.I)


def strip_markup(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    return SKIP_CONTEXT.sub(" ", text)


def manuscript_numbers(text: str):
    out = []
    for ln, line in enumerate(strip_markup(text).splitlines(), 1):
        if re.match(r"\s*#{1,6}\s", line):
            continue
        for m in NUM.finditer(line):
            tok = m.group(1).replace("\u2212", "-")
            pct = bool(m.group(2))
            if tok.lstrip("+-").isdigit() and not pct:
                continue
            dec = len(tok.split(".")[1]) if "." in tok else 0
            out.append({"text": tok + ("%" if pct else ""), "value": float(tok), "decimals": dec, "percent": pct, "line": ln})
    return out


def output_numbers(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    vals = []
    if path.suffix.lower() == ".json":
        try:
            def walk(o):
                if isinstance(o, bool):
                    return
                if isinstance(o, (int, float)):
                    vals.append(float(o))
                elif isinstance(o, dict):
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(json.loads(text))
            return vals
        except ValueError:
            pass
    for tok in re.findall(r"[-+]?(?:\d+\.\d+(?:[eE][-+]?\d+)?|\.\d+|\d+(?:[eE][-+]?\d+)?)", text):
        try:
            vals.append(float(tok))
        except ValueError:
            pass
    return vals


def rnd(x: float, d: int) -> Decimal:
    return Decimal(repr(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)


def matches(ms, o: float):
    target = Decimal(repr(ms["value"])).quantize(Decimal(1).scaleb(-ms["decimals"]))
    cands = [(o, "as is")]
    if ms["percent"]:
        cands.append((o * 100, "fraction x 100"))
    out = []
    for c, how in cands:
        if rnd(c, ms["decimals"]) == target:
            out.append(how)
        elif rnd(abs(c), ms["decimals"]) == abs(target) and c != 0:
            out.append(how + ", sign differs")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("manuscript")
    ap.add_argument("--outputs", nargs="+", required=True, help="analysis output files")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        ms = manuscript_numbers(Path(a.manuscript).read_text(encoding="utf-8"))
        pool = {p: output_numbers(Path(p)) for p in a.outputs}
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    traced, untraced = [], []
    for item in ms:
        hit = None
        for p, vals in pool.items():
            for o in vals:
                how = matches(item, o)
                if how:
                    hit = {"source": p, "output_value": o, "how": how[0]}
                    break
            if hit:
                break
        (traced if hit else untraced).append({**item, **(hit or {})})
    res = {"n_numbers": len(ms), "n_traced": len(traced), "n_untraced": len(untraced), "untraced": untraced, "traced": traced,
           "note": "A match proves the number occurs in the outputs, not that it is the right quantity; review the 'how' and sign flags."}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for u in untraced:
            print(f"UNTRACED line {u['line']}: {u['text']}")
        print(f"{len(traced)} traced, {len(untraced)} untraced of {len(ms)}")
    return 0 if not untraced else 1


if __name__ == "__main__":
    sys.exit(main())
