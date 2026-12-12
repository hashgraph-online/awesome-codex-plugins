---
name: kling-ai
description: Handle Kling AI / 可灵 requests in Claude Code, discover and use official creative workflow Skills through skill_catalog, or route unmatched image/video/audio work to the bundled Skills. Manage Elements, voices, motion library, uploads, credits, existing tasks, audio stem downloads and account switching through the remote MCP.
license: MIT
---

# Kling AI for Claude Code

Use only the remote Global MCP configured by this plugin: `https://kling.ai/mcp/plugin`. `.mcp.json` is the connection source of truth. Do not switch regions, register a second Kling MCP, or start or depend on a local MCP server.

## Request routing

- Start here as the local routing entry. Before applying bundled prompt rules, quality defaults, or production steps, follow [official workflow routing](references/official-skills.md) for every new creative objective, including text-only work; honor its explicit completed-plan execution bypass first. Retain an existing `direct`, `bundled`, or `remote` route and its continuation state for the same objective. Match new objectives against the current catalog rather than a fixed list of names or categories. If an official Skill is active or selected, hand off and stop applying this Skill and the bundled generation Skills to that objective. If the catalog is absent or has no match, use the bundled workflow unless the user explicitly required an official Skill. A catalog/read failure is not an unmatched result. The remaining creative instructions apply only to the bundled route; direct execution reuses only the operational rules linked by the routing reference.
- For every new creative objective, including a text-only prompt, storyboard, or advertising plan, use this order once the configured connection has provided complete tool declarations. When they include `skill_catalog`, call it without `id` or `path` before matching or drafting. Only an exact ID supplied by the user permits a first call with `id`; an example ID in a tool description, a remembered ID, or an inferred match still requires the list call. If the catalog is absent from complete declarations or a successful list has no match, use the bundled route only when the user has not specified a remote workflow.
- Identify whether the user wants creative writing, a generation proposal, a submission, or an existing-task query. Creative writing ends with the requested prompt or plan. A generation proposal uses live capability discovery and ends with the settings for review. Submit only after approval under the billing rules below.
- For image prompts, creation, or editing, follow [kling-ai-generate-image](../kling-ai-generate-image/SKILL.md).
- For video prompts, storyboards, missing-image next steps, generation, model selection or motion transfer, follow [kling-ai-generate-video](../kling-ai-generate-video/SKILL.md). For generation preparation, discover relevant entry points including pure-text omni; prompt-only work and requesting a missing asset do not need account queries.
- For audio prompts, speech/dialogue/SFX/music generation (`text_to_audio`), professional audio editing (`audio_edit`), or on-demand MP3/WAV single-file and four-track stem ZIP downloads, follow [kling-ai-generate-audio](../kling-ai-generate-audio/SKILL.md).
- Keep uploads, Elements, voice-library management, motion-library browsing, account operations, credit checks, and task status in this Skill. It also supplies the shared connection, billing, submission, and result rules for the generation Skills.
- Voice library: check live `tools/list` (`tool_list`) and `who_am_i` rollout eligibility before calling `voice_*` tools or uploading voice samples. Browse personal (`userVoices`) and official (`ttsVoices`) voices with `voice_list`, or manage personal voices with `voice_create`, `voice_update`, and `voice_delete` when explicitly requested. Resolve real voice IDs before binding `VOICE_ID` inputs in `text_to_audio`, `audio_edit`, or compatible `omni_ref_video` models.
- Motion library: browse with `motion_library_list`. Resolve the selected motion, then follow the video Skill for `motion_control` with a subject image and exactly one motion source.
- Subject library / Elements: use `element_list`, `element_get`, `element_create`, `element_update`, or `element_delete` for the requested operation. Resolve real IDs before reuse.
- Account and credits: use `query_membership_and_credits`; model capabilities come from `who_am_i`.
- Existing tasks or missing results: use [task status refresh](references/tool-workflows.md#task-status-refresh) with a known `generationId`. A status or library request never creates a generation.
- To continue after recharging, follow [resuming after insufficient credits](references/tool-workflows.md#resuming-after-insufficient-credits). Check any known task before preparing a new submission. If the user only reports that they recharged, refresh the balance and explain the next step.
- Sign-out or account switching: act only on an explicit user request, stay on the Global endpoint, and complete native Claude Code OAuth before further Kling calls.

Call only tools present in the live tool list. Before new creative routing, obtain the configured connection's complete tool declarations, including all pagination. A search miss, truncated result, or incomplete declaration is not evidence that `skill_catalog` is absent; if complete declarations cannot be obtained, report the limitation and pause routing before bundled creative steps. An attachment alone does not determine its role; clarify only when first frame, tail frame, identity/product reference, editable source, motion source, or style reference would materially change the request.

Read [asset workflows](references/asset-workflows.md) for Elements, the voice library, the motion library, or uploads. Before generation, follow [capability discovery](references/capability-discovery.md), then [model parameters](references/model-parameters.md), [tool workflows](references/tool-workflows.md), and the [MCP contract](references/mcp-contract.md). Use [prompt examples](references/prompt-examples.md) for creative direction and [troubleshooting](references/troubleshooting.md) after a failure.

## Connection and task identity

- Use OAuth through Claude Code's native MCP connection flow (`/mcp`, then the plugin's `kling-ai` server). Never request an API key, token, cookie, authorization header, or credential file. Never log private account fields, upload tickets, or signed URLs.
- Let Claude Code manage OAuth discovery, client registration, and credentials through its native MCP flow. This plugin does not configure a custom OAuth client name; do not invent registration overrides or block authorization because the host cannot set one. If the real OAuth flow fails, report the sanitized error and follow [troubleshooting](references/troubleshooting.md).
- Create one UUIDv7 `taskTraceId` for each unrelated new objective. Reuse it across discovery, upload, generation, and querying for that objective wherever the live tool accepts it.
- Preserve exact returned IDs. Present `generationId` as the task number; expose `taskTraceId` only when troubleshooting requires it.

## Billing and single submission

- Image, video, audio, audio-edit, and motion generation consume credits. Call `who_am_i` during preparation and select only models returned in the current account's `availableModels` for the chosen tool, with their declared arguments, inputs, and combination limits. Follow capability discovery for cross-tool selection and refresh stale definitions before proceeding. Do not infer model access from a tool's existence, membership tier, or static examples.
- Show the final workflow, model, prompt summary, duration/resolution, aspect ratio, output count, and reference roles. Honor existing explicit authorization for the same unsubmitted intent and unchanged final settings; otherwise obtain confirmation before submission. An upload, library operation, or credit check is not generation approval.
- Include any billing disclosure required by the live model/tool in those final settings. For omni reference that declares per-second billing with input video duration included, explain both facts before submission; output duration alone is not the total billed duration. Do not invent a rate or total credit estimate.
- Each approval covers one submission attempt. A rejected attempt, timeout, ambiguous response, or rendering problem requires fresh approval before another submission.
- Do not save an Element or personal voice automatically during ordinary generation. Element and personal-voice writes and deletion must follow the user's explicit request as described in [asset workflows](references/asset-workflows.md). Official voices are read-only.

## Generation and results

1. Resolve reference roles, Elements, voices, source works, and motion sources; prepare local media before submission. Use the returned provider references exactly as the selected live schema requires.
2. Confirm the final billable settings, validate the actual request, and follow the [submission workflow](references/tool-workflows.md#generation). Check `query_membership_and_credits` on the same connection immediately before calling the chosen generation tool once. Pause if the current balance cannot be confirmed, is zero or negative, or is clearly insufficient. A multi-shot plan remains one task unless the user approves separate tasks.
3. Once `generationId` is known, use only `query_tasks` for follow-up and keep the ID even if a later query omits it. If an ambiguous submission yields no ID, report the observed error or incomplete response and the unknown creation and billing state, then stop. `query_tasks` requires the ID. A trace ID, unchanged balance, or absent history entry cannot resolve that state.
4. If Claude Code renders the generation MCP App, let that App own task refresh. Do not poll the same task from the model or add duplicate media, thumbnails, or download links.
5. If no App renders, follow [task status refresh](references/tool-workflows.md#task-status-refresh) for polling and interrupted queries. Use the tool's text fallback and provide one primary link per requested result that is usable (for completed audio works, surface available `audio_mp3` / `audio_wav` preview links, `durationMs`, `canEdit`, and `audioDownload.formats`; when the user requests a format download, call `query_tasks` sequentially with `download: {workRef, format}` using the latest `workRef`). Do not add Markdown image/video embeds or claim an unmounted App was displayed.
6. For an explicit status request, query once and report the current state; do not start a long polling loop.
7. Report full completion only when the task succeeds and the usable works match the requested media type and count. Count a work only if it has usable primary media and its work-level status, when present, is successful. A cover alone does not count as a video. If a terminal task has only some usable works, report the actual count, such as "2 of 3 images generated", and deliver the available results in order. If a successful task returns no usable works, report the discrepancy with the task number.

Report the returned status, known task number, and effective submitted settings when available. State the actual credit charge only if the tool returns it, for example in `creditsConsumed`.

## Quality defaults

Apply only when the user has not specified another choice and the live model supports it:

- Prefer full-quality models. Use Turbo, fast, or low-cost modes when the user prioritizes drafts, speed, or credit savings.
- Images: prefer live-supported `2k` for normal delivery (and `1k` only for drafts or speed); do not auto-escalate unrequested images to `4k` or `8k` as a quality tier, even on commercial or crop-heavy prompts—use `4k` or `8k` only when explicitly requested by the user and declared by `who_am_i`. Never assume `4k` or `8k` is supported without `who_am_i` declaration, never lower a higher live default, and if the user requests an unsupported resolution, explain the limit and ask before changing it.
- Videos: prefer live-supported `1080p` for normal delivery and higher resolutions only when declared in `who_am_i`; use `720p` for drafts, cost, speed, or model limitations. Never assume `4k` video is supported, and if the user requests an unsupported resolution, explain the limit and ask before changing it.
- Audio (`text_to_audio`): preserve the live `mode` default (`fast`, up to 3 voices, single full-mix file) for quick single-mix delivery, and prefer `mode=pro` when the user needs 4–10 voices, separated four-track stem ZIPs (`mix`, `voice`, `sfx`, `music`), or subsequent `audio_edit`.
- Generate one result unless more are requested. Use about 5 seconds for one action, about 10 seconds for two connected beats, and longer only when supported and needed. Motion-control duration comes from the selected source and live constraints.
- When the user did not specify a ratio, infer it from the destination, or preserve the first frame for image-to-video unless the tool requires one. When the user did specify a ratio, pass that supported value even with a first frame.

## Failure behavior

- Unauthorized: use native Claude Code OAuth and continue only after authorization succeeds.
- Unsupported argument: refresh the live definitions, revise only unsupported settings, and obtain confirmation before a new generation.
- Insufficient credits: keep the original settings and follow [resuming after insufficient credits](references/tool-workflows.md#resuming-after-insufficient-credits).
- Provider or media-reference failure: preserve the task number and report the sanitized error. Use [media-reference troubleshooting](references/troubleshooting.md#upload-or-media-reference-fails) when the provider asks to retry with the same generation ID.
- Expired media URL: query the original `generationId` for current outputs before reuse. A failed refresh is not permission to create a replacement task.
