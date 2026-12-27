#!/usr/bin/env python3
"""Cheapness floor for any rendered picture: film, art short, style frame, web screenshot.

  python3 premium_check.py out/film.mp4 [--every 1] [--times 1.5,4,8]
  python3 premium_check.py stills/*.png

Each frame is scaled to 540 px wide, then measured:
  flat%   share of 24 px tiles that are one flat colour (no texture, no grain). Flat fills are what
          made 「20 年前动画」, 「土」 and 「AI 做的丑东西」: an untextured sky, a plain dark wall, a vector panel.
  grain   fine noise left in smooth areas (x1000). It is the finish pass (grain + bloom + per-pixel material).
Calibrated 2026-10-27 on p5-mood-art: accepted 日历 / 作文本 = flat 0.0 %, grain 10–12;
rejected 键盘 16.5 % / 5.7, 下雨 30.9 % / 5.6, 秋千 8.8 % / 6.4, 萤火虫 1.0 % / 5.7.
Fails when any frame has flat% > 1 or grain < 8. Passing proves only the floor, not taste.
Needs numpy, scipy, Pillow, and ffmpeg on PATH or FF=/path/to/ffmpeg for videos.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, laplace

ap = argparse.ArgumentParser()
ap.add_argument('inputs', nargs='+'); ap.add_argument('--every', type=float, default=1.)
ap.add_argument('--times', default=''); ap.add_argument('--flat', type=float, default=1.); ap.add_argument('--grain', type=float, default=8.)
o = ap.parse_args()
FF = os.environ.get('FF', 'ffmpeg')

def measure(img):
    a = np.asarray(img.convert('RGB').resize((540, round(540 * img.height / img.width)))).astype(np.float32) / 255
    L = a @ np.array([.299, .587, .114], np.float32); h, w = L.shape; T = 24
    std = np.array([L[y:y + T, x:x + T].std() for y in range(0, h - T, T) for x in range(0, w - T, T)])
    hp = L - gaussian_filter(L, 1.2); smooth = gaussian_filter(np.abs(laplace(gaussian_filter(L, 2))), 4) < .002
    return (std < .004).mean() * 100, (hp[smooth].std() if smooth.any() else 0) * 1000

def frames(path):
    if path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
        yield os.path.basename(path), Image.open(path); return
    info = subprocess.run([FF, '-i', path], capture_output=True, text=True).stderr
    if 'Duration: ' not in info:
        sys.exit(f"✗ Cannot read duration of {path}")
    hms = info.split('Duration: ')[1].split(',')[0]
    dur = sum(float(x) * 60 ** i for i, x in enumerate(reversed(hms.split(':'))))
    ts = [float(t) for t in o.times.split(',') if t] or list(np.arange(min(.5, dur / 2), max(dur - .1, min(.5, dur / 2) + .001), o.every))
    if not ts or any(not 0 <= t < dur for t in ts):
        sys.exit(f"✗ Check sampling times against {dur}s")
    with tempfile.TemporaryDirectory() as d:
        for t in ts:
            f = os.path.join(d, f'{t:.2f}.png')
            subprocess.run([FF, '-v', 'error', '-y', '-ss', str(t), '-i', path, '-frames:v', '1', f], check=True)
            yield f'{os.path.basename(path)}@{t:.1f}s', Image.open(f)

if not np.isfinite([o.every, o.flat, o.grain]).all() or o.every <= 0:
    sys.exit("✗ Need finite thresholds and a positive sample interval")
bad = []
print(f"{'frame':28s} flat%  grain")
for p in o.inputs:
    for name, img in frames(p):
        fl, gr = measure(img); flag = []
        if not np.isfinite([fl, gr]).all(): flag.append('insufficient pixels')
        if fl > o.flat: flag.append('flat fill')
        if gr < o.grain: flag.append('no grain')
        print(f"{name:28s} {fl:5.1f} {gr:6.1f}  {' · '.join(flag)}")
        if flag: bad.append(name)
if bad:
    print(f"\n✗ {len(bad)} frame(s) look cheap. Give every surface per-pixel material (shader noise, fibre, haze) and run the finish pass (grain, bloom, vignette); see aesthetic-checklist.md 「Premium floor」."); sys.exit(1)
print('\n✓ premium floor passed (texture everywhere, grain present). Taste still needs a look.')
