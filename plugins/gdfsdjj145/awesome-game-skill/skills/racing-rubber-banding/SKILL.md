---
name: racing-rubber-banding
description: "Implement Fair Capped Racing AI Rubber Banding (distance-scaled catch-up speed bonus, leader throttle when player crashes, rank/distance-weighted item tables, and final-sector lockout) to prevent lonely empty-track races without triggering rage-inducing AI slingshot cheating."
license: "MIT"
---

# Fair Capped Racing AI Rubber Banding Contract

In arcade racing games, removing rubber banding entirely ("pure physics") causes skilled players to build an insurmountable lead in half a lap and spend the rest of the race driving alone on an empty track. Conversely, uncapped rubber banding makes players feel cheated when AI rockets past at 400 km/h right before the checkered flag.

## 1. The 3 Synchronized Levers

1. **Catch-Up Speed Bonus (When Player Leads)**
   - Apply a deadzone (`14–20m`) so wheel-to-wheel battles stay 100% authentic.
   - Beyond the deadzone, scale AI top speed smoothly up to a **hard cap of `+14%..+18%`** (never `+35%` uncapped slingshots).
2. **Leader Throttle (When Player Crashes / Trails)**
   - When the player falls behind by `> 15m`, subtly trim leading AI pace by up to **`-10%..-15%`** (prefer slightly earlier corner braking over obvious straight-line braking) so a single mid-race mistake stays recoverable.
3. **Distance-Weighted Item Distribution**
   - Drive loot tables by **distance behind 1st place** (not just rank!):
     - Leader: defensive/low-impact items (Shield, Coin, Banana) — ~10–22% offensive odds.
     - Trailing `> 100m`: strong comeback items (Turbo Dash, Homing) — up to ~75–85% odds.

## 2. Three Anti-Rage Red Lines (Preventing "Cheating AI")

1. **Final-Sector Fair-Play Lockout (`last 15% of final lap`)**:
   - Freeze or ramp down catch-up speed bonuses to `0%` once the leader enters the final sector (`lapProgress >= 0.85` on the final lap). Players earn clean finishes without cheap last-second steals.
2. **Respect Track Physics & Corner Limits**:
   - Apply rubber-band multipliers to **acceleration and straight-line top speed** — never bypass corner traction limits or teleport AI through hairpins.
3. **Line-of-Sight Dampening**:
   - Dampen speed compensation when the AI car is directly inside the player's camera frustum so overtakes look physically believable.

## 3. Production Reference Snippet (TypeScript / C# / GDScript Pattern)

```ts
export interface RubberBandParams {
  enabled: boolean;
  deadzoneMeters: number;
  maxTensionMeters: number;
  catchUpMaxPct: number;       // Recommended: 14–16%
  leaderThrottleMaxPct: number; // Recommended: 10–12%
  finalLapLockoutPct: number;   // Recommended: 0.85
}

export function computeAiSpeedMultiplier(
  gapMeters: number, // positive = player ahead of AI
  leaderProgressLaps: number,
  totalLaps: number,
  p: RubberBandParams
): number {
  if (!p.enabled) return 1.0;

  const absGap = Math.abs(gapMeters);
  if (absGap <= p.deadzoneMeters) return 1.0;

  const t = Math.min(1, (absGap - p.deadzoneMeters) / p.maxTensionMeters);

  // Player leading -> AI catch-up boost (locked off in final sector of final lap)
  if (gapMeters > 0) {
    const inFinalLockout =
      leaderProgressLaps >= totalLaps - (1 - p.finalLapLockoutPct);
    if (inFinalLockout) return 1.0;
    return 1 + (t * p.catchUpMaxPct) / 100;
  }

  // AI leading -> gentle leader throttle so player mistakes stay recoverable
  return 1 - (t * p.leaderThrottleMaxPct) / 100;
}
```

## 4. Verification Checklist
- [ ] **Pack Tension**: Over a 3-lap headless simulation with 1 player mistake, cars stay within `65m` for `>= 70%` of the race (vs `>45%` lonely empty track when disabled).
- [ ] **Zero Final-Sector Cheese**: AI catch-up bonus is strictly `0%` during the final `15%` of the last lap.
- [ ] **Speed Ceiling**: AI never exceeds `baseSpeed * (1 + catchUpMaxPct)` outside explicit visible item boosts.
- [ ] **Item Skew**: Trailing `> 100m` meaningfully increases comeback item odds over leading.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/racing-rubber-banding](https://gameskill.dev/labs/racing-rubber-banding?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/roguelike-map-balance-kit](https://gameskill.dev/pro/roguelike-map-balance-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
