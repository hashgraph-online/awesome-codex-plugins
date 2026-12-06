# Continuous tour: Interactive measurements and furniture fit

Moved word for word from `continuous-tour/SKILL.md` (runbook V1.61). Which rule wins, and where every version lives: the SKILL.md section "How this skill is organised".

## Interactive measurements and furniture fit

Use the exported model's verified units and world-space geometry. Pick the closest visible surface under each endpoint in the active projection. Display the straight-line distance, units, and endpoints. For clear width or wall length, select endpoints at equal height. Use model distances as estimates and verify site dimensions before a purchase. For fit decisions record static clearances, explicit chair pull-out assumptions, and appliance-specific hinge, door travel and installation envelopes when available. Record unresolved plan and site checks.
For a suspected corner collision, intersect both evaluated meshes with horizontal planes at several shared interior heights. Measure the common interior area and verify that refining numerical sampling gives consistent results. Record the tested revision, object pair, elevation datum and areas. Positive shared area at multiple heights supports a penetration finding. Confirm the intended joint from the cabinetry drawing before trimming either object, then recheck sections and continuity.
When a kitchen sheet delegates cabinetry to the supplier, keep the joint unresolved until a detail identifies it. Continue independent clearance checks. For chair pull-out, test the swept envelope of seat, back and legs against surrounding furniture and walls, record the travel assumption and distinguish chair movement from occupied passage.

For room presets, inspect images from the actual viewer. Pair sampled obstruction distances with a check that the intended fixture or space is readable. If changing a preset, check the same aspect ratio before and after. Keep model-specific targets scoped to the model revision and record whether the adjustment lives in the viewer or the exported camera.

For a linearly interpolated camera moving through static geometry, compute nearest mesh-surface distance at each translation key. Subtract half the largest adjacent travel distance from the minimum observed clearance for a conservative continuous-path bound. Check framing separately at the delivery aspect ratio. For animated obstacles or nonlinear paths use a suitable swept or adaptively bounded test.

For a visible seam, identify the shot and frame, probe the evaluated surfaces, then compare a baseline with a temporary variant at the same camera, light and render settings. Test upholstery fit separately from architectural junctions. Record proposed design margins, the actual renderer tested, and whether the change was committed.

For a continuous walkthrough, trace one camera path through actual open portions of doors and sliders. Check near-camera clearance throughout turns, choose the exterior destination explicitly and review the entrance, room reveals, corridor and exit in the playable clip before designing stills.

For a room reveal, choose the camera position together with the focal length. Inspect a held wide frame for the full counter runs, appliances, furnishings and foreground occlusion. Check door leaves against their jambs and the room side. Record a requested swing as a visualization assumption until verified against the door schedule, particularly for protected rooms.

When the walkthrough ends in a floor plan, lift the camera from the actual end position, clear the building before moving over it, and align the overhead camera to the plan's orientation. Derive the schematic from the model, anchor localized room names inside their spaces, distinguish outdoor areas, and hold the card long enough to read. Inspect an ascent frame and the fully composited last card at delivery size. Preserve the original model.

For a furnished marketing plan, take furniture footprints and placement from the approved scene. Make the beds, pillows, seating, dining chairs and kitchen fixtures recognizable from above. Separate exterior decking, wet areas and interior floors visually, and place localized room labels away from key furniture. Record finishes, plants and accessories introduced for illustration. Check the standalone art and a rendered video frame at playback size.

For a requested interior upgrade, trial a coordinated material palette and a few distinctive furniture silhouettes in the actual Blender scene. Keep furnishings anchored to the plan, review the living and kitchen compositions from the tour, and identify illustrative finishes. Carry approved design cues into the GPT references used alongside the Blender tour in Seedance.

After styling changes, render the current tour first. Decode the exact MP4 intended as the motion reference and extract room frames from it. Record its asset ID, frame rate, one-based frame numbers and timestamps (frame minus one divided by fps). Check the extracted views and use each full frame as the composition reference for its GPT image. Carry the same palette, furnishings, exterior setting and time of day across rooms. Keep illustrative surroundings distinct from verified site views. Supply the resulting images together with the matching source clip to Seedance.

When choosing the first GPT look frame, compare window corners, ceiling junctions, furniture silhouettes and rug boundaries side by side with the decoded tour frame. Record composition drift and which view is illustrative. Reuse the selected look for material and light continuity while retaining each next room frame as the geometric reference.

For a reference-led redesign, inspect a photograph of a completed room, identify the project and photographer, and supply the selected photo as a style input alongside the actual tour frame as the geometry input. Track newly proposed furniture, lighting and finishes across adjacent views before using the design for video.

For adjacent tour frames, inherit visible shared furniture and lighting from the selected look frame. Check the transition at door jambs, glazing and tabletops against both decoded views before dispatching to video generation.

For a continuous walkthrough, inspect connecting spaces as well as featured rooms. When a corridor changes the sightline between rooms, use a decoded frame from that part of the tour as its design reference. Compare near and far jambs and visible objects in the adjoining room against that frame before using the still for video. Keep the exterior backdrop confined to openings through which it would actually be visible.

Review a styled frame against its decoded source at the same timestamp and examine the surrounding camera motion. Record remaining framing offsets before synthesis. For zero-credit work, use local decoding or existing frames. Treat hosted media utilities, including frame extraction, as potentially billable unless a zero price is confirmed.

If an architectural opening or a foreground furniture edge drifts in a styled still, compare corresponding corners at the decoded video resolution. Register the still locally when feasible, then check nearby straight edges and silhouettes for distortion. Replace the preview reference only after reviewing the aligned still. Record still alignment separately from generated-motion review.

When a user attaches a design frame, use a supported attachment importer. If an additional service must receive the file, obtain consent for that transfer. Import its returned URL into Bull Estate and verify the saved asset. For a timed Blender edit, pass the trimmed video and the design still as separate references and specify where the still occurs in the shot. In Review mode, report the quote and user action separately from submission, charges, completion and visual inspection.

For tours beyond the source-video limit, split on an exact source frame, retain chronological ranges, and follow the mandatory 1.34 sequential literal-frame continuity checklist; shared room references alone are insufficient. Give time cues relative to each clip. Preserve a labeled furnished plan as an original editorial element. Inspect both sides of each join, the overhead orientation, label legibility and total duration after assembly.

Compare long manufactured edges along their full lengths before using a registered still. Corner agreement alone can hide bowed jambs or refrigerator sides. If a local warp introduces curvature, revert to the unwarped design image, use the source video for geometry and record residual differences in framing. Track which video requests use each reference revision.

Review the assembled export itself. Compare a design anchor, frames immediately around each expected join, and the final furnished plan. Record observed changes in framing separately from confirmed discontinuities in motion.
