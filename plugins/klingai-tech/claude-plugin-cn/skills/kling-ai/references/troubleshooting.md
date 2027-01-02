# Kling AI troubleshooting

## MCP tools are missing

Use the client's MCP controls to verify that the plugin's `kling-ai` server is enabled and points to `https://klingai.com/mcp/plugin`. In Claude Code, use `/mcp` to check the connection and `/reload-plugins` after changing plugin files. If tool definitions remain stale, restart the session and check the client's MCP diagnostics. Do not add a duplicate server or use an API key as a workaround.

## Endpoint migration and authorization

This release uses the China endpoint `https://klingai.com/mcp/plugin`. When switching from another region, retain any outstanding task numbers and finish their status checks through the original connection. Disconnect the old host-managed OAuth session, update the plugin, then use the client's native MCP OAuth flow to authorize the China account. Never transfer credentials between hosts or assume that regional task history and credits are shared.

For an authorization failure, select the plugin's Kling server in the client's MCP controls and complete native OAuth. If a tool fails due to missing OAuth permissions (`insufficient_scope`), guide the user to disconnect and reconnect Kling AI in the client's MCP controls with full access, then verify with `who_am_i`; do not call `feedback` for missing OAuth permissions, and never frame `feedback` as a support ticket to restore access. If sign-out or account switching was explicitly requested, call the live `logout` tool as documented and reauthorize before other Kling calls. Do not paste tokens, construct OAuth URLs manually, or add an `oauth_resource` override. In Claude Code, `/reload-plugins` reloads plugin files; it does not refresh OAuth credentials.

OAuth discovery and client registration belong to the host. Do not require a custom client name or try to add one to generation arguments, headers, or the MCP URL. If the server rejects the host's registration, preserve the sanitized error for the service maintainer instead of guessing metadata or requesting credentials in chat.

## Upload or media reference fails

- Read the live `file_upload` schema and [asset workflow](asset-workflows.md).
- A ticket is only the first step. Complete the multipart upload with `ticket` and binary `file`, then use the confirmed media URL.
- Reuse the objective's `taskTraceId` where accepted. Never send local paths or expired signed URLs as remote media inputs.
- If upload is unavailable or fails, stop before dependent Element writes or generation. Do not silently switch to text-only generation or loop on upload requests.
- For invalid media or a signature error, verify the full URL from the successful upload response and the exact input slot. If the problem occurred before any generation call, fix the reference and complete the approved first submission.
- If the service says to retry with the same generation ID, query only a `generationId` confirmed for this submission. An upload ID, source work ID, or ID from another step cannot identify this task. If the submission did not yield a confirmed ID, report that creation and billing are unconfirmed, retain `taskTraceId`, and pause.
- When diagnosing a changed URL, compare the upload response, the reference provided to the model, the tool-call arguments, and the actual outbound MCP request where available. Record only redacted URL summaries and query parameter names, and identify any missing evidence. A resource error alone does not identify where the URL changed.

## Parameter or resolution rejected

- On `InvalidWhoAmITools`, pass `{}` to `who_am_i` when unsure of filter scope, or pass a strict string array of exact tool names from `tools/list` (never comma-joined strings, `mcp__` prefixes, or deprecated names).
- Check the submitted top-level `model` for omission, null, empty, or whitespace-only values, and verify every `required: true` field before submission to avoid `InvalidParameter` rejections. Compare the required `arguments[]`, including `prompt` when required, and the exact required `inputs[]` slots against the selected model. For example, `image_1` and `first_image` are separate slots, and `workRef` may be used only for `draft_to_final_video` / `audio_edit` (never inside image or video input slots).
- For a resolution rejection, including on image-to-video Flash models, refresh `who_am_i` and compare the actual submitted value with the field, enum, and applicable conditions for the same account, connection, tool, and model. If the value matches and is still rejected, retain the trace ID and sanitized fields for the service maintainer. Ask the user to choose if their requested specification is unavailable.
- To locate a missing or changed field, compare the model's tool-call arguments with the client's outbound MCP arguments and the same turn's schema `required` list where available. Preserve the original prompt, mode, and reference roles. Correct the rejected field only and follow the core approval rule before any new submission.

## Model capability mismatch

