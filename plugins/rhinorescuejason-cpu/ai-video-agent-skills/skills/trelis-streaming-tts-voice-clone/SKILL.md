---
name: trelis-streaming-tts-voice-clone
description: "Set up Trelis/streaming-text-to-speech-1-en (Apache-2.0, Qwen3-TTS 0.6B) for 240ms real-time English voice cloning with SHA-256 verification, spoken-form preprocessing, and -14 LUFS FFmpeg mastering."
license: MIT
upstream_projects:
  - https://huggingface.co/Trelis/streaming-text-to-speech-1-en (Apache-2.0 240ms clocked English streaming TTS & multi-accent voice cloning)
  - https://huggingface.co/Qwen/Qwen3-TTS-Tokenizer-12Hz (Apache-2.0 12Hz audio tokenizer)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe -14 LUFS mastering & voice-reference prep)
source: https://shortscutai.com/skills/trelis-streaming-tts-voice-clone
---

# Trelis Streaming TTS (Apache-2.0) Real-Time English Voiceover & Clone Skill

Use this workflow when a developer or English-language creator wants a **permissive Apache-2.0** local streaming TTS model (`Trelis/streaming-text-to-speech-1-en`, built on `Qwen/Qwen3-TTS-12Hz-0.6B-Base`) that emits **24 kHz audio on an 80 ms frame clock with a fixed 240 ms (3-tick) lookahead**, stops cleanly on 1–3 word turns without trailing babble, and preserves global English accents (British, Irish, Scottish, Australian, Indian, Canadian, South African, American) from a 3–10 second reference clip.

## Scope & Guardrails (Confirm With User First)
1. **Consent & Voice Rights:** Only clone your own voice or voices with explicit written permission.
2. **English-Only Scope:** `Trelis/streaming-text-to-speech-1-en` is strictly English-only. For multilingual narration/dubbing, use Apache-2.0 `voxcpm-local-voice-design-clone` or cloud TTS (ElevenLabs / Fish Audio).
3. **Safetensors Integrity:** Upstream weights ship strictly as `.safetensors` with `SHA256SUMS.txt` (zero pickle files) — verify hashes before loading.
4. **Non-Destructive Audio Writes:** Always pass `-n` (no-clobber) to FFmpeg when trimming reference clips or mastering exported WAVs into `./tts_out/`.

## Step 1: Prepare a Clean Isolated Python Environment & Verify Weights
The official Hugging Face Space (`Trelis/streaming-text-to-speech-1-en`) pins `torch>=2.6`, `transformers==5.27.1`, `safetensors`, `huggingface-hub`, `soundfile`, `scipy`, and `soxr`:
```bash
python3 -m venv .venv-trelis-tts
source .venv-trelis-tts/bin/activate
pip install --upgrade "torch>=2.6" "transformers==5.27.1" "safetensors>=0.4" "huggingface-hub>=2.4.0" "numpy>=2.0" "scipy>=1.14" "soundfile>=0.13" "soxr>=0.5"
```
Download the model snapshot + pinned audio tokenizer (`Qwen/Qwen3-TTS-Tokenizer-12Hz` rev `7dd38ad4e9bad454aae9cd937d0cd577604fe229`) and verify `SHA256SUMS.txt`:
```bash
python3 - <<'PY'
from huggingface_hub import snapshot_download
model_dir = snapshot_download("Trelis/streaming-text-to-speech-1-en", revision="d896c53277a6cdca8d5e429cf6ee1699470a4f25")
tok_dir = snapshot_download("Qwen/Qwen3-TTS-Tokenizer-12Hz", revision="7dd38ad4e9bad454aae9cd937d0cd577604fe229")
print("MODEL_DIR:", model_dir)
print("TOKENIZER_DIR:", tok_dir)
PY
# Verify safetensors integrity inside MODEL_DIR
(cd "<MODEL_DIR>" && shasum -a 256 -c SHA256SUMS.txt)
```

## Step 2: Prepare Your 3–10s Voice Reference (or Use a Bundled Voice)
- **Fast zero-prep start:** Use one of the 3 bundled voices inside `<MODEL_DIR>/voices/`: `aoife.flac` (Irish), `oliver.flac` (British), or `maya.flac` (American).
- **Custom voice cloning (3–10s clean English clip):** Trim and resample an authorized clean speech sample to mono 24 kHz WAV non-destructively (`-n`) and prepare its exact verbatim transcript for high-fidelity ICL mode (`lead_mode="icl_multiturn"`, `lead_frames=3`):
```bash
mkdir -p tts_out
ffmpeg -n -i raw_ref_voice.wav -ss 0 -t 8 \
  -af "highpass=f=80,silenceremove=start_periods=1:start_threshold=-40dB" \
  -ac 1 -ar 24000 -c:a pcm_s16le tts_out/ref_voice_24k.wav
```

## Step 3: Normalize Script to Spoken-Form English & Run Recommended Settings
Because clocked 240 ms streaming emits audio before seeing the end of a sentence, normalize numbers, prices, and codes to spoken English before streaming (e.g., `"twenty-four dollars and fifty cents"` instead of `"$24.50"`, `"order seven seven four nine"` instead of `"order #7749"`), keeping natural punctuation (`!`, `?`, `...`) and optional fillers (`um`, `uh`, `hmm`).

Use the upstream recommended production parameters from the model card (alongside the reference runtime modules `delayed_streams_mouth.py` / `en_spoken_normalizer.py` published in the official Space `https://huggingface.co/spaces/Trelis/streaming-text-to-speech-1-en`):
- `lead_mode="icl_multiturn"`, `lead_frames=3` (240 ms lookahead, 80 ms frame clock, 24 kHz output)
- `do_sample=True`, `temperature=0.80`, `top_k=50`, `repetition_penalty=1.05`, `subtalker_dosample=False`

## Step 4: Upsample & Master Rendered 24 kHz Narration to `-14 LUFS` for Shorts/YouTube
Once your narration WAV (`tts_out/narration_24k.wav`) is rendered, resample to `48 kHz` and master non-destructively (`-n`) toward `-14 LUFS` / `-1.0 dBTP`:
```bash
ffmpeg -n -i tts_out/narration_24k.wav \
  -af "highpass=f=80,loudnorm=I=-14:TP=-1.0:LRA=11" \
  -c:a aac -b:a 192k -ar 48000 tts_out/narration_48k_lufs14.m4a
ffmpeg -hide_banner -i tts_out/narration_48k_lufs14.m4a -af "ebur128=peak=true" -f null - 2>&1 | tail -n 10
```

## Need Multilingual Voices or Zero-GPU Cloud Narration?
- **Full comparison (Trelis Streaming TTS vs ElevenLabs & Fish Audio):** https://shortscutai.com/compare/trelis-streaming-tts-vs-elevenlabs-fish-audio
- **Estimate monthly voiceover costs free:** https://shortscutai.com/calculators/ai-voiceover-cost-calculator
- **Flagship multilingual cloud narration:** https://shortscutai.com/tools/elevenlabs
- **Lower-cost expressive cloud voiceovers:** https://shortscutai.com/tools/fish-audio
- **All-in-one script-to-video + narration:** https://shortscutai.com/tools/fliki
