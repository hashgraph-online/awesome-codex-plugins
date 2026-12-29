"""Local client-side TTS synthesizer for walkie-talkie milestone check-ins.

Runs strictly on the developer's machine so server TTS stays paused (ADR 008)
and incurs zero Telbox inference COGS:
  - macOS: ``/usr/bin/say`` -> ``/usr/bin/afconvert`` AAC ``.m4a`` (``audio/mp4``)
    with automatic fallback to 16-bit PCM WAV (``audio/wav``).
  - Linux / BSD: ``espeak-ng`` or ``espeak`` -> 16-bit PCM WAV (``audio/wav``).
  - Headless / unavailable: returns :class:`WalkieFallback` so the caller degrades
    cleanly to a text card without failing the milestone check-in.
"""

from __future__ import annotations

import base64
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAX_WALKIE_BYTES = 2 * 1024 * 1024
MAX_WALKIE_DURATION_S = 120.0
MAX_SPOKEN_CHARS = 700
_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_FENCED_BLOCK_RE = re.compile(r"```[\s\S]*?```")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_MARKDOWN_DECOR_RE = re.compile(r"[*_#~>|]+")
_MULTI_SPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class WalkieClip:
    data: bytes
    mime_type: str
    duration_seconds: float
    language: str
    backend: str

    def to_mcp_voice_audio(self) -> dict[str, Any]:
        return {
            "mime_type": self.mime_type,
            "data_base64": base64.b64encode(self.data).decode("ascii"),
            "duration_seconds": round(self.duration_seconds, 3),
            "language": self.language,
        }


@dataclass(frozen=True)
class WalkieFallback:
    reason: str


def detect_speech_language(text: str) -> str:
    """Return ``'ar'`` when Arabic script characters appear, else ``'en'``."""
    return "ar" if _ARABIC_CHAR_RE.search(text) else "en"


def speech_script_from_markdown(text: str, *, max_chars: int = MAX_SPOKEN_CHARS) -> str:
    """Convert a markdown milestone card into concise, natural spoken text."""
    cleaned = _FENCED_BLOCK_RE.sub(" See the code block in Telbox. ", text)
    cleaned = _INLINE_CODE_RE.sub(r"\1", cleaned)
    cleaned = _MARKDOWN_DECOR_RE.sub(" ", cleaned)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    clipped = cleaned[: max_chars - 24].rsplit(" ", 1)[0].rstrip(".,;:")
    return f"{clipped}. See Telbox for details."


def detect_local_tts_backend() -> str | None:
    if sys.platform == "darwin" and shutil.which("say"):
        return "macos_say"
    if shutil.which("espeak-ng"):
        return "espeak-ng"
    if shutil.which("espeak"):
        return "espeak"
    return None


