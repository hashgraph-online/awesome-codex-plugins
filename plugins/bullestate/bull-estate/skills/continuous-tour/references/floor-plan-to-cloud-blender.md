# Floor plan to cloud Blender

## Outcome and scope

Build an editable, metrically coherent property scene from its source plans, then furnish, shade, light and visually review it. Execute all Blender construction, asset inspection, rendering and saved-file verification on an explicitly identified remote worker. Never discover, launch or depend on the user's local Blender, local GPU, desktop plugin or localhost bridge.

A skill supplies operating instructions; it does not provision a server, implement a reconstruction service or guarantee perfection from incomplete plans. Report demonstrated quality and remaining uncertainty. A scene is complete only after structural, functional, portability and visual checks pass. Do not call a successful render a perfect model.

Communicate in the user’s language (Hebrew when requested). Use English for code, stable IDs and machine-readable fields. Follow the current property's instructions. This is a complete-model workflow; animation, video generation, public hosting and interactive-tour publication are separate requested deliverables.

## Intake and execution readiness

1. Identify the property and its existing state. Inventory original PDF/CAD/images, all floors, sections, elevations, dimensions, interior references and approved edits. Preserve originals and existing production scenes. Ask for the production/output location if not established.
2. Establish intended detail and design direction from supplied references and existing decisions. If no direction exists, ask one focused style question while progressing with source interpretation. Fully model the requested interior: public rooms, bedrooms, bathrooms, utility spaces and balconies; a furnished living room is not a furnished property.
3. Record missing information. Ask for location when exterior context matters; use a verified address/site photograph for actual views. Generic scenery must be labeled illustrative. Do not block internal geometry over unavailable exterior photography.
4. Inspect available remote tools or the supplied server connection before choosing an adapter. Distinguish a general render farm that accepts existing scenes from a worker that can run arbitrary Blender Python and construct scenes. A render-only endpoint cannot perform plan reconstruction.
5. Require an authorized remote execution path: SSH/container job, hosted Python worker or remote Blender tool with equivalent capabilities. Verify documented execution, upload, logs, status and artifact retrieval. If none exists, deliver a prepared job package and name the missing connection; never claim it ran or silently fall back to local Blender.
6. Ask approval for new paid compute with provider, resources, rate/budget cap, estimated runtime, timeout and shutdown behavior. Do not create a server, persistent service or scheduled job merely because this skill was invoked. Existing explicitly authorized resources may be used within their agreed scope. Never probe paid APIs with test generations.

## Remote job contract

Use a provider-neutral build package. Adapt actual paths and APIs to the connected worker; do not invent tool names or endpoints.

- Inputs: immutable source files and hashes, reviewed metric scene description, design recipe, asset manifest, executable build/verify scripts and job settings.
- Settings: pinned Blender version, dependency/asset versions, render engine, resolution, samples, color management, seed, CPU/GPU selection, time and cost limits. Check actual device availability; never silently label CPU rendering as a GPU run.
- Workspace: unique job ID and directory with source, working and delivery areas. Resolve files relative to the package root. No dependency on the user’s Windows paths, local drives or credentials. Keep credentials in the server's secret mechanism, outside the scene and logs.
- Execution: bounded stages with resumable checkpoints, explicit status, logs and artifacts. Record process return codes, script exceptions, input hashes, output hashes and worker/runtime identity. Retrying must preserve evidence and stay inside the approved cap; stop on the same unchanged failure rather than launch repeated billable jobs.
- Save one canonical scene per property according to its rules; keep revisions in data and export folders rather than proliferating numbered Blender projects. Build to a staging scene and adopt only after checks pass. Never overwrite an existing production file without authorization.
- A new property request for an editable model authorizes creating its delivery .blend. It does not authorize replacing an unrelated or previously approved scene.

### Bull Estate execution adapter (mandatory)

Use the connected Bull Estate hosted Blender worker exclusively; never run Blender locally or provision another server. The worker exposes Blender 5.2, bpy, metres and Z-up according to its tool contract. Discover live schemas before calling. Generic SSH/CLI instructions elsewhere in this reference are reference only, not executable instructions for this adapter.

