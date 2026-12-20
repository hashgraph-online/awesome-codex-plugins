// game-ui-kit v1.1.1 · game-fx.js — 魔法阵 + 烟花。gameskill.dev 原创，MIT 许可。零依赖 Canvas 2D。
const TAU = Math.PI * 2;

/** 全屏透明叠加画布，自动适配 DPR 与窗口尺寸 */
export function createFxLayer({ parent = document.body, zIndex = 50, maxDpr = 2 } = {}) {
  const c = document.createElement('canvas');
  Object.assign(c.style, { position: 'fixed', inset: '0', width: '100%', height: '100%', pointerEvents: 'none', zIndex });
  parent.appendChild(c); const ctx = c.getContext('2d'); let dpr = 1;
  const resize = () => { dpr = Math.min(maxDpr, devicePixelRatio || 1); c.width = innerWidth * dpr; c.height = innerHeight * dpr; };
  resize(); addEventListener("resize", resize);
  const items = new Set(); let last = performance.now(), raf = 0;
  const loop = now => { const dt = Math.max(0, Math.min(0.1, (now - last) / 1000)); last = now; // rAF time can be older than performance.now() in add()
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, innerWidth, innerHeight);
    for (const it of items) if (it.update(dt, ctx) === false) items.delete(it);
    raf = items.size ? requestAnimationFrame(loop) : 0; };
  return { canvas: c, ctx, get count() { return items.size; },
    add(it) { items.add(it); if (!raf) { last = performance.now(); raf = requestAnimationFrame(loop); } return it; },
    clear() { items.clear(); } };
}

