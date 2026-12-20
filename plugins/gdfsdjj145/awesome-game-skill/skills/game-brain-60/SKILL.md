---
name: game-brain-60
description: "AAA Game Design & Engineering Brain (60 Invisible Game Design Tricks). Progressive-disclosure skill that routes AI coding agents by game genre to exact studio numeric constants, state-machine implementations, anti-AI-slop guardrails, and an executable repo audit CLI (Build Mode + Audit Mode) across Web/TS, Godot 4, and Unity."
license: Commercial / GameSkill Pro (Free 10-Trick Starter + Audit CLI included)
metadata:
  author: GameSkill (gameskill.dev)
  version: "1.0.0"
  tricks_count: 60
  modules: 5
  engines: "Web/TS, Godot 4, Unity C#, Unreal/C++"
  homepage: "https://gameskill.dev/game-brain"
---

# GameBrain 60 — AAA Invisible Game Design & Engineering Skill

> **Core Premise:** Players almost never notice *why* a AAA game feels effortless, responsive, fair, and addictive — because 60 invisible micro-systems quietly forgive human latency, telegraph danger before active frames, balance randomness behind the scenes, and guide attention without text walls. AI coding agents omit ~85% of these systems by default unless explicitly routed and audited.

This skill uses **3-layer Progressive Disclosure** so you NEVER bloat context or apply shooter tricks to a farming sim:
1. Identify the user's **Game Genre** and **Current Task** using the Routing Matrix below.
2. Read **ONLY** the matching reference module(s) in `references/` before writing gameplay code.
3. Enforce every loaded trick's **Hard Constants**, **Production Implementation**, **NEVER DO Guardrails**, and **Verification Gate**.

---

## 1. Two Operating Modes

### Mode A — Build Mode (Default When Writing or Refactoring Gameplay)
Before writing any gameplay code:
1. Classify the target game into 1–2 primary genres from Section 2.
2. Load the matching `references/0X-*.md` file(s).
3. State a brief **Active Tricks Plan** (the exact 6–12 numbered tricks `#XX` you are injecting and their tuned constants).
4. Implement them cleanly in the first pass — never ship raw placeholder logic like `if (grounded) jump()` or `hp -= dmg`.
5. Run the **Playtest Verification Gate** for each injected trick.

### Mode B — Audit Mode (When User Asks to Review, Polish, or Score an Existing Game)
Trigger phrases: *"audit my game"*, *"why does my game feel stiff/janky"*, *"polish my prototype"*, *"run gamebrain audit"*.
1. Run the bundled zero-dependency repo scanner first:
   ```bash
   node .claude/skills/game-brain-60/scripts/audit-game.mjs --path . --genre auto
   ```
   *(If `.agents/skills/game-brain-60/scripts/audit-game.mjs` is used, run that path instead.)*
2. Inspect the generated **0–100 Game Craft Score** and **Missing Tricks Report**.
3. Open ONLY the `references/0X-*.md` sections corresponding to the highest-impact missing tricks for that genre.
4. Present the prioritized **Top 5 Highest-Impact Fixes** with exact file paths, then patch them cleanly once approved (or immediately if the user asked to fix them).

---

## 2. Genre → Reference Module Routing Matrix

| Game Genre | Primary Modules to Load | Mandatory Core Trick Stack |
|---|---|---|
| **2D / 3D Platformer & Metroidvania** | `01-feel-movement-camera.md`, `03-level-world-guidance.md` | `#07` Air Strafing, `#08` Momentum, `#09` Coyote Time, `#10` Input Buffer, `#32` Squash/Stretch, `#33` Variable Jump, `#34` Apex Hang, `#35` Corner Correction, `#36` Camera Lookahead, `#37` Camera Damping, `#52` Gating, `#53` Verticality |
| **Action RPG / Soulslike / Boss Duel** | `02-combat-shooter-duel.md`, `01-feel-movement-camera.md`, `04-audio-ui-physics.md` | `#26` Oneshot Protection, `#29` Hitstop, `#30` Screen Shake, `#31` Juice, `#41` Telegraphing, `#42` I-Frames, `#43` Animation Cancel, `#44` Hitbox, `#45` Hurtbox, `#46` Hitstun, `#47` Super Armor, `#48` Counterplay, `#18` Diegetic UI, `#19` Audio Ducking |
| **FPS / TPS / Twin-Stick Shooter** | `02-combat-shooter-duel.md`, `04-audio-ui-physics.md`, `01-feel-movement-camera.md` | `#01` Favor the Shooter, `#02` Bullet Magnetism, `#03` Hit Confirmation, `#04` Sound Occlusion, `#05` Audio Priority, `#06` Silhouette Readability, `#16` Active Ragdolls, `#19` Audio Ducking, `#30` Screen Shake, `#41` Telegraphing, `#44–45` Hitbox/Hurtbox |
| **Roguelike / Deckbuilder / Loot RPG** | `05-economy-loop-director.md`, `02-combat-shooter-duel.md`, `01-feel-movement-camera.md` | `#20` Loot Gradient, `#21` Variable Ratio, `#22` Pity Timer, `#23` Economy Sink, `#26` Oneshot Protection, `#27` AI Director, `#29–31` Hitstop/Shake/Juice, `#54` Risk vs Reward, `#55–60` Core/Meta Loop, Flow, Horizontal Progression, Build Diversity, Faucet |
| **Racing / Vehicle / Arcade Physics** | `04-audio-ui-physics.md`, `05-economy-loop-director.md`, `01-feel-movement-camera.md` | `#08` Momentum, `#14` Weight Transfer, `#15` Drift Forgiveness, `#18` Diegetic UI, `#19` Audio Ducking, `#25` Rubber Banding, `#30` Screen Shake, `#36–37` Camera Lookahead/Damping |
| **Open World / Exploration / Survival** | `03-level-world-guidance.md`, `04-audio-ui-physics.md`, `05-economy-loop-director.md` | `#06` Silhouette, `#11` 40 Second Rule, `#12` Visual Weenies, `#13` Sightlines, `#17` Systemic Interactions, `#24` Encumbrance, `#27` AI Director, `#28` Invisible Tutorial, `#49` Breadcrumbing, `#50` Environmental Storytelling, `#51` Emergent Gameplay, `#52–54` Gating/Verticality/Risk-Reward |

