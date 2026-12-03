# First-frame contract regression — V1.56 (pilot)

## Observed facts
- Model: `video/seedance-2.5-flash`, source-video edit. The previous actual decoded tail was sent in `image_urls[0]` and cited as `@Image1`; no literal `image_url` was supplied. This followed the prior skill fallback, but did not hard-lock frame zero.
- 1→2: visible change in camera framing and newly appearing upper cabinet; 2→3 and 4→5: framing/appearance shifts; 3→4: closer visual match, not identical. These are visual observations, not pixel equality tests.
- 5→6: source overlap 74.2–75 s; visually closest head candidate at 0.458333 s. 6→7: candidate at 0.75 s; 7→8: candidate at 0.708333 s. Trimmed takes saved or prepared. These are candidate joints, not final playback passes.
- The standard model reports first/last-frame capability while Flash reports false; both provide separate literal-start image-to-video and source-video edit modes. The inspected live schema does not explicitly permit literal start combined with video references. Do not assume provider-native underlying features are exposed in Bull Estate.

## Test matrix (not completed)
1. Current soft-anchor edit with 0.5–1.0 s overlap, actual prior tail, measured source boundaries, scoped style refs.
2. Provider-native extension of prior output with source-motion guidance only if the exact supported input contract allows it; check actual output for source drift, timing, and seam.
3. Literal start/end bridge with standard Seedance 2.5 or another supported model, only for a bounded source-consistent interval; verify all intervening motion and geometry, not just endpoints. No unsourced free camera motion.
4. Prefer a single longer source edit where quality and provider duration permit; fewer joints, not proof of consistency.
5. Deterministic continuous Blender render remains fallback when architectural fidelity and exact continuous camera are mandatory and generative methods fail.

Track actual credit use, elapsed time, source coverage, architecture, lighting, object consistency, decoded boundary indices, chosen trim and playback result. Promote only a tested method. Do not promise that a skill installs a backend feature or autonomously resumes a closed chat.

## V1.57 experiment observations (2026-12-01)
- Shared literal endpoints: 2 × 15-second standard Seedance 2.5; 520 generation credits. User reported a conspicuous cut around 00:14; close stills are not sufficient.
- Pure extend: 15-second continuation, 310 credits. The first view closely resembled the kitchen tail, but the new living room had an invented full-height opening at the far wall, a different sofa/chair arrangement and an omitted TV/console view. The user described the correct view and rejected the take for geometry fidelity.
- Hybrid extension test: source tail 8.041667 s plus the next Blender segment 15 s, total 23.042 s; three source-aligned living-room references; 15 s continuation; estimated/reserved 424 credits. Do not declare success from submission; inspect the output and seam.
