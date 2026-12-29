#!/usr/bin/env python3
"""Pre-processing helpers for anime shots in brief2mp4.

Keeps held-frame cadence clean and prevents interpolation/upscaling mistakes:
- extract-drawings: pull unique drawings at a target drawing rate before Video2X or RIFE
- hold-twos: hold raw 24/30 fps footage on twos (12 drawings/s inside a 24 fps container)
- split-shots: cut a video into per-shot files at exact timestamps so smoothing never crosses a cut
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path


def _ffmpeg() -> str:
    path = shutil.which("ffmpeg")
    if not path:
        sys.stderr.write("missing required tool: ffmpeg\n")
        raise SystemExit(2)
    return path


def _ffprobe_duration(video: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        sys.stderr.write("missing required tool: ffprobe\n")
        raise SystemExit(2)
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr.strip()}")
    return float(proc.stdout.strip())


def cmd_extract_drawings(args: argparse.Namespace) -> int:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        _ffmpeg(), "-nostdin", "-y", "-v", "error",
        "-i", str(args.video),
        "-vf", f"fps={args.drawings_fps:g}",
        "-an", "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
        str(args.out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        return 1
    print(json.dumps({"ok": True, "mode": "extract-drawings", "drawings_fps": args.drawings_fps, "out": str(args.out)}))
    return 0


def cmd_hold_twos(args: argparse.Namespace) -> int:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        _ffmpeg(), "-nostdin", "-y", "-v", "error",
        "-i", str(args.video),
        "-vf", f"fps={args.drawings_fps:g},fps={args.fps:g}",
        "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
        "-c:a", "copy",
        str(args.out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        return 1
    print(json.dumps({"ok": True, "mode": "hold-twos", "drawings_fps": args.drawings_fps, "fps": args.fps, "out": str(args.out)}))
    return 0


def cmd_split_shots(args: argparse.Namespace) -> int:
    duration = _ffprobe_duration(args.video)
    cuts = sorted(set(float(x) for x in args.cuts.split(",") if x.strip()))
    cuts = [c for c in cuts if 0.0 < c < duration]
    bounds = [0.0] + cuts + [duration]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    outputs = []
    for i in range(len(bounds) - 1):
        t0, t1 = bounds[i], bounds[i + 1]
        span = t1 - t0
        if span <= 0.01:
            continue
        out_path = args.out_dir / f"shot-{i + 1:02d}.mp4"
        cmd = [
            _ffmpeg(), "-nostdin", "-y", "-v", "error",
            "-ss", f"{t0:.3f}", "-i", str(args.video), "-t", f"{span:.3f}",
            "-c:v", "libx264", "-crf", str(args.crf), "-pix_fmt", "yuv420p",
            "-an", str(out_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            sys.stderr.write(proc.stderr)
            return 1
        outputs.append({"shot": i + 1, "start": round(t0, 3), "end": round(t1, 3), "path": str(out_path)})

    print(json.dumps({"ok": True, "mode": "split-shots", "shots": outputs}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Safe held-drawing and per-shot pre-processing for anime shots.")
    sub = ap.add_subparsers(dest="command", required=True)

    p1 = sub.add_parser("extract-drawings", help="Extract unique drawings (e.g. 12 fps) before upscaling or RIFE.")
    p1.add_argument("video", type=Path)
    p1.add_argument("--out", type=Path, required=True)
    p1.add_argument("--drawings-fps", type=float, default=12.0)
    p1.add_argument("--crf", type=int, default=14)
    p1.set_defaults(func=cmd_extract_drawings)

    p2 = sub.add_parser("hold-twos", help="Convert footage to held-on-twos (12 drawings/s in a 24 fps file).")
    p2.add_argument("video", type=Path)
    p2.add_argument("--out", type=Path, required=True)
    p2.add_argument("--drawings-fps", type=float, default=12.0)
    p2.add_argument("--fps", type=float, default=24.0)
    p2.add_argument("--crf", type=int, default=14)
    p2.set_defaults(func=cmd_hold_twos)

    p3 = sub.add_parser("split-shots", help="Split video at comma-separated cut seconds so smoothing never crosses cuts.")
    p3.add_argument("video", type=Path)
    p3.add_argument("--cuts", required=True, help="Comma-separated cut timestamps in seconds, e.g. 2.5,5.0")
    p3.add_argument("--out-dir", type=Path, required=True)
    p3.add_argument("--crf", type=int, default=14)
    p3.set_defaults(func=cmd_split_shots)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
