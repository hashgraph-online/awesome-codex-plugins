/* story-kit.js: the 2D runtime every style pack runs on.
 *
 * A pack's story.js calls RS.define({ scenes: [six functions], ... }). The kit owns the clock, the beats, the hero's geometry, captions, transitions and sound.
 * The pack owns every visible decision: palette, line, texture, staging, camera, type.
 * Everything is a pure function of time: no clocks, no unseeded randomness. MIT licensed. See LICENSE. */
(() => {
  const W = 720, H = 1280, TAU = Math.PI * 2, STORY = globalThis.STORY || globalThis.ROCKET_STORY;     // your own brief wins over the rocket
  const RS = (window.RS = { W, H, TAU, story: STORY });

  // ===== maths ====================================================================================================================
  const clamp = (RS.clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)));
  const lerp = (RS.lerp = (a, b, t) => a + (b - a) * t);
  const E = (RS.E = {
    lin: (t) => t, in2: (t) => t * t, in3: (t) => t * t * t, out2: (t) => 1 - (1 - t) ** 2, out3: (t) => 1 - (1 - t) ** 3, out5: (t) => 1 - (1 - t) ** 5,
    io: (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2), io3: (t) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2),
    back: (t) => 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
    bounce: (t) => { const n = 7.5625, d = 2.75; if (t < 1 / d) return n * t * t; if (t < 2 / d) return n * (t -= 1.5 / d) * t + 0.75; if (t < 2.5 / d) return n * (t -= 2.25 / d) * t + 0.9375; return n * (t -= 2.625 / d) * t + 0.984375; },
    elastic: (t) => (t <= 0 || t >= 1 ? clamp(t) : 2 ** (-10 * t) * Math.sin((t * 10 - 0.75) * (TAU / 3)) + 1),
  });
  /** eased progress of t between a and b, clamped to 0..1 */
  const seg = (RS.seg = (t, a, b, e = 'lin') => E[e](clamp((t - a) / (b - a))));
  /** keyframes [[time, value, ease-into-this-key], ...]; holds both ends */
  RS.K = (t, keys) => {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) { const [a, v] = keys[i - 1], [b, w, e = 'io'] = keys[i]; return lerp(v, w, E[e]((t - a) / (b - a))); }
    return keys[keys.length - 1][1];
  };
  RS.rng = (s) => () => { s |= 0; s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const hash = (RS.hash = (n) => { const r = Math.sin(n * 127.1) * 43758.5453; return r - Math.floor(r); });
  const smooth = (t) => t * t * (3 - 2 * t);
  /** smooth 1D noise, -1..1 */
  RS.noise = (x, seed = 1) => { const f = Math.floor(x); return lerp(hash(f + seed * 17.13), hash(f + 1 + seed * 17.13), smooth(x - f)) * 2 - 1; };
  /** smooth 2D noise, 0..1 */
  RS.noise2 = (x, y, seed = 1) => {
    const fx = Math.floor(x), fy = Math.floor(y), u = smooth(x - fx), v = smooth(y - fy), h = (a, b) => hash(a + b * 57.31 + seed * 113.7);
    return lerp(lerp(h(fx, fy), h(fx + 1, fy), u), lerp(h(fx, fy + 1), h(fx + 1, fy + 1), u), v);
  };
  RS.fbm = (x, y, seed = 1, o = 4) => { let a = 0.5, n = 0, s = 0; for (let i = 0; i < o; i++) { n += a * RS.noise2(x, y, seed + i); s += a; x *= 2.03; y *= 2.03; a *= 0.5; } return n / s; };
  RS.rgb = (h) => { const n = parseInt(h.slice(1), 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255]; };
  RS.mix = (a, b, t) => { const p = RS.rgb(a), q = RS.rgb(b); return '#' + p.map((v, i) => Math.round(lerp(v, q[i], clamp(t))).toString(16).padStart(2, '0')).join(''); };
  /** quadratic path: position and heading (0 = pointing up) at q */
  RS.bez = ([a, b, c], q) => {
    const m = 1 - q, x = m * m * a[0] + 2 * m * q * b[0] + q * q * c[0], y = m * m * a[1] + 2 * m * q * b[1] + q * q * c[1];
    const dx = 2 * m * (b[0] - a[0]) + 2 * q * (c[0] - b[0]), dy = 2 * m * (b[1] - a[1]) + 2 * q * (c[1] - b[1]);
    return { x, y, rot: Math.atan2(dy, dx) + Math.PI / 2 };
  };

  // ===== canvases and texture =====================================================================================================
  RS.mk = (w = W, h = H) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  const layers = {}, once = {};
  /** a cleared, reused offscreen context in page coordinates */
  RS.layer = (name, w = W, h = H) => {
    const c = (layers[name] ||= RS.mk(w, h)); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    const g = c.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none'; g.clearRect(0, 0, w, h); return g;
  };
  /** build a static picture once and reuse it every frame */
  RS.cache = (name, draw, w = W, h = H) => { if (!once[name]) { once[name] = RS.mk(w, h); draw(once[name].getContext('2d'), w, h); } return once[name]; };
  const tile = () => RS.cache('__noise', (g, w, h) => { const d = g.createImageData(w, h), r = RS.rng(9); for (let i = 0; i < d.data.length; i += 4) { const v = r() * 255; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; } g.putImageData(d, 0, 0); }, 512, 512);
  /** film grain: a noise tile that jumps to a new place every 1/fps second */
  RS.grain = (g, alpha = 0.1, t = 0, { blend = 'overlay', fps = 12, scale = 1 } = {}) => {
    const f = Math.floor(t * fps), s = 512 * scale, ox = hash(f + 1) * s, oy = hash(f + 2) * s;
    g.save(); g.globalAlpha = alpha; g.globalCompositeOperation = blend; for (let y = -oy; y < H; y += s) for (let x = -ox; x < W; x += s) g.drawImage(tile(), x, y, s, s); g.restore();
  };
  RS.vignette = (g, k = 0.5, col = '0,0,0') => { const r = g.createRadialGradient(W / 2, H / 2, H * 0.28, W / 2, H / 2, H * 0.72); r.addColorStop(0, `rgba(${col},0)`); r.addColorStop(1, `rgba(${col},${k})`); g.fillStyle = r; g.fillRect(0, 0, W, H); };
  RS.scan = (g, a = 0.18, step = 4) => { g.fillStyle = `rgba(0,0,0,${a})`; for (let y = 0; y < H; y += step) g.fillRect(0, y, W, step / 2); };
  RS.vgrad = (g, stops, y0 = 0, y1 = H) => { const l = g.createLinearGradient(0, y0, 0, y1); stops.forEach(([p, c]) => l.addColorStop(p, c)); return l; };
  /** additive glow: the picture, shrunk, blurred and added back */
  RS.bloom = (g, amount = 0.5, blur = 14, { bright = 1.1, contrast = 1.4 } = {}) => {
    const s = RS.layer('__bloom', 180, 320); s.filter = `blur(${blur / 4}px) brightness(${bright}) contrast(${contrast})`; s.drawImage(g.canvas, 0, 0, 180, 320);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = 'lighter'; g.globalAlpha = amount; g.drawImage(s.canvas, 0, 0, g.canvas.width, g.canvas.height); g.restore();
  };
  RS.BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
  const luts = new Map();
  /** snap a low-res canvas to a palette with ordered dither */
  RS.palettize = (c, pal, dither = 24) => {
    const P = pal.map((p) => (typeof p === 'string' ? RS.rgb(p) : p)), key = pal.join(); if (!luts.has(key)) luts.set(key, new Int16Array(32768).fill(-1));
    const L = luts.get(key), g = c.getContext('2d'), d = g.getImageData(0, 0, c.width, c.height), a = d.data, w = c.width;
    for (let i = 0, n = 0; i < a.length; i += 4, n++) {
      const b = (RS.BAYER[((((n / w) | 0) & 3) << 2) | (n % w & 3)] / 15 - 0.5) * dither, r = clamp(a[i] + b, 0, 255), e = clamp(a[i + 1] + b, 0, 255), f = clamp(a[i + 2] + b, 0, 255), h = ((r >> 3) << 10) | ((e >> 3) << 5) | (f >> 3);
      let q = L[h];
      if (q < 0) { let m = 1e9; for (let j = 0; j < P.length; j++) { const D = (r - P[j][0]) ** 2 * 0.9 + (e - P[j][1]) ** 2 * 1.2 + (f - P[j][2]) ** 2 * 0.9; if (D < m) { m = D; q = j; } } L[h] = q; }
      a[i] = P[q][0]; a[i + 1] = P[q][1]; a[i + 2] = P[q][2]; a[i + 3] = 255;
    }
    g.putImageData(d, 0, 0);
  };
  /** limit a low-res canvas to n levels per channel with ordered dither (PS1: 32) */
  RS.levels = (c, n = 32, amount = 1) => { const g = c.getContext('2d'), d = g.getImageData(0, 0, c.width, c.height), a = d.data, w = c.width, st = 255 / (n - 1); for (let i = 0, p = 0; i < a.length; i += 4, p++) { const b = (RS.BAYER[((((p / w) | 0) & 3) << 2) | (p % w & 3)] / 16 - 0.47) * st * amount; for (let j = 0; j < 3; j++) a[i + j] = Math.round(clamp(a[i + j] + b, 0, 255) / st) * st; a[i + 3] = 255; } g.putImageData(d, 0, 0); };
  /** luminance 0..1 of every pixel of a small canvas */
  RS.lum = (c) => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, o = new Float32Array(c.width * c.height); for (let i = 0; i < o.length; i++) o[i] = (d[i * 4] * 0.299 + d[i * 4 + 1] * 0.587 + d[i * 4 + 2] * 0.114) / 255; return o; };

  // ===== drawing ==================================================================================================================
  RS.text = (g, s, x, y, o = {}) => {
    g.save(); g.font = `${o.style || ''} ${o.weight || 700} ${o.size || 40}px ${o.font || 'Arial, Helvetica, sans-serif'}`; g.textAlign = o.align || 'left'; g.textBaseline = o.base || 'alphabetic'; g.letterSpacing = (o.ls || 0) + 'px';
    if (o.rot || o.sx || o.sy) { g.translate(x, y); g.rotate(o.rot || 0); g.scale(o.sx || 1, o.sy || 1); x = y = 0; } if (o.alpha != null) g.globalAlpha *= o.alpha;
    if (o.sw) { g.lineWidth = o.sw; g.strokeStyle = o.stroke || '#000'; g.lineJoin = 'round'; g.strokeText(s, x, y); }
    if (o.color !== null) { g.fillStyle = o.color || '#fff'; g.fillText(s, x, y); } g.restore();
  };
  RS.disc = (g, x, y, r, c) => { g.beginPath(); g.arc(x, y, Math.max(0, r), 0, TAU); if (c) { g.fillStyle = c; g.fill(); } };
  RS.rr = (g, x, y, w, h, r, c) => { g.beginPath(); g.roundRect(x, y, w, h, r); if (c) { g.fillStyle = c; g.fill(); } };
  RS.poly = (pts, close = true) => { const p = new Path2D(); pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); if (close) p.closePath(); return p; };
  RS.line = (g, pts, c, w = 2, dash) => { g.save(); g.strokeStyle = c; g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; if (dash) g.setLineDash(dash); g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); g.restore(); };
  RS.arrow = (g, x, y, x2, y2, c, w = 8, head = 22) => {
    const a = Math.atan2(y2 - y, x2 - x); if (Math.hypot(x2 - x, y2 - y) < 2) return;
    g.save(); g.strokeStyle = g.fillStyle = c; g.lineWidth = w; g.beginPath(); g.moveTo(x, y); g.lineTo(x2 - Math.cos(a) * head * 0.8, y2 - Math.sin(a) * head * 0.8); g.stroke();
    g.translate(x2, y2); g.rotate(a); g.beginPath(); g.moveTo(0, 0); g.lineTo(-head, -head * 0.62); g.lineTo(-head, head * 0.62); g.closePath(); g.fill(); g.restore();
  };
  /** a closed or open polyline with hand-made wobble; quantise the seed for a boiling line */
  RS.wobble = (pts, amp, seed, close = true, sub = 5) => {
    const r = RS.rng(seed * 7919 + 13), o = [], n = close ? pts.length : pts.length - 1;
    for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % pts.length]; for (let j = 0; j < sub; j++) { const u = j / sub; o.push([lerp(a[0], b[0], u) + (r() - 0.5) * amp, lerp(a[1], b[1], u) + (r() - 0.5) * amp]); } }
    if (!close) o.push(pts[pts.length - 1]); return RS.poly(o, close);
  };
  RS.circlePts = (x, y, r, n = 28, ry = r) => Array.from({ length: n }, (_, i) => [x + Math.cos((i / n) * TAU) * r, y + Math.sin((i / n) * TAU) * ry]);
  RS.stars = (n, seed = 7, h = H) => { const r = RS.rng(seed); return Array.from({ length: n }, () => ({ x: r() * W, y: r() * h, r: 0.6 + r() * r() * 2.6, p: r() * TAU })); };
  /** halftone copy of a picture: round dots, bigger where it is darker, only where the picture is opaque. A cut-out stays a cut-out. */
  RS.halftone = (src, { cell = 8, angle = 0.4, ink = '#111', base = null, gain = 1.15 } = {}) => {
    const w = src.width, h = src.height, out = RS.mk(w, h), g = out.getContext('2d'), d = src.getContext('2d').getImageData(0, 0, w, h).data, c = Math.cos(angle), s = Math.sin(angle), R = Math.hypot(w, h) / 2; g.fillStyle = ink;
    for (let v = -R; v < R; v += cell) for (let u = -R; u < R; u += cell) { const x = w / 2 + u * c - v * s, y = h / 2 + u * s + v * c, X = x | 0, Y = y | 0; if (x < 0 || y < 0 || X >= w || Y >= h) continue; const i = (Y * w + X) * 4; if (d[i + 3] < 20) continue; const k = 1 - (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11) / 255; g.beginPath(); g.arc(x, y, cell * 0.72 * Math.sqrt(k) * gain, 0, TAU); g.fill(); }
    g.globalCompositeOperation = 'destination-in'; g.drawImage(src, 0, 0); if (base) { g.globalCompositeOperation = 'destination-over'; const m = RS.mk(w, h), q = m.getContext('2d'); q.drawImage(src, 0, 0); q.globalCompositeOperation = 'source-in'; q.fillStyle = base; q.fillRect(0, 0, w, h); g.drawImage(m, 0, 0); } return out;
  };
  /** grow the silhouette of a cut-out by r pixels in one colour (sticker and scissor borders) */
  RS.border = (src, r, color, steps = 28, rough = 0) => { const w = src.width, h = src.height, m = RS.mk(w, h), q = m.getContext('2d'); for (let i = 0; i < steps; i++) { const a = (i / steps) * TAU, k = r * (1 + (hash(i * 3.3) - 0.5) * rough); q.drawImage(src, Math.cos(a) * k, Math.sin(a) * k); } q.globalCompositeOperation = 'source-in'; q.fillStyle = color; q.fillRect(0, 0, w, h); q.globalCompositeOperation = 'source-over'; q.drawImage(src, 0, 0); return m; };
  /** the hero as a picture: w x h canvas with the rocket standing centred. part = 'full' | 'lower' | 'upper' */
  RS.heroSprite = (s, paint, { part = 'full', pad = 24, ...o } = {}) => { const top = part === 'lower' ? 5.2 : 10.1, bot = part === 'upper' ? -4.75 : 0.85, w = Math.ceil(4.2 * s + pad * 2), h = Math.ceil((top + bot) * s + pad * 2), c = RS.mk(w, h), g = c.getContext('2d'); RS.rocket(g, { x: w / 2, y: pad + (top - 4.6) * s, s, lower: part !== 'upper', upper: part !== 'lower', ...o }, paint); c.cy = h / 2; return c; };
  /** draw a picture centred on (x, y) */
  RS.put = (g, c, x, y, { rot = 0, scale = 1, alpha = 1, shadow } = {}) => { g.save(); g.translate(x, y); g.rotate(rot); g.scale(scale, scale); g.globalAlpha *= alpha; if (shadow) { g.shadowColor = shadow[0]; g.shadowOffsetX = shadow[1]; g.shadowOffsetY = shadow[2]; g.shadowBlur = shadow[3] || 0; } g.drawImage(c, -c.width / 2, -c.height / 2); g.restore(); };
  /** a lattice tower (gantry) as one path */
  RS.lattice = (x, base, w, h, step) => {
    const p = new Path2D(), l = x - w / 2, r = x + w / 2; p.moveTo(l, base); p.lineTo(l, base - h); p.lineTo(r, base - h); p.lineTo(r, base);
    for (let y = 0, i = 0; y < h - 1; y += step, i++) { const a = base - y, b = base - Math.min(h, y + step); p.moveTo(l, b); p.lineTo(r, b); p.moveTo(i % 2 ? l : r, a); p.lineTo(i % 2 ? r : l, b); } return p;
  };
  /** smoke puffs, u = seconds after ignition. x, y relative to the pad centre; a = opacity */
  RS.smoke = (u, { n = 26, seed = 3, spread = 420, size = 90, rise = 40 } = {}) => {
    const r = RS.rng(seed), o = [];
    for (let i = 0; i < n; i++) { const side = i % 2 ? 1 : -1, d = r(), born = r() * 0.72, k = r(); if (u <= born) continue; const q = clamp((u - born) / 2.6), e = E.out3(q); o.push({ x: side * e * spread * (0.12 + d * 0.95), y: -e * rise * (0.3 + k * 2.2) + (1 - e) * 12, r: size * (0.25 + 0.75 * e) * (0.55 + k * 0.7), a: 1 - 0.35 * q, i, k }); }
    return o;
  };
  /** particles streaming along a plume: p = 0 at the nozzle, 1 at the tail; side = -1..1 */
  RS.plume = (t, n = 18, seed = 5, speed = 1.6) => Array.from({ length: n }, (_, i) => ({ p: (hash(i + seed) + t * speed) % 1, side: hash(i * 3.1 + seed) * 2 - 1, k: hash(i * 7.7 + seed), i }));

  // ===== the hero =================================================================================================================
  // Unit paths: x = 0 is the axis, y = 0 the base of the hull, up is NEGATIVE y (canvas). Full height 10, hull radius 1. The numbers come from the brief.
  const P = (d) => new Path2D(d), rr = (x, y, w, h, r) => { const p = new Path2D(); p.roundRect(x, y, w, h, r); return p; };
  RS.PART = {
    finL: P('M-1 -2.1L-2.05 -.35V.35L-1 -.2Z'), finR: P('M1 -2.1L2.05 -.35V.35L1 -.2Z'), finC: P('M-.1 -1.9H.1V.3H-.1Z'),
    bell: P('M-.5 0H.5L.82 .75H-.82Z'), bell2: P('M-.34 -5.5H.34L.56 -4.85H-.56Z'),
    lower: P('M-1 -5H1V-.12Q1 0 .88 0H-.88Q-1 0 -1 -.12Z'), band: P('M-1 -3.4H1V-2.9H-1Z'), inter: P('M-1 -5.5H1V-5H-1Z'),
    upper: P('M-1 -7.6H1V-5.5H-1Z'), nose: P('M-1 -7.6C-1 -8.7 -.55 -9.6 0 -10C.55 -9.6 1 -8.7 1 -7.6Z'),
    window: (() => { const p = new Path2D(); p.arc(0, -6.7, 0.42, 0, TAU); return p; })(),
    shell: rr(-0.86, -4.88, 1.72, 4.66, 0.16), lox: rr(-0.7, -4.75, 1.4, 1.7, 0.34), fuel: rr(-0.7, -2.8, 1.4, 2.35, 0.34),
  };
  // the same parts as points, for styles that draw lines instead of fills
  RS.PTS = {
    lower: [[-1, -5], [1, -5], [1, 0], [-1, 0]], upper: [[-1, -7.6], [1, -7.6], [1, -5.5], [-1, -5.5]], inter: [[-1, -5.5], [1, -5.5], [1, -5], [-1, -5]], band: [[-1, -3.4], [1, -3.4], [1, -2.9], [-1, -2.9]],
    nose: [[-1, -7.6], [-0.93, -8.35], [-0.68, -9.1], [-0.35, -9.7], [0, -10], [0.35, -9.7], [0.68, -9.1], [0.93, -8.35], [1, -7.6]], finC: [[-0.1, -1.9], [0.1, -1.9], [0.1, 0.3], [-0.1, 0.3]],
    finL: [[-1, -2.1], [-2.05, -0.35], [-2.05, 0.35], [-1, -0.2]], finR: [[1, -2.1], [2.05, -0.35], [2.05, 0.35], [1, -0.2]], bell: [[-0.5, 0], [0.5, 0], [0.82, 0.75], [-0.82, 0.75]], bell2: [[-0.34, -5.5], [0.34, -5.5], [0.56, -4.85], [-0.56, -4.85]],
    window: RS.circlePts(0, -6.7, 0.42, 18), loxTank: [[-0.7, -4.75], [0.7, -4.75], [0.7, -3.05], [-0.7, -3.05]], fuelTank: [[-0.7, -2.8], [0.7, -2.8], [0.7, -0.45], [-0.7, -0.45]],
    shell: [[-0.86, -4.88], [0.86, -4.88], [0.86, -0.22], [-0.86, -0.22]],
  };
  const flame = (RS.flamePath = (w, len, f, y0) => {
    const a = w * (1 + 0.1 * Math.sin(f * 9)), s = 0.16 * Math.sin(f * 5.3), p = new Path2D(); p.moveTo(-w * 0.82, y0);
    p.bezierCurveTo(-a * 1.25, y0 + len * 0.3, -a * 0.55 + s, y0 + len * 0.66, s * 1.6, y0 + len); p.bezierCurveTo(a * 0.55 + s, y0 + len * 0.66, a * 1.25, y0 + len * 0.3, w * 0.82, y0); p.closePath(); return p;
  });
  /**
   * Draw the hero. (x, y) is the middle of the full rocket, s = pixels per unit (hull radius), rot = lean in radians (positive = right).
   * o: f1, f2 = engine power 0..1 · fl = flicker value · cut = 0..1 how open the hull is · fill = 0..1 tank level · sep = gap in units between the stages
   *    lower / upper = false leaves a stage out · drop = { x, y, rot, a } extra offset of the falling lower stage, in units
   * paint(g, part, path, info) is called in painter's order with g already in unit space. One screen pixel = info.px units.
   */
  RS.rocket = (g, o, paint) => {
    const { x, y, s, rot = 0, f1 = 0, f2 = 0, fl = 0, cut = 0, fill = 0, sep = 0, lower = true, upper = true, drop } = o, put = (name, path, extra) => paint(g, name, path || RS.PART[name], { px: 1 / s, s, fl, ...extra });
    g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); g.translate(0, 4.6);
    if (lower) {
      g.save(); if (sep || drop) { const d = drop || {}; g.translate(d.x || 0, (d.y || 0) + sep); if (d.rot) { g.translate(0, -2.5); g.rotate(d.rot); g.translate(0, 2.5); } if (d.a != null) g.globalAlpha *= d.a; }
      if (f1 > 0.02) { put('flame', flame(0.95, 4.6 * f1 * (0.92 + 0.08 * Math.sin(fl * 7)), fl, 0.6), { power: f1, len: 4.6 * f1 }); put('core', flame(0.5, 2.6 * f1 * (0.9 + 0.1 * Math.sin(fl * 11)), fl * 1.3, 0.6), { power: f1, len: 2.6 * f1 }); }
      for (const n of ['bell', 'finL', 'finR', 'lower', 'band', 'finC']) put(n);
      if (cut > 0.01) {
        g.save(); g.globalAlpha *= clamp(cut); put('shell');
        for (const [n, top, bot] of [['lox', -4.75, -3.05], ['fuel', -2.8, -0.45]]) {
          put(n + 'Tank', RS.PART[n]); g.save(); g.clip(RS.PART[n]); const lv = lerp(bot, top, clamp(fill)), live = fill > 0.02 && fill < 0.99 ? 0.06 : 0, q = new Path2D(); q.moveTo(-0.8, bot + 0.1);
          for (let i = 0; i <= 8; i++) q.lineTo(-0.8 + i * 0.2, lv + live * Math.sin(i * 1.4 + fl * 1.6)); q.lineTo(0.8, bot + 0.1); q.closePath(); if (fill > 0.005) put(n, q, { top: lv, bot }); g.restore();
        }
        g.restore();
      }
      g.restore();
    }
    if (upper) {
      if (f2 > 0.02) { put('flame', flame(0.62, 3.2 * f2 * (0.92 + 0.08 * Math.sin(fl * 7)), fl, -4.9), { power: f2, second: true, len: 3.2 * f2 }); put('core', flame(0.32, 1.8 * f2, fl * 1.3, -4.9), { power: f2, second: true, len: 1.8 * f2 }); }
      if (sep > 0.05 || !lower) put('bell2'); for (const n of ['inter', 'upper', 'nose', 'window']) put(n);
    }
    g.restore();
  };
  /** the y for RS.rocket that puts the engine bell on baseY */
  RS.stand = (baseY, s) => baseY - 5.35 * s;
  /** the plain painter: flat fills, optional side shade and highlight, optional outline, round = 0..1 cylinder shading. Any part colour may be overridden; null leaves the part out. */
  RS.painter = (c = {}) => {
    const d = { lower: '#f4f1ea', upper: '#f4f1ea', nose: '#e5483a', finL: '#e5483a', finR: '#e5483a', finC: '#c23a2e', band: '#e5483a', inter: '#3a3f4d', bell: '#4a4f5e', bell2: '#4a4f5e', window: '#4fb4f0', shell: '#2a2f3d', loxTank: '#1d3a52', fuelTank: '#4f2f1c', lox: '#59c8f5', fuel: '#ff9a3c', flame: '#ff8a2a', core: '#ffe27a', ...c };
    return (g, part, path, info) => {
      if (d[part] == null) return; g.fillStyle = d[part]; g.fill(path);
      if (d.shade && /lower|upper|nose|inter|band/.test(part)) { g.save(); g.clip(path); g.fillStyle = d.shade; g.fillRect(0.28, -11, 1.2, 12); if (d.light) { g.fillStyle = d.light; g.fillRect(-0.78, -11, 0.22, 12); } g.restore(); }
      if (d.round && /lower|upper|nose|inter|band|bell|flame/.test(part) && part !== 'flame') { const w = part.startsWith('bell') ? 0.8 : 1, l = g.createLinearGradient(-w, 0, w, 0), a = d.round; l.addColorStop(0, `rgba(0,0,0,${0.45 * a})`); l.addColorStop(0.3, `rgba(255,255,255,${0.5 * a})`); l.addColorStop(0.55, 'rgba(0,0,0,0)'); l.addColorStop(1, `rgba(0,0,0,${0.75 * a})`); g.fillStyle = l; g.fill(path); }
      if (part === 'window' && d.glint !== null) { g.fillStyle = d.glint || 'rgba(255,255,255,.75)'; g.beginPath(); g.arc(-0.14, -6.84, 0.1, 0, TAU); g.fill(); }
      if (d.line && !/^(lox|fuel)$/.test(part)) { g.strokeStyle = d.line; g.lineWidth = (d.lw || 4) * info.px; g.lineJoin = 'round'; g.stroke(path); }
    };
  };
  /** silhouette of the whole rocket in unit space (for halos, stickers, masks). Use with RS.unit. */
  RS.silhouette = ({ lower = true, upper = true, fl = 0, f1 = 0, f2 = 0 } = {}) => {
    const p = new Path2D(); for (const n of [...(lower ? ['bell', 'finL', 'finR', 'lower'] : ['bell2']), ...(upper ? ['inter', 'upper', 'nose'] : [])]) p.addPath(RS.PART[n]);
    if (f1 > 0.02) p.addPath(flame(0.95, 4.6 * f1, fl, 0.6)); if (f2 > 0.02) p.addPath(flame(0.62, 3.2 * f2, fl, -4.9)); return p;
  };
  /** enter unit space the way RS.rocket does, run fn(g, px), leave again */
  RS.unit = (g, { x, y, s, rot = 0 }, fn) => { g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); g.translate(0, 4.6); fn(g, 1 / s); g.restore(); };

  // ===== the Earth: rough hand-placed continents [lat, lon], projected onto a ball ===================================================
  RS.LAND = [
    [[70, -165], [71, -130], [68, -95], [62, -78], [52, -56], [45, -65], [35, -76], [26, -80], [30, -90], [20, -97], [16, -88], [9, -80], [16, -98], [23, -108], [34, -119], [48, -125], [58, -138], [60, -160]],
    [[10, -75], [8, -60], [0, -50], [-7, -35], [-22, -41], [-34, -54], [-42, -64], [-54, -69], [-45, -75], [-30, -71], [-15, -76], [-4, -81]],
    [[36, -6], [37, 10], [31, 20], [31, 33], [12, 43], [11, 51], [-5, 40], [-25, 34], [-34, 19], [-18, 12], [0, 9], [5, -5], [14, -17], [28, -12]],
    [[43, -9], [48, -4], [58, 6], [70, 22], [68, 45], [73, 80], [76, 105], [72, 140], [66, 175], [58, 160], [52, 141], [40, 128], [30, 121], [21, 108], [9, 105], [13, 100], [22, 90], [8, 77], [22, 70], [25, 57], [14, 45], [30, 34], [37, 28], [40, 18], [38, 2]],
    [[-12, 131], [-11, 142], [-25, 153], [-38, 147], [-32, 133], [-35, 117], [-22, 114]], [[83, -35], [76, -20], [66, -38], [60, -44], [70, -54], [78, -68]],
    [[35, 137], [42, 144], [44, 142], [36, 134]], [[58, -5], [52, 1], [50, -5]], [[5, 117], [0, 118], [-3, 112], [2, 110]], [[-2, 133], [-9, 147], [-7, 138]], [[-14, 49], [-25, 46], [-20, 44]],
  ].map((poly) => poly.flatMap((a, i) => { const b = poly[(i + 1) % poly.length]; return [0, 0.25, 0.5, 0.75].map((u) => [lerp(a[0], b[0], u) + (u ? (hash(i * 9 + u * 31 + a[0]) - 0.5) * 3.4 : 0), lerp(a[1], b[1], u) + (u ? (hash(i * 5 + u * 17 + a[1]) - 0.5) * 3.4 : 0)]); }));
  /** continents as one path on a ball at (x, y, r); lon = the longitude facing us, lat = tilt */
  RS.landPath = (x, y, r, lon = 0, lat = 15) => {
    const D = Math.PI / 180, p = new Path2D(), sl = Math.sin(lat * D), cl = Math.cos(lat * D);
    for (const poly of RS.LAND) {
      const pts = poly.map(([a, o]) => { const la = a * D, lo = (o - lon) * D, c = Math.cos(la) * Math.cos(lo); return [Math.cos(la) * Math.sin(lo), cl * Math.sin(la) - sl * c, sl * Math.sin(la) + cl * c]; }); if (!pts.some((q) => q[2] > 0.02)) continue;
      pts.forEach(([X, Y, Z], i) => { if (Z < 0) { const m = Math.hypot(X, Y) || 1; X /= m; Y /= m; } i ? p.lineTo(x + X * r, y - Y * r) : p.moveTo(x + X * r, y - Y * r); }); p.closePath();
    }
    return p;
  };
  /** a point on a tilted orbit ellipse; front = it passes in front of the planet */
  RS.orbit = (x, y, rx, ry, a, tilt = -0.35) => { const ex = Math.cos(a) * rx, ey = Math.sin(a) * ry, c = Math.cos(tilt), s = Math.sin(tilt), dx = -Math.sin(a) * rx, dy = Math.cos(a) * ry; return { x: x + ex * c - ey * s, y: y + ex * s + ey * c, rot: Math.atan2(dx * s + dy * c, dx * c - dy * s) + Math.PI / 2, front: Math.sin(a) > 0 }; };
  RS.orbitPath = (x, y, rx, ry, tilt = -0.35, a0 = 0, a1 = TAU) => { const p = new Path2D(); p.ellipse(x, y, rx, ry, tilt, a0, a1); return p; };

  // ===== captions =================================================================================================================
  /**
   * o: size, font, weight, style, color, hi (emphasis), dim (colour of words not spoken yet; leave out to hide them), y (centre of the block), x, align, maxw, lh, upper, lower, ls, stroke, sw, shadow, rot
   *    box: { fill, r, px, py, per: 'block' | 'line' | 'word', stroke, sw } · hiBox: { fill, r, px, py } behind emphasised words · pop: words overshoot in · single: one word at a time
   */
  /** does the caption fit on maxLines (2) lines at this size? */
  RS.fits = (g, k, o) => { const size = o.size || 50; if (size < 34) return true; g.save(); g.font = `${o.style || ''} ${o.weight || 800} ${size}px ${o.font || 'Arial, Helvetica, sans-serif'}`; g.letterSpacing = (o.ls || 0) + 'px'; let n = 1, w = 0; const sp = o.space ?? size * 0.27; for (const c of k.words) { const m = g.measureText(o.upper ? c.word.toUpperCase() : o.lower ? c.word.toLowerCase() : c.word).width; if (w && w + m > (o.maxw || 600)) { n++; w = 0; } w += m + sp; } g.restore(); return n <= (o.maxLines ?? 2); };
  RS.caption = (g, k, o = {}) => {
    if (!o.fit && !o.single && (o.maxLines ?? 2) && !RS.fits(g, k, o)) return RS.caption(g, k, { ...o, size: (o.size || 50) * 0.94 });
    const size = o.size || 50, up = (s) => (o.upper ? s.toUpperCase() : o.lower ? s.toLowerCase() : s), maxw = o.maxw || 600, lh = size * (o.lh || 1.18), x = o.x ?? W / 2, sp = o.space ?? size * 0.27;
    let ws = k.words; if (o.single) ws = k.active < 0 || k.u > 3.6 ? [] : [ws[k.active]]; if (!ws.length) return;
    g.save(); g.font = `${o.style || ''} ${o.weight || 800} ${size}px ${o.font || 'Arial, Helvetica, sans-serif'}`; g.letterSpacing = (o.ls || 0) + 'px'; g.textBaseline = 'middle'; g.textAlign = 'center'; g.lineJoin = 'round';
    const lines = [[]]; let w = 0; for (const c of ws) { const s = up(c.word), m = g.measureText(s).width; if (w + m > maxw && lines[lines.length - 1].length) { lines.push([]); w = 0; } lines[lines.length - 1].push({ s, m, c }); w += m + sp; }
    if (lines.length === 2) { const all = lines.flat(), wide = (l) => l.reduce((n, q) => n + q.m + sp, -sp); let best = 1e9; for (let i = 1; i < all.length; i++) { const a = wide(all.slice(0, i)), b = wide(all.slice(i)), cost = Math.max(a, b) + (a > maxw || b > maxw ? 1e6 : 0) + (all[i].c.key && all[i - 1].c.key ? 400 : 0) + (/[.,?]$/.test(all[i - 1].s) ? -60 : 0); if (cost < best) { best = cost; lines[0] = all.slice(0, i); lines[1] = all.slice(i); } } }      // best split: even lines, break at punctuation, never inside a highlighted phrase
    const cy = o.y ?? 940, top = cy - ((lines.length - 1) * lh) / 2; if (o.rot) { g.translate(x, cy); g.rotate(o.rot); g.translate(-x, -cy); }
    const bx = o.box, widths = lines.map((l) => l.reduce((n, q) => n + q.m + sp, -sp)), px = bx?.px ?? 18, py = bx?.py ?? 10;
    const bg = (X, Y, w2, h2, b) => { g.save(); if (b.shadow) { g.shadowColor = b.shadow; g.shadowBlur = b.blur ?? 18; g.shadowOffsetY = b.dy ?? 6; g.shadowOffsetX = b.dx ?? 0; } RS.rr(g, X, Y, w2, h2, b.r ?? 10, b.fill); g.shadowColor = 'transparent'; if (b.stroke) { g.strokeStyle = b.stroke; g.lineWidth = b.sw || 3; g.stroke(); } g.restore(); };
    if (bx && (bx.per || 'block') === 'block' && (k.t >= ws[0].start || o.dim)) { const m = Math.max(...widths); bg((o.align === 'left' ? x : x - m / 2) - px, top - lh / 2 - py, m + px * 2, lines.length * lh + py * 2, bx); }
    lines.forEach((l, li) => {
      const y = top + li * lh; let X = o.align === 'left' ? x : x - widths[li] / 2; if (bx?.per === 'line' && k.t >= l[0].c.start) bg(X - px, y - lh / 2 - py + 4, widths[li] + px * 2, lh + py * 2 - 8, bx);
      for (const q of l) {
        const on = k.t >= q.c.start, age = k.t - q.c.start, cx = X + q.m / 2; X += q.m + sp; if (!on && !o.dim) continue;
        g.save(); g.translate(cx, y); if (on && o.pop) { const sc = lerp(o.popFrom ?? 0.6, 1, E.back(clamp(age / 0.16))); g.scale(sc, sc); } if (o.jit) g.rotate((hash(q.c.start * 31) - 0.5) * o.jit);
        if (bx?.per === 'word' && on) bg(-q.m / 2 - px, -lh / 2 - py + 4, q.m + px * 2, lh + py * 2 - 8, bx); if (o.hiBox && q.c.key && on) bg(-q.m / 2 - (o.hiBox.px ?? 8), -lh / 2 + 2 - (o.hiBox.py ?? 0), q.m + 2 * (o.hiBox.px ?? 8), lh - 4 + 2 * (o.hiBox.py ?? 0), o.hiBox);
        if (o.shadow && on) { g.shadowColor = o.shadow; g.shadowBlur = o.blur ?? 8; g.shadowOffsetY = o.dy ?? 3; g.shadowOffsetX = o.dx ?? 0; }
        if (o.sw) { g.lineWidth = o.sw; g.strokeStyle = o.stroke || '#000'; g.strokeText(q.s, 0, 0); g.shadowColor = 'transparent'; } g.fillStyle = !on ? o.dim : q.c.key ? o.hi || o.color || '#fff' : o.color || '#fff'; g.fillText(q.s, 0, 0); g.restore();
      }
    });
    g.restore();
  };

  /** captions in the 5 x 7 bitmap font. px = size of one font pixel on the page, a multiple of the pixel size of the look. hi, color, outline / shadow, y = top, keep = lower case, box = { fill, stroke } */
  RS.pixelCaption = (g, k, o = {}) => {
    const px = o.px || 6, maxw = o.maxw || 620, keep = !!o.keep, gap = (keep ? 5 : 6) * px, lh = (o.lh || 13) * px, lines = [[]]; let w = 0;
    for (const c of k.words) { const s = o.case === 'lower' ? c.word.toLowerCase() : c.word, m = PX.width(s, px, keep); if (w + m > maxw && lines[lines.length - 1].length) { lines.push([]); w = 0; } lines[lines.length - 1].push({ s, m, c }); w += m + gap; }
    if (lines.length === 2 && lines[1].length === 1 && lines[0].length > 2) lines[1].unshift(lines[0].pop()); const total = (l) => l.reduce((n, q) => n + q.m + gap, -gap), snap = (v) => Math.round(v / px) * px;
    lines.forEach((l, li) => { let x = snap((o.x ?? W / 2) - total(l) / 2); const y = snap((o.y ?? 900) + li * lh); if (o.box && k.t >= l[0].c.start) { g.fillStyle = o.box.stroke || '#fff'; g.fillRect(x - 4 * px, y - 4 * px, snap(total(l)) + 8 * px, 15 * px); g.fillStyle = o.box.fill; g.fillRect(x - 3 * px, y - 3 * px, snap(total(l)) + 6 * px, 13 * px); }
      for (const q of l) { const age = k.t - q.c.start; if (age >= 0) PX.draw(g, q.s, x, y - (age < 0.07 && !o.still ? px : 0), px, q.c.key ? o.hi || '#ffd23f' : o.color || '#fff', { keep, shadow: o.shadow, outline: o.outline }); x += q.m + gap; } });
  };

  // ===== transitions: fn(g, A, B, q, k) draws the mix of two full frames at q = 0..1 ===================================================
  const whole = (g, c, x = 0, y = 0) => g.drawImage(c, x, y, W, H), clipTo = (g, path, fn) => { g.save(); g.beginPath(); path(g); g.clip(); fn(); g.restore(); };
  RS.TRANS = {
    cut: (g, A, B, q) => whole(g, q < 0.5 ? A : B),
    fade: (g, A, B, q) => { whole(g, A); g.globalAlpha = E.io(q); whole(g, B); g.globalAlpha = 1; },
    dip: (g, A, B, q) => { whole(g, q < 0.5 ? A : B); g.fillStyle = `rgba(0,0,0,${1 - Math.abs(q - 0.5) * 2})`; g.fillRect(0, 0, W, H); },
    flash: (g, A, B, q) => { whole(g, q < 0.35 ? A : B); g.fillStyle = `rgba(255,255,255,${q < 0.35 ? q / 0.35 : 1 - (q - 0.35) / 0.65})`; g.fillRect(0, 0, W, H); },
    whip: (g, A, B, q) => { const e = E.io3(q), b = Math.sin(Math.PI * q) * 90; for (let i = 0; i < 6; i++) { g.globalAlpha = 1 / (i + 1); const o = (i / 5 - 0.5) * b; whole(g, A, -e * W + o); whole(g, B, W - e * W + o); } g.globalAlpha = 1; },
    rise: (g, A, B, q) => { const e = E.io3(q); whole(g, A, 0, e * H); whole(g, B, 0, e * H - H); },
    slide: (g, A, B, q) => { const e = E.io3(q); whole(g, A, -e * W); whole(g, B, W - e * W); },
    wipe: (g, A, B, q) => { whole(g, A); const e = E.io(q) * (W + 300); clipTo(g, (c) => { c.moveTo(0, 0); c.lineTo(e, 0); c.lineTo(e - 300, H); c.lineTo(0, H); }, () => whole(g, B)); },
    iris: (g, A, B, q) => { const out = q < 0.5, r = (out ? 1 - q * 2 : q * 2 - 1) * 760; g.fillStyle = '#000'; g.fillRect(0, 0, W, H); clipTo(g, (c) => c.arc(W / 2, H * 0.48, Math.max(0.1, r), 0, TAU), () => whole(g, out ? A : B)); },
    blocks: (g, A, B, q) => { whole(g, A); const n = 9, s = W / n; clipTo(g, (c) => { for (let y = 0; y < Math.ceil(H / s); y++) for (let x = 0; x < n; x++) if (hash(x * 13.7 + y * 91.3) < q * 1.05) c.rect(x * s, y * s, s, s); }, () => whole(g, B)); },
    blinds: (g, A, B, q) => { whole(g, A); const n = 10, h = H / n; clipTo(g, (c) => { for (let i = 0; i < n; i++) c.rect(0, i * h, W, h * clamp(q * 1.6 - i * 0.06)); }, () => whole(g, B)); },
    pixelate: (g, A, B, q) => { const m = Math.max(1, Math.round(Math.sin(Math.PI * q) * 46)), w = Math.ceil(W / m), h = Math.ceil(H / m), s = RS.layer('__pix', w, h); s.drawImage(q < 0.5 ? A : B, 0, 0, W / m, H / m); g.save(); g.imageSmoothingEnabled = false; g.drawImage(s.canvas, 0, 0, w * m, h * m); g.restore(); },
    zoom: (g, A, B, q) => { const a = q < 0.5, z = a ? 1 + E.in3(q * 2) * 1.6 : 1.5 - 0.5 * E.out3(q * 2 - 1); g.save(); g.translate(W / 2, H / 2); g.scale(z, z); g.translate(-W / 2, -H / 2); whole(g, a ? A : B); g.restore(); },
    tear: (g, A, B, q) => {
      whole(g, B); const e = E.in2(q), r = RS.rng(4), pts = Array.from({ length: 27 }, (_, i) => [W / 2 + (r() - 0.5) * 60, i * 50 - 10]);
      for (const side of [-1, 1]) { g.save(); g.translate(side * e * W * 0.66, e * 60); g.rotate(side * e * 0.12); const p = new Path2D(); pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); p.lineTo(side < 0 ? -40 : W + 40, H + 20); p.lineTo(side < 0 ? -40 : W + 40, -20); p.closePath(); g.shadowColor = 'rgba(0,0,0,.5)'; g.shadowBlur = 24; g.fillStyle = '#f5efe0'; g.fill(p); g.shadowColor = 'transparent'; g.clip(p); whole(g, A, side * 6); g.restore(); }
    },
    page: (g, A, B, q) => {
      whole(g, B); const e = E.io(q), x = W * (1 - e); clipTo(g, (c) => c.rect(0, 0, x, H), () => whole(g, A));
      if (e > 0 && e < 1) { const w = 150 * Math.sin(Math.PI * e) + 10, l = g.createLinearGradient(x - w, 0, x + 50, 0); l.addColorStop(0, 'rgba(255,255,255,.95)'); l.addColorStop(0.6, 'rgba(225,215,195,1)'); l.addColorStop(0.75, 'rgba(0,0,0,.35)'); l.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = l; g.fillRect(x - w, 0, w + 50, H); }
    },
    glitch: (g, A, B, q) => {
      const c = q < 0.5 ? A : B, f = Math.floor(q * 9), m = Math.sin(Math.PI * q); whole(g, c);
      for (let i = 0; i < 16; i++) { const y = Math.floor(hash(f * 7 + i) * H), h = 12 + Math.floor(hash(f + i * 3) * 80), o = (hash(f * 3 + i * 5) - 0.5) * 260 * m; clipTo(g, (z) => z.rect(0, y, W, h), () => whole(g, c, o)); }
      g.globalCompositeOperation = 'screen'; g.globalAlpha = 0.5 * m; whole(g, B, 22 * m); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
    },
  };

  // ===== the clock ================================================================================================================
  // Give every beat its start (b.t), length (b.d) and words. Words may come with real timestamps from a voice (seconds from the start of the video);
  // without them they are spread over the first 2.5 s of the beat by length. *word* in a line marks the emphasised word.
  let at0 = 0;
  STORY.beats.forEach((b, i) => {
    b.index = i; b.d = b.seconds || STORY.beat; b.t = at0; at0 += b.d; b.line ??= ''; b.text = b.line.replace(/\*/g, ''); if (b.words) return;
    const raw = (b.line.match(/\*[^*]+\*|\S+/g) || []).flatMap((m) => (m[0] === '*' ? m.slice(1, -1).split(' ').map((w) => [w, true]) : [[m, false]])), total = raw.reduce((n, [w]) => n + w.length + 2, 0); let t = b.t + 0.25;
    b.words = raw.map(([word, key]) => { const d = (2.5 * (word.length + 2)) / total, w = { word, key, start: +t.toFixed(3), end: +(t + d).toFixed(3) }; t += d; return w; });
  });
  STORY.duration ??= at0; STORY.fps ??= 30; const M = STORY.marks;
  /** everything a scene can ask about time. i = beat, u = seconds into the beat */
  const makeK = (RS.makeK = (i, u, t) => {
    const b = STORY.beats[i], BEAT = b.d, T = t ?? b.t + u, k = { t: T, i, u, p: clamp(u / BEAT), beat: b, words: b.words, fl: Math.floor(T * 24) * 0.71 };
    k.active = b.words.reduce((a, w, n) => (T >= w.start ? n : a), -1);
    if (!M) return k;                                                                                                                         // the rest belongs to the rocket story
    k.fill = i === 1 ? seg(u, ...M.fill, 'io') : i < 1 ? 0 : 1; k.pct = Math.round(90 * k.fill);                                          // tanks and the 90% counter
    k.ign = i === 2 ? seg(u, M.ignition, M.ignition + 0.35, 'out3') : i === 3 ? 1 : i === 4 ? 1 - seg(u, 0.7, 1.0) : 0;                        // main engine power
    k.rise = i === 2 ? E.in2(clamp((u - M.liftoff) / (BEAT - M.liftoff))) : i > 2 ? 1 : 0;                                                  // height above the pad
    k.tilt = i === 3 ? seg(u, ...M.tilt, 'io') : i > 3 ? 1 : 0;                                                                            // lean, 0 vertical .. 1 leaned over
    k.sep = i === 4 ? clamp((u - M.separation) / (BEAT - M.separation)) : i > 4 ? 1 : 0; k.eng2 = i === 4 ? seg(u, M.secondEngine, M.secondEngine + 0.3, 'out3') : 0;
    k.spd = i === 5 ? 7.8 * seg(u, ...M.speed, 'out2') : 0; k.kms = k.spd.toFixed(1);
    k.q = [0, 0, 0.1 * k.rise, 0.1 + 0.3 * k.p, 0.4 + 0.22 * k.p, 0.62 + 0.38 * seg(u, 0, M.speed[1], 'io')][i]; k.tel = STORY.telemetry(k.q);      // mission progress for charts
    const s = i === 2 ? seg(u, 0.3, 0.6) * (1 - seg(u, 1.6, 3.6) * 0.7) : i === 4 ? Math.max(0, 1 - Math.abs(u - 1.28) * 4) : 0; k.shake = [RS.noise(T * 22, 3) * 10 * s, RS.noise(T * 22, 8) * 10 * s]; k.shakeAmt = s;
    return k;
  });

  /** what the soundtrack really sounds like at second t: { bands: 48 levels 0..1 (bass first), wave: 64 samples -1..1, level } */
  RS.audio = (t) => { const a = window.RS_SPECTRUM; if (!a) throw new Error('no spectrum.js: run node scripts/build-spectrum.mjs'); a.raw ||= Uint8Array.from(atob(a.data), (c) => c.charCodeAt(0)); const w = a.bands + a.wave, o = clamp(Math.round(t * a.fps), 0, a.frames - 1) * w, bands = Array.from(a.raw.subarray(o, o + a.bands), (v) => v / 255); return { bands, wave: Array.from(a.raw.subarray(o + a.bands, o + w), (v) => v / 127.5 - 1), level: bands.reduce((x, y) => x + y, 0) / a.bands }; };
  /** hull radius at height y (0 = engine end, 10 = tip) */
  RS.hull = (y) => { const P = [[0, 1], [7.6, 1], [8.1, 0.97], [8.65, 0.86], [9.1, 0.68], [9.6, 0.42], [9.86, 0.2], [10, 0]]; for (let i = 1; i < P.length; i++) if (y <= P[i][0]) return lerp(P[i - 1][1], P[i][1], (y - P[i - 1][0]) / (P[i][0] - P[i - 1][0])); return 0; };
  /** n points on the rocket in 3D: { x, y, z, part }, y 0..10, axis at 0. For particles, dots and point clouds */
  RS.points = (n, seed = 4) => { const r = RS.rng(seed), out = []; while (out.length < n) { const q = r(); if (q < 0.2) { const a = Math.floor(r() * 4) * Math.PI / 2, d = 0.92 + r() * 1.15, t = (d - 0.92) / 1.13, y = lerp(lerp(0.2, -0.35, t), lerp(2.1, 0.35, t), r()); out.push({ x: Math.cos(a) * d, y, z: Math.sin(a) * d, part: 'fin' }); } else { const y = r() * 10, R = RS.hull(y), a = r() * TAU; if (r() > R + 0.15) continue; const win = Math.hypot(y - 6.7, Math.sin(a) * R) < 0.5 && Math.cos(a) > 0; out.push({ x: Math.sin(a) * R, y, z: Math.cos(a) * R, part: win ? 'window' : y > 7.6 ? 'nose' : y > 5.5 ? 'upper' : y > 5 ? 'inter' : Math.abs(y - 3.15) < 0.25 ? 'band' : 'lower' }); } } return out; };

  // ===== sound: one cue sheet from the brief, voiced by the pack =======================================================================
  RS.cues = (snd = {}) => {
    const b = (i) => STORY.beats[i].t, v = snd.vol ?? 1, c = [{ k: 'music', from: 0, to: STORY.duration, style: snd.music || 'pulse', bpm: snd.bpm || 104, root: snd.root || 43, vol: snd.bed ?? 0.26 }], ui = snd.ui || 'tick', cut = snd.cut || 'whoosh';
    const add = (t, k, x = {}) => c.push({ t: Math.max(0, t), k, ...x, vol: (x.vol ?? 0.4) * v });
    STORY.beats.forEach((q, i) => { if (i) add(b(i) - 0.16, cut, cut === 'whoosh' || cut === 'swish' ? { dur: 0.36, up: true, vol: 0.34 } : { vol: 0.45 }); q.words.forEach((w) => w.key && add(w.start, ui, ui === 'blip' ? { f: 980, dur: 0.06, vol: 0.22 } : { vol: 0.32 })); });
    if (!M) return c.concat(snd.extra || []);                                                                                                    // your story: music, cuts and key words, plus sound.extra
    add(0.1, snd.open || 'chime', { notes: [67, 72, 76], vol: 0.3 });
    for (let j = 0; j < 9; j++) add(b(1) + 0.5 + j * 0.21, 'blip', { f: 320 + j * 70, dur: 0.07, wave: snd.wave || 'sine', vol: 0.16 }); add(b(1) + 2.4, snd.hit || 'pop', { vol: 0.5 });
    add(b(2) + 0.35, 'boom', { size: snd.boom ?? 1, vol: 0.8 }); add(b(2) + 0.35, 'rumble', { dur: 3.5, vol: 0.5 }); add(b(2) + 0.4, 'fire', { dur: 3.4, vol: 0.34 });
    add(b(3) + 0.1, 'fire', { dur: 3.6, vol: 0.22 }); add(b(3) + 0.3, 'whoosh', { dur: 2.6, up: true, vol: 0.3 });
    add(b(4), 'fire', { dur: 0.9, vol: 0.22 }); add(b(4) + 1.2, 'thud', { vol: 0.7 }); add(b(4) + 1.22, 'snap', { pitch: 0.7, vol: 0.5 }); add(b(4) + 2.0, 'boom', { size: 0.45, vol: 0.55 }); add(b(4) + 2.05, 'fire', { dur: 1.9, vol: 0.2 });
    add(b(5) + 0.1, 'sparkle', { vol: 0.35 }); add(b(5) + 2.2, snd.end || 'chime', { notes: [60, 67, 72, 76], vol: 0.45 });
    return c.concat(snd.extra || []);
  };

  // ===== run a pack ===============================================================================================================
  /**
   * RS.define({
   *   scenes: [pad, tanks, liftoff, turn, staging, orbit],   each (g, k) => void, drawing in 720 x 1280 coordinates
   *   init(RS)          once, may be async            res: [w, h]    draw small, scale up with hard pixels
   *   step: 12          animate the picture at 12 drawings per second (captions stay smooth)
   *   open: 0.9         start the first scene 0.9 s in, so frame 0 (the cover) is never an empty page
   *   creep: 0.02       push in by 2 % during every beat, so a finished picture never stands still
   *   before / after    (g, k) => void, around every scene           small(canvas, k)  on the low-res picture: palette, dither
   *   finish            (g, k) => void, on the full-size frame after the transition, under the caption
   *   caption           options for RS.caption, or (g, k) => void     post(g, k)    last, over everything
   *   transition        a name in RS.TRANS or (g, A, B, q, k) => void, transDur seconds
   *   sound             { music, bpm, root, bed, ui, cut, hit, open, end, wave, boom, extra }
   *   three: true       load three.js and kit/story-3d.js before init
   *   spectrum: true    load spectrum.js of the pack: RS.audio(t) then returns the real levels of the soundtrack
   * })
   */
  let def = null; RS.define = (d) => { def = d; };
  const start = async () => {
    await new Promise((r) => (document.readyState === 'complete' ? r() : addEventListener('load', r)));
    const load = (src) => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('cannot load ' + src)); document.head.appendChild(s); });
    if (window.RS_PACK) await load(window.RS_PACK); if (!def) throw new Error('story.js did not call RS.define'); if (def.scenes?.length !== STORY.beats.length) throw new Error(`a pack needs ${STORY.beats.length} scenes`);
    if (def.spectrum && window.RS_PACK) await load(window.RS_PACK.replace('story.js', 'spectrum.js'));                          // window.RS_SPECTRUM, made by scripts/build-spectrum.mjs
    if (def.three) { await load((window.RS_KIT || '') + 'vendor/three.min.js'); await load((window.RS_KIT || '') + 'story-3d.js'); }
    const out = document.getElementById('c').getContext('2d'), S = window.RS_SCALE || 1, [rw, rh] = def.res || [W * S, H * S], reads = { willReadFrequently: !!def.res }, bufs = [RS.mk(rw, rh), RS.mk(rw, rh)], comp = RS.mk(rw, rh), td = def.transDur ?? 0.4;
    const trans = typeof def.transition === 'function' ? def.transition : RS.TRANS[def.transition || 'cut']; if (!trans) throw new Error('unknown transition ' + def.transition);
    if (document.fonts) await document.fonts.ready; RS.def = def; if (def.init) await def.init(RS);
    out.canvas.width = W * S; out.canvas.height = H * S; RS.scale = S;                                                                           // RS_SCALE = 1.5 draws at 1080 x 1920 instead of enlarging
    const reset = (c) => { const g = c.getContext('2d', reads); g.setTransform(rw / W, 0, 0, rh / H, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.filter = 'none'; return g; };
    const scene = (c, i, u) => { if (!i && def.open) u = def.open + u * (1 - def.open / STORY.beats[0].d); const g = reset(c), k = makeK(i, u); g.clearRect(0, 0, W, H); if (def.creep) { const z = 1 + def.creep * k.p; g.translate(W / 2, H * 0.44); g.scale(z, z); g.translate(-W / 2, -H * 0.44); } for (const f of [def.before, def.scenes[i], def.after]) if (f) { g.save(); f(g, k); g.restore(); } };
    const last = STORY.beats.length - 1, at = (t) => { let i = last; while (i && STORY.beats[i].t > t) i--; return [i, t - STORY.beats[i].t]; };
    window.renderAt = (time) => {
      const t = clamp(time, 0, STORY.duration - 1e-4), q = def.step ? Math.floor(t * def.step + 1e-6) / def.step : t, [i, u] = at(q), k = makeK(...at(t), t), BEAT = STORY.beats[i].d, c = reset(comp); let j = -1, w = 0;
      if (def.transition && def.transition !== 'cut') { if (i < last && BEAT - u < td / 2) { j = i; w = 0.5 - (BEAT - u) / td; } else if (i > 0 && u < td / 2) { j = i - 1; w = 0.5 + u / td; } }
      if (j >= 0) { scene(bufs[0], j, j === i ? u : STORY.beats[j].d - 1e-3); scene(bufs[1], j + 1, j === i ? 0 : u); c.save(); trans(c, bufs[0], bufs[1], w, k); c.restore(); } else { scene(bufs[0], i, u); whole(c, bufs[0]); }
      if (def.small) def.small(comp, makeK(i, u));
      out.setTransform(S, 0, 0, S, 0, 0); out.globalAlpha = 1; out.globalCompositeOperation = 'source-over'; out.filter = 'none'; out.imageSmoothingEnabled = !def.res; whole(out, comp); out.imageSmoothingEnabled = true;
      for (const f of [def.finish, typeof def.caption === 'function' ? def.caption : (g, kk) => RS.caption(g, kk, def.caption), def.post]) if (f) { out.save(); f(out, k); out.restore(); }
    };
    window.SHOWCASE = { canvas: '#c', duration: STORY.duration, fps: STORY.fps, cues: RS.cues(def.sound) }; window.renderAt(0); window.__ready = true;
  };
  start().catch((e) => { window.__error = (e && e.stack) || String(e); window.__ready = true; console.error(e); });
})();