/** 魔法阵：展开 → 旋转常驻 → 收起。返回 { dismiss(), get state } */
export function magicCircle(layer, { x = innerWidth / 2, y = innerHeight / 2, radius = 120, color = '#8fd3ff', glow = '#3a7bff',
  runes = 'ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ', sides = 6, duration = 0, tilt = 0.55, speed = 0.6 } = {}) {
  let t = 0, open = 0, state = 'opening', closeT = 0; const sparks = [];
  const ring = (ctx, r, w, a = 1) => { ctx.globalAlpha = a; ctx.lineWidth = w; ctx.beginPath(); ctx.arc(0, 0, r, 0, TAU); ctx.stroke(); };
  const poly = (ctx, r, n, step) => { ctx.beginPath(); for (let i = 0; i <= n; i++) { const a = (i * step % n) / n * TAU - Math.PI / 2; ctx[i ? 'lineTo' : 'moveTo'](Math.cos(a) * r, Math.sin(a) * r); } ctx.stroke(); };
  const it = { get state() { return state; }, dismiss() { if (state !== 'closing') { state = 'closing'; closeT = 0; } },
    update(dt, ctx) {
      t += dt;
      if (state === 'opening') { open = Math.min(1, open + dt / 0.7); if (open >= 1) state = 'active'; }
      if (state === 'active' && duration && t > duration) it.dismiss();
      if (state === 'closing') { closeT += dt; open = Math.max(0, 1 - closeT / 0.45); if (open <= 0) return false; }
      const e = 1 - Math.pow(1 - open, 3), R = radius * (state === 'closing' ? 1 + (1 - open) * 0.3 : e);
      ctx.save(); ctx.translate(x, y); ctx.scale(1, 1 - tilt * 0.5);
      ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = color; ctx.fillStyle = color; ctx.shadowColor = glow; ctx.shadowBlur = 0;
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, R * 1.2); g.addColorStop(0, glow + '55'); g.addColorStop(1, glow + '00');
      ctx.globalAlpha = e; ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, R * 1.2, 0, TAU); ctx.fill(); ctx.fillStyle = color; ctx.shadowBlur = 18; // glow only on the line work, not the big soft fill
      ctx.save(); ctx.rotate(t * speed); ring(ctx, R, 2.5, e); ring(ctx, R * 0.92, 1, e * 0.8);
      ctx.font = `${Math.max(8, R * 0.09)}px serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.shadowBlur = 0; // glow on 24 glyphs is the most expensive part on phones; the rings carry the glow
      const n = Math.floor(runes.length * e); for (let i = 0; i < n; i++) { const a = i / runes.length * TAU; ctx.save(); ctx.rotate(a); ctx.translate(0, -R * 0.96); ctx.globalAlpha = e * (0.6 + 0.4 * Math.sin(t * 4 + i)); ctx.fillText(runes[i], 0, 0); ctx.restore(); } ctx.shadowBlur = 18;
      ctx.restore();
      ctx.save(); ctx.rotate(-t * speed * 1.6); ctx.globalAlpha = e; ctx.lineWidth = 1.6; poly(ctx, R * 0.78, sides, 2); ring(ctx, R * 0.78, 1, e * 0.7); ctx.restore();
      ctx.save(); ctx.rotate(t * speed * 2.4); ctx.lineWidth = 1.2; poly(ctx, R * 0.45, sides, 1); ring(ctx, R * 0.35, 2, e * (0.7 + 0.3 * Math.sin(t * 6))); ctx.restore();
      if (state === 'active' && sparks.length < 40 && Math.random() < 0.6) { const a = Math.random() * TAU; sparks.push({ x: Math.cos(a) * R * Math.random(), y: Math.sin(a) * R * Math.random(), life: 1 }); }
      ctx.restore();
      ctx.save(); ctx.translate(x, y); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = color;
      for (let i = sparks.length - 1; i >= 0; i--) { const s = sparks[i]; s.life -= dt * 0.9; s.y -= dt * 60; if (s.life <= 0) { sparks.splice(i, 1); continue; }
        ctx.globalAlpha = s.life * e; ctx.fillRect(s.x, s.y * (1 - tilt * 0.5) - (1 - s.life) * 40, 2, 2); }
      ctx.restore();
    } };
  return layer.add(it);
}

/** 烟花：发射弹体升空后炸开。shape: 'peony'|'ring'|'willow'|'heart'。返回 Promise（全部熄灭后 resolve） */
export function firework(layer, { x = innerWidth * (0.2 + Math.random() * 0.6), y = innerHeight * (0.2 + Math.random() * 0.25),
  from = innerHeight + 10, shape = 'peony', colors = ['#ff5a7a', '#ffd166', '#7af0ff', '#b48cff', '#7dff9a'], count = 90, gravity = 120, onBurst } = {}) {
  const lowPerf = (navigator.hardwareConcurrency || 8) <= 4; if (lowPerf) count = Math.round(count * 0.6);
  const parts = []; let shell = { x, y: from, vy: -(from - y) / 0.9 }, burst = false;
  const col = () => colors[Math.random() * colors.length | 0];
  const explode = () => { burst = true; const base = col(); onBurst && onBurst({ x, y });
    for (let i = 0; i < count; i++) { let vx, vy; const a = i / count * TAU;
      if (shape === 'ring') { vx = Math.cos(a) * 160; vy = Math.sin(a) * 160; }
      else if (shape === 'heart') { const hx = 16 * Math.sin(a) ** 3, hy = -(13 * Math.cos(a) - 5 * Math.cos(2 * a) - 2 * Math.cos(3 * a) - Math.cos(4 * a)); vx = hx * 10; vy = hy * 10; }
      else { const s = (shape === 'willow' ? 90 : 60) + Math.random() * 150; const r = Math.random() * TAU; vx = Math.cos(r) * s; vy = Math.sin(r) * s; }
      parts.push({ x, y, vx, vy, life: 1, decay: shape === 'willow' ? 0.35 : 0.7 + Math.random() * 0.4, c: Math.random() < 0.7 ? base : col(), px: x, py: y }); } };
  return new Promise(resolve => layer.add({ update(dt, ctx) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    if (!burst) { const py = shell.y; shell.y += shell.vy * dt; shell.vy *= 0.985; ctx.strokeStyle = '#ffe9b0'; ctx.lineWidth = 2; ctx.globalAlpha = 0.9;
      ctx.beginPath(); ctx.moveTo(shell.x, py + 14); ctx.lineTo(shell.x, shell.y); ctx.stroke(); if (shell.y <= y) explode(); }
    const drag = shape === 'willow' ? 0.96 : 0.975;
    for (let i = parts.length - 1; i >= 0; i--) { const p = parts[i]; p.px = p.x; p.py = p.y; p.vx *= drag; p.vy = p.vy * drag + gravity * dt * (shape === 'willow' ? 0.6 : 1);
      p.x += p.vx * dt; p.y += p.vy * dt; p.life -= p.decay * dt; if (p.life <= 0) { parts.splice(i, 1); continue; }
      ctx.globalAlpha = Math.min(1, p.life * 1.5) * (p.life < 0.3 && Math.random() < 0.4 ? 0.3 : 1); ctx.strokeStyle = p.c; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(p.px, p.py); ctx.lineTo(p.x, p.y); ctx.stroke(); }
    ctx.restore();
    if (burst && !parts.length) { resolve(); return false; } } }));
}

/** 连放：show(layer, n, interval) 用于通关/胜利庆祝 */
export async function fireworkShow(layer, { n = 6, interval = 280, shapes = ['peony', 'ring', 'willow', 'heart'] } = {}) {
  const all = []; for (let i = 0; i < n; i++) { all.push(firework(layer, { shape: shapes[i % shapes.length] })); await new Promise(r => setTimeout(r, interval)); }
  return Promise.all(all);
}
