// showcase.js — gameskill.dev 原创，MIT 许可。演示用的共享舞台：夜空、远山、地面、
// 统一的标题卡、语言切换（中文 / English）和底部按钮样式。只给 demo 用，不是 skill 本体。
//
//   import { createShowcase, drawStage } from './showcase.js';
//   const sc = createShowcase({ icon: '💥', title: {...}, tagline: {...}, strings: { zh: {...}, en: {...} } });
//   sc.t('key')  →  当前语言的文案；sc.onLang(fn) 语言切换时回调。
//   drawStage(ctx, W, H, timeSeconds, { palette: 'night' | 'dusk' | 'forest' | 'volcano', ground: 0.66 })

const reduced = (() => {
  try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
})();

export const PALETTES = {
  night: { sky: ['#0b0a1f', '#1b1440', '#3a2462'], glow: '#7c5cff', far: '#231a4a', near: '#16112f', ground: '#120d26', rim: '#9d86ff', moon: '#f4ecff' },
  dusk: { sky: ['#1a1030', '#5a2a5e', '#e07a5f'], glow: '#ffb27a', far: '#3b2147', near: '#24142f', ground: '#1a0f22', rim: '#ffc38a', moon: '#fff1d6' },
  forest: { sky: ['#06141a', '#0f3a3a', '#2f6b4f'], glow: '#7dffb0', far: '#0f2d2a', near: '#0a1f1c', ground: '#071512', rim: '#8dffc4', moon: '#e9fff2' },
  volcano: { sky: ['#14060a', '#4a0f12', '#c2410c'], glow: '#ff7a2f', far: '#2e0c0e', near: '#1c0708', ground: '#120405', rim: '#ffb25c', moon: '#ffd7b0' },
};

