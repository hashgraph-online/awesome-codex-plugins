#!/usr/bin/env python3
"""Study official game trailers from the public Steam store API: one contact sheet, one stats table.

  python3 ref_steam.py <outdir> 2909400:launch:CG 1817230:official:toon ...   # appid:word in trailer name:label

Why Steam: YouTube and Bilibili refuse scripted downloads (bot check, 412); Steam gives public HLS links.
Reference only: never reuse frames in a film. Trailers contain UI, text and black cards, so the numbers are rough.
Needs ffmpeg, numpy, Pillow.
"""
import colorsys
import json
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = '/System/Library/Fonts/STHeiti Medium.ttc'


def run(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def study(out, app, word, label):
    data = json.loads(run('curl', '-sL', '-A', 'Mozilla/5.0', f'https://store.steampowered.com/api/appdetails?appids={app}&filters=movies').stdout)[app]
    movies = data.get('data', {}).get('movies', [])
    movie = next((m for m in movies if word.lower() in m['name'].lower()), movies[0] if movies else None)
    if not movie:
        print(app, 'no trailer')
        return None, None
    video = f'{out}/{app}.mp4'
    run('ffmpeg', '-loglevel', 'error', '-y', '-i', movie.get('hls_h264') or movie.get('dash_h264'), '-map', '0:v:0', '-t', '100', '-vf', 'scale=-2:270', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30', video)
    dur = float(run('ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video).stdout or 0)
    log = run('ffmpeg', '-i', video, '-vf', "select='gt(scene,0.3)',showinfo", '-f', 'null', '-').stderr
    cuts = [float(x) for x in re.findall(r'pts_time:([0-9.]+)', log)]
    gaps = np.diff([0] + cuts + [dur])
    run('ffmpeg', '-loglevel', 'error', '-y', '-i', video, '-vf', f'fps=24/{dur}', '-f', 'image2', f'{out}/{app}_%02d.jpg')
    names = [f'{out}/{app}_{i:02d}.jpg' for i in range(1, 25) if os.path.exists(f'{out}/{app}_{i:02d}.jpg')]
    frames = [Image.open(n).convert('RGB') for n in names]
    a = np.stack([np.asarray(f.resize((96, 54)), float) / 255 for f in frames])
    y = a @ [.2126, .7152, .0722]
    sat = (a.max(3) - a.min(3)) / (a.max(3) + 1e-3)
    dark = y < .15
    stats = dict(label=label, title=movie['name'][:40], avg_shot=round(float(gaps.mean()), 2), median_shot=round(float(np.median(gaps)), 2), luma=round(float(y.mean()), 2), p95=round(float(np.percentile(y, 95)), 2), bright=round(float((y >= .5).mean()), 2), dark=round(float(dark.mean()), 2), sat=round(float(sat.mean()), 2), dark_hue=round(colorsys.rgb_to_hsv(*a[dark].mean(0))[0] * 360) if dark.sum() > 50 else None)
    row = Image.new('RGB', (1200, 112))
    for j, i in enumerate(np.linspace(4, len(frames) - 3, 6).astype(int)):
        row.paste(frames[i].resize((200, 112)), (j * 200, 0))
    ImageDraw.Draw(row).text((6, 2), label, font=ImageFont.truetype(FONT, 18, index=0), fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
    os.remove(video)
    for n in names:
        os.remove(n)
    return stats, row


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rows, table = [], []
    for spec in sys.argv[2:]:
        app, word, label = spec.split(':', 2)
        stats, row = study(out, app, word, label)
        if stats:
            table.append(stats)
            rows.append(row)
            print(stats, flush=True)
    sheet = Image.new('RGB', (1200, 112 * len(rows)))
    for i, r in enumerate(rows):
        sheet.paste(r, (0, i * 112))
    sheet.save(f'{out}/sheet.jpg', quality=72)
    json.dump(table, open(f'{out}/stats.json', 'w'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
