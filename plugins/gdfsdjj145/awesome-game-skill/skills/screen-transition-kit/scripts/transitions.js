// screen-transition-kit v1.0.0 — gameskill.dev 原创，MIT 许可。零依赖。
// 用一个全屏 Canvas 覆盖层做场景转场：先「盖住」(cover)，切换场景，再「揭开」(reveal)。
// 用法：const tr = createTransitions(); await tr.run('iris', () => loadNextScene(), { x, y });
const ease = { inOut: t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2, out: t => 1 - Math.pow(1-t, 3) };

// 每种转场是 draw(ctx, p, w, h, opt)，p: 0 = 完全透明，1 = 完全盖住
export const EFFECTS = {
  fade(ctx, p, w, h, o) { ctx.globalAlpha = p; ctx.fillStyle = o.color; ctx.fillRect(0, 0, w, h); },
  iris(ctx, p, w, h, o) { // 圆形收缩（经典 iris 转场），以 o.x,o.y 为中心
    const cx = o.x ?? w/2, cy = o.y ?? h/2, R = Math.hypot(Math.max(cx, w-cx), Math.max(cy, h-cy)) * (1 - p);
    ctx.fillStyle = o.color; ctx.beginPath(); ctx.rect(0, 0, w, h); ctx.arc(cx, cy, Math.max(0, R), 0, Math.PI*2, true); ctx.fill('evenodd');
  },
  diamonds(ctx, p, w, h, o) { // 菱形格子依次放大
    const s = o.cell || 48; ctx.fillStyle = o.color; const cols = Math.ceil(w/s)+1, rows = Math.ceil(h/s)+1;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const d = (i/cols + j/rows) / 2, k = Math.min(1, Math.max(0, p*2 - d)); if (k <= 0) continue;
      const r = s * 0.72 * k, x = i*s, y = j*s; ctx.beginPath(); ctx.moveTo(x, y-r); ctx.lineTo(x+r, y); ctx.lineTo(x, y+r); ctx.lineTo(x-r, y); ctx.fill();
    }
  },
  pixelate(ctx, p, w, h, o) { // 像素块随机填满（复古 RPG 遇敌感），确定性伪随机，不闪烁
    const s = o.cell || 24; ctx.fillStyle = o.color; const cols = Math.ceil(w/s), rows = Math.ceil(h/s);
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { const r = ((i*73856093) ^ (j*19349663)) % 1000 / 1000; if (Math.abs(r) < p) ctx.fillRect(i*s, j*s, s+1, s+1); }
  },
  blinds(ctx, p, w, h, o) { // 百叶窗
    const n = o.bands || 10, bh = h / n; ctx.fillStyle = o.color;
    for (let i = 0; i < n; i++) { const k = Math.min(1, Math.max(0, p*1.6 - i/n*0.6)); ctx.fillRect(0, i*bh, w, bh*k + (k > 0 ? 1 : 0)); }
  },
  slash(ctx, p, w, h, o) { // 斜切擦除（动作游戏感），带亮边
    const span = w + h, x = -h + span * p; ctx.fillStyle = o.color;
    ctx.beginPath(); ctx.moveTo(-h, 0); ctx.lineTo(x + h*0.5, 0); ctx.lineTo(x - h*0.5, h); ctx.lineTo(-h, h); ctx.fill();
    if (p > 0 && p < 1) { ctx.strokeStyle = o.accent; ctx.lineWidth = 6; ctx.shadowColor = o.accent; ctx.shadowBlur = 20; ctx.beginPath(); ctx.moveTo(x + h*0.5, 0); ctx.lineTo(x - h*0.5, h); ctx.stroke(); }
  },
  curtain(ctx, p, w, h, o) { // 上下幕布合拢
    ctx.fillStyle = o.color; const k = h/2*p; ctx.fillRect(0, 0, w, k); ctx.fillRect(0, h-k, w, k);
    if (p > 0 && p < 1) { ctx.fillStyle = o.accent; ctx.fillRect(0, k-2, w, 2); ctx.fillRect(0, h-k, w, 2); }
  },
};

export function createTransitions(options = {}) {
  const o = Object.assign({ color: '#000', accent: '#ffd36b', duration: 450, hold: 120, zIndex: 9999 }, options);
  const reduced = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  const cv = document.createElement('canvas');
  Object.assign(cv.style, { position: 'fixed', inset: '0', width: '100vw', height: '100vh', pointerEvents: 'none', zIndex: o.zIndex });
  document.body.appendChild(cv);
  const ctx = cv.getContext('2d'); let W = 0, H = 0, busy = false;
  function resize() { const d = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W*d; cv.height = H*d; ctx.setTransform(d, 0, 0, d, 0, 0); }
  resize(); addEventListener('resize', resize);
  function draw(name, p, opt) { ctx.setTransform(1,0,0,1,0,0); ctx.clearRect(0, 0, cv.width, cv.height); const d = cv.width / W || 1; ctx.setTransform(d,0,0,d,0,0);
    if (p <= 0) return; ctx.save(); (EFFECTS[name] || EFFECTS.fade)(ctx, p, W, H, opt); ctx.restore(); }
  function animate(name, from, to, ms, opt) {
    return new Promise(res => { const t0 = performance.now();
      const tick = now => { const k = Math.min(1, (now - t0) / ms), p = from + (to - from) * ease.inOut(k); draw(name, p, opt); k < 1 ? requestAnimationFrame(tick) : res(); };
      requestAnimationFrame(tick); });
  }
  const api = {
    get busy() { return busy; }, effects: Object.keys(EFFECTS),
    /** 盖住屏幕 */
    cover(name = 'fade', opt = {}) { const c = Object.assign({}, o, opt); return animate(reduced ? 'fade' : name, 0, 1, c.duration, c); },
    /** 揭开屏幕（可用另一种效果） */
    reveal(name = 'fade', opt = {}) { const c = Object.assign({}, o, opt); return animate(reduced ? 'fade' : name, 1, 0, c.duration, c); },
    /** 完整转场：盖住 → await swap() → 停留 → 揭开。转场中重复调用会被忽略并返回 false */
    async run(name = 'fade', swap = () => {}, opt = {}) {
      if (busy) return false; busy = true; cv.style.pointerEvents = 'auto';
      try { await api.cover(name, opt); await swap(); await new Promise(r => setTimeout(r, opt.hold ?? o.hold)); await api.reveal(opt.revealWith || name, opt); }
      finally { busy = false; cv.style.pointerEvents = 'none'; draw(name, 0, o); }
      return true;
    },
    /** 用于测试/截图：直接画出进度 p 的帧 */
    preview(name, p, opt = {}) { draw(name, p, Object.assign({}, o, opt)); },
    destroy() { removeEventListener('resize', resize); cv.remove(); },
  };
  return api;
}