If the user says a requested model is enabled but it is absent, follow [capability discovery](capability-discovery.md): finish all tool-list pages, include `omni_ref_video` for video when present, and query remaining generation entry points before concluding the model was not returned. Check the actual connection, endpoint, and MCP version, then refresh discovery. Another client's results or website membership do not replace this connection's account-scoped capabilities.

If the mismatch remains, report that the current connection did not return the requested model and the cause needs investigation. Do not label it an account-permission failure without evidence, change accounts/endpoints, probe guessed model names through generation, or silently fall back to an older model. Keep diagnostics sanitized; omit credentials, private account fields, and signed URLs.

## Element or motion cannot be used

- Resolve ambiguous names before selecting an ID. Use `element_get` to inspect the resource type and access before reuse or updates.
- Use Elements only with live models declaring both the resource type and binding argument, including conditional caps. Preserve required image inputs and use the model's prompt and structured bindings; entry point names alone do not establish support.
- Keep the existing cover and unmodified secondary images when updating an image Element. Do not change its resource type or delete-and-recreate without explicit authorization.
- Motion control requires a subject image and exactly one source: `motionId` or a video input. A library preview URL is not a motion ID. Validate source duration and model arguments; do not invent a `duration` parameter.
- An empty motion library is a valid result. The current tool surface has no motion create, update, or delete operation.

## Task is still running or the result App does not render

