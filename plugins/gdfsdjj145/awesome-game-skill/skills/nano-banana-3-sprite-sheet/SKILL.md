---
name: nano-banana-3-sprite-sheet
description: "Turn Nano Banana 3 native transparent sprite sheets and 20-layer game art outputs into production-ready, jitter-free 2D game animations for Phaser 3, Godot 4, Unity, and HTML5 Canvas. Solves the 4 bugs that still break AI transparent sprites in real engines — floating-foot bounding-box jitter (foot-root baseline pivot locking), dark downscale edge halos (premultiplied-alpha resize), sluggish flat-FPS playback (non-linear frame timing + 100–140ms hit-stop), and cell bleed/scale drift — with copy-paste prompts, JSON atlas contracts, and automated audit scripts."
license: "MIT"
---

# Nano Banana 3 to Engine-Ready 2D Game Sprite Sheet

Nano Banana 3 eliminates the worst bottleneck in AI 2D game art — **true native alpha transparency** (no chroma-key green spills, no global luma matting erasing dark hair or boots).

**However, raw AI transparent sprite sheets still break in real game engines** in 4 predictable ways:
1. **Floating / hopping feet**: Trimming frames by tight opaque bounding boxes shifts the character origin every frame.
2. **Dark edge fringes on downscale**: Scaling 4K/8K transparent PNGs down to `64×64`–`256×256` in straight alpha blends `(0, 0, 0, 0)` RGB into silhouette borders.
3. **Floaty combat feel**: Playing every frame at uniform `12 fps` (`83 ms/frame`) turns sword slashes and jump landings into sluggish slides.
4. **Cell bleed & scale drift**: Adjacent grid frames leak `1–3 px` across cell edges or drift `4–8%` in character height.

Follow this 5-step engineering contract to convert any Nano Banana 3 character photo or multi-frame sprite sheet into a lag-free, production-grade engine atlas.

---

## Step 1 — Deterministic Nano Banana 3 Sprite Sheet Prompt Contract

When generating a multi-frame sprite sheet from a character photo or reference turnaround, lock **camera, ground baseline, scale, gutter, and alpha**:

```text
Create a 2D game sprite sheet of this exact character on a 100% pure transparent background (true alpha channel, zero drop shadow, zero floor plane, zero grid lines).
Layout: 2 rows × 4 columns (8 equal square cells), strictly orthographic side-view facing right, locked camera height, identical character head-to-foot height across all 8 cells, minimum 8% transparent padding inside every cell border so limbs and weapons never clip or bleed across cells.
Consistent ground baseline: supporting foot always lands at the exact same horizontal Y line in every cell.
Row 1 (Walk Cycle, 4 frames): Contact Left -> Passing Left -> Contact Right -> Passing Right (seamless loop).
Row 2 (Melee Attack, 4 frames): Anticipation Wind-up -> Active Slash Peak -> Follow-Through -> Recovery to Idle.
Preserve exact costume colors, hair silhouette, weapon length, and crisp clean pixel/cel outline edges.
```

> **Tip**: If your character carries glowing weapons or magic VFX, leverage Nano Banana 3's **multi-layer split** to place the solid character silhouette on Layer 1 and translucent VFX/trails on Layer 2 so your engine can render additive glow without washing out dark armor.

---

## Step 2 — Foot-Root Anchor Locking (Kill Floating Feet Forever)

**NEVER normalize or center frames by their cropped opaque bounding box.**

1. Slice the sheet into uniform `W × H` source cells (`source_canvas`).
2. For each frame `i`, detect the bottom-most solid supporting-foot pixel (`foot_x`, `foot_y`) inside the torso horizontal band (ignoring floating capes, hair tips, or downward weapon arcs).
3. Lock every frame to a single shared `ground_y` baseline and compute the explicit pivot offset relative to the trimmed frame box `(trim_x, trim_y, trim_w, trim_h)`:

```ts
// Normalized pivot for Phaser 3 / PixiJS / TexturePacker JSON Hash
const pivot = {
  x: (footX - trimX) / trimW,
  y: (footY - trimY) / trimH,
};
```

4. Validate scale stability: measure head-to-foot height across Idle/Walk frames; if any frame drifts by `> 4%`, uniformly scale around `(footX, footY)` before packing.

---

## Step 3 — Premultiplied-Alpha Downscale & 4-Background Edge Audit

Nano Banana 3 outputs up to **4K–8K** crisp transparent art, whereas 2D engines run best at `64–256 px` per frame (or power-of-two atlases `1024×1024` / `2048×2048`).

