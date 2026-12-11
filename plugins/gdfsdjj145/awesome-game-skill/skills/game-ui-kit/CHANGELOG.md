# Changelog

## 1.1.1 — 2026-10-29

- 修复：`createFxLayer` 第一帧的 dt 可能为负（rAF 时间戳早于 `add()` 里的 `performance.now()`），魔法阵半径变成负数后 `createRadialGradient` 抛错，循环停掉，魔法阵卡在 opening 不显示。现在 dt 不小于 0。
- 性能：魔法阵的符文和大片光晕不再做 shadowBlur（光晕留在线条上），手机 DPR 2 软件渲染下帧率约 3 倍（10 → 30 fps）。
- demo 重做：共享舞台（夜空、远山、地面）、标题卡、中英切换（`?lang=en`）。
- 新增英文文档 `SKILL.en.md`。
- demo 所有按钮、通知、对话都有中英两套文案。

## 1.1.0 (2026-10-26)
- 新增 `scripts/game-fx.js`：`createFxLayer`、`magicCircle`、`firework`、`fireworkShow`（gameskill.dev 原创代码，MIT）。
- demo 加「魔法阵」「烟花」按钮。
## 1.0.0
- 血条、技能冷却、对话框、通知、连击、按钮、三套主题。
