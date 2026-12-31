// Tiny offline sound-design synth. No samples, no dependencies: every cue is built from oscillators, filtered noise and envelopes,
// mixed to stereo, run through a small room reverb and a soft limiter, written as 16-bit WAV.
//
// A page declares its sound next to its picture:   window.SHOWCASE = { duration, fps, cues: [{ t: 2.7, k: 'boom', size: 1 }, ...] }
// scripts/render-video.mjs calls renderCues(cues, duration) and muxes the result under the frames.
//
// Cue kinds (all times in seconds on the video timeline; vol 0..1, pan -1..1):
//   boom{size}  thud  whoosh{dur,up}  riser{dur}  blip{f,dur,wave}  tick  pop  coin  snap{pitch}  bonk  swish{dur,up}  chime{notes}
//   count{n}  go  engine{dur,rpm:[[t,rpm]..]}  rumble{dur}  fire{dur}  sparkle  step  whistle{dur,from,to}  boing  stinger
//   music{from,to,style:'chip'|'pulse'|'lofi'|'epic'|'synth',bpm,root,vol}
const SR = 44100, TAU = Math.PI * 2;

function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
let R = rng(1234);                                                          // renderCues starts it again, so a page always sounds the same
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const midi = (n) => 440 * Math.pow(2, (n - 69) / 12);
const buf = (dur) => new Float32Array(Math.max(1, Math.round(dur * SR)));
const expEnv = (u, k) => Math.exp(-k * u);                                   // u 0..1
const ad = (i, n, a = 0.005, d = 0.2) => { const t = i / SR, T = n / SR; return Math.min(1, t / a) * Math.exp(-(t - a) / Math.max(1e-3, d)) * (t > T - 0.004 ? Math.max(0, (T - t) / 0.004) : 1); };

// oscillator with a time-varying frequency: f(t) in Hz
function osc(dur, f, wave = 'sine', duty = 0.5) {
  const b = buf(dur), n = b.length; let ph = 0;
  for (let i = 0; i < n; i++) {
    const hz = typeof f === 'function' ? f(i / SR, i / n) : f; ph += hz / SR; const p = ph - Math.floor(ph);
    b[i] = wave === 'sine' ? Math.sin(p * TAU) : wave === 'square' ? (p < duty ? 1 : -1) : wave === 'saw' ? 2 * p - 1 : wave === 'tri' ? 4 * Math.abs(p - 0.5) - 1 : Math.sin(p * TAU);
  }
  return b;
}
function noise(dur) { const b = buf(dur); for (let i = 0; i < b.length; i++) b[i] = R() * 2 - 1; return b; }
// state-variable filter, cutoff may vary: type 'lp' | 'hp' | 'bp'
function svf(x, type, fc, q = 0.7) {
  const o = new Float32Array(x.length); let lo = 0, bp = 0;
  for (let i = 0; i < x.length; i++) {
    const f = Math.min(0.45, 2 * Math.sin(Math.PI * Math.min(0.49 * SR, typeof fc === 'function' ? fc(i / SR, i / x.length) : fc) / SR)), hi = x[i] - lo - bp / q;
    bp += f * hi; lo += f * bp; o[i] = type === 'lp' ? lo : type === 'hp' ? hi : bp;
  }
  return o;
}
const mul = (x, fn) => { for (let i = 0; i < x.length; i++) x[i] *= fn(i / SR, i / x.length, i); return x; };
const sum = (...bs) => { const n = Math.max(...bs.map((b) => b.length)), o = new Float32Array(n); for (const b of bs) for (let i = 0; i < b.length; i++) o[i] += b[i]; return o; };
const gain = (x, g) => { for (let i = 0; i < x.length; i++) x[i] *= g; return x; };
const sat = (x, d = 2) => { for (let i = 0; i < x.length; i++) x[i] = Math.tanh(x[i] * d) / Math.tanh(d); return x; };

