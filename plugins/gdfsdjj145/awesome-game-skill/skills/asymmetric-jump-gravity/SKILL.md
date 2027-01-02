---
name: asymmetric-jump-gravity
description: "Fix floaty moon-like AI platformer jumps in 2 lines of physics: apply 2.0x–2.5x fall gravity multiplier on descent, cut upward velocity (vy *= 0.4) when jump is released early for variable jump height, and add optional apex anti-gravity hang at fixed 60Hz timesteps."
license: "MIT"
---

# Asymmetric Jump Gravity Curve Contract

Ask an AI to build a 2D platformer and it almost always writes **real Newtonian symmetric gravity** (`vy += g * dt` with one fixed `g`). In a game, symmetric gravity feels awful: rising and falling take the exact same time, players float like they are on the Moon (`1.30s+` hang time), overshoot narrow platforms into spikes, and cannot control short-hop vs full-jump height.

## 1. The 3 Core Curve Upgrades

1. **Asymmetric Fall Gravity (`2.0x–2.5x` on Descent)**
   - Keep upward gravity moderate (`gravityUp = 1100 px/s²`) for a readable, generous takeoff arc.
   - Multiply gravity by **`2.0x–2.5x`** (`gravityDown = 2200–2420 px/s²`) the moment `vy >= 0`. Descent snaps briskly onto targets instead of drifting sideways.
2. **Variable Jump Height via Release Velocity Cut (`vy *= 0.4`)**
   - When the player releases the Jump button while still rising (`vy < 0`), multiply `vy *= 0.4` (range `0.35–0.5`).
   - Result: light 8-frame tap produces a crisp surgical short-hop (`~0.62s` air time), while holding produces a full arc (`1.8x–2.2x` height ratio).
3. **Optional Apex Anti-Gravity Hang (`|vy| <= 90 px/s`)**
   - Near the very peak of the jump (`|vy| <= threshold`), temporarily lower gravity to `0.5x–0.65x` for ~3–5 frames. This gives players a subtle "hang-time micro-window" to fine-tune horizontal landing alignment (Celeste / Hollow Knight feel) without feeling floaty on descent.

## 2. Critical Implementation Guardrails

- **Fixed Timestep Only (`DT = 1/60`)**: Never integrate jump velocity with raw variable `requestAnimationFrame` `dt`, or players at 144Hz vs 30Hz will jump different heights and distances.
- **Terminal Fall Speed Clamp**: Cap `vy <= maxFall` (e.g. `2000 px/s`) so tall drops remain readable and never tunnel through thin platforms.
- **Pair with Coyote Time & Jump Buffer**: Combine asymmetric gravity with `~110ms` Coyote Time and `~120ms` Jump Input Buffer for AAA platforming feel.

## 3. Production Reference Snippet (Godot 4 / Unity / TypeScript)

```ts
export interface JumpCurveConfig {
  gravityUp: number;          // 1100
  gravityDown: number;        // 2420 (2.2x gravityUp)
  jumpVel: number;            // 720
  jumpCut: number;            // 0.40 on early release
  apexHangThresholdVy: number; // 90
  apexGravityMult: number;    // 0.65
  maxFall: number;            // 2000
}

export function stepJumpVertical60Hz(
  state: { vy: number; onGround: boolean; jumpHeld: boolean },
  jumpPressedNow: boolean,
  cfg: JumpCurveConfig,
  dt = 1 / 60
): void {
  // 1. Rising edge takeoff
  if (jumpPressedNow && !state.jumpHeld && state.onGround) {
    state.vy = -cfg.jumpVel;
    state.onGround = false;
  }

  // 2. Variable jump height: release cut while rising
  if (!jumpPressedNow && state.jumpHeld && state.vy < 0) {
    state.vy *= cfg.jumpCut;
  }
  state.jumpHeld = jumpPressedNow;

  // 3. Asymmetric gravity + apex hang
  let g = state.vy < 0 ? cfg.gravityUp : cfg.gravityDown;
  if (Math.abs(state.vy) <= cfg.apexHangThresholdVy) {
    g *= cfg.apexGravityMult;
  }
  state.vy = Math.min(cfg.maxFall, state.vy + g * dt);
}
```

## 4. Verification Checklist
- [ ] **Tap Air-Time Halved**: An 8-frame short tap lands in `<= 0.72s` (vs `~1.30s` under 1x symmetric moon gravity).
- [ ] **Variable Jump Ratio**: Full hold peak height is `>= 1.6x` short tap peak height (naive `jumpCut = 1.0` yields `1.0x`).
- [ ] **Faster Descent Than Ascent**: On a full hold jump, `fallFrames < riseFrames`.
- [ ] **Narrow Pillar Clear**: Identical 8-frame tap input clears a narrow 160px mid-pit pillar cleanly instead of floating past into spikes.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/asymmetric-jump-gravity](https://gameskill.dev/labs/asymmetric-jump-gravity?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-feel-card-ux-kit](https://gameskill.dev/pro/combat-feel-card-ux-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