// Deterministic pseudo-random so the stage looks the same on every load.
function rand(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
const STARS = (() => { const r = rand(7); return Array.from({ length: 140 }, () => ({ x: r(), y: r() * 0.62, s: 0.4 + r() * 1.4, p: r() * 6.28, k: 0.6 + r() * 2 })); })();
const MOTES = (() => { const r = rand(11); return Array.from({ length: 26 }, () => ({ x: r(), y: r(), s: 1 + r() * 2.2, v: 0.01 + r() * 0.025, p: r() * 6.28 })); })();

function ridge(ctx, W, H, base, amp, seed, color, step = 24) {
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(-10, H);
  for (let x = -10; x <= W + step; x += step) {
    const u = x / Math.max(W, 1);
    const y = base - amp * (0.55 * Math.sin(u * 5.1 + seed) + 0.3 * Math.sin(u * 11.3 + seed * 2.1) + 0.15 * Math.sin(u * 23.7 + seed * 3.7));
    ctx.lineTo(x, y);
  }
  ctx.lineTo(W + 10, H);
  ctx.closePath();
  ctx.fill();
}

// Static layers (sky, moon, ridges, props, ground) are painted once per size and
// palette into an offscreen canvas; each frame only blits it and adds the moving bits.
const cache = { key: '', canvas: null };
function staticLayer(W, H, scale, palette, ground) {
  const key = `${W}x${H}@${scale}:${palette}:${ground}`;
  if (cache.key === key) return cache.canvas;
  const c = cache.canvas || document.createElement('canvas');
  c.width = Math.max(1, Math.round(W * scale)); c.height = Math.max(1, Math.round(H * scale));
  const ctx = c.getContext('2d'); ctx.setTransform(scale, 0, 0, scale, 0, 0);
  paintStatic(ctx, W, H, PALETTES[palette] || PALETTES.night, palette, H * ground);
  cache.key = key; cache.canvas = c;
  return c;
}

function paintStatic(ctx, W, H, P, palette, gy) {
  const sky = ctx.createLinearGradient(0, 0, 0, gy);
  sky.addColorStop(0, P.sky[0]); sky.addColorStop(0.6, P.sky[1]); sky.addColorStop(1, P.sky[2]);
  ctx.fillStyle = sky; ctx.fillRect(0, 0, W, gy + 2);
  const band = ctx.createRadialGradient(W * 0.5, gy * 0.95, 0, W * 0.5, gy * 0.95, Math.max(W, H) * 0.65);
  band.addColorStop(0, P.glow + '55'); band.addColorStop(0.45, P.glow + '14'); band.addColorStop(1, P.glow + '00');
  ctx.fillStyle = band; ctx.fillRect(0, 0, W, gy);
  const mx = W * 0.8, my = gy * 0.28, mr = Math.min(W, H) * 0.035 + 8;
  const halo = ctx.createRadialGradient(mx, my, mr * 0.6, mx, my, mr * 4);
  halo.addColorStop(0, P.moon + '40'); halo.addColorStop(1, P.moon + '00');
  ctx.fillStyle = halo; ctx.fillRect(mx - mr * 4, my - mr * 4, mr * 8, mr * 8);
  ctx.fillStyle = P.moon; ctx.beginPath(); ctx.arc(mx, my, mr, 0, Math.PI * 2); ctx.fill();
  ridge(ctx, W, H, gy - H * 0.1, H * 0.09, 1.3, P.far);
  if (palette === 'volcano') drawVolcano(ctx, W, H, gy, P);
  ridge(ctx, W, H, gy - H * 0.03, H * 0.05, 4.2, P.near, 18);
  if (palette === 'forest') drawPines(ctx, W, gy, P);
  if (palette === 'dusk') drawTown(ctx, W, gy, P);
  const g = ctx.createLinearGradient(0, gy, 0, H);
  g.addColorStop(0, P.ground); g.addColorStop(1, '#05040a');
  ctx.fillStyle = g; ctx.fillRect(0, gy, W, H - gy);
  const rim = ctx.createLinearGradient(0, gy - 1, 0, gy + 14);
  rim.addColorStop(0, P.rim + '66'); rim.addColorStop(1, P.rim + '00');
  ctx.fillStyle = rim; ctx.fillRect(0, gy - 1, W, 15);
  ctx.strokeStyle = P.rim + '18'; ctx.lineWidth = 1;
  for (let i = -12; i <= 12; i++) {
    ctx.beginPath(); ctx.moveTo(W / 2 + i * W * 0.045, gy); ctx.lineTo(W / 2 + i * W * 0.16, H); ctx.stroke();
  }
  for (let k = 1; k < 6; k++) {
    const y = gy + (H - gy) * (k / 6) ** 1.8;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
  }
}

/** Paints the shared stage. Pure apart from a cached static layer. */
export function drawStage(ctx, W, H, t = 0, { palette = 'night', ground = 0.66, motes = true } = {}) {
  const P = PALETTES[palette] || PALETTES.night;
  const time = reduced ? 0 : t;
  const gy = H * ground;
  const m = ctx.getTransform ? ctx.getTransform() : { a: 1 };
  const scale = Math.min(2, Math.max(1, Math.abs(m.a) || 1));
  ctx.drawImage(staticLayer(W, H, scale, palette, ground), 0, 0, W, H);

  // Twinkling stars (skipped near the moon by the static halo anyway).
  const nStars = W < 600 ? 60 : 110;
  ctx.fillStyle = '#ffffff';
  for (let i = 0; i < nStars; i++) {
    const s = STARS[i];
    ctx.globalAlpha = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(time * s.k + s.p));
    ctx.fillRect(s.x * W, s.y * gy, s.s, s.s);
  }
  ctx.globalAlpha = 1;
  if (palette === 'volcano') drawEmbers(ctx, W, H, gy, time);
  if (motes) {
    ctx.fillStyle = P.rim;
    for (const mo of MOTES) {
      const y = ((mo.y - time * mo.v) % 1 + 1) % 1;
      const x = mo.x * W + Math.sin(time * 0.8 + mo.p) * 14;
      ctx.globalAlpha = 0.25 + 0.35 * Math.sin(time * 1.7 + mo.p) ** 2;
      ctx.fillRect(x - mo.s, y * H - mo.s, mo.s * 2, mo.s * 2);
    }
    ctx.globalAlpha = 1;
  }
}

function drawPines(ctx, W, gy, P) {
  const r = rand(3);
  ctx.fillStyle = '#04100d';
  for (let i = 0; i < Math.ceil(W / 26); i++) {
    const x = i * 26 + r() * 14, h = 40 + r() * 70;
    ctx.beginPath(); ctx.moveTo(x, gy - h); ctx.lineTo(x + h * 0.28, gy + 2); ctx.lineTo(x - h * 0.28, gy + 2); ctx.closePath(); ctx.fill();
  }
}

function drawTown(ctx, W, gy, P) {
  const r = rand(5);
  let x = -10;
  while (x < W + 10) {
    const w = 34 + r() * 46, h = 40 + r() * 80;
    ctx.fillStyle = '#140b1c';
    ctx.fillRect(x, gy - h, w, h + 2);
    ctx.beginPath(); ctx.moveTo(x - 4, gy - h); ctx.lineTo(x + w / 2, gy - h - 16 - r() * 14); ctx.lineTo(x + w + 4, gy - h); ctx.fill();
    for (let wy = gy - h + 12; wy < gy - 10; wy += 16) {
      for (let wx = x + 7; wx < x + w - 9; wx += 12) {
        if (r() < 0.45) {
          ctx.fillStyle = `rgba(255, 200, 120, ${0.5 + 0.45 * r()})`;
          ctx.fillRect(wx, wy, 5, 7);
        }
      }
    }
    x += w + 4 + r() * 10;
  }
}

