// Operate on an existing, isolated Playwright page. No navigation or file I/O.
async function measure(queries) {
  await document.fonts.ready;
  await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
  const root = document.documentElement;
  const overflow = Math.max(0, root.scrollWidth - root.clientWidth);
  const candidates = [];
  if (overflow) {
    for (const el of document.body.querySelectorAll('*')) {
      const rect = el.getBoundingClientRect();
      if (!rect.width || !rect.height || (rect.left >= 0 && rect.right <= root.clientWidth)) continue;
      candidates.push({tag:el.localName, left:Math.round(rect.left), right:Math.round(rect.right)});
      if (candidates.length === 12) break;
    }
  }
  const containers = queries.map(({selector}) => {
    const el = document.querySelector(selector);
    if (!el || !el.getClientRects().length) return null;
    const s = getComputedStyle(el);
    const inset = ['paddingLeft','paddingRight','borderLeftWidth','borderRightWidth']
      .reduce((sum,k) => sum + parseFloat(s[k]), 0);
    return parseFloat(s.width) - (s.boxSizing === 'border-box' ? inset : 0);
  });
  return {overflow, candidates, containers};
}

export async function sweep(page, {breakpoints=[], containers=[], settle=async () => {}} = {}) {
  const original = page.viewportSize();
  if (!original) throw new Error('Use an isolated page with a configurable viewport');
  const widths = new Set([390, 1920]);
  for (let w = 320; w <= 1920; w += 40) widths.add(w);
  function edges(w) {
    for (const x of [w-1,w,w+1]) if (x >= 320 && x <= 1920) widths.add(x);
  }
  for (const w of breakpoints) {
    if (!Number.isInteger(w) || w < 1) throw new Error('Expected positive integer CSS pixels');
    edges(w);
  }
  for (const {selector,threshold} of containers) {
    if (typeof selector !== 'string' || !selector.trim() || !Number.isFinite(threshold) || threshold <= 0)
      throw new Error('Supply a selector and positive content width per container');
  }
  const samples = new Map();
  async function sample(width,height=width < 600 ? 844 : width < 1024 ? 1024 : 900) {
    const key = width + 'x' + height;
    if (!samples.has(key)) {
      await page.setViewportSize({width,height});
      await settle(page);
      samples.set(key, {width,height,...await page.evaluate(measure,containers)});
    }
    return samples.get(key);
  }
  try {
    const grid = [...widths].sort((a,b)=>a-b);
    for (const w of grid) await sample(w);
    // Refine each observed threshold crossing. A missing container is a gap.
    for (const [i,{threshold}] of containers.entries()) {
      for (let j=1; j<grid.length; j++) {
        let lo = grid[j-1], hi = grid[j];
        const a = (await sample(lo)).containers[i], b = (await sample(hi)).containers[i];
        if (a == null || b == null || (a >= threshold) === (b >= threshold)) continue;
        while (hi-lo > 1) {
          const mid = Math.floor((hi+lo)/2);
          const value = (await sample(mid)).containers[i];
          if (value == null) break;
          if ((a >= threshold) === (value >= threshold)) lo = mid;
          else hi = mid;
        }
        edges(hi);
      }
    }
    for (const w of widths) await sample(w);
    await sample(844,390);
    return [...samples.values()].sort((a,b)=>a.width-b.width || a.height-b.height);
  } finally {
    await page.setViewportSize(original);
  }
}

// Use on synthetic data only. Keep the mark inside the box and restore it even on capture failure.
export async function capture(page, selector, phase) {
  if (!['before','after'].includes(phase)) throw new Error('Expected before or after');
  const target = page.locator(selector);
  await target.scrollIntoViewIfNeeded({timeout:5000});
  const handle = await target.elementHandle({timeout:5000});
  const attr = 'data-suede-viewport-mark';
  const color = phase === 'before' ? '#dc1745' : '#008547';
  try {
    const previous = await handle.evaluate((el,key) => {
      const saved = el.getAttribute(key);
      el.setAttribute(key,'active');
      return saved;
    }, attr);
    try {
      return await page.screenshot({
        animations:'disabled',
        style:'[' + attr + '="active"] {outline:3px solid ' + color + ' !important;outline-offset:-3px !important}',
      });
    } finally {
      await handle.evaluate((el,[key,saved]) => {
        if (saved === null) el.removeAttribute(key);
        else el.setAttribute(key,saved);
      }, [attr,previous]);
    }
  } finally {
    await handle.dispose();
  }
}
