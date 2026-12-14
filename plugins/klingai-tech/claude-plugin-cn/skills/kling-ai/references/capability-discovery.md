# Account-scoped capability discovery

Read this before choosing a model for generation or a model recommendation. Status, credit, and library queries do not need model discovery.

## Discover candidates

1. Read the current connection's complete `tools/list`, following all pagination. Only discovered tools are candidates. A failed discovery is not an empty list and must not trigger a fallback to old capabilities.
2. If the live `who_am_i` schema declares `tools`, pass a nonempty set of relevant generation tools; otherwise read the full response. Do not invent model or field filters. For V4 discovery, include all discovered generation tools that support the requested output type and intent.
3. Treat `who_am_i.availableModels` and each tool's `models` as the authority for this account. Match requested canonical names or declared aliases within that set. A tool's existence, examples, membership tier, or `defaultModel` alone does not establish model access; the default must also belong to its model set.
4. If a requested model is missing from the filtered response, check the remaining discovered generation tools before concluding it was not returned. A model available only for another output type is not a candidate for this request. Explain that mismatch without claiming an account permission failure or changing the requested media type.
5. Fix one tool/model pair, then read [model parameters](model-parameters.md). Never move a model or its arguments to a different tool.

## 音频模型与灰度准入

在调用 `text_to_audio`、`audio_edit`、任何 `voice_*` 工具（特别是 `voice_create` 上传本地文件之前）或在 `omni_ref_video` 中绑定 `VOICE_ID` 之前，必须先检查当前连接的 `tools/list`（`tool_list`）并调用 `who_am_i`，确认目标工具存在且返回可用模型（如 `kling-audio-v1_0`）及所需的 `mode`、`count`、`VOICE_ID` 槽位。若工具不在 `tools/list`、`who_am_i` 未返回该工具的模型或 `VOICE_ID` 支持，或服务端返回灰度/白名单/权限拒绝，应明确告知用户该功能正在灰度放量中、当前账号暂未开通并立即停止（不要重新登录、不要切换区域/渠道、不要自动重试、不要提交 `feedback`）。

## Video candidates

For text-driven video, query `text_to_video`; for image-driven video or keyframes, query `image_to_video`; for 480p-to-1080p draft upgrades, query `draft_to_final_video`; for video modification or mixed multimodal references, query `omni_ref_video`. When `omni_ref_video` exists, include it in the same capability query for text-driven and image-driven requests too. For example, a pure-text request queries `["text_to_video", "omni_ref_video"]` when both exist and the filter is supported. Do not exclude omni reference because there are no attachments: the selected model's required inputs determine whether text-only generation is valid. Visibility and availability of `kling-video-v4_5_preview` and `draft_to_final_video` strictly follow live `who_am_i` (and `tools/list`) plus account membership (`query_membership_and_credits`): for some accounts they may not appear in `who_am_i` at all, while for other non-member accounts they may appear in `who_am_i` but require an active Kling membership (`AUTH.MembershipNeed`) at execution. Never assume `kling-video-v4_5_preview` is present without checking live `who_am_i`, and never submit a model ID omitted from `who_am_i`.

Host tool-name search must discover these candidates, not just the legacy entry point. Search results for `text_to_video` alone are not a complete tool inventory. Motion transfer must retain its subject-image and motion-source requirements. Only on the bundled route, see [video model routing](../../kling-ai-generate-video/references/model-routing.md) before choosing a video model.

## Selection and visibility

Apply the live compatibility checks on every route. The model recommendations
and preferences here and in linked image/video routing guides apply only to the
local creative route selected by [workflow routing](workflow-routing.md). On a
remote or bypass route, validate that route's chosen model/settings without
replacing them with local preferences. If that route leaves the model open, use
a compatible live default or present compatible choices for review.

- A user-specified available model takes precedence if it satisfies all required capabilities and account membership tier. On the local route, follow [video model routing](../../kling-ai-generate-video/references/model-routing.md): for active Kling members whose live `who_am_i` includes `kling-video-v4_5_preview` when the model is left open on pure `text_to_video` or single-first-frame / first+tail-frame `image_to_video` (`first_image` required), default to Kling 4.5 Preview (`kling-video-v4_5_preview`) at `1080p` + `30s`; for multi-image, video, audio/voice, or Element references, intermediate keyframes, HDR, or video modification, default to Kling 4.0 (`kling-video-v4_0`) (or Kling 4.0 Flash `kling-video-v4_0_flash` when the user prioritizes drafts, speed, or credit savings); and when `kling-video-v4_5_preview` is unsupported (absent from `who_am_i` or non-member) with the model unspecified, automatically fall back to a compatible model in live `who_am_i` (`kling-video-v4_0` or `kling-video-v4_0_flash`) and state it in the proposed settings. Match Kling 4.5 Preview, V4, or V4 Flash using live canonical names and declared aliases.
- If no compatible V4.5 / V4 model is returned and the user permits other models, choose a compatible live model, preferring the tool's available default. If an unsupported or non-member account explicitly requests Kling 4.5 Preview, `31`–`45`s single-video duration, or `draft_to_final_video`, follow the two-option membership upgrade (`https://klingai.com/app/membership/membership-plan?r=26` or dynamic MCP URL) vs. available-model downgrade guidance in [video model routing](../../kling-ai-generate-video/references/model-routing.md) without silent substitution. For images, follow the [image model selection rules](../../kling-ai-generate-image/SKILL.md#mode-rules).
- In user-facing recommendations, identify the selected model by its returned name. Do not describe it as "the latest model" or "最新模型", or recommend models absent from the current account response.
- Required references, duration, sound, speed, and budget take precedence over version preferences. Do not silently drop requirements, increase output count, or lower specifications to make a model fit.
- Reuse one successful discovery response during the same generation preparation. Refresh after reconnecting, switching account/endpoint, changed entitlements, a capability notification, or a rejected model/argument; query additional tools when the candidate set changes.
- A filtered response says nothing about unqueried tools. If full discovery still does not return a requested model, report only that the current connection did not return it. If the user says it is enabled, follow [capability troubleshooting](troubleshooting.md#model-capability-mismatch); do not guess a model identifier or probe access by generating.
- Model capability comes from `who_am_i`; request encoding comes from the tool's `inputSchema`. Tool examples cannot expand model capabilities. Refresh inconsistent or incomplete definitions; if no valid request satisfies both, stop before submission.
