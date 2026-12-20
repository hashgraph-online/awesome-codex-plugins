---
name: frustum-culling
description: "Implement 60fps open-world camera View-Frustum Culling with Bounding-Sphere Guard Margins, Shadow-Caster Padding, and Hierarchical Chunk Bucketing so mobile and Web GPUs skip ~70% of off-screen geometry without edge pop-in glitches."
license: "MIT"
---

# 3D Open-World View-Frustum Culling (EP33)

## Core Problem: Why Unculled Worlds Collapse to 3 FPS & Naive Origin Checks Pop
1. **Zero Culling Overload**: Submitting every town district, prop, and foliage chunk around the player (`100%` of loaded world meshes + shadow cascades) saturates mobile tile memory and vertex budgets, tanking `60 FPS (16.6ms)` down to a `3–8 FPS` slideshow.
2. **Naive Origin-Point Culling Bug**: Checking only whether an object's center `pos` lies inside the camera FOV culls wide roofs, clock towers, and pine canopies the moment their center crosses the screen border — causing half-visible buildings to vanish abruptly ("edge pop-in").

## 4 Production Frustum Culling Rules

1. **Rule 01 — Bounding-Sphere Plane / Cone Test (Never Origin-Only!)**:
   - Precompute a conservative world-space `boundingRadius` for every mesh or chunk.
   - Against each of the 6 frustum planes `(n, d)`, keep the object whenever `dot(n, center) + d >= -boundingRadius` (or in top-down/polar form, expand half-FOV by `asin(boundingRadius / distance)`).
2. **Rule 02 — Hierarchical Chunk Bucketing (Spatial Grid / BVH)**:
   - Group static props (cottages, trees, rocks) into `16m–32m` spatial chunks and test the chunk's bounding sphere first so `~70%` of behind-the-back objects are rejected in `O(chunks)` instead of `O(meshes)`.
3. **Rule 03 — Shadow-Caster Guard Band (`+4°..8°` or Sun-Extruded Bounds)**:
   - Off-screen towers just outside the camera edge can still cast long directional shadows into view. Keep shadow casters alive within a small angular guard band or extrude bounds toward the directional light.
4. **Rule 04 — Zero Allocation in the Frame Loop**:
   - Extract the 6 frustum planes once per camera update from `ViewProjection` and toggle `visible` / GPU instance buffers in-place without per-frame heap allocations.

## Minimal Reference (TypeScript / Godot 4 / Unity C#)

```ts
export function isSphereInFrustumCone(
  camX: number,
  camZ: number,
  camYawRad: number,
  halfFovRad: number,
  farClip: number,
  objX: number,
  objZ: number,
  boundingRadius: number,
  guardRad = 0.07 // ~4 deg guard band
): boolean {
  const dx = objX - camX;
  const dz = objZ - camZ;
  const dist = Math.hypot(dx, dz);
  if (dist - boundingRadius > farClip) return false;
  if (dist <= boundingRadius) return true;

  const angleDiff = Math.abs(
    Math.atan2(Math.sin(Math.atan2(dx, dz) - camYawRad), Math.cos(Math.atan2(dx, dz) - camYawRad))
  );
  const sphereHalfAngle = Math.asin(boundingRadius / dist);
  return angleDiff <= halfFovRad + sphereHalfAngle + guardRad;
}
```

## Verification Checklist
- [ ] Across a 360° camera sweep in an open-world town, `~65%–75%` of off-screen clusters are culled every frame.
- [ ] Wide landmark roofs and towers near the left/right screen borders show **0** premature pop-out glitches (`useBoundingSphere = true`).
- [ ] Rapid 180° camera whip-pans restore incoming props within 1 frame with zero heap-allocation spikes.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/frustum-culling](https://gameskill.dev/labs/frustum-culling?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/combat-vfx-shader-pack](https://gameskill.dev/pro/combat-vfx-shader-pack?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
