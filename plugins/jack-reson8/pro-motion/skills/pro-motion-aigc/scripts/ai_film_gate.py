#!/usr/bin/env python3
"""Stage gate for the AI generated film route (references/ai-film.md).
usage: ai_film_gate.py <project-dir> --stage board|video|ship
board: story.md (one-line + therefore/but beats) and a complete shotlist.md with a filled `link in` column.
video: + bible.md, boards, APPROVED-board.md with the user's words, animatic, budget.md, prompts.md.
ship:  + the film exists, retro note written.
Why: 2026-11-07 LEGO《关机》13 lovely clips, "很多零散的片段集合在一起". Clips were generated before any story, shot list or board."""
import argparse, glob, os, re, sys, subprocess
from pathlib import Path
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', 'core', 'scripts'))
from tools_check import check as tools_check

COLS = ["shot", "time", "music", "size", "angle", "lens", "move", "action", "screen", "expression", "hero", "others", "world", "link"]
LINK = r"所以|但是|于是|结果|therefore|but\b"


def read(p):
    return open(p, encoding="utf8").read() if os.path.exists(p) else ""


def table(text):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in text.splitlines() if l.strip().startswith("|")]
    return [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]


def board(d):
    bad = tools_check(d)
    story = read(f"{d}/docs/ai-film/story.md")
    if not story:
        bad.append("缺 docs/ai-film/story.md：先写一句话和节拍表")
    else:
        n = len(re.findall(LINK, story, re.I))
        if n < 4:
            bad.append(f"story.md 只有 {n} 处“所以/但是”：节拍要有因果，否则就是散片")
    rows = table(read(f"{d}/docs/ai-film/shotlist.md"))
    if len(rows) < 2:
        return bad + ["缺 docs/ai-film/shotlist.md 的镜头表"]
    head = [c.lower() for c in rows[0]]
    idx = {}
    for c in COLS:
        hit = [i for i, h in enumerate(head) if c in h]
        if not hit:
            bad.append(f"镜头表缺列：{c}")
        else:
            idx[c] = hit[0]
    if bad:
        return bad
    body = rows[1:]
    seen = set()
    for i, r in enumerate(body):
        r += [""] * (len(head) - len(r))
        key = r[idx["shot"]]
        if key in seen:
            bad.append(f"重复镜号：{key}")
        seen.add(key)
        for c, k in idx.items():
            if c == "link" and i == 0:
                continue
            if not r[k] or r[k] in {"-", "—", "无"} and c in {"link", "move", "action"}:
                bad.append(f"第 {i + 1} 镜的 {c} 没写")
            if c in {"hero", "others", "world"} and re.search(r"静止|不动|still|static", r[k], re.I):
                bad.append(f"第 {i + 1} 镜的 {c} 写了静止：主角、配角、环境都要有动作")
    sizes = [r[idx["size"]] for r in body]
    for i in range(len(sizes) - 2):
        if sizes[i] and sizes[i] == sizes[i + 1] == sizes[i + 2]:
            bad.append(f"第 {i + 1}–{i + 3} 镜同一景别（{sizes[i]}）：景别要有设计")
    for i, r in enumerate(body):
        if re.search(r"\+|然后|再.*[推拉摇移]", r[idx["move"]]):
            print(f"△ 第 {i + 1} 镜可能有多种运镜：{r[idx['move']]}")
    return bad


def valid_movie(path):
    if not Path(path).is_file():
        return False
    try:
        proc = subprocess.run([os.environ.get("FFPROBE", "ffprobe"), "-v", "error",
                               "-select_streams", "v:0", "-show_entries", "stream=duration",
                               "-of", "default=nw=1:nk=1", str(path)], capture_output=True,
                              text=True, timeout=8)
        return proc.returncode == 0 and float(proc.stdout.strip()) > 0
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False


def valid_board(folder):
    from PIL import Image
    for path in Path(folder).glob("*"):
        if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            continue
        try:
            with Image.open(path) as image:
                image.verify()
            return True
        except (OSError, ValueError, SyntaxError):
            continue
    return False


def video(d):
    bad = board(d)
    if not read(f"{d}/docs/ai-film/bible.md").strip():
        bad.append("缺 docs/ai-film/bible.md：人物卡、场景卡、固定描述")
    if not valid_board(f"{d}/docs/ai-film/boards"):
        bad.append("缺 docs/ai-film/boards/：分镜图")
    ok = read(f"{d}/docs/ai-film/APPROVED-board.md")
    try:
        date.fromisoformat(re.search(r"20\d\d-\d\d-\d\d", ok)[0])
    except (TypeError, ValueError):
        bad.append("APPROVED-board.md needs a valid YYYY-MM-DD date")
    quote = re.search(r"(?im)^(?:用户原话|user quote)[ \t]*[:：][ \t]*(.+)$", ok)
    if not quote or quote[1].strip(' “”。…"') in {"", "TODO", "待确认", "待定"}:
        bad.append("APPROVED-board.md needs a separate 用户原话：… or User quote: … line. Check the actual decision in context.")
    if not valid_movie(f"{d}/out/animatic.mp4"):
        bad.append("out/animatic.mp4 needs a positive video duration (ffprobe)")
    for f in ("budget.md", "prompts.md"):
        if not read(f"{d}/docs/ai-film/{f}").strip():
            bad.append(f"缺 docs/ai-film/{f}")
    # 档位：默认 480p 视频、GPT Image 2 low 1K；更高档必须在同一行写用户原话（2026-11-07 误开 1080p 约 900 积分）
    plan = read(f"{d}/docs/ai-film/budget.md") + "\n" + read(f"{d}/docs/ai-film/prompts.md")
    if plan.strip():
        if "480p" not in read(f"{d}/docs/ai-film/budget.md").lower() and not re.search(r"(?im)(720p|1080p|[24]k).*用户原话[:：]\s*\S", read(f"{d}/docs/ai-film/budget.md")):
            bad.append("budget.md 没写视频档位 480p：默认就是 480p，写进预算表")
        for line in plan.splitlines():
            if re.search(r"1080p|720p|\b[24]K\b|quality\s*[=:]\s*(high|medium)|(?:档位|画质)\s*[:：=]?\s*high\b", line, re.I) and not re.search(r"用户原话[:：]\s*[^\s….|]", line):
                bad.append(f"档位高于默认却没有用户原话：{line.strip()[:80]}（写“用户原话：…”或改回 480p / low 1K）")
    return bad


def ship(d):
    bad = video(d)
    candidates = (p for p in Path(d, "out").glob("*.mp4") if
                  not re.search(r"(?:^|[-_. ])(?:animatic|preview|draft|test|proxy)(?:[-_. ]|$)", p.stem, re.I))
    import filecmp
    animatic = Path(d, "out/animatic.mp4")
    if not any(valid_movie(p) and (not animatic.exists() or not filecmp.cmp(p, animatic, shallow=False))
               for p in candidates):
        bad.append("out/ needs a final MP4 with a video stream, separate from animatic and previews")
    if not read(f"{d}/docs/ai-film/retro.md").strip():
        bad.append("缺 docs/ai-film/retro.md：哪里连不上、哪里浪费了钱或时间、下次怎么改")
    return bad


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("dir")
    a.add_argument("--stage", choices=["board", "video", "ship"], required=True)
    o = a.parse_args()
    bad = {"board": board, "video": video, "ship": ship}[o.stage](o.dir)
    if bad:
        print(f"✗ ai_film_gate {o.stage}:")
        for b in bad:
            print(" -", b)
        sys.exit(1)
    print(f"✓ ai_film_gate {o.stage}")
