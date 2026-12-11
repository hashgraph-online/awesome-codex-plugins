#!/usr/bin/env python3
"""Stage gate for the AI generated film route (references/ai-film.md).
usage: ai_film_gate.py <project-dir> --stage board|video|ship
board: story.md (one-line + therefore/but beats) and a complete shotlist.md with a filled `link in` column.
video: + bible.md, boards, APPROVED-board.md with the user's words, animatic, budget.md, prompts.md.
ship:  + the film exists, retro note written.
Why: 2026-11-07 LEGO《关机》13 lovely clips, "很多零散的片段集合在一起". Clips were generated before any story, shot list or board."""
import argparse, glob, os, re, sys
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
    for i, r in enumerate(body):
        r += [""] * (len(head) - len(r))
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


def video(d):
    bad = board(d)
    if not read(f"{d}/docs/ai-film/bible.md"):
        bad.append("缺 docs/ai-film/bible.md：人物卡、场景卡、固定描述")
    if not glob.glob(f"{d}/docs/ai-film/boards/*"):
        bad.append("缺 docs/ai-film/boards/：分镜图")
    ok = read(f"{d}/docs/ai-film/APPROVED-board.md")
    if not (re.search(r"20\d\d-\d\d-\d\d", ok) and len(ok) > 15):
        bad.append("缺 docs/ai-film/APPROVED-board.md（日期 + 用户原话）：把分镜本给用户看，他点头后才生成视频")
    if not os.path.exists(f"{d}/out/animatic.mp4"):
        bad.append("缺 out/animatic.mp4：分镜切到音乐上，先看读不读得懂")
    for f in ("budget.md", "prompts.md"):
        if not read(f"{d}/docs/ai-film/{f}"):
            bad.append(f"缺 docs/ai-film/{f}")
    # 档位：默认 480p 视频、GPT Image 2 low 1K；更高档必须在同一行写用户原话（2026-11-07 误开 1080p 约 900 积分）
    plan = read(f"{d}/docs/ai-film/budget.md") + "\n" + read(f"{d}/docs/ai-film/prompts.md")
    if plan.strip():
        if "480p" not in plan.lower():
            bad.append("budget.md 没写视频档位 480p：默认就是 480p，写进预算表")
        for line in plan.splitlines():
            if re.search(r"1080p|720p|\b[24]K\b|quality\s*[=:]\s*(high|medium)|\bhigh\b", line, re.I) and "用户原话" not in line:
                bad.append(f"档位高于默认却没有用户原话：{line.strip()[:80]}（写“用户原话：…”或改回 480p / low 1K）")
    return bad


def ship(d):
    bad = video(d)
    if not glob.glob(f"{d}/out/*.mp4"):
        bad.append("out/ 没有成片")
    if not read(f"{d}/docs/ai-film/retro.md"):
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
