// Example story for the 'kinetic-black' style: the rocket example from
// satyaxbt/reel-skills styles/data-and-charts/kinetic-black/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Kinetic type on black. No pictures at all: the word ROCKET, stacked letter by letter, IS the rocket.
(() => {
  const { seg, lerp, clamp, text, E, hash } = RS, F = 'Impact, "Arial Narrow", sans-serif', C = { hot: '#ff4b2b', ink: '#ffffff', dim: '#6b6b70' }, L = [...'ROCKET'];
  const word = (g, s, x, y, size, o = {}) => text(g, s, x, y, { font: F, weight: 400, size, align: 'center', base: 'middle', ...o });
  /** the hero: six stacked letters, a triangle for the nose, two for fins. parts: gap opens between letter 3 and 4 */
  const hero = (g, x, y, s, { rot = 0, gap = 0, drop = 0, flame = 0, fill = -1, k, lower = true } = {}) => {
    g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); const put = (i, dy) => { const yy = -250 + i * 100 + dy; word(g, L[i], 0, yy, 122, { sx: 1.35, color: C.ink }); if (fill >= 0 && i >= 2) { g.save(); g.beginPath(); const lv = clamp(fill * 4 - (5 - i)); g.rect(-80, yy + 50 - 100 * lv, 160, 100 * lv); g.clip(); word(g, L[i], 0, yy, 122, { sx: 1.35, color: i > 3 ? C.hot : '#8a8a92' }); g.restore(); } };
    g.fillStyle = C.ink; g.beginPath(); g.moveTo(-46, -316 - gap); g.lineTo(0, -410 - gap); g.lineTo(46, -316 - gap); g.fill(); for (const i of [0, 1, 2]) put(i, -gap);
    if (lower) { g.save(); g.translate(0, drop); g.rotate(-drop * 0.0011); for (const i of [3, 4, 5]) put(i, 0); g.fillStyle = C.hot; for (const d of [-1, 1]) { g.beginPath(); g.moveTo(d * 52, 190); g.lineTo(d * 112, 300); g.lineTo(d * 52, 290); g.fill(); } if (flame > 0) ['G', 'A', 'S'].forEach((c, i) => { const j = hash(Math.floor(k.t * 14) + i * 7); word(g, c, (j - 0.5) * 14, 350 + i * 78 * flame, 92 - i * 18, { color: C.hot, alpha: flame * (1 - i * 0.22), sx: 1.2 }); }); g.restore(); }
    g.restore();
  };
  const slam = (u, a, d = 0.18) => ({ s: lerp(1.8, 1, seg(u, a, a + d, 'out3')), a: seg(u, a, a + 0.06) });
  RS.define({
    creep: 0.024,
    before: (g, k) => { g.fillStyle = '#000'; g.fillRect(0, 0, 720, 1280); g.fillStyle = '#1d1d20'; g.fillRect(60, 1204, 600, 4); g.fillStyle = C.hot; g.fillRect(60, 1204, 600 * (k.t / 24), 4); },
    scenes: [
      (g, k) => { hero(g, 360, 580, lerp(1.16, 0.86, seg(k.u, 0.1, 0.45, 'out3')), { k }); const q = slam(k.u, 2.1); g.save(); g.globalAlpha = q.a; word(g, '?', 588, 540, 360, { color: C.hot, sx: q.s, sy: q.s }); g.restore(); },
      (g, k) => { hero(g, 190, 590, 0.82, { k, fill: k.fill }); const s = 1 + 0.06 * E.bounce(seg(k.u, 2.4, 2.8)); word(g, k.pct, 500, 480, 330, { color: C.ink, sx: s, sy: s }); word(g, 'PERCENT', 500, 660, 94, { color: C.hot }); word(g, 'FUEL + OXYGEN', 500, 742, 46, { color: C.dim, ls: 2 }); },
      (g, k) => { const r = k.rise; g.save(); g.translate(...k.shake); word(g, 'DOWN', 360, lerp(-200, 742, seg(k.u, 0.35, 0.6, 'in2')) + r * 22, 250, { color: C.hot, sy: lerp(1, 0.72, r) }); hero(g, 360, 520 - r * 70, 0.62, { k, flame: k.ign * 0.9 }); word(g, 'UP', 124, lerp(440, 250, r), 200, { alpha: seg(k.u, 0.9, 1.1), sy: 1 + r * 0.5 }); word(g, 'UP', 596, lerp(440, 250, r), 200, { alpha: seg(k.u, 0.9, 1.1), sy: 1 + r * 0.5 }); g.restore(); },
      (g, k) => { const rot = k.tilt * 1.2, x = lerp(200, 420, k.tilt), y = lerp(600, 380, k.tilt); hero(g, x, y, 0.56, { k, rot, flame: 1 }); const w = seg(k.u, 1.9, 2.6, 'out3'); for (let i = 3; i >= 0; i--) word(g, 'SIDEWAYS', lerp(-400, 360, w) - i * 46 * (1.4 - w), 742, 168, { color: i ? `rgba(255,75,43,${0.28 - i * 0.07})` : C.hot, alpha: w > 0 ? 1 : 0 }); },
      (g, k) => { const d = Math.max(0, k.u - 1.2); g.beginPath(); g.rect(0, 0, 720, 862); g.clip(); hero(g, 360 + seg(k.u, 2, 4, 'in2') * 60, 470 - seg(k.u, 2, 4, 'in2') * 150, 0.72, { k, gap: Math.min(60, d * 160), drop: d * d * 330, flame: k.ign }); if (k.eng2 > 0) word(g, 'GO', 360 + seg(k.u, 2, 4, 'in2') * 60, 540 - seg(k.u, 2, 4, 'in2') * 150, 110 + 14 * hash(Math.floor(k.t * 14)), { color: C.hot }); const q = slam(k.u, 1.2); if (k.u > 1.2) word(g, 'DROP', 168, 300, 130, { alpha: q.a, sx: q.s, sy: q.s, color: C.hot, rot: -0.08 }); if (k.u > 2.6) word(g, 'LIGHTER', 520, 766, 104, { alpha: seg(k.u, 2.6, 2.75) }); },
      (g, k) => { const R = 212, cx = 360, cy = 590; g.save(); g.translate(cx, cy); word(g, 'EARTH', 0, 0, 138, { sx: 0.92, color: C.ink }); g.strokeStyle = C.dim; g.lineWidth = 3; g.beginPath(); g.arc(0, 0, R, 0, 7); g.stroke(); const a0 = -2.2 + k.u * 0.6; [...'falling falling falling falling'.toUpperCase()].reverse().forEach((c, i) => { const a = a0 - 0.36 - i * 0.125; g.save(); g.rotate(a); g.translate(0, -R); g.rotate(0); word(g, c, 0, 0, 40, { color: C.dim, alpha: clamp(1 - i / 30) }); g.restore(); }); g.rotate(a0); g.translate(0, -R); g.rotate(Math.PI / 2); g.fillStyle = C.hot; g.beginPath(); g.moveTo(-26, 20); g.lineTo(0, -44); g.lineTo(26, 20); g.fill(); g.restore(); word(g, k.kms, 300, 238, 170, { color: C.hot }); word(g, 'KM/S', 520, 262, 80, {}); },
    ],
    caption: { font: F, weight: 400, size: 60, upper: true, y: 946, color: '#fff', hi: C.hot, pop: true, popFrom: 0.9, ls: 1 },
    sound: { music: 'epic', bpm: 96, ui: 'thud', cut: 'boom', hit: 'boom' },
  });
})();
