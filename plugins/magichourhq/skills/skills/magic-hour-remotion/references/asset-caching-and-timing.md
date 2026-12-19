# Asset caching and timing for Remotion + Magic Hour

Read this reference before generating multi-scene media for a Remotion project.

## Deterministic asset manifest

Keep one committed or local manifest at `public/magic-hour/manifest.json` next to the downloaded files:

```json
{
  "fps": 30,
  "assets": {
    "narration-intro": {
      "kind": "audio",
      "hash": "sha256-of-normalized-inputs",
      "project_id": "cmv...",
      "file": "magic-hour/narration-intro.mp3",
      "duration_seconds": 4.62,
      "credits_charged": 12
    },
    "hero-broll": {
      "kind": "video",
      "hash": "sha256-of-normalized-inputs",
      "project_id": "cmv...",
      "file": "magic-hour/hero-broll.mp4",
      "duration_seconds": 5.0,
      "width": 1280,
      "height": 720,
      "credits_charged": 120
    }
  }
}
```

Rules for safe reuse:

1. Compute `hash` from the normalized generation parameters (tool name, model, prompt, duration, resolution, aspect ratio and SHA-256 of any input image or audio file).
2. Save `project_id` to the manifest as soon as creation returns, before polling completes. If a session stops mid-poll, recover the output with `wait_for_video_project`, `wait_for_image_project` or `wait_for_audio_project`.
3. Never delete an accepted asset until its replacement is downloaded and verified.
4. Never embed API keys or temporary signed download URLs inside Remotion React components or `manifest.json`. Signed URLs expire; always download finished files into `public/magic-hour/`.

## Frame-accurate timing with Remotion

1. Measure every downloaded audio and video file with `ffprobe` before writing `<Sequence>` durations. Do not assume a requested 5-second clip or script estimate matches exact media length.
2. Calculate scene frames from measured audio:

```ts
const sceneFrames = (audioSec: number, fps: number, tailSec = 0.35) =>
  Math.ceil((audioSec + tailSec) * fps);
```

3. If a generated B-roll clip is shorter than a narration beat, either generate a longer supported duration, pair it with a second cut or hold on a clean React layout/still transition. Never time-stretch talking-head or lip-sync clips to fit narration.
4. Keep captions derived from the measured spoken track in data/JSON so wording edits or localized tracks only regenerate the changed audio slot, leaving unrelated video slots cached.
