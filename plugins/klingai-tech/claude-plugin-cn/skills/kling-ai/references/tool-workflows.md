# Remote tool workflows

## Generation

Keep the source, workflow version, stage, and submission record selected by
[workflow routing](workflow-routing.md). Use these steps for local generation. Direct execution validates confirmed settings only.
After remote handoff, use the selected package and live tools without local references.

1. Use the plugin's single `kling-ai` connection at `https://klingai.com/mcp/plugin` and follow [capability discovery](capability-discovery.md), including all tool-list pages and relevant new entry points.
2. Create or reuse the objective's UUIDv7 `taskTraceId`, reuse the successful `who_am_i` response for this preparation, and apply [model parameters](model-parameters.md) to the selected tool/model pair. Bundled video selection follows [video routing](../../kling-ai-generate-video/references/model-routing.md), including `omni_ref_video` when available. Refresh capability data when invalidated, not just because another reference was loaded.
3. For voice IDs, Elements, motion-library selections, or local media, follow [asset workflows](asset-workflows.md). A library operation does not authorize generation. Do not silently fall back to text-only generation if a required reference is unavailable.
4. For audio, show voice bindings, mode and any source work; for `draft_to_final_video` 480p-to-1080p upgrades, refresh `query_tasks` on the source task first to confirm `canUpscaleFinal=true`, non-expired `sampleInfo`, and the latest `workRef`, show `source_work` and target `1080p` upgrade, and omit `prompt` and `inputs`. Show the final mode, model, prompt summary (when applicable), resolution, duration when applicable, aspect ratio, output count, and reference roles. Include live-required billing disclosures, including per-second billing and input video duration when applicable. Describe shot controls only as declared by the model, without inferring the actual number of cuts. Obtain explicit approval under the core Skill's billing rule.
5. Validate the request against the [MCP contract](mcp-contract.md), including the top-level `model` and all required arguments and media slots.
6. Immediately before submitting, call `query_membership_and_credits` on the same connection. Confirm live `who_am_i` presence and declared enums for the selected tool/model (never pre-block `kling-video-v4_5_preview` locally solely because `query_membership_and_credits` shows a non-member); if a requested model/setting is omitted from live `who_am_i` or gated by the server (`AUTH.MembershipNeed`), follow the two-option membership/alternative rules instead of silently switching models. Pause only if the balance is unavailable, nonpositive, explicitly reported insufficient, or below a live estimate when one is provided. Keep the prepared request even if the upload already succeeded. Because `query_membership_and_credits` returns remaining balance without a pre-submit cost estimate, when the balance is positive and the request is authorized, do not block submission for lack of a live estimate—submit once without claiming guaranteed coverage, and handle any service-side credit rejection under [resuming a paused generation](#resuming-a-paused-generation). Never submit to probe the balance.
7. Call the selected generation tool once using its live schema. Preserve `generationId` and follow the core Skill's [generation and results](../SKILL.md#generation-and-results) (in text fallback, surface `sampleInfo.expireTip`—or `ttlDays` / `expireTime`—and `canUpscaleFinal` for completed `480p` draft videos). Keep at most one active generation for the same objective; for approved multi-shot or batch video tasks, default to serial submission or concurrency `<= 2`, and on `TASK.MembershipQueueLimit` immediately stop submitting further tasks and wait for running `generationId`s to reach a terminal state before continuing (never spam retries). For dependent steps, wait for terminal success and a usable source result before continuing.

## Resuming a paused generation

Reuse the original effective workflow and version along with the prepared request;
do not query the catalog to reselect it or apply a newly available workflow.
Follow [workflow continuation](workflow-routing.md#save-continuation-state) if the
selection or loaded remote content is missing.

1. Keep the original intent, tool, canonical model ID, prompt, settings, reference roles and usable references, `taskTraceId`, submission state, and known `generationId` in the current conversation. If credits are insufficient, explain whether submission was prevented, rejected, or remains unconfirmed. Report a credit shortfall only when the live service provides a cost for the same settings.
2. For insufficient credits, share the official top-up entry returned for the current region when available. Otherwise direct the user to sign into the same China account on the [Kling AI website](https://klingai.com/app) and open the top-up page from the account. The user completes the purchase and can return to the same conversation with “Continue the previous generation.” A message that only says the user topped up can trigger a balance check.
3. On an explicit request to continue, identify the original task. If more than one task matches, ask which one. If that submission returned a `generationId`, query it before checking credits or preparing another submission and report its state or results. Resume submission only if no generation call was sent or the service confirmed that it created no task and charged no credits. If submission remains ambiguous, report the unknown state and stop.
4. Before submitting, use the same account and check that the original model, settings, and references are still valid. Reuse valid references and refresh expired ones from the original media where possible. Ask for replacement media only if the original cannot be recovered. Apply the core approval rule if the billable settings change. If a previous attempt was rejected, an explicit request to continue with the previously approved settings provides fresh authorization for that attempt. Recheck the balance immediately before the single submission and preserve the original trace ID.

## Read-only operations

- Credits: call `query_membership_and_credits` once.
- Task status: call `query_tasks` once with a known `generationId`; do not start long-running polling for a direct status request.
- Model capabilities: call `who_am_i` without creating a task.
- Motion library: call `motion_library_list`; do not call `motion_control` merely to browse.
- Subject library: use `element_list` and `element_get` to resolve real subjects and resource types; reuse `element_get` results within the session without redundant queries.

## State changes

- Create or update an Element only as requested, following the complete-resource rules in [asset workflows](asset-workflows.md).
- Delete an Element only when the user explicitly identifies the deletion target. A cover replacement that requires delete-and-recreate needs explicit authorization for the ID change.
- Call `logout` or switch accounts only when explicitly requested. Reauthorize through the client's native MCP OAuth flow and stop other Kling calls until authorization completes.

Never retry a generation automatically. If a submission is ambiguous and no `generationId` was received, report unknown creation and billing state. Task queries require a real task number. An unchanged balance or a missing history entry does not resolve an ambiguous submission.
