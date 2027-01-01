---
name: stick-it
description: Create cinematic 2D or true 3D stick-figure videos (MP4), looping GIFs, or stills/posters (PNG) for ANY scenario — action chases, sports, rallies, commercials, press conferences, explainers, comedy, or cinema tributes — from a plain natural-language prompt. Features ACES Filmic + SSAO + HDR Bloom + PMREM IBL, procedural FBM/Worley normal/roughness/AO PBR maps, real-world urban/vehicle/VFX archetypes, beat-mapped & sidechain-ducked audio, and an agile scene-by-scene visual-gap critic & separate merger.
---

# stick-it (v4.0 — Procedural PBR, ACES + SSAO + HDR Bloom, Real-World Assets & Agile Scene-by-Scene Visual-Gap Pipeline)

Turn **any** prompt into an **industry-grade, physically & visually verified 2D or 3D animation video (MP4), looping GIF, or PNG poster** — **zero bare boxes, zero barren desert cities, zero unchecked audio masking, and zero blind monolithic renders!**

## Mandatory 7-Stage Agile Production Pipeline (Read `docs/unreal-grade-pipeline.md`)

1. **Stage 0 — Hardware Probe & Audio Beat/Drop Analysis FIRST:**
   - Run `python scripts/hardware.py` to detect dual/single GPUs (NVIDIA/Intel/AMD/Metal), worker pool, and hardware encoders (`h264_nvenc` / `h264_qsv` / `h264_amf` / `libx264`).
   - Whenever user supplies music/voice audio (or a long soundtrack), run **`python scripts/audio_analyzer.py <audio> --mode beats --out beat_map.json`** FIRST so cuts, launches, jumps, and explosions lock to **measured BPM, `beatsSec`, and `majorDrops`** — never guess timings!
2. **Stage 1 — Agile Scene-by-Scene Architecture (NEVER Cram Multi-Location Movies into One Barren Strip!):**
   - For any multi-scene/multi-location video (`2+` scenes or `> 15s`), initialize an agile project:
     `python scripts/scene_pipeline.py init <project_dir> --title "..." [--fps 24|60] [--music <track>]`
   - Author **each scene as its own rich, self-contained local 3D stage centered near `(0, 0, 0)`** (`scenes/scene_01.json`, `scenes/scene_02.json`, ...) so 2048px shadow maps, SSAO, street architecture, and props have maximum visual density and zero cross-location bleed!
   - Single short clips (`≤ 15s`, single location) can render directly via `scripts/render_3d.py --strict-qa` (or `scripts/render.py` for 2D).
3. **Stage 2 — Industry PBR Materials, ACES + SSAO + HDR Bloom & Real-World Compound Assets:**
   - **Automatic PBR + Post-FX (`procedural_pbr.js` + `postfx3d.js`):** 3D stages automatically render with **PMREM HDR Sky/Studio IBL (`scene.environment`)**, **ACES Filmic Tone Mapping**, **Screen-Space Ambient Occlusion (SSAO)**, **Dual-Scale HDR Bloom**, **FXAA**, and seamless multi-octave FBM/Worley **`normalMap` + `roughnessMap` + `aoMap`** (`asphalt`, `brick_wall`, `sandstone`, `makrana_marble`, `plaster_stucco`, `cobblestone`, `concrete`, `wood_planks`, `brushed_metal`, `leather`, `grass`, `desert_earth`, `water_ripples`).
   - Keep the default post-processing for cinematic 3D scenes. Choose `surface` for featured props and environments so their procedural detail matches the material at the intended camera distance. Flat graphics, toon shading, and smooth glass can use their dedicated materials.
   - **NEVER fake glow with giant translucent spheres!** Use true HDR emissive intensities (`> 1.5`) so post-process HDR Bloom produces natural optical glow on headlights, beacons, lanterns, sparks, and LEDs.
   - **NEVER leave barren voids around roads/stages or use naked boxes as buildings/vehicles/bombs!**
     - Flank city/town streets immediately (`offsetZ = 10..16m`) with **`urban_street_corridor`** and **`building_facade`** (recessed shopfronts, awnings, signage, balconies, AC units, cornices), **`water_body`** (rippled reflective rivers/canals with stone banks), **`highway_jersey_barrier`**, **`tiered_canopy`**, **`shrub_cluster`**, and **`street_lamp`**.
     - Use real-world multi-part archetypes: **`motorcycle_cruiser`** (clearcoat tank, spoked wheels, brake rotor/caliper, beveled leather saddles, parabolic HDR headlamp), **`utility_suv`**, **`freight_semi_truck`**, **`wheeled_chassis`**, **`tactical_charge`** (dual C4 blocks, straps, twisted wires, live 7-segment LED timer), **`framed_opening`**, **`shelving_rack`**, **`bottle_lathe`**, and volumetric FBM-shader **`explosion_3d`** (with tumbling 3D debris & scorch crater).
4. **Stage 3 — Zero-Slide IK Locomotion, 6-DOF Mounted Riders & Single-Owner Props:**
   - Always use **`walk_ik`** / **`run_ik`** for walking/running actors, 6-DOF `autoOrient` + `autoBank` trajectories with `actor.mount` for vehicles/bikes, and **`props[].ownership[]`** for single-owner prop transfers (`world` → `actor.hand_r` → `trajectory`).
5. **Stage 4 — Render Scene-by-Scene & Actively Fix Every Visual/Audio Gap (`visual_critic.py` + `read_file`):**
   - Build & audit ONE scene at a time:
     `python scripts/scene_pipeline.py build-scene <project_dir> --scene-file scene_01.json --strict-qa`
   - **MANDATORY CLOSED-LOOP SELF-CORRECTION:** Read `renders/<scene_id>/qa_contact_sheet.png`, `hero_01..04.jpg`, and `scene_critique.json`!
     - For 3D scenes, check `renderQuality` in `qa_report_3d.json` for tone mapping, SSAO, and mapped material counts. Review the hero frames for legible surface detail, sensible reflections, and contact shadows.
     - If `visualCritic` reports empty lower-frame voids (`flatLowerVoidRatio > 0.62`), bare boxes, black start/end frames (`NEVER leave frame 0 or last frame pitch black!`), or if your own visual inspection spots ANY primitive/empty/clipping flaw — **edit that scene JSON to fill the visual gaps and re-run `build-scene` immediately** until `approved: true`!
6. **Stage 5 — Smart Audio Mixing with SFX Sidechain Ducking & Mix QA (`audio_mixer.py` + `audio_analyzer.py`):**
   - Keep **`duckMusicUnderSfx: true`** (default) alongside `duckMusicUnderDialogue: true` so explosions, engine revs, crashes, and sirens dynamically sidechain-duck the music stem and never get buried! Verify `audioAudit.ok == true` (`0` clipping, no unintended mid-scene silence, `sfxToMusicActiveDb >= -9.5 dB`).
7. **Stage 6 — Separate Dedicated Merge Step (`scene_pipeline.py merge`):**
   - Once `python scripts/scene_pipeline.py status <project_dir>` shows **every scene `APPROVED`**, run:
     `python scripts/scene_pipeline.py merge <project_dir>`
   - Visually inspect `final/qa_contact_sheet.png`, `final/poster.jpg`, and `final/production_report.json` before delivering!
