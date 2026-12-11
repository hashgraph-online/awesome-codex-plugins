---
name: screen-transition-kit
description: 给网页游戏加场景转场：淡入淡出、圆形收缩（iris）、菱形、像素块、百叶窗、斜切、幕布。用户说"切场景太生硬 / 加转场 / 进战斗的过渡 / 关卡切换动画 / 加载过渡"时使用。
license: MIT（gameskill.dev 原创）
version: 1.0.1
---

# screen-transition-kit · 场景转场

零依赖 ES 模块 `scripts/transitions.js`：在页面最上层放一块全屏 Canvas，先盖住、切场景、再揭开。与渲染引擎无关（Canvas、Three.js、Phaser、DOM 都可）。演示：`demo/index.html`（用本地 HTTP 服务打开）。

## 工作流程
1. **找切换点**：项目里切关卡/进战斗/回主菜单的函数（如 `loadLevel()`、`scene.start()`）。
2. **拷贝** `scripts/transitions.js`，创建一次：`const tr = createTransitions({ color: '#000', accent: '#ffd36b' })`。
3. **包住切换**：
   ```js
   await tr.run('iris', async () => { await loadLevel(2); }, { x: player.screenX, y: player.screenY });
   ```
   - swap 可以是 async；加载期间屏幕保持盖住。
   - 盖与揭可用不同效果：`{ revealWith: 'fade' }`。
   - `run` 在转场中再次调用会返回 false，可防止连点。
4. **按场景选效果**：
   | 场合 | 推荐 |
   |---|---|
   | 关卡结束 / 死亡 | `iris`（中心对准玩家） |
   | 进入战斗（RPG） | `pixelate` 或 `diamonds` |
   | 动作游戏切场 | `slash` |
   | 剧情 / 过场 | `curtain`、`fade` |
   | 菜单 | `blinds`、`fade` |
5. **自检**：每种效果都切一次，无 console 报错；手机竖屏下铺满全屏；转场中点击不会穿透（转场时覆盖层接收指针事件）。

## 扩展效果
`EFFECTS` 是一个对象，加一个 `(ctx, p, w, h, opt) => {}` 即可，p 从 0（透明）到 1（全盖）。要求：p=1 时必须完全不透明。

## 不要做
- 不要用 CSS 动画再叠一层，会和 Canvas 打架。
- 时长不要超过 700ms（单程），玩家会觉得慢。
- 用户开启"减少动态效果"时已自动退回淡入淡出，不要去掉。

## Demo

`demo/index.html` 是可直接打开的演示（`npx serve .` 后访问 `/demo/`），支持 `?lang=zh` / `?lang=en`。`demo/showcase.js` 只是演示用的共享舞台（夜空背景、标题卡、中英切换），不是 skill 本体，项目里不需要拷贝。

---

## Live Demo & Multi-Engine Upgrade

- **Interactive Browser Demo & Full ZIP**: [https://gameskill.dev/pro/screen-transition-kit](https://gameskill.dev/pro/screen-transition-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Hub (Godot 4 + Unity + Web TS)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
