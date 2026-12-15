// Example story for the 'paper-relief-map' style: the rocket example from
// satyaxbt/reel-skills styles/paper-and-print/paper-relief-map/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Paper relief map. The world seen from straight above, built as a stack of cut sheets. Height is told by shadows: the higher the rocket, the farther its shadow.
(() => {
  const { seg, lerp, clamp, text, E, fbm, disc } = RS, F = 'Georgia, serif', C = { sea: '#a9cdd3', deep: '#93bcc6', band: ['#dfe3c3', '#c7d3a4', '#a9bf86', '#8aa870', '#c9b184', '#e3d2ae', '#f4ead3'], red: '#cf4632', ink: '#2c3a3f', cream: '#fbf5e6' }, layers = [];
  const height = (x, y) => { const d = Math.hypot((x - 220) / 330, (y - 640) / 440), e = Math.hypot((x - 760) / 170, (y - 330) / 150); return 0.95 - d + (fbm(x * 0.006, y * 0.006, 7, 4) - 0.5) * 1.05 + Math.max(0, 0.75 - e) * 0.9; };
  /** one sheet per elevation band: an antialiased mask of everything above that height */
  const build = () => {
    const w = 300, h = 440, f = new Float32Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) f[y * w + x] = height(x * 3.2 - 120, y * 3.2 - 60);
    C.band.forEach((c, i) => { const m = RS.mk(w, h), g = m.getContext('2d'), d = g.createImageData(w, h), [r, gg, b] = RS.rgb(c), t = 0.12 + i * 0.125; for (let j = 0; j < f.length; j++) { d.data[j * 4] = r; d.data[j * 4 + 1] = gg; d.data[j * 4 + 2] = b; d.data[j * 4 + 3] = clamp((f[j] - t) * 46) * 255; } g.putImageData(d, 0, 0); const o = RS.mk(960, 1408), q = o.getContext('2d'); q.imageSmoothingQuality = 'high'; q.drawImage(m, 0, 0, 960, 1408); layers.push(o); });
  };
  const drop = (g, a, blur, x, y) => { g.shadowColor = `rgba(38,50,48,${a})`; g.shadowBlur = blur; g.shadowOffsetX = x; g.shadowOffsetY = y; };
  const sea = (g, k, dx, dy) => { g.fillStyle = C.sea; g.fillRect(0, 0, 720, 1280); g.strokeStyle = C.deep; g.lineWidth = 3; for (let y = -40; y < 1320; y += 34) { g.beginPath(); for (let x = -20; x <= 740; x += 20) g.lineTo(x, y + (dy % 34) + Math.sin((x - dx) * 0.03 + y + k.t * 0.8) * 5); g.stroke(); } };
  const land = (g, dx, dy, rise = 9) => layers.forEach((l, i) => { const q = clamp(rise - i); if (q <= 0) return; g.save(); g.globalAlpha = clamp(q * 3); drop(g, 0.45, 16, 8, 12); g.drawImage(l, -120 + dx - i * 1.2, -60 + dy - i * 2 + (1 - E.back(q)) * 30); g.restore(); });
  const skin = RS.painter({ lower: C.cream, upper: C.cream, nose: C.red, finL: C.red, finR: C.red, finC: '#a83423', band: C.red, inter: C.ink, bell: '#59666a', bell2: '#59666a', window: '#7fb3bd', shell: '#33454b', loxTank: '#4d6b74', fuelTank: '#6b5440', lox: '#8fd0dc', fuel: '#e7a64a', flame: '#eeb04e', core: C.cream, shade: 'rgba(44,58,63,.12)' });
  /** the rocket as a paper model floating h pixels above the map; its shadow lies on the map */
  const model = (g, o, h) => { g.save(); g.translate(h * 0.55, h * 0.8); g.globalAlpha = lerp(0.42, 0.2, clamp(h / 220)); g.filter = `blur(${3 + h * 0.035}px)`; RS.rocket(g, { ...o, f1: 0, f2: 0, cut: 0 }, (c, p, path) => { c.fillStyle = '#22302f'; c.fill(path); }); g.restore(); RS.rocket(g, o, skin); };
  const pin = (g, s, x, y, q) => { if (q <= 0) return; const e = E.back(clamp(q)); g.save(); g.translate(x, y); g.scale(e, e); g.font = `700 32px ${F}`; const w = g.measureText(s).width + 44; drop(g, 0.5, 12, 6, 10); g.fillStyle = C.cream; g.fill(RS.poly([[0, 0], [-14, -26], [-w / 2, -26], [-w / 2, -84], [w / 2, -84], [w / 2, -26], [14, -26]])); g.shadowColor = 'transparent'; text(g, s, 0, -44, { font: F, size: 32, align: 'center', color: C.ink }); g.restore(); };
  const dots = (g, pts, q) => { g.save(); drop(g, 0.5, 3, 3, 4); pts.forEach((p, i) => { if (i / pts.length < q) disc(g, p[0], p[1], 8, C.red); }); g.restore(); };
  const padDisc = (g, x, y) => { g.save(); drop(g, 0.5, 8, 6, 8); disc(g, x, y, 62, C.ink); disc(g, x, y, 50, C.cream); g.restore(); g.strokeStyle = C.red; g.lineWidth = 6; g.beginPath(); g.arc(x, y, 36, 0, 7); g.stroke(); };
  const ROUTE = [[330, 780], [350, 430], [980, 330]];
  RS.define({
    open: 1.15,
    creep: 0.024,
    init: build,
    scenes: [
      (g, k) => { sea(g, k, 0, 0); land(g, 0, 0, seg(k.u, 0, 1.5) * 8.5); const q = E.back(seg(k.u, 0.9, 1.4)); if (q > 0) { padDisc(g, 330, 780); model(g, { x: 330, y: RS.stand(788, 44) + (1 - q) * 60, s: 44 * Math.max(0.05, q) }, 8); } pin(g, 'launch pad', 530, 800, seg(k.u, 1.6, 2)); },
      (g, k) => { g.fillStyle = C.sea; g.fillRect(0, 0, 720, 1280); const on = k.fill * 9, X = 462; C.band.forEach((c, i) => { g.save(); drop(g, 0.3, 14, 0, 8); g.fillStyle = c; g.fill(RS.wobble([[-20, 820 + i * 66], [740, 800 + i * 66], [740, 1300], [-20, 1300]], 8, i + 2, true, 6)); g.restore(); }); model(g, { x: 190, y: RS.stand(826, 56), s: 56, cut: 1, fill: k.fill }, 20); for (let i = 0; i < 10; i++) { const q = i === 9 ? 1 : clamp(on - i); if (q <= 0) continue; const y = 780 - i * 40 - (i === 9 ? 0 : (1 - E.back(q)) * 90); g.save(); drop(g, 0.45, 10, 7, 9); g.fillStyle = i === 9 ? C.cream : i % 3 === 2 ? '#e7a64a' : '#7fc3d1'; g.fill(RS.wobble([[X - 95, y], [X + 130, y - 8], [X + 150, y + 34], [X - 80, y + 42]], 5, i + 3, true, 4)); g.restore(); } text(g, k.pct + '%', 490, 318, { font: F, size: 128, align: 'center', color: C.ink }); },
      (g, k) => { const r = k.rise; sea(g, k, 0, r * 90); land(g, 0, r * 60); padDisc(g, 330, 780 + r * 60); for (const s of RS.smoke(k.u - 0.35, { n: 22, spread: 300, size: 80, rise: 0 })) { g.save(); drop(g, 0.35, 10, 6, 9); g.fillStyle = s.i % 3 ? C.cream : '#e9e0c8'; const a = s.k * 6.28; g.fill(RS.wobble(RS.circlePts(330 + Math.cos(a) * Math.abs(s.x) * 0.9, 790 + r * 60 + Math.sin(a) * Math.abs(s.x) * 0.4, s.r, 12), s.r * 0.12, s.i, true, 2)); g.restore(); } model(g, { x: 330 + k.shake[0] * 0.3, y: RS.stand(788, 44) - r * 40, s: 44 * (1 + r * 0.12), f1: k.ign, fl: k.fl }, 8 + r * 190); pin(g, 'gas down', 130, 660, seg(k.u, 1.0, 1.3)); pin(g, 'rocket up', 570, 420 - r * 40, seg(k.u, 1.4, 1.7)); },
      (g, k) => { const d = k.tilt * 420, e = 60 + k.tilt * 40; sea(g, k, -d, 60); land(g, -d, e); const pts = []; for (let i = 0; i < 30; i++) { const b = RS.bez(ROUTE, i / 30); pts.push([b.x - d, b.y + e]); } dots(g, pts, 0.1 + k.tilt * 0.56); const b = RS.bez(ROUTE, 0.1 + k.tilt * 0.66); model(g, { x: b.x - d, y: b.y + e - 40, s: 34, rot: lerp(0.1, 1.25, k.tilt), f1: 1, fl: k.fl }, 170); pin(g, 'sideways', 430, 760, seg(k.u, 1.8, 2.2)); },
      (g, k) => { const d = 420 + k.u * 90; sea(g, k, -d, 60); land(g, -d, 100); const u = Math.max(0, k.u - 1.2), o = { s: 46, rot: 1.2 }, q = seg(k.u, 2, 4, 'in2'); if (u > 0) { const f = clamp(u / 2.4), h = 170 * (1 - f * f); if (f >= 0.97) { for (let i = 0; i < 3; i++) { g.strokeStyle = C.cream; g.lineWidth = 6; g.globalAlpha = 1 - i * 0.3; g.beginPath(); g.ellipse(210, 700, 60 + i * 44 + u * 10, 26 + i * 20 + u * 5, 0, 0, 7); g.stroke(); } g.globalAlpha = 1; } else model(g, { ...o, x: 330 - u * 52, y: 520 + u * u * 34, s: 46 * (1 - f * 0.35), rot: 1.2 + u * 0.9, upper: false }, h); model(g, { ...o, x: 350 + Math.min(1, u * 2) * 16 + q * 110, y: 512 - q * 40, lower: false, f2: k.eng2, fl: k.fl }, 170 + q * 50); } else model(g, { ...o, x: 330, y: 520, f1: k.ign, fl: k.fl }, 170); pin(g, 'stage 1 falls', 230, 890, seg(k.u, 1.5, 1.8)); },
      (g, k) => {
        g.fillStyle = '#2c4650'; g.fillRect(0, 0, 720, 1280); const cx = 360, cy = 560, R = 196, q = seg(k.u, 0, 0.8); [[R + 54, '#37565f'], [R + 26, '#4a7680'], [R, C.deep], [R - 12, C.sea]].forEach(([r, c], i) => { g.save(); drop(g, 0.5, 16, 8, 12); disc(g, cx, cy, r * Math.max(0, E.back(clamp(q * 2.4 - i * 0.3))), c); g.restore(); });
        g.save(); disc(g, cx, cy, R - 12); g.clip(); const p = RS.landPath(cx, cy, R - 12, -70 + k.u * 6); g.save(); drop(g, 0.5, 8, 5, 7); g.fillStyle = '#f4ead3'; g.fill(p); g.restore(); g.save(); g.clip(p); for (const [w, c] of [[44, '#a9bf86'], [24, '#c7d3a4'], [9, '#dfe3c3']]) { g.strokeStyle = c; g.lineWidth = w; drop(g, 0.35, 5, 2, 3); g.stroke(p); } g.restore(); g.restore();
        const a = -2.4 + k.u * 0.6, pts = Array.from({ length: 34 }, (_, i) => [cx + Math.cos(a - 0.25 - i * 0.17) * 270, cy + Math.sin(a - 0.25 - i * 0.17) * 270]); dots(g, pts, 0.3 + k.u * 0.3); model(g, { x: cx + Math.cos(a) * 270, y: cy + Math.sin(a) * 270, s: 27, rot: a + Math.PI, lower: false }, 26); text(g, k.kms + ' km/s', 360, 232, { font: F, size: 74, align: 'center', color: C.cream });
      },
    ],
    after: (g) => RS.grain(g, 0.12, 0, { blend: 'multiply', scale: 1.5 }),
    transition: 'fade', transDur: 0.4,
    caption: { font: F, size: 47, weight: 700, y: 980, color: C.ink, hi: C.red, box: { fill: C.cream, r: 4, px: 26, py: 14, shadow: 'rgba(38,50,48,.5)', dy: 12, dx: 8, blur: 14 }, maxw: 560 },
    sound: { music: 'lofi', bpm: 86, ui: 'pop', cut: 'swish', hit: 'pop', boom: 0.7 },
  });
})();