- **Premultiply before resizing (Mandatory)**:
  1. Convert linear/sRGB pixels: `R' = R * A`, `G' = G * A`, `B' = B * A`.
  2. Resize with Lanczos/Bicubic (or Nearest Neighbor for strict pixel art).
  3. Unpremultiply (`R = R' / A` where `A > 0`, else `0`) if exporting straight-alpha PNGs — or keep premultiplied and set `premultipliedAlpha: true` in WebGL/Phaser/Godot.
- **2 px Extrude / Transparent Gutter**: Pack frames with `padding >= 2 px` (and `extrude = 1 px` for tilesets) so WebGL linear filtering never samples neighbor frame pixels.
- **4-Background Edge Audit**: Before shipping, preview frames at `1.0x` and `0.25x` playback on **4 backgrounds**: Pure Black `#000000`, Pure White `#FFFFFF`, Neutral Checkerboard, and your real Game Arena. Zero dark halo, zero white halo, zero clipped weapon tip.

---

## Step 4 — Non-Linear Combat Timing + Hit-Stop Manifest

Do **not** hardcode uniform FPS (`frameRate: 12`) for attacks or jumps. Store explicit per-frame durations (`duration_ms`) and gameplay event hooks directly alongside your atlas JSON:

```json
{
  "meta": {
    "image": "hero-nb3-atlas.png",
    "alpha_mode": "straight",
    "source_model": "nano-banana-3",
    "ground_baseline_px": 228
  },
  "animations": {
    "walk": {
      "loop": true,
      "frames": [
        { "frame": "walk_0", "duration_ms": 110, "events": ["footstep_l"] },
        { "frame": "walk_1", "duration_ms": 95 },
        { "frame": "walk_2", "duration_ms": 110, "events": ["footstep_r"] },
        { "frame": "walk_3", "duration_ms": 95 }
      ]
    },
    "attack_slash": {
      "loop": false,
      "frames": [
        { "frame": "atk_0", "duration_ms": 115, "events": ["telegraph_start"] },
        { "frame": "atk_1", "duration_ms": 50,  "events": ["hitbox_on", "vfx_slash"], "hitstop_ms": 110 },
        { "frame": "atk_2", "duration_ms": 85,  "events": ["hitbox_off"] },
        { "frame": "atk_3", "duration_ms": 100, "events": ["cancel_window_open"] }
      ]
    }
  }
}
```

- **Combat timing invariant**: Keep total light-attack duration `<= 400 ms` (or `<= 1.9 s` for heavy ultimate combos), with `100–140 ms` hit-stop triggered ONLY on verified hitbox contact.

---

## Step 5 — Engine Loader Guardrails (Phaser 3 / Godot 4 / HTML5 Canvas)

- **Phaser 3**: Load via `this.load.atlas('hero', 'hero-nb3-atlas.png', 'hero-nb3-atlas.json')`, apply `sprite.setOrigin(frame.pivot.x, frame.pivot.y)` (or bake uniform canvas offsets so `origin(0.5, 1.0)` stays fixed at feet), and **prewarm** the texture on scene `create()` to eliminate first-swing WebGL upload hitching.
- **Godot 4**: Import as `SpriteFrames` / `AtlasTexture` with `Filter = Nearest` (pixel art) or `Linear + Premultiplied Alpha` (HD cel art), and keyframe `AnimationPlayer` tracks directly from `duration_ms` and `events`.
- **HTML5 Canvas2D**: Draw every frame anchored at `(entity.x - pivotX, entity.y - pivotY)` and pre-decode via `createImageBitmap(atlasBlob)` before entering the 60fps loop.

---

## Verification Checklist (Must Pass All 6)
- [ ] **Zero bounding-box foot jitter**: Toggle idle ↔ walk ↔ attack on a flat debug baseline line — supporting foot stays locked within `±1 px`.
- [ ] **Zero cell bleed**: Outer `2 px` border of every sliced source cell has `alpha == 0`.
- [ ] **4-background halo pass**: Clean edges on `#000`, `#FFF`, checkerboard, and real arena at `1.0x` and `0.25x`.
- [ ] **Hit-stop & hitbox sync**: `hitbox_on` fires on the exact peak swing frame (`atk_1`), never on wind-up.
- [ ] **Power-of-two atlas + prewarm**: Packed PNG `<= 2048×2048` and uploaded to GPU before first player input.
- [ ] **MIT reusable**: Prompt + atlas JSON + manifest checked into repo so regenerating a new skin never breaks animations.
