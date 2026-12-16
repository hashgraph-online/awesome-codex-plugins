/* story-3d.js: the 3D half of story-kit. Needs kit/vendor/three.min.js (global THREE) and story-kit.js (window.RS).
 *
 * R3.make() gives a pack a scene with the hero, a launch pad, smoke, a flight path and the Earth, already posed for every beat of the brief.
 * The pack decides materials, geometry detail, lights, backdrop, camera and post. Anything can be replaced: pass your own builder, or edit the objects after make().
 * World units: 1 = the hull radius. The rocket stands on y = 0 and is 10 tall. Screen-space 2D (backdrop, labels, type) is drawn by the pack around the 3D picture. MIT licensed. */
(() => {
  const { W, H, TAU, clamp, lerp, seg, K, E } = RS, T = THREE, R3 = (window.R3 = {});

  // ===== small builders =============================================================================================================
  const mesh = (R3.mesh = (geo, mat, x = 0, y = 0, z = 0) => { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; return m; });
  R3.box = (w, h, d, mat, x, y, z) => mesh(new T.BoxGeometry(w, h, d), mat, x, y, z);
  R3.cyl = (r1, r2, h, n, mat, x, y, z) => mesh(new T.CylinderGeometry(r1, r2, h, n), mat, x, y, z);
  /** a box with bevelled edges (toys, plastic) */
  R3.rbox = (w, h, d, r, mat, x, y, z, n = 3) => {
    const s = new T.Shape(), a = w / 2 - r, b = h / 2 - r; s.absarc(a, b, r, 0, Math.PI / 2); s.absarc(-a, b, r, Math.PI / 2, Math.PI); s.absarc(-a, -b, r, Math.PI, Math.PI * 1.5); s.absarc(a, -b, r, Math.PI * 1.5, TAU);
    const g = new T.ExtrudeGeometry(s, { depth: Math.max(0.001, d - 2 * r), bevelEnabled: true, bevelSize: r * 0.98, bevelThickness: r, bevelSegments: n, curveSegments: n, steps: 1 }); g.scale(w / (w + 1.96 * r), h / (h + 1.96 * r), 1); g.center(); return mesh(g, mat, x, y, z);
  };
  /** a texture painted with canvas code */
  R3.tex = (w, h, draw, { repeat, pixel, smooth = !pixel, data } = {}) => {
    const c = RS.mk(w, h); draw(c.getContext('2d'), w, h); const t = new T.CanvasTexture(c); if (!data && 'colorSpace' in t) t.colorSpace = T.SRGBColorSpace; else if (!data) t.encoding = T.sRGBEncoding;
    if (repeat) { t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(...repeat); } if (!smooth) { t.magFilter = T.NearestFilter; t.minFilter = T.NearestFilter; t.generateMipmaps = false; } return t;
  };
  /** an environment map from a painted equirect picture: this is what makes metal and glass look like something */
  R3.env = (renderer, draw, w = 512, h = 256) => { const t = R3.tex(w, h, draw); t.mapping = T.EquirectangularReflectionMapping; const p = new T.PMREMGenerator(renderer), e = p.fromEquirectangular(t).texture; p.dispose(); return e; };
  /** merge-free instancing: list of [x, y, z, sx, sy, sz, ry, colour?] */
  R3.instances = (geo, mat, list, colors) => {
    const m = new T.InstancedMesh(geo, mat, list.length), o = new T.Object3D(), c = new T.Color(); m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
    list.forEach(([x, y, z, sx = 1, sy = sx, sz = sx, ry = 0], i) => { o.position.set(x, y, z); o.scale.set(sx, sy, sz); o.rotation.set(0, ry, 0); o.updateMatrix(); m.setMatrixAt(i, o.matrix); if (colors) m.setColorAt(i, c.set(colors[i])); }); return m;
  };
  /** equirect Earth map from the shared continents */
  R3.earthTex = ({ sea = '#2a6fc4', land = '#4f9e4a', ice = '#eef4f7', shade, cloud, w = 1024, pixel = false, paint } = {}) => R3.tex(w, w / 2, (g, TW, TH) => {
    g.fillStyle = sea; g.fillRect(0, 0, TW, TH); const X = (lon) => ((lon + 180) / 360) * TW, Y = (lat) => ((90 - lat) / 180) * TH; g.fillStyle = land;
    for (const p of RS.LAND) { g.beginPath(); p.forEach(([a, o], i) => (i ? g.lineTo(X(o), Y(a)) : g.moveTo(X(o), Y(a)))); g.closePath(); g.fill(); if (shade) { g.strokeStyle = shade; g.lineWidth = TW / 340; g.stroke(); } }
    g.fillStyle = ice; g.beginPath(); g.moveTo(0, TH); for (let i = 0; i <= 60; i++) g.lineTo((i / 60) * TW, Y(-70 + 4 * RS.noise(i * 0.7, 4))); g.lineTo(TW, TH); g.fill(); g.beginPath(); g.moveTo(0, 0); for (let i = 0; i <= 60; i++) g.lineTo((i / 60) * TW, Y(80 + 3 * RS.noise(i * 0.8, 9))); g.lineTo(TW, 0); g.fill();
    if (cloud) { const r = RS.rng(12); g.fillStyle = cloud; for (let i = 0; i < 70; i++) { const x = r() * TW, y = TH * (0.15 + r() * 0.7), l = TW * (0.02 + r() * 0.07); for (let j = 0; j < 5; j++) { g.beginPath(); g.ellipse(x + (r() - 0.5) * l * 1.4, y + (r() - 0.5) * TH * 0.02, l * (0.3 + r() * 0.5), TH * (0.005 + r() * 0.011), 0, 0, TAU); g.fill(); } } }
    paint?.(g, TW, TH);
  }, { pixel });

  /** one geometry out of many: [geometry, x, y, z, rx, ry, rz] (so a brick with its studs is one instance) */
  R3.merge = (list) => {
    const P = [], N = [], U = [], o = new T.Object3D(); for (const [geo, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0] of list) { const g = (geo.index ? geo.toNonIndexed() : geo.clone()); o.position.set(x, y, z); o.rotation.set(rx, ry, rz); o.updateMatrix(); g.applyMatrix4(o.matrix); P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); U.push(...(g.attributes.uv ? g.attributes.uv.array : new Array((g.attributes.position.count) * 2).fill(0))); }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); return g;
  };
  let landPx; /** 1 on land, 0 at sea, 2 on the ice caps. lat and lon in degrees */
  R3.landAt = (lat, lon) => { landPx ||= (() => { const c = RS.mk(360, 180), g = c.getContext('2d'); g.fillStyle = '#fff'; for (const p of RS.LAND) { g.beginPath(); p.forEach(([a, o], i) => (i ? g.lineTo(o + 180, 90 - a) : g.moveTo(o + 180, 90 - a))); g.fill(); } return g.getImageData(0, 0, 360, 180).data; })(); if (Math.abs(lat) > 76) return 2; return landPx[(clamp(Math.floor(90 - lat), 0, 179) * 360 + ((Math.floor(lon + 180) % 360) + 360) % 360) * 4 + 3] > 120 ? 1 : 0; };
  /** latitude and longitude of a point on the ball, matching the UVs of SphereGeometry */
  R3.latLon = (x, y, z) => { const r = Math.hypot(x, y, z) || 1; return [(Math.asin(y / r) * 180) / Math.PI, (Math.atan2(z, -x) * 180) / Math.PI - 180]; };
  /** key light with a shadow box that covers the launch site */
  R3.sun = (scene, { color = '#fff', power = 3, pos = [10, 18, 14], size = 22, map = 2048, soft = 3, bias = -0.0006 } = {}) => { const l = new T.DirectionalLight(color, power); l.position.set(...pos); l.castShadow = true; const c = l.shadow.camera; c.left = c.bottom = -size; c.right = c.top = size; c.near = 1; c.far = 120; l.shadow.mapSize.set(map, map); l.shadow.radius = soft; l.shadow.bias = bias; l.shadow.normalBias = 0.03; scene.add(l, l.target); return l; };
  /** push every vertex of a built model along its normal with 3D noise: hand-made, never machine-round */
  R3.lump = (root, amt = 0.05, f = 1.1, seed = 3) => { const v = new T.Vector3(), n = new T.Vector3(); root.updateMatrixWorld(true); const inv = root.matrixWorld.clone().invert(), m4 = new T.Matrix4(); root.traverse((m) => { if (!m.isMesh || m.geometry.userData.lumped) return; const g = (m.geometry = m.geometry.clone()), p = g.attributes.position, N = g.attributes.normal; g.userData.lumped = true; m4.multiplyMatrices(inv, m.matrixWorld); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m4); const d = (RS.noise2(v.x * f + v.z * f * 0.7 + 40, v.y * f + v.z * f + 40, seed) + RS.noise2(v.x * f * 2.6 - v.z * f + 70, v.y * f * 2.6 + 70, seed + 5) * 0.5 - 0.75) * amt * 2; n.fromBufferAttribute(N, i); p.setXYZ(i, p.getX(i) + n.x * d, p.getY(i) + n.y * d, p.getZ(i) + n.z * d); } g.computeVertexNormals(); const q = g.attributes.normal, seen = new Map(); for (let i = 0; i < p.count; i++) { const k = [N.getX(i), N.getY(i), N.getZ(i)].some((x) => x !== x) ? i : `${p.getX(i).toFixed(3)},${p.getY(i).toFixed(3)},${p.getZ(i).toFixed(3)},${Math.round(N.getX(i) * 2)},${Math.round(N.getY(i) * 2)},${Math.round(N.getZ(i) * 2)}`; if (seen.has(k)) { const j = seen.get(k); n.fromBufferAttribute(q, i).add(v.fromBufferAttribute(q, j)).normalize(); q.setXYZ(i, n.x, n.y, n.z); q.setXYZ(j, n.x, n.y, n.z); } else seen.set(k, i); } }); return root; };

  /** ink outline by inverted hull: every mesh gets a back-facing copy, pushed out along its normals. Call it once, when the scene is complete */
  R3.outline = (root, width = 0.05, color = '#111') => { const mk = (w) => { const m = new T.MeshBasicMaterial({ color, side: T.BackSide, fog: false }); m.onBeforeCompile = (s) => { s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `vec3 transformed = position + normalize(normal) * ${w.toFixed(4)};`); }; m.customProgramCacheKey = () => 'ink' + w.toFixed(4); return m; }, mats = {}, list = [], v = new T.Vector3(); root.updateMatrixWorld(true); root.traverse((m) => { if (m.isMesh && !m.material.transparent && m.geometry.type !== 'PlaneGeometry' && m.geometry.type !== 'CircleGeometry' && m.material.visible !== false) list.push(m); }); for (const m of list) { m.getWorldScale(v); const wd = +(width / Math.max(0.01, m.isInstancedMesh ? 1 : Math.max(v.x, v.y, v.z))).toFixed(3), mat = (mats[wd] ||= mk(wd)); let o; if (m.isInstancedMesh) { o = new T.InstancedMesh(m.geometry, mat, m.count); o.instanceMatrix = m.instanceMatrix; o.frustumCulled = false; o.visible = true; } else o = new T.Mesh(m.geometry, mat); o.castShadow = o.receiveShadow = false; m.add(o); } };

  // ===== the hero in 3D =============================================================================================================
  const OPEN = 0.31 * Math.PI;                              // half angle of the opening that shows the tanks (faces +z)
  /**
   * mat(part) → material. Parts: hull, upper, nose, fin, band, inter, bell, rim, window, panel (the removable front of the hull), inner (inside of the hull), bulkhead, tank, lox, fuel, flame, core
   * seg = radial segments. Returns the contract every custom hero also follows:
   *   { group, body, lower, upper, front, lox, fuel, inside, bell2, f1, f2 }
   */
  R3.rocket = ({ mat, seg: n = 40, finDepth = 0.2, fins = 4, flameSeg = n, bevel = 0.05, hseg = 1 } = {}) => {
    const group = new T.Group(), body = new T.Group(), lower = new T.Group(), upper = new T.Group(), inside = new T.Group(), front = new T.Group(); group.add(body); body.add(lower, upper); lower.add(inside, front);
    const lathe = (pts, m, open) => mesh(new T.LatheGeometry(pts.map(([x, y]) => new T.Vector2(x, y)), n), m), arc = (r, h, a0, a1, m, y) => mesh(new T.CylinderGeometry(r, r, h, Math.max(3, Math.round(n * (a1 - a0) / TAU)), hseg, true, a0, a1 - a0), m, 0, y, 0);
    const cap = (r, y, m) => { const c = mesh(new T.CylinderGeometry(r, r, 0.06, n), m, 0, y, 0); return c; };
    lower.add(arc(1, 5, OPEN, TAU - OPEN, mat('hull'), 2.5), arc(1.015, 0.5, OPEN, TAU - OPEN, mat('band'), 3.15), cap(0.985, 0.03, mat('bulkhead')), cap(0.985, 4.97, mat('bulkhead'))); const wall = arc(0.95, 4.9, OPEN, TAU - OPEN, mat('inner'), 2.5); lower.add(wall);
    front.add(arc(1, 5, -OPEN, OPEN, mat('panel'), 2.5), arc(1.015, 0.5, -OPEN, OPEN, mat('band'), 3.15));
    const s = new T.Shape(); [[0.92, 2.1], [2.05, 0.35], [2.05, -0.35], [0.92, 0.2]].forEach(([x, y], i) => (i ? s.lineTo(x, y) : s.moveTo(x, y))); const fg = new T.ExtrudeGeometry(s, { depth: finDepth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2 }); fg.translate(0, 0, -finDepth / 2);
    for (let i = 0; i < fins; i++) { const f = mesh(fg, mat('fin')); f.rotation.y = -Math.PI / 2 + (i * TAU) / fins; (i === 0 ? front : lower).add(f); }           // fin 0 points at the camera and leaves with the panel
    const bell = (r0, r1, h, y) => lathe([[r0, y], [r0 * 1.05, y - h * 0.2], [lerp(r0, r1, 0.62), y - h * 0.6], [r1, y - h]], mat('bell')); lower.add(bell(0.42, 0.82, 0.75, 0.02));
    const tank = (r, y0, y1, name) => { const q = 0.28, p = [[0, y0], [r * 0.6, y0 + q * 0.2], [r * 0.92, y0 + q * 0.6], [r, y0 + q], [r, y1 - q], [r * 0.92, y1 - q * 0.6], [r * 0.6, y1 - q * 0.2], [0, y1]], m = lathe(p, mat(name)); return m; };
    const lox = new T.Group(), fuel = new T.Group(); lox.position.y = 3.05; fuel.position.y = 0.45; lox.add(tank(0.7, 0, 1.7, 'lox')); fuel.add(tank(0.7, 0, 2.35, 'fuel')); inside.add(lox, fuel, tank(0.76, 3.0, 4.8, 'tank'), tank(0.76, 0.4, 2.85, 'tank')); inside.children.slice(2).forEach((m) => { m.renderOrder = 2; m.castShadow = false; });
    upper.add(R3.cyl(1.01, 1.01, 0.5, n, mat('inter'), 0, 5.25, 0), R3.cyl(1, 1, 2.1, n, mat('upper'), 0, 6.55, 0), lathe([[1, 7.6], [0.97, 8.1], [0.86, 8.65], [0.68, 9.1], [0.42, 9.6], [0.2, 9.86], [0.001, 10]], mat('nose')));
    const rim = mesh(new T.TorusGeometry(0.46, 0.1, Math.max(5, n >> 2), Math.max(8, n >> 1)), mat('rim'), 0, 6.7, 0.98), glass = mesh(new T.SphereGeometry(0.44, Math.max(8, n >> 1), Math.max(6, n >> 2)), mat('window'), 0, 6.7, 0.93); glass.scale.z = 0.3; upper.add(rim, glass);
    const bell2 = bell(0.34, 0.56, 0.65, 5.02); upper.add(bell2);
    const flame = (r, len, y) => { const g = new T.Group(), one = (w, l, m) => { const q = mesh(new T.LatheGeometry([[w * 0.75, 0], [w * 1.08, -l * 0.16], [w * 0.9, -l * 0.42], [w * 0.45, -l * 0.75], [0.001, -l]].map(([x, yy]) => new T.Vector2(x, yy)), flameSeg), m); q.castShadow = q.receiveShadow = false; return q; }; g.add(one(r, len, mat('flame')), one(r * 0.55, len * 0.6, mat('core'))); g.position.y = y; return g; };
    const f1 = flame(0.85, 5, -0.66), f2 = flame(0.55, 3.4, 4.42); lower.add(f1); upper.add(f2); body.position.y = -5;
    return { group, body, lower, upper, front, lox, fuel, inside, bell2, f1, f2 };
  };
  /** put a hero into the state the clock asks for (tanks, engines, separation) */
  R3.pose = (r, k) => {
    const cut = k.i === 1 ? seg(k.u, 0.05, 0.6, 'io') : 0, f = (m, p, w = 1) => { if (!m) return; m.visible = p > 0.02; const j = 1 + 0.12 * Math.sin(k.fl * 9); m.scale.set(w * (0.75 + 0.25 * p) * (1 + 0.06 * Math.sin(k.fl * 13)), Math.max(0.01, p * j), w * (0.75 + 0.25 * p)); };
    if (r.front) { r.front.visible = cut < 0.999; r.front.position.set(cut * 3.4, cut * 0.4, cut * 1.6); r.front.rotation.y = cut * 1.5; }
    if (r.inside) r.inside.visible = k.i === 1 || r.alwaysInside; const lv = Math.max(0.001, k.i === 1 ? k.fill : 1); for (const m of [r.lox, r.fuel]) if (m) { m.scale.y = lv; m.visible = lv > 0.004; }
    f(r.f1, k.ign); f(r.f2, k.eng2); if (r.bell2) r.bell2.visible = k.sep > 0; r.lower.visible = k.i < 5;
    const d = k.i === 4 ? Math.max(0, k.u - 1.2) : 0, e = E.out2(clamp(d / 0.7)) * 0.9 + d * d * 0.42; r.lower.position.set(-d * d * 0.18, -e, d * 0.15); r.lower.rotation.set(0, 0, d * d * 0.16); r.upper.position.set(0, seg(k.u, 2.0, 4, 'in2') * (k.i === 4 ? 2.4 : 0), 0);
  };

  // ===== the world ==================================================================================================================
  /** default camera per beat: [x, y, z, look x, look y, look z, fov]. The look point sits below the hero so the caption area stays free. */
  R3.CAM = [
    (k) => [7 - k.p * 1.4, 4.6, 29 - 1.6 * E.out2(k.p), 0, 4.5, 0, 34],
    (k) => { const q = seg(k.u, 0, 1.1, 'io'); return [lerp(5.6, 2.2, q), lerp(4.6, 5.2, q), lerp(27.4, 16.5, q), 0, lerp(4.5, 2.9, q), 0, 34]; },
    (k) => [4.5, 2.2 + k.rise * 5.5, 29 + k.rise * 4, 0, 4.5 + k.rise * 9.5, 0, 36],
    (k) => [0, 0, 36, 0, -1.4, 0, 34],
    (k) => [1.5, 0.5, 30 + k.p * 4, 0, -1.2, 0, 34],
    (k) => [0, 3.6, 24, 0, -1.1, 0, 32],
  ];
  /** default path of the gravity turn, as three control points in the x/y plane */
  R3.ARC = [[-3.5, -8.2], [-3.9, 3.4], [3.5, 4.9]];
  /**
   * o: mat, rocket (options for R3.rocket) or build(R3) → custom hero, res [w, h] of the 3D picture, antialias, shadows, fog [colour, near, far], light(scene, w), pad(group, w), space / sky builders,
   *    back(g, k) and front(g, k) 2D layers, cam: overrides per beat, smoke: { n, geo, mat, color, size }, trail: { mat, n, size } or false, earth: { mat, r, orbit, tilt, spin }, update(w, k), exposure, tone
   */
  R3.make = (o) => {
    const [rw, rh] = o.res || [W, H], renderer = new T.WebGLRenderer({ antialias: o.antialias ?? true, alpha: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); renderer.setPixelRatio(1); renderer.setSize(rw, rh, false); renderer.setClearColor(0, 0);
    if (o.shadows) { renderer.shadowMap.enabled = true; renderer.shadowMap.type = o.shadows === 'hard' ? T.BasicShadowMap : T.PCFSoftShadowMap; } if (o.tone) { renderer.toneMapping = T[o.tone + 'ToneMapping']; renderer.toneMappingExposure = o.exposure ?? 1; }
    const scene = new T.Scene(), camera = new T.PerspectiveCamera(34, W / H, 0.1, 600); if (o.fog) scene.fog = new T.Fog(...o.fog); const w = { o, T, renderer, scene, camera, sets: {}, mat: o.mat };
    for (const s of ['ground', 'sky', 'space', 'earth']) scene.add((w.sets[s] = new T.Group())); o.light?.(scene, w); w.hero = o.build ? o.build(w) : R3.rocket({ mat: o.mat, ...o.rocket }); scene.add(w.hero.group); o.pad?.(w.sets.ground, w); o.sky?.(w.sets.sky, w); o.space?.(w.sets.space, w);
    if (o.smoke !== false) { const s = { n: 46, size: 1.5, ...o.smoke }, m = new T.InstancedMesh(s.geo || new T.IcosahedronGeometry(1, 1), s.mat || o.mat('smoke'), s.n); m.castShadow = m.receiveShadow = !!o.shadows; m.frustumCulled = false; w.smoke = m; w.smokeOpt = s; w.sets.ground.add(m); }
    if (o.trail !== false) { const s = { n: 26, size: 0.16, ...o.trail }, m = new T.InstancedMesh(s.geo || new T.SphereGeometry(1, 8, 6), s.mat || o.mat('trail'), s.n); m.frustumCulled = false; w.trail = m; w.trailOpt = s; scene.add(m); }
    if (o.earth !== false) {
      const e = { r: 2.75, ring: 4.0, tilt: 0.5, lean: 0.3, spin: 0.1, scale: 0.26, seg: 48, lon: -60, ...o.earth }; w.earthOpt = e; w.ball = mesh(e.geo || new T.SphereGeometry(e.r, e.seg, Math.round(e.seg * 0.6)), e.mat || o.mat('earth')); w.ball.castShadow = false; w.sets.earth.add(w.ball);
      w.ring = new T.Group(); w.ring.rotation.set(e.tilt, 0, e.lean); w.sets.earth.add(w.ring); if (e.orbit !== false) { const q = mesh(new T.TorusGeometry(e.ring, e.tube || 0.035, 6, 120), e.orbitMat || o.mat('orbit')); q.rotation.x = Math.PI / 2; q.castShadow = q.receiveShadow = false; w.ring.add(q); w.orbitLine = q; }
    }
    const dummy = new T.Object3D(), v = new T.Vector3(), bob = (k, n) => RS.noise(k.t * 0.6, n);
    /** stand the world up for one moment */
    w.set = (k) => {
      const h = w.hero, i = k.i, c = (o.cam?.[i] || R3.CAM[i])(k, w), ov = o.place?.[i]?.(k, w); w.sets.ground.visible = i < 3; w.sets.sky.visible = i === 3; w.sets.space.visible = i === 4; w.sets.earth.visible = i === 5; R3.pose(h, k);
      const base = o.padTop ?? 1.6; h.group.rotation.set(0, 0, 0); h.group.scale.setScalar(1); h.body.position.y = -5;
      if (i < 3) h.group.position.set(i === 2 ? k.shake[0] * 0.012 : 0, base + 5 + k.rise * 17, 0);
      else if (i === 3) { const A = o.arc || R3.ARC, q = 0.06 + 0.94 * seg(k.u, 0, 4, 'io'), b = RS.bez(A.map(([x, y]) => [x, -y]), q); h.group.position.set(b.x, -b.y, 0); h.group.rotation.z = -b.rot; h.group.scale.setScalar(o.arcScale ?? 0.62); }
      else if (i === 4) { h.group.position.set(-0.6 + k.p * 0.6, 0.9 + bob(k, 2) * 0.15, 0); h.group.rotation.z = -lerp(0.95, 1.12, k.p); h.group.scale.setScalar(0.78); }
      else if (w.earthOpt) { const e = w.earthOpt, a = 3.0 - (e.speed ?? 0.5) * k.u; w.ring.updateMatrixWorld(true); v.set(Math.cos(a) * e.ring, 0, Math.sin(a) * e.ring); w.ring.localToWorld(v); h.group.position.copy(v); h.body.position.y = -7.4; h.group.scale.setScalar(e.scale); dummy.position.set(Math.cos(a - 0.02) * e.ring, 0, Math.sin(a - 0.02) * e.ring); const n = w.ring.localToWorld(dummy.position.clone()).sub(v).normalize(); h.group.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), n); w.ball.rotation.set(0.25, ((e.lon + 90) * -Math.PI) / 180 + k.u * e.spin, 0); w.angle = a; }
      if (ov) { if (ov.pos) h.group.position.set(...ov.pos); if (ov.rot) h.group.rotation.set(...ov.rot); if (ov.scale) h.group.scale.setScalar(ov.scale); }
      if (w.smoke) { const s = w.smokeOpt, u = i === 2 ? k.u - 0.35 : -1, r = RS.rng(5); w.smoke.visible = u > 0; for (let j = 0; j < s.n; j++) { const a = r() * TAU, d = r(), born = r() * 0.8, sz = 0.5 + r() * 0.8, q = clamp((u - born) / 2.8), e = E.out3(q); const R = e * (2 + d * 9); dummy.position.set(Math.cos(a) * R, 0.25 + e * sz * 1.1 + q * d * 1.2, Math.sin(a) * R * 0.75); dummy.rotation.set(a, d * 6 + q, sz); dummy.scale.setScalar(u > born ? Math.max(0.001, s.size * sz * (0.25 + 0.95 * e)) : 0.0001); dummy.updateMatrix(); w.smoke.setMatrixAt(j, dummy.matrix); } w.smoke.instanceMatrix.needsUpdate = true; }
      if (w.trail) { w.trail.visible = i === 3; if (i === 3) { const A = (o.arc || R3.ARC).map(([x, y]) => [x, -y]), q1 = 0.06 + 0.94 * seg(k.u, 0, 4, 'io') - 0.17; for (let j = 0; j < w.trailOpt.n; j++) { const q = (j / w.trailOpt.n) * 0.94, b = RS.bez(A, q); dummy.position.set(b.x, -b.y, -0.2); dummy.rotation.set(0, 0, -b.rot); dummy.scale.setScalar(q < q1 ? w.trailOpt.size : 0.0001); dummy.updateMatrix(); w.trail.setMatrixAt(j, dummy.matrix); } w.trail.instanceMatrix.needsUpdate = true; } }
      const sk = o.shakeAmt ?? 0.02; camera.position.set(c[0] + (k.shake[0] || 0) * sk, c[1] + (k.shake[1] || 0) * sk, c[2]); camera.lookAt(c[3], c[4], c[5]); if (c[7]) camera.rotateZ(c[7]); camera.fov = c[6] || 34; camera.updateProjectionMatrix(); o.update?.(w, k); scene.updateMatrixWorld(); return w;
    };
    /** page coordinates of a world point, or of a point on the hero given in rocket units */
    w.project = (x, y, z) => { v.set(x, y, z).project(camera); return [(v.x * 0.5 + 0.5) * W, (-v.y * 0.5 + 0.5) * H, v.z < 1]; };
    w.onHero = (x, y, z = 0, part = 'body') => { const p = (part === 'body' ? w.hero.body : w.hero[part]).localToWorld(new T.Vector3(x, y, z)); return w.project(p.x, p.y, p.z); };
    w.render = (k) => { w.set(k); renderer.render(scene, camera); return renderer.domElement; };
    /** backdrop, 3D picture, 2D overlay: use this as every scene of a 3D pack */
    w.draw = (g, k) => { const c = w.render(k); o.back?.(g, k, w); g.drawImage(c, 0, 0, W, H); o.front?.(g, k, w); };
    w.scenes = Array(6).fill((g, k) => w.draw(g, k)); return w;
  };

  /** a plain launch pad: slab, mount, gantry tower with arms. mat parts: ground, slab, mount, tower, light */
  R3.pad = (g, { mat, top = 1.6, tower = [-4.2, 13, -1.6], ground = 260, detail = true } = {}) => {
    const add = (...m) => g.add(...m), box = R3.box; if (ground) { const p = mesh(new T.PlaneGeometry(ground, ground), mat('ground')); p.rotation.x = -Math.PI / 2; p.castShadow = false; add(p); }
    add(box(9, 0.5, 8, mat('slab'), 0, 0.25, 0)); for (const [x, z] of [[-1.3, -1.3], [1.3, -1.3], [-1.3, 1.3], [1.3, 1.3]]) add(box(0.5, top - 0.5, 0.5, mat('mount'), x, 0.5 + (top - 0.5) / 2 - 0.12, z)); add(box(3.6, 0.28, 0.4, mat('mount'), 0, top - 0.3, 1.4), box(3.6, 0.28, 0.4, mat('mount'), 0, top - 0.3, -1.4));
    if (tower) { const [x, h, z] = tower, s = 1.1; for (const [a, b] of [[-s, -s], [s, -s], [-s, s], [s, s]]) add(box(0.24, h, 0.24, mat('tower'), x + a, h / 2, z + b)); for (let y = 0.8; y < h; y += 1.7) { add(box(2.4, 0.14, 0.14, mat('tower'), x, y, z + s), box(0.14, 0.14, 2.4, mat('tower'), x + s, y, z)); const d = box(0.12, 2.7, 0.12, mat('tower'), x, y + 0.85, z + s); d.rotation.z = 0.92 * ((y / 1.7) % 2 < 1 ? 1 : -1); if (y + 1.7 < h) add(d); }
      const len = -1.15 - (x + s); if (detail && len > 0.2) for (const y of [4.2, 7.9]) add(box(len, 0.3, 0.5, mat('tower'), x + s + len / 2, y, z * 0.35)); }
  };
})();
