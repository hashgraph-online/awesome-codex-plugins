// Example story for the 'data-3d' style: the rocket example from
// satyaxbt/reel-skills styles/data-and-charts/data-3d/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
// Data in 3D. A chart you could walk around: the rocket rides on the bars it makes, and the bars carry the numbers.
(() => {
  const { seg, lerp, clamp, text, story, E } = RS, F = 'Bahnschrift, Arial, sans-serif', C = { floor: '#e9e4f5', ink: '#2b2250', a: '#ff7a59', b: '#5b6cff', c: '#22c3a6', pale: '#c9c0e6' }, N = 10; let w, T, bars = [], bars2 = [], slabs = [], plane, weight = [], ring = [], mats = {};
  const tel = (i) => story.telemetry(i / (N - 1)), X = (i) => -3.9 + i * 0.86, std = (c, o = {}) => (mats[c + JSON.stringify(o)] ||= new T.MeshStandardMaterial({ color: c, roughness: 0.75, ...o }));
  const mat = (p) => ({ hull: () => std('#fffdf8'), panel: () => std('#fffdf8'), upper: () => std('#fffdf8'), nose: () => std(C.a), fin: () => std(C.a), band: () => std(C.a), inter: () => std(C.ink), bell: () => std('#6d6690', { side: T.DoubleSide }), rim: () => std(C.ink), window: () => std('#7cc8ff'), inner: () => std('#473c78', { side: T.DoubleSide }), bulkhead: () => std('#473c78'), tank: () => std('#fff', { transparent: true, opacity: 0.12, depthWrite: false }), lox: () => std('#5fc6ff'), fuel: () => std('#ffa23f'), flame: () => new T.MeshBasicMaterial({ color: '#ff9f43' }), core: () => new T.MeshBasicMaterial({ color: '#fff0b8' }), earth: () => new T.MeshStandardMaterial({ roughness: 0.8, map: R3.earthTex({ sea: '#8fa2ff', land: '#f4efff', ice: '#ffffff' }) }), orbit: () => std(C.ink) })[p]();
  const tag = (g, s, p, o = {}) => p[2] && text(g, s, p[0], p[1] - 14, { font: F, size: 26, weight: 700, align: 'center', color: C.ink, ...o }), setBar = (m, h) => { m.scale.y = Math.max(0.001, h); m.visible = h > 0.004; };
  const front = (g, k) => {
    if (k.i === 0) { const p = w.project(2.6, 8.6, 0); tag(g, '200 km', p, { size: 34, color: C.b, alpha: seg(k.u, 0.5, 1) }); }
    if (k.i === 1) { const p = w.project(2.9, lerp(0.2, 9.4, k.pct / 90), 1); text(g, k.pct + '%', p[0], p[1] - 22, { font: F, size: 92, align: 'center', color: C.ink }); if (k.u > 2.6) { const q = w.project(2.9, 9.9, 1); tag(g, '', q); } }
    if (k.i === 2) { const h = story.telemetry(0.16 * k.rise).altitude; text(g, h.toFixed(0) + ' km', 560, 420, { font: F, size: 72, align: 'center', color: C.a, alpha: seg(k.u, 0.9, 1.2) }); }
    if (k.i === 3) { text(g, 'height', 70, 250, { font: F, size: 34, color: C.a }); text(g, 'sideways speed', 70, 296, { font: F, size: 34, color: C.b }); bars.forEach((b, i) => { if (b.visible && i && i % 2 === 0) tag(g, Math.round(tel(i).altitude) + '', w.project(b.position.x, b.scale.y, b.position.z + 0.4), { size: 22, color: C.a }); }); }
    if (k.i === 4) { text(g, 'weight left', 70, 250, { font: F, size: 34, color: C.ink }); weight.forEach((b, i) => { if (b.visible && i % 2 === 0) tag(g, Math.round(tel(i).weight) + '%', w.project(b.position.x, b.scale.y, 0.4), { size: 22 }); }); }
    if (k.i === 5) { text(g, k.kms, 340, 268, { font: F, size: 120, align: 'right', color: C.ink }); text(g, 'km/s', 356, 268, { font: F, size: 48, color: C.b }); }
  };
  RS.define({
    three: true, scenes: Array(6).fill(() => {}),
    init() {
      T = THREE; const unit = new T.BoxGeometry(0.72, 1, 0.72); unit.translate(0, 0.5, 0);
      w = R3.make({
        mat, shadows: true, smoke: false, trail: false, rocket: { seg: 32 }, padTop: 0.7, front, back: (g) => { g.fillStyle = RS.vgrad(g, [[0, '#f7f4ff'], [1, '#d9d1f0']]); g.fillRect(0, 0, 720, 1280); }, earth: { r: 2.1, ring: 3.9, tube: 0.02, scale: 0.2, tilt: 0.62, lean: 0.12 },
        light: (s) => { s.add(new T.HemisphereLight('#ffffff', '#b9a9e8', 2.1)); const d = new T.DirectionalLight('#fff4e0', 2.4); d.position.set(-9, 18, 12); d.castShadow = true; d.shadow.mapSize.set(2048, 2048); Object.assign(d.shadow.camera, { left: -14, right: 14, top: 18, bottom: -8 }); d.shadow.radius = 7; s.add(d); },
        cam: [(k) => [6 - k.p * 2, 6, 30, 0, 1.9, 0, 34], (k) => [4 + k.p * 1.6, 6, 32, 0.2, 2.7, 0, 34], (k) => [6 - k.p * 2, 5, 29, 0, 2.6, 0, 34], (k) => [5 - k.p * 2.4, 7, 30, 0, 1.9, 0, 34], (k) => [-4 + k.p * 2.4, 7, 30, 0, 1.6, 0, 34], (k) => [0, 7, 24, 0, -1.5, 0, 32]],
        place: [(k) => ({ pos: [X(0) + 0.3, 2.95, 0], scale: 0.52 }), (k) => ({ pos: [-2.6, 4.85, 0], scale: 0.86 }), (k) => ({ pos: [0, 2.95 + lerp(0, 4.4, k.rise) + 0.02 * k.shake[1], 0], scale: 0.52 }), (k) => { const q = (N - 4) * seg(k.u, 0, 4, 'io'); return { pos: [X(q), 3.1 + barH(q) * 0.86, 0.1], rot: [0, 0, -lerp(0.15, 1.15, k.tilt)], scale: 0.36 }; }, (k) => ({ pos: [1.5, 6.4, 0], rot: [0, 0, -1.0], scale: 0.5 })],
        update: (_, k) => {
          const i = k.i; floor.visible = i < 5; w.sets.ground.visible = true; plane.visible = i === 0 || i === 3; plane.material.opacity = 0.28 * (i === 0 ? seg(k.u, 0.4, 1) : 1);
          bars.forEach((b, n) => setBar(b, i === 0 ? 0.06 : i === 3 ? barH(n) * seg(k.u, n * 0.26, n * 0.26 + 0.7, 'out3') * (n <= 6 ? 1 : 0) : 0)); bars2.forEach((b, n) => setBar(b, i === 3 ? (tel(n).speed / 7.8) * 8 * seg(k.u, 0.2 + n * 0.26, 0.9 + n * 0.26, 'out3') * (n <= 6 ? 1 : 0) : 0)); big.visible = i === 2; setBar(big, k.i === 2 ? 0.05 + 4.4 * k.rise : 0);
          weight.forEach((b, n) => { const on = seg(k.u, n * 0.22, n * 0.22 + 0.4, 'out3') * (i === 4 ? 1 : 0); setBar(b, (tel(n).weight / 100) * 5.2 * on); }); const d = Math.max(0, k.u - 1.2); chunk.visible = i === 4 && k.u > 0.9; chunk.position.set(X(4) + d * 0.5, Math.max(0.5, 2.3 + d * 1.4 - d * d * 2.6), 0.9 + d * 0.9); chunk.rotation.set(d * 1.6 * (d < 1.6 ? 1 : 1.6 / d), 0, -d * 0.9 * (d < 1.6 ? 1 : 1.6 / d));
          slabs.forEach((s, n) => { const on = i === 1 ? (n === 9 ? seg(k.u, 2.5, 2.9, 'bounce') : seg(k.fill * 9, n, n + 1, 'out3')) : 0; s.visible = on > 0.01; s.position.y = 0.45 + n * 0.94 + (1 - on) * 2.4; s.scale.setScalar(Math.max(0.01, on)); });
          ring.forEach((b, n) => { b.visible = i === 5; b.scale.y = Math.max(0.01, 1.35 * (k.kms / 7.8) * (0.55 + 0.45 * Math.sin(n * 0.9 + k.t * 2)) * seg(k.u, 0.2 + n * 0.02, 0.9 + n * 0.02)); });
        },
      });
      const barH = (q) => { const a = Math.floor(q), f = q - a; return (lerp(tel(a).altitude, tel(Math.min(N - 1, a + 1)).altitude, f) / 200) * 8; }, add = (m) => (w.scene.add(m), m), floor = add(R3.box(60, 0.4, 60, std(C.floor), 0, -0.2, 0)); floor.castShadow = false;
      plane = add(R3.box(12, 0.03, 4, std(C.b, { transparent: true, opacity: 0.3 }), 0, 8, 0)); plane.castShadow = false; const big = add(R3.mesh(unit, std(C.a))); big.scale.set(2.2, 1, 2.2);
      for (let i = 0; i < N; i++) { bars.push(add(R3.mesh(unit, std(C.a), X(i), 0, 0.5))); bars2.push(add(R3.mesh(unit, std(C.b), X(i), 0, -0.6))); weight.push(add(R3.mesh(unit, std(i < 4 ? C.ink : C.c), X(i), 0, 0))); slabs.push(add(R3.box(2.5, 0.86, 2.5, std(i === 9 ? C.pale : i % 3 === 2 ? '#ffa23f' : '#5fc6ff'), 2.9, 0, 0))); }
      const chunk = add(R3.box(0.95, 1.9, 0.95, std(C.ink))); for (let i = 0; i < 48; i++) { const a = (i / 48) * RS.TAU, b = R3.mesh(new T.BoxGeometry(0.16, 1, 0.16).translate(0, 0.5, 0), std(i % 2 ? C.b : C.a), Math.cos(a) * 2.15, 0, Math.sin(a) * 2.15); b.rotation.set(0, -a, -Math.PI / 2, 'YXZ'); w.ring.add(b); ring.push(b); }
      RS.def.scenes.splice(0, 6, ...w.scenes);
    },
    transition: 'rise', transDur: 0.4,
    caption: { font: F, size: 50, weight: 700, y: 946, color: C.ink, hi: '#e0482a' }, sound: { music: 'pulse', bpm: 100, ui: 'pop', hit: 'coin' },
  });
})();
