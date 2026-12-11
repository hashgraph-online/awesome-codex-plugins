---
name: pro-motion-p5
description: "Pro Motion · p5: make 7–15 s generative / p5.js / shader art shorts for Xiaohongshu, Douyin or IG, picture first: write the creators' scene notes, find an everyday symbol that transforms itself by its own material into what it secretly means, render 2–3 silent direction frames in parallel, let the user pick, then fit real recordings and the creator's BGM to the picture and check the mix before delivery. Use when the user asks for a digital art short, p5.js piece, generative animation, mood short, 情绪短片, or an art post that should not look cheap. Triggers: p5js, p5.js, 艺术短片, 数字艺术, 生成艺术, 情绪短片, 小红书短片, shader 短片, aha这也是艺术, 太土."
---

# Pro Motion · p5 — art shorts, picture first

Part of the Pro Motion collection. Ads and launch films are `pro-motion-mg` (audio first); here the order is the opposite: the picture is approved first, the music is fitted afterwards. Jack 2026-10-27:「画面好看第一位 后面再根据音乐调整」.

Shared files are in `core/`. When `references/digital-art-short.md` names `art-brief.md`, `creative-process.md`, `lessons.md`, `music_fit.py`, `music_events.py` or `ship_check.py`, they are at `core/assets/template/`, `core/references/` and `core/scripts/`.

## Steps
0. **Tools first:** write `docs/tools.md` from `core/references/tool-scout.md` (p5 or raw WebGL, capture, real SFX sources, music fit, encoder), ≥3 candidates per need; `python3 <this skill's base directory>/core/scripts/tools_check.py <project>` must print ✓.
1. Read `references/digital-art-short.md` and follow its **§0 order**. Write `docs/scene.md` (共性 / 个性 of the named creators) before any idea.
2. The idea must pass its gate: an everyday symbol transforms itself by its own material into what it secretly means. Natural matter is a shader; one set; reads without a person on screen.
3. 2–3 silent direction frames in parallel (brief `core/assets/template/art-brief.md`; at most 2 Opus subagents per session, so the third direction is made in the main session), side by side; the user picks; fix only what was named weak.
4. Render deterministically (pure `render(t)`, `rand(seed)`, no state between frames), as in step 6 of `<this skill's base directory>/../pro-motion-mg/SKILL.md`.
5. Music after the look is approved (`core/scripts/music_fit.py`), real recordings per event, the creator's BGM at 1:1.
6. `python3 <this skill's base directory>/core/scripts/ship_check.py <film> --cuts … --music … --sfx … --hits` must print ✓ before every delivery; it includes the Premium floor.
7. Iterate by timestamp; taste feedback (「土」「廉价」) goes back to step 3, not to patching. Log it in `core/references/lessons.md`.


## Hard Enforcement (PreToolUse Hook + Independent Critic)
- **Physical Gate (`~/.claude/hooks/craft_gate_hook.py`)**: Enforced on `PreToolUse`; blocks shipping/commits when `film_gate.py` or `docs/critic-review.md` (`VERDICT: PASS`) is missing (exit 2).
- **Independent Critic Subagent**: Before showing direction frames or final shorts, dispatch a fresh Critic subagent (no builder history — only ref frames + our render + `core/references/aesthetic-checklist.md`) and write ≥3 gaps + `VERDICT: PASS/FAIL` to `docs/critic-review.md`.
