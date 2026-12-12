---
name: hit-juice
description: "Add hit feel to 2D web games (Canvas2D, DOM, Phaser, PixiJS, etc.): trauma-based screen shake, hit stop, white flash, hit flicker, squash and stretch, knockback, hit sparks, damage numbers, mobile vibration. Use when the user says \\\"hit feel is weak / add some juice / hit feedback / screen shake / damage numbers / combat feels flat\\\"."
license: "MIT"
---

# hit-juice · Hit Feel

Zero-dependency ES module `scripts/hit-juice.js`; a single `createJuice()` handles all hit feedback. Runnable demo: `demo/index.html` (requires a local HTTP server, e.g. `npx serve .`; opening it by double-clicking will be blocked by the browser for ES modules).

## Workflow
1. **Read the project first**: find the main loop (requestAnimationFrame / Phaser update), the camera or world container, and the "deal damage" function. If there is no unified damage function, extract one first.
2. **Copy** `scripts/hit-juice.js` into the project (e.g. `src/fx/`); don't rename it, so future upgrades are easier.
3. **Hook into the main loop**:
   ```js
   const juice = createJuice();
   function loop(raw) {
     const dt = juice.step(raw);        // dt = 0 during hit stop, so game logic freezes naturally
     update(dt); for (const e of enemies) juice.stepEntity(e, dt);
     juice.applyCamera(ctx, W, H);      // before drawing the world
     drawWorld(); juice.drawFx(ctx);
     ctx.restore(); juice.drawOverlay(ctx, W, H); // before UI
   }
   ```
   - DOM games: use `juice.applyElement(worldEl)` instead of applyCamera.
   - Phaser: use `juice.offset()` to set a `camera.setScroll` offset, or use Phaser's built-in shake and only take hitStop/number/burst.
4. **Hook into the damage function**: `juice.hit(x, y, kind, { entity, dirX, damage })`, with kind graded by damage: `light` (normal attack) / `heavy` (heavy hit) / `crit` (critical) / `kill` (kill).
5. **Entity drawing**: `juice.drawEntity(ctx, e, (ctx, flashing) => {...})`; draw in pure white when flashing is true.
6. **Self-check**: open locally and attack 10 times in a row: no console errors; buttons are tappable at phone size (390×844); no screen shake when `prefers-reduced-motion` is set.

## Tuning Guide
| Parameter | Default | Description |
|---|---|---|
| maxShake | 18 px | Can go up to 24 on large screens; for pixel art, round with `Math.round` |
| shakeDecay | 1.6/s | Higher means shorter shake |
| hitStop | 0/70/110/160 ms | Over 200ms feels laggy |
| maxParticles | 600 (300 on low-end devices) | Auto-detects touch screens / low core counts |

Principle: **light hits should be frequent, fast, and cheap**; only heavy hits and kills use hit stop and screen flash, otherwise it gets tiring.

## Don't
- Don't hitStop and flash on every hit (dizzying and annoying).
- Don't shake the camera directly with `Math.random()` (smooth noise is already used).
- Don't change the user's damage values or game rules; only add presentation.

A stronger 3D version (Bloom pulse, dissolve death, quality tiers, automatic FPS degradation) is in **game-vfx-pack** on gameskill.dev Pro.

## Demo

`demo/index.html` is a ready-to-open demo (run `npx serve .` and open `/demo/`), with `?lang=zh` / `?lang=en`. `demo/showcase.js` is only the shared demo stage (night-sky backdrop, title card, language switch). It is not part of the skill, so you do not need to copy it into your project.

---

## Live Demo & Multi-Engine Upgrade

- **Interactive Browser Demo & Full ZIP**: [https://gameskill.dev/pro/hit-juice](https://gameskill.dev/pro/hit-juice?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Hub (Godot 4 + Unity + Web TS)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
