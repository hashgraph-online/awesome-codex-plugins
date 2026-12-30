# Anime & Sakuga Runtime (`anime/`)

Zero-dependency, deterministic 24 fps anime timing and Canvas 2D sakuga VFX kit for `brief2mp4`. Runs on macOS, Windows, and Linux with no GPU required.

Every helper is a pure function of time `t` and an explicit integer seed, so parallel HyperFrames workers render identical pixels every run.

## Files

| File | Role |
|---|---|
| `anime/sakuga.js` | Browser (`window.B2MAnime`) and Node (`require`) library for held-frame timing, 34-frame hit choreography, impact camera shake, and Canvas 2D VFX |
| `anime/tools.json` | Machine-readable catalog of built-in and optional anime tools across macOS, Windows, and Linux read by `scripts/anime_probe.py` |
| `scripts/anime_probe.py` | Detects OS, CPU/RAM, Apple Silicon or NVIDIA VRAM tier, and prints plain-English local + optional tool recommendations |
| `scripts/anime_check.py` | Measures real drawing cadence via frame-diff luma analysis, builds 16-frame action hit strips, 160 px greyscale silhouette checks, and colour-script strips |
| `scripts/anime_prep.py` | Safely extracts unique drawings (`fps=12`), converts footage to crisp on-twos (`fps=12,fps=24`), and splits clips at shot cuts before optional upscaling/interpolation |
| `templates/threejs/vrm-stage.html` | Deterministic Three.js + `@pixiv/three-vrm` 3D cel-shaded avatar starter stepped cleanly with `vrm.update(1 / 24)` |

## Quick Usage in HyperFrames

Copy `anime/sakuga.js` into your project folder (keep every render offline) and load it before your scene script:

```html
<script src="./sakuga.js"></script>
<script>
  const A = window.B2MAnime;
  const hitSpec = { startFrame: 48, windup: 8, smear: 1, impact: 2, freeze: 6, settle: 17 };

  function drawScene(ctx, W, H, t) {
    const f = A.frameAt(t, 24);
    const held = A.onTwos(t, 24);           // 12 drawings/sec for character acting
    const beat = A.hitPhase(f, hitSpec);
    const [sx, sy] = A.cameraShake(t, 59, 6, 8, 24, 7);

    ctx.save();
    ctx.translate(sx, sy);
    if (beat.phase === 'impact') {
      A.drawImpactFrame(ctx, W, H, { cx: 960, cy: 540, invert: beat.relFrame % 2 === 1, seed: f });
      ctx.restore();
      return;
    }
    // draw character on held.time, then overlay VFX:
    if (beat.phase === 'smear') A.drawSmearArc(ctx, 960, 540, { seed: f });
    if (beat.phase === 'settle') A.drawGroundSlam(ctx, 960, 760, beat.p, { seed: 19 });
    if (beat.phase === 'windup') A.drawSpeedLines(ctx, 960, 540, { seed: held.drawing });
    ctx.restore();
  }
</script>
```

## Core Functions

- `frameAt(t, fps=24)` -> integer 0-based frame index.
- `onTwos(t, fps=24)` / `onThrees(t, fps=24)` / `heldFrame(t, drawingsPerSec, fps=24)` -> `{ frame, drawing, hold, time }`.
- `hitPhase(frame, spec)` -> `{ phase: 'before'|'windup'|'smear'|'impact'|'freeze'|'settle'|'after', p, relFrame }`.
- `cameraShake(t, startFrame, durationFrames, ampPx, fps=24, seed=17)` -> `[dx, dy]` on ones.
- `drawImpactFrame(ctx, W, H, opts)` -> stark two-value black-and-white impact flash.
- `drawSpeedLines(ctx, cx, cy, opts)` -> converging radial action wedges.
- `drawSmearArc(ctx, cx, cy, opts)` -> single-frame tapered swing smear.
- `drawGroundSlam(ctx, cx, cy, p, opts)` -> cel-shaded smoke plumes and angular flying debris.
- `drawWindRibbon(ctx, pts, p, opts)` -> sweeping cel airflow streak.
- `drawSlash(ctx, x0, y0, x1, y1, p, opts)` -> curved anime blade slash.
