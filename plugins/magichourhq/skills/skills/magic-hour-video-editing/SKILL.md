---
name: magic-hour-video-editing
description: Edit or repurpose existing footage with Magic Hour, choosing between generative visual edits, subtitles, and precise trims, crops or joins. Use for a source video that needs changes or social versions, not a new video from scratch.
license: MIT
metadata:
  author: magichourhq
  version: "1.4.0"
---

# Magic Hour video editing

Start from the requested change and inspect the existing master. Choose editing settings and a suitable layout yourself when delegated; reuse the current budget and respect requested draft approvals. Show the exported video first and keep technical records with the project. For shorter cuts, alternate placements and copy/audio revisions, read [repurpose a master](references/repurpose.md).

For local editing with FFmpeg, see [finishing recipes](references/finishing-recipes.md).

For a stylized reinterpretation, read [Video-to-Video controls](references/restyle.md). For a longer ending or higher-resolution final video, read [extension and upscaling](references/extend-upscale.md), including the Video Upscaler MCP/API route, any required web handoff and continuity checks.

Keep the footage the user already likes. Choose the operation that changes the requested property without unnecessarily regenerating motion, identity or speech.

## Inspect before choosing

Read the source's actual duration, dimensions, frame rate and audio streams. Watch the relevant interval. Record the requested change and what must survive: subject identity, actions, timing, dialogue, original sound, frame shape or a specific object. A short clip with several cuts may need separate edits; do not assume the model maintains continuity through every cut.

| Requested change                                        | Operation                                                       |
| ------------------------------------------------------- | --------------------------------------------------------------- |
| Change scene appearance, materials or visual style      | `edit_video` using the original footage       |
| Apply a supported animation/art style to the source     | `restyle_video` with deliberate prompt/FPS mode   |
| Put another face into the same performance              | Face Swap with deliberate cast mapping                          |
| Replace the body/character or transfer its performance  | Character Replace with the appropriate replace/animate mode     |
| Add speech captions                                     | `add_subtitles_to_video` after picture edits      |
| Trim, reframe, join clips, add words or mix audio        | Use the matching MCP edit below when available                  |
| Change a visible speaker's speech                       | Lip-sync route, not a generic visual-edit prompt                |

Do not use a generative edit to perform a lossless requirement. It can redraw unrequested regions and does not guarantee pixel-preserved backgrounds, logos or faces. Do not claim tracking, masks or object-isolated controls unless the chosen tool exposes them.

## Reuse a finished Magic Hour video

Check which MCP tools the client exposes. For a completed video on the connected account, pass its project `id`. These edits save a new video without spending generation credits. Keep the original ID for other versions.

- Cut a section with `trim_video` using `start_seconds` and `end_seconds`.
- Change the shape with `reframe_video` and `aspect_ratio`. Choose `fit` explicitly. Use `crop` only if the subject stays in frame, or `pad` if bars are acceptable.
- Add exact words with `add_text_to_video` and `texts`. The letters are white with a black outline. Use a compositor for custom typography or precise logo placement.
- For hard cuts, pass 2 to 10 project `ids` in playback order to `join_videos` (200 MiB total). Clips match the first clip’s shape and frame rate.
- Add a completed audio project with `add_sound_to_video` and `audio_id`. Set `original_sound` to `keep` to mix or `replace` to remove the original audio. The track starts at zero and cuts off at the end of the video. Check the last word.

Call `wait_for_video_project` with the new ID. For a sequence of edits, pass each completed result’s ID to the next step. If a tool is missing, use the downloaded master in a local editor when available. Never regenerate the footage just to make one of these edits.

## Generate a visual change

Select an interval within the current model's minimum and maximum length. Describe the visual change, then protected action and camera behavior:

> Change only the room's appearance to a warm, sunlit illustration. Preserve the person's action of placing the cup on the table, the camera position, shot timing, cup count and framing. No cuts, new characters or added text.

That prompt is a requested constraint, not a guarantee. Inspect cup contact, hands, occlusion, faces and cuts in the output. If the model changes required action or identity, return to the original source and narrow the change or choose a live-supported alternative within budget. Do not chain unreviewed edited clips.

For an alternate-world remix, separate the effect from the action: change the setting to moonlit ruins while preserving the original walk, camera and timing. Keep a strong reference moment visible before the payoff. Do not add a new face or costume to a background-only request. Split distinct shots only when needed for controlled edits, and inspect the reconstructed joins and sound.

For a vertical version, check the entire motion path before cropping. If a tracked subject or important context will leave the crop, use a designed contained layout when the brief permits, or use an editor that actually supports the required tracking. Do not stretch, invent missing edge content, or assume one crop works across camera cuts.

## Preserve audio and caption last

Verify whether the edited output retains the desired audio; do not infer it from a successful video job. Keep the source master, choose the intended soundtrack explicitly, and align any replacement to the exact edited interval. Never use `-shortest` blindly when it could cut off speech. Check the first and last audible words.

Apply subtitles to the final cut so timing and coordinates refer to the delivered picture. Check the live style template/custom fields. Inspect names, numbers, language support, line breaks and platform overlays. If editable caption text is required but the API only returns a rendered video, use a suitable local caption workflow or report the missing deliverable.

## Execute and hand off

Use the creation MCP at `https://mcp.magichour.ai/`; [setup](https://github.com/magichourhq/magic-hour-mcp/blob/main/user.md). For API use, consult the [OpenAPI](https://docs.magichour.ai/api-reference/openapi.json): `/v1/ai-video-editor`, `/v1/auto-subtitle-generator`, and `GET /v1/video-projects/{id}`. Respect current models, intervals, resolution, tier and the total authorized cost.

For a generation tool that takes a file path, obtain `get_upload_urls`, PUT raw bytes to `upload_url` without the API bearer token, then use `file_path`. A file path cannot replace a project ID. Submit once, retain the ID and `wait_for_video_project`. Resume the same job after a wait timeout; do not repeat an ambiguous creation. Preserve signed URLs exactly and download durable files.

Decode the final export, verify its actual dimensions/duration/audio, and inspect full playback including transitions. Compare against the original, not just the last intermediate. Our [illustrated video-edit example](https://github.com/magichourhq/skills/tree/main/examples/midnight-remix) changes the visual style but also shifts the opening head turn. Use the original as the timing reference; a pleasing style is not proof of faithful action.

Deliver the clean master, requested derivatives, edit decisions and unresolved defects. Reuse accepted edits for future crops/copy changes; regenerate only when the visual brief changes. Caption quality and preservation of supplied source audio still require their own output validation.
