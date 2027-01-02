# Bloodshot (Blood MetalRT)

Use **Bloodshot** (`bloodshot`, written in [Blood](https://github.com/anomalyco/blood)) as the fourth native render engine alongside HyperFrames, Three.js and Blender when a brief asks for:

- **Deterministic code-first procedural 3D path tracing** on Apple Silicon MetalRT (ceramics, glass, brushed metals, studio product turntables, procedural fluids, volumetric light) where every frame is a pure function `t_ns -> Frame`.
- **Straight-alpha transparent 3D overlays** (`VP9 WebM` or `ProRes 4444 .mov` via `--transparent`) layered over or beneath HyperFrames typography and UI beats.
- **Millisecond pre-render CPU & audio verification** (`--lint --json`) plus WCAG 2.3.1 photosensitivity, picture-health, and BS.1770-4 audio QA (`bloodshot qa --video final.mp4 --check-audio --json`).

## 1. Check availability

`scripts/doctor.sh` reports `bloodshot` and `blood` as optional tools. On macOS arm64 or Linux x86_64, install the standalone `bloodshot` CLI (no compiler required for built-in procedural scenes, JSON projects, or QA):

```bash
curl -fsSL https://anoma.ly/release/bloodshot/cli/stable/install | sh
```

To author or test custom `.blood` packages (starting from `templates/bloodshot/`), install the Blood toolchain (`v0.0.30+`) from `https://github.com/anomalyco/blood/releases`.

## 2. Pre-render verification before GPU rendering

Always run `--lint --json` before committing to a full 60 fps path-traced pass. The CPU verifier checks layout bounds, motion steps, clip violations, and synthesized 48 kHz audio loudness in milliseconds:

```bash
bloodshot demo celadon --lint --json --size 1920x1080 --fps 60
```

If `"clean": false`, read `"first_defect"` and fix the cue or canvas before rendering frames.

## 3. Render a beauty still, then the full shot or transparent plate

1. **Approve a still first** (`SPEC.md` look check):
   ```bash
   bloodshot demo celadon --set glaze=0.4 --size 1920x1080 --still still_f57.png --at f57
   ```
   Open `still_f57.png` and verify framing, specular highlights, and palette against `SPEC.md`.
2. **Render an opaque shot (`.mp4`) or a straight-alpha transparent 3D layer (`.webm` / `.mov`):**
   ```bash
   # Opaque 1080p60 MP4 shot
   bloodshot demo celadon --size 1920x1080 --fps 60 --to 4.0s -o shot_3d.mp4

   # Straight-alpha transparent VP9 WebM plate for compositing inside HyperFrames
   bloodshot demo celadon --size 1920x1080 --fps 60 --to 4.0s --transparent -o plate_3d.webm
   ```
3. **Zero-compiler JSON compositions (`bloodshot project`):**
   `bloodshot project validate scene.json --preflight` and `bloodshot project render scene.json -o cut.mp4` render multi-layer timelines, CoreText titles, camera moves, and linear EXR/ProRes/WebM composites without invoking the Blood compiler.

## 4. Starter `.blood` package (`templates/bloodshot/`)

Copy `templates/bloodshot/` (`package.blood`, `scene.blood`, `main.blood`, `scene_tests.blood`) into your workspace when computing frame-exact half-open beat windows (`[from_frame, to_frame)`) and 5% safe-margin boxes in Blood:

```bash
cd templates/bloodshot
blood check
blood test
blood lint
blood run
```

## 5. Delivery checks

Every Bloodshot or hybrid HyperFrames + Bloodshot video still finishes through the standard brief2mp4 pipeline:

1. `scripts/finish.sh` for exact duration and `-14 LUFS` / `<= -1.0 dBTP` audio mastering.
2. `scripts/check_delivery.sh final.mp4 --seconds <N>` (`RESULT: PASS`).
3. Optional hardware QA receipt: `bloodshot qa --video final.mp4 --check-audio --json` (WCAG 2.3.1 flash safety, frozen-frame detection, and loop-seam continuity).
