// hit-juice v1.0.1 — gameskill.dev 原创，MIT 许可。零依赖，适用于 Canvas2D / DOM / 任意引擎的 2D 游戏。
// 提供：创伤值屏幕震动、命中停顿、闪白、伤害数字、受击闪烁、挤压拉伸、击退、命中粒子、手机震动。
export function createJuice(opts = {}) {
  const o = Object.assign({
    maxShake: 18,        // 最大位移（px）
    maxAngle: 0.05,      // 最大旋转（弧度）
    shakeDecay: 1.6,     // 每秒创伤衰减
    reducedMotion: typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches,
    haptics: true,
    maxParticles: 600,
    maxNumbers: 40,
  }, opts);
  const low = typeof navigator !== 'undefined' && ((navigator.hardwareConcurrency || 8) <= 4 ||
    (typeof matchMedia === 'function' && matchMedia('(pointer:coarse)').matches));
  if (opts.maxParticles == null && low) o.maxParticles = 300;

  let trauma = 0, t = 0, stopLeft = 0, flashA = 0, flashColor = '#fff';
  const particles = [], numbers = [], tweens = [];
  // 平滑噪声（比 Math.random 抖动更自然）
  const noise = (s) => Math.sin(s * 1.7) * 0.5 + Math.sin(s * 3.1 + 1.3) * 0.3 + Math.sin(s * 7.3 + 2.1) * 0.2;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  const api = {
    options: o,
    /** 加震动。amount 0–1（0.3 轻击，0.6 重击，1 大招） */
    shake(amount = 0.3) { trauma = clamp(trauma + amount, 0, 1); return api; },
    /** 命中停顿（毫秒）。期间 step() 返回的 dt 为 0 */
    hitStop(ms = 80) { stopLeft = Math.max(stopLeft, ms / 1000); return api; },
    /** 全屏闪色 */
    flash(color = '#fff', alpha = 0.6) { flashColor = color; flashA = Math.max(flashA, alpha); return api; },
    vibrate(pattern = 30) { if (o.haptics && typeof navigator !== 'undefined' && navigator.vibrate) try { navigator.vibrate(pattern); } catch (e) {} return api; },
    /** 飘字 */
    number(x, y, text, { color = '#fff', crit = false, size = 22 } = {}) {
      if (numbers.length >= o.maxNumbers) numbers.shift();
      numbers.push({ x, y, text: String(text), color, crit, size: crit ? size * 1.5 : size, life: 0, max: crit ? 1.1 : 0.8, vx: (Math.random() - 0.5) * 40 });
      return api;
    },
    /** 命中火花 */
    burst(x, y, { count = 14, color = '#ffd36b', speed = 260, spread = Math.PI * 2, angle = 0, size = 3, gravity = 600, life = 0.45 } = {}) {
      for (let i = 0; i < count; i++) {
        if (particles.length >= o.maxParticles) particles.shift();
        const a = angle + (Math.random() - 0.5) * spread, v = speed * (0.4 + Math.random() * 0.8);
        particles.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 0, max: life * (0.6 + Math.random() * 0.6), size, color, gravity });
      }
      return api;
    },
    /** 给实体加受击状态：闪白 + 挤压 + 击退。entity 需有 x,y；会写入 entity.juice */
    hurt(entity, { dirX = 1, knock = 220, flashMs = 90 } = {}) {
      const j = entity.juice || (entity.juice = { flash: 0, sx: 1, sy: 1, kx: 0 });
      j.flash = flashMs / 1000; j.sx = 1.25; j.sy = 0.78; j.kx = dirX * knock;
      return api;
    },
    /** 一键预设：light / heavy / crit / kill */
    hit(x, y, kind = 'light', { entity, dirX = 1, damage } = {}) {
      const P = {
        light: { s: 0.22, stop: 0, fl: 0, n: 8, vib: 15 },
        heavy: { s: 0.45, stop: 70, fl: 0.15, n: 16, vib: 35 },
        crit:  { s: 0.6, stop: 110, fl: 0.35, n: 26, vib: [40, 30, 40] },
        kill:  { s: 0.85, stop: 160, fl: 0.5, n: 40, vib: [60, 40, 80] },
      }[kind] || {};
      api.shake(P.s).burst(x, y, { count: P.n, angle: dirX > 0 ? 0 : Math.PI, spread: kind === 'kill' ? Math.PI * 2 : Math.PI * 0.9 }).vibrate(P.vib);
      if (P.stop) api.hitStop(P.stop);
      if (P.fl) api.flash(kind === 'kill' ? '#fff' : '#ffe3b0', P.fl);
      if (entity) api.hurt(entity, { dirX, knock: 120 + P.s * 300 });
      if (damage != null) api.number(x, y - 20, damage, { crit: kind === 'crit' || kind === 'kill', color: kind === 'crit' ? '#ffd23f' : '#fff' });
      return api;
    },
    /** 每帧调用一次，传入真实 dt（秒），返回应用于游戏逻辑的 dt（命中停顿时为 0） */
    step(dt) {
      dt = Math.max(0, Math.min(dt, 0.1)); t += dt; // a negative dt (rAF time before the last performance.now()) would run effects backwards
      trauma = Math.max(0, trauma - o.shakeDecay * dt);
      flashA = Math.max(0, flashA - dt * 4);
      for (let i = particles.length - 1; i >= 0; i--) { const p = particles[i]; p.life += dt; if (p.life >= p.max) { particles.splice(i, 1); continue; } p.vy += p.gravity * dt; p.vx *= 1 - 3 * dt; p.x += p.vx * dt; p.y += p.vy * dt; }
      for (let i = numbers.length - 1; i >= 0; i--) { const n = numbers[i]; n.life += dt; if (n.life >= n.max) numbers.splice(i, 1); else n.x += n.vx * dt; }
      if (stopLeft > 0) { stopLeft -= dt; return 0; }
      return dt;
    },
    /** 更新实体的受击状态（在游戏逻辑 dt 下调用） */
    stepEntity(e, dt) {
      const j = e.juice; if (!j) return;
      j.flash = Math.max(0, j.flash - dt);
      const k = 1 - Math.exp(-14 * dt); j.sx += (1 - j.sx) * k; j.sy += (1 - j.sy) * k;
      e.x += j.kx * dt; j.kx *= Math.exp(-10 * dt);
    },
    /** 当前震屏偏移 {x,y,angle}；reducedMotion 时为 0 */
    offset() {
      if (o.reducedMotion) return { x: 0, y: 0, angle: 0 };
      const s = trauma * trauma;
      return { x: o.maxShake * s * noise(t * 40), y: o.maxShake * s * noise(t * 40 + 100), angle: o.maxAngle * s * noise(t * 40 + 200) };
    },
    /** Canvas2D：在绘制世界前调用，之后需 ctx.restore() */
    applyCamera(ctx, w, h) {
      const s = api.offset(); ctx.save(); ctx.translate(w / 2 + s.x, h / 2 + s.y); ctx.rotate(s.angle); ctx.translate(-w / 2, -h / 2);
    },
    /** DOM：给元素加 transform 震动 */
    applyElement(el) { const s = api.offset(); el.style.transform = `translate(${s.x}px,${s.y}px) rotate(${s.angle}rad)`; },
    /** Canvas2D：绘制粒子与飘字（世界坐标，在 applyCamera 内调用） */
    drawFx(ctx) {
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      for (const p of particles) { const a = 1 - p.life / p.max; ctx.globalAlpha = a; ctx.fillStyle = p.color; const s = p.size * (0.5 + a); ctx.fillRect(p.x - s / 2, p.y - s / 2, s, s); }
      ctx.restore(); ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      for (const n of numbers) {
        const k = n.life / n.max, pop = k < 0.15 ? 1 + (1 - k / 0.15) * 0.6 : 1;
        ctx.globalAlpha = k > 0.7 ? 1 - (k - 0.7) / 0.3 : 1;
        ctx.font = `900 ${n.size * pop}px system-ui,sans-serif`; ctx.lineWidth = 4; ctx.strokeStyle = '#000a';
        const y = n.y - 50 * Math.sqrt(k); ctx.strokeText(n.text, n.x, y); ctx.fillStyle = n.color; ctx.fillText(n.text, n.x, y);
      }
      ctx.restore();
    },
    /** Canvas2D：屏幕空间闪色（在 restore 后调用） */
    drawOverlay(ctx, w, h) { if (flashA > 0.01) { ctx.save(); ctx.globalAlpha = flashA; ctx.fillStyle = flashColor; ctx.fillRect(0, 0, w, h); ctx.restore(); } },
    /** 画带受击效果的实体：draw(ctx, flashing) 以原点（脚底中心）绘制，flashing 为 true 时请用白色绘制 */
    drawEntity(ctx, e, draw) {
      const j = e.juice || { flash: 0, sx: 1, sy: 1 };
      ctx.save(); ctx.translate(e.x, e.y); ctx.scale(j.sx, j.sy); draw(ctx, j.flash > 0); ctx.restore();
    },
    get stats() { return { trauma, particles: particles.length, numbers: numbers.length, stopped: stopLeft > 0, low }; },
  };
  return api;
}
