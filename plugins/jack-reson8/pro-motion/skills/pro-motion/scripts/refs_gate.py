#!/usr/bin/env python3
"""Gate before any style frame: real reference frames must exist and be written up.
usage: refs_gate.py <project-dir> [--min 6]
Passes only if <project>/refs/ has at least N contact sheets (*_sheet.jpg/png from ref_frames.sh)
and a technique sheet (refs/technique-sheets.md or research.md) with at least N entries ("### ")
that each
  - name a palette, a transition and a signature move,
  - name a contact sheet (`<name>_sheet.jpg`, or an entry id equal to a sheet's <name>) that
    really exists under refs/ — the entry was written from frames, not from memory,
  - carry no "unverified" marker anywhere (待核 / 未抽帧 / 未找到 / 凭记忆 / from memory / TODO).
Frames drawn from memory failed every time ("都好丑，你没好好找参考吧"); on 2026-10-26 four
Sonnet entries headed 「未抽帧，待核」 still counted and the film was rejected six rounds running."""
import glob, os, re, sys

UNVERIFIED = r"待核|待補|待补|未抽帧|未抽幀|未看画面|未看畫面|未找到|凭记忆|憑記憶|仅凭公开资料|from memory|unverified|not (?:yet )?(?:pulled|watched)|\bTODO\b"
FIELDS = {"palette": r"palette|配色", "transition": r"transition|转场|轉場", "signature": r"signature|招牌"}


def check(proj, need=6):
    refs = os.path.join(proj, "refs")
    sheets = []
    from PIL import Image
    for sheet in glob.glob(os.path.join(refs, "**", "*_sheet.*"), recursive=True):
        if not sheet.lower().endswith((".png",".jpg",".jpeg",".webp")):
            continue
        try:
            with Image.open(sheet) as img:
                img.verify()
            sheets.append(sheet)
        except (OSError, ValueError, SyntaxError):
            continue
    sheet_names = {os.path.basename(p) for p in sheets}
    sheet_ids = {re.sub(r"_sheet\..*$", "", n).lower() for n in sheet_names}
    notes = next((p for p in (os.path.join(refs, "technique-sheets.md"), os.path.join(proj, "research.md")) if os.path.exists(p)), None)
    entries = re.split(r"^### ", open(notes, encoding="utf-8").read(), flags=re.M)[1:] if notes else []
    complete, rejected, used = [], [], set()
    for e in entries:
        head = e.split("\n", 1)[0].strip()
        eid = re.split(r"[\s—–(（:：,，]", head, maxsplit=1)[0].lower()
        missing = [k for k, p in FIELDS.items() if not re.search(p, e, re.I)]
        named = set(re.findall(r"[\w.\-]+_sheet\.(?:jpe?g|png|webp)", e, re.I))
        eligible = {re.sub(r"_sheet\..*$", "", n).lower() for n in named & sheet_names}
        if eid in sheet_ids:
            eligible.add(eid)
        available = eligible - used
        has_sheet = bool(eligible)
        if re.search(UNVERIFIED, e, re.I):
            rejected.append(f"{head[:60]} — marked unverified (待核/未抽帧/凭记忆); pull frames and rewrite it, or delete it")
        elif not has_sheet:
            why = f"names {', '.join(sorted(named))} but that file is not in refs/" if named else "names no <name>_sheet.jpg"
            rejected.append(f"{head[:60]} — {why}; run ref_frames.sh and cite the sheet")
        elif not available:
            rejected.append(f"{head[:60]} — this source is already counted")
        elif missing:
            rejected.append(f"{head[:60]} — missing {', '.join(missing)}")
        else:
            used.add(eid if eid in available else sorted(available)[0])
            complete.append(head)
    problems = []
    if len(sheets) < need:
        problems.append(f"{len(sheets)} contact sheets in refs/ (need {need}); run scripts/ref_frames.sh on official uploads")
    if not notes:
        problems.append("no refs/technique-sheets.md")
    elif len(complete) < need:
        problems.append(f"{len(complete)} complete technique entries (need {need}, each from a real sheet, with palette, transition, signature move)")
    return problems, rejected, sheets, complete


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    need = int(a[a.index("--min") + 1]) if "--min" in a else 6
    problems, rejected, sheets, complete = check(a[0], need)
    if problems:
        msg = "✗ not ready for style frames:\n  - " + "\n  - ".join(problems)
        if rejected:
            msg += "\n  entries not counted:\n    · " + "\n    · ".join(rejected)
        sys.exit(msg)
    print(f"✓ {len(sheets)} contact sheets, {len(complete)} technique entries: " + ", ".join(complete[:8]))
