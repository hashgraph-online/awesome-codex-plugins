#!/usr/bin/env python3
"""Does this frame have the low-key film exposure of the accepted CG look? (references/cg-film-look.md)

  python3 light_check.py frame1.png frame2.png ...

Limits come from 12 frames of the reference episode, plus the accepted test (p95 0.55).
They are for close and medium shots. A deliberate silhouette or sky wide shot may fail: say why.
Exit 1 if any frame fails.
"""
import colorsys
import sys

import numpy as np
from PIL import Image

LIMITS = {'p95': .72, 'bright_share': .20, 'clipped': .005, 'bright_sat': .28}


def measure(path):
    a = np.asarray(Image.open(path).convert('RGB').resize((426, 240)), float) / 255
    y = a @ [.2126, .7152, .0722]
    sat = (a.max(2) - a.min(2)) / (a.max(2) + 1e-3)
    bright, dark = y >= .5, y < .15
    return {
        'p95': float(np.percentile(y, 95)),
        'bright_share': float(bright.mean()),
        'clipped': float((y > .97).mean()),
        'bright_sat': float(sat[bright].mean()) if bright.sum() > 50 else 0.,
        'dark_hue': colorsys.rgb_to_hsv(*a[dark].mean(0))[0] * 360 if dark.sum() > 50 else None,
    }


def main():
    fails = 0
    for path in sys.argv[1:]:
        m = measure(path)
        bad = [f'{k} {m[k]:.2f} > {v}' for k, v in LIMITS.items() if m[k] > v]
        fails += bool(bad)
        hue = f"{m['dark_hue']:.0f}" if m['dark_hue'] is not None else '-'
        print(('✗ ' if bad else '✓ ') + path.split('/')[-1], f"p95 {m['p95']:.2f} 亮部 {m['bright_share']:.0%} 暗部色相 {hue}", '；'.join(bad))
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
