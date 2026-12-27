---
name: pro-motion-p5
description: "Pro Motion · p5: make 7–15 s generative / p5.js / shader art shorts for Xiaohongshu, Douyin or IG, picture first: write the creators' scene notes, find an everyday symbol that transforms itself by its own material into what it secretly means, render 2–3 silent direction frames in parallel, let the user pick, then fit real recordings and the creator's BGM to the picture and check the mix before delivery. Use when the user asks for a digital art short, p5.js piece, generative animation, mood short, 情绪短片, or an art post that should not look cheap. Triggers: p5js, p5.js, 艺术短片, 数字艺术, 生成艺术, 情绪短片, 小红书短片, shader 短片, aha这也是艺术, 太土."
---

# Pro Motion · p5 — art shorts, picture first

When resuming work from another model or session, use the [handoff example](../pro-motion/references/handoff.md) to preserve approved decisions and verify available evidence.

For a new direction or a cross-media handoff, read the relevant row of [one brief across five media](core/references/studio-method.md). For a focused repair keep approved choices. Use `python3 core/scripts/doctor.py` to diagnose a partial install.

Part of the Pro Motion collection. Ads and launch films are `pro-motion-mg` (audio first); here the order is the opposite: the picture is approved first, the music is fitted afterwards. Jack 2026-10-27:「画面好看第一位 后面再根据音乐调整」.

Shared files are in `core/`. When `references/digital-art-short.md` names `art-brief.md`, `creative-process.md`, `lessons.md`, `music_fit.py`, `music_events.py` or `ship_check.py`, they are at `core/assets/template/`, `core/references/` and `core/scripts/`.

## Worked loop
Open [Tidal eye](assets/tide.html) offline. The eclipse, field displacement and highlight share a periodic angle. Paper grain is generated once from a fixed seed. Reinterpret the physical law with a different material before borrowing the composition. For HTML canvas exports, expose #c, READY, DUR and render(t). After preparing the shared tools, run `node tools/seek-check.cjs tide.html --loop --fps 30` on a copy. The check compares five out-of-order samples, exact loop endpoints and pixel change across the seam. Also inspect direction and perceived rhythm. A silent study demonstrates motion only.

## Steps

先为材料定一条变化规律。按对象 ID 派生种子，用乱序取帧检验确定性。循环作品还要看接缝两边的速度方向。 多镜头项目参见[连续性检查](core/references/continuity.md)，已标注状态时可运行 `python3 core/scripts/continuity.py shots.json`。

0. **Tools first:** write `docs/tools.md` from `core/references/tool-scout.md` (p5 or raw WebGL, capture, real SFX sources, music fit, encoder), ≥3 candidates per need; `python3 <this skill's base directory>/core/scripts/tools_check.py <project>` must print ✓.
1. Read `references/digital-art-short.md` and follow its **§0 order**. Write `docs/scene.md` (共性 / 个性 of the named creators) before any idea.
2. The idea must pass its gate: an everyday symbol transforms itself by its own material into what it secretly means. Natural matter is a shader; one set; reads without a person on screen.
3. 2–3 silent direction frames in parallel (brief `core/assets/template/art-brief.md`; at most 2 Opus subagents per session, so the third direction is made in the main session), side by side; the user picks; fix only what was named weak.
4. Render deterministically (pure `render(t)`, `rand(seed)`, no state between frames), as in step 6 of `<this skill's base directory>/../pro-motion-mg/SKILL.md`.
5. Music after the look is approved (`core/scripts/music_fit.py`), real recordings per event, a cleared recording matched to the picture events.
6. `python3 <this skill's base directory>/core/scripts/ship_check.py <film> --cuts … --music … --sfx … --hits` must print ✓ before every delivery; it includes the Premium floor.
7. Iterate by timestamp; taste feedback (「土」「廉价」) goes back to step 3, not to patching. Log it in `core/references/lessons.md`.


## Production review
The packaged Claude hook runs only when enabled by the host. Use the route checks directly on other hosts. For a production review, attach evidence and put the final verdict on its own line. Missing evidence stays pending. Code-only maintenance and research use the checks for their actual scope.
- **Independent Critic Subagent**: Before showing direction frames or final shorts, dispatch a fresh Critic subagent (no builder history — only ref frames + our render + `core/references/aesthetic-checklist.md`) and write ≥3 gaps + `VERDICT: PASS/FAIL` to `docs/critic-review.md`.
