// Example story for the 'bauhaus-beat' style: the rocket example from
// satyaxbt/reel-skills styles/flat-and-sticker/bauhaus-beat/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Bauhaus beat. Circle, triangle, square, three primaries, a 60 px grid and 120 beats per minute. Pieces are only ever on a grid line and only ever move on a beat.
(() => {
  const { disc, text } = RS, G = 60, F = '"Century Gothic", Futura, "Trebuchet MS", sans-serif', C = { r: '#d8291f', y: '#f3b61f', b: '#1f4fa3', k: '#16130f', c: '#f1e6cf', w: '#fffaf0' };
  const sq = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x * G, y * G, w * G, h * G); }, tri = (g, a, c) => { g.fillStyle = c; g.fill(RS.poly(a.map(([x, y]) => [x * G, y * G]))); }, rd = (g, x, y, r, c) => disc(g, x * G, y * G, r * G, c), rule = (g, p, w = 8) => { g.fillStyle = C.k; const [x, y, l, v] = p; v ? g.fillRect(x * G - w / 2, y * G, w, l * G) : g.fillRect(x * G, y * G - w / 2, l * G, w); };
  /** the hero from the three shapes. (x, y) = grid point under its middle (base of the hull), step = how many pieces have landed */
  const ship = (g, x, y, o = {}) => {
    const { turn = 0, n = 9, z = 1 } = o; g.save(); g.translate(x * G, y * G); g.scale(z, z); if (turn) { g.translate(0, -4 * G); g.rotate((turn * Math.PI) / 12); g.translate(0, 4 * G); }
    if (o.lower !== false) { if (o.fire) { const q = o.fire % 2; tri(g, [[-1, 0.5], [1, 0.5], [0, 3 + q]], C.r); tri(g, [[-0.5, 0.5], [0.5, 0.5], [0, 2 + q * 0.5]], C.y); } if (n > 0) { tri(g, [[0, -0.5], [0.75, 0.5], [-0.75, 0.5]], C.k); sq(g, -1, -4, 2, 4, C.w); sq(g, -1, -3, 2, 0.5, C.r); } if (n > 1) { tri(g, [[-1, -2], [-1, 0], [-2, 0]], C.r); tri(g, [[1, -2], [1, 0], [2, 0]], C.r); } if (o.cells != null) for (let i = 0; i < 2; i++) { const top = i ? -2.25 : -3.9, h = i ? 2 : 1.4; sq(g, -0.75, top, 1.5, h, C.k); sq(g, -0.75, top + h * (1 - o.cells), 1.5, h * o.cells, i ? C.y : C.b); } }
    if (o.upper !== false) { if (o.fire2) tri(g, [[-0.5, -4], [0.5, -4], [0, -2.5 + (o.fire2 % 2) * 0.5]], C.y); if (n > 2) { sq(g, -1, -4.5, 2, 0.5, C.k); sq(g, -1, -6.5, 2, 2, C.w); } if (n > 3) tri(g, [[-1, -6.5], [1, -6.5], [0, -8.5]], C.r); if (n > 4) { rd(g, 0, -5.5, 0.5, C.b); } } g.restore();
  };
  const on = (k) => Math.min(7, Math.floor(k.u * 2 + 1e-6)), field = (g, c = C.c) => { g.fillStyle = c; g.fillRect(0, 0, 720, 1280); };
  const num = (g, s, x, y, size, c = C.k) => text(g, s, x * G, y * G, { font: F, weight: 700, size, color: c });
  RS.define({
    open: 2.2,
    creep: 0.024,
    scenes: [
      (g, k) => { const n = on(k); field(g); rd(g, 7, 7, 4, C.y); if (n > 0) { sq(g, 0, 13, 12, 1, C.b); rule(g, [0, 13, 12]); } ship(g, 5, 12.5, { n: Math.max(0, n - 1) }); if (n > 5) rule(g, [10, 3, 10, 1]); if (n > 6) tri(g, [[9, 3], [11, 3], [10, 2]], C.k); },
      (g, k) => { const n = on(k); field(g, C.y); sq(g, 0, 3, 6, 11, C.c); ship(g, 3, 13, { cells: Math.min(1, n / 5) }); const f = Math.min(9, n * 2); for (let i = 0; i < 10; i++) { const x = 7 + (i % 2) * 2, y = 11.5 - Math.floor(i / 2) * 1.5; sq(g, x, y, 1.5, 1.25, i < f ? (i % 3 === 2 ? C.r : C.b) : i === 9 ? C.w : C.k); } num(g, Math.min(90, f * 10) + '%', 6.6, 4.4, 128); rule(g, [6.6, 4.9, 4.8]); },
      (g, k) => { const n = on(k), up = [0, 0, 0, 1, 1, 2, 3, 4][n]; field(g); rd(g, 6, 6, 4, C.b); sq(g, 0, 13, 12, 1, C.k); ship(g, 6, 12 - up * 0.5, { fire: n > 0 ? n : 0 }); for (let i = 0; i < Math.max(0, n) * 2; i++) { const d = 1 + Math.floor(i / 2), s = i % 2 ? 1 : -1; rd(g, 6 + s * d, 13.5, i % 4 < 2 ? 1 : 0.5, [C.w, C.y, C.r, C.k][(i + n) % 4]); } if (n > 2) { tri(g, [[1, 8], [2, 8], [1.5, 9]], C.r); rule(g, [1.5, 5, 3, 1]); } if (n > 3) { tri(g, [[10, 6], [11, 6], [10.5, 5]], C.r); rule(g, [10.5, 6, 3, 1]); } },
      (g, k) => { const n = on(k), P = [[2, 12.5, 1], [2, 11.5, 1], [2, 10, 2], [3, 9, 3], [4, 8, 4], [5, 7, 5], [6.5, 7, 6], [7.5, 7, 6]][n]; field(g, C.b); rd(g, 12, 14, 8, C.y); rd(g, 12, 14, 5, C.r); g.strokeStyle = C.w; g.lineWidth = 8; g.beginPath(); g.arc(8 * G, 12 * G, 6 * G, Math.PI, Math.PI + (Math.max(0, n) * Math.PI) / 14); g.stroke(); ship(g, P[0], P[1], { turn: P[2], z: 0.7, fire: n + 1 }); if (n > 4) { sq(g, 5, 9, n - 3, 0.5, C.k); tri(g, [[2 + n, 8.5], [3 + n, 9.25], [2 + n, 10]], C.k); } },
      (g, k) => { const n = on(k), d = Math.max(0, n - 2), u = Math.max(0, n - 3); field(g, C.r); tri(g, [[0, 14], [12, 3], [12, 14]], C.k); sq(g, 0, 14, 12, 8, C.k); if (n < 3) ship(g, 5, 12, { turn: 2, fire: n < 2 ? n + 1 : 0 }); else { ship(g, 5 - d * 0.5, 12 + d * 0.5, { turn: 2 - d, upper: false }); ship(g, 5.5 + u * 0.5, 11.5 - u * 0.5, { turn: 2, lower: false, fire2: n > 3 ? n : 0 }); rd(g, 2, 5, 1, C.y); sq(g, 1, 4.75, 2, 0.5, C.r); } },
      (g, k) => { const n = on(k), a = ((-9 + n) * Math.PI) / 12; field(g); rd(g, 6, 9.5, 3, C.b); g.save(); disc(g, 6 * G, 9.5 * G, 3 * G); g.clip(); tri(g, [[3, 8], [6, 7], [5, 10]], C.y); sq(g, 6, 10, 2, 1.5, C.y); rd(g, 8, 8, 0.75, C.y); g.restore(); g.strokeStyle = C.k; g.lineWidth = 8; g.beginPath(); g.arc(6 * G, 9.5 * G, 4.25 * G, 0, 7); g.stroke(); g.save(); g.translate(6 * G + Math.cos(a) * 4.25 * G, 9.5 * G + Math.sin(a) * 4.25 * G); g.rotate(a + Math.PI); g.scale(0.5, 0.5); g.translate(0, 6 * G); ship(g, 0, 0, { lower: false }); g.restore(); num(g, (Math.min(1, n / 4) * 7.8).toFixed(1), 1, 4.4, 140, C.r); num(g, 'km/s', 5, 4.4, 62); },
    ],
    // the counter: eight squares, one per beat of the bar, filled by the music clock
    after: (g, k) => { const n = on(k); for (let i = 0; i < 8; i++) { g.fillStyle = C.c; g.fillRect(120 + i * 60 - 2, 1138, 52, 52); g.fillStyle = C.k; g.fillRect(120 + i * 60, 1140, 48, 48); g.fillStyle = i <= n ? [C.r, C.y, C.b][i % 3] : C.c; g.fillRect(126 + i * 60, 1146, 36, 36); } RS.grain(g, 0.12, 0, { blend: 'multiply' }); },
    transition: 'cut',
    caption: { font: F, size: 42, weight: 700, y: 1010, lower: true, color: C.k, hi: C.r, box: { fill: C.c, r: 0, px: 22, py: 12, stroke: C.k, sw: 6 }, maxw: 580 },
    sound: { music: 'pulse', bpm: 120, bed: 0.4, ui: 'tick', cut: 'thud', hit: 'thud', open: 'thud', extra: Array.from({ length: 48 }, (_, i) => ({ t: i * 0.5, k: i % 4 ? 'tick' : 'thud', vol: i % 4 ? 0.2 : 0.4 })) },
  });
})();
