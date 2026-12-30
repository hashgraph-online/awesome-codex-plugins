---
name: hidden-loading-corridor
description: "Implement seamless Hidden Loading Corridors (rock squeeze cracks, slow elevators, crawl vents, airlocks) with a 3-stage async level-streaming pipeline (Preload Zone B -> Unload Zone A -> Dynamic Traversal Throttle) that eliminates black-screen loading stalls and OOM RAM/VRAM spikes. Use whenever level transitions hitch, freeze, or spike memory."
license: "MIT"
---

# Hidden Loading Corridor & Async Level Streaming Contract

Players never enjoy staring at a black screen with a spinning progress wheel. Action-adventure games (*God of War*, *Uncharted*, *Star Wars Jedi*, *Mass Effect*) disguise level streaming inside **architectural pacing gates** — narrow rock cracks, slow elevators, heavy doors, and crawl tunnels — that simultaneously block line-of-sight and buy 3–5 seconds of async Disk-to-RAM/VRAM streaming.

## 1. The 3-Stage Corridor Volume Architecture

Never load Zone B at the exact seam where the player steps out of Zone A. Place three staggered trigger volumes along an **S-bend or sealed occluder corridor**:

1. **Trigger 01 — Entry Preload (`progress >= 0.15`)**:
   - Begin async streaming Zone B geometry, lightmaps, and high-res textures from Disk into RAM/VRAM in bounded chunks (e.g., 8 chunks × 40 MB).
   - Keep Zone B strictly hidden behind an S-bend rock wall or closed elevator door so zero placeholder pop-in is ever visible.
2. **Trigger 02 — Mid-Corridor Eviction (`progress >= 0.25`)**:
   - Once the player passes the first occluder bend (Zone A is 100% outside camera frustum and backtrack is locked), **unload Zone A first** before Zone B finishes streaming.
   - **Why?** Loading Zone B while Zone A stays resident causes a **2× OOM RAM/VRAM spike** (>110% budget), crashing low-RAM mobile/console devices.
3. **Trigger 03 — Exit Gate & Dynamic Traversal Throttle**:
   - Never rely on a hardcoded fixed animation duration (e.g. "always 3.0s"). Slow HDDs or background OS I/O will finish late and dump the player into an unloaded void.
   - Gently throttle traversal speed near the corridor exit while `zoneBLoadedRatio < 1.0`:

```ts
export function computeCorridorSpeedMult(
  corridorProgress: number,
  zoneBLoadRatio: number
): number {
  if (zoneBLoadRatio >= 1) return 1.0;
  // Gently ease movement down near the exit so doors/cracks open right at 100%
  if (corridorProgress > 0.72) {
    return Math.max(0.16, Math.min(1, (zoneBLoadRatio - corridorProgress + 0.35) * 1.4));
  }
  return corridorProgress > zoneBLoadRatio + 0.12
    ? Math.max(0.38, zoneBLoadRatio / Math.max(0.15, corridorProgress))
    : 1.0;
}
```

## 2. Four Production Gotchas to Avoid
- **Never allow backtracking mid-unload**: Lock the entry door or commit the squeeze animation once Zone A eviction starts; otherwise turning back reveals an empty skybox.
- **No straight-line sightlines**: A straight corridor lets the player see Zone B popping in; always include a 30°–90° S-bend, closed elevator car, or fog curtain.
- **Budget peak memory at `ZoneA_Tail + Corridor + ZoneB_Head <= 85% RAM`**: Leave at least 15% headroom for audio banks and shader compilation.
- **Keep the player's hands alive**: Allow subtle forward stick input, camera sway, or NPC banter inside the elevator/crack so the gate feels diegetic instead of an unskippable cutscene.

## 3. Verification Checklist
- [ ] Crossing from Zone A to Zone B at 95 MB/s completes with **0 ms blackout stall** and **60 FPS** minimum.
- [ ] Peak RAM stays **<= 90% budget** (Zone A unloads before Zone B peaks).
- [ ] Throttling disk speed to a slow **50 MB/s HDD** extends the squeeze seamlessly so Zone B is **8/8 chunks ready** at exit with zero void fall-through.

---

## Interactive 60fps / 3D Sandbox & Multi-Engine Production Source

- **Play & Tune This Mechanic Live in Browser (Free, No Login)**: [https://gameskill.dev/labs/hidden-loading-corridor](https://gameskill.dev/labs/hidden-loading-corridor?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Flagship GameFeel Debugger (5 Stiff-to-Crisp Live Comparisons)**: [https://gameskill.dev/game-feel-skill](https://gameskill.dev/game-feel-skill?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
- **Runnable Godot 4 + Unity C#/HLSL + Web TS Production Pack**: [https://gameskill.dev/pro/game-polish-workflow](https://gameskill.dev/pro/game-polish-workflow?utm_source=github&utm_medium=skill_md&utm_campaign=awesome-game-skill)
