const assert = require("node:assert/strict");
const { pose, rank, ink, seam } = require("./motion.js");
for (const [w, h, n] of [
  [1440, 720, 24],
  [390, 540, 12],
  [844, 310, 12],
]) {
  const frame = (p) => Array.from({ length: n }, (_, i) => pose(i, n, p, w, h));
  const ref = frame(0.36);
  frame(0.88);
  assert.deepEqual(frame(0.36), ref);
  let prev = frame(0);
  for (let s = 1; s <= 500; s++) {
    const now = frame(s / 500);
    now.forEach((a, i) => {
      assert(Object.values(a).every(Number.isFinite));
      assert.equal(a.id, i);
      assert(Math.abs(a.ry - prev[i].ry) < 0.12);
      assert(
        Math.hypot(...["x", "y", "z"].map((k) => a[k] - prev[i][k])) <
          0.045 * Math.max(w, h),
      );
    });
    prev = now;
  }
  assert(frame(0.45).some((a) => Math.abs(Math.cos(a.ry)) < 0.26));
  for (const a of frame(1)) {
    assert(Math.abs(a.x) + a.width / 2 <= w / 2);
    assert(Math.abs(a.y) + a.width * 0.65 <= h / 2);
    assert(Math.abs(a.z) + Math.abs(a.ry) < 1e-8);
  }
}
assert.equal(
  new Set(Array.from({ length: 64 }, (_, i) => rank(i % 8, i >> 3))).size,
  64,
);
for (let x = 0; x < 68; x++)
  for (let y = 0; y < 39; y++) {
    const on = (p) => ink(x, y, 68, 39, p);
    assert(!on(0) && on(1));
    let lit = false;
    for (let s = 0; s <= 64; s++) {
      const v = on(s / 64);
      assert(!lit || v);
      lit = v;
    }
  }
assert.equal(seam(0.5).cover, 1);
assert.deepEqual(
  [0, 0.5, 0.6, 0.49, 1].map((p) => seam(p).side),
  [0, 1, 1, 0, 1],
);
console.log("PASS poses, continuity, bounds, ordered coverage, reversible cut");
const { particle } = require("./motion.js");
for (let i = 0; i < 2304; i++) {
  const at = (p) => particle(i, p);
  assert.equal(at(0).t, 0);
  assert.equal(at(1).t, 1);
  assert.equal(at(0.5).sat, 0);
  for (const p of [0, 0.2, 0.44, 0.66, 0.88, 1]) {
    const a = at(p);
    assert(Math.max(Math.abs(a.x), Math.abs(a.y)) < 0.7);
    at(1 - p);
    assert.deepEqual(a, at(p));
  }
}
console.log("PASS 2304 particles, channel separation and seek");
const { score, amplitude, groove, beat } = require("./motion.js");
assert.equal(score.length * beat, 2.8);
for (let i = 0; i < score.length; i++) {
  assert.equal(amplitude(i / score.length), 0);
  for (let j = 0; j <= 100; j++) {
    const p = j / 100,
      u = (i + 0.3) / score.length,
      a = groove(u, p, 390, 570);
    assert.equal(a.note, i);
    assert(a.x >= 0 && a.x <= 390 && a.y >= 0 && a.y <= 570);
    assert.deepEqual(a, groove(u, p, 390, 570));
  }
}
console.log("PASS invariant notes, envelopes and groove positions");
