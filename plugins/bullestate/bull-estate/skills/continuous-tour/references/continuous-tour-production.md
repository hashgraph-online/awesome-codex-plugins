# Continuous tour production — reusable prompt and QA templates (V1.47)

Use with the active V1.54 [autonomous production orchestration contract](autonomous-production-orchestrator.md) and runbook in SKILL.md. V1.54 supersedes repeated routine approvals within an explicitly accepted cost/scope envelope; preserve all design, QA and provider approval gates. Use also including V1.51 [real design inspiration](real-design-inspiration.md) and prior continuous-tour requirements. Replace placeholders using inspected media, current live schemas, and approved quote. These are templates, not actual inputs, guarantees or permission to generate. Keep navigation and finale Stage A source-guided; Stage B is graphic-only. Do not copy example durations into an unrelated project.

## Run sheet per take

Record `project`, `scene_revision`, `take_id`, `stage`, `source_url`, `source_start_s`, `source_end_s`, `source_fps`, `actual_reference_order`, `previous_accepted_output_url`, `previous_last_frame_url`, `last_frame_timestamp`, `timed_reference_map`, `model`, `mode`, `resolution`, `prompt`, `workspace`, `estimate`, `approval_scope`, `request_id`, `job_id`, `output_url`, `actual_duration`, `actual_fps`, `credits_settled`, `qa_evidence`, `qa_status`, `user_acceptance`, `next_action`. Record unavailable fields as unknown rather than assuming. Keep separate source/global, clip-local and assembled timecodes.

## Lived-in staging and decor continuity

Before motion rendering, record the design bible's permanent decor inventory: `room`, `object_id`, `appearance`, `material`, `position`, `support`, `visible_source_ranges`, `scene_revision`, `clearance_qa`. Include curated art, plants, ceramics and ordinary household accessories as appropriate, not random objects. Keep repeated views identical. After any substantive decor revision, reconcile/re-render affected motion sources, revise the stills, and get the updated gallery approved before submitting video. Quote any new costs first.

## Mandatory visual design preview (before Seedance request)

Prepare and inspect actual photorealistic reference assets before the video stage; show them in an ordered user-facing gallery, not a text-only mood description. Show the source video separately. Blender previews are provisional and cannot stand in for final reference approval. Use localized labels, a small cost breakdown, and the following mapping:

| Input | Actual image / media ID | Room and design role | Source & local visibility | Status |
|---|---|---|---|---|
| @Video1 | [playable Blender clip] | Geometry and motion | [source interval] | inspected / pending |
| @Image1 | [actual displayed opening or prior final frame] | Continuity / design | [time] | approved / pending |
| @Image2…N | [actual displayed reference per row] | [room or exterior] | [time] | approved / new / changed |

State whether images are provisional or final, whether the exterior and finishes are illustrative, and which assets will actually be submitted. Record `design_revision`, `displayed_reference_ids_in_order`, `design_acceptance`, `design_acceptance_scope`, and `budget_acceptance` in the run sheet. Do not submit a video request/card until the user accepts the actual initial design images; new or changed design references require fresh acceptance. On later segments re-display the exact input set including the true previous terminal frame, and preserve previously approved design assets. User visual acceptance is not a geometry QA pass or authorization for unquoted charges. If the gallery cannot be displayed, provide the actual images for review; do not bypass the gate.

## Navigation prompt skeleton (Seedance edit)

```text
Restyle @Video1 (source [start–end], local [0–duration]) into a single uninterrupted photorealistic walkthrough. @Video1 governs the exact modeled geometry, camera movement, lens, timing, occlusion, apertures, furniture positions and sightlines. No independent camera path.
@Image1 = [approved opening / actual last accepted output frame], continuity at local zero; match composition, exposure, pose and motion as closely as the source allows. Not a literal hard lock in this edit mode.
@Image2 = [room A], materials, furniture, lighting ONLY. @Image3 = [room B], design ONLY. @ImageN = [one consistent exterior appearance], never a new location or time-varying background. Explicitly exclude conflicting objects/backgrounds; @Video1 always governs position and sightline.
[0–a local / source ...] [visible spaces and camera path, scoped reference tokens].
[a–b local / source ...] [crossing: which side of actual opening belongs to which room and reference, destination beyond opening].
[b–end local / source ...] [remaining visible spaces and endpoint; specify all references actually supplied].
Time windows describe visibility only, NOT transitions. Same room on return = same identity. One static exterior and consistent lighting. No invented walls, duplicate rooms, new portals, bent rigid objects, interior foliage, morphing, ghosting, dissolves, cuts or camera teleportation. Silent unless explicitly requested otherwise.
```

