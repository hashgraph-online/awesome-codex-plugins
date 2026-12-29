"""b2m3d blender: tuned EEVEE/Cycles renders with the system Blender (best GPU available, else CPU)."""
from __future__ import annotations

from pathlib import Path

from . import encode, paths
from .run import B2M3DError, blender_script, last_json

SCRIPT = paths.TEMPLATES / "blender_shot.py"

PRESETS: dict[str, dict] = {
    "preview": {
        "engine": "eevee",
        "width": 960,
        "height": 540,
        "samples": 16,
        "raytracing": True,
    },
    "animation": {
        "engine": "eevee",
        "width": 1920,
        "height": 1080,
        "samples": 32,
        "raytracing": True,
    },
    "fast-cycles": {
        "engine": "cycles",
        "width": 1920,
        "height": 1080,
        "samples": 48,
        "adaptive_threshold": 0.03,
        "max_bounces": 6,
        "diffuse_bounces": 3,
        "glossy_bounces": 4,
        "transmission_bounces": 6,
    },
    "hero": {
        "engine": "cycles",
        "width": 1920,
        "height": 1080,
        "samples": 128,
        "adaptive_threshold": 0.015,
        "max_bounces": 8,
        "diffuse_bounces": 4,
        "glossy_bounces": 4,
        "transmission_bounces": 8,
    },
}


def render(src: Path, out_dir: Path, *, mp4: Path | None = None, preset: str | None = None, **cfg) -> dict:
    if not src.is_file():
        raise FileNotFoundError(f"input not found: {src}")
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("frame_*.png"):
        old.unlink()
    base: dict = {}
    if preset is not None:
        if preset not in PRESETS:
            raise ValueError(f"unknown blender preset {preset!r}; choose from {sorted(PRESETS)}")
        base.update(PRESETS[preset])
        base["preset"] = preset
    config = {"glb": str(src.resolve()), "out_dir": str(out_dir.resolve()), **base, **cfg}
    result = last_json(blender_script(SCRIPT, config), "B2M3D_BLENDER")
    frames = sorted(out_dir.glob("frame_*.png"))
    if len(frames) != result["frames"] and not cfg.get("setup_only"):
        raise B2M3DError(f"expected {result['frames']} frames, found {len(frames)} in {out_dir}")
    if mp4 and frames:
        result["video"] = encode.frames_to_video(out_dir, mp4, fps=int(config.get("fps", 30)),
                                                 alpha=bool(config.get("transparent")))
    return result
