# Fast First Model — pilot benchmark

Date: 2026-12-01. Pilot: a marketing PDF plan of a 5-room apartment, advertised at about 164 m² plus 89 m² of terraces. Do not reuse its coordinates or dimensions for another property.

## Observed timings (UTC, server timestamps)

| Event | Time | Result |
|---|---|---|
| Model created | 08:15:37.318 | Empty revision 0 |
| First shell attempt | 08:16:49.905–08:16:52.346 | 2.441 s; failed because an empty Blender scene had no world |
| Corrected shell operation | 08:17:40.255–08:17:45.264 | 5.009 s; revision 1 committed |
| First interactive viewer | After revision 1 | Viewer called; precise display timestamp not exposed |
| Furnishing and basic corrections | 08:20:50.592–08:20:57.053 | 6.461 s; revision 2 committed |
| Native PDF aspect correction | 08:22:21.885–08:22:26.312 | 4.427 s; revision 3 committed and shown |

Model-created to first committed shell: 127.946 seconds; model-created to furnished/calibrated revision 3: 408.994 seconds. These are elapsed server milestones, not compute totals, and include agent/user interaction gaps. Time from receipt of PDF to first actual viewer display was not recorded; the under-120-second end-to-end target remains unverified. No paid AI or GPU tour was performed in these stages.

## Regression evidence and limitations

- Workbench isometric views and two room views reviewed. No external buildings or terrain modeled. Actual terraces and their plan-indicated planters remain.
- A stretched chat preview produced provisional footprint estimates of 190.1 m² and 106.8 m². Native PDF render at 1024 × 683 exposed a vertical mapping distortion; the same plan's visible y-span was 530 pixels rather than 642 in the initial trace. Use the actual raster or native vectors first. Calibrated approximately 30.4 native pixels/m from independent labeled spans. Corrected rectangular slab footprint estimates: 163.2 m² apartment and 91.7 m² terraces. This is a sanity check, not surveyed/net area verification; remaining terrace discrepancy and exact door/window topology require QA. Height 2.75 m is assumed.
- Empty-scene initialization: create a world if `scene.world` is None before setting world properties; avoid a redundant retry. Keep first shell operations short and deterministic. For initial preview use separate floor/terrace collections and room view cameras; do not delay presentation for optional QA rendering.
- Before final rendering: complete opening/path collision checks, add remaining lived-in decor, ceiling/roof treatment as needed, review design, quote paid work, and then run the established tour workflow. No full photorealistic output, exterior continuity or release QA had been tested on the pilot at this stage.

## Follow-up: decor and continuous path QA (V1.50)

| Event | UTC start/end | Result |
|---|---|---|
| Decor, camera refinement, initial route | 08:26:49.506–08:26:57.441 | 7.935 s, R4, 105 s route; six sampled collision segments (armchairs and an erroneous hallway partition) |
| Corrected route and evaluated animation sampling | 08:27:45.919–08:27:52.443 | 6.524 s, R5; zero hits in the reported path and frame samples |

R5 committed 12 min 15.125 s after model creation. This is an elapsed milestone across conversation turns, not uninterrupted runtime. Free operation compute for R4–R5: 14.459 s. The model was shown at R5. Clearance test used a 75 mm XY buffer against axis-aligned obstacle bounds, sampled route segments and evaluated frames every three frames at 15 fps. It is a preliminary camera collision test, not a building-code, aperture-dimension, movement-quality or visual continuity certificate. Corrected the master bedroom camera and source-checked hallway partition; routed around armchairs. Two terrace views were still neutral; no external geometry. Ceiling/roof and cinematic playback still required preparation and review before the paid source render. No AI images or paid tour were generated in this round. Live estimates at the time: Flare high 16:9 with one source image 11 credits, two reference images 12 credits; 105 s 480p draft Blender render 81 credits. Estimates, not actual charges; always quote live.
