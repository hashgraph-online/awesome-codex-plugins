# Elements, motion library, and media uploads

Use this reference for library operations and media preparation. The live `tools/list` and `who_am_i` responses define whether a tool is available, its arguments, input names, and resource limits.

## Elements

- To browse reusable subjects, call `element_list` and show the returned `id` and `name`. The list may not include the resource type; call `element_get(id)` before reuse, update, or generation. If a name is ambiguous, show candidates and ask the user to choose. Do not guess an ID.
- To create an Element, require an explicit request to save a reusable subject. Collect its name, description, tags, and resources, then validate the complete resource object against the [MCP contract](mcp-contract.md) before calling `element_create`. Do not create an Element automatically for an ordinary reference-image generation.
- To update an Element, call `element_get` first and merge the requested changes into the complete `name`, `description`, `resource`, and `tags`. Preserve fields the user did not change, including the existing image `resource.cover`. Treat `secondary[]` as a full replacement: preserve unmodified secondary images and keep the provider's 1–3 image constraint when declared.
- Do not silently convert an image Element into a video Element or vice versa. If replacing a cover requires delete-and-recreate, explain that the ID will change and obtain explicit authorization before deleting.
- Call `element_delete` only after the user explicitly identifies the Element to delete. A read-only library operation does not require a credit check or generation submission.

## Using Elements in generation

1. With a known ID, call `element_get`. With only a name, call `element_list`, resolve the choice, then call `element_get`.
2. Confirm that the current account can access the Element and inspect `resource` to determine whether it is an image or video resource.
3. Use an Element only when the selected model declares its binding argument and the actual resource type. Check `elementSupport` and conditional reference caps in [model parameters](model-parameters.md), including for `omni_ref_video`. Do not infer support or prohibition from the tool name. A video Element is not an image substitute.
4. Bind the exact Element ID in the prompt and structured argument using the selected model's declared syntax and serialization. For models declaring `<<<ELEMENT_ID>>>` and an `elements` JSON-array string, use that format, such as `[{"id":"ELEMENT_ID","bindName":"subject"}]`; other models may declare additional type fields or different bindings. Do not copy an older model's shape or omit required bindings.
5. An Element does not replace required image inputs. Supply `image_1`, `first_image`, or another exact live input when the selected model requires it. For motion control, the subject `image` remains required.
6. After resolving the Element, follow the [image Skill](../../kling-ai-generate-image/SKILL.md) or [video Skill](../../kling-ai-generate-video/SKILL.md) for the requested output. Both use the core Skill's confirmation, credit, single-submission, and status rules.

## Motion library and motion control

- To browse saved motions, call `motion_library_list` and show the real name, `id`, duration, and audio availability. Use a host-rendered preview when available; otherwise include its returned preview link without embedding media. Durations returned in milliseconds may be displayed in seconds by dividing by 1000. An empty list is a valid result; do not invent motions.
- Selecting a motion by name requires an unambiguous match. If names collide or the intended motion is unclear, ask the user to choose. Browsing the library never calls `motion_control`.
- The current tool surface provides no motion create, update, or delete operation. Do not use `element_*` tools to manage motions.
- For motion control, pass the subject image as the live `image` input. Use exactly one motion source: the library ID as the `motionId` argument or a source video as the live `video` input. Never pass a preview URL as `motionId`, and do not pass both sources.
- Call `who_am_i` for the selected `motion_control` model and use only its declared `motionDirection`, `resolution`, and `keepOriginalSound` names and values. When `motionDirection=image_direction`, the motion source must satisfy the live 3–10 second constraint; do not pass the library duration as an undeclared `duration` argument.
- Continue with the [video Skill](../../kling-ai-generate-video/SKILL.md). Credit checks, confirmation, one submission, and querying by `generationId` still apply.

## 音色库与个人音色

- **灰度放量准入检查：** 调用 `voice_list`、`voice_create`、`voice_update`、`voice_delete` 或为 `voice_create` 上传本地文件之前，先检查当前连接的 `tools/list`（`tool_list`）并调用 `who_am_i`，确认对应音色/音频工具已对当前账号开放（在 `file_upload` 前检查可避免无谓上传）。若工具不在 `tools/list`、`who_am_i` 无可用模型/音色能力，或服务端返回灰度/白名单/权限拒绝，明确告知用户该功能正在灰度放量中、当前账号暂未开通并停止（不重新登录、不切区/切渠道、不重试、不调用 `feedback`）。
- 通过 `voice_list` 查个人音色 `userVoices` 与官方音色 `ttsVoices`，展示返回的名称、ID 和需要的试听信息。交互界面可用时交由界面选取。同名时请用户指定具体音色。官方音色只读。
- 用户明确要求新建个人音色时，先确认 `voice_create` 在 `tools/list` 和 `who_am_i` 中已开通，采用清晰的单人音频或视频，按当前工具声明核验时长、大小和名称限制。本地文件先按下方上传流程取得媒体 URL，再调用 `voice_create`（`url` 和可选的 `name`）。
- 用户要求改名时，用 `voice_update` 传入选定个人音色的 `id` 和新名称。删除前确认目标音色，再调用 `voice_delete`。
- 生成时先确认目标模型在 `who_am_i` 中声明支持 `VOICE_ID`，再按实际模型槽位的 `allowedInputTypes` 绑定 `{name, inputType: "VOICE_ID", voiceId}`。全能参考视频的同一音频槽位若同时支持 `URL` 与 `VOICE_ID`，二选一，两者均计入音频和总参考数量上限。文生音频与音频编辑的槽位命名不同，见[音频 Skill](../../kling-ai-generate-audio/SKILL.md)。

## Local media uploads

- Prefer media already attached in the client and accepted by the selected model. If a public URL is accepted by the live tool, use it directly; do not download it unnecessarily. A historical Kling result must be refreshed by `generationId` immediately before reuse, never reused from an old URL in conversation history.
- If no usable attachment reference exists and the live MCP exposes `file_upload`, request an upload ticket with the real filename, MIME type, byte size, and the same `taskTraceId`. Never send a local path as a remote URL.
- Complete the provider's second upload step with the returned ticket and upload URL using multipart form data containing `ticket` and the binary `file`. A ticket response is not upload completion; use the media URL only after the upload service confirms success.
- Bind the exact media URL from the successful upload response's `data.url` or its live equivalent. Preserve the complete string, including path, query order, casing, and escaping. Compare `inputs[].url` with the original response when the outbound request is available. Use the original value rather than a chat preview or the upload endpoint. If the full reference is unavailable, pause the dependent call and follow [upload troubleshooting](troubleshooting.md#upload-or-media-reference-fails).
- Tickets are single-use and expire at the provider-declared `expireAt`. Never log or display tickets, signed upload URLs, credentials, cookies, or authorization headers.
- If the host cannot read the file or the live MCP lacks upload support, explain the limitation and ask the user to attach usable media. Do not submit a generation or write an Element that depends on unavailable media. Do not loop on failed ticket requests or uploads.
