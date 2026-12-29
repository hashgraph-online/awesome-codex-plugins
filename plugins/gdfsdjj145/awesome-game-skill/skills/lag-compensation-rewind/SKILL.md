---
name: lag-compensation-rewind
description: "Implement authoritative Server-Side Lag Compensation (hitbox pose ring buffer + RTT/2 interpolation rewind + static cover LoS validation + competitive Max Rewind Cap) so networked shooters register fair hits without breaking cover integrity."
license: "MIT"
---

# Server-Side Lag Compensation & Hitbox Rewind (EP38)

## Why Players Get Shot "Behind Cover" — And Why Disabling Rewind Breaks Multiplayer
In online shooters (*Counter-Strike 2*, *Valorant*, *Overwatch*, *Apex Legends*), every client sees remote enemies delayed by roughly `oneWayLatency + entityInterpDelay` (`~70–150ms`).

- **Without Lag Compensation (Naive Server-Present Check)**: A `160ms` ping shooter puts their crosshair dead-center on a running target and fires. By the time the packet arrives, the target has already moved behind a wall on the server — the shooter misses **every single shot** even with perfect aim.
- **With Lag Compensation (Hitbox Rewind)**: When the shot packet arrives, the server rewinds the target's authoritative hitbox back to the exact timestamp the shooter saw (`t_eval = serverNow - rewindMs`) and checks the raycast against that historical ghost. If the target was still exposed in the open at `t_eval`, the server awards the hit — even though the target's local screen already slid behind cover!

## 4 Production Netcode Rewind Rules

1. **Rule 01 — Authoritative Server Pose Ring Buffer (`500ms–1000ms`)**:
   - Every server tick, record each player's `{ serverTimeMs, position, capsuleBounds, stance }` in a fixed-size ring buffer (zero per-tick heap allocations).
2. **Rule 02 — Interpolated Historical Lookup (`t_eval`)**:
   - Compute `rewindMs = clamp(shooterRttMs * 0.5 + clientInterpMs, 0, MAX_REWIND_MS)`.
   - Linearly interpolate between the two neighboring history snapshots bracketing `serverNow - rewindMs` before running the ray/capsule intersection test.
3. **Rule 03 — Validate Static Cover Occlusion Against the Rewound Pose**:
   - Raycast from the shooter's validated eye position against static level geometry *and* the rewound target hitbox. Restore all entities to their live present transforms immediately after the query (never leave world physics rewound!).
4. **Rule 04 — Enforce a Competitive `MAX_REWIND_MS` Cap (`120–200ms`)**:
   - Uncapped rewind lets a `400ms` ping player shoot targets who walked behind cover half a second ago. Capping rewind at `150ms–200ms` balances "Favor the Shooter" responsiveness with fair cover safety.

## Minimal Authoritative Server Reference (TypeScript)

```ts
interface PoseSnapshot {
  timeMs: number;
  x: number;
  y: number;
}

export function validateHitscanWithRewind(
  serverNowMs: number,
  shooterPos: { x: number; y: number },
  aimPos: { x: number; y: number },
  targetHistory: PoseSnapshot[],
  shooterRttMs: number,
  clientInterpMs: number,
  maxRewindMs = 150
): { hit: boolean; rewoundByMs: number; evalPos: { x: number; y: number } } {
  const rewoundByMs = Math.min(maxRewindMs, Math.max(0, shooterRttMs * 0.5 + clientInterpMs));
  const evalPos = samplePoseAt(targetHistory, serverNowMs - rewoundByMs);
  const hit = !segmentHitsWall(shooterPos, evalPos) && rayHitsHitbox(shooterPos, aimPos, evalPos);
  return { hit, rewoundByMs, evalPos };
}
```

## Verification Checklist
- [ ] With `100ms` RTT and rewind ON, shots aimed dead-center on a target sprinting into cover register `>=95%` hit rate (vs `<35%` with rewind OFF).
- [ ] History pose interpolation produces smooth sub-tick accuracy between server ticks with zero memory leaks (fixed ring buffer).
- [ ] Enforcing `maxRewindMs = 110ms` at `220ms` RTT rejects extreme behind-cover kills while preserving fair open-ground registration.
- [ ] Server entity transforms are restored synchronously after each shot check with zero side effects on live movement simulation.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/lag-compensation-rewind](https://gameskill.dev/labs/lag-compensation-rewind?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/roguelike-combat-boss-kit](https://gameskill.dev/pro/roguelike-combat-boss-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
