# Frame-accurate continuity QA — V1.55

## Required evidence per seam

Store previous and next job IDs, accepted output URLs, source intervals and fps, actual decoded duration, actual prior tail and next head frame URLs, dense sample timestamps, chosen source and output cut times, comparison of camera pose/velocity, geometry, exposure and object identity, disposition (pending / sampled-compatible / verified / repair required), retry count, and cost. Only use `verified` when the actual assembled join has been checked with appropriate evidence. Pixel-identical means measured equality, not visual resemblance.

## Procedure

1. Inspect prior clip including its last second and mark the last clean frame before any defect. Map it to the real source motion, not merely an assumed duration. A decoded tail may be earlier than the requested end.
2. Prepare next source with a short shared interval (0.5–1.0 s when feasible; honor provider duration limit). Give the previous clean frame as a continuity reference with its local time; other stills are materials only. Do not request a blend toward any image.
3. Inspect next clip's beginning and tail. Extract dense actual boundary samples. Compare shared poses/landmarks and the movement vector over neighboring frames. If a matching pair is available, cut at that pose and retain only one version of redundant overlap. Where source motion is not equivalent, retry the smallest viable interval within authorization.
4. Literal start-frame generation is a distinct mode; do not assume it combines with source-video Edit. Discover capability live and only use it if the motion/geometry constraints are satisfied. A single duplicated frame cannot fix a subsequent jump.
5. Assemble accepted clips only, then verify all actual seams, duration, image quality and soundtrack. Use no crossfade as a disguise. If a seam cannot be verified, deliver only a clearly labeled review cut with the defect/limitation identified.

## Pilot evidence, 2026-12-01

The first five source intervals (0–75 s) had generated outputs. Sampled review of segment 5 showed travel from the living room into a small bedroom and back to the hallway; the actual tail was extracted at 14.666666 s. Segment 2 showed added upper kitchen cabinets inconsistent with the model, so it was not release-verified. Earlier joins had not yet been validated in an assembled cut. The next source overlap started at global 74.2 s. This is a proposed test, not a validated seam algorithm.

## Product requirement, not yet implemented

A durable production worker should automatically collect terminal provider events, run boundary-frame extraction, search candidate cut pairs and validate the actual assembled seam, update project state, continue eligible work, and expose the exact blocker if it cannot progress. Do not imply this skill deploys such a worker.
