#!/usr/bin/env python3
"""Gate before rendering the film (any render-fast.js run that writes an .mp4 of film.html).
usage: film_gate.py <project-dir>          (the folder that holds film.html)
Passes only if all four artifacts exist:
  1. refs_gate.py passes (≥6 real contact sheets + ≥6 technique entries written from them);
  2. shotmap.md (or docs/shotmap.md) is a table with a `technique` column filled on every row;
  3. music/events.json from music_events.py (the edit is the music; voice-led explainers run it on the mix);
  4. a side-by-side page of 3 style frames — stills/style-frames.html or docs/style-frames.md — with
     ≥3 frames and naming ≥2 technique-sheet entries it fuses.
Prints ✓ or exits 1 with what is missing and the command to run next. promo-guard.py
(PreToolUse hook) calls this and blocks the render when it fails. Stills (--stills) are not gated.
Why: 2026-10-26 港乐 EP.01 was rendered six times with no shotmap, no events.json and an
unreferenced style ("我补"); every round was rejected as ugly."""
import math, glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from refs_gate import check as refs_check  # noqa: E402

TECH_COL = r"technique|技法|转场机制|轉場機制|transition mechanism"


def table_rows(text):
    rows = [l.strip() for l in text.splitlines() if l.strip().startswith("|")]
    out = []
    for l in rows:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        out.append(cells)
    return out


def gate(proj):
    fails = []
    skill = HERE
    # 1 · references
    problems, rejected, _, complete = refs_check(proj)
    ids = {re.split(r"[\s—–(（:：,，]", h, maxsplit=1)[0].lower() for h in complete}
    if problems:
        fails.append(("refs_gate ✗: " + "; ".join(problems)
                      + (f" ({len(rejected)} entries not counted, e.g. {rejected[0]})" if rejected else ""),
                      f"(mkdir -p refs && cd refs && bash ../tools/ref_frames.sh <url> <name>) then write refs/technique-sheets.md from the sheet; check with python3 {skill}/refs_gate.py {proj}"))
    # 2 · shot map
    sm = next((p for p in (os.path.join(proj, "shotmap.md"), os.path.join(proj, "docs", "shotmap.md")) if os.path.exists(p)), None)
    if not sm:
        fails.append(("no shotmap.md", "write shotmap.md (SKILL §5): | time | music event | picture | technique | carries over | words |, one row per scene and transition"))
    else:
        rows = table_rows(open(sm, encoding="utf-8").read())
        hdr = next((r for r in rows if any(re.search(TECH_COL, c, re.I) for c in r)), None)
        if not hdr:
            fails.append((f"{os.path.relpath(sm, proj)} has no `technique` column", "add a technique column: the motion-lib function + parameters of each transition (vfx-techniques.md §1)"))
        else:
            k = next(i for i, c in enumerate(hdr) if re.search(TECH_COL, c, re.I))
            body = rows[rows.index(hdr) + 1:]
            empty = [r[0] for r in body if len(r) <= k or not r[k] or r[k] in ("-", "—", "？", "?")]
            if len(body) < 4:
                fails.append((f"shotmap.md has {len(body)} rows (need ≥4)", "map every scene and transition, in seconds, on music events"))
            elif empty:
                fails.append((f"shotmap.md: technique empty on rows {', '.join(empty[:6])}", "name the mechanism for every row (match cut, morph, iris, inkReveal, whipPan …); a plain cut only as a deliberate stutter"))
    # 3 · music events
    ev = os.path.join(proj, "music", "events.json")
    ok = False
    if os.path.exists(ev):
        try:
            with open(ev) as stream:
                events = json.load(stream)
            levels = events.get("level_30fps", [])
            ok = (isinstance(levels, list) and len(levels) >= 3 and
                  all(type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in levels)
                  and max(levels) > 0)
        except Exception:
            pass
    if not ok:
        fails.append(("no usable music/events.json", f"$FF -y -i <track or mix> -ac 1 -ar 22050 music/mono.wav && python3 {skill}/music_events.py music/mono.wav music/"))
    # 4 · three style frames side by side, each tied to references
    pages = [p for p in (os.path.join(proj, "stills", "style-frames.html"), os.path.join(proj, "docs", "style-frames.md"),
                         os.path.join(proj, "docs", "style-frames.html"), os.path.join(proj, "stills", "style-frames.md")) if os.path.exists(p)]
    if not pages:
        sheet = glob.glob(os.path.join(proj, "stills", "*style*frame*.*"))
        fails.append(("no style-frame page (stills/style-frames.html or docs/style-frames.md)" + (f"; {os.path.relpath(sheet[0], proj)} alone does not say which references each frame fuses" if sheet else ""),
                      f'node tools/render-fast.js "film.html?dir=a" stills/a --stills 1.2 (×3 directions), then write the page: each frame beside its references — taken / changed / still short of'))
    else:
        txt = open(pages[0], encoding="utf-8").read()
        media = len(re.findall(r"<(?:img|video)\b|!\[[^\]]*\]\(", txt, re.I))
        cited = {i for i in ids if i and re.search(re.escape(i), txt, re.I)}
        if media < 3:
            fails.append((f"{os.path.relpath(pages[0], proj)} shows {media} frames (need 3 directions)", "render one style frame per direction and put all three side by side"))
        if len(cited) < 2:
            fails.append((f"{os.path.relpath(pages[0], proj)} cites {len(cited)} technique-sheet entries (need ≥2; a style with no reference — 「我补」 — was rejected)",
                          "under each frame name the refs/technique-sheets.md entries it fuses (by their ### id) and what was taken from each"))
    # 5 · tools picked before the build (references/tool-scout.md)
    from tools_check import check as tools_check
    for b in tools_check(proj):
        fails.append((b, f"write docs/tools.md, then python3 {skill}/tools_check.py {proj}"))
    return fails


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    proj = os.path.abspath(sys.argv[1])
    fails = gate(proj)
    if fails:
        lines = [f"✗ film_gate: not ready to render the film ({proj})"]
        for i, (what, nxt) in enumerate(fails, 1):
            lines.append(f"  {i}. {what}\n     → {nxt}")
        sys.exit("\n".join(lines))
    print(f"✓ film_gate: refs, shotmap, music/events.json and 3 style frames present ({proj})")
