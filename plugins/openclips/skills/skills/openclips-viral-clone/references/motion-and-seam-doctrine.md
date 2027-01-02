# Motion Doctrine, Seam Craft & Pixel-Accurate Reference Reconstruction

Load this reference during Steps 3 and 4 of `openclips-viral-clone` whenever cloning motion graphics, SaaS UI demos, kinetic typography, or hybrid HTML/video overlays.

## 1. The Vector Law (Continuous Camera Feel Across Cuts)

First decide what the viewer is following. Match the subject's action where two shots belong together. A new idea can start with a clean cut. A comparison often needs a deliberate pause. Apply the following checks when a movement continues across scenes.

1. **Axis:** Keep X on X, Y on Y, and Z on Z across a cut; never trade axes mid-transition.
2. **Direction (including Z scale-sign):** Never mirror direction across a cut. On Z, growing scale = forward push and shrinking scale = pull back. Do not answer a receding exit with a grow-from-small entry.
3. **Matched Velocity:** Mirror eases across a cut (`power4.in` exit -> `power4.out` entry over matched distance and duration) so incoming velocity picks up where outgoing velocity left off.
4. **Cut Mid-Motion:** Place the seam while both sides are moving—settling to zero velocity before a cut creates a dead beat.
5. **One Dominant Film Current:** Pick one default directional current (e.g., LEFT for "next beat") and reserve vertical or Z-axis moves for meaning (UP = conclusion/elevation, Z-forward = diving into proof, Z-back = big reveal arrival).
6. **Perform, Never Wobble:** Ban aimless idle bobbing/floating between beats. Hold with purposeful stillness before a climax or keep a gentle directional drift toward the next camera station (`kit/camera_rig.js`).

## 2. Seam Render Hygiene (Zero White-Flash Guard)

- **Opaque stage ground:** Always paint the root canvas (`#root { background: var(--canvas-deep, var(--canvas, #09090B)); }`) so crossfades, opacity dips, or zoom-through seams never flash white on dark films. Verified automatically at `$0` by `core/seam_gate.py` during `plan check` and `render verify` (checks `seam_transparent_root`, `seam_dead_gap`, `seam_vector_law`, `seam_overlay_collision`, `seam_external_load`, `seam_nondeterministic_js`, `seam_idle_wobble`, `seam_per_frame_noise`, `seam_machine_font`).
- **Initialize states before timelines:** Always initialize hidden/starting transforms with `OpenClipsTimeline.set(...)` or `gsap.set(...)` before `fromTo(..., { immediateRender: false })` to eliminate 1-frame cut flashes.
- **Exact frame math:** Compute beat/cut timestamps as `floor(frame / fps × 1000000) / 1000000` (e.g., frame 83 at 30 fps = `2.766666`, not `2.767` which lands 1 frame late).
- **Hard switches vs tweens:** If the reference pops an element onto screen in 1 frame, use an instant `.set()`—tween only elements that visibly move across multiple frames in the reference.

## 3. Absolute-Target Iteration Protocol

When refining against the reference via `render` (`action: snapshot`, `inspect: {at_s, range_s, zoom, against_ref, review}`):

1. **Correct one axis at a time** (timing -> layout/position -> typography size/weight -> color/backdrop -> easing/blur) and freeze every axis that already matches.
2. **Always state absolute targets, never relative nudges:**
   - Avoid: `"make the title a bit bigger and move it up slightly"`
   - Use: `"set headline font-size: 76px, letter-spacing: -0.02em, top: 18%, color: #F5F2EB, ease: power3.out over 0.34s"`
3. **Measure text from ink, not by eye:** Confirm the estimated caption band against frames and use the measured ink height as a starting point, then adjust `letter-spacing` and weight (bundled `kit/fonts/` only, minimum `30 px` phone legibility).
4. **Captions switch on exact visual events:** Use ASR (`Scribe`) for verbatim words, and align caption appearance and disappearance to visually verified pixel switches (or exact word boundaries cleanly `>= 0.20s` away from hard cuts per `video_verify.py`).
5. **Save the reusable choice.** Use `style` with `action: patch` to save supported timing fields under `manner_patch` and the motion direction in the Playbook. For instance, keep an amount pinned while its rows appear, clear the rows together and bring the matched result under it. Preserve the order and relative placement on a new topic. Leave the original footage and text out. Verify the timing on rendered frames.

## 4. Seek-Safe HTML/CSS/SVG Recipes (Deterministic in HyperFrames)

All effects must be purely seek-driven (no `requestAnimationFrame` drift) and never layer full-frame per-frame noise that bloats bitrate (`> 2.5 MB/s`):

- **Sweeping fill across letters:** Stack two copies of the word; tween the lit top copy's `clip-path: inset(0 100% 0 0)` -> `inset(0 0 0 0)` over the measured duration and direction.
- **Gradient typography:** `background: linear-gradient(<deg>, <c1>, <c2>); -webkit-background-clip: text; color: transparent;`.
- **Glass refraction type over footage:** Duplicate the shot inside an SVG `<clipPath>` containing `<text>`, apply `<feTurbulence baseFrequency="0.02" seed="7">` -> `<feDisplacementMap scale="48">`, add a `2px` dark stroke + light top rim, and group inside the shot's camera transform.
- **Outline display type:** `-webkit-text-stroke: <measured_px> <hex>; color: transparent;`.
- **Contact cuts.** Mark the first frame of real contact. Hold that pose through the cue, then cut to the consequence before the hand recoils. If an outgoing insert ends sooner, hold its final frame until it is covered so the next source shot cannot leak through.
- **Readable comparisons.** Keep the two values on screen together while the difference is spoken. Settle the backing plate before revealing text. Move a whole amount and its unit as one object. Keep masks, motion blur and trails off the evidence.
- **Behind-subject depth typography:** Stack `background footage < display text < adapters/matte.py foreground cutout` so headlines tuck naturally behind a presenter's head/shoulders.
- **Curves instead of guessed eases:** `telemetry.movement[].keys` go into `OpenClipsMoves.through(points, {curve: keys})`, and `orbit`, `flight` and `rows` of `vendor/moves.js` give a Three.js or canvas scene ways without a stop.
- **3D continuous virtual camera:** Use `kit/camera_rig.js` (`OpenClipsCameraRig.attach`) for Van Wijk–Nuij logarithmic zoom (`0.4x` overview <-> `2.2x` macro dive) with C1-continuous velocity instead of stop-and-go linear tweens.
