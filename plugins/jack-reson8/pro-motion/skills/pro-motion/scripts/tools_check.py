#!/usr/bin/env python3
"""开工前选工具的检查：docs/tools.md 要有工具表，每个需要至少 3 个候选，写明选了哪个、费用和限制。
usage: tools_check.py <project-dir>
表头：| 需要 | 候选 | 选用 | 为什么 | 费用和限制 |   候选用 / 、 , 分隔。写法见 references/tool-scout.md。
Why: 2026-11 多次因工具选错返工：本机已有 ASR 却说“没法自测人声”，Cycles 全开倒角和次表面一帧 13 秒，1080p 视频一条约 900 积分。"""
import os, re, sys


def check(proj):
    p = next((x for x in (os.path.join(proj, "docs", "tools.md"), os.path.join(proj, "tools.md")) if os.path.exists(x)), None)
    if not p:
        return ["缺 docs/tools.md：开工前先列每个需要的候选工具（读 " + os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "references", "tool-scout.md") + "）"]
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in open(p, encoding="utf8") if l.strip().startswith("|")]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
    if len(rows) < 2 or len(rows[0]) < 5:
        return [f"{p} 没有 5 列工具表（需要 | 候选 | 选用 | 为什么 | 费用和限制）"]
    bad = []
    for r in rows[1:]:
        r += [""] * (5 - len(r))
        sep = r"\s+/\s+|[、,，;；]" if "://" in r[1] else r"[/、,，;；]"
        cands = {c.strip().casefold() for c in re.split(sep, r[1]) if c.strip()}
        if len(cands) < 3:
            bad.append(f"“{r[0]}”只有 {len(cands)} 个候选，至少 3 个（先查本机和已连接的工具，再查 GitHub 开源，再查付费）")
        if not r[2] or not r[3]:
            bad.append(f"“{r[0]}”没写选用哪个或为什么")
        if not r[4]:
            bad.append(f"“{r[0]}”没写费用和限制（积分、单帧耗时、显存、许可）")
    return bad


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    bad = check(os.path.abspath(sys.argv[1]))
    if bad:
        print("✗ tools_check:")
        for b in bad:
            print(" -", b)
        sys.exit(1)
    print("✓ tools_check")
