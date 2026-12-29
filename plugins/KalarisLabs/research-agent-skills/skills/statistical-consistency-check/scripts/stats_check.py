#!/usr/bin/env python3
"""statcheck-style recomputation of p-values from APA-formatted test results in a text file.

Finds t(df) = x, F(df1, df2) = x, chi2(df) = x, z = x, r(df) = x followed by p = / < / > value, recomputes p
taking the rounding of the reported statistic into account, and flags inconsistencies and decision errors
(alpha default .05). Two-tailed unless --one-tailed. Standard library only.
Exit 0 = no inconsistency, 1 = at least one inconsistency, 2 = usage error, 3 = nothing found to check.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _dist as D  # noqa: E402

NUM = r"-?\d*\.?\d+"
PAT = re.compile(
    rf"(?P<kind>[tFzr]|(?:\u03c7|\\\\chi|chi)\s*(?:\^?2|\u00b2)?)\s*(?:\((?P<df>[^)]*)\))?\s*=\s*(?P<stat>{NUM})\s*[,;]\s*[pP]\s*(?P<op>[=<>\u2264\u2265])\s*(?P<p>\d*\.\d+(?:e-?\d+)?)",
)


def decimals(s: str) -> int:
    return len(s.split(".")[1]) if "." in s else 0


def p_for(kind, stat, dfs, one_tailed):
    if kind == "t":
        p = D.t_sf2(stat, dfs[0])
    elif kind == "F":
        p = D.f_sf(stat, dfs[0], dfs[1])
    elif kind == "chi2":
        p = D.chi2_sf(stat, dfs[0])
    elif kind == "z":
        p = D.norm_sf2(stat)
    else:
        p = D.r_sf2(stat, dfs[0])
    return p / 2 if one_tailed and kind != "chi2" and kind != "F" else p


def check(text: str, alpha: float, one_tailed: bool):
    out = []
    for m in PAT.finditer(text):
        raw = m.group("kind")
        kind = raw if raw in ("t", "F", "z", "r") else "chi2"
        stat_s, p_s, op = m.group("stat"), m.group("p"), m.group("op")
        df_s = (m.group("df") or "").replace(" ", "")
        try:
            dfs = [float(x) for x in re.findall(r"\d+\.?\d*", re.sub(r"[Nn]\s*=\s*\d+", "", df_s.replace(",", " ")))]
        except ValueError:
            continue
        need = 2 if kind == "F" else (0 if kind == "z" else 1)
        if len(dfs) < need:
            continue
        stat = float(stat_s)
        if stat < 0 and kind in ("F", "chi2"):  # F and chi-square cannot be negative: never "fix" it with abs()
            out.append({"text": m.group(0), "kind": kind, "stat": stat, "df": dfs, "reported_p": f"{op}{p_s}",
                        "recomputed_p": None, "p_range": None, "consistent": False, "decision_error": False,
                        "invalid": f"{kind} cannot be negative", "line": text.count("\n", 0, m.start()) + 1})
            continue
        half = 0.5 * 10 ** -decimals(stat_s)
        lo_s, hi_s = max(abs(stat) - half, 0.0), abs(stat) + half
        p_hi, p_lo = p_for(kind, lo_s, dfs, one_tailed), p_for(kind, hi_s, dfs, one_tailed)
        p_mid = p_for(kind, abs(stat), dfs, one_tailed)
        rep = float(p_s)
        hp = 0.5 * 10 ** -decimals(p_s)
        if op == "=":
            ok = not (p_hi < rep - hp - 1e-15 or p_lo > rep + hp + 1e-15)
            reported_sig = rep < alpha
        elif op in ("<", "≤"):
            ok = p_lo < rep or (op == "≤" and p_lo <= rep)
            reported_sig = rep <= alpha
        else:
            ok = p_hi > rep
            reported_sig = False
        if op == "=":
            decision = (reported_sig and p_lo >= alpha) or (not reported_sig and p_hi < alpha)
        else:
            decision = (op in ("<", "\u2264") and reported_sig and p_hi >= alpha) or (op == ">" and p_lo < alpha)
        out.append({"text": m.group(0), "kind": kind, "stat": stat, "df": dfs, "reported_p": f"{op}{p_s}",
                    "recomputed_p": p_mid, "p_range": [p_lo, p_hi], "consistent": ok,
                    "decision_error": bool(decision) and not ok, "line": text.count("\n", 0, m.start()) + 1})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", help="manuscript text (.txt/.md/.tex) or '-' for stdin")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--one-tailed", action="store_true", help="treat reported p-values as one-tailed (t, z, r only)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="strict")
    try:
        text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    except UnicodeDecodeError:
        src = "stdin" if a.file == "-" else a.file
        print(f"error: {src} is not UTF-8; save it as UTF-8 and try again", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    rows = check(text, a.alpha, a.one_tailed)
    bad = [r for r in rows if not r["consistent"]]
    res = {"n_checked": len(rows), "n_inconsistent": len(bad), "n_decision_errors": sum(r["decision_error"] for r in rows),
           "results": rows, "note": "Not detected: statistics not in APA format, tables, one-tailed tests unless --one-tailed, "
                                    "corrections (Greenhouse-Geisser) that change df."}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for r in rows:
            flag = "OK " if r["consistent"] else ("DECISION" if r["decision_error"] else "INCONS")
            if r.get("invalid"):
                print(f"[INVALID] line {r['line']}: {r['text']} -> {r['invalid']}")
                continue
            print(f"[{flag}] line {r['line']}: {r['text']} -> recomputed p = {r['recomputed_p']:.4g}")
        print(f"{len(rows)} checked, {len(bad)} inconsistent, {res['n_decision_errors']} decision errors")
    if not rows:
        return 3
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

