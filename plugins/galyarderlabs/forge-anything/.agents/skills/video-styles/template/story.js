// The scenes. One function per beat of brief.js, drawing on a 720 x 1280 canvas. k.u = seconds into the beat, k.p = 0..1 through it, k.t = seconds into the video.
// This example uses four flat colours and one idea: the water line never moves, the things in it do.
(() => {
  const { seg, text, rr, disc, arrow } = RS, C = { sky: '#f4ead5', sea: '#1f6f8b', deep: '#15516a', steel: '#e4572e', ink: '#17313b' }, F = 'Georgia, serif', LINE = 620;
  const wave = (g, t) => { g.fillStyle = C.sea; g.beginPath(); g.moveTo(0, 1280); for (let x = 0; x <= 720; x += 12) g.lineTo(x, LINE + Math.sin(x * 0.02 + t * 1.6) * 7); g.lineTo(720, 1280); g.fill(); g.fillStyle = C.deep; g.fillRect(0, 1060, 720, 220); };
  const ship = (g, x, y, rot = 0) => { g.save(); g.translate(x, y); g.rotate(rot); g.fillStyle = C.ink; g.fillRect(-34, -118, 44, 60); g.fillRect(30, -96, 18, 38); g.fillStyle = C.steel; g.beginPath(); g.moveTo(-150, -58); g.lineTo(150, -58); g.lineTo(104, 62); g.lineTo(-104, 62); g.closePath(); g.fill(); g.restore(); };
  const bob = (t) => Math.sin(t * 1.6) * 6;

  RS.define({
    before: (g) => { g.fillStyle = C.sky; g.fillRect(0, 0, 720, 1280); },
    scenes: [
      (g, k) => { // the ship stays, the ball goes under
        const fall = seg(k.u, 1.4, 3.4, 'in2'); wave(g, k.t); ship(g, 240, LINE + bob(k.t), Math.sin(k.t * 1.2) * 0.02); disc(g, 560, 470 + fall * 350, 46, C.steel);
        for (let i = 0; i < 6; i++) { const q = seg(k.u, 2.4 + i * 0.15, 3.6 + i * 0.15); if (q > 0 && q < 1) disc(g, 548 + (i % 3) * 14, 800 - q * 160, 5 + (i % 3) * 3, 'rgba(244,234,213,.7)'); }
        text(g, '?', 560, 360, { font: F, size: 130, weight: 700, color: C.ink, align: 'center', alpha: seg(k.u, 0.4, 0.8) });
      },
      (g, k) => { // the shoved water becomes the push
        const down = seg(k.u, 0.3, 1.4, 'io'), push = seg(k.u, 1.6, 2.4, 'back'); wave(g, k.t); disc(g, 360, 480 + down * 210, 84, C.steel);
        if (push > 0) arrow(g, 360, 930, 360, 930 - 120 * push, C.sky, 20, 46); text(g, 'push', 480, 890, { font: F, size: 44, weight: 700, color: C.sky, align: 'center', alpha: seg(k.u, 2.2, 2.6) });
      },
      (g, k) => { // same steel, wider shape, three times the push
        const open = seg(k.u, 0.4, 1.8, 'io'), w = RS.lerp(92, 290, open), h = RS.lerp(92, 120, open); wave(g, k.t); rr(g, 360 - w, LINE - 60 + bob(k.t), w * 2, h, RS.lerp(90, 26, open), C.steel);
        for (const [i, x] of [-190, 0, 190].entries()) { const q = seg(k.u, 1.8 + i * 0.25, 2.5 + i * 0.25, 'back'); if (q > 0) arrow(g, 360 + x, 900, 360 + x, 900 - 150 * q, C.sky, 20, 46); }
      },
    ],
    caption: { font: F, size: 50, weight: 700, color: C.sky, hi: '#ffd08a', y: 1010, maxw: 580 },
    transition: 'cut', sound: { music: 'lofi', bpm: 86, ui: 'pop' },
  });
})();
