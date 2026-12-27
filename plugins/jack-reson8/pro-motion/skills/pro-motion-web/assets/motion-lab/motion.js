// Independent studies. Units: CSS pixels, radians, progress 0..1.
function motionKit() {
  const clamp = (x) => Math.min(1, Math.max(0, x));
  function ease(x, a = 0, b = 1) {
    const u = clamp((x - a) / (b - a));
    return u * u * (3 - 2 * u);
  }
  const mix = (a, b, t) => a + (b - a) * t;
  const tau = 2 * Math.PI;
  // CSS transforms are translate3d, rotateX, rotateY, rotateZ (rightmost acts first).
  function pose(i, n, p, w, h, clearance = true) {
    const lane = i / (n - 1),
      col = w < h ? 3 : 6,
      rows = Math.ceil(n / col);
    const fit = Math.min(w / col, h / (rows * 1.34)) * 0.86;
    const r = Math.min(w * 0.32, h * 0.25),
      tilt = -0.44;
    const seed = i * 2.39996;
    const arrive = ease(p, 0.015 + 0.19 * lane, 0.255 + 0.19 * lane);
    const leave = 0.46 + 0.31 * lane,
      end = leave + 0.22;
    const push = clearance ? ease(p, leave, leave + 0.075) : 0;
    const fly = ease(p, leave + (clearance ? 0.075 : 0), end);
    const theta = (tau * i) / n + 1.48 * ease(p, 0, 0.84);
    const radius = r * (1 + 0.49 * push);
    const arc = Math.sin(Math.PI * fly);
    const path = (a, b, c) => mix(mix(a, b, arrive), c, fly);
    // Unwrap around the intended exit angle so no frame crosses a ±π branch.
    const exit = (tau * i) / n + 1.48 * ease(leave, 0, 0.84);
    const yaw = theta - Math.round(exit / tau) * tau;
    return {
      id: i,
      x: path(
        0.34 * w * Math.sin(seed),
        radius * Math.cos(theta),
        ((i % col) - (col - 1) / 2) * fit,
      ),
      y:
        path(
          0.32 * h * Math.cos(seed),
          radius * Math.sin(theta) * Math.sin(tilt),
          (Math.floor(i / col) - (rows - 1) / 2) * fit * 1.34,
        ) -
        arc * r * (i < col ? 0.09 : 0.32),
      z:
        path(
          r * 0.54 * Math.sin(2 * seed),
          -radius * Math.sin(theta) * Math.cos(tilt),
          0,
        ) +
        arc * r * 0.56,
      rx: path(0.32 * Math.cos(seed), tilt, 0),
      ry: path(0.65 * Math.sin(seed), yaw, 0),
      rz: path(0.5 * Math.sin(3 * seed), 0, 0),
      width: path(0.49 * fit, r * 0.52, fit * 0.93),
    };
  }
  // Interleaved ranks generated recursively. Endpoints are exact even with rough edges.
  function rank(x, y, order = 8) {
    let k = 0;
    for (let scale = 1; scale < order; scale *= 2) {
      const a = (x / scale) & 1,
        b = (y / scale) & 1;
      k = 4 * k + 2 * (a ^ b) + b;
    }
    return (k + 0.5) / (order * order);
  }
  function ink(x, y, cols, rows, p) {
    const u = x / cols,
      v = (y + 0.5) / rows;
    const edge =
      1.54 * clamp(p) -
      0.27 +
      0.085 * Math.sin(u * 10 + v * 3) +
      0.044 * Math.cos(u * 26 - v * 9);
    return (edge - v) / 0.27 + 0.5 > rank(x, y);
  }
  // Callback consumers should derive the visible side, never toggle on every frame.
  function seam(p) {
    const t = ease(p, 0.12, 0.88);
    return {
      side: p >= 0.5 ? 1 : 0,
      cover: 1 - Math.abs(2 * t - 1),
      offset: Math.sin(2 * Math.PI * t) * 0.07,
    };
  }
  function particle(i, p) {
    const u = ((i % 48) + 0.5) / 48 - 0.5,
      v = (Math.floor(i / 48) + 0.5) / 48 - 0.5;
    const seed = Math.sin(i * 315.74),
      angle = i * 2.39996;
    const t = ease(p - 0.04 * seed, 0.31, 0.79),
      loose = ease(p, 0.14, 0.33) * (1 - t) * 0.052;
    const x =
      (u + seed * loose) * (1 - t) + t * Math.cos(angle) * (0.48 + v * 0.34);
    const y =
      (v + Math.cos(i) * loose) * (1 - t) +
      t * Math.sin(angle) * (0.48 + v * 0.34);
    const sat = 1 - ease(p, 0.04, 0.26) + ease(p, 0.75, 0.99);
    return { x, y, t, sat, seed };
  }

  // The score drives both the synthesizer and the radial engraving.
  const score = [220, 329.63, 440, 392, 293.66, 329.63, 246.94, 220],
    beat = 0.35;
  function amplitude(u) {
    const local = (u * score.length) % 1;
    return (
      Math.min(1, local * 12) *
      Math.exp(-3.3 * local) *
      (1 - ease(local, 0.8, 1))
    );
  }
  function groove(u, p, w, h) {
    const k = ease(p, 0.08, 0.84),
      radius = Math.min(w, h) * 0.41;
    const angle = tau * (u * 5.5 - 0.25);
    const v = amplitude(u) * (0.65 + 0.35 * Math.sin(1679 * u));
    const r = radius * (0.96 - 0.64 * u);
    const width = (1 - k) * 0.25 * Math.min(w, h) + k * radius * 0.052;
    return {
      x: w / 2 + mix((u - 0.5) * w * 0.86, r * Math.cos(angle), k),
      y: h / 2 + k * r * Math.sin(angle),
      dx: Math.cos(angle) * k * width * v,
      dy: mix(1, Math.sin(angle), k) * width * v,
      note: Math.min(score.length - 1, Math.floor(u * score.length)),
    };
  }
  return {
    pose,
    rank,
    ink,
    seam,
    ease,
    clamp,
    particle,
    score,
    beat,
    amplitude,
    groove,
  };
}
if (typeof module !== "undefined") module.exports = motionKit();