- Intake: `import_media` for a new upload picker; reuse existing asset IDs/URLs. PDF uploads expose image pages (first 30); inspect each relevant page with `load_image`. If the original PDF bytes/vector paths are accessible via authorized file tools, extract text and vectors there (not Blender). Otherwise label the vector data unavailable; do not claim it was extracted. Verify coverage for longer plans.
- Create one canonical property model with `create_3d_model`; retain its ID and revision. Link to a video project only when appropriate. Use `get_3d_model` to read the head and pending operations.
- Use `run_3d_python` with `commit: true`, exact current revision, a unique descriptive operation_id, and a concise summary for each saved build stage. Use `commit: false` for inspection/temporary previews. Reuse operation_id only for identical retries. Split operations into bounded stages, one at a time per model; poll `get_3d_model` with operation_id if pending. Never present a pending operation as completed.
- Maintain the reviewed metric scene description, calibration, assumptions and QA evidence alongside the model; where supported persist it as Blender text data and include a compact JSON-serializable `result`. Do not assume arbitrary server filesystem or network access, external asset import, or downloadable JSON/.blend support. Verify capabilities first and report any unavailable artifact.
- Publish PNG/JPEG previews via `artifacts.file`, render to its path, then publish; use `views(["plan", "iso_ne", "iso_sw"])` for structural review. Inspect actual returned images; compare against the source using the registered origin and scale. Use WORKBENCH previews for geometry, and bounded EEVEE stills for material checks according to live limits.
- Organize objects using ENV_, OPEN_, FURN_, LGT_, CAM_ names and floor/roof/site collections. Add eye-level `VIEW_<n>_<Place>` cameras for every relevant room, normally 1.6 m above floor and 18–24 mm, adjusted when needed. Check actual line of sight and collisions. Keep roof/ceiling separable for the cutaway viewer without deleting it from the actual scene. GLB drops area lights; verify viewer representation separately from Blender rendering.
- After a successful committed stage, inspect the saved head in a fresh operation. This is not equivalent to verifying a portable .blend on an independent worker. Use `show_3d_model` once at the end of an edit round to display the interactive committed revision and its GLB. Do not substitute a generated still for a real interactive model.
- Deliver the verified GLB/viewer and available evidence; preserve the original requirement for editable .blend and dependency checks when supported. If the server cannot export/reopen an independent .blend or pack assets, mark portability unverified, do not claim full delivery. Model construction and previews are free under the currently exposed contract; verify actual current terms before paid AI generation.
- For requested video only: create CAM_tour_<n> cameras, animate camera and tracking targets, verify path clearance and timing, commit and call `render_3d_video`. Poll by render_id when needed. The current tool contract exposes GPU Cycles renders at 854×480, draft 32 samples or final 128 samples; do not claim higher resolution. Use rendered clips as geometric anchors for downstream photorealistic generation; verify that the output preserves the architecture. Respect generation estimates and the actual user approval mechanism.

## Source interpretation and metric scene description

For implementation of the mandatory anchor-based calibration and independent checks, read [Dimension-anchor calibration](dimension-anchor-calibration.md). A single real known span can initialize a provisional common XY scale; do not stretch individual rooms or scale verified Z dimensions.

Inspect original sheets visually as well as extracting vectors/OCR. A clean OCR transcript does not identify which faces a dimension measures. Preserve page, source hash, coordinate system, units and evidence location for each significant interpretation.

Create one renderer-independent property description with stable IDs:

- `levels`: finished-floor datums, ceiling elevations, stair/void relationships.
- `spaces`: room names, floor polygons, function and interior/common-core/exterior ownership.
- `walls`: real thickness, shape, bottom/top elevations and adjacent spaces.
- `openings`: host wall, position, clear width, sill/head, adjacent spaces, frame, fixed panel, leaf, hinge/swing or slide state.
- `fixtures`: kitchen perimeter, sink/hob/fridge, sanitary fixtures, appliance fronts and service reservations.
- `furnishings`: asset ID, metric transform, room, support, use envelope and design rationale.
- `materials`, `lights`, `cameras`: stable bindings and reproducible settings.

For source-derived values retain `value`, `unit`, `evidence`, and `status` such as measured, user-selected, inferred or unknown. Source annotations and a reviewed single case do not establish automated recognition.

