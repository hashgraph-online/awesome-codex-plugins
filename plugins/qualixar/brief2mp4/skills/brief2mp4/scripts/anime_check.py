#!/usr/bin/env python3
"""Mechanical verification for anime shots and films in brief2mp4.

Checks real drawing cadence via frame-to-frame luminance difference (verifying held-on-twos / on-threes
versus accidental smooth sliding), extracts 16-frame sequential strips around impact hits,
renders 160 px greyscale silhouette checks, and builds a colour-script strip.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        sys.stderr.write(f"missing required tool: {name}\n")
        raise SystemExit(2)
    return path


def probe_video(video: Path) -> dict[str, Any]:
    ffprobe = _require_tool("ffprobe")
    cmd = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate,nb_frames:format=duration",
        "-of", "json", str(video),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError("no video stream found")
    st = streams[0]
    rate_str = st.get("avg_frame_rate") or st.get("r_frame_rate") or "24/1"
    num, _, den = rate_str.partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    duration = float((data.get("format") or {}).get("duration") or 0.0)
    return {
        "width": int(st.get("width") or 0),
        "height": int(st.get("height") or 0),
        "fps": round(fps, 3),
        "duration": round(duration, 3),
    }


def measure_cadence(video: Path, start: float | None, duration: float | None,
                    expected_dps: float, tolerance: float) -> dict[str, Any]:
    ffmpeg = _require_tool("ffmpeg")
    info = probe_video(video)
    win_start = start or 0.0
    win_dur = duration if duration is not None else max(0.0, info["duration"] - win_start)
    if win_dur <= 0:
        raise RuntimeError("measured window duration is zero")

    cmd = [ffmpeg, "-nostdin", "-hide_banner", "-v", "info"]
    if start is not None:
        cmd += ["-ss", f"{win_start:.3f}"]
    cmd += ["-i", str(video)]
    if duration is not None:
        cmd += ["-t", f"{win_dur:.3f}"]
    cmd += ["-vf", "tblend=all_mode=difference,signalstats,metadata=print:file=-", "-an", "-f", "null", "-"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg cadence check failed: {proc.stderr.splitlines()[-1] if proc.stderr else ''}")

    diffs = [float(m) for m in re.findall(r"lavfi\.signalstats\.YAVG=(\d+(?:\.\d+)?)", proc.stdout + "\n" + proc.stderr)]
    # First frame is always drawing 1; subsequent frames with mean luma delta >= 0.25/255 count as a new drawing.
    distinct = (1 + sum(1 for d in diffs if d >= 0.25)) if diffs else 0
    eff_dps = round(distinct / win_dur, 2)

    low_ok = max(1.0, expected_dps - tolerance)
    high_ok = expected_dps + tolerance
    if distinct == 0:
        status, note = "FAIL", "no frames decoded"
    elif eff_dps > info["fps"] * 0.88 and expected_dps <= info["fps"] * 0.6:
        status, note = "WARN", f"looks smooth ({eff_dps} drawings/s vs expected ~{expected_dps}); check if held on twos/threes"
    elif low_ok <= eff_dps <= high_ok:
        status, note = "PASS", f"cadence matches target ({eff_dps} drawings/s, expected {expected_dps} +/- {tolerance})"
    else:
        status, note = "WARN", f"{eff_dps} drawings/s outside target {low_ok:.1f}-{high_ok:.1f} (check holds or fast camera moves)"

    return {
        "distinct_drawings": distinct,
        "window_seconds": round(win_dur, 3),
        "drawings_per_second": eff_dps,
        "expected_dps": expected_dps,
        "status": status,
        "note": note,
    }


def make_hit_strip(video: Path, hit_frame: int, out_png: Path, count: int = 16) -> dict[str, Any]:
    ffmpeg = _require_tool("ffmpeg")
    start_f = max(0, hit_frame - 6)
    end_f = start_f + count - 1
    out_png.parent.mkdir(parents=True, exist_ok=True)
    vf = f"select='between(n,{start_f},{end_f})',setpts=N/FRAME_RATE/TB,scale=320:-2,tile=8x2"
    cmd = [ffmpeg, "-nostdin", "-y", "-v", "error", "-i", str(video),
           "-vf", vf, "-frames:v", "1", str(out_png)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    ok = proc.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 0
    return {
        "path": str(out_png),
        "frames": [start_f, end_f],
        "status": "PASS" if ok else "FAIL",
        "note": f"16-frame action strip covering frames {start_f}-{end_f}" if ok else proc.stderr.strip(),
    }


def make_silhouette_check(video: Path, ts: float, out_png: Path) -> dict[str, Any]:
    ffmpeg = _require_tool("ffmpeg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-nostdin", "-y", "-v", "error", "-ss", f"{ts:.3f}", "-i", str(video),
           "-vf", "format=gray,scale=160:-2", "-frames:v", "1", str(out_png)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    ok = proc.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 0

    # Measure luminance spread via signalstats so flat muddy frames warn automatically.
    spread = None
    if ok:
        stat = subprocess.run(
            [ffmpeg, "-nostdin", "-v", "info", "-i", str(out_png),
             "-vf", "signalstats,metadata=print:file=-", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        text = stat.stdout + "\n" + stat.stderr
        ylow = re.search(r"lavfi\.signalstats\.YLOW=(\d+(?:\.\d+)?)", text)
        yhigh = re.search(r"lavfi\.signalstats\.YHIGH=(\d+(?:\.\d+)?)", text)
        if ylow and yhigh:
            spread = round(float(yhigh.group(1)) - float(ylow.group(1)), 1)

    if not ok:
        status, note = "FAIL", proc.stderr.strip() or "could not extract silhouette frame"
    elif spread is not None and spread < 40:
        status, note = "WARN", f"low silhouette contrast at {ts:.2f}s (luma spread {spread}); hero may blend into background"
    else:
        status, note = "PASS", f"160 px greyscale silhouette at {ts:.2f}s (luma spread {spread})"
    return {"at": ts, "path": str(out_png), "luma_spread": spread, "status": status, "note": note}


def make_color_script(video: Path, duration: float, out_png: Path, panels: int = 8) -> dict[str, Any]:
    ffmpeg = _require_tool("ffmpeg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fps_val = max(0.05, panels / max(duration, 0.5))
    vf = f"fps={fps_val:.4f},scale=240:-2,tile={panels}x1"
    cmd = [ffmpeg, "-nostdin", "-y", "-v", "error", "-i", str(video),
           "-vf", vf, "-frames:v", "1", str(out_png)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    ok = proc.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 0
    return {
        "path": str(out_png),
        "panels": panels,
        "status": "PASS" if ok else "FAIL",
        "note": f"{panels}-panel colour-script strip" if ok else proc.stderr.strip(),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify anime cadence, hit strips, silhouettes, and colour script.")
    ap.add_argument("video", type=Path, help="Path to the rendered anime MP4.")
    ap.add_argument("--out-dir", type=Path, default=Path("anime-checks"), help="Output directory for PNG checks.")
    ap.add_argument("--expected-dps", type=float, default=12.0, help="Expected drawings per second (default 12 = on twos).")
    ap.add_argument("--tolerance", type=float, default=4.5, help="Allowed +/- drawings/sec tolerance (default 4.5).")
    ap.add_argument("--start", type=float, help="Start second for cadence measurement.")
    ap.add_argument("--duration", type=float, help="Window duration in seconds for cadence measurement.")
    ap.add_argument("--hit-frame", type=int, action="append", default=[], help="Frame number of an impact hit (repeatable).")
    ap.add_argument("--hit-at", type=float, action="append", default=[], help="Timestamp in seconds of an impact hit (repeatable).")
    ap.add_argument("--silhouette-at", default="", help="Comma-separated timestamps (s) for 160 px greyscale silhouette checks.")
    ap.add_argument("--color-script", action="store_true", help="Write an 8-panel colour-script strip PNG.")
    ap.add_argument("--json", action="store_true", help="Print machine-readable JSON.")
    args = ap.parse_args(argv)

    if not args.video.is_file():
        sys.stderr.write(f"video not found: {args.video}\n")
        return 1

    try:
        info = probe_video(args.video)
        cadence = measure_cadence(args.video, args.start, args.duration, args.expected_dps, args.tolerance)
    except RuntimeError as exc:
        sys.stderr.write(f"FAIL: {exc}\n")
        return 1

    hit_frames = list(args.hit_frame)
    for sec in args.hit_at:
        hit_frames.append(int(round(sec * (info["fps"] or 24.0))))

    strips = []
    for idx, hf in enumerate(hit_frames, 1):
        strips.append(make_hit_strip(args.video, hf, args.out_dir / f"hit-strip-{idx:02d}-f{hf}.png"))

    silhouettes = []
    sil_times = [float(x) for x in args.silhouette_at.split(",") if x.strip()]
    if not sil_times and info["duration"] > 0:
        sil_times = [round(info["duration"] * 0.25, 2), round(info["duration"] * 0.75, 2)]
    for idx, ts in enumerate(sil_times, 1):
        silhouettes.append(make_silhouette_check(args.video, ts, args.out_dir / f"silhouette-{idx:02d}.png"))

    color_script = make_color_script(args.video, info["duration"], args.out_dir / "color-script.png") if args.color_script else None

    statuses = [cadence["status"]] + [s["status"] for s in strips] + [s["status"] for s in silhouettes]
    if color_script:
        statuses.append(color_script["status"])

    verdict = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    result = {
        "video": str(args.video),
        "info": info,
        "cadence": cadence,
        "hit_strips": strips,
        "silhouettes": silhouettes,
        "color_script": color_script,
        "result": verdict,
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"anime_check: {args.video} ({info['width']}x{info['height']} @ {info['fps']} fps, {info['duration']} s)")
        print(f"  [{cadence['status']}] cadence: {cadence['note']}")
        for s in strips:
            print(f"  [{s['status']}] strip: {s['note']} -> {s['path']}")
        for s in silhouettes:
            print(f"  [{s['status']}] silhouette: {s['note']} -> {s['path']}")
        if color_script:
            print(f"  [{color_script['status']}] color-script: {color_script['note']} -> {color_script['path']}")
        print(f"RESULT: {verdict}")
    return 1 if verdict == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
