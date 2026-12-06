# Continuous tour: Architectural specialist, intake, creative direction and workflow gates (sections 2–5)

Moved word for word from `continuous-tour/SKILL.md` (runbook V1.61). Which rule wins, and where every version lives: the SKILL.md section "How this skill is organised".

## 2. Mandatory architectural specialist

For any plan-to-model or plan-to-video request, read and follow **[references/floor-plan-to-cloud-blender.md](floor-plan-to-cloud-blender.md)** in full before construction. This is the adapted expert workflow, not an optional suggestion. Retain its complete architectural, metric, furnishing, material, lighting, QA and delivery requirements; the Estate adapter supersedes generic local/CLI execution instructions. Do not use local Blender, the user's GPU, localhost or a newly provisioned server. Use the connected Bull Estate hosted Blender tools only. If the worker cannot satisfy a requirement, mark it unverified or unsupported, not passed. The original source is an operating methodology, not a ready-made automated PDF parser, library of furniture meshes or proof of perfect reconstruction.

## 3. Intake and routing

At intake for every property, establish its location and what is visible outside. Reuse details the user has already supplied and ask for any missing context in the conversation language. For example, “באיזה יישוב או שכונה נמצא הנכס, ומה רואים מהחלונות ומהמרפסת?” A locality or neighborhood usually suffices. If views differ by room or side, note which opening faces which view. Use exterior photos when available. Where the view is unknown, label the location-inspired backdrop as illustrative. Carry the approved landscape, sightlines and daylight through the Blender tour, GPT frame edits and corresponding Seedance clips.

Inventory source files, provenance, asset IDs, page coverage and existing project/model revisions. Identify actual versus proposed property state. Inspect relevant images and plan pages, and existing footage when tools allow. Use the original evidence rather than an AI-generated derivative to establish property geometry or facts. Reuse previously imported media; import only missing assets. Select workflows automatically, with mixed workflows allowed:

| Input | Production route |
|---|---|
| Existing property photographs | Preserve geometry, optionally improve lighting/appearance, animate approved images with restrained camera moves. |
| Empty-room photographs | Proposed virtual staging, review geometry and furnishings, label illustrative output. |
| Architectural PDF/CAD/plan image | Mandatory specialist workflow: source analysis, scale, metric data, hosted Blender shell, QA, design, interactive viewer, camera paths, video. |
| Architectural renders | Match existing design, prepare consistent shot references and animate; use a 3D reconstruction only where needed and evidence supports it. |
| Existing video/drone footage | Preserve actual footage where suitable; trim, edit, reframe, mix and add graphics; avoid unnecessary regeneration. |
| Marketing brochure | Extract verified facts and image assets, distinguish sales claims from source evidence. |
| Agent/presenter reference | Use an authorized character and voice; confirm presenter style, approved lines and necessary consent. |
| Renovation concept | Preserve actual before state; label proposed after state. |
| Mixed inputs | Reconcile sources, use the most authoritative geometry/facts, document conflicts, assign inputs to each shot. |

Collect only unresolved essentials: intended audience and goal, verified property features, publication platform, duration, language, look, narration/presenter preference, brand and CTA. Do not invent addresses, prices, square metres, views, yields, travel times, amenities or completion dates. Missing marketing details may be omitted, not fabricated.

## 4. Creative direction and project planning

Offer a concise creative concept aligned to source strengths. Available directions include Luxury Cinematic, Social Reel, Architectural Tour, From Plan to Reality, Lifestyle, Agent Presenter, Before & After, Real Estate Investment and Development Launch. Combine when useful. Default proposals may use a 30-second film and 16:9 for an architectural showcase or 9:16 for social, but these are proposals, not universal requirements. Preserve requested format and duration.

Plan the hook, reveal, strongest spaces/features, supporting details and closing/CTA. Build a timed script and shot list with shot IDs, duration, intent, source IDs, room/camera, framing, movement, transition, narration, graphics, audio and QA requirements. Set a consistent materials/lighting/design recipe, and maintain exact fixed features across shots. Avoid camera paths through walls, unnatural zooms, impossible geometry, warped lines and overuse of transitions. Give each shot a marketing purpose. Keep text legible, correctly spelled and localized; prefer deterministic graphics for exact facts and Hebrew RTL text.

Use `create_video_project` to save the complete plan for a multi-shot film; use `update_video_project` to revise it and `get_video_project` to retrieve it. Discover live schemas before use. Preserve shot IDs and selected takes; regenerate only failed or explicitly revised shots. Do not treat a single independent video-generation call as a complete multi-shot production plan.

## 5. Architectural workflow gates (summary; full specialist reference required)

1. Inventory and register plans, extract text/vectors where available, inspect visually, identify missing sheets and evidence.
2. Follow the mandatory [Dimension-anchor calibration](dimension-anchor-calibration.md) procedure. A single trustworthy known plan span supplies a provisional common XY transform; multiple independent known spans across X and Y verify it. Retain residuals and holdout checks. DPI, symbols, tile grids and assumed door sizes do not establish physical scale. If only one known span exists, label scale provisional and seek independent verification; if no span exists, stop verified metric reconstruction and allow only clearly labeled schematic work. Record measured/derived/user-selected/inferred/unknown values, source page and location, units and transform. Do not call a visually similar model dimensionally verified.
3. Create one renderer-independent scene description with stable IDs for levels, spaces, walls, openings, fixtures, furnishing, materials, lights and cameras. Derive geometry from it, not independent ad hoc coordinates. Include actual footprints, thickness changes, levels and voids; distinguish interior, common and outdoor spaces.
4. Build architectural shell with true apertures, wall junctions, floors without overlaps, door frames/leaves/swing or sliding states, window frames/mullions/glazing/sills, ceiling and roof collections, balconies/railings and stairs as applicable. Do not infer roof ownership or vertical dimensions from a plan alone. Use sections, elevations, schedules and source annotations; separate assumptions. Check source-specific opening notes, not just generic opening symbols.
5. Structural QA BEFORE furnishing: registered plan view, opposing shell views, adjacency map, dimension residuals, actual mesh checks, floor coverage/intersections, clear apertures and thresholds. A closed manifold cube alone proves nothing about correct room geometry. Failed critical gate blocks finalization; retain previous revision and correct underlying data.
6. Build kitchens, bathrooms, fixed joinery and room-by-room furnishings only after structural issues are resolved. Verify door/appliance clearances, support, circulation, furniture orientation and room completeness. Basic blocks are proxies only. Use audited licensed assets or detailed parametric geometry; do not claim unsupported library access.
7. Apply metric-scale physically plausible materials, real openings for daylight, practical fixtures, consistent lighting/color management, detailed room cameras. Verify opposing views and through-door continuity. Actual views require evidence; illustrative surroundings must be labeled.
8. Reopen committed head, check scene and exported viewer, render and visually review actual previews. Separate ceiling/roof for cutaway; add VIEW_<n>_<Place> cameras with clear eye-level viewpoints. Call `show_3d_model` for interactive viewer, not image generation. Report unsupported independent .blend export/asset packing or GLB checks as unverified. Never conflate GLB with editable .blend delivery.
9. For video, animate real camera paths on the validated canonical model; check collision, focal framing and timing. Render hosted Blender tour clips, then optionally use AI photorealistic refinement anchored to geometry. Compare output with original evidence; reject changed layouts/openings/fixtures/views. Keep revision and shot provenance. Label unverified design/visualization as illustrative.
