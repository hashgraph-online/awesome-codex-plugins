---
name: hit-stop-freeze-frames
description: "Implement tactile combat Hit-Stop (impact freeze-frames) without making the game feel laggy: freeze only combat actors for 3–10 frames (50–167ms) while keeping target micro-vibration, 2–3f pure-white silhouette flash, VFX/camera shake, and input buffering alive. Never set global Time.timeScale = 0 or ship 0-frame hollow slashes."
license: "MIT"
---

# Hit-Stop / Impact Freeze-Frames Contract

When melee strikes feel like slicing through air, the missing ingredient is almost never louder sound or bigger particles — it is **Hit-Stop**: intentionally freezing attacker and target animation for a few crisp frames at the exact frame of contact, then releasing into knockback and sparks.

## 1. Frame Budget Table (60Hz Reference)

| Attack Weight | Freeze Frames | Duration | White Flash | Micro-Shake |
|---|---:|---:|---:|---:|
| Naive (Broken) | `0f` | `0ms` | `0f` | `0px` |
| Light / Fast Combo | `2–3f` | `33–50ms` | `2f` | `2–3px` |
| Medium / Standard Slash | `4–6f` | `67–100ms` | `2f` | `4–6px` |
| Heavy / Greatsword Cleave | `7–10f` | `117–167ms` | `3f` | `7–10px` |
| Finisher / Boss Crit | `10–12f` | `167–200ms` | `3f` | `9–12px` |

- **Hard Ceiling**: Never exceed **`14 frames (~233ms)`** on normal attacks. Beyond ~230ms without clear dramatic framing, players perceive dropped frames or input lag rather than weapon weight.

## 2. Four Production Rules (Why Naive `timeScale = 0` Fails)

1. **Freeze Actors Locally — NEVER Freeze the Whole Engine**
   - Keep a per-entity `hitStopTimer` (or `combatActorTimeScale = 0`) instead of setting global `Time.timeScale = 0`.
   - **Must stay alive during freeze**: camera shake, hit sparks, UI cooldowns, audio playback, and input polling.
2. **Keep the Freeze Alive with Micro-Vibration + Pure-White Flash**
   - Static frozen pixels look like a crash. Oscillate the target horizontally by `±3..8px` on alternating frames while locked, and render `2–3 frames` of 100% pure-white silhouette flash.
   - Defer knockback displacement until the **first frame after freeze releases** so stored energy explodes outward cleanly.
3. **Buffer Player Inputs During Freeze (Zero Dropped Presses)**
   - If the player presses Dodge, Jump, or Next Combo during an 8-frame hit-stop, store it in an input buffer and execute on release frame 0. Eating clicks during hit-stop makes heavy weapons feel unresponsive.
4. **Guaranteed Safety Reset**
   - Always clear `hitStopTimer = 0` and restore flash shader uniforms on entity death, parry interrupt, pause, or scene reload.

## 3. Production Reference Snippet (TypeScript / Godot / Unity Pattern)

```ts
export interface CombatActor {
  hitStopFrames: number;
  flashFrames: number;
  vibratePx: number;
  pendingKnockbackVx: number;
  bufferedAction: 'none' | 'attack' | 'dodge';
}

export function applyHitStop(
  attacker: CombatActor,
  target: CombatActor,
  freezeFrames: number,
  knockbackVx: number
): void {
  const clamped = Math.min(14, Math.max(0, Math.round(freezeFrames)));
  attacker.hitStopFrames = Math.max(attacker.hitStopFrames, clamped);
  target.hitStopFrames = Math.max(target.hitStopFrames, clamped);
  target.flashFrames = clamped > 0 ? Math.min(3, Math.max(2, Math.floor(clamped / 3))) : 0;
  target.vibratePx = clamped >= 7 ? 8 : clamped >= 4 ? 5 : clamped > 0 ? 3 : 0;
  target.pendingKnockbackVx = knockbackVx;
}

export function tickActor60Hz(actor: CombatActor, stepAnimation: () => void): void {
  if (actor.hitStopFrames > 0) {
    actor.hitStopFrames -= 1;
    // Keep visual micro-vibration & white flash countdown running while anim pose stays pinned
    if (actor.flashFrames > 0) actor.flashFrames -= 1;
    if (actor.hitStopFrames === 0) {
      // Release stored knockback & execute any buffered player input on exit frame
      applyKnockback(actor, actor.pendingKnockbackVx);
      actor.pendingKnockbackVx = 0;
      flushBufferedAction(actor);
    }
    return;
  }
  stepAnimation();
}
```

## 4. Verification Checklist
- [ ] **0f vs 8f Filmstrip Audit**: Scrubbing frame-by-frame proves `animFrame` stays pinned for exact `freezeFrames` while display frames advance.
- [ ] **Zero Input Drops**: Pressing Attack/Dodge mid-freeze queues and fires immediately on freeze release.
- [ ] **Alive VFX**: Sparks, camera shake, and target micro-vibration keep updating every frame while actors are frozen.
- [ ] **Clean Abort**: Killing target or toggling Reduced Motion restores normal animation speed and removes white flash immediately.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/hit-stop-freeze-frames](https://gameskill.dev/labs/hit-stop-freeze-frames?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-vfx-shader-pack](https://gameskill.dev/pro/combat-vfx-shader-pack?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
