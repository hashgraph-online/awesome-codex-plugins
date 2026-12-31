---
name: dynamic-difficulty-director
description: "Build a stealthy Dynamic Difficulty Adjustment (DDA) Director inspired by Resident Evil 4 and Left 4 Dead — modulating enemy windup telegraphs, incoming damage scaling, and supply drop rates within invisible perceptual bounds so struggling players escape brick walls without feeling patronized and veterans stay in flow."
license: "MIT"
---

# Dynamic Difficulty Adjustment (DDA) Director Contract

When a player loses 4 times in a row to a Boss and suddenly clears attempt #5, they rarely became a pro overnight — a well-tuned **DDA Director** subtly stretched Boss windup telegraphs, shaved incoming damage, and dropped an extra medkit while keeping the adjustments completely invisible.

## 1. The Invisible Envelope Rule (Never Break the Illusion)

A DDA Director fails in two opposite ways:
- **Static Brick Wall (No DDA)**: Struggling players hit a 6+ loss wall and churn permanently; skilled veterans sleepwalk through trivial rooms.
- **Obvious Rubber-Banding**: Slashing Boss damage by 80% or doubling windups makes the victory feel fake and condescending.

Clamp all Director levers inside a tight **perceptual envelope** driven by a signed sliding performance score (`streak ∈ [-4, +4]`):

```ts
export interface DdaEnvelope {
  windupMult: number;   // Loss streak: up to 1.45x slower | Win streak: down to 0.78x faster
  damageScale: number;  // Loss streak: down to 0.58x dmg  | Win streak: up to 1.28x dmg
  dropRate: number;     // Loss streak: up to 85% medkit   | Win streak: down to 12%
}

export function evaluateDirectorEnvelope(streak: number): DdaEnvelope {
  const s = Math.max(-4, Math.min(4, streak));
  if (s < 0) {
    const t = Math.abs(s) / 4;
    return {
      windupMult: 1 + 0.45 * t,
      damageScale: 1 - 0.42 * t,
      dropRate: 0.25 + 0.60 * t,
    };
  }
  const t = s / 4;
  return {
    windupMult: 1 - 0.22 * t,
    damageScale: 1 + 0.28 * t,
    dropRate: 0.25 - 0.13 * t,
  };
}
```

## 2. Three Non-Negotiable Production Rules
1. **Prefer Timing & Resources Over Boss HP Nerfs**: Players memorize exact Boss HP bars and damage numbers. Stretching an attack telegraph by `+20%–40%` or dropping a timely medkit feels like *"I finally read the pattern!"*, whereas visibly slashing Boss Max HP feels like charity.
2. **Asymmetric Decay**: After a struggling player clears a Boss, step the Director back toward neutral smoothly — **never** slam straight from `-4` mercy into `+4` enraged mode on a single win.
3. **Anti-Exploit & Opt-Out Integrity**:
   - Ignore zero-input AFK deaths (so speedrunners cannot intentionally die 4 times to cheese a Boss).
   - Lock DDA off in competitive ranked modes, hardcore/nightmare presets, or explicit "Pure Classic" toggles.

## 3. Verification Checklist
- [ ] Under a 3-loss streak, `windupMult` stretches into `1.25x–1.45x`, `damageScale` softens to `0.58x–0.75x`, and supply drops rise above `60%`.
- [ ] Under a 3-win streak, `windupMult` tightens below `0.90x` and `damageScale` scales above `1.15x`.
- [ ] Perceptual suspicion index remains **<= 25%** (never tripping obvious rubber-band alerts).
- [ ] Across a 20-encounter low-skill retention benchmark (`skill = 0.35`), DDA lifts clear rate significantly above the Static Brick Wall baseline.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/dynamic-difficulty-director](https://gameskill.dev/labs/dynamic-difficulty-director?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/roguelike-map-balance-kit](https://gameskill.dev/pro/roguelike-map-balance-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
