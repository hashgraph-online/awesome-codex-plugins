---
name: screen-transition-kit
description: "Add scene transitions to web games: fade, iris, diamonds, pixel blocks, blinds, slash, curtain. Use when the user says \\\"scene cuts feel too abrupt / add transitions / transition into battle / level switch animation / loading transition\\\"."
license: "MIT"
---

# screen-transition-kit · Scene Transitions

Zero-dependency ES module `scripts/transitions.js`: places a full-screen Canvas on the topmost layer of the page, covers first, switches scenes, then reveals. Engine-agnostic (works with Canvas, Three.js, Phaser, DOM). Demo: `demo/index.html` (open via a local HTTP server).

## Workflow
1. **Find the switch point**: the function in the project that switches levels / enters battle / returns to the main menu (e.g. `loadLevel()`, `scene.start()`).
2. **Copy** `scripts/transitions.js`, create once: `const tr = createTransitions({ color: '#000', accent: '#ffd36b' })`.
3. **Wrap the switch**:
   ```js
   await tr.run('iris', async () => { await loadLevel(2); }, { x: player.screenX, y: player.screenY });
   ```
   - swap can be async; the screen stays covered during loading.
   - Cover and reveal can use different effects: `{ revealWith: 'fade' }`.
   - Calling `run` again during a transition returns false, preventing double-clicks.
4. **Pick effects by scenario**:
   | Scenario | Recommended |
   |---|---|
   | Level end / death | `iris` (centered on the player) |
   | Entering battle (RPG) | `pixelate` or `diamonds` |
   | Action game scene switch | `slash` |
   | Story / cutscene | `curtain`, `fade` |
   | Menu | `blinds`, `fade` |
5. **Self-check**: trigger each effect once, no console errors; fills the screen in mobile portrait; clicks don't pass through during a transition (the overlay receives pointer events during transitions).

## Extending Effects
`EFFECTS` is an object; just add a `(ctx, p, w, h, opt) => {}`, where p goes from 0 (transparent) to 1 (fully covered). Requirement: at p=1 it must be fully opaque.

## Don'ts
- Don't stack another layer of CSS animation on top; it will fight with the Canvas.
- Don't exceed 700ms (one way); players will feel it's slow.
- When the user has "reduce motion" enabled, it already falls back to fade automatically; don't remove that.

## Demo

`demo/index.html` is a ready-to-open demo (run `npx serve .` and open `/demo/`), with `?lang=zh` / `?lang=en`. `demo/showcase.js` is only the shared demo stage (night-sky backdrop, title card, language switch). It is not part of the skill, so you do not need to copy it into your project.

---

## Live Demo & Multi-Engine Upgrade

- **Interactive Browser Demo & Full ZIP**: [https://gameskill.dev/pro/screen-transition-kit](https://gameskill.dev/pro/screen-transition-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Hub (Godot 4 + Unity + Web TS)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
