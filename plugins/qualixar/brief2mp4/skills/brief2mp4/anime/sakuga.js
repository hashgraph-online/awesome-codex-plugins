/* sakuga.js: deterministic 24 fps anime timing and Canvas 2D sakuga VFX primitives for brief2mp4.
 * Pure functions of time (t) and explicit seeds: zero Math.random(), zero wall clock.
 * Works in browser (window.B2MAnime) and Node (module.exports).
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.B2MAnime = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var TAU = Math.PI * 2;
  var DEFAULT_HIT = { startFrame: 0, windup: 8, smear: 1, impact: 2, freeze: 6, settle: 17 };

  function clamp(v, lo, hi) {
    lo = lo === undefined ? 0 : lo;
    hi = hi === undefined ? 1 : hi;
    return v < lo ? lo : v > hi ? hi : v;
  }

  function lerp(a, b, k) { return a + (b - a) * k; }

  function hash(a, b, c) {
    var h = (Math.imul((a | 0) ^ 0x9e3779b9, 0x85ebca6b) ^
             Math.imul(((b || 0) | 0) ^ 0xc2b2ae35, 0x27d4eb2f) ^
             Math.imul(((c || 0) | 0) ^ 0x165667b1, 0x1b873593)) >>> 0;
    h = Math.imul(h ^ (h >>> 15), 0x735a2d97) >>> 0;
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }

  function seedRng(seed) {
    var s = (seed | 0) || 1;
    return function () {
      s = (s + 0x6d2b79f5) | 0;
      var t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function frameAt(t, fps) {
    return Math.max(0, Math.floor(t * (fps || 24) + 1e-6));
  }

  function heldFrame(t, drawingsPerSec, fps) {
    var rate = fps || 24;
    var hold = Math.max(1, Math.round(rate / (drawingsPerSec || 12)));
    var f = frameAt(t, rate);
    var drawing = Math.floor(f / hold);
    return { frame: f, drawing: drawing, hold: hold, time: (drawing * hold) / rate };
  }

  function onTwos(t, fps) { return heldFrame(t, (fps || 24) / 2, fps || 24); }
  function onThrees(t, fps) { return heldFrame(t, (fps || 24) / 3, fps || 24); }

  function hitPhase(frame, spec) {
    var s = Object.assign({}, DEFAULT_HIT, spec || {});
    var rel = frame - s.startFrame;
    if (rel < 0) return { phase: 'before', p: 0, relFrame: rel };
    var wEnd = s.windup, smEnd = wEnd + s.smear, imEnd = smEnd + s.impact;
    var frEnd = imEnd + s.freeze, seEnd = frEnd + s.settle;
    if (rel < wEnd) return { phase: 'windup', p: rel / Math.max(1, s.windup), relFrame: rel };
    if (rel < smEnd) return { phase: 'smear', p: (rel - wEnd) / Math.max(1, s.smear), relFrame: rel };
    if (rel < imEnd) return { phase: 'impact', p: (rel - smEnd) / Math.max(1, s.impact), relFrame: rel };
    if (rel < frEnd) return { phase: 'freeze', p: (rel - imEnd) / Math.max(1, s.freeze), relFrame: rel };
    if (rel < seEnd) return { phase: 'settle', p: (rel - frEnd) / Math.max(1, s.settle), relFrame: rel };
    return { phase: 'after', p: 1, relFrame: rel };
  }

  function hitTotalFrames(spec) {
    var s = Object.assign({}, DEFAULT_HIT, spec || {});
    return s.windup + s.smear + s.impact + s.freeze + s.settle;
  }

  function cameraShake(t, startFrame, durationFrames, ampPx, fps, seed) {
    var rel = frameAt(t, fps || 24) - startFrame;
    if (rel < 0 || rel >= durationFrames) return [0, 0];
    var amp = (ampPx || 8) * (0.45 + 0.55 * (1 - rel / Math.max(1, durationFrames)));
    var a = hash(rel, seed || 17, 1) * TAU;
    var mag = (0.55 + 0.45 * hash(rel, seed || 17, 2)) * amp;
    return [Math.round(Math.cos(a) * mag * 10) / 10, Math.round(Math.sin(a) * mag * 10) / 10];
  }

  function drawImpactFrame(ctx, W, H, opts) {
    var o = Object.assign({
      cx: W * 0.5, cy: H * 0.5, invert: false, bg: '#ffffff', ink: '#0d0d10',
      rays: 38, innerR: 75, outerR: Math.hypot(W, H), seed: 11
    }, opts || {});
    var fillBg = o.invert ? o.ink : o.bg, fillFg = o.invert ? o.bg : o.ink;
    var rng = seedRng(o.seed);

    ctx.save();
    ctx.fillStyle = fillBg;
    ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = fillFg;
    for (var i = 0; i < o.rays; i++) {
      var a = (i / o.rays) * TAU + (rng() - 0.5) * (TAU / o.rays) * 0.65;
      var w = 0.015 + rng() * 0.055;
      var r0 = o.innerR * (0.55 + rng() * 0.9), r1 = o.outerR * (0.85 + rng() * 0.25);
      ctx.beginPath();
      ctx.moveTo(o.cx + Math.cos(a) * r0, o.cy + Math.sin(a) * r0);
      ctx.lineTo(o.cx + Math.cos(a - w) * r1, o.cy + Math.sin(a - w) * r1);
      ctx.lineTo(o.cx + Math.cos(a + w) * r1, o.cy + Math.sin(a + w) * r1);
      ctx.closePath();
      ctx.fill();
    }
    ctx.beginPath();
    for (var k = 0; k < 32; k++) {
      var ang = (k / 32) * TAU;
      var rad = (k % 2 === 0 ? o.innerR * 1.45 : o.innerR * 0.55) * (0.85 + rng() * 0.3);
      var px = o.cx + Math.cos(ang) * rad, py = o.cy + Math.sin(ang) * rad;
      if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = fillBg; ctx.fill();
    ctx.lineWidth = 7; ctx.strokeStyle = fillFg; ctx.stroke();
    ctx.restore();
  }

  function drawSpeedLines(ctx, cx, cy, opts) {
    var o = Object.assign({
      count: 68, rx: 280, ry: 180, outer: 1200, color: '#111116', alpha: 0.85, weight: 4, seed: 3
    }, opts || {});
    var rng = seedRng(o.seed);
    ctx.save();
    ctx.fillStyle = o.color;
    ctx.globalAlpha = o.alpha;
    for (var i = 0; i < o.count; i++) {
      var a = (i / o.count) * TAU + (rng() - 0.5) * 0.08;
      var rIn = 0.78 + rng() * 0.45;
      var spread = (0.004 + rng() * 0.011) * (o.weight / 4);
      var rOut = o.outer * (0.9 + rng() * 0.2);
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(a) * o.rx * rIn, cy + Math.sin(a) * o.ry * rIn);
      ctx.lineTo(cx + Math.cos(a - spread) * rOut, cy + Math.sin(a - spread) * rOut);
      ctx.lineTo(cx + Math.cos(a + spread) * rOut, cy + Math.sin(a + spread) * rOut);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  function drawSmearArc(ctx, cx, cy, opts) {
    var o = Object.assign({
      radius: 220, startAngle: -2.2, endAngle: 0.4, thickness: 68,
      color: '#fff6e6', accent: '#ff6a2b', ink: '#1a1523', streaks: 4, seed: 5
    }, opts || {});
    var rng = seedRng(o.seed), steps = 20;
    ctx.save();
    function trace(rOff, scale) {
      ctx.beginPath();
      for (var i = 0; i <= steps; i++) {
        var u = i / steps, a = lerp(o.startAngle, o.endAngle, u);
        var r = o.radius + rOff + Math.sin(u * Math.PI) * o.thickness * scale * (0.35 + 0.65 * u) * 0.5;
        var x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      for (var j = steps; j >= 0; j--) {
        var u2 = j / steps, a2 = lerp(o.startAngle, o.endAngle, u2);
        var r2 = o.radius + rOff - Math.sin(u2 * Math.PI) * o.thickness * scale * (0.35 + 0.65 * u2) * 0.5;
        ctx.lineTo(cx + Math.cos(a2) * r2, cy + Math.sin(a2) * r2);
      }
      ctx.closePath();
    }
    trace(0, 1.0); ctx.fillStyle = o.accent; ctx.fill();
    ctx.lineWidth = 5; ctx.strokeStyle = o.ink; ctx.stroke();
    trace(o.thickness * 0.1, 0.55); ctx.fillStyle = o.color; ctx.fill();
    ctx.strokeStyle = o.ink; ctx.lineWidth = 2.5;
    for (var s = 0; s < o.streaks; s++) {
      var rS = o.radius + (rng() - 0.5) * o.thickness * 0.85;
      ctx.beginPath();
      ctx.arc(cx, cy, rS, lerp(o.startAngle, o.endAngle, 0.1 + rng() * 0.25), lerp(o.startAngle, o.endAngle, 0.65 + rng() * 0.35));
      ctx.stroke();
    }
    ctx.restore();
  }

  function drawGroundSlam(ctx, cx, cy, p, opts) {
    var k = clamp(p, 0, 1);
    if (k <= 0) return;
    var o = Object.assign({
      spread: 320, plumes: 10, debris: 14, smokeBase: '#e8e2d8', smokeShadow: '#9b96a6',
      debrisBase: '#5b5668', debrisShadow: '#2c2938', ink: '#171421', seed: 19
    }, opts || {});
    var rng = seedRng(o.seed), ease = 1 - Math.pow(1 - k, 3);
    ctx.save();
    ctx.globalAlpha = k > 0.72 ? clamp(1 - (k - 0.72) / 0.28, 0, 1) : 1;
    for (var i = 0; i < o.plumes; i++) {
      var side = i % 2 === 0 ? -1 : 1;
      var px = cx + (0.18 + rng() * 0.82) * o.spread * ease * side;
      var py = cy - (24 + rng() * 95) * ease;
      var rad = (24 + rng() * 46) * (0.45 + 0.75 * ease) * (1 - 0.35 * k);
      ctx.beginPath(); ctx.arc(px, py, rad, 0, TAU); ctx.fillStyle = o.smokeBase; ctx.fill();
      ctx.save(); ctx.clip(); ctx.fillStyle = o.smokeShadow;
      ctx.beginPath(); ctx.arc(px + rad * 0.28, py + rad * 0.36, rad * 0.95, 0, TAU); ctx.fill();
      ctx.restore();
      ctx.lineWidth = 3.5; ctx.strokeStyle = o.ink;
      ctx.beginPath(); ctx.arc(px, py, rad, 0, TAU); ctx.stroke();
    }
    for (var d = 0; d < o.debris; d++) {
      var ang = -Math.PI * (0.12 + rng() * 0.76), spd = 160 + rng() * 340, sz = 7 + rng() * 14;
      ctx.save();
      ctx.translate(cx + Math.cos(ang) * spd * k, cy + Math.sin(ang) * spd * k + 340 * k * k);
      ctx.rotate(rng() * TAU + k * (rng() > 0.5 ? 5 : -5));
      ctx.fillStyle = o.debrisBase; ctx.fillRect(-sz, -sz * 0.7, sz * 2, sz * 1.4);
      ctx.fillStyle = o.debrisShadow; ctx.fillRect(-sz, 0, sz * 2, sz * 0.7);
      ctx.lineWidth = 2.5; ctx.strokeStyle = o.ink; ctx.strokeRect(-sz, -sz * 0.7, sz * 2, sz * 1.4);
      ctx.restore();
    }
    ctx.restore();
  }

  function drawWindRibbon(ctx, pts, p, opts) {
    if (!pts || pts.length < 2) return;
    var k = clamp(p, 0, 1);
    var o = Object.assign({ width: 14, color: '#f5f2eb', ink: '#1b1824', alpha: 0.85 }, opts || {});
    ctx.save();
    ctx.globalAlpha = o.alpha * Math.sin(k * Math.PI);
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (var i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.strokeStyle = o.ink; ctx.lineWidth = o.width + 5; ctx.stroke();
    ctx.strokeStyle = o.color; ctx.lineWidth = o.width; ctx.stroke();
    ctx.restore();
  }

  function drawSlash(ctx, x0, y0, x1, y1, p, opts) {
    var k = clamp(p, 0, 1);
    if (k <= 0 || k >= 1) return;
    var o = Object.assign({ width: 34, core: '#ffffff', edge: '#ff4e2a', ink: '#14111b' }, opts || {});
    var mx = (x0 + x1) * 0.5, my = (y0 + y1) * 0.5;
    var dx = x1 - x0, dy = y1 - y0, len = Math.hypot(dx, dy) || 1;
    var nx = -dy / len, ny = dx / len, hw = o.width * Math.sin(k * Math.PI) * 0.5;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx + nx * hw, my + ny * hw, x1, y1);
    ctx.quadraticCurveTo(mx - nx * hw, my - ny * hw, x0, y0); ctx.closePath();
    ctx.fillStyle = o.edge; ctx.fill(); ctx.lineWidth = 3.5; ctx.strokeStyle = o.ink; ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(x0, y0); ctx.quadraticCurveTo(mx + nx * hw * 0.45, my + ny * hw * 0.45, x1, y1);
    ctx.quadraticCurveTo(mx - nx * hw * 0.45, my - ny * hw * 0.45, x0, y0); ctx.closePath();
    ctx.fillStyle = o.core; ctx.fill();
    ctx.restore();
  }

  return {
    DEFAULT_HIT: DEFAULT_HIT, clamp: clamp, lerp: lerp, hash: hash, seedRng: seedRng,
    frameAt: frameAt, heldFrame: heldFrame, onTwos: onTwos, onThrees: onThrees,
    hitPhase: hitPhase, hitTotalFrames: hitTotalFrames, cameraShake: cameraShake,
    drawImpactFrame: drawImpactFrame, drawSpeedLines: drawSpeedLines, drawSmearArc: drawSmearArc,
    drawGroundSlam: drawGroundSlam, drawWindRibbon: drawWindRibbon, drawSlash: drawSlash
  };
});
