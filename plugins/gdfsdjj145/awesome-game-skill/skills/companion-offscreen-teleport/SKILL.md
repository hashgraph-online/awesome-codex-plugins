---
name: companion-offscreen-teleport
description: "Implement invisible, immersion-safe Off-Screen Companion Teleportation using Dual Camera-Frustum Blind-Spot Checks (source + destination off-screen), Rear NavMesh Candidate Validation, Stuck-Time / Leash Triggers, and Warp Cooldowns so AI allies never stay deadlocked behind rocks or pop visibly into view."
license: "MIT"
---

# Off-Screen Companion Teleportation (EP46)

## Core Problem: Why Stuck Companions Vanish the Instant You Look Away
Even AAA NavMesh pathfinding inevitably snags on narrow doorways, mossy boulders, or dynamic physics clutter. Naive fixes fail in two infamous ways:
1. **No Catch-Up Teleport (`naive-stuck`)**: The companion marches helplessly against a rock `8m+` behind the player until a scripted cutscene softlocks or combat starts without your ally.
2. **Distance-Only Teleport Without Frustum Check (`naive-pop-in-front`)**: The companion blinks out of thin air right inside the player's camera cone — instantly shattering immersion.

## 4 Production Off-Screen Teleport Rules

1. **Rule 01 — Dual Frustum Blind-Spot Gate (Source AND Destination Off-Screen)**:
   - Never teleport if the companion's current bounding sphere is inside `cameraHalfFov + guardMargin` (recommended `+10°..+22°` guard band so ultra-wide displays and rapid camera pans never catch an edge blink).
   - Equally critical: verify the **destination warp point** is ALSO outside the player's camera frustum (i.e., behind the camera's forward vector).
2. **Rule 02 — Validated Multi-Candidate Rear Nav-Point Search**:
   - Sample an ordered fan of rear offsets behind the player's camera facing (`180°`, `180° ± 28°`, `180° ± 50°`) at `1.3m–2.2m` distance.
   - Reject any candidate that fails NavMesh projection, capsule clearance, or direct line-of-sight/walkability to the player (prevents spawning inside walls or across locked doors!).
3. **Rule 03 — Stuck-Timer + Leash Distance Trigger + Cooldown**:
   - Trigger eligibility only when `distToPlayer > maxLeashDist` OR `navProgressStuckMs >= 700ms`, gated by a `>= 1.2s` cooldown so jittering near obstacles never causes rapid ping-pong warps.
4. **Rule 04 — Seamless Post-Warp Reset**:
   - On warp, clear stale A* path waypoints, zero residual velocity, align companion facing with player travel direction, and blend into idle/follow walk cleanly.

## Minimal 60Hz Reference (TypeScript / Godot / Unity)

```ts
export function tryOffscreenCompanionWarp(
  player: Actor,
  companion: Actor,
  cameraYawRad: number,
  fovDeg: number,
  guardDeg = 12
): boolean {
  if (companion.warpCooldownMs > 0) return false;
  const dist = Math.hypot(player.x - companion.x, player.z - companion.z);
  if (dist < MAX_LEASH_M && companion.stuckMs < STUCK_THRESHOLD_MS) return false;

  // Gate 1: Never vanish while the player is watching!
  if (isInCameraFov(player, cameraYawRad, companion, fovDeg, guardDeg)) {
    return false;
  }

  // Gate 2: Find a clear NavMesh spot behind the camera blind spot
  const dest = findClearRearNavPoint(player, cameraYawRad, fovDeg, guardDeg);
  if (!dest) return false;

  companion.x = dest.x;
  companion.z = dest.z;
  companion.clearNavPath();
  companion.stuckMs = 0;
  companion.warpCooldownMs = 1200;
  return true;
}
```

## Verification Checklist
- [ ] While the player stares directly at a stuck companion inside camera FOV, `teleportCount` strictly remains `0` (zero visible vanishing).
- [ ] Turning the camera forward away from the stuck companion snaps the companion behind the player's back within `1s` with `0` visible pop-in bugs.
- [ ] Every chosen warp destination passes obstacle/wall clearance checks (never clips into boulders or corridors).

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/companion-offscreen-teleport](https://gameskill.dev/labs/companion-offscreen-teleport?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/roguelike-combat-boss-kit](https://gameskill.dev/pro/roguelike-combat-boss-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