Follow [generation and results](../SKILL.md#generation-and-results) for App refresh and headless queries. If the user says a video or image did not appear, query the known task once. If refresh fails, report the task number and its last confirmed state.

Preserve the tool result and follow the [generation and results rules](../SKILL.md#generation-and-results) for the text fallback, usable result links, and completion status. Keep the same task number when the App fails to render.

## Submission fails or times out

Do not retry generation automatically. If a `generationId` is known, query it once. If no task number is known and the service did not confirm whether it created a task or charged credits, report the unknown state and keep the trace ID for troubleshooting. The current MCP cannot find a task by `taskTraceId`. Any new attempt needs fresh explicit authorization.

For a provider failure, return the sanitized message and preserve task IDs. Treat a generic “service temporarily unavailable” message as a service error even if its outer code is `InvalidParameter`. Use parameter troubleshooting when the response identifies a field.

## Insufficient credits, queue full, or rate limited

- For insufficient credits, use the current balance from `query_membership_and_credits` and the service response. Monthly plan credits do not establish the balance. Follow [resuming a paused generation](tool-workflows.md#resuming-a-paused-generation) and report the actual submission state.
- For a full generation queue (`TASK.MembershipQueueLimit`), default to serial submission or concurrency `<= 2` for multi-shot/batch video tasks; immediately stop submitting further tasks and wait for running `generationId`s to reach a terminal state before continuing (never spam retries). Retain the request settings and known task number, report whether the request was rejected, queued, or remains unconfirmed based on the service response, and follow the same resume workflow if the user asks to continue.
- For polling and rate limits (`RateLimitExceeded` / 429), keep image/audio `query_tasks` intervals `>= 5-8s` and video `query_tasks` first check and every interval `>= 15s` when no auto-refreshing App handles polling, and reuse `element_get` within the session without redundant queries. On `RateLimitExceeded` or HTTP 429, wait `>= 20s` before re-checking; on repeated rate-limiting, stop querying this turn and report the last confirmed state and task number.

## Result link expired

Query the original `generationId` for current outputs immediately before reuse. Do not treat signed URLs as permanent asset identifiers or log them. If the task cannot be queried in the current region, explain the limitation rather than creating a replacement task.

## Kling 4.5 Preview, draft upgrade, or video modification rejected

- **Membership-tier gate (`"This feature is not available for the current account tier."` / `AUTH.MembershipNeed`) or capability omitted/capped in `who_am_i`:** model availability is determined strictly by live `who_am_i.availableModels` (server authority)—never locally pre-block `kling-video-v4_5_preview` solely because `query_membership_and_credits` shows a non-member, and never submit a model ID omitted from `who_am_i`. When `kling-video-v4_5_preview` is absent from live `who_am_i` and the model was unspecified, automatically fall back to a compatible model in live `who_am_i` (`kling-video-v4_0` or `kling-video-v4_0_flash`) and state it in the proposed settings. Only when a requested model or higher-tier setting is omitted from `who_am_i` or gated by the server (e.g., `kling-video-v4_5_preview` absent from `who_am_i`, or a non-member explicitly requesting `1080p`, `30s`/`31`–`45`s, `imageCount > 1`, or `draft_to_final_video` and hitting a live `who_am_i` cap or `AUTH.MembershipNeed`), do not silently switch models/settings and do not stop with no alternative (and do not re-login, switch regions, retry, or call `feedback`)—explain the account-tier limit and present **two clear options**: (1) upgrade/subscribe to Kling Membership on the official website (preferring any dynamic official URL from MCP `tools/list` / `query_membership_and_credits`, or `https://klingai.com/app/membership/membership-plan?r=26`) and continue in this session, or (2) use the account's live-supported `kling-video-v4_5_preview` settings (such as `480p`/`10s` when present in live `who_am_i`) or a compatible model in live `who_am_i` (such as `kling-video-v4_0` up to `30s` / `1080p` or `kling-video-v4_0_flash` up to `20s` / `720p`, noting any duration/resolution cap or regenerating if `draft_to_final_video` was requested) and submit once the user confirms.
- **Kling 4.5 Preview frame rejection:** `image_to_video` on `kling-video-v4_5_preview` requires `first_image` (`first_image` alone or `first_image` + `tail_image`; tail-frame-only `tail_image` without `first_image` is unsupported). 支持的输入组合与远端工作流指引一律以实时 `who_am_i`（`description`、`inputs[].description`、`arguments[]`）为准，若声明了 `skill_catalog` 工作流 ID 则按该精确 ID 调用并透传 `workflowSource`（当 schema 声明时）；未声明对应指引或槽位时，再将多模态混合参考、中间关键帧 `keyframe_*`、参考音视频或主体库 Elements 路由至实时 `who_am_i` 中兼容的工具/模型（如 `kling-video-v4_0`）。
- **480p draft upgrade (`draft_to_final_video`) rejected:** refresh `query_tasks` on the source task first. Verify the work succeeded, `canUpscaleFinal` is `true`, and `sampleInfo.isExpired` is not `true`. Pass the latest `workRef` in `arguments: [{"name": "source_work", "value": "<workRef>"}]` with `model: "kling-video-v4_5_preview"`, omitting `prompt` and `inputs` (never pass `works[].url` or `generationId` as `source_work`).
- **Video modification (`omni_ref_video`) rejected:** there is no `video_edit` tool—video modification uses `omni_ref_video` (`kling-video-v4_0` with `video_1` `URL` from `works[].url`, never `workRef`), requiring short edge `>= 700px` (`inputs.video_*:shortEdgePx >= 700`) and `3`–`30`s duration. A `480p` draft cannot be modified directly (upgrade to `1080p` via `draft_to_final_video` first); `1080p` videos `<= 30s` can be modified; `1080p` videos `> 30s` cannot be modified.

## 音频 / 音色功能暂未开通（灰度放量）

- 可灵 Audio 1.0（`text_to_audio`、`audio_edit`）、音色库工具（`voice_*`）以及 `omni_ref_video` 中的 `VOICE_ID` 绑定正在按账号灰度放量。
- 若目标工具未出现在 `tools/list`（`tool_list`）、`who_am_i` 未返回该工具的可用模型或 `VOICE_ID` 能力，或服务端返回灰度/白名单/权限拒绝，请明确告知用户该功能正在灰度放量中、当前账号暂未开通，随即停止。
- 遇到灰度未开通拒绝时，**不要**重新登录、不要切换区域或渠道、不要自动重试、不要无谓上传本地音色文件，也不要提交 `feedback`。

## 音频编辑或下载失败

- 编辑前重新查询原任务并定位目标作品。任务未完成或 `canEdit=false` 时说明当前作品不支持编辑。作品可编辑时使用最新 `workRef`；不要拿混音 URL 当作 `source_work`。
- 遇到无效音色时从 `voice_list` 刷新目标音色的 ID，再检查输入类型、连续槽位和提示词标签。编辑时新增音色从 `voice_2` 开始。
- 下载限流时等上一格式完成并按服务端给出的时间重试下载查询。重新确认可用格式和作品引用，保留原任务，无需重新生成。