Calibrate using several defensible printed spans across both axes; retain independent check spans and residuals. Use one common transform for related sheets/geometry; record rotations and any proven source distortion. Never independently stretch rooms to fit conflicting labels or borrow NM's tolerances/heights for another property. Agree a visualization tolerance for the current property when needed. Keep wall-junction tolerance separate from dimensional uncertainty.

Resolve missing critical scale, topology, floor connections or incompatible sources before building dependent elements. For noncritical unseen details, use explicit reversible design assumptions and continue. Do not invent measured precision. A latest reference image does not silently override a verified plan.

## Architecture before furnishings

Build from the same metric description; derive floors, ceilings, wall bands, openings, trims and built-in joinery from it. Avoid independently hardcoded geometry that drifts when calibration changes.

- Respect open-plan zones without inventing partitions. Exclude common cores, shafts and voids from apartment finish floors.
- Preserve stepped walls, actual thickness changes, balcony outlines and separate levels. Model stairs with coherent rise/run, landings, head clearance and corresponding slab voids when applicable.
- Separate overall opening from clear passage, moving leaf and side panel. Model frame subdivisions visible in source references. Verify sill/header continuity at intersecting partitions without sealing the opening.
- Check the complete kitchen worktop/cabinet perimeter, each return, appliance niche and corner. Do not infer a whole layout only from sink/hob symbols.
- Record ceiling, partial-height wall and door/window heights independently. A plan alone rarely supplies all vertical information.

Before design, produce a source-registered top view, room/door adjacency map, dimension residual report and uncluttered opposing shell views. Check the actual exported/evaluated meshes: expected closed wall solids, consistent faces, duplicate/overlapping surfaces, unintended facade recesses, clear openings, connected thresholds and correct floor ownership. Floors need not be closed solids unless designed as slabs. Topology checks alone do not certify a correct apartment.

Hold furnishing if structural defects remain. Correct case data and rebuild dependencies rather than hide defects with decor or camera framing.

## Whole-home design and assets

Use owner/architect references as the primary appearance evidence. Map each reference to actual spaces and cameras using fixed landmarks. Distinguish observed design from proposed extrapolation to unseen rooms. Build one coherent physical scene shared by all views.

- Create a room-by-room schedule for fixed and loose furniture, fixtures, storage, lighting, textiles and intentional decor. Preserve source furniture positions when required. Relate each major item to architecture or a furniture group.
- Inspect actual asset silhouette, dimensions, facing direction, evaluated bounds, UVs, textures, transforms and license. A catalog tag, zero price or successful import does not prove suitability or redistribution rights. Record source/version/hash and permissions for delivery inside an editable .blend; render-use permission alone may be insufficient.
- Use audited models where suitable and parametric construction for dimension-specific cabinetry and joinery. Do not stretch detailed furniture nonuniformly or substitute symbolic blocks as final furniture.
- Verify door and appliance operation, chair pull-out, wardrobes, curtains, work aisles and primary circulation using explicit project-specific use envelopes. Check actual meshes as well as footprints; a sofa bounding box is not its seating direction.
- Update Blender's dependency graph after origin/transform changes and before caching world matrices or unlinking templates. Check placed assets again after reopening the saved scene.
- Place props on real supports; inspect contact and intersections. Keep circulation deliberate and uncluttered. Do not use more objects as a proxy for better design.

## Materials, lighting and photography

Use physically plausible, metric-scale materials with appropriate UVs, roughness, normal/bump detail and edge treatment. Preserve useful source shaders instead of replacing detailed fabrics with flat colors. Keep material instances separate where room-specific edits must differ.

Establish daylight through actual openings plus designed practical fixtures. Treat any unavailable sun orientation or exterior as an assumption. Prevent light leaks; inspect glass, reflections, shadows, noise, clipping and dark corners at native resolution. Keep render color management explicit and consistent across views.

Choose eye-level wide room views that show spatial relationships, plus targeted detail views where material quality needs proof. Use opposing views and visible adjacent rooms to check furniture identity, palette and lighting. A dramatic crop must not hide an unresolved layout fault. Produce representative low-cost previews before a final-resolution render set.

Evaluate architecture, interior design, material fidelity, lighting and photography separately. Fix the failing layer. Changing renderer or increasing samples cannot correct bad room geometry or an unsuitable sofa.

## Acceptance and delivery