---

## 3. Complete 60-Trick Index (5 Reference Modules)

### Module 01 — `references/01-feel-movement-camera.md` (16 Tricks)
- `07` Air Strafing · `08` Momentum Preservation · `09` Coyote Time · `10` Input Buffering
- `29` Hitstop · `30` Screen Shake · `31` Juice · `32` Squash and Stretch
- `33` Variable Jump Height · `34` Apex Hang · `35` Corner Correction · `36` Camera Lookahead
- `37` Camera Damping · `38` Motion Matching · `39` Inverse Kinematics · `40` Root Motion

### Module 02 — `references/02-combat-shooter-duel.md` (13 Tricks)
- `01` Favor the Shooter · `02` Bullet Magnetism · `03` Hit Confirmation · `16` Active Ragdolls · `26` Oneshot Protection
- `41` Telegraphing · `42` Invincibility Frames · `43` Animation Cancelling · `44` Hitbox · `45` Hurtbox
- `46` Hitstun · `47` Super Armor · `48` Counterplay

### Module 03 — `references/03-level-world-guidance.md` (11 Tricks)
- `06` Silhouette Readability · `11` 40 Second Rule · `12` Visual Weenies · `13` Sightlines · `17` Systemic Interactions
- `49` Breadcrumbing · `50` Environmental Storytelling · `51` Emergent Gameplay · `52` Gating · `53` Verticality · `54` Risk vs Reward

### Module 04 — `references/04-audio-ui-physics.md` (7 Tricks)
- `04` Sound Occlusion · `05` Audio Prioritization · `14` Weight Transfer · `15` Drift Forgiveness
- `18` Diegetic UI · `19` Audio Ducking · `28` Invisible Tutorial

### Module 05 — `references/05-economy-loop-director.md` (13 Tricks)
- `20` Loot Gradient · `21` Variable Ratio Rewards · `22` Pity Timer · `23` Economy Sink · `24` Encumbrance
- `25` Rubber Banding · `27` AI Director · `55` Core Loop · `56` Meta Loop · `57` Flow Channel
- `58` Horizontal Progression · `59` Build Diversity · `60` Economy Faucet

---

## 4. Universal Cross-Genre Iron Laws (Always Enforce)

1. **Frame-Rate Independence (`dt` Clamping):** Every timer, velocity, damping spring, and shake decay MUST use clamped delta time (`dt = Math.min(rawDt, 0.05)`) or fixed physics ticks (`60Hz` / `120Hz`). Never write `x += 5` or `vel *= 0.9` per frame without `dt` exponential conversion (`Math.exp(-lambda * dt)`).
2. **Separation of Concerns Between Visuals & Physics:** Squash-and-stretch (`#32`), screen shake (`#30`), hit flash, and hitstop (`#29`) must NEVER corrupt gameplay hitboxes (`#44`), hurtboxes (`#45`), or physics collision bounds.
3. **Forgive the Player, Strictly Judge the Enemy:** Player hurtboxes are 10–20% *smaller* than sprites; player attack hitboxes and jump forgiveness (`#09`, `#10`, `#35`) are 10–20% *more generous* than visual geometry.
4. **Never Ship Unverified Feel:** Before marking any gameplay feature complete, verify numeric constants and edge cases against the loaded module's **Verification Gate**.
