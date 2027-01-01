#!/usr/bin/env python3
"""Pre-delivery check for a short film: frames, durations, loudness per section, music vs SFX balance.

  python3 ship_check.py out/film.mp4 --cuts 3.5,6 [--music stems/music.wav --sfx stems/sfx.wav]
                        [--target -10] [--fps 30] [--hits 0.38,1.54,3.84]

Prints one table and ✗ lines for: audio shorter than video, frozen / duplicated frames,
integrated loudness far from target, a section where the limiter crushed the music
(crest < 10 dB), true peak above 0 dBFS, any section where SFX is louder than music, and (--hits, needs --music) any picture
key moment with no music onset within ±60 ms: the picture must be cut to the track, not laid over it.
Exit code 1 if any ✗. Needs ffmpeg + ffprobe on PATH and numpy.
"""
import os, argparse, re, subprocess, sys
import numpy as np
from fractions import Fraction
import math


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"✗ {cmd[0]} failed: {p.stderr.strip()[-400:]}")
    return p.stdout + p.stderr


def dur(path, stream):
    out = run(['ffprobe', '-v', 'error', '-select_streams', stream, '-show_entries', 'stream=duration',
               '-of', 'default=nw=1:nk=1', path]).strip().splitlines()
    return float(out[0]) if out and out[0] not in ('', 'N/A') else 0.0


def pcm(path, sr=48000):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2), sr


