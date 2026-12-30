// Example story for the 'tool-reel-host' style: the rocket example from
// satyaxbt/reel-skills styles/flat-and-sticker/tool-reel-host/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Tool reel with a host. The shape of a creator's tool roundup: six numbered tools, each on a hard-shadow card, a progress bar on top, karaoke captions at the bottom and a dummy robot host in the corner who reacts to every card.
(() => {
  const { seg, lerp, clamp, hash, E, disc, rr, text } = RS, F = '"Arial Black", Arial, sans-serif', INK = '#1d2433', PAPER = '#fff9ec', C = { teal: '#2ec4b6', yellow: '#ffd166', coral: '#ff6b5e', blue: '#4d8bff', purple: '#8a6bf0', green: '#5dd68a' };
  const TOOL = [
    { name: 'THE ASK', does: 'starts with: one question', col: C.yellow, tag: 'START HERE', say: 'ready?' },
    { name: 'THE FUEL', does: 'costs: 90% of the weight', col: C.teal, tag: '90% OF WEIGHT', say: 'so much fuel!' },
    { name: 'THE PUSH', does: 'does: throws gas downwards', col: C.coral, tag: 'ACTION = REACTION', say: 'whoa, up!' },
    { name: 'THE LEAN', does: 'does: swaps up for sideways', col: C.blue, tag: 'SIDEWAYS WINS', say: 'sideways?!' },
    { name: 'THE DROP', does: 'does: sheds the dead weight', col: C.purple, tag: 'LIGHTER = FASTER', say: 'bye, tank!' },
    { name: 'THE FALL', does: 'result: 7.8 km/s, never lands', col: C.green, tag: '7.8 KM/S', say: 'comment ORBIT!' },
  ];
  // host pose per beat: arms are [raise, bend] in degrees (0 hangs down, 90 is out sideways, 180 is straight up), lean and head in degrees
  const POSE = [
    { L: [10, 8], R: [126, 14], lean: 0, head: -4 },
    { L: [158, 18], R: [158, 18], lean: 0, head: 0 },
    { L: [96, -8], R: [96, -8], lean: -3, head: 5 },
    { L: [10, 10], R: [88, 0], lean: 7, head: 9 },
    { L: [44, 52], R: [44, 52], lean: 0, head: 6 },
    { L: [10, 8], R: [150, 28], lean: -2, head: -5 },
  ];
  const skin = RS.painter({ lower: '#ffffff', upper: '#ffffff', nose: C.coral, finL: C.coral, finR: C.coral, finC: '#d9483c', band: C.blue, inter: INK, bell: '#59607a', bell2: '#59607a', window: '#9be8ff', lox: '#8fd6ff', fuel: C.yellow, flame: '#ff9f2e', core: '#fff1a8', inside: '#2a3550', shade: 'rgba(29,36,51,.10)', light: 'rgba(255,255,255,.7)', line: INK, lw: 4 });
  const ink = (g, w = 5) => { g.lineWidth = w; g.strokeStyle = INK; g.lineJoin = 'round'; g.stroke(); };
  const sky = (g, w, h, a, b) => { g.fillStyle = RS.vgrad(g, [[0, a], [1, b]], 0, h); g.fillRect(0, 0, w, h); };
  const cloud = (g, x, y, s, c = '#ffffff') => { for (const [dx, dy, r] of [[0, 0, 26], [30, -10, 32], [64, 0, 24], [30, 8, 24]]) disc(g, x + dx * s, y + dy * s, r * s, c); };
  const chip = (g, s, x, y, fill, size = 28, rot = 0, maxX = 1e9) => { g.save(); g.font = `900 ${size}px ${F}`; const w = g.measureText(s).width + 28; x = Math.min(x, maxX - w / 2); g.translate(x, y); g.rotate(rot); rr(g, -w / 2, -size * 0.8, w, size * 1.6, 12, fill); ink(g, 4); text(g, s, 0, size * 0.36, { font: F, size, align: 'center', color: INK }); g.restore(); };
  const shipAt = (g, o) => RS.rocket(g, o, skin);

  // what happens inside the tool's screen, 600 x 372
  const SCREEN = [
    (g, k, w, h) => { sky(g, w, h, '#bfe4ff', '#f2fbff'); cloud(g, ((80 + k.t * 14) % 760) - 90, 70, 1.2); cloud(g, ((380 + k.t * 9) % 760) - 90, 140, 0.9); const gy = 312; g.fillStyle = '#7fd49a'; g.fillRect(0, gy, w, h - gy); g.fillStyle = INK; rr(g, w / 2 - 74, gy - 8, 148, 18, 6); g.fill(); shipAt(g, { x: w / 2, y: RS.stand(gy - 8, 27), s: 27 });
      const a = seg(k.u, 0.9, 1.3, 'back'); if (a > 0) { g.save(); g.translate(w / 2 + 128, 112); g.scale(a, a); g.rotate(0.14 + Math.sin(k.t * 3) * 0.05); rr(g, -46, -56, 92, 104, 26, C.yellow); ink(g, 5); text(g, '?', 0, 36, { font: F, size: 92, align: 'center', color: INK }); g.restore(); } },
    (g, k, w, h) => { sky(g, w, h, '#c9f3ee', '#effcfa'); g.fillStyle = '#9fded6'; g.fillRect(0, h - 26, w, 26); shipAt(g, { x: 190, y: RS.stand(h - 26, 30), s: 30, cut: seg(k.u, 0.25, 0.75, 'io'), fill: k.fill });
      text(g, k.pct + '%', 440, 176, { font: F, size: 118, align: 'center', color: INK }); for (const [s, c, y] of [['oxygen', '#8fd6ff', 246], ['fuel', C.yellow, 296]]) { disc(g, 372, y - 9, 14, c); g.lineWidth = 4; g.strokeStyle = INK; g.stroke(); text(g, s, 400, y, { font: F, size: 30, color: INK }); } },
    (g, k, w, h) => { sky(g, w, h, '#ffe1d6', '#fff6f1'); const gy = 316, r = k.rise; g.save(); g.translate(k.shake[0] * 0.4, 0); g.fillStyle = '#e9c6a8'; g.fillRect(0, gy, w, h - gy); g.fillStyle = INK; rr(g, w / 2 - 74, gy - 6, 148, 16, 6); g.fill();
      for (const s of RS.smoke(k.u - 0.35, { n: 14, spread: 250, size: 62, rise: 0 })) { g.globalAlpha = s.a * 0.9; disc(g, w / 2 + s.x, gy + 8 + s.y * 0.35, s.r * 0.7, '#ffffff'); } g.globalAlpha = 1; shipAt(g, { x: w / 2, y: RS.stand(gy - 6, 26) - r * 150, s: 26, f1: k.ign, fl: k.fl }); g.restore();
      const a = seg(k.u, 1.1, 1.6); g.globalAlpha = a; RS.arrow(g, 96, 120, 96, 240, C.coral, 10, 28); RS.arrow(g, 504, 250, 504, 130, C.teal, 10, 28); text(g, 'gas', 96, 280, { font: F, size: 28, align: 'center', color: INK }); text(g, 'rocket', 504, 290, { font: F, size: 28, align: 'center', color: INK }); g.globalAlpha = 1; },
    (g, k, w, h) => { sky(g, w, h, '#bcd7ff', '#eaf3ff'); g.globalAlpha = k.p; sky(g, w, h, '#1d2a66', '#4a5fb0'); g.globalAlpha = 1; for (const s of RS.stars(26, 4, h * 0.7)) { g.globalAlpha = k.p * 0.9; disc(g, s.x * (w / 720), s.y, s.r * 0.8, '#ffffff'); } g.globalAlpha = 1;
      const P = [[90, 330], [90, 112], [440, 132]], q = 0.08 + 0.86 * k.tilt, b = RS.bez(P, q), pts = []; for (let i = 0; i <= 30; i++) { const c = RS.bez(P, (i / 30) * Math.max(0.01, q - 0.12)); pts.push([c.x, c.y]); } RS.line(g, pts, '#ffffff', 7, [2, 18]); shipAt(g, { x: b.x, y: b.y, s: 17, rot: b.rot, f1: 1, fl: k.fl }); const a = seg(k.u, 1.4, 1.8, 'back'); if (a > 0) { g.save(); g.translate(w - 150, h - 56); g.scale(a, a); g.translate(-(w - 150), -(h - 56)); chip(g, 'SIDEWAYS  →', w - 150, h - 56, C.yellow, 30); g.restore(); } },
    (g, k, w, h) => { sky(g, w, h, '#1a2150', '#3a2f78'); for (const s of RS.stars(30, 9, h)) disc(g, s.x * (w / 720), s.y, s.r * 0.8, 'rgba(255,255,255,.8)'); const d = Math.max(0, k.u - 1.2), v = seg(k.u, 2, 4, 'in2'), R = 0.72;
      if (!d) shipAt(g, { x: 280, y: 226, s: 21, rot: R, f1: 0.3, fl: k.fl }); else { g.save(); g.globalAlpha = 1 - seg(k.u, 2.6, 3.8) * 0.6; shipAt(g, { x: 280 - d * 34, y: 226 + d * 40 + d * d * 30, s: 21, rot: R - d * 0.5, upper: false }); g.restore(); shipAt(g, { x: 280 + Math.min(d, 1) * 22 + v * 140, y: 226 - Math.min(d, 1) * 22 - v * 100, s: 21, rot: R, lower: false, f2: k.eng2, fl: k.fl }); const a = seg(k.u, 1.5, 1.9, 'back'); if (a > 0) { g.save(); g.translate(150, 300); g.scale(a, a); chip(g, 'EMPTY', 0, 0, C.coral, 28, -0.08); g.restore(); } } },
    (g, k, w, h) => { sky(g, w, h, '#0f1838', '#26356d'); for (const s of RS.stars(36, 5, h)) disc(g, s.x * (w / 720), s.y, s.r * 0.8, 'rgba(255,255,255,.75)'); const cx = 300, cy = 214, R = 150, a = -2.4 + k.u * 0.62;
      g.save(); g.setLineDash([4, 16]); g.lineCap = 'round'; g.lineWidth = 6; g.strokeStyle = '#ffffff'; g.beginPath(); g.arc(cx, cy, R, 0, 7); g.stroke(); g.restore(); disc(g, cx, cy, 98, '#3d7bff'); g.save(); g.beginPath(); g.arc(cx, cy, 98, 0, 7); g.clip(); g.translate(cx, cy); g.fillStyle = C.green; g.fill(RS.landPath(0, 0, 98, -50 + k.u * 9)); g.restore(); g.beginPath(); g.arc(cx, cy, 98, 0, 7); ink(g, 5);
      shipAt(g, { x: cx + Math.cos(a) * R, y: cy + Math.sin(a) * R, s: 14, rot: a + Math.PI, lower: false, f2: 0 }); chip(g, k.kms + ' km/s', 470, 62, C.yellow, 40); },
  ];

  const bg = (g, k, col) => {
    g.fillStyle = col; g.fillRect(0, 0, 720, 1280); g.fillStyle = 'rgba(29,36,51,.12)'; for (let y = 0; y < 900; y += 60) for (let x = -60; x < 780; x += 60) { const X = x + ((k.t * 12 + y) % 60), a = 4; g.fillRect(X - a, y + 28, a * 2, 2); g.fillRect(X - 1, y + 28 - a + 1, 2, a * 2 - 2); }
    g.fillStyle = 'rgba(29,36,51,.16)'; g.fillRect(0, 905, 720, 375); g.fillStyle = INK; g.fillRect(0, 903, 720, 4);
  };
  const scene = (g, k) => {
    const T = TOOL[k.i], q = seg(k.u, 0, 0.4, 'back'), s = lerp(0.9, 1, q), X = 36, Y = 150, W = 648, H = 510; bg(g, k, T.col);
    g.save(); g.translate(X + W / 2, Y + H / 2); g.scale(s, s); g.translate(-X - W / 2, -Y - H / 2); g.globalAlpha = clamp(q * 3);
    rr(g, X + 12, Y + 14, W, H, 26, INK); rr(g, X, Y, W, H, 26, PAPER); ink(g, 6);
    g.save(); g.beginPath(); g.roundRect(X, Y, W, 66, [26, 26, 0, 0]); g.fillStyle = INK; g.fill(); g.restore();
    disc(g, X + 46, Y + 33, 25, T.col); g.lineWidth = 3; g.strokeStyle = PAPER; g.stroke(); text(g, String(k.i + 1), X + 46, Y + 47, { font: F, size: 36, align: 'center', color: INK }); text(g, T.name, X + 90, Y + 46, { font: F, size: 38, color: PAPER });
    text(g, T.does, X + 28, Y + 112, { font: F, size: 29, weight: 400, color: INK });
    g.save(); g.translate(X + 24, Y + 134); g.beginPath(); g.roundRect(0, 0, 600, 354, 18); g.clip(); SCREEN[k.i](g, k, 600, 354); g.restore(); g.beginPath(); g.roundRect(X + 24, Y + 134, 600, 354, 18); ink(g, 5);
    g.restore();
    const a = seg(k.u, 0.7, 1.1, 'back'); if (a > 0) { g.save(); g.translate(540, 128); g.scale(a, a); g.translate(-540, -128); chip(g, T.tag, 540, 128, PAPER, 26, 0.06, 700); g.restore(); }
  };

  // the persistent layer: progress bar on top, the host and its speech bubble above the caption
  const arm = (g, side, raise, bend) => {
    const s = side === 'L' ? -1 : 1, sx = s * 62, sy = -122, a1 = (raise * Math.PI) / 180, a2 = ((raise + bend) * Math.PI) / 180, ex = sx + s * Math.sin(a1) * 62, ey = sy + Math.cos(a1) * 62, wx = ex + s * Math.sin(a2) * 58, wy = ey + Math.cos(a2) * 58;
    g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.lineTo(wx, wy); g.strokeStyle = INK; g.lineWidth = 26; g.stroke(); g.strokeStyle = C.teal; g.lineWidth = 14; g.stroke(); disc(g, wx, wy, 17, C.yellow); g.lineWidth = 5; g.strokeStyle = INK; g.stroke();
  };
  const host = (g, k) => {
    const cur = POSE[k.i], prev = POSE[Math.max(0, k.i - 1)], q = k.i ? seg(k.u, 0, 0.45, 'out3') : 1, m = (a, b) => lerp(a, b, q), t = k.t;
    const wave = k.i === 5 ? Math.sin(t * 9) * 14 : 0, arms = { L: [m(prev.L[0], cur.L[0]), m(prev.L[1], cur.L[1])], R: [m(prev.R[0], cur.R[0]) + wave, m(prev.R[1], cur.R[1])] };
    const hop = k.i ? 22 * Math.abs(Math.sin(Math.min(1, k.u / 0.5) * Math.PI)) : 0, jit = k.i === 2 && k.u < 2.2 ? Math.sin(t * 34) * 3 : 0, bob = Math.sin(t * 2) * 4, X0 = 150, Y0 = 900 - hop + bob;
    const w = k.words.find((c) => t >= c.start - 0.02 && t < c.end + 0.04), open = w ? 0.45 + 0.55 * Math.abs(Math.sin(t * 38)) : 0, blink = (t + 0.7) % 3.3 < 0.13;
    g.save(); g.fillStyle = 'rgba(29,36,51,.28)'; g.beginPath(); g.ellipse(X0, 922, 62 - hop * 0.5, 12, 0, 0, 7); g.fill();
    g.translate(X0 + jit, Y0); g.scale(0.62, 0.62 * (1 + 0.015 * Math.sin(t * 2.2))); g.rotate((m(prev.lean, cur.lean) * Math.PI) / 180);
    rr(g, -44, 6, 88, 22, 11, C.yellow); ink(g, 5); rr(g, -62, -160, 124, 156, 36, C.teal); ink(g, 6); rr(g, -34, -104, 68, 46, 12, PAPER); ink(g, 4); disc(g, -14, -81, 7, C.coral); disc(g, 14, -81, 7, C.yellow);
    arm(g, 'L', ...arms.L); arm(g, 'R', ...arms.R);
    g.save(); g.translate(0, -186); g.rotate((m(prev.head, cur.head) * Math.PI) / 180); g.translate(0, 186); rr(g, -14, -190, 28, 34, 8, '#59607a'); ink(g, 4); g.beginPath(); g.moveTo(0, -300); g.lineTo(0, -336); g.lineWidth = 7; g.strokeStyle = INK; g.stroke(); disc(g, Math.sin(t * 4) * 3, -342, 11, C.coral); ink(g, 4);
    rr(g, -74, -304, 148, 122, 40, PAPER); ink(g, 6); rr(g, -58, -286, 116, 86, 26, INK); const eh = blink ? 3 : 28; for (const ex of [-27, 27]) rr(g, ex - 9, -262 - eh / 2 + 14, 18, eh, 9, '#7dffb2');
    if (open > 0) rr(g, -17, -226, 34, 6 + 24 * open, 8 + 6 * open, '#7dffb2'); else { g.beginPath(); g.arc(0, -232, 15, 0.15 * Math.PI, 0.85 * Math.PI); g.lineWidth = 5; g.lineCap = 'round'; g.strokeStyle = '#7dffb2'; g.stroke(); }
    g.restore(); g.restore();
    const a = seg(k.u, 0.5, 0.8, 'back') * (k.i === 5 ? 1 : 1 - seg(k.u, 3.7, 3.95)); if (a > 0) { const s = TOOL[k.i].say; g.save(); g.font = `900 36px ${F}`; const bw = g.measureText(s).width + 56, bx = 246, by = 760; g.translate(bx, by + 40); g.scale(a, a); g.translate(-bx, -by - 40);
      g.beginPath(); g.moveTo(bx + 2, by + 28); g.lineTo(bx - 30, by + 66); g.lineTo(bx + 34, by + 62); g.closePath(); g.fillStyle = PAPER; g.fill(); ink(g, 5); rr(g, bx, by, bw, 80, 26, PAPER); ink(g, 5); g.beginPath(); g.moveTo(bx + 4, by + 31); g.lineTo(bx - 24, by + 61); g.lineTo(bx + 30, by + 58); g.closePath(); g.fillStyle = PAPER; g.fill(); text(g, s, bx + bw / 2, by + 55, { font: F, size: 36, align: 'center', color: INK }); g.restore(); }
  };
  const bar = (g, k) => { text(g, 'TOOL ' + (k.i + 1) + ' / 6', 40, 96, { font: F, size: 32, color: INK }); for (let i = 0; i < 6; i++) { const x = 326 + i * 60; rr(g, x, 76, 54, 18, 9, 'rgba(29,36,51,.2)'); const f = i < k.i ? 1 : i === k.i ? k.p : 0; if (f > 0) rr(g, x, 76, 54 * f, 18, 9, INK); } };

  RS.define({
    open: 0.9,
    creep: 0.02,
    scenes: Array(6).fill(scene),
    transition: 'slide',
    transDur: 0.3,
    finish: (g, k) => { bar(g, k); host(g, k); },
    caption: { font: F, size: 44, weight: 900, y: 1040, color: '#ffffff', hi: C.yellow, dim: 'rgba(255,255,255,.38)', maxw: 620, box: { fill: INK, r: 18, px: 24, py: 12 } },
    sound: { music: 'chip', bpm: 112, ui: 'pop', cut: 'whoosh', hit: 'coin', open: 'pop', end: 'chime' },
  });
})();