// ------------------------------------------------------------------ voices (each returns a mono buffer)
const V = {
  boom: ({ size = 1 }) => { const d = 0.9 + 1.4 * size, body = mul(osc(d, (t) => 38 + 110 * Math.exp(-t * 11)), (t) => Math.exp(-t * (3.2 / size))), air = mul(svf(noise(d), 'lp', (t) => 3200 * Math.exp(-t * 7) + 90), (t) => Math.exp(-t * (4.5 / size))), crack = mul(svf(noise(0.12), 'hp', 1400), (t) => Math.exp(-t * 55)); return sat(sum(gain(body, 1.0), gain(air, 0.9), gain(crack, 0.35)), 1.6); },
  thud: () => sat(sum(mul(osc(0.35, (t) => 52 + 70 * Math.exp(-t * 30)), (t) => Math.exp(-t * 11)), gain(mul(svf(noise(0.05), 'lp', 900), (t) => Math.exp(-t * 80)), 0.5)), 1.4),
  whoosh: ({ dur = 0.8, up = true }) => { const n = noise(dur); return mul(svf(n, 'bp', (t, u) => (up ? 280 + 5200 * u * u : 5200 - 4900 * u), 1.6), (t, u) => Math.sin(Math.PI * Math.pow(u, 0.8)) ** 1.5); },
  swish: ({ dur = 0.25, up = true }) => mul(svf(noise(dur), 'bp', (t, u) => (up ? 900 + 5500 * u : 6400 - 5200 * u), 2.4), (t, u) => Math.sin(Math.PI * u) ** 1.2),
  riser: ({ dur = 2 }) => sum(mul(svf(noise(dur), 'bp', (t, u) => 200 + 7000 * u * u, 2.2), (t, u) => 0.15 + u * 0.85), mul(osc(dur, (t, u) => 180 * Math.pow(8, u), 'saw'), (t, u) => 0.12 * u * u)),
  blip: ({ f = 880, dur = 0.09, wave = 'square' }) => mul(osc(dur, f, wave, 0.25), (t, u, i) => ad(i, dur * SR, 0.002, dur * 0.5) * 0.5),
  tick: () => mul(svf(noise(0.03), 'hp', 3000), (t) => Math.exp(-t * 170)),
  pop: () => sum(mul(osc(0.12, (t) => 520 * Math.exp(-t * 18) + 120), (t) => Math.exp(-t * 28)), gain(mul(svf(noise(0.04), 'bp', 2400, 1.2), (t) => Math.exp(-t * 90)), 0.4)),
  coin: () => { const a = mul(osc(0.07, 988, 'square', 0.5), (t) => (t < 0.07 ? 0.5 : 0)), b = mul(osc(0.4, 1319, 'square', 0.5), (t) => 0.5 * Math.exp(-t * 7)), o = new Float32Array(buf(0.5).length); for (let i = 0; i < a.length; i++) o[i] += a[i]; for (let i = 0; i < b.length; i++) o[i + Math.round(0.07 * SR)] += b[i] || 0; return o; },
  // plastic brick snap: dry click + hollow knock
  snap: ({ pitch = 1 }) => sum(mul(svf(noise(0.03), 'bp', 3400 * pitch, 3), (t) => Math.exp(-t * 150)), mul(osc(0.08, (t) => 1500 * pitch * Math.exp(-t * 8) + 500), (t) => 0.35 * Math.exp(-t * 55)), mul(osc(0.1, 210 * pitch), (t) => 0.4 * Math.exp(-t * 45))),
  bonk: () => sum(mul(osc(0.3, (t) => 230 * Math.exp(-t * 5) + 120, 'sine'), (t) => Math.exp(-t * 14)), mul(svf(noise(0.04), 'bp', 900, 2), (t) => 0.7 * Math.exp(-t * 90))),
  chime: ({ notes = [72, 76, 79] }) => { const o = buf(1.6 + notes.length * 0.1); notes.forEach((n, k) => { const f = midi(n), t0 = Math.round(k * 0.09 * SR), s = sum(mul(osc(1.4, f), (t) => 0.5 * Math.exp(-t * 2.8)), mul(osc(1.4, f * 2.76), (t) => 0.18 * Math.exp(-t * 5)), mul(osc(1.4, f * 5.4), (t) => 0.06 * Math.exp(-t * 9))); for (let i = 0; i < s.length && i + t0 < o.length; i++) o[i + t0] += s[i]; }); return o; },
  count: ({ n = 3 }) => mul(osc(0.16, 660 + (3 - n) * 0, 'square', 0.5), (t, u, i) => ad(i, 0.16 * SR, 0.002, 0.1) * 0.42),
  go: () => mul(sum(osc(0.5, 1320, 'square', 0.5), osc(0.5, 1328, 'saw')), (t, u, i) => ad(i, 0.5 * SR, 0.002, 0.28) * 0.3),
  rumble: ({ dur = 2 }) => sat(mul(sum(svf(noise(dur), 'lp', (t) => 120 + 40 * Math.sin(t * 7)), gain(osc(dur, (t) => 46 + 3 * Math.sin(t * 5)), 0.8)), (t, u) => Math.min(1, u * 8) * Math.min(1, (1 - u) * 3)), 1.8),
  fire: ({ dur = 2 }) => mul(sum(svf(noise(dur), 'lp', 1100), gain(svf(noise(dur), 'bp', 2600, 1.4), 0.5)), (t, u) => Math.min(1, u * 14) * Math.min(1, (1 - u) * 5) * (0.75 + 0.25 * Math.sin(t * 38 + Math.sin(t * 9) * 3))),
  sparkle: () => { const o = buf(0.6); for (let k = 0; k < 6; k++) { const t0 = Math.round(k * 0.045 * SR + R() * 0.02 * SR), f = midi(84 + Math.floor(R() * 12)), s = mul(osc(0.3, f), (t) => 0.3 * Math.exp(-t * 14)); for (let i = 0; i < s.length && i + t0 < o.length; i++) o[i + t0] += s[i]; } return o; },
  step: () => sum(mul(svf(noise(0.06), 'lp', 700), (t) => Math.exp(-t * 60)), mul(osc(0.06, 110), (t) => 0.4 * Math.exp(-t * 50))),
  whistle: ({ dur = 0.8, from = 900, to = 2400 }) => mul(sum(osc(dur, (t, u) => from + (to - from) * u * u), gain(osc(dur, (t, u) => (from + (to - from) * u * u) * 2.01), 0.2)), (t, u) => Math.sin(Math.PI * Math.min(1, u * 1.1)) * 0.5),
  boing: () => mul(osc(0.5, (t) => 300 + 260 * Math.sin(t * 38) * Math.exp(-t * 4) + 80 * Math.exp(-t * 3)), (t) => 0.7 * Math.exp(-t * 5)),
  stinger: () => sum(V.boom({ size: 0.7 }), gain(V.chime({ notes: [60, 67, 72, 76] }), 0.7)),
  // rotary / piston style engine: a saw+pulse stack at rpm/60*k with firing amplitude modulation and a lowpass that opens with revs
  engine: ({ dur = 3, rpm = [[0, 1500], [3, 6000]] }) => {
    const at = (t) => { for (let i = 1; i < rpm.length; i++) if (t <= rpm[i][0]) { const u = (t - rpm[i - 1][0]) / (rpm[i][0] - rpm[i - 1][0]); return rpm[i - 1][1] + (rpm[i][1] - rpm[i - 1][1]) * u; } return rpm[rpm.length - 1][1]; };
    const f = (t) => at(t) / 60 * 1.5;
    const a = osc(dur, f, 'saw'), b = osc(dur, (t) => f(t) * 2, 'square', 0.3), c = osc(dur, (t) => f(t) * 0.5, 'sine');
    const mix = sum(gain(a, 0.5), gain(b, 0.25), gain(c, 0.7)); const fl = svf(mix, 'lp', (t) => 250 + at(t) * 0.55, 1.1);
    return sat(mul(fl, (t, u) => (0.78 + 0.22 * Math.sin(t * at(t) / 60 * TAU * 1.5 * 0.5)) * Math.min(1, u * 20) * Math.min(1, (1 - u) * 8)), 2.4);
  },
};

