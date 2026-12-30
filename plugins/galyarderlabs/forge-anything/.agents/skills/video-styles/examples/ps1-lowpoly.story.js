// Example story for the 'ps1-lowpoly' style: the rocket example from
// satyaxbt/reel-skills styles/game-and-retro/ps1-lowpoly/story.js (MIT License,
// https://github.com/satyaxbt/reel-skills). Reuse the palette, textures,
// drawing functions, caption, transition and sound settings; write new
// scenes for the actual subject. See ../LICENSE-reel-skills.
/* PS1 low-poly. What makes it 1997 and not "a modern scene, broken":
 *   - every surface wears a small hand-painted texture (32 to 128 px) with 3 or 4 flat tones per colour, seams, stains and stencils
 *   - light is calculated per vertex and multiplied into the texture; there are no shadows maps, only painted ones
 *   - texture coordinates are interpolated without perspective (affine), vertices snap to a coarse screen grid
 *   - fog hides the far edge of the world, 15-bit colour with ordered dither, nearest-neighbour everywhere
 *   - polygon budget: 10-sided hull, 6-sided props. The silhouette stays angular, the paint does the rest. */
(() => {
  const { seg, lerp, clamp, rng, fbm, K, E, TAU } = RS, RES = [360, 640], P = 2;                  // one picture pixel = 2 page pixels
  const C = { sky: ['#27509c', '#4f86c6', '#a9cfe0', '#f6d9a8'], sand: '#e2c48c', concrete: '#b5b1a6', red: '#d8402f', yellow: '#f2b632', hull: '#e9e4d8', orange: '#f08a2c', blue: '#58b8ea', night: '#0a0a1e' };
  let w, T, tex, grid, uni;

  // ---- paint ---------------------------------------------------------------------------------------------------------------------
  const tones = (base, n = 4, spread = 0.16) => Array.from({ length: n }, (_, i) => RS.rgb(base).map((v) => clamp(v * (1 + (i / (n - 1) - 0.6) * spread * 2), 0, 255)));
  /** blotchy posterised ground coat: this is the whole look of the paint */
  const coat = (g, W, H, base, { s = 0.09, spread = 0.16, seed = 1, n = 4, sx = 1, sy = 1 } = {}) => {
    const t = tones(base, n, spread), d = g.createImageData(W, H); for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) { const ax = (x / W) * TAU, v = fbm(Math.cos(ax) * W * s * sx * 0.16 + 9, y * s * sy + Math.sin(ax) * W * s * sx * 0.16 + 9, seed, 3), q = t[clamp(Math.floor((v - 0.22) * 1.8 * n), 0, n - 1)]; d.data[i] = q[0]; d.data[i + 1] = q[1]; d.data[i + 2] = q[2]; d.data[i + 3] = 255; } g.putImageData(d, 0, 0);
  };
  const paint = (W, H, base, o = {}, more) => R3.tex(W, H, (g) => { coat(g, W, H, base, o); more?.(g, W, H); }, { pixel: true, data: true, repeat: o.repeat || [1, 1] });
  const rect = (g, c, x, y, a, b) => { g.fillStyle = c; g.fillRect(Math.round(x), Math.round(y), Math.round(a), Math.round(b)); };
  const seams = (g, W, H, nx, ny, c) => { for (let i = 0; i < nx; i++) rect(g, c, (i * W) / nx, 0, 1, H); for (let i = 1; i < ny; i++) rect(g, c, 0, (i * H) / ny, W, 1); };
  const stains = (g, W, H, c, n, seed) => { const r = rng(seed); for (let i = 0; i < n; i++) { const x = r() * W, y = r() * H, l = 3 + r() * H * 0.22; rect(g, c, x, y, 1 + (r() > 0.6), l); } };
  const hazard = (g, W, H) => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) rect(g, (x + y) % 16 < 8 ? '#22201f' : (x * 7 + y * 3) % 11 ? C.yellow : '#d99a22', x, y, 1, 1); };
  const makeTextures = () => {
    const hull = paint(128, 96, C.hull, { seed: 3, spread: 0.1 }, (g, W, H) => { seams(g, W, H, 8, 4, '#b9b2a4'); stains(g, W, H, '#cfc8b8', 16, 5); rect(g, '#f7f5ee', 0, 2, W, 2);
      PX.draw(g, 'OX', 26, 18, 2, '#5b6470'); PX.draw(g, 'OX', 90, 18, 2, '#5b6470'); for (let x = 0; x < W; x++) { const f = 6 + Math.floor(fbm(x * 0.2, 2, 8, 2) * 10); rect(g, x % 3 ? '#f4fbff' : '#d9ecf6', x, 26, 1, f % 7 ? f - 4 : f); } PX.draw(g, 'FUEL', 22, 68, 1, '#2a2724'); PX.draw(g, 'FUEL', 86, 68, 1, '#2a2724'); rect(g, '#3a3632', 0, H - 8, W, 8); for (let x = 0; x < W; x += 10) rect(g, '#191715', x, H - 6, 5, 4); });
    return {
      hull, panel: hull,
      upper: paint(128, 48, C.hull, { seed: 6, spread: 0.1 }, (g, W, H) => { seams(g, W, H, 8, 2, '#b9b2a4'); stains(g, W, H, '#cfc8b8', 8, 2); rect(g, '#f7f5ee', 0, 1, W, 1); for (let x = 3; x < W; x += 8) rect(g, '#8f897c', x, H - 4, 2, 2); }),
      red: paint(64, 64, C.red, { seed: 4, spread: 0.18 }, (g, W, H) => { stains(g, W, H, '#b22f22', 12, 3); rect(g, '#f0705c', 0, 0, W, 1); }),
      inter: paint(64, 16, '#4a4c55', { seed: 2 }, (g, W, H) => { for (let x = 0; x < W; x += 8) { rect(g, '#23242b', x, 3, 5, 10); rect(g, '#6d6f79', x, 3, 5, 1); } }),
      bell: paint(64, 32, '#5a4a40', { seed: 5, spread: 0.25 }, (g, W, H) => { seams(g, W, H, 12, 4, '#2c231e'); rect(g, '#d8742a', 0, 8, W, 2); rect(g, '#d8742a', 0, 24, W, 2); }),
      concrete: paint(128, 128, C.concrete, { seed: 7, s: 0.07, spread: 0.1, repeat: [14, 14] }, (g, W, H) => { seams(g, W, H, 2, 2, '#8b877c'); rect(g, '#cdc9bd', 1, 1, W, 1); const r = rng(8); for (let i = 0; i < 5; i++) { let x = r() * W, y = r() * H; for (let j = 0; j < 14; j++) { rect(g, '#928e83', x, y, 1, 1); x += r() * 3 - 1; y += r() * 2; } } }),
      sand: paint(64, 64, C.sand, { seed: 9, s: 0.12, spread: 0.12, repeat: [50, 50] }, (g, W, H) => { const r = rng(4); for (let i = 0; i < 40; i++) rect(g, r() > 0.5 ? '#c9a768' : '#f2dcab', r() * W, r() * H, 2, 1); }),
      hazard: R3.tex(32, 8, hazard, { pixel: true, data: true, repeat: [5, 1] }), dark: paint(64, 64, '#4b4a4d', { seed: 12, spread: 0.2 }, (g, W, H) => seams(g, W, H, 2, 2, '#2d2c30')),
      truss: R3.tex(32, 32, (g, W, H) => { g.clearRect(0, 0, W, H); for (let i = 0; i < 32; i++) { rect(g, '#b5301f', i, i, 2, 2); rect(g, '#c93a28', 31 - i, i, 2, 2); } rect(g, '#e8553f', 0, 0, 4, H); rect(g, '#b5301f', 3, 0, 1, H); rect(g, '#e8553f', 28, 0, 4, H); rect(g, '#b5301f', 31, 0, 1, H); rect(g, '#ef6a50', 0, 0, W, 3); rect(g, '#a82b1c', 0, 3, W, 1); }, { pixel: true, data: true, repeat: [1, 8] }),
      rail: R3.tex(32, 16, (g, W, H) => { g.clearRect(0, 0, W, H); rect(g, C.yellow, 0, 0, W, 2); rect(g, '#d99a22', 0, 7, W, 1); for (let x = 0; x < W; x += 8) rect(g, C.yellow, x, 0, 1, H); }, { pixel: true, data: true, repeat: [2, 1] }),
      fence: R3.tex(32, 32, (g, W, H) => { g.clearRect(0, 0, W, H); for (let i = 0; i < 32; i++) { rect(g, '#7d858c', i, i, 1, 1); rect(g, '#9aa3a9', 31 - i, i, 1, 1); rect(g, '#7d858c', (i + 16) % 32, i, 1, 1); rect(g, '#9aa3a9', (47 - i) % 32, i, 1, 1); } }, { pixel: true, data: true, repeat: [26, 2] }),
      palm: R3.tex(64, 64, (g) => { g.clearRect(0, 0, 64, 64); const r = rng(3); for (let i = 0; i < 9; i++) { const a = -Math.PI + (i / 8) * Math.PI, l = 22 + r() * 8; for (let j = 0; j < l; j++) { const x = 32 + Math.cos(a) * j, y = 26 + Math.sin(a) * j * 0.75 + (j * j) / 46, t = 5 * (1 - j / l) + 1; rect(g, i % 2 ? '#3f7d3a' : '#5c9c41', x, y, 2, t); if (j % 3 === 0) rect(g, '#2d5f30', x, y + t, 1, 2); } } for (let y = 28; y < 64; y++) { rect(g, y % 5 ? '#8a6540' : '#5f4329', 31 + Math.round(Math.sin(y * 0.08) * 2), y, 4, 1); rect(g, '#a67d50', 31 + Math.round(Math.sin(y * 0.08) * 2), y, 1, 1); } }, { pixel: true, data: true }),
      grass: R3.tex(32, 24, (g) => { g.clearRect(0, 0, 32, 24); const r = rng(6); for (let i = 0; i < 26; i++) { const x = r() * 30, l = 8 + r() * 15, b = r() * 6 - 3; for (let j = 0; j < l; j++) rect(g, i % 3 ? '#7f9a3c' : '#a9b452', x + (b * j * j) / (l * l), 24 - j, 1, 1); } }, { pixel: true, data: true }),
      crate: paint(32, 32, '#a8763f', { seed: 3, sy: 0.3, spread: 0.22 }, (g, W, H) => { rect(g, '#6d4722', 0, 0, W, 3); rect(g, '#6d4722', 0, H - 3, W, 3); rect(g, '#6d4722', 0, 0, 3, H); rect(g, '#6d4722', W - 3, 0, 3, H); for (let i = 3; i < 29; i++) rect(g, '#7f5529', i, i, 2, 2); }),
      tank: paint(64, 32, C.orange, { seed: 2, spread: 0.2 }, (g, W, H) => { seams(g, W, H, 4, 1, '#b55d16'); PX.draw(g, 'FUEL', 6, 12, 1, '#fff3d8'); PX.draw(g, 'FUEL', 38, 12, 1, '#fff3d8'); }),
      lox: paint(64, 32, C.blue, { seed: 5, s: 0.16, spread: 0.22 }), fuel: paint(64, 32, C.orange, { seed: 8, s: 0.16, spread: 0.24 }), inner: paint(64, 64, '#3a4356', { seed: 3, spread: 0.3 }, (g, W, H) => { seams(g, W, H, 6, 5, '#212839'); for (let y = 4; y < H; y += 13) for (let x = 3; x < W; x += 11) rect(g, '#56627c', x, y, 1, 1); }),
      smoke: paint(64, 64, '#e9dcd3', { seed: 14, s: 0.11, spread: 0.2, n: 5 }), flame: paint(32, 32, '#ff9a2e', { seed: 4, s: 0.2, spread: 0.45, sy: 0.4 }), core: paint(32, 32, '#fff0a0', { seed: 7, s: 0.2, spread: 0.2 }),
      earth: R3.tex(256, 128, (g, W, H) => {
        coat(g, W, H, '#2a74cf', { s: 0.05, spread: 0.16, seed: 2 }); const X = (o) => ((o + 180) / 360) * W, Y = (a) => ((90 - a) / 180) * H, shape = (p, dx = 0, dy = 0) => { g.beginPath(); p.forEach(([a, o], i) => (i ? g.lineTo(X(o) + dx, Y(a) + dy) : g.moveTo(X(o) + dx, Y(a) + dy))); g.closePath(); };
        for (const p of RS.LAND) { shape(p); g.lineWidth = 5; g.strokeStyle = '#58b4e6'; g.lineJoin = 'round'; g.stroke(); } const L = RS.mk(W, H), l = L.getContext('2d'), M = RS.mk(W, H), m = M.getContext('2d'); coat(l, W, H, '#5aa443', { s: 0.11, spread: 0.3, seed: 5 }); const d = l.getImageData(0, 0, W, H); for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) if (fbm(x * 0.07, y * 0.09, 31, 3) > 0.56) { const s = fbm(x * 0.2, y * 0.2, 4, 2) > 0.5; d.data[i] = s ? 222 : 203; d.data[i + 1] = s ? 190 : 168; d.data[i + 2] = s ? 128 : 106; } l.putImageData(d, 0, 0);
        m.fillStyle = '#fff'; for (const p of RS.LAND) { m.beginPath(); p.forEach(([a, o], i) => (i ? m.lineTo(X(o), Y(a)) : m.moveTo(X(o), Y(a)))); m.fill(); } m.globalCompositeOperation = 'source-in'; m.drawImage(L, 0, 0); g.drawImage(M, 0, 0);
        for (let x = 0; x < W; x++) { const a = 5 + fbm(x * 0.1, 1, 3, 2) * 8, b = 8 + fbm(x * 0.1, 5, 3, 2) * 9; rect(g, '#eef3f6', x, 0, 1, a); rect(g, '#eef3f6', x, H - b, 1, b); rect(g, '#bcd6e6', x, a, 1, 1); rect(g, '#bcd6e6', x, H - b - 1, 1, 1); }
      }, { pixel: true, data: true }),
    };
  };

  // ---- the console: one shader for everything -------------------------------------------------------------------------------------
  const mats = new Map();
  const psx = (map, { lit = 1, tint = '#ffffff', double = false, cut = false, fog = 1, solid = false } = {}) => {
    const key = [map.uuid, lit, tint, double, cut, fog, solid].join(); if (mats.has(key)) return mats.get(key);
    const m = new T.ShaderMaterial({
      uniforms: { ...uni, map: { value: map }, rep: { value: map.repeat }, tint: { value: new T.Vector3(...RS.rgb(tint).map((v) => v / 255)) }, lit: { value: lit }, foggy: { value: fog }, cut: { value: cut ? 0.5 : 0 } }, side: double ? T.DoubleSide : T.FrontSide,
      vertexShader: `uniform vec3 sun, sunCol, amb, rimCol; uniform vec2 snap, fogR, rep; uniform float lit, foggy; varying vec3 vC; varying vec3 vUv; varying float vF;
        void main() {
          mat4 M = modelMatrix;
          #ifdef USE_INSTANCING
            M = M * instanceMatrix;
          #endif
          vec4 p = viewMatrix * M * vec4(position, 1.0); vec3 n = normalize(mat3(M) * normal); gl_Position = projectionMatrix * p;
          gl_Position.xy = floor(gl_Position.xy / gl_Position.w * snap + 0.5) / snap * gl_Position.w;                       // coarse vertex grid
          float d = max(dot(n, normalize(sun)), 0.0), r = max(dot(n, normalize(vec3(-0.8, 0.1, -0.2))), 0.0); vC = mix(vec3(1.0), amb * (0.8 + 0.2 * n.y) + sunCol * d + rimCol * r, lit); vF = clamp((-p.z - fogR.x) / (fogR.y - fogR.x), 0.0, 1.0) * foggy;
          vUv = vec3(uv * rep, 1.0) * mix(1.0, gl_Position.w, 0.75);                                                            // mostly affine: warps like the console, stays readable
        }`,
      fragmentShader: `uniform sampler2D map; uniform vec3 tint, fogC; uniform float cut; varying vec3 vC; varying vec3 vUv; varying float vF;
        void main() { vec4 t = texture2D(map, vUv.xy / vUv.z); if (t.a < cut) discard; gl_FragColor = vec4(mix(t.rgb * tint * vC, fogC, vF), 1.0); }`,
    }); mats.set(key, m); return m;
  };
  const flat = (mesh) => { if (mesh.geometry.index) { mesh.geometry = mesh.geometry.toNonIndexed(); } mesh.geometry.computeVertexNormals(); return mesh; };
  const mat = (part) => ({
    hull: () => psx(tex.hull), panel: () => psx(tex.hull), upper: () => psx(tex.upper), nose: () => psx(tex.red), fin: () => psx(tex.red, { double: true }), band: () => psx(tex.red), inter: () => psx(tex.inter), bell: () => psx(tex.bell, { double: true }), rim: () => psx(tex.dark), window: () => psx(tex.lox, { tint: '#9fdcff', lit: 0.4 }),
    inner: () => psx(tex.inner, { double: true, lit: 0.6 }), bulkhead: () => psx(tex.dark), lox: () => psx(tex.lox, { lit: 0.55 }), fuel: () => psx(tex.fuel, { lit: 0.55 }), flame: () => psx(tex.flame, { lit: 0, fog: 0, double: true }), core: () => psx(tex.core, { lit: 0, fog: 0, double: true }), smoke: () => psx(tex.smoke, { fog: 0.3 }),
    ground: () => psx(tex.sand), slab: () => psx(tex.concrete), mount: () => psx(tex.hazard), tower: () => psx(tex.truss, { cut: true, double: true }), earth: () => psx(tex.earth, { fog: 0 }), tank: () => new T.MeshBasicMaterial({ visible: false }), trail: () => psx(tex.core, { lit: 0, fog: 0 }), orbit: () => psx(tex.core, { lit: 0, fog: 0 }),
  })[part]();

  // ---- the launch site ------------------------------------------------------------------------------------------------------------
  const quad = (wd, h, m, x, y, z, ry = 0) => { const q = R3.mesh(new T.PlaneGeometry(wd, h), m, x, y, z); q.rotation.y = ry; return q; };
  const pad = (g) => {
    const add = (...m) => g.add(...m), rep = (t, a, b) => { const c = t.clone(); c.repeat.set(a, b); c.needsUpdate = true; return c; }, floor = (s, t, y, n) => { const p = R3.mesh(new T.PlaneGeometry(s[0], s[1], n, n), psx(t), s[2] || 0, y, s[3] || 0); p.rotation.x = -Math.PI / 2; add(p); };
    floor([420, 420], tex.sand, 0, 40); floor([46, 44, 0, 4], rep(tex.concrete, 8, 8), 0.04, 16); floor([5, 5, 0, 0], tex.dark, 0.08, 2);
    const box = (a, b, c, m, x, y, z) => { const q = flat(R3.box(a, b, c, m, x, y, z)); add(q); return q; };
    // launch mount: four concrete legs, a hazard-striped ring, hold-down clamps
    for (const [x, z] of [[-2.1, -2.1], [2.1, -2.1], [-2.1, 2.1], [2.1, 2.1]]) box(0.9, 1.5, 0.9, psx(rep(tex.concrete, 0.5, 0.5)), x, 0.75, z); for (const z of [-2.1, 2.1]) box(5.4, 0.5, 0.7, psx(tex.hazard), 0, 1.6, z); for (const x of [-2.4, 2.4]) box(0.7, 0.5, 4.4, psx(tex.hazard), x, 1.6, 0); for (const x of [-1.5, 1.5]) box(0.5, 1.1, 0.5, psx(tex.dark), x, 2.2, 0.4);
    // gantry: truss panels around a dark core, decks with yellow rails, swing arms, crane
    const tx = -5.6, tz = -2.2, th = 15; box(1.1, th, 1.1, psx(rep(tex.dark, 1, 6)), tx, th / 2, tz); const tr = psx(tex.truss, { cut: true, double: true }); for (const [a, b, r] of [[0, 1.3, 0], [0, -1.3, 0], [1.3, 0, Math.PI / 2], [-1.3, 0, Math.PI / 2]]) add(quad(2.6, th, tr, tx + a, th / 2, tz + b, r));
    const rail = psx(tex.rail, { cut: true, double: true }); for (const y of [3.4, 6.6, 9.8, 13]) { box(3.1, 0.16, 3.1, psx(tex.dark), tx, y, tz); add(quad(3.1, 0.8, rail, tx, y + 0.48, tz + 1.55), quad(3.1, 0.8, rail, tx + 1.55, y + 0.48, tz, Math.PI / 2)); }
    for (const y of [5.4, 9.0]) { box(3.1, 0.35, 0.7, psx(tex.dark), tx + 2.75, y, -0.5); add(quad(3.0, 0.7, rail, tx + 2.75, y + 0.5, -0.15)); } box(7.5, 0.45, 0.45, psx(rep(tex.red, 2, 1)), tx + 2.3, th + 0.9, tz); box(1, 1.2, 1, psx(tex.dark), tx - 1.6, th + 0.8, tz); box(0.08, 3, 0.08, psx(tex.dark), tx + 5.4, th - 0.8, tz); box(0.5, 0.4, 0.4, psx(tex.hazard), tx + 5.4, th - 2.4, tz);
    // props: fuel truck with a hose, crates, cones, flood lights, striped masts
    box(5, 0.3, 1.9, psx(tex.dark), 8.6, 0.85, 3.2); const tk = flat(R3.cyl(0.95, 0.95, 3.4, 8, psx(tex.tank), 7.9, 1.95, 3.2)); tk.rotation.set(0, 0, Math.PI / 2); add(tk); box(1.4, 1.7, 1.9, psx(tex.red), 10.5, 1.75, 3.2); box(0.1, 0.7, 1.5, psx(tex.lox, { lit: 0.5 }), 11.22, 2.1, 3.2); for (const x of [6.9, 8.1, 10.4]) for (const z of [2.3, 4.1]) { const q = flat(R3.cyl(0.45, 0.45, 0.35, 8, psx(tex.dark, { tint: '#8a8a90' }), x, 0.45, z)); q.rotation.x = Math.PI / 2; add(q); }
    for (let i = 0; i < 9; i++) { const u = i / 8, q = box(0.6, 0.16, 0.16, psx(tex.dark), lerp(6.1, 1.6, u), 1.2 - Math.sin(u * Math.PI) * 1.0, lerp(3.2, 1.2, u)); q.rotation.z = 0.7 * Math.cos(u * Math.PI); }
    for (const [x, y, z, s, r] of [[-8.4, 0.7, 5.6, 1.4, 0.2], [-9.8, 0.6, 4.6, 1.2, -0.3], [-8.7, 1.95, 5.3, 1.1, 0.5]]) { const q = box(s, s, s, psx(tex.crate), x, y, z); q.rotation.y = r; }
    for (const [x, z] of [[4.4, 6.4], [-4.4, 7.4], [5.8, 7.2]]) { const q = flat(R3.cyl(0.07, 0.36, 1, 6, psx(tex.tank, { tint: '#ffb27a' }), x, 0.55, z)); add(q); box(0.85, 0.1, 0.85, psx(tex.red), x, 0.08, z); }
    for (const [x, z, h] of [[-15, -12, 11], [14, -14, 11.5]]) { box(0.22, h, 0.22, psx(tex.dark), x, h / 2, z); box(2.3, 1, 0.5, psx(tex.dark), x, h, z); for (const d of [-0.7, 0, 0.7]) box(0.5, 0.6, 0.1, psx(tex.core, { lit: 0 }), x + d, h, z + 0.3); } for (const x of [-11, 11.5]) for (let i = 0; i < 12; i++) box(0.24, 1.7, 0.24, psx(i % 2 ? tex.upper : tex.red), x, 0.85 + i * 1.7, -20);
    // edge of the world: fence, beach grass, palms, then fog
    add(quad(130, 4, psx(tex.fence, { cut: true, double: true }), 0, 2, -24)); for (let i = -8; i <= 8; i++) box(0.18, 4.2, 0.18, psx(tex.inter), i * 8, 2.1, -24); const r = rng(11); for (let i = 0; i < 44; i++) { const x = (r() - 0.5) * 90, z = -26 - r() * 26; add(quad(3.4, 2.2, psx(tex.grass, { cut: true, double: true }), x, 1.05, z)); } for (const [x, z, s] of [[-22, -34, 11], [-16, -42, 10], [19, -38, 12], [26, -32, 10], [8, -46, 9], [-30, -40, 12]]) add(quad(s, s, psx(tex.palm, { cut: true, double: true }), x, s / 2 - 0.4, z));
    for (const [x, z] of [[-9, 9.5], [9, 10]]) for (let i = 0; i < 3; i++) add(quad(2.6, 1.7, psx(tex.grass, { cut: true, double: true }), x + i * 1.3, 0.8, z + i * 0.4));
  };

  // ---- 2D: painted skies, chips ---------------------------------------------------------------------------------------------------
  const brush = (g, x, y, wd, h, seed, c1, c2) => { const r = rng(seed); g.fillStyle = c1; for (let i = 0; i < 7; i++) { const a = (i / 6 - 0.5) * wd, l = wd * (0.3 + r() * 0.32), t = h * (0.28 + r() * 0.32) * (1 - Math.abs(i / 6 - 0.5)); g.beginPath(); g.ellipse(x + a * 0.75, y + (r() - 0.5) * h * 0.5, l * 0.5, t, 0.03, 0, TAU); g.fill(); } g.fillStyle = c2; g.beginPath(); g.ellipse(x + wd * 0.06, y + h * 0.26, wd * 0.32, h * 0.12, 0.02, 0, TAU); g.fill(); };
  const stars = RS.stars(90, 4), starfield = (g, dx = 0, a = 1) => { g.globalAlpha = a; for (const s of stars) { const z = s.r > 2.2 ? 8 : s.r > 1.2 ? 6 : 4; g.fillStyle = s.p > 4.6 ? '#8fb4ff' : s.p < 1 ? '#ffe9b0' : '#fff'; g.fillRect(Math.round((((s.x + dx * s.r) % 720) + 720) / P) * P % 720, Math.round(s.y / P) * P, z, z); } g.globalAlpha = 1; };
  const back = (g, k) => {
    if (k.i === 0 || k.i === 2) { const up = k.i === 2 ? k.rise * 520 : 0; g.fillStyle = RS.vgrad(g, [[0, C.sky[0]], [0.36, C.sky[1]], [0.66, C.sky[2]], [0.82, C.sky[3]], [1, C.sky[3]]], up * 0.5 - 60, 940 + up); g.fillRect(0, 0, 720, 1280); for (const [x, y, a, h, s] of [[130, 250, 330, 66, 1], [600, 150, 300, 48, 2], [560, 480, 380, 70, 5], [90, 600, 260, 44, 7]]) brush(g, x + k.t * 5, y + up, a, h, s, '#fdf8ee', '#d5dfe8'); }
    else if (k.i === 1) { g.fillStyle = RS.vgrad(g, [[0, '#0b2149'], [0.6, '#123a78'], [1, '#0b2149']]); g.fillRect(0, 0, 720, 1280); }
    else if (k.i === 3) { const q = k.p; g.fillStyle = RS.vgrad(g, [[0, RS.mix('#1d3f86', '#06061a', q)], [0.5, RS.mix('#3f74b9', '#1b2a66', q)], [0.82, RS.mix('#f0b98c', '#a85a78', q)], [1, RS.mix('#f7dcae', '#e88a5c', q)]]); g.fillRect(0, 0, 720, 1280); starfield(g, -k.u * 10, q * 0.9); for (let i = 0; i < 7; i++) brush(g, 60 + i * 120 - k.u * 46 * (1 + (i % 3) * 0.4), 1010 + ((i * 71) % 130) + q * 80, 320, 90, i + 3, RS.mix('#fff3e2', '#e9a58e', q), RS.mix('#d8c5cf', '#a9607c', q)); }
    else { g.fillStyle = C.night; g.fillRect(0, 0, 720, 1280); starfield(g, k.i === 4 ? -k.u * 22 : -k.u * 2); }
  };
  const chip = (g, s, x, y, { px = 4, bg = ['#1c2f8f', '#0e1a5c'], color = '#fff', show = 1 } = {}) => { if (show <= 0) return; const wd = PX.width(s, px) + px * 8, h = px * 14, a = Math.round((wd * Math.min(1, show)) / 4) * 4; x = Math.round((x - wd / 2) / P) * P; y = Math.round(y / P) * P; g.fillStyle = '#05081f'; g.fillRect(x + 4, y + 4, a, h); g.fillStyle = '#fff'; g.fillRect(x, y, a, h); g.fillStyle = RS.vgrad(g, [[0, bg[0]], [1, bg[1]]], y, y + h); g.fillRect(x + 4, y + 4, Math.max(0, a - 8), h - 8); if (show >= 1) PX.draw(g, s, x + px * 4, y + px * 3.5, px, color); };
  const lead = (g, a, b, c, q) => { const n = 14; g.fillStyle = c; for (let i = 0; i <= n * q; i++) { const u = i / n; g.fillRect(Math.round(lerp(a[0], b[0], u) / P) * P - 2, Math.round(lerp(a[1], b[1], u) / P) * P - 2, 5, 5); } };
  const wedges = (g, k, amt) => { const f = Math.floor(k.t * 15); g.fillStyle = '#fff'; for (let i = 0; i < 12; i++) { const a = (i / 12) * TAU + RS.hash(i + f * 13) * 0.4, r1 = 560 + RS.hash(i * 3 + f) * 160, l = (170 + RS.hash(i + f * 5) * 170) * amt; g.beginPath(); for (const [d, rr] of [[-0.018, 900], [0.018, 900], [0, r1 + 300 - l]]) g.lineTo(360 + Math.cos(a + d) * rr * 0.72, 560 + Math.sin(a + d) * rr); g.fill(); } };
  const front = (g, k) => {
    const pop = (a) => seg(k.u, a, a + 0.22);
    if (k.i === 1) {
      const a = w.onHero(0.5, 3.9, 0.6), b = w.onHero(0.5, 1.6, 0.6); if (k.u > 0.8) { lead(g, a, [566, a[1] - 70], '#bfeaff', pop(0.8)); lead(g, b, [566, b[1] + 60], '#ffd09a', pop(1.1)); chip(g, 'OXYGEN', 590, a[1] - 112, { show: pop(0.95), bg: ['#2b7fc0', '#134a7c'] }); chip(g, 'FUEL', 600, b[1] + 60, { show: pop(1.25), bg: ['#d8742a', '#8e3f10'] }); }
      const x = 44, y = 196, q = k.pct / 90; g.fillStyle = '#fff'; g.fillRect(x - 4, y - 4, 264, 200); g.fillStyle = '#04110c'; g.fillRect(x, y, 256, 192); PX.draw(g, k.pct + '%', x + 24, y + 22, 12, '#57f08a'); PX.draw(g, 'FUEL + OXYGEN', x + 24, y + 120, 2, '#57f08a'); g.strokeStyle = '#57f08a'; g.lineWidth = 4; g.strokeRect(x + 24, y + 148, 208, 26); g.fillStyle = '#57f08a'; g.fillRect(x + 30, y + 154, Math.round((196 * q * 0.9) / 8) * 8, 14);
    }
    if (k.i === 2 && k.u > 0.9) { const a = w.onHero(1.9, 5.5), q = pop(0.95); if (a[1] > 0) { const bob = Math.round(Math.sin(k.t * 8) * 3) * P; g.fillStyle = '#05081f'; const arrow = (x, y, d, c) => { for (const [o, cc] of [[4, '#05081f'], [0, c]]) { g.fillStyle = cc; g.beginPath(); for (const [px, py] of [[-12, -50], [12, -50], [12, 10], [34, 10], [0, 52], [-34, 10], [-12, 10]]) g.lineTo(x + o + px * q, y + o + py * d * q); g.fill(); } }; arrow(582, Math.max(250, a[1]) - bob, -1, '#8ff0a6'); arrow(150, 780 + bob, 1, '#ffb03b'); chip(g, 'ROCKET UP', 560, Math.max(250, a[1]) + 84, { show: q, px: 3 }); chip(g, 'GAS DOWN', 150, 668, { show: q, px: 3, bg: ['#b5501a', '#7a2c0a'] }); } }
    if (k.i === 2) wedges(g, k, seg(k.u, 0.35, 0.6) * (1 - seg(k.u, 1.1, 1.7))); if (k.i === 3) { chip(g, 'SIDEWAYS', 220, 300, { show: pop(1.5) }); if (k.u > 1.7) { const x = 620 + Math.round(Math.sin(k.t * 9) * 4) * P; for (let i = 0; i < 3; i++) { g.fillStyle = i < Math.floor(k.t * 6) % 4 ? '#ffd23f' : '#7c6a2a'; for (let j = 0; j < 5; j++) g.fillRect(x - 290 + i * 34 + (j < 3 ? j : 4 - j) * 8, 312 + j * 8, 10, 8); } } }
    if (k.i === 4) { wedges(g, k, 1 - seg(k.u, 0, 0.7)); wedges(g, k, seg(k.u, 1.95, 2.15) * (1 - seg(k.u, 2.6, 3.2))); if (k.u > 1.3) { const a = w.onHero(0, 2.5, 0, 'lower'); chip(g, 'EMPTY', clamp(a[0] + 20, 120, 600), clamp(a[1] + 96, 200, 800), { show: pop(1.35), bg: ['#8f1c1c', '#4f0b0b'] }); } chip(g, 'STAGE 2 GO', 470, 214, { show: pop(2.05), bg: ['#1d7a3e', '#0b431f'] }); }
    if (k.i === 5) { const s = k.kms + ' KM/S'; chip(g, s, 360, 186, { px: 7, show: pop(0.4) }); }
  };

  // ---- scenes ---------------------------------------------------------------------------------------------------------------------
  RS.define({
    three: true, res: RES, step: 15, transition: 'pixelate', transDur: 0.5,
    init() {
      T = THREE; uni = { sun: { value: new T.Vector3(0.75, 0.55, 0.75) }, sunCol: { value: new T.Vector3() }, amb: { value: new T.Vector3() }, rimCol: { value: new T.Vector3() }, snap: { value: new T.Vector2(130, 230) }, fogR: { value: new T.Vector2() }, fogC: { value: new T.Vector3() } }; tex = makeTextures();
      const v = (u, a, b, c) => u.value.set(a, b, c), light = (k) => { const s = k.i; if (s === 0 || s === 2) { v(uni.sunCol, 0.78, 0.66, 0.5); v(uni.amb, 0.6, 0.62, 0.72); v(uni.rimCol, 0.02, 0.06, 0.16); v(uni.fogC, 0.93, 0.82, 0.66); uni.fogR.value.set(34, 130); } else if (s === 1) { v(uni.sunCol, 0.7, 0.72, 0.75); v(uni.amb, 0.52, 0.58, 0.74); v(uni.rimCol, 0.05, 0.2, 0.4); v(uni.fogC, 0.07, 0.2, 0.44); uni.fogR.value.set(26, 90); } else { v(uni.sunCol, 0.86, 0.76, 0.6); v(uni.amb, 0.4, 0.42, 0.62); v(uni.rimCol, 0.12, 0.16, 0.5); uni.fogR.value.set(900, 1000); } };
      w = R3.make({
        mat, res: RES, antialias: false, back, front, pad, padTop: 2.6, rocket: { seg: 10, flameSeg: 7, bevel: 0, finDepth: 0.22 }, smoke: { geo: new T.IcosahedronGeometry(1, 1).toNonIndexed(), n: 60, size: 1.75 }, trail: { geo: new T.BoxGeometry(1, 1, 1), size: 0.3, n: 22 },
        earth: { seg: 14, lon: -50, geo: flat(new T.Mesh(new T.SphereGeometry(2.75, 18, 12))).geometry }, light: () => {}, update: (_, k) => { light(k); if (grid) grid.visible = k.i === 1; w.sets.ground.visible = k.i === 0 || k.i === 2; w.hero.group.position.y -= k.i === 1 ? 2 : 0; for (const m of w.hero.f1.children) m.rotation.y = Math.floor(k.t * 15) * 1.1; }, arcScale: 0.66,
        cam: [(k) => [5.2 - k.p * 1.1, 2.6 + k.p * 0.5, 31 - k.p * 1.6, -0.4, 4.7, 0, 34], (k) => { const q = seg(k.u, 0, 1, 'io'); return [lerp(6, 2.2, q), lerp(3.4, 4.6, q), lerp(27, 17.2, q), lerp(0, -0.75, q), lerp(3.4, 1.9, q), 0, 34]; }, (k) => [6.5, 1.3 + k.rise * 2, 29, 0, 5.2 + k.rise * 13.5, 0, 40], , (k) => [2.5, 1.5, 30 + k.p * 4, 0, -1.2, 0, 34], (k) => [0, 3.8, 24, 0, -0.75, 0, 32]],
      });
      w.hero.group.traverse((m) => { if (m.isMesh && m.geometry.type !== 'TorusGeometry' && !w.hero.lox.children.includes(m) && !w.hero.fuel.children.includes(m)) flat(m); });
      grid = new T.Group(); const line = psx(tex.core, { lit: 0, tint: '#4f9cf0' }); for (let i = -14; i <= 14; i++) { grid.add(R3.box(0.07, 0.02, 120, line, i * 3, -0.4, 0), R3.box(120, 0.02, 0.07, line, 0, -0.4, i * 3)); } w.scene.add(grid); w.orbitLine.visible = false;
      const dots = []; for (let i = 0; i < 56; i++) if (i % 2) dots.push([Math.cos((i / 56) * TAU) * 4, 0, Math.sin((i / 56) * TAU) * 4, 0.24, 0.08, 0.08, -(i / 56) * TAU + Math.PI / 2]); w.ring.add(R3.instances(new T.BoxGeometry(1, 1, 1), psx(tex.core, { lit: 0, fog: 0 }), dots)); RS.def.scenes.splice(0, 6, ...w.scenes);
    },
    scenes: Array(6).fill(() => {}),                                          // filled in by init, when the 3D world exists
    small: (c) => RS.levels(c, 32, 1.1),
    caption: (g, k) => RS.pixelCaption(g, k, { px: 6, y: 872, keep: true, case: 'lower', hi: ['#ffd23f', '#ffd23f', '#ff9a3c', '#8ff0a6', '#ff7a6b', '#7fd0ff'][k.i], outline: '#101018', maxw: 640 }),
    sound: { music: 'chip', bpm: 112, root: 45, ui: 'blip', wave: 'triangle', hit: 'coin', cut: 'swish' },
  });
})();
