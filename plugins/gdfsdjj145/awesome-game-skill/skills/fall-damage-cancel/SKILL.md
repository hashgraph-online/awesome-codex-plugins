---
name: fall-damage-cancel
description: "Implement intentional, bug-free Fall Damage & Double-Jump Velocity Reset mechanics (distinguishing velocity-based impact checks, peak height-delta tracking, and AAA hybrid fall-height damping so air-jumps never produce accidental instant deaths or infinite orbital exploits)."
license: "MIT"
---

# Fall Damage Cancel & Double-Jump Velocity Reset (EP45)

## Core Problem: Why Double-Jumping 0.5m Before Ground Saves Your Life (Or Unexpectedly Kills You)
Action games typically compute fall damage in one of two ways — and mixing them carelessly creates jarring bugs:
1. **Velocity-Only Landing Damage (Classic Action Cancel)**: Fall damage checks only `abs(vy)` on the frame of ground contact. Pressing Double-Jump `0.5m` above the ground overwrites `vy = +jumpVy`, wiping out `-22 m/s` of downward momentum so the engine evaluates the drop as a harmless `0.5m` curb hop.
2. **Stale Height-Delta Trap**: Tracking `fallStartY` when leaving the ground without updating or damping it on double-jump causes the player to land gently at `-5 m/s` after a crisp clutch double-jump and **still shatter for -100 HP** from the original `12m` ledge height!
3. **Raw Inertia Failure**: Adding a small additive impulse `vy += 2.2` instead of overwriting `vy = +jumpVy` makes mid-air jumps feel completely unresponsive during fast plunges.

## 4 Production Fall-Damage Design Rules

1. **Rule 01 — Always Overwrite Vertical Velocity on Double-Jump (`vy = +jumpVy`)**:
   - Never use additive `vy += impulse` for a player double-jump. Overwriting `vy = +jumpVy` guarantees identical jump height and crisp game feel whether triggered at apex or terminal velocity.
2. **Rule 02 — Synchronize `fallStartY` Explicitly With Your Design Intent**:
   - **Permissive Action Cancel** (e.g., *Terraria*, *Devil May Cry*, platformers): Reset `fallStartY = currentY` on double-jump / dash / grapple so clutch saves always reward skill with `0` damage.
   - **AAA Hybrid Mitigation** (e.g., open-world RPGs preventing 200m cliff exploits): Retain a small damped fraction of prior drop height (`effectiveFallHeight = priorDrop * 0.22 + newArcPeak`) so `12m` drops cancel safely while `100m` orbital plunges still deal meaningful damage.
3. **Rule 03 — Clamp Terminal Velocity & Record Impact Speed Before Ground-Snap**:
   - Physics engines often zero `vy = 0` during `move_and_slide()` collision resolution. Always cache `preCollisionVy = velocity.y` **before** resolving floor contact, or velocity-based fall damage will silently evaluate to `0` on every drop!
4. **Rule 04 — Readable Clutch Feedback**:
   - Pair every successful last-second cancel (`altitude <= 2.0m`) with a crisp ground-parallel air-ring VFX, subtle camera punch, and clean landing roll so the save feels earned rather than buggy.

## Minimal 60Hz Reference (TypeScript / Godot / Unity)

```ts
export function onDoubleJump(hero: HeroKinematics, mode: 'cancel' | 'hybrid') {
  const priorDrop = Math.max(0, hero.peakFallY - hero.y);
  hero.vy = HERO_DOUBLE_JUMP_VY; // Always overwrite, never additive!

  if (mode === 'cancel') {
    hero.peakFallY = hero.y;
    hero.carriedFallCreditM = 0;
  } else {
    hero.peakFallY = hero.y;
    hero.carriedFallCreditM = priorDrop * 0.22; // Prevents 200m orbital cheese
  }
}

export function onGroundContact(hero: HeroKinematics, preCollisionVy: number) {
  const impactSpeed = Math.abs(preCollisionVy);
  const effectiveDropM =
    hero.carriedFallCreditM + Math.max(0, hero.peakFallY - hero.y);
  const damage = computeFallDamage(impactSpeed, effectiveDropM);
  hero.peakFallY = hero.y;
  hero.carriedFallCreditM = 0;
  return damage;
}
```

## Verification Checklist
- [ ] Cache `preCollisionVy` before floor collision snaps `velocity.y = 0`.
- [ ] Under `velocity-reset` mode, triggering double-jump at `0.5m..1.5m` above ground from a `12m` tower consistently results in `0` damage and `100%` survival.
- [ ] Under `naive-raw-impact` (no velocity reset), the exact same drop impacts above lethal threshold and triggers shatter/damage.
- [ ] Under `height-delta` without resetting `peakFallY`, verify you never ship an accidental "gentle landing instant death" bug.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/fall-damage-cancel](https://gameskill.dev/labs/fall-damage-cancel?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-feel-card-ux-kit](https://gameskill.dev/pro/combat-feel-card-ux-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
