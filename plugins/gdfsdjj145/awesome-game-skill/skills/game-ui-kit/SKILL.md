---
name: game-ui-kit
description: "Add common game UI to web games: health/mana bars with delayed damage trail, skill cooldown buttons (conic-gradient mask + hotkey), typewriter dialog box, achievement/notification toasts, combo counter, game buttons, magic circles (expand/rotate/collapse) and firework celebrations (peony/ring/willow/heart), with default/pixel/fantasy themes. Use when the user says \\\"make a magic circle / fireworks on level clear / make a health bar / skill cooldown / dialog box / achievement popup / the game UI is too plain\\\"."
license: "MIT"
---

# game-ui-kit · Game UI Components

Zero dependencies: `scripts/game-ui.css` + `scripts/game-ui.js` (ES modules). DOM overlays on top of the game canvas, works with any rendering method. Demo: `demo/index.html` (open via local HTTP server).

## Components
| Component | API | Description |
|---|---|---|
| Health/mana bar | `createBar(parent, {max, value, color})` → `.damage(n)` `.heal(n)` `.set(v)` | Foreground snaps on damage, yellow damage-trail layer catches up with a delay; pulses at low health; shakes slightly when hit |
| Skill button | `createSkillButton(parent, {icon, cooldown, key, onUse})` | conic-gradient sweep cooldown + countdown number + ready glow; return false from onUse to cancel |
| Dialog box | `createDialog()` → `await dlg.say([{who, text}])` | Typewriter effect, pauses at punctuation, click/space completes text first, then advances |
| Toast | `toast(html, {life})` | Slides in from top-right, max 4 at a time |
| Combo | `createCombo(parent)` → `.add()` | Shows at 2+ hits, resets to zero on timeout |
| Button | `<button class="gui-btn">` | Pure CSS |
| FX layer | `createFxLayer({zIndex})` (`scripts/game-fx.js`) | Fullscreen transparent Canvas, auto DPR, stops rAF when idle |
| Magic circle | `magicCircle(layer, {x, y, radius, color, sides, duration})` → `.dismiss()` | Perspective tilt, three layers rotating in opposite directions, runes light up one by one, rising light particles; duration=0 for persistent |
| Fireworks | `await firework(layer, {x, y, shape, colors, onBurst})`; `fireworkShow(layer, {n})` | shape: peony/ring/willow/heart; auto-reduces particles on low-end devices; onBurst can hook sound/screen shake |

## Workflow
1. Read the project: check whether the UI is drawn in Canvas or DOM. This kit is a DOM approach; if the project's UI is entirely inside Canvas, confirm with the user first whether to switch to DOM overlays.
2. Copy the two files, `<link>` the CSS, add `class="gui"` to the UI root container (or body), and add `gui-theme-pixel` / `gui-theme-fantasy` for themes.
3. Wire game state into the components: call `hpBar.damage()` in the damage function, put skill logic in `onUse`.
4. To restyle, only change CSS variables (`--gui-accent`, `--gui-hp`, `--gui-radius`, `--gui-font`…), don't change component structure.
5. Self-check: on mobile portrait 390×844, don't cover the main control area; skill buttons ≥ 56px for touch; no console errors.

## Don't
- Don't rebuild the DOM every frame; components only update when values change.
- Don't introduce a UI framework (React/Vue) to wrap these components unless the project already uses one.

## Demo

`demo/index.html` is a ready-to-open demo (run `npx serve .` and open `/demo/`), with `?lang=zh` / `?lang=en`. `demo/showcase.js` is only the shared demo stage (night-sky backdrop, title card, language switch). It is not part of the skill, so you do not need to copy it into your project.

---

## Live Demo & Multi-Engine Upgrade

- **Interactive Browser Demo & Full ZIP**: [https://gameskill.dev/pro/game-ui-kit](https://gameskill.dev/pro/game-ui-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Hub (Godot 4 + Unity + Web TS)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