function drawVolcano(ctx, W, H, gy, P) {
  const cx = W * 0.32, top = gy - H * 0.36, half = W * 0.26;
  ctx.fillStyle = '#240809';
  ctx.beginPath(); ctx.moveTo(cx - half, gy); ctx.lineTo(cx - W * 0.04, top); ctx.lineTo(cx + W * 0.04, top); ctx.lineTo(cx + half, gy); ctx.closePath(); ctx.fill();
  const lava = ctx.createRadialGradient(cx, top, 0, cx, top, W * 0.12);
  lava.addColorStop(0, 'rgba(255, 170, 60, 0.85)'); lava.addColorStop(1, 'rgba(255, 80, 20, 0)');
  ctx.fillStyle = lava; ctx.fillRect(cx - W * 0.12, top - W * 0.12, W * 0.24, W * 0.24);
  ctx.strokeStyle = 'rgba(255, 120, 40, 0.75)'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(cx - W * 0.01, top); ctx.quadraticCurveTo(cx - W * 0.05, gy - H * 0.18, cx - W * 0.1, gy); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(cx + W * 0.015, top); ctx.quadraticCurveTo(cx + W * 0.06, gy - H * 0.2, cx + W * 0.13, gy); ctx.stroke();
}

function drawEmbers(ctx, W, H, gy, t) {
  const cx = W * 0.32, top = gy - H * 0.36;
  for (let i = 0; i < 18; i++) {
    const p = ((t * 0.35 + i * 0.137) % 1);
    ctx.globalAlpha = 1 - p;
    ctx.fillStyle = i % 3 ? '#ffb25c' : '#ffe6a8';
    ctx.fillRect(cx + Math.sin(i * 12.9) * W * 0.05 * (1 + p * 2), top - p * H * 0.3, 2.5, 2.5);
  }
  ctx.globalAlpha = 1;
}

/** Floating motes made of CSS-animated dots (compositor-only). */
export function mountMotes(color = '#9d86ff', count = 22) {
  const box = document.createElement('div'); box.className = 'sc-motes';
  document.documentElement.style.setProperty('--sc-mote', color);
  const r = rand(19);
  for (let i = 0; i < count; i++) {
    const m = document.createElement('i');
    m.style.left = `${(r() * 100).toFixed(1)}%`;
    m.style.animationDuration = `${(9 + r() * 10).toFixed(1)}s`;
    m.style.animationDelay = `${(-r() * 18).toFixed(1)}s`;
    box.appendChild(m);
  }
  document.body.prepend(box);
  return box;
}

const CSS = `
.sc-head{position:fixed;left:calc(12px + env(safe-area-inset-left));top:calc(12px + env(safe-area-inset-top));z-index:60;display:flex;gap:10px;align-items:center;max-width:calc(100vw - 24px);padding:8px 14px 8px 10px;border-radius:14px;background:#0b0818b3;border:1px solid #ffffff22;box-shadow:0 8px 30px #0006;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);color:#fff;font-family:system-ui,"PingFang SC","Microsoft YaHei",sans-serif;pointer-events:none}
.sc-head .ic{font-size:26px;line-height:1;filter:drop-shadow(0 0 10px #ffd36b88)}
.sc-head b{display:block;font-size:15px;letter-spacing:.02em}
.sc-head small{display:block;font-size:12px;opacity:.72;line-height:1.35}
.sc-head .tag{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:999px;background:#ffd36b;color:#1a1020;font-size:10px;font-weight:800;vertical-align:2px}
.sc-lang{pointer-events:auto;flex:none;margin-left:4px;padding:5px 10px;border-radius:999px;border:1px solid #ffffff40;background:#0b0818b3;color:#fff;font:600 13px system-ui,sans-serif;cursor:pointer;-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.sc-lang:hover{border-color:#ffd36b}
.sc-stage{position:fixed;inset:0;width:100vw;height:100vh;z-index:0;display:block}
.sc-motes{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden}
.sc-motes i{position:absolute;bottom:-8px;width:4px;height:4px;border-radius:50%;background:var(--sc-mote,#9d86ff);box-shadow:0 0 8px var(--sc-mote,#9d86ff);opacity:0;will-change:transform,opacity;animation:sc-rise linear infinite}
.sc-motes i:nth-child(3n){width:3px;height:3px}.sc-motes i:nth-child(4n){width:5px;height:5px}
@keyframes sc-rise{0%{transform:translate3d(0,0,0);opacity:0}15%{opacity:.7}85%{opacity:.5}100%{transform:translate3d(24px,-100vh,0);opacity:0}}
@media (prefers-reduced-motion:reduce){.sc-motes{display:none}}
.sc-bar{position:fixed;left:0;right:0;bottom:calc(14px + env(safe-area-inset-bottom));z-index:55;display:flex;flex-wrap:wrap;gap:8px;justify-content:center;padding:0 10px}
.sc-bar button{background:#ffffff14;color:#fff;border:1px solid #ffffff3d;border-radius:999px;padding:9px 16px;font:600 14px system-ui,"PingFang SC","Microsoft YaHei",sans-serif;cursor:pointer;-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);transition:transform .12s,background .15s,border-color .15s}
.sc-bar button:hover{background:#ffffff26;border-color:#ffffff80}
.sc-bar button:active{transform:scale(.95)}
.sc-bar button.on{background:#ffd36b;color:#1a1020;border-color:#ffd36b}
@media (max-width:560px){.sc-head small{display:none}.sc-bar button{padding:8px 12px;font-size:13px}}
`;

