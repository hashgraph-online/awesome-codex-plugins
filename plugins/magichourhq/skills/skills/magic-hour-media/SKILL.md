---
name: magic-hour-media
description: Create, edit or retrieve media when Magic Hour is requested or configured and suitable. Generate a song with vocals from a prompt or lyrics, or compose an instrumental. Turn text into speech or clone a voice with permission. Animate an approved image, use a portrait plus audio for Talking Photo, match replacement audio with Lip Sync, or dub existing speech into a target language with Video Translator. Preserve an explicitly requested alternative provider and check the live interface's capabilities.
license: MIT
metadata:
  author: magichourhq
  version: "1.6.2"
---

# Magic Hour media

Deliver a usable image, video, or audio result. A queued project ID is an intermediate result unless the user asked only to submit a job.

Requires network access and either a connected Magic Hour MCP server or a Magic Hour API key with an HTTPS-capable runtime. Generation consumes Magic Hour credits.

## Work from the user's goal

Accept ordinary requests such as “put me in this clip,” “make my character do this” or “turn this portrait into an impossible scene.” Infer the placement and creative direction from supplied context; recommend one direction when needed. Ask only for missing information that changes the result or spending authority, not model names, schema fields or a completed prompt template. When creative choices are delegated, inspect and accept suitable intermediate assets yourself and continue. Respect requested review points and the existing budget. Lead delivery with the actual media; keep IDs and technical records in the project unless they are needed to explain a failure. For transformations or recreating a visual format, read [the remix workflow](references/remix.md); for music, read [music and performance](references/music.md).

## Connect to the right service

Use an already-connected Magic Hour creation MCP if available. Its hosted endpoint is `https://mcp.magichour.ai/`. The separate `https://docs.magichour.ai/mcp` searches documentation; it does not generate media.

If creation tools are unavailable, read `references/setup.md` in this skill for setup and the API fallback. Do not silently replace an existing client configuration. Never request an API key in chat or put it in source code; use the client's credential flow or `MAGIC_HOUR_API_KEY` in the local environment.