## Stage A prompt skeleton (Seedance ascent)

```text
Restyle @Video1, exact Blender ascent source, preserving its geometry, path, pose, lens, timing and fixed site. ONLY two image inputs: @Image1 = actual last accepted terrace frame; @Image2 = aligned furnished roof-off Blender top view. No annotated plan, text or graphic transformation.
[local 0–a] Match @Image1 and rise smoothly from the terrace.
[a–b] Rise clear of roof and tilt down exactly as source; keep roof intact.
[b–c] Reveal ONLY the roof/ceiling cutaway shown in source, retain actual walls and furnishings from @Image2.
[c–end] Settle into stable vertical overhead, match @Image2 orientation, footprint and framing. No spin, mirrored or changed layout. No graphic labels. Silent.
```

## Stage B prompt skeleton (Kling two literal frames)

```text
Single short graphic-only transition. Begin at supplied literal First Frame (actual final decoded Seedance ascent frame). End on supplied literal Last Frame (original approved localized furnished plan). Keep vertical overhead orientation. No ascent, tilt, rotation, perspective shift or new layout. Align the footprint using minimal uniform translation/scale if necessary, transform the rendering into the target graphic, and reveal the existing exact labels as a graphic opacity reveal. Never rewrite or translate text or redraw the plan facts. End still on the supplied graphic. No middle frame, return to first image, oscillation, new room or hard cut. No dialogue or music; mute generated audio during assembly if a music-only cut is requested.
```

For this tested route send only `image_url` and `last_frame_url`, with explicit model and approved settings. Follow with original unmodified graphic hold; never use the generated text alone as factual source.

## QA matrix (repeat per segment, seam and final export)

| Gate | Evidence | Failure response |
|---|---|---|
| Source geometry | Plan, source pose, aperture, layout and camera clearance checks | Correct model/provisional assumption before AI |
| Visual design approval | Actual ordered reference gallery and explicit user acceptance of exact design revision | Block video submission; show/revise images first |
| Reference roles | Reviewed stills and ordered input array match time map | Remove conflicting/irrelevant images; fix role map |
| Navigation | Actual frames at room handoffs and all reported defects, plus playback if supported | Reject invented walls, rooms, bent fixtures, morphs; repair source or bounded re-generation with consent |
| Seam | Actual last/first frames and 0.25–0.5s either side; same pose, direction, speed, light, scale and site | Re-evaluate boundary/source registration; no dissolve or manual tracking cover-up |
| Ascent | Inspected source and output, roof removal only, top-view endpoint compared to original footprint | Reject drift or extra geometry; correct source/inputs |
| Graphic | Actual endpoint and original plan; glyphs, room labels, framing, orientation; original hold | Correct transition, do not trust generated labels |
| Assembly | Actual length, frame rate, picture order, each join, no unintended legacy ending | Reassemble accepted assets; report unresolved issue as review only |
| Score | Measured picture duration, cue length, full listening/mix and endpoint | Adjust sound only if needed, preserve picture; disclose unverified audio |

## Cost and handoff

Use live prices and include all paid utilities. Stage approval is not QA acceptance; terminal success is not release acceptance. For each job retain the request/terminal ID and permanent URLs, send completion notice when received, and keep failed/rejected takes separate. On resume consult the latest ledger; do not re-run completed steps. Do not promise unsupported push or background status. Release only when geometry, continuity, localization, and delivery QA pass.