// ------------------------------------------------------------------ music beds
function music({ from = 0, to = 10, style = 'pulse', bpm = 112, root = 45, vol = 0.5 }) {
  const dur = to - from, o = buf(dur), beat = 60 / bpm, scale = [0, 3, 5, 7, 10], prog = [0, 0, -4, -2];
  const put = (t, b, g = 1) => { const s = Math.round(t * SR); for (let i = 0; i < b.length && s + i < o.length; i++) o[s + i] += b[i] * g; };
  const env = (u) => Math.min(1, u * 1.2 / (dur > 4 ? 1.6 : 0.5)) * Math.min(1, (dur - u * dur) / 1.2);
  const nBeats = Math.floor(dur / beat * 4);
  for (let s = 0; s < nBeats; s++) {                                                // sixteenth grid
    const t = s * beat / 4, bar = Math.floor(s / 16), r = root + prog[bar % 4], st = s % 16;
    if (style === 'chip') {
      const f = midi(r + 24 + scale[(s * 3 + bar) % 5]); put(t, mul(osc(beat / 4 * 0.9, f, 'square', 0.25), (tt, u, i) => ad(i, beat / 4 * 0.9 * SR, 0.002, 0.07) * 0.22));
      if (st % 4 === 0) put(t, mul(osc(beat * 0.9, midi(r), 'tri'), (tt, u, i) => ad(i, beat * 0.9 * SR, 0.004, 0.25) * 0.5));
      if (st % 4 === 2) put(t, mul(svf(noise(0.04), 'hp', 6000), (tt) => 0.22 * Math.exp(-tt * 90)));
      if (st === 0 || st === 8) put(t, V.thud(), 0.5); if (st === 4 || st === 12) put(t, mul(svf(noise(0.12), 'bp', 1800, 1.5), (tt) => 0.3 * Math.exp(-tt * 28)));
    } else if (style === 'epic') {
      if (st === 0) { const f = midi(r - 12); put(t, svf(mul(sum(osc(beat * 4, f, 'saw'), osc(beat * 4, f * 1.005, 'saw')), (tt) => 0.16 * Math.min(1, tt * 6) * Math.exp(-tt * 0.35)), 'lp', 900)); }
      if (st % 4 === 0) put(t, V.thud(), 0.45 + (st === 0 ? 0.3 : 0));
      if (st % 2 === 1) put(t, mul(osc(beat / 4 * 0.9, midi(r + 36 + scale[(s + bar) % 5]), 'sine'), (tt, u, i) => ad(i, beat / 4 * 0.9 * SR, 0.002, 0.12) * 0.12));
    } else if (style === 'synth') { // sixteenth-note saw bass, gated pad, snare on two and four
      put(t, svf(mul(osc(beat / 4, midi(r + (st % 4 === 3 ? 12 : 0)), 'saw'), (tt, u, i) => ad(i, (beat / 4) * SR, 0.003, 0.09) * 0.34), 'lp', 900));
      if (st % 8 === 0) for (const [n, d] of [[12, 0], [12 + scale[2], 0.07], [19, -0.06]]) put(t, svf(mul(osc(beat * 2, midi(r + n + d), 'saw'), (tt, u) => Math.min(1, tt / 0.05) * (1 - u) * 0.075), 'lp', 2200));
      if (st % 4 === 0) put(t, V.thud({}).map((x) => x * 0.5)); if (st % 8 === 4) put(t, svf(mul(noise(0.2), (tt) => Math.exp(-tt * 18) * 0.3), 'hp', 1400));
    } else if (style === 'lofi') {
      if (st === 0 || st === 10) put(t, V.thud(), 0.55); if (st === 4 || st === 12) put(t, svf(mul(noise(0.18), (tt) => 0.4 * Math.exp(-tt * 24)), 'bp', 1700, 1));
      if (st % 2 === 0) put(t, mul(svf(noise(0.03), 'hp', 7000), (tt) => 0.1 * Math.exp(-tt * 110)));
      if (st === 0) for (const iv of [0, 3, 7, 10]) put(t, mul(osc(beat * 3.6, midi(r + 24 + iv), 'tri'), (tt, u, i) => 0.09 * Math.exp(-tt * 0.9) * Math.min(1, tt * 40)));
      if (st === 0 || st === 6 || st === 10) put(t, mul(osc(beat * 0.9, midi(r), 'sine'), (tt, u, i) => ad(i, beat * 0.9 * SR, 0.005, 0.3) * 0.55));
    } else {                                                                           // pulse: driving synth
      if (st % 4 === 0) put(t, V.thud(), 0.42); if (st % 8 === 4) put(t, mul(svf(noise(0.14), 'bp', 2000, 1.3), (tt) => 0.28 * Math.exp(-tt * 30)));
      if (st % 2 === 0) put(t, mul(svf(noise(0.03), 'hp', 7000), (tt) => 0.1 * Math.exp(-tt * 120)));
      put(t, svf(mul(osc(beat / 4 * 1.8, midi(r - (st % 4 === 2 ? 12 : 0)), 'saw'), (tt, u, i) => ad(i, beat / 4 * 1.8 * SR, 0.003, 0.09) * 0.32), 'lp', (tt) => 500 + 900 * Math.exp(-tt * 12)));
      if (st % 8 === 6) put(t, mul(osc(beat * 0.5, midi(r + 24 + scale[(bar + s) % 5]), 'square', 0.3), (tt, u, i) => ad(i, beat * 0.5 * SR, 0.003, 0.12) * 0.1));
    }
  }
  for (let i = 0; i < o.length; i++) o[i] *= vol * env(i / o.length);
  return o;
}