def _wav_duration_seconds(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            if rate <= 0 or frames <= 0:
                return None
            return frames / float(rate)
    except (OSError, wave.Error):
        return None


def _afinfo_duration_seconds(path: Path) -> float | None:
    afinfo = shutil.which("afinfo")
    if not afinfo:
        return None
    try:
        proc = subprocess.run(
            [afinfo, str(path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=5.0,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    m = re.search(r"estimated duration:\s*([0-9]+(?:\.[0-9]+)?)\s*sec", proc.stdout)
    if not m:
        return None
    val = float(m.group(1))
    return val if val > 0 else None


def _synthesize_macos(
    spoken: str,
    *,
    language: str,
    preferred_voice: str | None,
) -> WalkieClip | WalkieFallback:
    say_bin = shutil.which("say")
    afconvert_bin = shutil.which("afconvert")
    if not say_bin:
        return WalkieFallback("macos_say_missing")

    with tempfile.TemporaryDirectory(prefix="telbox-walkie-") as tmp_dir:
        tmp = Path(tmp_dir)
        aiff_path = tmp / "speech.aiff"
        cmd = [say_bin]
        if preferred_voice:
            cmd.extend(["-v", preferred_voice])
        elif language == "ar":
            # Use system default Arabic voice when installed; fall back cleanly if absent
            cmd.extend(["-v", "Majed"])
        cmd.extend(["-o", str(aiff_path), "--", spoken])

        try:
            res = subprocess.run(cmd, check=False, capture_output=True, text=True, timeout=20.0)
            if res.returncode != 0 and preferred_voice is None and language == "ar":
                # Retry without voice pin if 'Majed' is not installed on this Mac
                res = subprocess.run(
                    [say_bin, "-o", str(aiff_path), "--", spoken],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=20.0,
                )
        except (OSError, subprocess.SubprocessError) as exc:
            return WalkieFallback(f"macos_say_failed:{type(exc).__name__}")

        if res.returncode != 0 or not aiff_path.is_file():
            return WalkieFallback("macos_say_nonzero")

        if afconvert_bin:
            # Measure exact PCM duration via WAV first, then prefer compact AAC .m4a
            wav_path = tmp / "speech.wav"
            m4a_path = tmp / "speech.m4a"
            try:
                subprocess.run(
                    [afconvert_bin, "-f", "WAVE", "-d", "LEI16@22050", str(aiff_path), str(wav_path)],
                    check=False,
                    capture_output=True,
                    timeout=10.0,
                )
            except (OSError, subprocess.SubprocessError):
                pass
            wav_dur = _wav_duration_seconds(wav_path) if wav_path.is_file() else None

            try:
                aac = subprocess.run(
                    [afconvert_bin, "-f", "m4af", "-d", "aac", str(aiff_path), str(m4a_path)],
                    check=False,
                    capture_output=True,
                    timeout=10.0,
                )
            except (OSError, subprocess.SubprocessError):
                aac = None

            if aac is not None and aac.returncode == 0 and m4a_path.is_file():
                m4a_bytes = m4a_path.read_bytes()
                dur = _afinfo_duration_seconds(m4a_path) or wav_dur
                if (
                    len(m4a_bytes) >= 12
                    and m4a_bytes[4:8] == b"ftyp"
                    and len(m4a_bytes) <= MAX_WALKIE_BYTES
                    and dur is not None
                ):
                    clamped = max(0.1, min(MAX_WALKIE_DURATION_S, dur))
                    return WalkieClip(
                        data=m4a_bytes,
                        mime_type="audio/mp4",
                        duration_seconds=clamped,
                        language=language,
                        backend="macos_say_aac",
                    )

            if wav_path.is_file() and wav_dur is not None:
                wav_bytes = wav_path.read_bytes()
                if len(wav_bytes) <= MAX_WALKIE_BYTES and wav_bytes[:4] == b"RIFF":
                    clamped = max(0.1, min(MAX_WALKIE_DURATION_S, wav_dur))
                    return WalkieClip(
                        data=wav_bytes,
                        mime_type="audio/wav",
                        duration_seconds=clamped,
                        language=language,
                        backend="macos_say_wav",
                    )

        return WalkieFallback("macos_transcode_unavailable")


def _synthesize_espeak(
    spoken: str,
    *,
    binary_name: str,
    language: str,
    preferred_voice: str | None,
) -> WalkieClip | WalkieFallback:
    espeak_bin = shutil.which(binary_name)
    if not espeak_bin:
        return WalkieFallback(f"{binary_name}_missing")
    voice = preferred_voice or ("ar" if language == "ar" else "en")
    with tempfile.TemporaryDirectory(prefix="telbox-walkie-") as tmp_dir:
        wav_path = Path(tmp_dir) / "speech.wav"
        try:
            proc = subprocess.run(
                [espeak_bin, "-v", voice, "-w", str(wav_path), "--", spoken],
                check=False,
                capture_output=True,
                timeout=15.0,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return WalkieFallback(f"{binary_name}_failed:{type(exc).__name__}")
        if proc.returncode != 0 or not wav_path.is_file():
            return WalkieFallback(f"{binary_name}_nonzero")
        dur = _wav_duration_seconds(wav_path)
        wav_bytes = wav_path.read_bytes()
        if dur is None or len(wav_bytes) > MAX_WALKIE_BYTES or wav_bytes[:4] != b"RIFF":
            return WalkieFallback(f"{binary_name}_invalid_wav")
        return WalkieClip(
            data=wav_bytes,
            mime_type="audio/wav",
            duration_seconds=max(0.1, min(MAX_WALKIE_DURATION_S, dur)),
            language=language,
            backend=binary_name,
        )


def synthesize_walkie_audio(
    text: str,
    *,
    language: str | None = None,
    preferred_voice: str | None = None,
    enabled: bool = True,
) -> WalkieClip | WalkieFallback:
    """Synthesize a concise walkie audio brief on the local machine, or degrade cleanly."""
    if not enabled:
        return WalkieFallback("tts_disabled")
    spoken = speech_script_from_markdown(text)
    if not spoken:
        return WalkieFallback("empty_speech_script")
    lang = language or detect_speech_language(spoken)

    backend = detect_local_tts_backend()
    if backend == "macos_say":
        return _synthesize_macos(spoken, language=lang, preferred_voice=preferred_voice)
    if backend in ("espeak-ng", "espeak"):
        return _synthesize_espeak(
            spoken,
            binary_name=backend,
            language=lang,
            preferred_voice=preferred_voice,
        )
    return WalkieFallback("no_local_tts_binary")
