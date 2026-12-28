# Anime Mode: Anime Movies, Sakuga Action, and Cel-Shaded Shorts

Read this file whenever a brief asks for an anime clip, anime short film, sakuga fight or hit scene, anime opening, manga sequence brought to life, cel-shaded 3D anime avatar, or anime footage clean-up.

An anime shot works because of **a small number of strong drawings held for the right number of frames**—not smooth 30 fps tweening and not vague style adjectives. Count drawings and frames in `SPEC.md`, use the right lane for the user's computer, and inspect real frame strips before declaring a shot done.

## Ground Rules

- **Original characters and original worlds only.** Never imitate a named studio, copyrighted franchise, or living artist. Specify the craft instead: line weights, number of shading tones, palette hex codes, and key-light direction.
- **Voice consent is mandatory.** Clone only the user's own voice or a voice with explicit written permission. Never imitate a real actor.
- **Ask once before downloading any optional tool or model.** State the tool name, what it does in plain language, download size, OS fit, license, and whether anything costs money. Model checkpoints are often 6 to 40 GB.
- **Explicit yes before any paid cloud API.** State the cost first and run the smallest test cut before full length.
- **Be honest about what made each frame.** Record in `REPORT.md` what was drawn in code, what came from a 3D/VRM rig, what came from an external model, and any remaining flaw. Label AI-generated video where platforms require it.

## Step 0: Probe the Machine First and Offer Tailored Options (Mandatory)

Never guess what runs on the user's laptop or desktop, and never assume the user knows what VRAM, CUDA, or Apple Silicon MPS means. Run the cross-platform probe first:

```bash
python3 <this skill's folder>/scripts/anime_probe.py
```

Explain the result in plain language before building or installing anything:

1. **What works right now with zero extra installs (macOS, Windows, Linux, no GPU needed):**
   - `anime/sakuga.js` (deterministic 24 fps timing, impact frames, smears, focus lines, hit-freeze camera shake, ground-slam smoke & debris, wind ribbons, blade slashes)
   - Character Kit (`cel-shaded` skin, 15 poses, walk/run/talk cycles, lip sync) + 82 art forms (`cel-shaded`, `retro-anime`, `manga`, `chibi`, `toon-3d`)
   - HyperFrames + Three.js (`templates/threejs/vrm-stage.html` with `@pixiv/three-vrm` for 3D cel-shaded anime heroes) + Blender headless
2. **Optional tools that fit THIS computer:** list only the relevant tools from `anime_probe.py` for the user's brief (for example: `three-vrm` for a 3D hero, `ACE-Step 1.5` for an anime opening song, `GPT-SoVITS` for dialogue, `ComfyUI` / `ControlNet` / `Wan2.2` / `AniSora` / `See-through` / `Video2X` / `RIFE` on machines that support them), along with size, license, and whether it is free.
3. **Ask the user:** *"Want to start immediately with the built-in zero-GPU anime kit, or should I install any of these optional tools for your `<OS / GPU>`?"*

Exact OS-specific install commands for macOS, Windows (PowerShell and Git Bash), and Linux are in `references/anime-tools.md`, or run `python3 <skill>/scripts/anime_probe.py --tool <id>`.

## The 9-Stage Studio Order (With 3 Cheap Approval Gates)

Never jump straight to full motion or colour before locking blocking. Fixing a bad pose takes one minute in line art and an hour after rendering.

| Stage | Deliverable | Default Built-In Route | Optional External Department |
|---|---|---|---|
| 1. Premise | 1 sentence with conflict: who wants what, what stops them | `SPEC.md` | — |
| 2. Script & Cast | Timed lines + 6-line locked Character Model Sheet per hero | `SPEC.md` + `scripts/character_sheet.py` | `Shuohao Skills`, `AI Anime Series` (NC) |
| 3. Shot List | Table: shot #, frames & seconds, shot size, camera, new story beat | `SPEC.md` | `DirectorSKILL` |
| **GATE 1** | **Pause and show the user the shot list and model sheet** | Wait for user OK | — |
| 4. Layout & Key Pencils | First, extreme, and settle poses per shot in clean line only | HyperFrames canvas / Character Kit / Blender layout | `ControlNet`, `Claude Animation Base`, `mcp-for-blender` |
| **GATE 2** | **Pause and show key pose stills** | `contact_sheet.sh` | — |
| 5. Colour Script & Keys | 1 colour-script strip across all shots, then finished cel keys | `anime_check.py --color-script` | `ComfyUI`, `ControlNet`, `style2paints` (Win GUI) |
| **GATE 3** | **Pause and show the colour script** | Wait for user OK | — |
| 6. Motion | Shot moving to the exact frame table from Stage 3 | `anime/sakuga.js`, Character Kit, `vrm-stage.html`, Blender | `AniSora`, `Wan2.2`, `See-through`, `Claude Animation Base` |
| 7. Impact VFX & Clean-Up | Smears, impact frames, hit-freeze, debris; then selective upscale/smooth | `anime/sakuga.js` + `scripts/anime_prep.py` | `Sakuga VFX`, `Video2X`, `RIFE` |
| 8. Sound & Lip Sync | Voice recorded/generated FIRST, then 3-shape lips, SFX, BGM | `scripts/lipsync.py`, `scripts/sfx_synth.py`, `scripts/mix.py` | `GPT-SoVITS`, `ACE-Step 1.5` |
| 9. Edit, Verify & Fix | Beat-synced edit in HyperFrames, `anime_check.py`, `check_delivery.sh` | `finish.sh` + `anime_check.py` + 3 fix rounds | — |