/**
 * Mounts the title card, language switch and (optionally) a background stage canvas.
 * strings: { zh: { key: '…' }, en: { key: '…' } }; elements with data-i18n="key" are filled in.
 */
export function createShowcase({ icon = '✨', title, tagline, strings = {}, badge, stage = false, motes = true, palette = 'night', ground = 0.66 } = {}) {
  if (!document.getElementById('sc-css')) {
    const st = document.createElement('style'); st.id = 'sc-css'; st.textContent = CSS; document.head.appendChild(st);
  }
  const q = new URLSearchParams(location.search).get('lang');
  let lang = q === 'en' || q === 'zh' ? q : /^zh/i.test(navigator.language || '') ? 'zh' : 'en';
  const listeners = [];
  const head = document.createElement('div'); head.className = 'sc-head';
  head.innerHTML = `<span class="ic">${icon}</span><span><b></b><small></small></span>`;
  document.body.appendChild(head);
  // The language switch lives inside the title card so the top-right corner stays free for game UI.
  const btn = document.createElement('button'); btn.className = 'sc-lang'; btn.type = 'button';
  head.appendChild(btn);

  // Behind DOM UI the stage is painted once (and on resize); the motion comes from
  // CSS-animated motes, which run on the compositor and cost almost nothing on phones.
  let stageCanvas = null, stageCtx = null, stagePalette = palette;
  const paint = () => stageCtx && drawStage(stageCtx, innerWidth, innerHeight, 0, { palette: stagePalette, ground, motes: false });
  if (stage) {
    stageCanvas = document.createElement('canvas'); stageCanvas.className = 'sc-stage';
    document.body.prepend(stageCanvas); stageCtx = stageCanvas.getContext('2d');
    const size = () => {
      const d = Math.min(devicePixelRatio || 1, 1.5);
      stageCanvas.width = innerWidth * d; stageCanvas.height = innerHeight * d; stageCtx.setTransform(d, 0, 0, d, 0, 0);
      paint();
    };
    addEventListener('resize', size); size();
    // Skip motes when the page already has full-screen effects (each extra moving layer costs a composite on weak GPUs).
    if (motes) mountMotes(PALETTES[palette].rim);
  }

  const t = (k) => (strings[lang] && strings[lang][k]) ?? (strings.zh && strings.zh[k]) ?? k;
  function apply() {
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';
    head.querySelector('b').innerHTML = `${title[lang]}${badge ? `<span class="tag">${badge}</span>` : ''}`;
    head.querySelector('small').textContent = tagline[lang];
    btn.textContent = lang === 'zh' ? 'EN' : '中文';
    btn.setAttribute('aria-label', lang === 'zh' ? 'Switch to English' : '切换到中文');
    document.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
    for (const fn of listeners) fn(lang);
  }
  btn.addEventListener('click', (e) => { e.stopPropagation(); lang = lang === 'zh' ? 'en' : 'zh'; apply(); });
  btn.addEventListener('pointerdown', (e) => e.stopPropagation());
  apply();
  return {
    t,
    get lang() { return lang; },
    setLang(l) { if (l === 'zh' || l === 'en') { lang = l; apply(); } },
    onLang(fn) { listeners.push(fn); },
    setPalette(p) { stagePalette = p; paint(); document.documentElement.style.setProperty('--sc-mote', (PALETTES[p] || PALETTES.night).rim); },
    reducedMotion: reduced,
  };
}
