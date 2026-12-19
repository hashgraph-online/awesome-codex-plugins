---
name: magic-hour-remotion
description: Build and render programmatic Remotion videos paired with Magic Hour voiceovers, talking portraits, edited stills and animated B-roll clips. Use when building a Remotion composition in Claude Code, Cursor, Codex or Gemini CLI and Magic Hour is the chosen media provider.
license: MIT
metadata:
  author: magichourhq
  version: "1.0.0"
---

# Magic Hour Remotion video

Pair Remotion with Magic Hour so code owns layout, typography, UI callouts, captions and exact timing, while Magic Hour owns photorealistic B-roll, talking portraits, edited product imagery and narration.

Connect to the hosted Magic Hour MCP at `https://mcp.magichour.ai/` or use an existing Magic Hour API integration. Use the [connection guide](https://github.com/magichourhq/skills/blob/main/docs/quickstart.md#connect-once) if needed. Verify access with `get_account_info` and discover live tool schemas before generating. Never invent model IDs, voice names or credit costs; call `voices_list`, `estimate_image` and `estimate_video` when planning spend.

## Separate code layers from paid generative shots

Do not spend Magic Hour credits on scenes that React renders more cleanly and for free.

- **Keep in Remotion React:** title cards, kinetic typography, product UI mockups, metrics, charts, lower thirds, logos, captions and clean transitions.
- **Generate with Magic Hour:** voiceovers (`ai_voice_generator_create_audio` or `ai_voice_cloner_create_audio`), custom hero stills (`generate_image` or `edit_image`), animated B-roll (`create_video_from_image`), talking presenters (`create_talking_photo`) and lip-synced footage (`create_lip_sync_video`).

Budget the full composition up front. If no spending limit is set, state the expected assets and estimated credits before submitting paid jobs.

## Generate assets outside React and cache them by content hash

Never call the Magic Hour API inside a Remotion React component, `useEffect`, or render hook. Remotion renders frames across multiple workers and reloads frequently in Remotion Studio, which would trigger duplicate paid jobs.

Follow the caching workflow in [asset caching and timing](references/asset-caching-and-timing.md):

1. Store downloaded Magic Hour files under `public/magic-hour/` and reference them with Remotion `staticFile("magic-hour/...")`.
2. Record every submitted job in `public/magic-hour/manifest.json` keyed by asset slot and a deterministic hash of its prompt, model, duration, resolution and source-file hash, alongside the Magic Hour `project_id`, local relative path, measured duration in seconds and credits charged.
3. Persist `project_id` immediately when a job starts. On an interrupted wait, resume with `wait_for_audio_project`, `wait_for_image_project` or `wait_for_video_project` instead of starting another paid job.
4. Before generating any slot, check `public/magic-hour/manifest.json` and confirm the local file exists and decodes cleanly. Skip generation on a matching hash so code, typography and timing edits cost zero credits.

## Build audio first, then lock frame durations

1. Finalize the script and check `voices_list` for an existing voice preset, or use an authorized reference recording with `ai_voice_cloner_create_audio`.
2. Generate each narration beat, wait with `wait_for_audio_project`, download the audio file into `public/magic-hour/`, and measure its real duration with `ffprobe` (or Remotion media metadata).
3. Compute each scene duration in frames from the measured audio length plus an intentional pause tail: `Math.ceil((durationSec + tailSec) * fps)`. Account for transition overlap so narration never clips at scene boundaries.
4. Generate or edit keyframe stills first (`generate_image` or `edit_image`), inspect them for layout, text safety and visual consistency, and then animate only the approved stills with `create_video_from_image` or `create_talking_photo`.
5. Place generated media under React overlay layers in `<Sequence>` blocks using `<OffthreadVideo>` (or `<Video>`) and `<Audio>` via `staticFile(...)`, keeping typography, brand marks and captions crisp in code.

## Verify the rendered output

1. Confirm `npx remotion render` succeeds without missing `staticFile` paths or network calls to Magic Hour during rendering.
2. Inspect rendered frames across scene transitions and overlay safe zones so titles and captions do not cover faces or key product details.
3. Verify audio sync, duration and endings on the final MP4. If the environment cannot play audio, state that listening check remains unverified.
4. Return the rendered MP4 path, the edited Remotion source files, `public/magic-hour/manifest.json` and the actual credits spent so future copy or styling revisions reuse the cached media at zero generation cost.