Publish only artifacts built from the current inputs and passing the applicable gates. Each finding records object/room/view, expected condition, observation, evidence, severity and pass/fail/unverifiable. Unknown evidence is not a pass.

Required gates:

1. Source: scale, sheet registration, room coverage and critical dimensions are supported; assumptions/residuals are visible.
2. Structure: spaces, openings, ceiling/floor levels and mesh probes agree with the reviewed description; no unintended holes or sealed doors.
3. Function: furniture orientation, support, circulation and defined use envelopes pass actual-scene checks.
4. Design: every requested room is covered and reviewed against its appearance references; examine opposing views and through-door backgrounds.
5. Render: inspect current encoded images for framing, light, materials, glazing and artifacts. Numerical checks cannot approve aesthetics.
6. Portability: a fresh remote Blender process opens the delivered .blend, confirms units/counts/bounds and dependencies, and successfully renders representative cameras with no access to the original working directory. Hashes and provenance match this delivery.

Deliver the editable .blend with packed assets or a complete relative-path dependency bundle, source/asset manifests, metric property data, reproducible scripts/settings, QA report, source-aligned overview and reviewed room images. Test packing rather than assuming it covers fonts, linked libraries or external caches. Include license/redistribution limits.

Report actual remote execution, completed gates, unresolved issues and measured runtime/cost when available. Use statuses such as `prepared-not-executed`, `failed`, `review-required`, `verified-for-delivery`. Human aesthetic approval remains distinct from technical verification. If there is no remote worker, complete the preparation work that is possible and explicitly label the model as not built.

## Implementation references

Consult current official documentation for the chosen pinned runtime and provider before implementing commands or transport. These sources informed the design on 2026-11-29; no cloud worker was provisioned or tested when this skill was authored.

- Blender CLI: https://docs.blender.org/manual/en/4.2/advanced/command_line/arguments.html
- Blender Python API: https://docs.blender.org/api/current/
- Open-source candidate evaluated: https://github.com/DLR-RM/BlenderProc . It offers procedural scene/render tooling, not automatic interpretation or interior-design expertise. Prefer direct bpy for the first provider-neutral adapter; add BlenderProc only for a demonstrated benefit after compatibility/license review.

If project-specific AGENTS.md/state is supplied or accessible, read it first. Do not assume access to the original author’s local environment. For additional source-reading, design or lighting detail consult the shared floor-plan-reading, interior-design-expert and archviz skills only as needed. This skill remains usable without those local files; do not embed their absolute paths into remote jobs.


## Supplemental Estate architectural rules (additions, not replacements)

### Measurement and evidence

- For vector PDFs retain page-space coordinates and units; associate dimension text with its dimension line, extension lines and actual endpoints (inside face, outside face, centreline or clear opening). For raster plans inspect at native resolution or use supported crops, record pixel endpoints, uncertainty and page orientation. Never infer physical scale from DPI alone or from furniture icons.
- Normalize to metres; explicitly resolve cm/mm/m conventions and dimension-chain semantics. Estimate a common scale from multiple independent horizontal and vertical spans, compare residuals, flag outliers with explanations, and keep holdout checks. Record origin, rotation, axis orientation, pixel/point-to-metre transform and calibration evidence. If scale cannot be supported, ask for one reliable dimension and use only a clearly labeled provisional schematic until independent checks become possible.
- Prefer dimensioned plans for horizontal geometry, sections/elevations and schedules for heights/opening types, and approved references for appearance. Log conflicts without silently selecting an incompatible source. Do not assume any default is a measured fact.
- Maintain a dimension register with page, evidence location, endpoints, raw label, normalized value, interpretation, residual and status. Distinguish measured, derived, user-approved, inferred and unknown. Report tolerances and residuals numerically where supported, not an invented accuracy percentage.

### Element-specific reconstruction