Skip gates only when the user explicitly says "run straight through without stopping".

### The 6-Line Character Model Sheet

Write six fixed lines before shot 1 and reuse them verbatim in every prompt or rig spec:

1. **Age, height & silhouette build**
2. **Hair shape, silhouette spikes/locks & hex colour**
3. **Eye shape, iris colour & brow weight**
4. **Outfit top to bottom** (layered jacket, belt, footwear)
5. **One unmistakable asymmetric detail** (scratched clasp, torn scarf tail, cracked visor)
6. **Exact 5-colour palette** (base, hard shadow, accent, hair/outline tint, rim light)

Generate or draw front, three-quarter, and back views on a clean backdrop. Always derive later shots from this sheet—never chain shot 3 from shot 2, or features will drift.

## Frame-Counted Timing Grammar (24 fps Baseline)

Always work at `24 fps` for anime briefs unless the user asks for another rate, and write frame counts into `SPEC.md`:

| Action | Frame Cadence | Notes |
|---|---|---|
| Normal character acting | **On twos** (12 drawings/s, each held 2 frames) | Use `B2MAnime.onTwos(t, 24)` |
| Calm dialogue, quiet holds | **On threes** (8 drawings/s, body still, mouth moves) | Use `B2MAnime.onThrees(t, 24)` |
| Fast action bursts, camera pans, rain, debris | **On ones** (24 fps) briefly, then back to twos | Keeps pans crisp without plastic acting |
| Anticipation / wind-up before a hit | **6 to 10 frames** | Compress silhouette and slow into the peak |
| Motion smear | **1 frame** (2 frames maximum) | Tapered `drawSmearArc` bridging start to strike |
| Impact frame | **1 to 2 frames** | Pure two-value B&W or one hot accent (`drawImpactFrame`), never soft shading |
| Impact freeze (hitstop) | **4 to 8 frames** | Character frozen; ONLY the camera shakes (`cameraShake` on ones) |
| Follow-through & settle | **8 to 14+ frames** | Hair, scarf, coat hem, and debris settle last |
| Blink | **Close 2f, shut 2f, open 3f** | Deterministic per-character interval |
| Minimum readable shot | **>= 36 frames (1.5 s)** | Anything shorter feels accidental unless it is a rhythmic cut |

**Canonical 34-frame impact recipe (`B2MAnime.DEFAULT_HIT`):** wind-up `8f` -> smear `1f` -> impact flash `2f` -> hitstop freeze `6f` -> debris & settle `17f`.

## Line Hierarchy, Cel Colour, and Silhouette Discipline

- **Three line weights:** bold exterior silhouette outline, half-weight interior folds and features, thinnest (or zero) outline on distant buildings, clouds, and light beams.
- **Tinted ink:** darken each surface's fill hue for its outline instead of harsh `#000000` everywhere (reserve pure black for impact frames and manga panels).
- **Two tones + one accent per material:** flat base fill, one hard-edged shadow band tinted toward the ambient sky colour, and one crisp rim highlight. Keep soft gradients strictly for skies and optical bloom.
- **Single key-light continuity:** lock light direction per scene (e.g. upper-left rim) and never flip it across cuts.
- **160 px greyscale silhouette test:** shrink a hero frame to 160 px wide in greyscale (`anime_check.py --silhouette-at`). If the pose is unreadable at thumbnail scale, fix the staging before animating.

## Voice, Lip Sync, and Anime Sound Design

- **Voice comes before the mouth.** Record or generate lines first (`GPT-SoVITS` or user take), measure word timestamps, then drive mouths (`scripts/lipsync.py` or `three-vrm` presets).
- **Three-shape anime mouth:** closed (`rest` / `MBP`), half-open, wide-open—stepped on twos or threes, shut firmly on `M`, `B`, `P` and in every silent gap.
- **Layer the mix:** room tone -> cloth/footsteps -> sharp impact SFX -> voice -> music (`scripts/mix.py`).
- **Pre-hit silence gap:** drop music/ambience for **4 to 8 frames** right before a major impact so the strike hits twice as hard.
- **Beat math:** at `24 fps` and `120 BPM`, one musical beat equals exactly **12 frames** (0.5 s). Land major cuts and impact frames within 1 frame of the grid. Target `-14 LUFS` integrated, true peak `<= -1 dBTP`.

