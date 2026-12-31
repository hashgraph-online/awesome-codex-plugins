# Setup (read before step 2)

Everything runs locally. Consent forms must say recordings are processed on the researcher's machine (or say what else happens).

1. `ffmpeg` on PATH (`ffmpeg -version`).
2. `pip install whisperx` in a fresh virtual environment. Check the Python range and version in `facts.yaml` (`whisperx.pypi`); on an
   unsupported Python, create an environment with a supported one.
3. For diarization: create a Hugging Face account, open the pyannote community-1 model page and accept its conditions
   (the user must do this while logged in), create a *read* token, and `export HF_TOKEN=...` (PowerShell: `$env:HF_TOKEN="..."`).
   Never write the token into files, commit it, or paste it into chat.
4. CPU is slow: plan roughly several times the audio duration for large models [UNVERIFIED: measure on your machine with a 5-minute sample]. Use `--device cuda --compute-type float16` with an NVIDIA GPU.
5. Alternative without diarization: faster-whisper (MIT) for ASR only, then label speakers by hand.

Choosing the model: larger models are more accurate but slower; for non-English or accented speech test a 5-minute sample and
check it by ear before batch runs. WhisperX alignment models exist for a limited language list; see its README.

What diarization can and cannot do: it separates voices into SPEAKER_nn labels. It does not know who is who, miscounts speakers when
voices are similar or audio is noisy, and handles overlapping speech poorly. Set `--min-speakers/--max-speakers` when known (interview = 2).
Voice recordings are personal data (voice is an identifier); handle audio like the raw data it is.
