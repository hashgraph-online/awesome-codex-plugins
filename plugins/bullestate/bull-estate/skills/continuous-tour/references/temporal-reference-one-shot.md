# Temporal Reference Mapping — long cinematic one-shot

Version 1.60 | 2026-12-01

## Workflow
1. Complete and inspect a silent or scored Blender preview of one continuous physical path. Confirm all visible openings, actual room sequence, motion contrast, lighting continuity, final overhead framing. Use the latest approved source revision, not an obsolete camera test. A preview is a motion/geometry authority, not the photographic look.
2. Extract geometry-matched anchors from the actual render at difficult compositions. Reuse approved photoreal room-specific references; obtain new matching views when necessary. Assign each input a role: geometry, materials/identity, motion, or final composition. Show the ordered set before generation if not already approved. Incompatible material references must not override source geometry. Keep the original floor plan and building-core void authoritative.
3. Build a temporal reference map from source-camera visibility, not an arbitrary equal split. Overlap neighboring room ranges only during genuine shared sightlines or crossings. Reuse room IDs for returns. Explicitly specify no camera reset or forced match to a still's viewpoint. For audio-driven direction, use the analyzed original cue times and add the exact original soundtrack after generation. A prompt timecode is guidance, not a deterministic temporal mask.
4. Query live model parameters and estimates. For the controlled comparison choose reference mode in both; Seedance edit mode is a separate preservation-first alternative, not directly equivalent to MAGI reference mode. Check media duration limits (including measured audio/video container duration), ordering and exact reference syntax. Avoid combining literal first/end frames with arrays unless supported. Confirm total spend fits budget; if resolutions differ, disclose that comparison confound. No additional paid attempts without authorization.
5. On completion, attach the same source music at zero offset, preserve raw silent takes. Review actual durations/FPS, same-time architecture and furnishings, view continuity on returns, speed and angular motion, alignment with audio, final overhead and lighting. Inspect sampled frames plus playback, especially around thresholds and final acceleration. Use a common display resolution if helpful, but distinguish scaling from detail. Do not label a winner from job completion alone.

## Pilot example — reference order and local relevance
The source video was the scored R18 Blender one-shot (30 s); the generated output is silent until the score is attached separately.

| Image | Local relevance (seconds) | Role |
|---|---|---|
| 1 | 0–3.5, 8.6–12.1 when visible, 15.6–18.6 | living room identity |
| 2 | same as 1 | alternate living room angle |
| 3 | 2.6–12.1 when visible | kitchen finishes |
| 4 | 5.1–8.6 | exact island-dolly composition, geometry only (Blender extract) |
| 5 | 8.6–18.6 when visible, primary 12.1–15.6 | west terrace |
| 6 | 18.6–23.1 | corridor |
| 7 | 22.6–28.65 when visible | east terrace |
| 8 | 27.6–30 | exact overhead geometry (Blender extract) |

## Prompt template used in the completed A/B (condensed reusable version)
Use the exact reference tokens reported by the current model. The original test used longer wording with the same beats below.

```text
Create a 30-second photoreal luxury real estate commercial as ONE SINGLE CONTINUOUS CINEMATIC CAMERA SHOT.
@Video1 is the master reference for architectural geometry, persistent layout, camera path, framing, timing, speed ramps and synchronization to the existing score. The images are TIME-CODED LOCAL VISUAL REFERENCES for one persistent apartment. Reference changes are NOT cuts. Source motion wins over still-image viewpoint; offscreen rooms never change.
00:00–02.6 | @Image1 @Image2 | exceptionally slow living hero dolly; exact furniture and openings.
02.6–05.1 | @Image1 @Image2 @Image3 | explosive physical travel to kitchen; anticipatory pan and deceleration.
05.1–08.6 | @Image3 @Image4 | slow countertop-height dolly along island; Image4 geometry, Image3 photographic materials; tactile stone and oak.
08.6–12.1 | @Image3 @Image1 @Image2 @Image5 | rise and sweep to first terrace through real open slider.
12.1–15.6 | @Image5 | near-floating terrace reveal during quieter breakdown; slow.
15.6–18.6 | @Image5 @Image1 @Image2 | rapid return through unchanged living room.
18.6–23.1 | @Image6, @Image7 as visible after 22.6 | rapid corridor flight, brief deceleration and anticipatory glances into existing doorways.
23.1–27.6 | @Image7 | slow second terrace reveal; stable sunlight and shadows.
27.6–28.65 | @Image7 @Image8 | one-second rocket rise around measured final accent candidate 28.12; smoothly rotate to centered vertical overhead. Roof cutaway without lighting pop.
28.65–30 | @Image8 | full accurate apartment footprint, both terraces and central void; stable top view. If requested, resolve into clean Blender plan appearance without a camera cut or dissolve.
Look: warm contemporary Mediterranean luxury, ivory plaster, oak, pale limestone, cream linen, cognac accents, charcoal aluminium, realistic glass/foliage, illustrative local hills. Same light and furniture throughout. Physical dolly, parallax, height changes and extreme speed contrast; no digital zoom as movement substitute. No cuts, dissolves, teleportation, camera resets, morphing layout, invented openings, moving furniture, wall intersections, popping shadows, people, text, logos or watermarks. Silent output; original music added later.
```

For MAGI-2 convert `@ImageN` to `@image_N`; describe the supplied 30-second Blender video instead of assuming a video token. For Seedance 2.5 set `extras.omni_reference_task_type: reference`, ordered `image_urls`, `video_urls`, 30 s, 16:9, `extras.generate_audio:false`. MAGI-2 same arrays, 30 s, 16:9 and audio off, no Seedance-specific extras. This compares reference-to-video, not deterministic source editing.

## Completed pilot A/B, not a quality verdict
- Seedance 2.5 native draft 480p: estimate 668, actual 621 credits; approximately 2 m 30 s submission to completion. Scored output 854×480, 30.024 s.
- MAGI-2 1080p only: 480 credits; approximately 9 m 58 s. Scored output 1920×1080, 30.024 s.
- Audio attachment 2 credits each, using the same analyzed score. Both scored results shown together. Total actual generation cost 1101 credits, audio attachment 4. One run per model, different resolution, no verified winner, no proof that TRM forces correct timing or geometry. Compare structure 25%, continuity 20%, camera/speed 20%, realism 15%, musical alignment 10%, final overhead 10% as a proposed rubric, not measured scores.
- The Seedance native 1080p finalize quote was 3583 additional credits with only 2817 available, so no native finalization was submitted. An ordinary `scale_video` job instead produced a 1920×1080 export of the scored draft for 2 credits (duration 30.037 s), explicitly labeled as resized, not native. Check a fresh quote and eligibility for any future native finalize; do not infer pricing from this test.

## Acceptance gates and next improvements
- Compare source vs generated at corresponding timecodes and room revisits. Inspect actual output, not merely model prompt/metadata. Verify final overhead with plan, central void, every balcony and roof treatment. Check motion continuity and lighting around any reported lighting pop and the final acceleration. If long reference generations drift, prefer source-video edit where supported, tested hybrid extend with clean boundary + next geometry and room anchors, or deterministic Blender fallback. Keep the approved original assets.
- TRM automation from sampled camera frustum/visibility and room IDs is a proposed future improvement, not an available verified tool. Likewise full swept-camera collision checks, native beat analysis endpoint, render-boundary lighting diagnostics and automated A/B scoring remain development tasks. The current workflow can implement the mapping in prompt and run analysis/Blender scripts in the existing hosted worker.
