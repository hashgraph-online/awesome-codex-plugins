// game-ui-kit v1.0.0 — gameskill.dev 原创，MIT 许可。零依赖，配合 game-ui.css 使用。
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };

/** 血条/蓝条：bar.set(hp) 即时前景 + 延迟追赶的残血层 */
export function createBar(parent, { max = 100, value = max, color, showText = true, lowAt = 0.25 } = {}) {
  const root = el('div', 'gui-bar'), lag = el('i', 'lag'), fill = el('i', 'fill'), txt = el('i', 'txt');
  root.append(lag, fill); if (showText) root.append(txt); if (color) root.style.setProperty('--gui-color', color);
  parent.appendChild(root); let v = value;
  const render = () => { const k = Math.max(0, Math.min(1, v / max)); fill.style.setProperty('--v', k); lag.style.setProperty('--v', k); txt.textContent = `${Math.ceil(Math.max(0, v))} / ${max}`; root.classList.toggle('low', k > 0 && k <= lowAt); };
  render();
  return { el: root, get value() { return v; },
    set(nv) { const dropped = nv < v; v = Math.max(0, Math.min(max, nv)); if (dropped) { root.classList.remove('hit'); void root.offsetWidth; root.classList.add('hit'); } render(); },
    damage(n) { this.set(v - n); }, heal(n) { this.set(v + n); }, setMax(m) { max = m; render(); } };
}

/** 技能按钮：cooldown 秒；onUse 返回 false 可取消 */
export function createSkillButton(parent, { icon = '⚔', cooldown = 3, onUse, key } = {}) {
  const b = el('button', 'gui-skill', `<span>${icon}</span><span class="cd"></span>`); parent.appendChild(b);
  const cdEl = b.querySelector('.cd'); let until = 0, raf = 0;
  const tick = () => { const left = (until - performance.now()) / 1000;
    if (left <= 0) { b.style.setProperty('--cd', 0); cdEl.textContent = ''; b.disabled = false; b.classList.remove('ready'); void b.offsetWidth; b.classList.add('ready'); return; }
    b.style.setProperty('--cd', left / cooldown); cdEl.textContent = left < 1 ? left.toFixed(1) : Math.ceil(left); raf = requestAnimationFrame(tick); };
  const use = () => { if (performance.now() < until) return false; if (onUse && onUse() === false) return false; until = performance.now() + cooldown * 1000; b.disabled = true; cancelAnimationFrame(raf); tick(); return true; };
  b.addEventListener('click', use);
  if (key) addEventListener('keydown', e => { if (e.key.toLowerCase() === key.toLowerCase() && !e.repeat) use(); });
  return { el: b, use, get ready() { return performance.now() >= until; } };
}

/** 打字机对话框：await say([{who, text}, ...])；点击跳过打字/下一句 */
export function createDialog({ speed = 32, parent = document.body } = {}) {
  const box = el('div', 'gui-dialog', '<div class="who"></div><div class="body"></div><div class="more">▼</div>');
  box.style.display = 'none'; parent.appendChild(box);
  const who = box.querySelector('.who'), body = box.querySelector('.body'); let skip = null;
  box.addEventListener('click', () => skip && skip());
  addEventListener('keydown', e => { if ((e.code === 'Space' || e.code === 'Enter') && box.style.display !== 'none') { e.preventDefault(); skip && skip(); } });
  async function line({ who: w = '', text }) {
    who.textContent = w; who.style.display = w ? '' : 'none'; body.textContent = ''; box.classList.remove('done');
    const chars = [...text]; let i = 0, fast = false;
    await new Promise(res => { skip = () => { fast = true; }; const step = () => { if (fast) i = chars.length; else i++; body.textContent = chars.slice(0, i).join(''); i < chars.length ? setTimeout(step, /[，。！？,.!?]/.test(chars[i - 1]) ? speed * 6 : speed) : res(); }; step(); });
    box.classList.add('done'); await new Promise(res => { skip = res; });
  }
  return { el: box, async say(lines) { box.style.display = ''; for (const l of [].concat(lines)) await line(typeof l === 'string' ? { text: l } : l); box.style.display = 'none'; skip = null; },
    advance() { skip && skip(); } };
}

let toastBox;
/** 通知/成就：toast('<b>成就解锁</b> 初次击杀') */
export function toast(html, { life = 2.6 } = {}) {
  if (!toastBox) { toastBox = el('div', 'gui gui-toasts'); document.body.appendChild(toastBox); }
  const t = el('div', 'gui-toast', html); t.style.setProperty('--life', life + 's'); toastBox.appendChild(t);
  if (toastBox.children.length > 4) toastBox.firstChild.remove();
  setTimeout(() => t.remove(), (life + 0.4) * 1000); return t;
}

/** 连击计数：combo.add() 每次命中，timeout 秒内无命中归零 */
export function createCombo(parent, { timeout = 1.8 } = {}) {
  const c = el('div', 'gui-combo'); parent.appendChild(c); let n = 0, timer;
  return { el: c, get count() { return n; },
    add() { n++; c.textContent = n >= 2 ? `${n} COMBO` : ''; c.classList.remove('pop'); void c.offsetWidth; c.classList.add('pop'); clearTimeout(timer); timer = setTimeout(() => { n = 0; c.textContent = ''; }, timeout * 1000); return n; },
    reset() { n = 0; c.textContent = ''; } };
}
