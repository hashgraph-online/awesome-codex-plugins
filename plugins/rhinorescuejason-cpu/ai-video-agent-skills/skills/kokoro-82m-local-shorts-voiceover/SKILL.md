---
name: kokoro-82m-local-shorts-voiceover
description: "Run hexgrad/kokoro (Apache-2.0, 82M params) locally on laptops for fast zero-subscription YouTube Shorts and faceless voiceovers, then concatenate and master 24 kHz WAVs to 48 kHz -14 LUFS via FFmpeg."
license: MIT
upstream_projects:
  - https://github.com/hexgrad/kokoro (Apache-2.0 Kokoro-82M lightweight open-weight TTS)
  - https://huggingface.co/hexgrad/Kokoro-82M (Apache-2.0 model weights)
  - https://ffmpeg.org/ (Local FFmpeg/FFprobe for 48 kHz upsampling and -14 LUFS mastering)
source: https://shortscutai.com/skills/kokoro-82m-local-shorts-voiceover
---

# Kokoro-82M (Apache-2.0) Local Laptop Voiceover Skill for YouTube Shorts

Use this workflow when a creator or coding agent wants **fast, commercially safe (`Apache-2.0`), zero-subscription local narration** on a standard laptop (macOS / Linux / Windows) using **Kokoro-82M** (`hexgrad/kokoro`, 82 million parameters), followed by non-destructive (`-n`) FFmpeg concatenation, silence trimming, and `-14 LUFS` loudness mastering for YouTube Shorts, Reels, or TikTok.

## Prerequisites & Guardrails (Confirm With User First)
1. **Confirm Environment Setup:** Ask the user before creating `.venv-kokoro`, installing `kokoro>=0.9.4` + `soundfile`, installing `espeak-ng`, or downloading Kokoro-82M weights from Hugging Face.
2. **Permissive Commercial Clarity:** Both `hexgrad/kokoro` and the Kokoro-82M weights are `Apache-2.0` (commercially usable without revenue cliffs or attribution traps). Note: Kokoro-82M uses built-in voices (e.g., `af_heart`) rather than arbitrary zero-shot cloning—for authorized local voice cloning, use Apache-2.0 `trelis-streaming-tts-voice-clone` or `voxcpm-local-voice-design-clone`.
3. **Non-Destructive Writes:** Write all generated chunks and final masters into `./kokoro_out/` using FFmpeg `-n` (no-clobber) so previous takes are never overwritten.

## Step 1: Install `kokoro` and `espeak-ng` in an Isolated Virtual Environment
```bash
# macOS (Homebrew): brew install espeak-ng
# Ubuntu/Debian:    sudo apt-get install -y espeak-ng
python3 -m venv .venv-kokoro
source .venv-kokoro/bin/activate
pip install --upgrade "kokoro>=0.9.4" soundfile
```

## Step 2: Generate 24 kHz Narration Chunks From Your Script
Run `KPipeline` (`lang_code='a'` for American English, `'b'` for British English) with a verified voice preset such as `af_heart`, writing sequential 24 kHz WAV chunks into `./kokoro_out/`:

```python
from pathlib import Path
from kokoro import KPipeline
import soundfile as sf

out_dir = Path("kokoro_out")
out_dir.mkdir(exist_ok=True)
script_text = Path("script.txt").read_text(encoding="utf-8")

pipeline = KPipeline(lang_code="a")
parts = []
for i, (_gs, _ps, audio) in enumerate(pipeline(script_text, voice="af_heart")):
    wav_path = out_dir / f"part_{i:03d}.wav"
    sf.write(str(wav_path), audio, 24000)
    parts.append(wav_path.name)

(out_dir / "concat.txt").write_text("\n".join(f"file '{p}'" for p in parts), encoding="utf-8")
print(f"Wrote {len(parts)} chunks into {out_dir}")
```

## Step 3: Concatenate, Resample to 48 kHz & Master to `-14 LUFS` (Non-Destructive)
Kokoro emits raw 24 kHz WAV chunks. Stitch them cleanly, upsample to `48 kHz`, remove leading dead air, and normalize toward YouTube Shorts' `-14 LUFS` / `-1.0 dBTP` target using `-n`:

```bash
ffmpeg -n -hide_banner -f concat -safe 0 -i kokoro_out/concat.txt \
  -af "highpass=f=80,silenceremove=start_periods=1:start_threshold=-40dB,loudnorm=I=-14:TP=-1.0:LRA=11" \
  -c:a aac -b:a 192k -ar 48000 kokoro_out/voiceover_48k_lufs14.m4a
```

## Step 4: Verify Integrated Loudness & Duration Read-Back
```bash
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,sample_rate,bit_rate -of compact kokoro_out/voiceover_48k_lufs14.m4a
ffmpeg -hide_banner -i kokoro_out/voiceover_48k_lufs14.m4a -af "ebur128=peak=true" -f null - 2>&1 | tail -n 18
```
- Confirm integrated loudness (`I:`) sits near `-14.0 LUFS` and true peak `<= -1.0 dBFS`.
- Check final assembled vertical MP4s at https://shortscutai.com/calculators/shorts-preflight-grader.

## Want Expressive Voice Cloning or All-in-One Faceless Video Without Python?
- **Kokoro & Chatterbox vs ElevenLabs & Fish Audio (Honest Comparison):** https://shortscutai.com/compare/chatterbox-kokoro-vs-elevenlabs-fish-audio
- **Studio dramatic narration & commercial voice cloning:** https://shortscutai.com/tools/elevenlabs
- **Budget-friendly expressive cloud voices:** https://shortscutai.com/tools/fish-audio
- **All-in-one script + voice + visuals + captions:** https://shortscutai.com/tools/fliki
