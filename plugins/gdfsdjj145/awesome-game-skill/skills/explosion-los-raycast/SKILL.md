---
name: explosion-los-raycast
description: "Fix the infamous \"thin streetlamp pole blocks a nuclear blast for 0 damage\" explosion occlusion bug using 5-Point Multi-Ray Body Sampling and Narrow-Obstacle Shockwave Diffraction Wrap while preserving legitimate thick stone wall cover."
license: "MIT"
---

# Explosion Line-of-Sight Raycast Occlusion & Diffraction Wrap (EP47)

## Core Problem: Why a 0.34m Lamp Post Blocks a Point-Blank Explosion
Simulating 3D fluid shockwaves in real time is prohibitively expensive, so many shooters and action RPGs approximate blast cover with a **single center-to-center raycast** from `bombCenter` to `targetChest`.
- **Naive Single-Ray Bug**: If a `0.34m` streetlamp post or signpost sits dead-center on that single line, `raycastHit == true` immediately outputs **`0` damage** — even though the character's head, shoulders, and legs are completely exposed!
- **Zero-Occlusion Bug**: Disabling raycasts entirely deals full `100%` blast damage straight through `1.45m` solid bunker walls, destroying tactical cover play.

## 4 Production Explosion Occlusion Rules

1. **Rule 01 — 5-Point Multi-Ray Body Sampling (Not 1 Center Ray)**:
   - Fire 5 lightweight rays from the blast core to `[chest, head, leftShoulder, rightShoulder, pelvis]` (offset laterally by `±0.34m` shoulder width).
   - Compute `directExposure = exposedRays / 5` and scale radial falloff damage smoothly instead of binary `0% / 100%`.
   - A `0.34m` thin pole leaves shoulders/head exposed (`2/5..4/5` rays hit), whereas a `1.45m` thick bunker wall cleanly blocks `5/5` rays for genuine `0` damage.
2. **Rule 02 — Narrow-Obstacle Shockwave Diffraction Wrap**:
   - When an occluding collider's bounding width is narrower than `DIFFRACTION_MAX_WIDTH` (e.g. `<= 0.72m`), approximate blast-wave wrap-around using the shortest detour path `d_wrap = dist(bomb, edge) + dist(edge, target)`.
   - Apply `diffractionFactor = retention * (directDist / wrapDetour)` so skinny poles can never fully neutralize point-blank explosives.
3. **Rule 03 — Dedicated Cover Collision Layer (Ignore Small Clutter)**:
   - Exclude thin props (signposts, fences, wooden chairs, grass, debris) from the `BLAST_OCCLUDER` physics mask so only structural cover shields explosions.
4. **Rule 04 — Distance Falloff Before Occlusion Scaling**:
   - Always evaluate `radialFalloff = lerp(1.0, 0.25, dist / blastRadius)` first, then multiply by `max(directExposure, diffractionFactor)` for predictable damage tuning.

## Minimal Reference (TypeScript / Godot / Unity)

```ts
const BODY_OFFSETS: [number, number, number][] = [
  [0, 0.95, 0],     // chest
  [0, 1.48, 0],     // head
  [0, 1.02, -0.36], // left shoulder
  [0, 1.02, 0.36],  // right shoulder
  [0, 0.48, 0],     // pelvis
];

export function evaluateBlastDamage(
  bombPos: Vec3,
  heroPos: Vec3,
  baseDamage: number,
  blastRadius: number,
  raycastCover: (from: Vec3, to: Vec3) => CoverHit | null
): number {
  const dist = distance3D(bombPos, heroPos);
  if (dist > blastRadius) return 0;

  let exposed = 0;
  let narrowHitWidth = Infinity;
  for (const [ox, oy, oz] of BODY_OFFSETS) {
    const hit = raycastCover(bombPos, [heroPos[0] + ox, heroPos[1] + oy, heroPos[2] + oz]);
    if (!hit) exposed += 1;
    else narrowHitWidth = Math.min(narrowHitWidth, hit.obstacleWidthM);
  }

  let mult = exposed / BODY_OFFSETS.length;
  if (mult < 1 && narrowHitWidth <= 0.72) {
    mult = Math.max(mult, computeDiffractionWrap(bombPos, heroPos, narrowHitWidth));
  }
  const falloff = Math.max(0.25, 1 - (dist / blastRadius) * 0.65);
  return Math.round(baseDamage * falloff * mult);
}
```

## Verification Checklist
- [ ] Behind a `0.34m` thin lamp post, `naive-single-ray` outputs `0` damage while `multi-ray-5pt` and `diffraction-wrap` deal clear, non-zero blast damage.
- [ ] Behind a `1.45m` thick stone bunker wall, `multi-ray-5pt` and `diffraction-wrap` cleanly block all rays and deal `0` damage (unlike `zero-occlusion`).
- [ ] Sliding the target laterally past the pillar edge smoothly ramps exposed ray count from `0/5` -> `5/5`.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/explosion-los-raycast](https://gameskill.dev/labs/explosion-los-raycast?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-vfx-shader-pack](https://gameskill.dev/pro/combat-vfx-shader-pack?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