## Safe Post-Processing Order (Upscaling & Optional Smoothing)

If the user asks to upscale low-res renders (e.g. `Video2X`) or smooth mechanical shots (e.g. `RIFE`), enforce this exact order using `scripts/anime_prep.py`:

1. **Lock the picture first.** Upscaling amplifies bad anatomy and crawling lines.
2. **Split at every cut:** `python3 scripts/anime_prep.py split-shots cut.mp4 --cuts 2.0,4.5 --out-dir shots/`. Smoothing across a cut melts two scenes into ghosts.
3. **Extract unique drawings before processing:** `python3 scripts/anime_prep.py extract-drawings shots/shot-01.mp4 --drawings-fps 12 --out shots/shot-01-drawings.mp4`. Feeding doubled on-twos frames into RIFE creates uneven stutter.
4. **Upscale drawings** (e.g. Video2X `realesr-animevideov3` at 2x or 4x, then downscale cleanly to 1920x1080).
5. **Interpolate ONLY machines, pans, water, or smoke.** Leave character faces, punches, smears, and impact frames strictly on twos/ones.

## Verification & 3-Round Critique Loop

Run both the standard delivery gate and the anime verifier after every render:

```bash
python3 <this skill's folder>/scripts/anime_check.py final.mp4 \
  --expected-dps 12 --hit-frame 57 --silhouette-at 1.0,2.5,4.5 --color-script --out-dir anime-checks
bash <this skill's folder>/scripts/check_delivery.sh final.mp4 --seconds <N> --fps 24 --flash-ok <hit_sec>
```

Open every PNG in `anime-checks/` (`hit-strip-*.png`, `silhouette-*.png`, `color-script.png`) and inspect against this checklist:

- [ ] Frame 0 grabs attention immediately (no slow fade from black).
- [ ] Every key pose reads cleanly in the 160 px greyscale silhouette PNG.
- [ ] Character acting steps cleanly on twos/threes (not sliding evenly every frame).
- [ ] Every big hit shows wind-up -> 1f smear -> 1-2f stark impact frame -> hitstop shake -> settle in the 16-frame strip.
- [ ] Hero matches the 6-line model sheet in shot 1 and the final shot (hair, outfit, signature detail, 5 hex colours).
- [ ] Hands, props, and planted feet stay solid without sliding; static lines do not crawl.
- [ ] Key-light direction holds steady across cuts; mouth is closed during silence.
- [ ] Cuts and impacts land on the beat within 1 frame; `check_delivery.sh` prints `RESULT: PASS`.

List the three weakest flaws, fix the worst one, re-render, and inspect again (up to three rounds).

## Troubleshooting Matrix

| Symptom | Root Cause | Fix |
|---|---|---|
| Motion slides like a flat web app | Every frame interpolated linearly | Quantise acting with `onTwos(t, 24)`, add wind-up, uneven spacing, and hitstop |
| Feels like a slideshow | Prompts describe a still instead of motion | Specify start pose, end pose, direction, and exact frame count; raise model motion score |
| Character face/outfit drifts across shots | Chaining each shot from the previous shot | Always reference the original 6-line model sheet and turnaround image |
| Character melts during a 180-degree turn | Asking 2D/I2V to rotate too far in one cut | Cut mid-turn, or block/render the turn in `vrm-stage.html` or Blender |
| Ghosting/melting across edits after RIFE | Interpolated across a cut or impact frame | Run `anime_prep.py split-shots` first; never smooth impact frames or faces |
| Jerky move-stop stutter after RIFE | Doubled on-twos frames passed into RIFE | Run `anime_prep.py extract-drawings --drawings-fps 12` before smoothing |
| Plastic, blobby lines after upscaling | Over-aggressive 4x pass or noisy input | Clean source first, try 2x scale, compare 100% crops side by side |
| Muddy, grey shadows | Multiple soft lights or black-tinted shadows | Lock one key light and one hue-shifted hard shadow tone |
| Out-of-memory on local GPU model | Frame resolution or clip length too high | Halve resolution, shorten to <=5 s, switch to quantized/ComfyUI offload, or use built-in code route |
| Python dependency crashes between tools | Shared Python environment | Give every external ML repo its own isolated venv or conda environment |
| Flat voice acting | Monotone reference sample | Record/select a 3-10 s reference matching the target emotion |
| Strike feels weightless | Nothing pauses on contact | Add 4-8f pre-hit music drop, 1-2f B&W impact frame, 6f hitstop with camera shake only |