// ------------------------------------------------------------------ mix, reverb, limiter, wav
function reverb(L, Rr) {
  const comb = (x, d, g) => { const o = new Float32Array(x.length), n = Math.round(d * SR); for (let i = 0; i < x.length; i++) o[i] = x[i] + (i >= n ? o[i - n] * g : 0); return o; };
  const ap = (x, d, g) => { const o = new Float32Array(x.length), n = Math.round(d * SR); for (let i = 0; i < x.length; i++) o[i] = -g * x[i] + (i >= n ? x[i - n] + g * o[i - n] : 0); return o; };
  const wet = (x, off) => { let y = sum(comb(x, 0.0297 + off, 0.78), comb(x, 0.0371 + off, 0.76), comb(x, 0.0411 + off, 0.74), comb(x, 0.0437 + off, 0.72)); y = ap(y, 0.005, 0.5); y = ap(y, 0.0017 + off / 4, 0.5); return gain(svf(y, 'lp', 5200), 0.16); };
  return [wet(L, 0), wet(Rr, 0.0013)];
}
/** every sound name a cue list may use; CUES.music holds the music styles */
export const CUES = Object.assign([...Object.keys(V), 'music'], { music: ['pulse', 'chip', 'epic', 'synth', 'lofi'] });
export function renderCues(cues = [], duration = 8, { wet = 1 } = {}) {
  R = rng(1234);
  const n = Math.round((duration + 0.8) * SR); let L = new Float32Array(n), Rr = new Float32Array(n), M = new Float32Array(n);
  const place = (t, b, vol = 1, pan = 0, send = 0.4) => { const s = Math.round(t * SR), gl = vol * Math.cos((pan + 1) * Math.PI / 4), gr = vol * Math.sin((pan + 1) * Math.PI / 4); for (let i = 0; i < b.length && s + i < n; i++) { if (s + i < 0) continue; L[s + i] += b[i] * gl; Rr[s + i] += b[i] * gr; M[s + i] += b[i] * vol * send; } };
  for (const c of cues) {
    const { t = 0, k, vol = 1, pan = 0, send } = c;
    if (k === 'music') { if (c.style && !CUES.music.includes(c.style)) throw new Error('unknown music style: ' + c.style); const b = music(c); place(c.from ?? t, b, 1, 0, 0.05); continue; }
    if (!V[k]) throw new Error('unknown sfx cue: ' + k);
    place(t, V[k](c), vol, pan, send ?? (['boom', 'chime', 'sparkle', 'stinger', 'riser', 'coin', 'go'].includes(k) ? 0.7 : 0.25));
  }
  if (wet) { const [wl, wr] = reverb(M, M); for (let i = 0; i < n; i++) { L[i] += wl[i] * wet; Rr[i] += wr[i] * wet; } }
  let pk = 0; for (let i = 0; i < n; i++) { L[i] = Math.tanh(L[i] * 1.15); Rr[i] = Math.tanh(Rr[i] * 1.15); pk = Math.max(pk, Math.abs(L[i]), Math.abs(Rr[i])); }
  const g = pk > 0 ? 0.89 / pk : 1; for (let i = 0; i < n; i++) { L[i] *= g; Rr[i] *= g; }
  return { L, R: Rr, sampleRate: SR };
}
export function wavBytes({ L, R: Rr, sampleRate }) {
  const n = L.length, b = Buffer.alloc(44 + n * 4); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(sampleRate, 24); b.writeUInt32LE(sampleRate * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) { b.writeInt16LE(Math.round(clamp(L[i], -1, 1) * 32767), 44 + i * 4); b.writeInt16LE(Math.round(clamp(Rr[i], -1, 1) * 32767), 46 + i * 4); }
  return b;
}
