# Asset caching and timing for Remotion + Magic Hour

Read this reference before generating multi-scene media for a Remotion project.

## Deterministic asset manifest

Remotion [copies the public directory into its bundle](https://github.com/remotion-dev/remotion/blob/d9e394fc688d35288814e18ed7c04a7fd596e373/packages/bundler/src/bundle.ts#L374-L410). Keep the manifest at `.magic-hour/manifest.json` in the project root, outside the configured public directory. Exclude it from version control and shared exports.

Before starting any jobs, copy records from an existing `public/magic-hour/manifest.json` into the private manifest. If both files exist, reconcile their project IDs without overwriting accepted work. Verify the private copy before removing the old public manifest. Keep the media paths unchanged. If the old hash omitted an input, verify that input before reusing the asset or updating its hash.

Before sharing a build, confirm the public directory and the finished bundle contain no job records.

Example private record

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

1. Compute `hash` from the normalized generation parameters, including the tool, model, script or prompt, voice, audio settings, duration, resolution, aspect ratio and SHA-256 of any source files. Leave React layout and timing edits out of the hash.
2. Resume an interrupted job with the saved ID and `wait_for_video_project`, `wait_for_image_project` or `wait_for_audio_project`. For an expired link, retrieve the completed project by ID with `get_video_project`, `get_image_project` or `get_audio_project`. If recovery fails, report the failure before considering another paid job.
3. Never delete an accepted asset until its replacement is downloaded and verified.
4. Never embed API keys or temporary signed download URLs inside Remotion React components or `manifest.json`. Signed URLs expire; always download finished files into `public/magic-hour/`.

## Recover an interrupted request

If you have a project ID, retrieve that project. If creation timed out without an ID, check the original response and [your library](https://magichour.ai/my-library) first.

If you sent an `Idempotency-Key` less than 24 hours ago, the [same account, endpoint, body and key](https://docs.magichour.ai/integration/adding-api-to-your-app#safe-retries-with-idempotency-keys) can recover an accepted ID. Only retry within the original spending authorization. If the first request never arrived, a retry can start the job and spend credits. With no original key or an expired key, stop automatic retries until you can account for the first request.

## Frame-accurate timing with Remotion

1. Measure every downloaded audio and video file with `ffprobe` before writing `<Sequence>` durations. Do not assume a requested 5-second clip or script estimate matches exact media length.
2. Calculate scene frames from measured audio:

```ts
const sceneFrames = (audioSec: number, fps: number, tailSec = 0.35) =>
  Math.ceil((audioSec + tailSec) * fps);
```

3. If a generated B-roll clip is shorter than a narration beat, either generate a longer supported duration, pair it with a second cut or hold on a clean React layout/still transition. Never time-stretch talking-head or lip-sync clips to fit narration.
4. Keep captions derived from the measured spoken track in data/JSON so wording edits or localized tracks only regenerate the changed audio slot, leaving unrelated video slots cached.