def lufs(path, a=None, b=None):
    trim = [] if a is None else ['-ss', str(a), '-t', str(b - a)]
    out = run(['ffmpeg', '-hide_banner', '-nostats', *trim, '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    i = re.findall(r'I:\s+(-?[\d.]+) LUFS', out)
    p = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', out)
    return (float(i[-1]) if i else float('nan')), (float(p[-1]) if p else float('nan'))


def db(x):
    return 20 * np.log10(max(x, 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('video')
    ap.add_argument('--cuts', default='', help='section boundaries in seconds, e.g. 3.5,6')
    ap.add_argument('--music'); ap.add_argument('--sfx')
    ap.add_argument('--target', type=float, default=-10.0)
    ap.add_argument('--fps', type=float, default=0)
    ap.add_argument('--hits', default='', help='picture key moments (s) that must sit on a music onset')
    ap.add_argument('--no-premium', action='store_true', help='skip the premium_check.py picture floor (flat fills, missing grain)')
    o = ap.parse_args()
    bad = []

    vd, ad = dur(o.video, 'v:0'), dur(o.video, 'a:0')
    print(f'video {vd:.2f}s · audio {ad:.2f}s')
    if ad < vd - 0.1:
        bad.append(f'audio ends {vd - ad:.2f}s before the picture')

    if not (vd > 0 and ad > 0):
        sys.exit("✗ Need decodable video and audio streams with known duration")
    rate = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                'stream=avg_frame_rate', '-of', 'default=nw=1:nk=1', o.video]).strip()
    try:
        fps = float(Fraction(rate))
    except (ValueError, ZeroDivisionError):
        sys.exit(f"✗ Invalid frame rate: {rate}")
    if fps <= 0 or not math.isfinite(o.fps) or not math.isfinite(o.target):
        sys.exit("✗ Invalid fps or loudness target")
    if o.fps and abs(o.fps - fps) > .05:
        bad.append(f'expected {o.fps} fps, measured {fps:.3f}')
    shown = len(re.findall(r' n:\s*\d+ +pts:', run(['ffmpeg', '-hide_banner', '-i', o.video, '-an', '-vf',
                                             'mpdecimate=hi=64:lo=32:frac=0.1,showinfo', '-f', 'null', '-'])))
    expect = round(vd * fps)
    print(f'distinct frames {shown} / {expect}')
    if shown < 0.9 * expect:
        bad.append(f'only {shown} of {expect} frames differ: picture froze somewhere (killed recorder? stale file?)')

    I, P = lufs(o.video)
    print(f'integrated {I:.1f} LUFS (target ≈ {o.target}) · true peak {P:.1f} dBFS')
    if not math.isfinite(I) or not math.isfinite(P):
        bad.append('no reliable loudness / peak reading')
    if abs(I - o.target) > 3:
        bad.append(f'integrated {I:.1f} LUFS is >3 dB from {o.target}')
    if P > 0.5:   # limiter is fixed at 0 dB sample peak; AAC adds a few tenths of inter-sample overshoot, which is fine
        bad.append(f'true peak {P:.1f} dBFS > +0.5 (more than AAC overshoot: something bypassed the limiter)')

    cuts = [0.0] + [float(c) for c in o.cuts.split(',') if c] + [min(vd, ad) or vd]
    if not all(b > a for a, b in zip(cuts, cuts[1:])):
        sys.exit("✗ Cuts must increase inside the common audio/video duration")
    x, sr = pcm(o.video)
    stems = {k: pcm(v)[0] for k, v in (('music', o.music), ('sfx', o.sfx)) if v}
    for name, samples in stems.items():
        if len(samples) / sr < min(vd, ad) - .1:
            sys.exit(f"✗ {name} stem ends before the last section. Supply a timeline-aligned stem.")
    print('\nsection        LUFS   crest  ' + ('music  sfx   m-s' if len(stems) == 2 else ''))
    for a, b in zip(cuts, cuts[1:]):
        seg = x[int(a * sr):int(b * sr)]
        if not len(seg):
            continue
        rms = float(np.sqrt(np.mean(seg ** 2))); crest = db(np.abs(seg).max()) - db(rms)
        line = f'{a:5.2f}–{b:5.2f}  {lufs(o.video, a, b)[0]:6.1f}  {crest:5.1f}'
        if crest < 10:
            bad.append(f'{a}–{b}s crest {crest:.1f} dB < 10: limiter is crushing it, lower the pre-gain')
        if len(stems) == 2:
            m, s = (db(float(np.sqrt(np.mean(stems[k][int(a * sr):int(b * sr)] ** 2)))) for k in ('music', 'sfx'))
            line += f'  {m:5.1f} {s:5.1f} {m - s:+5.1f}'
            if s > m and m > -60:   # a section with no music on purpose (silent hook) is not a balance error
                bad.append(f'{a}–{b}s SFX is {s - m:.1f} dB over the music')
        print(line)

    hits = [float(h) for h in o.hits.split(',') if h]
    if not all(0 <= h < min(vd, ad) for h in hits):
        sys.exit('✗ Hits must be inside the audio/video duration')
    if hits and 'music' in stems:
        from scipy.signal import stft
        m = stems['music'].mean(1); hop = .01
        _, _, Z = stft(m, sr, nperseg=2048, noverlap=2048 - int(sr * hop)); S = np.log1p(np.abs(Z) * 100)
        fl = np.r_[0, np.maximum(0, np.diff(S, axis=1)).sum(0)]; fl /= np.percentile(fl, 99) + 1e-9
        print('\nhit     onset  error')
        for h in hits:
            a = max(0, int((h - .08) / hop)); w = fl[a:int((h + .08) / hop) + 1]
            ok = np.where(w > .35)[0]
            if not len(ok):
                print(f'{h:5.2f}   none'); bad.append(f'{h}s: no music onset within ±80 ms of this picture moment'); continue
            e = (a + ok[np.argmin(np.abs((a + ok) * hop - h))]) * hop - h
            print(f'{h:5.2f}   {h + e:5.2f}  {e * 1000:+4.0f} ms')
            if abs(e) > .06:
                bad.append(f'{h}s: nearest music onset is {e * 1000:+.0f} ms off')
    elif hits:
        bad.append('--hits needs --music stem')
    elif o.music:
        bad.append('no --hits given: list the picture key moments so the cut can be checked against the track')

    print()
    for b in bad:
        print('✗', b)
    if not o.no_premium:                                   # picture floor: no flat fills, grain present (premium_check.py)
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'premium_check.py'), o.video, '--every', '1'], capture_output=True, text=True)
        print('\n' + r.stdout.strip())
        if r.returncode:
            print(r.stderr.strip() or '✗ picture check failed, inspect samples above')
            bad.append('picture check failed')
    print('✓ ship it' if not bad else f'{len(bad)} problem(s)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f'✗ Cannot complete media check: {exc}')
