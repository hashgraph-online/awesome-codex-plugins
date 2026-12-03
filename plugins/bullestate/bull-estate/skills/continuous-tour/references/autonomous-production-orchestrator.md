# Autonomous production orchestration — V1.54

## Product contract

For a full-film request, a producer advances all eligible stages without requiring “continue” after each operation, communicates milestone progress, and delivers a checked assembled video with a soundtrack. A model-only request remains model-only. Early fast interactive shell remains a first deliverable, not the production endpoint. Exterior environment is generated in visual references by default, not modeled off-property. Use the existing geometry/camera and design gates.

## Execution states and transitions

| State | Trigger / evidence | Next eligible action |
|---|---|---|
| Intake | Plan and full-film intent | Parse native PDF, calibrate, create fast interactive shell, obtain essential design choice and scoped spend consent |
| Shell | Model revision and viewer | Detail apertures and glazing, furnishing, lighting, camera, QA; preserve revision |
| Source-ready | Passed architectural and free visual/motion gate | Render source, inspect frames; prepare design gallery and actual ordered references |
| Design accepted | Actual design accepted and applicable budget/provider approval | Submit first source-video-guided AI edit |
| Segment running | Verified job ID | Prepare independent future source cuts, reference maps and QA data; check job only for needed dependencies |
| Segment generated | Terminal success and permanent URL | Notify, inspect full sampled timeline and boundary frames, compare source poses; record QA |
| Segment QA passed | Clean tail and acceptable geometry/seam evidence | Extract actual clean terminal frame and submit next source-aligned clip under approved scope |
| Segment QA failed | Concrete issue with time range | Bounded repair or retry within approved policy and budget; don't propagate defect; report blocking issue |
| Navigation complete | All required intervals have accepted outputs | Produce agreed finale / plan hold; assemble picture, inspect splices and measure duration |
| Picture locked | Actual assembled media, duration, QA | Generate one timed instrumental cue (or use supplied authorized music), mix into full video, preserve image duration |
| Export generated | Permanent MP4 | Verify playback, duration, audio, endpoints, seam evidence; deliver final or clearly labeled review cut |
| Blocked | Provider approval, true ambiguity, budget, missing tool, failure or turn termination | Notify exact cause and recovery; persist checkpoint, advance other eligible tasks, resume from known state |

## State data (persist per project, not just in chat)

`project_id, workspace_id, user_goal, plan_asset_id, model_id, model_revision, design_revision, accepted_reference_ids, source_render_id, source_url, source_duration, fps, segment_ranges, current_segment, segment_job_ids, source_clip_urls, generated_clip_urls, actual_durations, clean_tail_frame_urls, reference_order, seam_QA, defect_ranges, repair_attempts, approval_scope, budget_ceiling, quoted_cost, reserved_credits, settled_credits, retries, picture_export_id, actual_picture_duration, music_job_id, music_url, mix_job_id, final_url, release_QA, last_event_id, next_action, blocker, last_user_update_at`.

Use an idempotency key per logical operation (project + revision + stage + segment + attempt). Deduplicate terminal events by job ID. Verify provider status before retry, never infer success from elapsed time. Store the difference between source coverage and actual output duration. Do not reuse a stale output after geometry changes. For approved Auto-mode work, do not require the user to reconfirm unchanged references and every routine step. Provider Review stays user-controlled; surface required approval, never click or pretend to approve for the user. A broad instruction to continue does not authorize unlimited retries or unlimited charges. Show current quote and scope, seek explicit authorization for additional scope or ceiling when needed. Stop on unresolved critical defects rather than produce a misleading sales film.

## Progress communication format

Localized and concise, preferably one message per meaningful stage: `completed [range / asset]; QA [pass / sampled / problem]; active [job / range]; next [specific action]; cost [settled / reserved / estimate]; blocker [none or actual issue].` Do not wait for acknowledgement. Distinguish progress in source seconds from final duration. On failure, disclose refund/charge status when known and the exact recovery. Do not use a progress update to promise future work outside a supported active run.

## Parallel vs sequential

Parallelize preparation of source cuts, extracted source frames, independent room stills and deterministic assets when dependencies permit. Do not parallelize successive continuity-dependent generated clips: the previous clean tail must exist. The approved plan's model is the motion/geometry authority; room references scope materials to visible intervals. Compare actual boundary frames and motion on both sides, not just nominal seconds. No dissolves to conceal spatial defects. Keep all originals and QA evidence. After picture lock, score to actual duration; use exact-duration composition when useful and available, with one continuous cue, natural musical ending, no vocals by default. Preserve picture duration using audio mix, inspect final file.

## Host implementation proposal (NOT deployed or verified)

The chat skill alone cannot guarantee continuous operation while the host is idle or closed. For true customer automation implement a durable state-machine worker backed by database/project state, provider event ingestion or authorized polling, an idempotent queue, scoped approval gates, retry limits, credit reservations/settlement, real-time progress events, output validation and restart recovery. The frontend should show stage, completed/total segments, actual settled credits, active job, blocker, and a single user action only when needed. Test with deliberate interruptions, duplicated events, failed jobs, exhausted budget, Review approvals, and recovery after a worker restart. Verify a complete floor-plan-to-export run including music and all seams before marketing it as unattended. Until this is implemented and verified, report actual current progress only and resume from the checkpoint on the next real execution opportunity.
