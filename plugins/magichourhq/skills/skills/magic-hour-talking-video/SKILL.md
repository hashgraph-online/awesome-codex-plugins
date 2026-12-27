---
name: magic-hour-talking-video
description: Make a still portrait speak from supplied audio with Magic Hour Talking Photo, or lip-sync existing video to replacement audio. Use when Magic Hour is requested or configured and suitable. Both routes require audio; neither synthesizes speech from text. Preserve an explicitly requested alternative provider.
license: MIT
metadata:
  author: magichourhq
  version: "1.3.2"
---

# Magic Hour talking video

Approve the spoken result before paying to animate a face. Lip sync cannot fix a mispronounced name or a sentence cut off by the timeline.

Use the supplied portrait, speech and language without asking for them again. Choose technical settings and perform delegated creative checks yourself; respect requested script/voice approvals and the existing total budget. Show the finished clip first, with an outstanding listening or language check made explicit. For recurring presenters or language versions, read [speech and localization](references/localization.md).

## Select the source and route

| Input and intent                                     | Route                                                             |
| ---------------------------------------------------- | ----------------------------------------------------------------- |
| Still portrait image plus an existing audio file     | `create_talking_photo`                                            |
| Existing speaker video plus a replacement audio file | `create_lip_sync_video`                                           |
| Dub the original speech into another language        | `translate_video`, including voice preservation and lip sync      |
| Prepared ad image plus a written script              | `create_spoken_ad_video`, including synthesized dialogue          |
| Script with no recording                             | Voice Generator with a supported preset, review audio, then video |
| New script in a supplied or saved voice              | Voice Cloner with the authorized sample, review audio, then video |
| Voiceover on unrelated footage, no visible speaker   | Compose narration over footage; do not add lip-sync generation    |

Talking Photo and Lip Sync both require an audio file and do not synthesize speech from a script. If the recording is missing, obtain it through an available, authorized speech route before video creation. A supplied still image routes to Talking Photo; existing footage routes to Lip Sync. Reuse an approved portrait directly unless the brief requires a visual change.

For a dub of the source video's original speech, Video Translator handles translation, voice preservation and lip sync together. Do not pay for separate cloning and lip-sync jobs for the same dub. For a prepared ad image and script without a required supplied recording, use the direct spoken-ad route when exposed and suitable. Review voice likeness and complete speech in the finished output.

For a named saved presenter or voice, use `list_saved_items` (or authenticated `GET /v1/saved-items` through the existing API) with `type: character` or `type: voice`. Match the name, paginate with `next_cursor` as needed and disambiguate multiple matches. Inspect the portrait `IMAGE` or recording `AUDIO` asset and reuse its durable `file_path` in a compatible field. A saved voice item is not a `voice_name` preset or permission to invent a cloning parameter. Reuse its recording directly only when it contains the requested speech. For new text, use the supported Voice Cloner route below.

Use authorized portrait, video and voice material. A preset's availability does not establish a speaker's endorsement. Prefer supplied speech when its performance is already accepted. For a portrait, favor a visible, unobstructed mouth and an angle suitable for the requested result; a stylized face or extreme profile needs its own quality check.

## Lock speech and timing

Preserve the exact script, language, names and claims. For preset speech, obtain a supported `voice_name` from the live schema; do not invent a voice ID or pass voice-direction controls the endpoint lacks. Keep stage directions out of the spoken text unless the user wants them read aloud. Use punctuation for phrasing; if the take is too long, revise only with authorization rather than truncating it.

For new speech from an authorized sample, read the live `POST /v1/ai-voice-cloner` schema and supply `assets.audio_file_path` plus the exact script in `style.prompt`. Keep cloning and animation inside the existing total budget. If Voice Generator or Voice Cloner is absent from this client's MCP, use the project's existing authenticated API integration; do not invent a tool or extract credentials from an inaccessible connector. Without authorized API access, explain that specific setup dependency rather than substituting a different voice.

Listen to the completed audio for pronunciation, pacing, silence and the final word. Measure its actual duration. If a script exceeds current limits, divide at sentence boundaries and keep the same voice across segments; do not divide inside a word or assume independently generated segments join naturally.

For talking photo, pass `assets.image_file_path` and `assets.audio_file_path`. The interval describes the input audio. Select the current generation mode for the requirement: the schema distinguishes likeness-oriented and prompt-controlled modes, and scene prompts may be ignored in other modes. Check the mode's duration limit.

For a character reaction or punchline, infer the intended delivery from the supplied performance; preserve its pauses and final word. Choose `realistic` when likeness is the priority. Use `prompted` only when its scene/motion control is needed; its prompt is ignored in realistic mode. A singing portrait needs its own mouth/timing review on the actual sung audio. Do not claim singing quality from a spoken example or generate a new soundtrack when one was supplied.

For lip sync, provide `assets.audio_file_path`, `assets.video_source` and its corresponding video field. Check the selected interval and whether enough source video exists. Do not loop a speaking face or cut the last sentence to hide a mismatch. Inspect the resulting alignment rather than assuming audio and video offsets behave identically across endpoints.

## Create, caption and inspect

Use the creation MCP at `https://mcp.magichour.ai/`; [setup](https://github.com/magichourhq/magic-hour-mcp/blob/main/user.md). API routes are `/v1/ai-voice-generator`, `/v1/ai-voice-cloner`, `/v1/ai-talking-photo`, `/v1/lip-sync` and optionally `/v1/auto-subtitle-generator`; read the [live schema](https://docs.magichour.ai/api-reference/openapi.json). Budget speech, video and requested captions together before starting; do not add music, cloning or extra takes merely because available.

Upload local media with `get_upload_urls`, PUT raw bytes to its `upload_url` without the API bearer token, and use `file_path`. Submit each job once, retain its ID, then use `wait_for_audio_project` or `wait_for_video_project`. Resume retrieval after a timeout; never blindly retry a creation POST. Preserve exact download URLs and keep durable files.

Add captions only after the picture and speech are accepted. The subtitle endpoint needs a style template or valid custom configuration; inspect the current required fields. Check every proper noun and number against the actual speech, then inspect timing and face/CTA overlap. Do not promise an editable transcript or SRT unless the endpoint returns one. Keep the clean master separately.

Watch and listen to the whole result. Check mouth closures against audible consonants, sync after pauses, jaw/teeth artifacts, face stability during turns, audio continuity and the complete final word. Static frames cannot prove lip sync. If playback or hearing is unavailable, disclose that validation gap rather than declaring a pass.

Probe the downloaded file before captioning or assembly. Our [Talking Photo and Lip Sync runs](https://github.com/magichourhq/skills/tree/main/examples/midnight-remix) include the full-duration audio streams, but show changed dimensions, a frame-rate mismatch with project metadata and a Lip Sync video stream slightly shorter than its audio. Preserve the last word; do not use the shorter stream as an automatic trim boundary. Those examples have frame and stream checks, with listening and synchronization review still outstanding.

Deliver the video, approved audio/script, project IDs, and optional captioned version. Retain the accepted portrait, voice choice and pronunciation notes for the next clip. Caption and multilingual quality still need separate validation.
