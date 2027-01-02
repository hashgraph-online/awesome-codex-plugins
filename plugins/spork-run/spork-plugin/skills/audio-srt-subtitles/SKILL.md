---
name: audio-srt-subtitles
description: "Transcribe podcasts, meetings, and video audio to clean text, word-level timestamps, SRT/VTT captions, or English translation using zero-retention Whisper Large v3 Turbo."
maintainer: Spork
---

# Audio Transcription, SRT/VTT Captions & Translation

Use this workflow when turning audio recordings, podcasts, customer interviews, or video tracks into transcripts, synchronized SRT/VTT subtitle files, or English translations without storing audio files on third-party servers.

## Audio Pipeline Best Practices

1. **Choose the right output format up front.** Request `srt` for video editors (Premiere, DaVinci, CapCut, FFmpeg burn-in), `vtt` for HTML5 `<track>` web players, or `json` with word-level timestamps for karaoke/highlight captions and clickable search indexes.
2. **Pass a language hint when known.** Specifying `language` improves domain-jargon accuracy and reduces latency on short clips; leave omitted for automatic detection.
3. **Translate non-English media in one pass.** Use Whisper's native translation mode (`task: "translate"`) to go straight from source audio to English text or English SRT/VTT captions.
4. **Extract audio before uploading large videos.** Strip video frames with `ffmpeg -i input.mp4 -vn -ac 1 -ar 16000 -b:a 48k audio.mp3` so a 200 MB video becomes a tiny, fast-uploading audio track.
5. **Respect privacy.** Prefer zero-retention transcription pipelines that never persist customer audio or train models on uploaded recordings.

## Running This Pipeline With Spork

Spork runs zero-retention **Whisper Large v3 Turbo** at `POST /v1/transcribe` (1 credit/minute = $0.005/min = $0.30/hr; failed calls cost $0) over REST, 7 zero-dependency SDKs, CLI, and OAuth 2.1 MCP (`https://mcp.spork.run/mcp`).

### Over MCP (AI Agents)
- Call `transcribe_audio` with `{ "audio_url": "https://...", "response_format": "srt" }` (or `"vtt"` / `"json"`).
- Add `"task": "translate"` to translate non-English audio into English.

### Over CLI (`@spork-run/cli`)
```bash
npx @spork-run/cli transcribe ./episode.mp3 --format srt -o episode.srt
```

### Over TypeScript SDK (`@spork-run/sdk`)
```ts
import { SporkClient } from "@spork-run/sdk";

const spork = new SporkClient({ autoIdempotencyKey: true });
const srt = await spork.transcribeRaw({
  audio_url: "https://spork.run/samples/jfk-moon.mp3",
  response_format: "srt",
});
```

## References
- Audio-to-SRT captions playbook: https://spork.run/guides/audio-to-srt-captions-and-translation
- Audio transcription API docs: https://spork.run/tools/audio-transcription-api
