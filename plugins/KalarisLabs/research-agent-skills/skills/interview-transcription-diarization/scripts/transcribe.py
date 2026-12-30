"""Run WhisperX (ASR + word alignment + optional pyannote diarization) on interview audio, locally.

It builds the `whisperx` command, checks prerequisites and runs it. Nothing is uploaded: models run on this machine
(the Hugging Face token is only used to download gated diarization weights).

Usage:
  python transcribe.py interview01.wav --language en --diarize --min-speakers 2 --max-speakers 2 --out-dir transcripts
  python transcribe.py interview01.wav --diarize --dry-run          # print the command, run nothing

Environment: HF_TOKEN (read token) is required for --diarize. By default it stays in the environment, where
huggingface_hub reads it, so it never appears in the process list. Some WhisperX versions only accept the token as
`--hf_token`; pass --token-in-argv for those (the token is then visible to other users of the machine while the
command runs). The dry-run always prints the token masked.

Exit codes: 0 done (or dry-run), 1 whisperx ran and failed, 2 usage/prerequisite error (whisperx or ffmpeg missing,
no token for --diarize, input missing). Install hints are printed on exit 2.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

AUDIO_EXT = {".wav", ".mp3", ".m4a", ".flac", ".ogg", ".mp4", ".mkv", ".webm"}


def build(a: argparse.Namespace, token: str | None) -> list[str]:
    cmd = ["whisperx", str(a.audio), "--model", a.model, "--output_dir", a.out_dir, "--output_format", "json",
           "--compute_type", a.compute_type, "--device", a.device]
    if a.language:
        cmd += ["--language", a.language]
    if a.diarize:
        cmd += ["--diarize"]
        if a.min_speakers:
            cmd += ["--min_speakers", str(a.min_speakers)]
        if a.max_speakers:
            cmd += ["--max_speakers", str(a.max_speakers)]
        if a.token_in_argv:
            cmd += ["--hf_token", token or ""]
    return cmd


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio")
    ap.add_argument("--model", default="large-v2", help="whisper model name (default large-v2, as in the WhisperX README)")
    ap.add_argument("--language", help="ISO code, e.g. en. Set it: auto-detect can pick wrongly on short or noisy audio")
    ap.add_argument("--diarize", action="store_true")
    ap.add_argument("--min-speakers", type=int)
    ap.add_argument("--max-speakers", type=int)
    ap.add_argument("--out-dir", default="transcripts")
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    ap.add_argument("--compute-type", default="int8", help="int8 for CPU, float16 for CUDA")
    ap.add_argument("--token-in-argv", action="store_true",
                    help="pass HF_TOKEN as --hf_token (visible in the process list); only if your WhisperX needs it")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    audio = Path(a.audio)
    if not audio.is_file() or audio.suffix.lower() not in AUDIO_EXT:
        print(f"error: {a.audio} is not an existing audio/video file ({', '.join(sorted(AUDIO_EXT))})", file=sys.stderr)
        return 2
    token = os.environ.get("HF_TOKEN")
    if a.diarize and not token:
        print("error: --diarize needs HF_TOKEN in the environment (Hugging Face read token) and acceptance of the pyannote "
              "model user conditions on huggingface.co. See references/setup.md", file=sys.stderr)
        return 2
    cmd = build(a, token)
    if a.dry_run:
        print(" ".join("***" if i and cmd[i - 1] == "--hf_token" else c for i, c in enumerate(cmd)))
        return 0
    if not shutil.which("whisperx"):
        print("error: whisperx not installed. Install: pip install whisperx (see references/setup.md; Python 3.10-3.13 per PyPI at "
              "verification time)", file=sys.stderr)
        return 2
    if not shutil.which("ffmpeg"):
        print("error: ffmpeg not found on PATH. Install ffmpeg first (e.g. winget install ffmpeg / apt install ffmpeg)", file=sys.stderr)
        return 2
    Path(a.out_dir).mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "HF_TOKEN": token} if token else os.environ.copy()
    return 0 if subprocess.run(cmd, env=env).returncode == 0 else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
