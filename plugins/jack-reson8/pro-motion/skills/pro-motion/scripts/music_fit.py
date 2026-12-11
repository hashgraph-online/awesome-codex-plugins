#!/usr/bin/env python3
"""Picture-first: find where in the full track to start so its hits land on the picture's key moments.

  python3 music_fit.py track.wav --dur 10 --hits 1.0,3.1:2,6.0,7.6:2 [--quiet 0-1] [--swell 3.1] [--top 5]

--hits   picture moments that must land on a musical onset (t or t:weight)
--quiet  windows (picture time) that should be near-silent, e.g. a hook made of SFX only
--swell  picture time where the music should be rising (energy after > before)
Prints the best source offsets with per-hit timing error. Then cut the track with
`cut(m, offset, offset + dur)` in mix.py. Needs numpy + scipy.
"""
import argparse
import numpy as np
from scipy.io import wavfile
from scipy.signal import stft

ap = argparse.ArgumentParser()
ap.add_argument('track'); ap.add_argument('--dur', type=float, required=True)
ap.add_argument('--hits', default=''); ap.add_argument('--quiet', default=''); ap.add_argument('--swell', default='')
ap.add_argument('--top', type=int, default=5); ap.add_argument('--swell-weight', type=float, default=.02); ap.add_argument('--step', type=float, default=.01)
o = ap.parse_args()

sr, x = wavfile.read(o.track)
x = x.astype(np.float32); x = x.mean(1) if x.ndim > 1 else x; x /= np.abs(x).max() + 1e-9
hop = .01; f, t, Z = stft(x, sr, nperseg=2048, noverlap=2048 - int(sr * hop))
S = np.log1p(np.abs(Z) * 100)
flux = np.r_[0, np.maximum(0, np.diff(S, axis=1)).sum(0)]; flux /= flux.max() + 1e-9   # onset strength
rms = np.sqrt(np.convolve(x ** 2, np.ones(int(sr * hop)) / int(sr * hop), 'same'))[::int(sr * hop)][:len(flux)]
rms_db = 20 * np.log10(rms + 1e-6)
fr = lambda s: int(round(s / hop))

hits = [(float(h.split(':')[0]), float(h.split(':')[1]) if ':' in h else 1.) for h in o.hits.split(',') if h]
quiet = [tuple(map(float, q.split('-'))) for q in o.quiet.split(',') if q]
swell = [float(s) for s in o.swell.split(',') if s]
total = len(flux) * hop
rows = []
for off in np.arange(0, max(0, total - o.dur), o.step):
    sc, err = 0., []
    for h, w in hits:
        a, b = fr(off + h - .06), fr(off + h + .06) + 1
        dt = (np.arange(a, b) * hop - off - h); win = flux[a:b] * np.exp(-(dt / .025) ** 2)   # closer onsets count more
        k = int(np.argmax(win)); sc += w * win[k]; err.append(dt[k])
    for a, b in quiet:
        sc -= .02 * max(0, rms_db[fr(off + a):fr(off + b)].mean() + 40)
    for s in swell:
        sc += o.swell_weight * (rms_db[fr(off + s):fr(off + s + 1.5)].mean() - rms_db[fr(off + s - 1.5):fr(off + s)].mean())
    sc -= .5 * max(0, -40 - rms_db[fr(off):fr(off + o.dur)].mean()) / 10                    # avoid silent stretches
    rows.append((sc, off, err))
rows.sort(key=lambda r: -r[0])
picked = []
for r in rows:                                   # distinct candidates, ≥1 s apart
    if all(abs(r[1] - p[1]) > 1 for p in picked): picked.append(r)
    if len(picked) == o.top: break
print(f'track {total:.1f}s · film {o.dur}s · hits {[h for h, _ in hits]}')
for sc, off, err in picked:
    print(f'offset {off:6.2f}s  score {sc:5.2f}  hit error ms ' + ' '.join(f'{e * 1000:+.0f}' for e in err))
