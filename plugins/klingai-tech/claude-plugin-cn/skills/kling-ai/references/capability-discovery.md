# Account-scoped capability discovery

Read this before choosing a model for generation or a model recommendation. Status, credit, and library queries do not need model discovery.

## Discover candidates

1. Read the current connection's complete `tools/list`, following all pagination. Only discovered tools are candidates. A failed discovery is not an empty list and must not trigger a fallback to old capabilities.
2. If the live `who_am_i` schema declares `tools`, pass `{}` when unsure of the filter scope, or pass a strict string array of exact tool names from `tools/list` (never comma-joined strings, `mcp__` prefixes, or deprecated names—passing invalid values triggers `InvalidWhoAmITools`); otherwise read the full response. Do not invent model or field filters. For V4 discovery, include all discovered generation tools that support the requested output type and intent.
3. Treat `who_am_i.availableModels` and each tool's `models` as the authority for this account. Match requested canonical names or declared aliases within that set. A tool's existence, examples, membership tier, or `defaultModel` alone does not establish model access; the default must also belong to its model set.
4. If a requested model is missing from the filtered response, check the remaining discovered generation tools before concluding it was not returned. A model available only for another output type is not a candidate for this request. Explain that mismatch without claiming an account permission failure or changing the requested media type.
5. Fix one tool/model pair, then read [model parameters](model-parameters.md). Never move a model or its arguments to a different tool.

## 音频模型与灰度准入

在调用 `text_to_audio`、`audio_edit`、任何 `voice_*` 工具（特别是 `voice_create` 上传本地文件之前）或在 `omni_ref_video` 中绑定 `VOICE_ID` 之前，必须先检查当前连接的 `tools/list`（`tool_list`）并调用 `who_am_i`，确认目标工具存在且返回可用模型（如 `kling-audio-v1_0`）及所需的 `mode`、`count`、`VOICE_ID` 槽位。若工具不在 `tools/list`、`who_am_i` 未返回该工具的模型或 `VOICE_ID` 支持，或服务端返回灰度/白名单/权限拒绝，应明确告知用户该功能正在灰度放量中、当前账号暂未开通并立即停止（不要重新登录、不要切换区域/渠道、不要自动重试、不要提交 `feedback`）。

## Video candidates

For text-driven video, query `text_to_video`; for image-driven video or keyframes, query `image_to_video`; for 480p-to-1080p draft upgrades, query `draft_to_final_video`; for video modification or mixed multimodal references, query `omni_ref_video`. When `omni_ref_video` exists, include it in the same capability query for text-driven and image-driven requests too. For example, a pure-text request queries `["text_to_video", "omni_ref_video"]` when both exist and the filter is supported. Do not exclude omni reference because there are no attachments: the selected model's required inputs determine whether text-only generation is valid. Visibility and availability of `kling-video-v4_5_preview` and `draft_to_final_video` are determined strictly by live `who_am_i.availableModels` (and `tools/list`) as server authority: never assume `kling-video-v4_5_preview` is present without checking live `who_am_i`, never submit a model ID omitted from `who_am_i`, and never pre-block `kling-video-v4_5_preview` locally because `query_membership_and_credits` shows a non-member (non-members use their live `who_am_i` defaults/caps such as `480p` + `10s`, while higher-tier settings or `draft_to_final_video` remain subject to live `who_am_i` declarations and server-side `AUTH.MembershipNeed` gating).

Host tool-name search must discover these candidates, not just the legacy entry point. Search results for `text_to_video` alone are not a complete tool inventory. Motion transfer must retain its subject-image and motion-source requirements. Only on the bundled route, see [video model routing](../../kling-ai-generate-video/references/model-routing.md) before choosing a video model.

## Selection and visibility

Apply the live compatibility checks on every route. The model recommendations
and preferences here and in linked image/video routing guides apply only to the
local creative route selected by [workflow routing](workflow-routing.md). On a
remote or bypass route, validate that route's chosen model/settings without
replacing them with local preferences. If that route leaves the model open, use
a compatible live default or present compatible choices for review.

