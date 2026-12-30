// Example story for the 'stat-reveal' style: the rocket example from
// satyaxbt/reel-skills styles/data-and-charts/stat-reveal/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Stat reveal. One number owns the frame in every beat; a hundred identical little rockets make it physical.
(() => {
  const { seg, lerp, clamp, text, rocket, painter, E, disc } = RS, F = 'Impact, "Arial Narrow", sans-serif', S = '"Segoe UI", Arial, sans-serif', C = { bg: '#f4d03f', ink: '#1a1a1a', red: '#e8402a', blue: '#1f6feb', soft: '#e0bb22', white: '#fffaf0' };
  const flat = (c, o = {}) => painter({ lower: c, upper: c, nose: c, finL: c, finR: c, finC: null, band: null, inter: c, bell: c, bell2: c, window: C.bg, glint: null, flame: C.red, core: C.white, ...o }), ink = flat(C.ink), hero = painter({ lower: C.white, upper: C.white, nose: C.red, finL: C.red, finR: C.red, finC: '#b82f1d', band: C.red, inter: C.ink, bell: C.ink, bell2: C.ink, window: C.blue, flame: C.red, core: C.white, line: C.ink, lw: 4 });
  const num = (g, s, u, size = 330, c = C.ink, y = 440) => { const z = 1 + 0.07 * Math.sin(Math.PI * clamp(u)); g.font = `400 ${size}px ${F}`; const w = g.measureText(s).width; text(g, s, 360, y, { font: F, weight: 400, size, align: 'center', color: c, sx: Math.min(1, 640 / w) * z, sy: z }); };
  const sub = (g, s, q, y = 506) => text(g, s, 360, y, { font: S, weight: 700, size: 36, align: 'center', color: C.ink, alpha: q });
  const crowd = (g, fn, y0 = 560, cols = 20, rows = 5, dx = 31, dy = 62, s = 4.7) => { for (let i = 0; i < cols * rows; i++) { const x = 360 - ((cols - 1) * dx) / 2 + (i % cols) * dx, y = y0 + Math.floor(i / cols) * dy, o = fn(i, i % cols, Math.floor(i / cols)); if (o) rocket(g, { x: x + (o.x || 0), y: y + (o.y || 0), s: s * (o.z || 1), rot: o.rot || 0, ...o.r }, o.p || ink); } };
  RS.define({
    creep: 0.024,
    before: (g) => { g.fillStyle = C.bg; g.fillRect(0, 0, 720, 1280); },
    scenes: [
      (g, k) => { num(g, '200 km', seg(k.u, 0.3, 0.6), 260, C.ink, 380); sub(g, 'up: that is where low orbits begin', seg(k.u, 0.6, 0.9), 440); g.fillStyle = C.ink; g.fillRect(40, 840, 640, 8); rocket(g, { x: 360, y: RS.stand(840, 31), s: 31 }, hero); crowd(g, (i, c, r) => (Math.abs(c - 9.5) < 3 ? null : { y: -Math.abs(Math.sin(k.t * 5 + c * 0.7)) * 8 }), 808, 20, 1); },
      (g, k) => { num(g, k.pct + '%', seg(k.u, 2.4, 2.7)); sub(g, 'of every rocket is fuel and oxygen', seg(k.u, 0.3, 0.6)); crowd(g, (i) => { const on = seg(k.fill * 90, i, i + 1.5), full = i < 90; return { z: full && on > 0 && on < 1 ? 1.35 : 1, p: full ? (on > 0.5 ? (i % 3 === 2 ? RED : BLUE) : GHOST) : ink }; }); },
      (g, k) => { const s = k.u < 0.35 ? '0' : Math.round(k.rise * 100) + ' m'; num(g, s === '0' ? 'GO' : 'UP', seg(k.u, 0.9, 1.1), 330, k.u < 0.9 ? C.red : C.ink); sub(g, 'because the gas goes down', seg(k.u, 1.2, 1.5)); g.save(); g.beginPath(); g.rect(0, 530, 720, 800); g.clip(); crowd(g, (i, c, r) => { const late = RS.hash(i) * 0.5, q = E.in2(clamp((k.u - 0.9 - late) / 2.6)); return { y: 60 - q * 700, r: { f1: seg(k.u, 0.35 + late, 0.6 + late), fl: k.fl + i }, p: i === 49 ? hero : ink }; }, 620, 10, 3, 62, 110, 8); g.restore(); for (let i = 0; i < 12; i++) RS.arrow(g, 60 + i * 55, 800, 60 + i * 55, 800 + 50 * k.ign, C.red, 8, 22); },
      (g, k) => { const a = Math.round(62 * k.tilt); num(g, a + '°', seg(k.u, 3.2, 3.5)); sub(g, 'of lean: the race is sideways now', seg(k.u, 0.8, 1.1)); crowd(g, (i, c, r) => ({ rot: 1.08 * E.io(clamp(k.tilt * 1.5 - c * 0.025)), x: k.tilt * 18, r: { f1: 1, fl: k.fl + i }, p: i === 14 ? hero : ink }), 610, 8, 3, 78, 104, 8.4); },
      (g, k) => { const d = k.sep; num(g, k.u < 1.2 ? '2' : '1', seg(k.u, 1.2, 1.5), 330, k.u < 1.2 ? C.ink : C.red, 420); sub(g, k.u < 1.2 ? 'stages' : 'stage left', 1, 486); crowd(g, (i, c, r) => { const u = Math.max(0, k.u - 1.2 - c * 0.04); return { y: 40 - seg(k.u, 2, 4, 'in2') * 110, r: { f1: k.ign, f2: k.eng2, fl: k.fl + i, sep: Math.min(1, u * 3), drop: { y: u * u * 10, rot: u * (i % 2 ? 1 : -1) * 0.8 } }, p: i === 9 ? hero : ink }; }, 590, 7, 2, 90, 190, 13); },
      (g, k) => { num(g, k.kms, seg(k.u, 2.2, 2.5), 340, C.ink, 440); sub(g, 'km a second: round the Earth in 88 min', seg(k.u, 0.6, 1), 500); const cx = 360, cy = 712, R = 152; disc(g, cx, cy, 104, C.blue); g.fillStyle = C.white; g.fill(RS.landPath(cx, cy, 104, -60 + k.u * 12)); for (let i = 0; i < 24; i++) { const a = -2.4 + k.u * 0.7 - (i / 24) * RS.TAU; rocket(g, { x: cx + Math.cos(a) * R, y: cy + Math.sin(a) * R, s: i ? 4.2 : 9, rot: a + Math.PI, lower: false }, i ? ink : hero); } },
    ],
    init() { RED = flat(C.red); BLUE = flat(C.blue); GHOST = flat(C.soft); },
    transition: 'rise', transDur: 0.3,
    caption: { font: S, size: 46, weight: 800, y: 958, color: C.white, hi: C.bg, box: { fill: C.ink, r: 0, px: 24, py: 14 }, maxw: 580 }, sound: { music: 'epic', bpm: 110, ui: 'tick', hit: 'boom', cut: 'thud' },
  });
  let RED, BLUE, GHOST;
})();
