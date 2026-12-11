# Direction-frame brief for an art-short agent (copied from the calendar brief that got 「特别好」, 2026-10-26)
Fill the <> parts and send it as the agent prompt, one agent per direction, 2–3 directions in parallel. Don't add reading, timing or music to it: everything extra is attention taken from the look.

---
你在 <project> 里为小红书数字艺术短片做一个「方向帧」（不是成片）。全程中文汇报。

先读（只读这三样）：
1. ~/.claude/skills/pro-motion/references/digital-art-short.md
2. ~/.claude/skills/pro-motion/references/lessons.md 最后几条
3. <the last accepted film's index.html>（工程范例：单 HTML、canvas#c 1080×1440、WebGL 材质着色器、纯函数 render(t)、window.renderAt(t)、hash 代替 Math.random）

题目：<符号> → <自然物>。一句话：<观众看完会说的那句话>。
我的构想（你可以改得更好）：
- 0–3 s 安静：<one real place, real cm-scale object, its exact materials: 薄纸、红黑大号数字、小字宜忌/农历>。<the cause: 一只看不见的手撕下一页>。
- 3–6 s：<the same object changes its own parameters: 纸的纤维长成叶脉、颜色从米白变成银杏黄>。变形要读得出因果：同一个东西在变，不是切换。
- 6–10 s：<many of them scatter / fly / fall toward the camera; near ones with motion blur>。结尾动态不静止。<the true detail it ends on>。
质感：<material words only: 背光半透明、有纤维、叶脉、边缘发亮>。<one motivated light>。别做成网红滤镜。

交付：
- <samples/x/index.html>，约 10 s，renderAt(t) 纯函数。
- 自检：控制台无报错，抽 1–2 帧缩到 600px 看一眼，修明显问题，最多两轮。
- 视频：`~/.claude/bin/heavy.sh p5-<x> node tools/record.js samples/<x> out/<x>-frame.mp4 --dur 10`（无音频）。
- 不碰别的 samples，不提交 git，不改 skill 文件。
回报（≤200 字）：路径、用了哪些具体技法、自己觉得最弱的一点。
---

Never write in this brief: 要大 / 要热闹 / 要美 / 震撼 / 丰富 (they buy fireworks and skylines), a list of spectacle examples, note-by-note timing, a times.json spec, or "直接按成片质量做".
