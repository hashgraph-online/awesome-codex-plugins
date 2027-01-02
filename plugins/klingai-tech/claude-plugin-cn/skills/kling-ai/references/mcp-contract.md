# Kling MCP input and output contract

This reference records only stable tool-level constraints. Always take models, defaults, enums, required fields, item limits, and media inputs from the current `tools/list` and `who_am_i` response.

## Tool groups

- Discovery and account: `who_am_i`, `query_membership_and_credits`, `logout`
- Generation and status: `text_to_image`, `image_to_image`, `text_to_video`, `image_to_video`, `draft_to_final_video`, `omni_ref_video`, `motion_control`, `text_to_audio`, `audio_edit`, `query_tasks`
- Media and reuse: `file_upload`, `motion_library_list`, `element_create`, `element_list`, `element_get`, `element_update`, `element_delete`, `voice_list`, `voice_create`, `voice_update`, `voice_delete`
- Creative workflow discovery, only when present on this connection: `skill_catalog`. Follow [workflow routing](workflow-routing.md) and its live schema; this read-only catalog does not establish model access or authorize generation.

Call only tools that exist in the current tool list.

## Generation request

- Generation tools normally use `model`, `arguments[]`, `inputs[]`, `rationale`, and `taskTraceId`; the live tool `inputSchema` defines the actual outer request and encoding. Omit unused inputs when allowed, but never omit required media.
- Always pass the exact canonical model ID returned by `who_am_i` for the selected tool in the top-level `model` field, even when an older schema omits it from `required`. Reject a missing, null, empty, or whitespace-only value before submission. Putting the model name in the prompt does not set the field.
- Each `arguments[]` item is `{name, value}`. Before submission, verify every `required: true` field in the live tool schema and selected model definition to avoid `InvalidParameter` rejections. Pass each declared parameter at most once and include all required parameters. Pass `value` as a string when required, including for numbers, booleans, and serialized arrays. Include an effective `prompt` when required, using an empty string `""` only when the selected mode explicitly allows it (such as `image_to_video` on `kling-video-v4_5_preview` with `first_image`) and it matches the request. For `draft_to_final_video`, pass `model: "kling-video-v4_5_preview"` and `arguments: [{"name": "source_work", "value": "<latest workRef>"}]`, and omit `prompt` and `inputs` (restored server-side). Check resolution against the selected model's exact field, enum, and conditions.
- URL inputs use `{name, inputType, url}`. A declared voice ID input uses `{name, inputType: "VOICE_ID", voiceId}` with no URL. Fill the selected model's exact required slots, such as `image_1` when declared. Use the live tool schema's exact `inputType` literal, including uppercase `URL` when declared, and the complete [media URL](asset-workflows.md#local-media-uploads).
- `rationale` explains the user's objective and parameter choices. It does not replace the generation prompt.
- `taskTraceId` is a UUIDv7. Reuse it for one objective and create a fresh value for an unrelated objective. It is a trace identifier, with no idempotency guarantee.

Follow [capability discovery](capability-discovery.md) before submission and reuse its successful response for the same preparation unless invalidated. Model capabilities come from `who_am_i`, while request structure comes from the tool `inputSchema`; general descriptions do not expand model capabilities. Refresh inconsistent definitions and stop if no valid request satisfies both. Apply the selected model's [parameter and combination constraints](model-parameters.md).

## Stable gates

- Element support is model-specific, not determined by an entry point's name. Do not pass an Element or prompt binding unless the selected model explicitly declares the binding argument and support for that resource type.
- Call `element_get` before using an Element, and reuse its response within the session without redundant queries. Check `elementSupport`, required media, individual and combined caps, and reference-video conditions for the selected model, including omni reference.
- `motion_control` requires a subject image. Follow the tool description when choosing exactly one motion source: a library `motionId` or a source video.
- When a model requires media from `file_upload`, do not pass a local path or arbitrary external URL directly.
- Visibility and availability of `kling-video-v4_5_preview` and `draft_to_final_video` are strictly governed by live `who_am_i.availableModels` (and `tools/list`) as server authority: never assume `kling-video-v4_5_preview` is present without checking live `who_am_i`, never submit a model ID omitted from `who_am_i`, and never pre-block `kling-video-v4_5_preview` locally because `query_membership_and_credits` shows a non-member (non-members use their live `who_am_i` defaults/caps such as `480p` + `10s`, while higher-tier settings or `draft_to_final_video` remain subject to live `who_am_i` enums and server-side `"This feature is not available for the current account tier."` / `AUTH.MembershipNeed` gating). On `kling-video-v4_5_preview` `image_to_video`, `first_image` is mandatory (`first_image` alone or `first_image` + `tail_image`; tail-frame-only without `first_image` is rejected).
- Use `workRef` only for `draft_to_final_video` and `audio_edit` (`source_work` from `query_tasks`)—never pass `workRef` inside image or video `inputs[]` slots. Video modification via `omni_ref_video` (`kling-video-v4_0`) takes `works[].url` in `video_1` (requiring short edge `>= 700px` and `3`–`30`s duration; `480p` drafts must be upgraded to `1080p` first, and `>30s` videos cannot be modified).
- Never pass an undeclared argument, input name, or enum value.

## Elements

- An image Element uses a cover and the provider-allowed number of secondary images. Do not combine it with a video resource.
- A video Element uses a video resource and may include voice only when the tool allows it. Do not combine it with cover or secondary images.
- Use only tags declared by the tool description.
- Call `element_get` before `element_update`, then update the complete object so omitted fields are not cleared accidentally.
- Obtain explicit user confirmation before deletion or a delete-and-recreate workflow.

## Known results

- A generation submission normally returns `generationId` and `status`, and may return `creditsConsumed`.
- `query_tasks` normally returns task status, timestamps, and `works[]`. A work may include primary media, unwatermarked media, and cover URLs. Completed `480p` draft videos on `kling-video-v4_5_preview` also return `sampleInfo` (`isSample`, `ttlDays`, `expireTime`, `isExpired`, `expireTip`), `canUpscaleFinal`, and `workRef`. Determine terminal state and media semantics from the live response.
- For audio downloads, use a completed work’s latest `workRef` and offered formats. Follow the [download workflow](../../kling-ai-generate-audio/references/audio-prompting-and-modes.md#文件与分轨下载).
- Signed URLs may expire. Never log them or treat them as permanent asset identifiers.
- For a tool without a public output schema, use the real response as returned. Do not invent fields or success states.
