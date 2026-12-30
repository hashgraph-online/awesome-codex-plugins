"""Consent form checker: readability (Flesch-Kincaid grade, Flesch reading ease) and keyword coverage of the
basic elements of informed consent in 45 CFR 46.116(b)(1)-(9) plus the 46.116(a)(5)(i) key-information opener.

Usage:
  python consent_check.py consent.txt [--target-grade 8] [--json]

Coverage is a keyword heuristic: "present" means a trigger phrase was found, NOT that the element is adequate.
A human or the IRB decides adequacy. Readability uses a syllable heuristic, so treat grades as +/- 1.

Exit codes: 0 all nine elements found and grade <= target, 1 any element missing or grade above target,
2 usage/input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys

ELEMENTS = {
    "46.116(b)(1) research statement, purpose, duration, procedures": [r"\bresearch\b", r"\bpurpose\b", r"\bprocedures?\b|\bwhat will happen\b|\bwe will ask you\b", r"\bminutes?\b|\bhours?\b|\bweeks?\b|\bmonths?\b|\bduration\b"],
    "46.116(b)(2) risks or discomforts": [r"\brisks?\b|\bdiscomforts?\b|\bharms?\b"],
    "46.116(b)(3) benefits": [r"\bbenefits?\b"],
    "46.116(b)(4) alternatives": [r"\balternatives?\b|\bother options\b|\bnot to participate\b|\binstead of (being|taking) part\b"],
    "46.116(b)(5) confidentiality": [r"\bconfidential(ity)?\b|\bprivacy\b|\bkept private\b"],
    "46.116(b)(6) compensation / injury treatment": [r"\bcompensat\w+|\bpaid\b|\bpayment\b|\binjur\w+|\bgift card\b|\bno compensation\b"],
    "46.116(b)(7) contacts": [r"\bcontact\b|\bquestions?\b[^.]{0,80}\b(call|email|phone)\b", r"\b(email|e-mail|phone|call)\b"],
    "46.116(b)(8) voluntary, no penalty, may stop": [r"\bvoluntary\b", r"\b(stop|withdraw|quit|leave)\b"],
    "46.116(b)(9) future use of identifiable data / specimens": [r"\bfuture research\b|\bfuture studies\b|\bshared with other researchers\b|\bwill not be used\b[^.]{0,60}\bfuture\b|\bother (studies|researchers)\b"],
}
KEY_INFO = [r"\bkey information\b", r"\bsummary\b|\bwhy (you|one) (might|may)\b|\bwhy you (might|may) (want|not want)\b"]


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith(("le", "ee")) and n > 1:
        n -= 1
    return max(1, n)


def readability(text: str) -> dict:
    sents = [s for s in re.split(r"(?<=[.!?])\s+|\n{2,}|\n(?=\s*[-*\u2022])", text) if re.search(r"[A-Za-z]", s)]
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    if not sents or not words:
        return {"words": 0, "sentences": 0, "fk_grade": None, "reading_ease": None}
    syl = sum(syllables(w) for w in words)
    wps, spw = len(words) / len(sents), syl / len(words)
    return {"words": len(words), "sentences": len(sents), "avg_words_per_sentence": round(wps, 1),
            "fk_grade": round(0.39 * wps + 11.8 * spw - 15.59, 1), "reading_ease": round(206.835 - 1.015 * wps - 84.6 * spw, 1)}


def long_sentences(text: str, limit: int) -> list[str]:
    out = []
    for s in re.split(r"(?<=[.!?])\s+", text):
        if len(re.findall(r"[A-Za-z']+", s)) > limit:
            out.append(s.strip()[:120])
    return out


def coverage(text: str) -> dict:
    low = text.lower()
    res = {k: all(re.search(p, low) for p in pats) for k, pats in ELEMENTS.items()}
    res["46.116(a)(5)(i) key-information opener (first 1500 chars)"] = any(re.search(p, low[:1500]) for p in KEY_INFO)
    return res


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="UTF-8 text/markdown consent form")
    ap.add_argument("--target-grade", type=float, default=8.0, help="max Flesch-Kincaid grade (default 8; set from the IRB template)")
    ap.add_argument("--max-sentence-words", type=int, default=25)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        text = open(a.file, encoding="utf-8-sig").read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not text.strip():
        print("error: empty file", file=sys.stderr)
        return 2
    rd, cov = readability(text), coverage(text)
    missing = [k for k, v in cov.items() if not v]
    too_hard = rd["fk_grade"] is not None and rd["fk_grade"] > a.target_grade
    res = {"readability": rd, "target_grade": a.target_grade, "coverage": cov, "missing_elements": missing,
           "long_sentences": long_sentences(text, a.max_sentence_words)[:10],
           "caveat": "keyword presence only; adequacy is a human/IRB decision", "pass": not missing and not too_hard}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"FK grade {rd['fk_grade']} (target <= {a.target_grade}); reading ease {rd['reading_ease']}")
        for k, v in cov.items():
            print(f"[{'x' if v else ' '}] {k}")
        for s in res["long_sentences"]:
            print("long:", s)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
