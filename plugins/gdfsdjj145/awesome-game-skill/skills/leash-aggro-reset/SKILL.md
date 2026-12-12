---
name: leash-aggro-reset
description: "Implement exploit-proof Enemy Leash Radius, Evade Invulnerability, and AAA Soft-Leash Grace (tether warning + active melee hit-extension) so players cannot kite bosses into Starter Villages or cliff-cheese them, without suffering unfair 1-pixel resets at 6% Boss HP."
license: "MIT"
---

# Enemy Leash Radius & Fair Soft-Leash Reset (EP34)

## Why Games Need Leash Circles — And Why Naive Hard Circles Infuriate Players
- **Without a Leash Ring**: Veteran griefers kite high-level bosses across the map straight into the Starter Village to wipe newbies, or ranged players snipe bosses from unreachable ledges forever.
- **With a Naive `0ms` Hard Leash Ring**: An honest melee player whittles a Boss down to `6%` sliver HP, steps back two paces to dodge an AoE, and watches the Boss touch the invisible `R` boundary — instantly clearing threat, turning invulnerable (`EVADE`), and healing to `100% HP`.

## 4 Production Aggro & Leash Rules

1. **Rule 01 — Immutable Spawn Anchor & Dual Radius (`softRadius` + `hardMaxRadius`)**:
   - Store `spawnOrigin` when the encounter spawns. Measure leash distance from `spawnOrigin` (never only from the player), using `softRadius` (e.g. `26m`) for warnings and `hardMaxRadius = 1.35 * softRadius` as the absolute griefing ceiling.
2. **Rule 02 — AAA Soft-Leash Grace + Active-Combat Hit Extension (`1.5s`)**:
   - Crossing `softRadius` enters `LEASH_WARNING` (`1.5s` visible tether pulse) instead of resetting in `0ms`.
   - Landing or taking a valid melee hit inside `hardMaxRadius` refreshes the `1.5s` grace timer so active brawls at `6% HP` never reset by accident.
3. **Rule 03 — Atomic `EVADE_RETURN` State (Anti-Cheese Invariant)**:
   - Once `graceTimer <= 0` or `dist > hardMaxRadius`, atomically: clear the threat table, set `invulnerable = true`, restore HP/phase state cleanly, and path back to `spawnOrigin` at `1.5×` speed before re-enabling aggro.
4. **Rule 04 — Readable Boundary Telegraph**:
   - Pulse a subtle ground rune ring or tether indicator whenever `dist > 0.85 * softRadius` so players never step over an invisible line blind.

## Minimal Reference

```ts
if (aiState === 'CHASE' || aiState === 'LEASH_WARNING') {
  const dist = Math.hypot(boss.x - spawn.x, boss.z - spawn.z);
  if (dist > HARD_MAX_RADIUS) {
    enterEvadeReturn(boss); // Absolute anti-griefing cap
  } else if (dist > SOFT_LEASH_RADIUS) {
    aiState = 'LEASH_WARNING';
    graceMs = recentMeleeExchange ? SOFT_GRACE_MS : graceMs - dtMs;
    if (graceMs <= 0) enterEvadeReturn(boss);
  } else {
    aiState = 'CHASE';
    graceMs = SOFT_GRACE_MS;
  }
}
```

## Verification Checklist
- [ ] Kiting the Boss toward a distant Starter Village always triggers `EVADE_RETURN` before `HARD_MAX_RADIUS`.
- [ ] During `EVADE_RETURN`, ranged attacks deal `0` damage (preventing border-snipe cheese) and Boss returns cleanly to `IDLE` at `spawnOrigin`.
- [ ] Under Soft-Leash mode, stepping slightly outside `softRadius` at `6% Boss HP` gives a `1.5s` warning window and refreshes on active melee hits.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/leash-aggro-reset](https://gameskill.dev/labs/leash-aggro-reset?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/roguelike-combat-boss-kit](https://gameskill.dev/pro/roguelike-combat-boss-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
