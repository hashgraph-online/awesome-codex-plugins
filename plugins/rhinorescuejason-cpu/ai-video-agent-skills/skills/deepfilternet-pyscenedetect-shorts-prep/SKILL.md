---
name: deepfilternet-pyscenedetect-shorts-prep
description: "Clean noisy 48 kHz voice tracks locally with Rikorose/DeepFilterNet (MIT/Apache-2.0) and map exact shot cuts with Breakthrough/PySceneDetect (BSD-3-Clause) before clipping or captioning YouTube Shorts."
license: MIT
upstream_projects:
  - https://github.com/Rikorose/DeepFilterNet (MIT / Apache-2.0 dual-licensed 48 kHz neural speech enhancement)
  - https://github.com/Breakthrough/PySceneDetect (BSD-3-Clause Python/OpenCV shot cut & scene detection CLI)
  - https://ffmpeg.org/ (Required local FFmpeg/FFprobe for non-destructive extraction, remux, and -14 LUFS audit)
source: https://shortscutai.com/skills/deepfilternet-pyscenedetect-shorts-prep
---

# DeepFilterNet + PySceneDetect Local Shorts Prep Skill (Denoise & Shot Cuts)

Use this pre-processing workflow before slicing or captioning noisy podcasts, room-echo talking-head takes, or multi-camera recordings: **DeepFilterNet** (`Rikorose/DeepFilterNet`, MIT / Apache-2.0 dual-licensed) suppresses background noise at native `48 kHz` locally, while **PySceneDetect** (`Breakthrough/PySceneDetect`, BSD-3-Clause, `v0.7.4`) exports an exact CSV cut list (`list-scenes`) and optional non-destructive scene splits so downstream clipping or captioning never cuts mid-transition.

## Prerequisites & Guardrails (Confirm With User First)
1. **Confirm Tool Installation:** Ask the user before installing Python packages (`deepfilternet`, `scenedetect`) into `.venv-prep` or downloading the pre-compiled Rust `deep-filter` binary from GitHub Releases.
2. **48 kHz WAV Requirement for DeepFilterNet:** Both `deep-filter` (Rust binary) and `deepFilter` (Python CLI) operate on **`48 kHz` `.wav`** audio. Extract and resample the source audio to `48 kHz` WAV first rather than passing raw MP4 directly.
3. **Non-Destructive Rule:** Always write all artifacts into `./prep_out/` and pass `-n` (no-clobber) to FFmpeg so the original camera/podcast master is never modified.

## Step 1: Install PySceneDetect & DeepFilterNet
- **Shot Cut Detection (BSD-3-Clause):**
```bash
python3 -m venv .venv-prep
source .venv-prep/bin/activate
pip install --upgrade scenedetect
```
- **48 kHz Neural Speech Denoising (MIT / Apache-2.0 — choose one):**
  - *Zero-Python Rust binary (fastest):* Download `deep-filter` from `https://github.com/Rikorose/DeepFilterNet/releases/`.
  - *Python wheel:* `pip install deepfilternet` (after installing CPU/CUDA `torch` & `torchaudio`).

## Step 2: Detect Shot Cuts & Export Scene Map (Read-Only Analysis First)
Inspect scene boundaries into `./prep_out/` before splitting or re-encoding:
```bash
mkdir -p prep_out
scenedetect -i input_master.mp4 detect-content list-scenes -o prep_out/
```
*(Optional: add `split-video -o prep_out/scenes/` only when the user asks to split every detected shot into separate MP4 files.)*

## Step 3: Extract 48 kHz Audio, Denoise With DeepFilterNet & Remux Non-Destructively
1. Extract a `48 kHz` WAV from `input_master.mp4` (`-n` no-clobber):
```bash
ffmpeg -n -hide_banner -i input_master.mp4 -vn -ac 1 -ar 48000 -c:a pcm_s16le prep_out/raw_48k.wav
```
2. Run DeepFilterNet on `prep_out/raw_48k.wav`:
```bash
# Using the pre-compiled Rust binary:
deep-filter prep_out/raw_48k.wav -o prep_out/denoised/
# OR using the Python wheel CLI:
# deepFilter prep_out/raw_48k.wav -o prep_out/denoised/
```
3. Master the cleaned voice to `-14 LUFS` and mux cleanly with the original video stream (`-c:v copy` — zero video quality loss):
```bash
ffmpeg -n -hide_banner -i input_master.mp4 -i prep_out/denoised/raw_48k.wav \
  -map 0:v:0 -map 1:a:0 -c:v copy \
  -af "highpass=f=80,loudnorm=I=-14:TP=-1.0:LRA=11" \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart \
  prep_out/master_clean_lufs14.mp4
```

## Step 4: Verify Clean Stream Specs & Loudness Read-Back
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,codec_name,width,height,sample_rate -of compact prep_out/master_clean_lufs14.mp4
ffmpeg -hide_banner -i prep_out/master_clean_lufs14.mp4 -af "ebur128=peak=true" -f null - 2>&1 | tail -n 18
```
- Feed `prep_out/master_clean_lufs14.mp4` + `prep_out/*-Scenes.csv` into your clipping or captioning workflow, or audit any final vertical Short free at https://shortscutai.com/calculators/shorts-preflight-grader.

## Prefer Zero-Setup Browser Clipping & Captions Instead of Local Pipelines?
- **Automated long-to-short clipping on Web, iPhone & Android:** https://shortscutai.com/tools/klap
- **Multi-speaker podcast clipping & split-screen layouts:** https://shortscutai.com/tools/vizard
- **3-minute viral dynamic captions & B-roll finishing:** https://shortscutai.com/tools/submagic