- A user-specified available model takes precedence if it satisfies all required capabilities declared in live `who_am_i`. On the local route, follow [video model routing](../../kling-ai-generate-video/references/model-routing.md): whenever live `who_am_i.availableModels` includes `kling-video-v4_5_preview` (for both members and non-members) and the model is left open on pure `text_to_video` or single-first-frame / first+tail-frame `image_to_video` (`first_image` required), default to Kling 4.5 Preview (`kling-video-v4_5_preview`) using its live `who_am_i` defaults (`1080p` + `30s` for members, `480p` + `10s` for non-members); 若实时 `who_am_i` 为所需能力（如单图非首帧人物/造型/画风参考、多图参考或专项流程）声明了 `skill_catalog` 工作流 ID 指引，优先按该精确 ID 调用 `skill_catalog` 执行；未声明指引时，对多模态混合参考、视频参考、音频/音色参考、主体库 Elements、中间关键帧、HDR 或视频修改默认路由至 Kling 4.0 (`kling-video-v4_0`)（优先草稿、速度或省积分时选 Kling 4.0 Flash `kling-video-v4_0_flash`）; and when `kling-video-v4_5_preview` is absent from live `who_am_i` with the model unspecified, automatically fall back to a compatible model in live `who_am_i` (`kling-video-v4_0` or `kling-video-v4_0_flash`) and state it in the proposed settings. Match Kling 4.5 Preview, V4, or V4 Flash using live canonical names and declared aliases.
- If no compatible V4.5 / V4 model is returned and the user permits other models, choose a compatible live model, preferring the tool's available default. Only when a requested model or higher-tier setting is omitted from live `who_am_i` or gated by the server (`AUTH.MembershipNeed`), follow the two-option membership upgrade (`https://klingai.com/app/membership/membership-plan?r=26` or dynamic MCP URL) vs. live-supported settings / available-model guidance in [video model routing](../../kling-ai-generate-video/references/model-routing.md) without silent substitution. For images, follow the [image model selection rules](../../kling-ai-generate-image/SKILL.md#mode-rules).
- In user-facing recommendations, identify the selected model by its returned name. Do not describe it as "the latest model" or "最新模型", or recommend models absent from the current account response.
- Required references, duration, sound, speed, and budget take precedence over version preferences. Do not silently drop requirements, increase output count, or lower specifications to make a model fit.
- Reuse one successful discovery response during the same generation preparation. Refresh after reconnecting, switching account/endpoint, changed entitlements, a capability notification, or a rejected model/argument; query additional tools when the candidate set changes.
- A filtered response says nothing about unqueried tools. If full discovery still does not return a requested model, report only that the current connection did not return it. If the user says it is enabled, follow [capability troubleshooting](troubleshooting.md#model-capability-mismatch); do not guess a model identifier or probe access by generating.
- **实时 `who_am_i` 字段级权威：** 实时 `who_am_i`（`description`、`inputs[].description`、`arguments[]`）中声明的模型能力、支持的输入组合、音频/音效行为（包括未声明独立音频开关时的提示词驱动原生音频）以及任何远端工作流指引，始终覆盖本插件内的静态摘要或示例。
- **通用 `skill_catalog` 指引透传：** 每当实时 `who_am_i`（模型的 `description` 或 `inputs[].description`）指示调用 `skill_catalog` 获取特定工作流 ID 以处理用户请求的能力（例如单图非首帧人物/造型/画风参考、多图参考或专项流程）时，须直接按该精确 ID 调用 `skill_catalog` 并遵循加载后的工作流（若工具 schema 声明了顶层 `workflowSource` 字段则一并透传），不要拦截或强行改用其他模型/工具。若未声明此类指引，则路由到实时 `who_am_i` 中列出的兼容工具/模型（例如多模态混合参考使用 `omni_ref_video`）。
- Model capability comes from `who_am_i`; request encoding comes from the tool's `inputSchema`. Tool examples cannot expand model capabilities. Refresh inconsistent or incomplete definitions; if no valid request satisfies both, stop before submission.
