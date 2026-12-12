---
name: dodge-roll-iframes
description: "Implement crisp action-game Dodge Roll Invincibility Frames (I-Frames) with Frame-1 Hurtbox Disable, Vulnerable Post-Roll Recovery (roll-catch window), Per-Swing Hit-Once Latches, and optional Perfect-Dodge Witch-Time slow motion."
license: "MIT"
---

# Dodge Roll Invincibility Frames & Hurtbox State Machine (EP35)

## Core Truth: Why Rolling *Into* a Giant Sword Deals 0 Damage
In action games (*Elden Ring*, *Black Myth: Wukong*, *Monster Hunter*), dodging is **not** pure physical mesh clearance. Against wide horizontal cleaves or 360° shockwaves, physical clearance is impossible — pressing Roll **disables the character's Hurtbox** (`hurtboxEnabled = false`) for `~133ms–300ms` (`8–18 frames @ 60fps`) so the blade passes straight through the torso harmlessly.

## 4 Production I-Frame Rules

1. **Rule 01 — Frame-1 Instant I-Frame Startup (`0ms` Startup Delay)**:
   - Disable the Hurtbox on the **very first frame** the dodge input is accepted (`0f..18f`). Even `3 frames (50ms)` of vulnerable startup makes dodges feel sluggish and unresponsive.
2. **Rule 02 — Mandatory Post-Roll Recovery End-Lag (`~190ms–240ms` Hurtbox ON)**:
   - Re-enable the Hurtbox during the stand-up recovery phase before the next roll can start. Without vulnerable recovery frames, mash-rolling grants 100% permanent god-mode and destroys delayed Boss feints ("roll-catching").
3. **Rule 03 — Per-Swing Hit-Once Latch (`resolvedAttackIds`)**:
   - Every enemy swing carries a unique `swingId`. Once a swing either deals damage OR is phased during active I-frames (optional design choice) / checked per active window, record `swingId` so a slow-moving greatsword hitbox never hits the player 4 times across 4 consecutive frames.
4. **Rule 04 — Translucent Ghost & Perfect-Dodge Feedback**:
   - Communicate active I-frames subtly via afterimage trails / rim tint, and optionally reward frame-tight dodges (`<= 100ms` into roll) with a crisp Perfect-Dodge chime + brief `0.35×` Witch-Time slow-mo.

## Minimal 60Hz Reference

```ts
// Inside fixed 60Hz combat update
if (rollElapsedMs !== null) {
  rollElapsedMs += dtMs;
  if (rollElapsedMs >= IFRAME_MS + RECOVERY_MS) {
    rollElapsedMs = null; // Roll finished
  }
}

const inIframes = rollElapsedMs !== null && rollElapsedMs < IFRAME_MS; // 0..300ms
const hurtboxEnabled = !inIframes;

if (swordHitboxActive && overlaps(swordBox, heroBox) && lastResolvedSwingId !== sword.swingId) {
  lastResolvedSwingId = sword.swingId;
  if (!hurtboxEnabled) {
    onPhasedThroughBlade(rollElapsedMs <= PERFECT_DODGE_MS);
  } else {
    applyDamageAndKnockback(hero, sword.damage);
  }
}
```

## Verification Checklist
- [ ] Rolling on the frame before a frontal or 360° greatsword sweep phases cleanly through the blade for `0` damage.
- [ ] Panic-rolling `380ms` early against a delayed Boss swing re-enables the Hurtbox during recovery and registers a clean **Roll-Catch**.
- [ ] Multi-frame lingering sword swings hit at most **once** per `swingId` (zero multi-frame instant-melt bugs).

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/dodge-roll-iframes](https://gameskill.dev/labs/dodge-roll-iframes?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-feel-card-ux-kit](https://gameskill.dev/pro/combat-feel-card-ux-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
