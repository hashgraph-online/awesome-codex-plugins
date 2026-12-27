---
name: magic-hour-remotion
description: Build and render programmatic Remotion videos paired with Magic Hour voiceovers, talking portraits, edited stills and animated B-roll clips. Use when building a Remotion composition in Claude Code, Cursor, Codex, Gemini CLI or GitHub Copilot and Magic Hour is the chosen media provider.
license: MIT
metadata:
  author: magichourhq
  version: "1.0.0"
---

# Magic Hour Remotion video

Pair Remotion with Magic Hour so code owns layout, typography, UI callouts, captions and exact timing, while Magic Hour owns photorealistic B-roll, talking portraits, edited product imagery and narration.

Connect to the hosted Magic Hour MCP at `https://mcp.magichour.ai/` or use an existing Magic Hour API integration. Use the [connection guide](https://github.com/magichourhq/skills/blob/main/docs/quickstart.md#connect-once) if needed. Verify access with `get_account_info` and discover live tool schemas before generating. Never invent model IDs, voice names or credit costs.

## Separate code layers from paid generative shots

Do not spend Magic Hour credits on scenes that React renders more cleanly and for free.

- **Keep in Remotion React:** title cards, kinetic typography, product UI mockups, metrics, charts, lower thirds, logos, captions and clean transitions.
- **Generate with Magic Hour:** voiceovers (`ai_voice_generator_create_audio` or `ai_voice_cloner_create_audio`), custom hero stills (`generate_image` or `edit_image`), animated B-roll (`create_video_from_image`), talking presenters (`create_talking_photo`) and lip-synced footage (`create_lip_sync_video`).

Check the cache first. Estimate only new assets before starting any jobs.

- For each narration beat, call `estimate_audio` with `tool` set to `ai-voice-generator` or `ai-voice-cloner` and `character_count` set to the length of that beat's final `style.prompt`.
- Use `estimate_image` for stills and `estimate_video` for supported video tools such as `image-to-video`. For talking photos and lip sync, use the [published rates](https://docs.magichour.ai/api-reference/models) for the selected mode and duration or frame count. If you can't verify a cost, pause that job.

Total the estimates and respect the user's budget. If no spending limit is set, state the expected assets and estimated credits before submitting paid jobs.

## Generate assets outside React and cache them by content hash

Never call the Magic Hour API inside a Remotion React component, `useEffect`, or render hook. Remotion renders frames across multiple workers and reloads frequently in Remotion Studio, which would trigger duplicate paid jobs.

Follow the caching workflow in [asset caching and timing](references/asset-caching-and-timing.md):

1. Keep job records in a private, untracked `.magic-hour/manifest.json` outside Remotion's public directory. Put only media intended for the bundle in `public/magic-hour/` and load it with `staticFile("magic-hour/...")`.
2. Look up each asset by slot and input hash. Reuse a matching, decodable file for code, typography and timing edits.
3. If the file is missing or damaged, recover the matching job by `project_id`. Use the same ID after a timeout or an expired download link.
4. Before each new job, save its input hash and a unique `Idempotency-Key` when the tool supports one. Send that key on the first request. Save `project_id` immediately on acceptance. If the request times out without an ID, [reconcile it before retrying](references/asset-caching-and-timing.md#recover-an-interrupted-request).
5. After download, record the relative path, measured duration and actual credits charged.

## Build audio first, then lock frame durations

1. Finalize the script and check `voices_list` for an existing voice preset, or use an authorized reference recording with `ai_voice_cloner_create_audio`.
2. Generate only new narration beats, wait with `wait_for_audio_project` and download the audio into `public/magic-hour/`. Measure each beat's duration with `ffprobe` (or Remotion media metadata).
3. Compute each scene duration in frames from the measured audio length plus an intentional pause tail: `Math.ceil((durationSec + tailSec) * fps)`. Account for transition overlap so narration never clips at scene boundaries.
4. Generate or edit keyframe stills first (`generate_image` or `edit_image`), inspect them for layout, text safety and visual consistency, and then animate only the approved stills with `create_video_from_image` or `create_talking_photo`.
5. Place generated media under React overlay layers in `<Sequence>` blocks using `<OffthreadVideo>` (or `<Video>`) and `<Audio>` via `staticFile(...)`, keeping typography, brand marks and captions crisp in code.

## Verify the rendered output

1. Confirm `npx remotion render` succeeds without missing `staticFile` paths or network calls to Magic Hour during rendering.
2. Inspect rendered frames across scene transitions and overlay safe zones so titles and captions do not cover faces or key product details.
3. Verify audio sync, duration and endings on the final MP4. If the environment cannot play audio, state that listening check remains unverified.
4. Return the rendered MP4 path, the edited Remotion source files and the credits spent on this revision. Tell the user privately where to find the manifest for future edits.
