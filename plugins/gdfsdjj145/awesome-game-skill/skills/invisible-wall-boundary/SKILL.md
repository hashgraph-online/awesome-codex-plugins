---
name: invisible-wall-boundary
description: "Design leak-proof map boundary colliders without cheap mid-air invisible-wall frustration — combining extruded containment colliders (blocking jumps/grapples over unmodeled terrain), kill-Z void safety nets, diegetic terrain framing, and soft pushback deflection margins."
license: "MIT"
---

# Map-Boundary Colliders & AAA Soft-Border Framing (EP36)

## Why Games Put Sky-High Invisible Walls Above 0.5m Wooden Fences
Level designers do not model infinite terrain beyond the playable perimeter. If a decorative `0.5m` knee-high wooden fence only uses its visual mesh height as a collider, any player who jumps, double-jumps, dashes, or uses a mount vaults cleanly outside the level geometry and falls into an unmodeled void (soft-locking the run or crashing physics).

As a hard safety fallback, engines extrude boundary colliders vertically (`4.5m..∞`) — creating the notorious **Invisible Wall**.

## 4 Production Boundary Engineering Rules

1. **Rule 01 — Separate Visual Trim From Containment Volume**:
   - Place decorative props (fences, low rocks, shrubs) on a visual/ground-collision layer, and author map boundaries on a dedicated `WorldBoundary` collision channel extruded past the maximum jump + double-jump + mount apex (`>= 4.5m` or infinite plane).
2. **Rule 02 — Always Ship a Kill-Z / OOB Recovery Fallback**:
   - Never rely exclusively on perimeter colliders against physics tunneling or speedrun clips. Maintain a world-bounds safety check (`y < KILL_Z` or outside nav-polygon) that cleanly teleports the player back to their last valid grounded position without losing progress.
3. **Rule 03 — Replace Harsh Brick Bonks With Soft Deflection Margins**:
   - Place a `0.5m–1.2m` soft pushback / slope-deflection zone *inside* the hard perimeter plane so approaching players slide smoothly along the boundary or trigger a diegetic turn-back prompt (wind gust, steep scree, fog, companion line) instead of slamming dead-stop into empty air.
4. **Rule 04 — Match Silhouette Affordance to Traversal Kit**:
   - Never place a waist-high wooden fence directly on a hard map edge in a game with jumping or gliding. Frame hard borders with unmistakable natural blockers (sheer cliffs, deep canyons, rushing rivers, dense thorny walls) so player intuition matches collision truth.

## Minimal Reference (TypeScript / Godot / Unity)

```ts
export function resolveBoundaryStep(
  pos: { x: number; y: number },
  vel: { x: number; y: number },
  dtSec: number,
  cfg: { fenceX: number; radius: number; colliderHeightM: number; softMarginM: number }
): 'free' | 'soft-deflected' | 'hard-blocked' | 'oob-void' {
  const hardX = cfg.fenceX - cfg.radius;
  const softX = hardX - cfg.softMarginM;

  // 1. Soft deflection margin eliminates harsh mid-air brick bonks
  if (cfg.softMarginM > 0 && pos.x > softX && pos.y < cfg.colliderHeightM && vel.x > 0) {
    const t = Math.min(1, (pos.x - softX) / cfg.softMarginM);
    vel.x -= (14 + t * 18) * dtSec;
    if (vel.x <= 0.1) return 'soft-deflected';
  }

  // 2. Extruded containment plane blocks jumps/dashes up to colliderHeightM
  if (pos.x >= hardX && pos.y < cfg.colliderHeightM) {
    pos.x = hardX;
    vel.x = Math.min(0, vel.x);
    return 'hard-blocked';
  }

  // 3. Kill-Z safety net for any escape past unmodeled terrain
  if (pos.x > cfg.fenceX + 0.3 && pos.y < -3.4) {
    return 'oob-void';
  }
  return 'free';
}
```

## Verification Checklist
- [ ] Walking, sprinting, jumping, double-jumping, and dashing at every map perimeter produce **0%** out-of-bounds void escapes.
- [ ] Soft-border zones deflect the player smoothly with **0** harsh mid-air dead-stop bonks.
- [ ] Forced OOB teleport tests cleanly respawn the player at the last safe grounded anchor with zero soft-locks.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/invisible-wall-boundary](https://gameskill.dev/labs/invisible-wall-boundary?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/game-polish-workflow](https://gameskill.dev/pro/game-polish-workflow?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
