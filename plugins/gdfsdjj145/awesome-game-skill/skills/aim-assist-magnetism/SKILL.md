---
name: aim-assist-magnetism
description: "Implement production-grade 3-pillar Aim Assist & Bullet Magnetism for controller and touch shooters (Smoothstep Reticle Slowdown Friction Zone + Input-Gated Rotational Tracking + Angular Bullet Magnetism Curve with LoS check) without feeling like a snapping aimbot."
license: "MIT"
---

# 3-Pillar Aim Assist & Bullet Magnetism Contract

Thumbsticks and glass touchscreens lack the 1:1 micro-precision of a desktop mouse. Without aim assist, players sweep straight past moving targets and punch a comical human-shaped outline into the wall behind the enemy. Production console/mobile shooters (*Halo*, *Destiny*, *Apex*, *CoD Mobile*) solve this with **three layered, invisible systems** — never a jarring lock-on aimbot.

## 1. Pillar 01 — Reticle Slowdown (Friction Zone)
Wrap each enemy in an outer friction envelope (`slowZoneRadius ≈ 1.8m–2.2m`). As the crosshair sweeps into the zone, smoothly damp angular sensitivity down to `~35%–45%` using **smoothstep** (never a hard binary step, which feels like hitting mud):

```ts
export function computeFrictionMult(dist: number, radius: number, minMult = 0.36): number {
  if (radius <= 0 || dist >= radius) return 1.0;
  const t = 1 - dist / radius;
  const smooth = t * t * (3 - 2 * t);
  return 1 - (1 - minMult) * smooth;
}
```

## 2. Pillar 02 — Input-Gated Rotational Tracking
When an enemy strafes across your crosshair, apply `20%–35%` gentle rotational tracking **ONLY while the player is actively deflecting the aim or movement stick** (`abs(input) > deadzone`).
- **Gotcha**: Never rotate the camera when the player's thumbs are off the sticks — AFK camera dragging immediately exposes the illusion and fights players aiming at a second target.

## 3. Pillar 03 — Capped Mid-Air Bullet Magnetism
Give projectiles a narrow forgiveness cone (`magnetRadius ≈ 1.0m–1.2m` or `<= 6°–8°` angular deviation) around the physical hitbox:
- If a shot barely misses the silhouette edge (e.g. past the ear/shoulder) but lands inside the magnetism cone **and has unobstructed Line-of-Sight**, curve the projectile onto torso center.
- **Hard Guardrails**:
  1. Never bend bullets around solid cover walls (always raycast LoS to the bent impact point first).
  2. Never snap off-target torso shots into headshots (magnetize toward chest center, reserve headshots for true aim).
  3. Disable friction & rotational assist automatically when Mouse input is active; enable strictly for Gamepad / Touch.

## 4. Verification Checklist
- [ ] Sweeping across the target inside `slowZoneRadius` reduces crosshair velocity by **>= 50%** smoothly.
- [ ] Shots within `0.52m < offset <= 1.15m` curve mid-air to register hits while extreme misses (`offset > 1.5m`) still strike the back wall cleanly.
- [ ] 40-shot thumbstick jitter benchmark lifts hit rate from **<= 45%** (raw unassisted) to **>= 75%** with Assist ON.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/aim-assist-magnetism](https://gameskill.dev/labs/aim-assist-magnetism?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-feel-card-ux-kit](https://gameskill.dev/pro/combat-feel-card-ux-kit?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
