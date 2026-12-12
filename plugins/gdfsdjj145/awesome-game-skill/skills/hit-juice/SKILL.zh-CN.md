---
name: hit-juice
description: 给 2D 网页游戏（Canvas2D、DOM、Phaser、PixiJS 等）加打击感：创伤值震屏、命中停顿、闪白、受击闪烁、挤压拉伸、击退、命中火花、伤害飘字、手机震动。用户说"打击感不够 / 加点 juice / 受击反馈 / 震屏 / 伤害数字 / 打起来没感觉"时使用。
license: MIT（gameskill.dev 原创）
version: 1.0.1
---

# hit-juice · 打击感

零依赖 ES 模块 `scripts/hit-juice.js`，一个 `createJuice()` 搞定所有受击反馈。可运行演示：`demo/index.html`（需本地 HTTP 服务，如 `npx serve .`，直接双击打开时 ES 模块会被浏览器拦截）。

## 工作流程
1. **先读项目**：找到主循环（requestAnimationFrame / Phaser update）、相机或世界容器、"造成伤害"的函数。没有统一的伤害函数时，先提一个出来。
2. **拷贝** `scripts/hit-juice.js` 到项目（如 `src/fx/`），不要改名，便于以后升级。
3. **接主循环**：
   ```js
   const juice = createJuice();
   function loop(raw) {
     const dt = juice.step(raw);        // 命中停顿期间 dt = 0，游戏逻辑自然冻结
     update(dt); for (const e of enemies) juice.stepEntity(e, dt);
     juice.applyCamera(ctx, W, H);      // 世界绘制前
     drawWorld(); juice.drawFx(ctx);
     ctx.restore(); juice.drawOverlay(ctx, W, H); // UI 之前
   }
   ```
   - DOM 游戏：`juice.applyElement(worldEl)` 代替 applyCamera。
   - Phaser：用 `juice.offset()` 设置 `camera.setScroll` 偏移，或直接用 Phaser 自带 shake，只取 hitStop/number/burst。
4. **接伤害函数**：`juice.hit(x, y, kind, { entity, dirX, damage })`，kind 按伤害分级：`light`（普攻）/ `heavy`（重击）/ `crit`（暴击）/ `kill`（击杀）。
5. **实体绘制**：`juice.drawEntity(ctx, e, (ctx, flashing) => {...})`，flashing 为 true 时用纯白绘制。
6. **自检**：本地打开，连续攻击 10 次：无 console 报错；手机尺寸（390×844）下按钮可点；`prefers-reduced-motion` 时不震屏。

## 调参指南
| 参数 | 默认 | 说明 |
|---|---|---|
| maxShake | 18 px | 大屏可调到 24；像素风建议取整 `Math.round` |
| shakeDecay | 1.6/s | 越大震得越短 |
| hitStop | 0/70/110/160 ms | 超过 200ms 会感觉卡顿 |
| maxParticles | 600（低端机 300） | 自动检测触屏/低核数 |

原则：**轻击要多、要快、要便宜**；只有重击和击杀才用命中停顿和闪屏，否则会累。

## 不要做
- 不要每次命中都 hitStop 和 flash（会晕、会烦）。
- 不要用 `Math.random()` 直接抖相机（已用平滑噪声）。
- 不要改动用户的伤害数值或游戏规则，只加表现层。

更强的 3D 版（Bloom 脉冲、溶解死亡、画质分档、FPS 自动降级）在 gameskill.dev Pro 的 **game-vfx-pack**。

## Demo

`demo/index.html` 是可直接打开的演示（`npx serve .` 后访问 `/demo/`），支持 `?lang=zh` / `?lang=en`。`demo/showcase.js` 只是演示用的共享舞台（夜空背景、标题卡、中英切换），不是 skill 本体，项目里不需要拷贝。

---

## Live Demo & Multi-Engine Upgrade

- **Interactive Browser Demo & Full ZIP**: [https://gameskill.dev/pro/hit-juice](https://gameskill.dev/pro/hit-juice?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Hub (Godot 4 + Unity + Web TS)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