- Walls: resolve junctions, thickness changes, stepped boundaries, structural versus partition roles only when supported. Derive the footprint and wall solids from shared geometry. Check corners, overlaps and actual mesh normals. Columns, beams and partial walls require their own IDs and evidence; never invent structural specifications.
- Openings: cut genuine apertures in the host wall, not decorative panels placed on solid walls. Record rough opening, clear width, sill and head, depth, orientation and adjacent spaces. Build jambs, lintels and sills where supported. Check openings at corners and intersecting walls, and preserve intentional open-plan connections.
- Windows: distinguish fixed, casement, sliding, multi-panel, corner and full-height glazing when symbols or schedules support the type. Model frame, mullions, glazing, track and sill as applicable; respect exterior/interior side. If unknown, use an explicitly provisional visual choice. Check transparency and avoid false solid panes in the interactive export.
- Doors: interpret swing arcs and hinge position relative to the host, distinguish sliding/pocket/double doors where supported. Model frame, leaf and hardware, preserve clear threshold and swing/pull-out envelope. Check a traversable open state; do not infer fire/security specifications from appearance. Treat safe-room details as source-dependent.
- Floors: derive nonoverlapping finish polygons per space and separate structural slab from finish. Exclude shafts, voids and shared cores; preserve thresholds, steps, level changes and balcony boundaries. Avoid coplanar overlaps and unsupported floating surfaces. Do not invent slab thickness as verified.
- Ceilings/roofs: use sections, elevations, roof plans and explicit heights; model ceiling drops, slab voids, roof pitch/ridge/eaves, parapets and drainage features only where supported or explicitly proposed. For apartments with unknown roof, do not assume the unit has a private roof. Keep ceilings/roof in separate collections; verify intact interior renders and unobstructed cutaway viewer. Record vertical uncertainty.
- Stairs/railings: model measured rise/run, landings, void and head clearance; railings and balcony edges should match available references. Do not certify code compliance without appropriate evidence.
- Kitchen/baths: trace full joinery and sanitary layout including corners, returns and appliance niches. Verify doors and drawers, sink and hob positions, circulation and support. Keep plumbing hidden unless source-supported or requested.

### QA implementation and release

- Stage A: source inventory, calibration and metric data. Stage B: shell only; compare registered plan, opposing views, adjacency and dimension residuals. Stage C: fixed fixtures and room-by-room furnishing after structural issues are resolved. Stage D: materials, lighting, eye-level cameras. Stage E: fresh committed-head checks and actual image review; show viewer. Stage F: video only when requested.
- Test mesh geometry and actual clear openings, floor coverage, junctions, door operation, asset supports, furniture clearance and camera collisions. Compare viewer GLB against Blender output, including glazing, materials, ceiling visibility and viewpoints. Record pass/fail/unverifiable, evidence and revision for each gate. A failed critical gate blocks verified status; allow explicitly labeled draft review, never market it as an accurate final model.
- Use real, licensed assets when the server supports importing them; otherwise use detailed parametric models or report limitations. Symbolic furniture blocks are shell-review proxies only. Do not promise texture libraries, CAD parsing, export or automated OCR capabilities not exposed by the runtime.
- If generating marketing footage, separate actual conditions from proposed staging and AI visualization; preserve window count, views, room sizes and fixed fixtures, and label illustrative material. Do not invent property statistics. Use existing media/project assets and maintain model revision provenance for each shot.
- In the user conversation, keep technical jargon optional. Show evidence and concise assumptions, not an exhaustive questionnaire. Ask only for unresolved critical inputs. Report actual cost, job status and blockers; do not promise completion time or background work without supported execution. Preserve existing model on revisions; do not create duplicate models unnecessarily.


## V0.8 — Vector-native architectural reconstruction
When original vector PDFs are available, inspect native paths with page coordinates, drawing layers and source identity before tracing any raster. See `references/pdf-layer-vectors.md` (tested linework extraction; not automatic wall recognition). Pair reviewed wall finish faces, align opening extents to their actual host, distinguish dimension ticks from walls, and record each source reference. Use one calibrated transform for each registered sheet. Build the shell from canonical source-space faces rather than globally rescaling an inaccurate traced mesh. For orthogonal geometry, combine wall solids using a shared occupancy grid and emit only boundary faces, or an equivalent verified union; maintain source wall IDs in data. Test actual mesh topology, opening clearances, adjacency, thresholds, and dimension residuals using valid expected wall-face locations, not just a union object name. Reprobe invalid hits; preserve prior revision and source evidence. Pilot revision 6 reduced nine measured room spans to a maximum residual of 0.474 cm; this is a limited test, not complete verification. Do not infer roof form or ceiling height from horizontal plan alone. Register roof and furnishing sheets next; unresolved openings, service-yard access and floor/rail details remain review-required.
