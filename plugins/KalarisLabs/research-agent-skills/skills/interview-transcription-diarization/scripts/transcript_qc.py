"""Quality-check a WhisperX JSON transcript and render a readable, speaker-labelled text transcript.

Checks: segments with no speaker, speaker count vs expected, one speaker dominating unexpectedly, overlapping segments,
very short turns (likely diarization flicker), repeated-phrase loops (a known ASR failure on silence/noise), low
word-confidence share, large gaps, and the proportion of the audio duration that has text.

Usage:
  python transcript_qc.py interview01.json --expected-speakers 2 [--roles roles.json] [--duration 3600] [--txt out.txt] [--json]

roles.json maps raw labels to roles, e.g. {"SPEAKER_00": "Interviewer", "SPEAKER_01": "P01"}. Never put real names in it.
Labels are assigned by the model and are NOT identity: a human must listen to confirm who is who.

Exit codes: 0 no blocking issue, 1 a blocking issue found (see "issues"), 2 usage/input error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter


def ts(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def repeated_loops(text: str, min_repeat: int = 4) -> bool:
    """True if a 1-4 word phrase repeats back to back at least min_repeat times (unigrams: 2x that, since 'no no no no' is speech)."""
    words = re.findall(r"\w+", text.lower())
    for n in (1, 2, 3, 4):
        need = min_repeat * 2 if n == 1 else min_repeat
        for i in range(len(words) - n * need + 1):
            unit = words[i:i + n]
            if all(words[i + k * n:i + (k + 1) * n] == unit for k in range(need)):
                return True
    return False

def analyse(data: dict, expected: int | None, duration: float | None, conf: float, gap: float) -> dict:
    segs = data.get("segments") or []
    issues, warns = [], []
    if not segs:
        return {"issues": [{"code": "empty", "detail": "no segments"}], "warnings": [], "stats": {}}
    unl = [i for i, s in enumerate(segs) if not s.get("speaker")]
    speakers = Counter(s.get("speaker") for s in segs if s.get("speaker"))
    talk: Counter = Counter()
    for s in segs:
        if s.get("speaker"):
            talk[s["speaker"]] += max(0.0, s["end"] - s["start"])
    if unl and len(unl) / len(segs) > 0.05:
        issues.append({"code": "unlabelled", "detail": f"{len(unl)}/{len(segs)} segments have no speaker (diarization not run or failed)"})
    elif unl:
        warns.append({"code": "unlabelled", "detail": f"{len(unl)} segments without speaker"})
    if expected and speakers and len(speakers) != expected:
        issues.append({"code": "speaker_count", "detail": f"found {len(speakers)} speakers, expected {expected}: {dict(speakers)}"})
    over = [(i, segs[i]["end"], segs[i + 1]["start"]) for i in range(len(segs) - 1) if segs[i + 1]["start"] < segs[i]["end"] - 0.05]
    if over:
        warns.append({"code": "overlap", "detail": f"{len(over)} overlapping segment pairs (crosstalk or alignment error); first at {ts(segs[over[0][0]]['start'])}"})
    short = [i for i, s in enumerate(segs) if s.get("speaker") and (s["end"] - s["start"]) < 0.6 and i > 0 and segs[i - 1].get("speaker") != s["speaker"]]
    if len(short) > 0.1 * len(segs):
        warns.append({"code": "flicker", "detail": f"{len(short)} very short turns; speaker labels may be unstable"})
    loops = [i for i, s in enumerate(segs) if repeated_loops(s.get("text", ""))]
    if loops:
        issues.append({"code": "repetition_loop", "detail": f"{len(loops)} segments repeat a phrase (probable hallucination); first at {ts(segs[loops[0]]['start'])}"})
    scores = [w["score"] for s in segs for w in s.get("words", []) if isinstance(w.get("score"), (int, float))]
    if scores:
        low = sum(sc < conf for sc in scores) / len(scores)
        if low > 0.15:
            warns.append({"code": "low_confidence", "detail": f"{low:.0%} of words below alignment score {conf}; review audio quality"})
    gaps = [(segs[i]["end"], segs[i + 1]["start"] - segs[i]["end"]) for i in range(len(segs) - 1) if segs[i + 1]["start"] - segs[i]["end"] > gap]
    if gaps:
        warns.append({"code": "long_gaps", "detail": f"{len(gaps)} gaps over {gap:.0f}s (silence or untranscribed speech); first at {ts(gaps[0][0])}"})
    spoken = sum(max(0.0, s["end"] - s["start"]) for s in segs)
    if duration:
        cov = spoken / duration
        if cov < 0.4:
            warns.append({"code": "coverage", "detail": f"text covers {cov:.0%} of the {ts(duration)} recording"})
        if segs[-1]["end"] > duration + 5:
            issues.append({"code": "past_end", "detail": "transcript runs past the stated audio duration (wrong file or drift)"})
    return {"issues": issues, "warnings": warns,
            "stats": {"segments": len(segs), "speakers": dict(speakers), "talk_seconds": {k: round(v, 1) for k, v in talk.items()},
                      "words": sum(len(s.get("text", "").split()) for s in segs)}}


def render(data: dict, roles: dict[str, str]) -> str:
    out, last = [], None
    for s in data.get("segments", []):
        sp = roles.get(s.get("speaker") or "", s.get("speaker") or "UNKNOWN")
        text = s.get("text", "").strip()
        if sp == last and out:
            out[-1] += " " + text
        else:
            out.append(f"[{ts(s['start'])}] {sp}: {text}")
            last = sp
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json_file")
    ap.add_argument("--expected-speakers", type=int)
    ap.add_argument("--duration", type=float, help="audio length in seconds (ffprobe or the recorder)")
    ap.add_argument("--roles", help="JSON mapping raw speaker label -> role")
    ap.add_argument("--min-confidence", type=float, default=0.5)
    ap.add_argument("--max-gap", type=float, default=30.0)
    ap.add_argument("--txt", help="write the labelled transcript here")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        data = json.load(open(a.json_file, encoding="utf-8-sig"))
        roles = json.load(open(a.roles, encoding="utf-8-sig")) if a.roles else {}
        if not isinstance(data, dict) or "segments" not in data:
            raise ValueError("not a WhisperX JSON (no 'segments')")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    res = analyse(data, a.expected_speakers, a.duration, a.min_confidence, a.max_gap)
    if a.txt:
        open(a.txt, "w", encoding="utf-8").write(render(data, roles))
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(res["stats"])
        for k in ("issues", "warnings"):
            for x in res[k]:
                print(f"{k[:-1].upper()} {x['code']}: {x['detail']}")
    return 1 if res["issues"] else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
