---
name: agy-media
description: Use Antigravity CLI (agy) and Gemini's native multimodal capabilities to analyze or transcribe audio (WAV/MP3/M4A), understand video clips (MP4/MOV) with timestamps, OCR image-only or scanned PDFs, inspect screenshots/diagrams, extract structured JSON from media, or generate and edit images (generate_image). Use whenever the user needs audio transcription, video understanding, scanned PDF OCR, or image generation/editing that the current harness cannot perform natively.
---

# Antigravity Multimodal (`agy-media`)

Offload multimodal tasks where Antigravity CLI (`agy`) and Gemini have native superpowers—audio transcription, per-second video understanding, scanned PDF OCR, image/screenshot inspection, and image generation (`generate_image`)—through the shared bridge script.

## Locating the bridge script

Resolve the bridge command in order:

1. `../../scripts/agy-bridge.mjs` relative to this `SKILL.md` directory → `node "<BRIDGE>" ...`
2. `AGY_BRIDGE_SCRIPT` env var (if set) → `node "$AGY_BRIDGE_SCRIPT" ...`
3. `agy-bridge` on `PATH` (standalone skill install via `npm install -g git+https://github.com/CLYEH/agy-harnessless.git`) → `agy-bridge ...`

Run from the repository working directory (or pass `--cwd <dir>`).

## Execution rules

1. **Leave `--model` unset (mandatory for audio/video/image-gen):**
   - Do **not** pass `--model` unless the user explicitly demands a specific model slug. Audio, video, and `generate_image` require `agy`'s default Gemini model; non-Gemini models cannot read audio/video directly.
2. **Mount external media directories with `--add-dir`:**
   - Headless `agy` can only see directories passed via `--add-dir`.
   - If the target image, PDF, audio, or video file lives outside the current working directory, pass `--add-dir "<parent-directory>"` (repeatable for multiple folders) so `agy` can read it directly without copying files.
3. **Choose read-only vs `--write`:**
   - **Media analysis / OCR / transcription / video description:** omit `--write` (runs read-only with ephemeral `--settings` deny rules on `agy 1.5+` + `--mode plan --sandbox`).
   - **Image generation or editing (`generate_image` / saving derived files):** pass `--write` so `agy` can save the generated image to the requested output path.
4. **Structured extraction (optional):**
   - When the user wants structured data out of an image, PDF, audio clip, or video (for example invoice line items, timestamped scene logs, or QA checklists), pass `--json-schema <schema-json-or-file>` to guarantee schema-valid JSON output.

## Command templates

```bash
# Analyze / OCR / transcribe / describe video (read-only)
node "<BRIDGE>" run [--add-dir "<media-dir>"] "Transcribe ./recordings/call.wav with speaker timestamps"
node "<BRIDGE>" run [--add-dir "<media-dir>"] "Describe what happens each second in ./clips/demo.mp4"
node "<BRIDGE>" run [--add-dir "<media-dir>"] [--json-schema ./schema.json] "OCR and extract all table rows from ./docs/scan.pdf"

# Generate or edit an image (write-capable)
node "<BRIDGE>" run --write [--add-dir "<output-dir>"] "Use generate_image to create a clean flat icon of a green checkmark and save it to ./assets/check.png"
```

## Fidelity rules

- Present Antigravity's returned transcript, OCR text, video breakdown, or generated file path accurately without fabricating details.
- If `agy` fails or cannot be invoked, report the error verbatim and stop—do not invent fake transcriptions or OCR results.
- If `agy` is missing or unauthenticated, direct the user to run `$agy` (`node "<BRIDGE>" check`).