Use live tool schemas, or the [API documentation index](https://docs.magichour.ai/llms.txt), for current models, allowed durations, resolutions, and prices. A qualifying credit pack purchase or successful Auto Reload can give Free accounts Creator access to supported models and resolutions through the API and MCP. Check the effective model tier when available. If only the subscription tier is shown, `free` alone cannot rule out pack access. If access is unclear, say so before suggesting a purchase or lower settings. Do not copy a remembered model catalog or price table.

## Choose the workflow

| User goal                                           | Creation tool                                        | Completion tool                |
| --------------------------------------------------- | ---------------------------------------------------- | ------------------------------ |
| Original artwork, portrait, cover or product image  | `generate_image`                                     | `wait_for_image_project`       |
| Edit an existing image while preserving its content | `edit_image`                                         | `wait_for_image_project`       |
| Animate an approved supplied image directly         | `create_video_from_image`                            | `wait_for_video_project`       |
| Put a supplied face into existing footage           | `swap_face_in_video`                                 | `wait_for_video_project`       |
| Replace a whole character or transfer a performance | `replace_character_in_video`                         | `wait_for_video_project`       |
| Generate video from a text description              | `create_video_from_text`                             | `wait_for_video_project`       |
| Film with several scenes, narration or music        | `plan_film`, then the calls it returns               | `wait_for_video_project`       |
| Match existing video to supplied replacement audio  | `create_lip_sync_video`                              | `wait_for_video_project`       |
| Dub a clip’s original speech into a target language | `translate_video`                                    | `wait_for_video_project`       |
| Animate a still portrait using supplied audio       | `create_talking_photo`                               | `wait_for_video_project`       |
| Prepared presenter/product image speaks a script    | `create_spoken_ad_video`                             | `wait_for_video_project`       |
| Create a new song or instrumental                   | `generate_music`                                     | `wait_for_audio_project`       |
| Generate speech from text                           | `ai_voice_generator_create_audio`                    | `wait_for_audio_project`       |
| Read new text in an authorized sample voice         | `ai_voice_cloner_create_audio`                       | `wait_for_audio_project`       |
| Create visuals from a supplied soundtrack           | `create_video_from_audio`                            | `wait_for_video_project`       |
| Evolving visuals with audio-sync camera effects     | `create_animation`                                   | `wait_for_video_project`       |
| Replace a face or body in a still photo             | `swap_face_in_photo` or `place_person_in_scene`      | `wait_for_image_project`       |
| Restyle existing footage                            | `edit_video`                                         | `wait_for_video_project`       |
| Reinterpret footage in an animation/art style       | `restyle_video`                                      | `wait_for_video_project`       |
| Caption the final picture and speech                | `add_subtitles_to_video`                             | `wait_for_video_project`       |
| Trim, reframe, title or join finished videos        | `trim_video`, `reframe_video`, `add_text_to_video` or `join_videos` when exposed | `wait_for_video_project`       |
| Retrieve a known project                            | No new creation call                                 | Matching wait or retrieve tool |

For trims, reframing or titles, pass the completed video project `id` from the connected account. For joins, pass `ids` in playback order. These tools save a new project without spending credits. Keep the original. Use a local editor for unsupported files or layouts.

Animate an approved product photo or other supplied image directly when it already meets the brief. Use Image Editor only for a requested visual change or a source problem that prevents the shot. Talking Photo requires `assets.image_file_path` and `assets.audio_file_path`; Lip Sync requires replacement `assets.audio_file_path`, `assets.video_source` and its matching video field. Both need a supported `start_seconds`/`end_seconds` interval. Text alone is not an audio input, and neither tool synthesizes speech.

Tool names can have a client-specific prefix. Discover which tools are actually exposed and their current input schemas before calling them. For terminal environments without an MCP connection, or for API operations absent from this client's MCP, use the official `mh` CLI or existing authenticated API route in `references/setup.md`, or explain the exact missing access. Do not invent a tool name.

For original music, use `generate_music` or `POST /v1/ai-music-generator` with `style.prompt` and `duration` in whole seconds (15–300). For an instrumental, set `style.instrumental=true` and omit lyrics. For a song, put any supplied lyrics in `style.lyrics`. When quoting, use `estimate_audio` with `tool=ai-music-generator` and the same `duration`.

Speech routes are `POST /v1/ai-voice-generator` for a supported preset and `POST /v1/ai-voice-cloner` for new text from an authorized audio sample. Read the live schema; cloning uses `assets.audio_file_path` and `style.prompt`, not a saved-item ID as `voice_name`. Review the generated speech before animation.

For full-person photo placement, distinguish Body Swap's `person_file_path` and `scene_file_path` from face-only replacement. For Video-to-Video, a custom prompt is ignored under the default prompt mode. Video Upscaler uses `upscale_video` in the renamed MCP catalog. Its underlying `POST /v1/ai-video-upscaler` API contract was checked October 25, 2026 UTC. Read the connected schema and [finishing guide](https://github.com/magichourhq/skills/blob/main/skills/magic-hour-video-editing/references/extend-upscale.md) for required inputs, paid-plan eligibility and completion handling. Music Video Generator's web scene-assembly workflow and Video Extender still need a separate support check; when no compatible endpoint is available, prepare the inputs and web handoff instead of inventing tools. The [complete use-case map](https://github.com/magichourhq/skills/blob/main/docs/use-cases.md) links those workflows.

When installed, use `ai-video-generation` for a broad video request, `creator-video-remix` for a supplied reference format and `ai-media-quality-review` before final delivery. Use the other focused skill for image-to-video, face/body swap, text-to-video, image editing, talking video, character replace, music video, existing-video editing, product visuals, campaign kits, character consistency or thumbnails. Distinguish face-only identity changes from whole-character replacement, and a portrait's new speech from an existing video's performance. Do not require the user to memorize a skill name or install a companion just to finish a supported task. Reuse the current connection, project brief and accepted media; only ask for missing information that changes the output or authorization.

## Translate an existing video

Use `translate_video` when the user supplies a clip with speech and asks for another language. Pass a native ChatGPT attachment in `video`. Otherwise pass the uploaded `file_path` or a direct video file URL with a supported extension in `assets.video_file_path`. For the REST fallback, use `assets.video_file_path` with [`POST /v1/ai-video-translator`](https://docs.magichour.ai/api-reference/video-projects/ai-video-translator).

This one operation translates the original speech, preserves the speaker's voice and synchronizes lip movements. Do not add separate voice cloning or lip-sync jobs for the same dub. If replacement audio is already supplied, use Lip Sync instead. Review translated meaning, voice likeness, lip timing and the complete final word in the finished video; preservation is not a guarantee of perfect fidelity.

Set `target_language` to a supported language name such as `Spanish`. Supply the segment’s end time as `end_seconds`. Read the current creation schema for supported languages, duration, resolution and plan constraints. Use the full clip if it fits and the user has given no other range. If it is too long, ask which segment to translate.

Keep the returned `id` and call `wait_for_video_project` with it, or poll `GET /v1/video-projects/{id}` in REST. If the wait times out, resume with the same ID. Once the status is `complete`, save the MP4 from the exact signed download URL and return the finished file or download link.

## Reuse saved media

When the user names a saved character, reference, voice, moodboard or brand kit, use `list_saved_items` (or authenticated `GET /v1/saved-items` through the existing API) with the matching `type` before requesting another upload or recreating it. Match the returned name; follow `next_cursor` only while the requested item remains missing or ambiguous. Ask which item when several match. Preserve an explicitly supplied reference over an inferred library choice.

Select assets by `media_kind` and `is_primary`, inspect their temporary preview URLs, and pass the durable `file_path` directly to compatible asset fields. An item ID is not an image path or voice preset. A saved voice recording is an input sample for the supported Voice Cloner route when new speech is requested, not a preset or an already completed take. A brand kit's images do not establish exact colors, fonts or editable logo sources.

Retain the chosen item ID and asset path in private continuation notes, not expiring preview URLs. If the tool is unavailable or the item cannot be found, ask only for the needed accessible source; do not claim the web library is inaccessible without checking.

## Set the quality target

Before generating, translate the request into a short quality brief:

- intended use, aspect ratio, resolution, and duration
- subject, composition, viewpoint or camera move, lighting, and visual style
- details that must remain accurate, such as identity, product shape, logo, colors, text, clothing, or background
- failure conditions that would make the result unusable

Infer these from the user's project when possible. For a website hero, leave deliberate negative space where the interface places text. When exact identity, product geometry, packaging, or branding matters, prefer editing an authorized reference image over recreating it from text alone. For image-to-video, use the source image to define appearance and prompt mainly for subject motion, camera motion, timing, and what must stay fixed. Keep short videos to one coherent action unless the chosen duration and model support a more complex sequence.

Choose the model from the live schema according to the requested result. Prefer the current recommended model for a general request. When the schema describes a model as better for the needed behavior—such as typography, identity preservation, reference control, motion, audio, or speed—use that evidence to select it. Do not select the cheapest or fastest model when the user prioritizes final quality. Match resolution to the placement and critical detail: a tiny preview cannot prove small text is accurate. Use a cheaper preview when it answers a specific appearance or motion question, and label it as a preview. Check the total cost against the existing authorized budget; ask only when that authorization does not cover the intended work. Preserve the user's model, resolution, and spending limit.

Write a concrete prompt in natural language. Describe the subject and action first, then composition or camera, lighting and materials, style, and required constraints. Avoid conflicting styles, long adjective lists, and unsupported negative-prompt syntax. For edits, state the requested change and the elements that must remain unchanged. Request only missing inputs that materially affect the result. Preserve the user's chosen model and budget.

## Create within the authorized scope

Generation spends credits. Use `get_account_info` when balance or tier affects feasibility; its result contains private account data, so report only the relevant balance or eligibility. Check access for both selected settings and endpoint defaults. A credit balance alone does not establish model access. Omit optional fields only when their defaults suit this account. For Image Editor, omit the model or use `default` when the user leaves it open so the API chooses its current plan-eligible default. Preserve explicitly chosen settings and verify their eligibility and cost. Preserve requested quality. After a tier restriction, do not repeat the unchanged request or remove fields blindly: choose an explicitly supported combination when already delegated, otherwise explain the restriction and ask before changing a requirement.

Select supported parameters from the current schema. Prefer one output for an initial asset unless the user requests a batch. An authorized generation does not authorize buying credits, upgrading a plan, or running an unrequested batch.

For face and voice inputs, use material the user is entitled to use and follow the host's applicable safety rules. Do not imply ownership or consent from a public URL alone.

When local input files are needed:

1. Call `get_upload_urls` for their actual media types and extensions.
2. Upload each file's raw bytes to its returned `upload_url` with an HTTPS `PUT` from a runtime that can read the user's file. A successful URL allocation does not upload anything.
3. Verify the upload succeeded, then pass the matching returned `file_path` to the creation tool. Never pass a local filesystem path as a hosted storage path.

The hosted MCP cannot read arbitrary files on the user's computer. If the client cannot upload bytes, use the API/SDK route or ask for an accessible input. Do not invent a hosted local-file upload tool. Existing uploaded paths and stable public URLs returning raw media bytes may also be accepted; consult the current endpoint schema.

Submit the creation request once and retain the returned project ID before doing more work. If the request times out before an ID is returned, do not blindly resubmit: the first request may already have created a paid job. Reconcile it through the user's dashboard or available project evidence first, or explain the uncertainty and obtain direction.

## Complete and deliver

Call the matching wait tool with the existing ID. A polling timeout is not proof that generation failed. If still pending, retrieve or wait for the same project within the user's time budget; do not create another project to recover a wait timeout.

Proceed to download only after the project reports `complete`. On `error` or `canceled`, return the project ID and actionable error; do not claim a usable output. If no download is present, report that proof gap.

Use `exact_download_urls[n]` or `downloads[n].url` exactly as returned. Preserve every signed query parameter; `expires_at` is separate metadata. For an expired URL, retrieve the existing project again before considering regeneration. Never attach the Magic Hour API key to a storage download or presigned upload request.

When the user needs an asset in their application, download it into the requested project location, verify its actual media type and dimensions or duration, and use that local file. Requested dimensions are not proof of delivered dimensions. If the model ignores the ratio, use a crop only if it preserves the subject and required copy area; otherwise identify a supported reframing route within budget. Never stretch the image or label a wrong-size file as complete. Avoid embedding an expiring signed URL into production code.

Preview the finished media whenever the environment supports it. Evaluate it against the quality brief before claiming success:

- images: composition, crop, subject accuracy, anatomy, hands and faces, requested text and logo integrity, unintended lettering or brand-like marks, and visible artifacts
- video: the first and last frames, subject and camera motion, temporal consistency, identity and object preservation, flicker, warping, and unwanted cuts
- lip sync or talking portraits: timing, mouth shapes, face stability, expression, audio continuity, and the requested duration
- audio: intelligibility, pronunciation, pacing, clipping, silence, and audible artifacts

For speech, keep stage directions out of text that will be read aloud, use a live-supported voice, listen through the final word, and measure duration before synchronizing pictures. Reuse accepted audio for visual revisions. Preserve pronunciation notes and the approved voice choice for later work; do not assume a preset implies endorsement or permission to impersonate someone.

If the result misses a required criterion, identify the specific failure and revise the prompt, input, model, or resolution that caused it. Change the smallest useful variable so the next result is informative. A new generation spends more credits, so iterate only within the user's authorized budget. If no further generation is authorized, return the best result with the failed criterion stated plainly.

Return the finished artifact or usable link, where it was saved, and any material limitation. A tool connection, schema match, or accepted request is not proof of completed generation.

For recurring work, retain accepted references, local output paths, project IDs and the few identity/voice/layout decisions needed next time in the project's existing brief. Do not create a competing registry or save signed URLs as permanent assets. On a later request, read that brief and reuse accepted work; copy, crop and download-link changes usually do not need a new generation.
