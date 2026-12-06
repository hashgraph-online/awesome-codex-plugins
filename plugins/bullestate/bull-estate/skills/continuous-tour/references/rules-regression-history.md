# Continuous tour: Regression tests and history (section 8, revisions 2–3, V0.6–V0.9)

Moved word for word from `continuous-tour/SKILL.md` (runbook V1.61). Which rule wins, and where every version lives: the SKILL.md section "How this skill is organised".

## 8. Regression tests and continuous improvement

Maintain regression cases with source identity, revision, tool result, expected/observed values, severity, correction and retest. Future tests should cover dimensioned vector PDFs, scanned plans, stepped walls, fixed/sliding windows, door swings, mixed floor levels, stairs/voids, separate roof/ceiling, room clearance, GLB fidelity and coherent final video. Use actual available tools and evidence before claiming a pass.


## Regression update — revision 2

A nonoverlapping polygon test is not an evaluated-mesh intersection test. Verify terrace thresholds and shared edges, actual open sliding-leaf passage, and the viewer export before passing the structural gate. Preserve source annotations and provisional scale separately.

## Regression update — revision 3

After source-space slab reconstruction, explicitly check shared edges and threshold elevation. Model sliding leaves on distinct tracks in a documented open state; verify the actual aperture with ray probes at several heights and lateral positions. A clear sample is not a full human clearance or swept-volume test. Check evaluated slab meshes rather than just data polygons. Classify wall intersection candidates as intentional junctions or redundant/invalid overlaps before claiming structural QA. Store corrections in canonical data with the geometry, including provisional swing interpretations. For Blender 5.2 Scene.ray_cast, supply distance as a keyword argument. Do not furnish or launch paid production while critical metric/source gates remain unresolved, unless the user explicitly accepts a separately labeled illustrative workflow consistent with the applicable gates.

## Regression update — V0.6: actual XY mesh calibration
The hosted pilot test now measures and transforms actual shell meshes, not just numbers in the property description. For production, use the canonical builder, real source anchors, independent Z values and separately verified components. Require evaluated world-space measurements at the exact anchor faces and a repeat of opening, threshold, floor and wall-junction tests after any calibration. A zero residual against the fit anchor is not independent evidence. Do not save synthetic tests to the head revision. Request the minimum missing real measurement, with explicit endpoints; do not repeatedly ask for the original plan if the user can provide a reliable span. See the dimension-anchor reference for test results and limits.

## V0.7 — Real PDF vector dimensions
Before asking for a manual measurement, extract PDF text with positions, vector strokes, dimension baselines and perpendicular endpoint ticks, then review them against the rendered original. The candidate extractor in `references/pdf-dimension-candidates.md` is a tested heuristic for orthogonal vector sheets (PyMuPDF), not a general automatic CAD or semantic parser. It may miss dimensions or include false positives. Confirm units, page, revision, axis, intended faces and endpoint identity visually; reject annotation heights or coincidental lines as XY anchors. Compare independent long X and Y spans and shorter room spans; do not assume the printed sheet scale still applies to a digitally resized PDF. Use the PDF-native geometry as the canonical rebuild source when available.

Validate the identities of both ray-hit objects before accepting any measured dimension. A scale factor cannot correct local tracing errors: fix them from the dimensioned vector source and rebuild dependent walls, openings and slabs, rather than stretching individual rooms. Do not mark the shell verified until residuals and topology are resolved. The furniture/plumbing sheet and roof sheet must be registered against the architectural sheet before their details are used. No local Blender.


## V0.9 — Vector-native architectural reconstruction
When original vector PDFs are available, inspect native paths with page coordinates, drawing layers and source identity before tracing any raster. See `references/pdf-layer-vectors.md` (tested linework extraction; not automatic wall recognition). Pair reviewed wall finish faces, align opening extents to their actual host, distinguish dimension ticks from walls, and record each source reference. Use one calibrated transform for each registered sheet. Build the shell from canonical source-space faces rather than globally rescaling an inaccurate traced mesh. For orthogonal geometry, combine wall solids using a shared occupancy grid and emit only boundary faces, or an equivalent verified union; maintain source wall IDs in data. Test actual mesh topology, opening clearances, adjacency, thresholds, and dimension residuals using valid expected wall-face locations, not just a union object name. Reprobe invalid hits; preserve prior revision and source evidence. Pilot revision 6 reduced nine measured room spans to a maximum residual of 0.474 cm; this is a limited test, not complete verification. Do not infer roof form or ceiling height from horizontal plan alone. Register roof and furnishing sheets next; unresolved openings, service-yard access and floor/rail details remain review-required.


## Multi-sheet design, roof, lighting and camera validation (V0.9)
Register each sheet independently using common architectural landmarks and printed dimensions; use roof datums as elevation evidence, not ceiling heights. Distinguish verified coordinates from manual visual placement. Keep a separate selectable roof collection. Use procedural furnishing only as staging unless asset and clearance QA passes. Verify actual evaluated furniture meshes against architecture, check full operating envelopes separately, inspect eye-level renders before calling a design complete. Check camera positions and paths against walls, doors and furniture, including intermediate frames. Use remote GPU draft renders to test camera movement; do not equate a queued or completed draft with a final marketing film.
