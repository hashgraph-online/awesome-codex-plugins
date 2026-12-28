/* ------------------------------------------------ the year, month by month -- */
// What was worked on: a poster for each month, each drawn after its own reference, the project of the year, the year's
// topics, companies, kinds of work and its timeline. They read DATA.work (standup_year.py). Runs inside wrapped() in template.html and uses
// its drawing helpers. With PRIVATE on, a project is a number and a commit is only its kind.
// A poster lists a month's `rows`: its projects or, when one took the month (`split`), the parts of that one.
const WORK = { months: [], projects: [], rows: [], companies: [], types: [], kinds: [], topics: [], ...DATA.work };
const YEAR = DATA.start.slice(0, 4);
const plural = (n, word) => `${int(n)} ${word}${n === 1 ? '' : 's'}`;
const PARTS = [...new Set([WORK, ...WORK.months].filter((m) => m.split).flatMap((m) => m.rows.map((p) => p.name)))].filter((n) => !WORK.projects.some((p) => p.name === n));
const projectNo = (name) => { const i = WORK.projects.findIndex((p) => p.name === name); if (i >= 0) return `Project ${i + 1}`; const j = PARTS.indexOf(name); return j < 0 ? 'Another project' : `Part ${j + 1}`; };
const named = (name) => (PRIVATE ? projectNo(name) : name);
const DONE = { feature: 'A feature', fix: 'A fix', improvement: 'An improvement', doc: 'Docs', change: 'A change' };
const quoted = (s) => (PRIVATE ? DONE[s.kind] : s.text);
const about = (p) => (PRIVATE ? [] : p.topics || []);
const amounts = (p) => [plural(p.days, 'day'), p.commits && plural(p.commits, 'commit'), p.prompts && plural(p.prompts, 'prompt')].filter(Boolean);
// How many projects, or which one when there was only one.
const counted = (m) => (m.split && m.project_count === 1 ? named(m.projects[0].name) : plural(m.project_count, 'project'));
// The one project of a month split into its parts, named where the parts alone would not say whose they are.
const whole = (m) => (m.split ? counted(m) : '');
// A month with the words and dates its poster needs.
const monthOf = (m) => {
  const y = +m.month.slice(0, 4), i = +m.month.slice(5) - 1, len = new Date(y, i + 1, 0).getDate(), end = isoDate(DATA.end);
  const full = MONTH_FULL[i], name = full[0] + full.slice(1).toLowerCase();
  // Each month starts independently. Shuffle advances the shared seed one step per click.
  const paletteOffset = Math.floor(rng(m.prompts * 31 + m.commits * 17 + m.days + i)() * 65536);
  return { ...m, y, i, len, name, full, paletteOffset, last: end.getFullYear() === y && end.getMonth() === i ? end.getDate() : len, first: (new Date(y, i, 1).getDay() + 6) % 7 };
};
// A paragraph held to a number of lines; the last one is cut short when there is more.
function para(x, y, str, cls, size, lh, maxW, most, o = {}) {
  let ls = wrap(str, cls, size, maxW);
  if (ls.length > most) ls = [...ls.slice(0, most - 1), clip(ls.slice(most - 1).join(' ') + '…', cls, size, maxW)];
  return { svg: lines(x, y, ls, cls, size, lh, o), n: ls.length, bottom: y + (ls.length - 1) * lh };
}
// A name as large as its room allows, broken after a hyphen or a space when that lets it be larger.
function fitName(name, cls, maxW, maxH, most = 2, pitch = 0.92, maxSize = 4000) {
  const parts = String(name).split(/(?<=[-_/. ])/), k = capOf(cls); let best = null;
  for (let n = 1; n <= Math.min(most, parts.length); n++) {
    const ls = []; let cur = '';
    const target = String(name).length / n;
    parts.forEach((p, i) => { if (cur && ls.length < n - 1 && (cur + p).length > target + 2) { ls.push(cur); cur = p; } else cur += p; });
    ls.push(cur);
    const size = Math.min(maxSize, maxH / (k + (ls.length - 1) * pitch), ...ls.map((l) => fit(l.trim(), cls, maxW)));
    if (!best || size > best.size * 1.15) best = { size, ls: ls.map((l) => l.trim()), k, pitch, h: size * (k + (ls.length - 1) * pitch), tail: /[gjpqy]/.test(ls[ls.length - 1]) ? size * 0.16 : 0 };
  }
  return best;
}
const setName = (N, x, top, cls, o = {}) => N.ls.map((l, i) => t(x, top + N.k * N.size + i * N.size * N.pitch, l, cls, N.size, { c: 'rise', d: (o.d || 0) + i * 80, ...o, ...(o.d != null ? { d: o.d + i * 80 } : {}) })).join('');
// A name on one line: a little smaller when it is long, then cut, never too small to read.
const oneLine = (name, cls, size, maxW) => { const z = Math.max(size * 0.78, Math.min(size, fit(name, cls, maxW))); return { ls: [clip(name, cls, z, maxW)], size: z }; };
// What was done on a project in a month: the lines written for it, else its topics, else how much of it there was.
function gist(m, p, skip = 0) {
  const wrote = (m.written || m.split) && !PRIVATE ? m.done.filter((s) => s.row === p.name).map((s) => s.text).join('. ') : '';
  return wrote || about(p).join(', ') || amounts(p).slice(skip).join(', ');
}
// As many topics as fit a line, whole.
const listed = (p, cls, size, maxW) => { const out = []; for (const x of about(p)) { if (tw([...out, x].join(', '), cls, size) > maxW) break; out.push(x); } return out.join(', '); };
// What was done on a project beside its name: its written line on one or two rows around y, or the topics that fit.
function told(x, y, m, p, cls, w, ink) {
  if (!(m.written || m.split) || PRIVATE) return t(x, y, listed(p, cls, 28, w), cls, 28, { fill: ink });
  const first = m.done.find((s) => s.row === p.name), ls = wrap(first ? first.text : listed(p, cls, 27, w) || amounts(p).slice(1).join(', '), cls, 27, w);
  return para(x, ls.length > 1 ? y - 15 : y, ls.join(' '), cls, 27, 31, w, 2, { fill: ink }).svg;
}
// The month's dated lines, a project at a time so that each has its turn and its days differ, then, when that is little,
// the day each project began.
function entries(m, most) {
  const queues = m.rows.map((p) => m.done.filter((s) => s.row === p.name)), days = new Set(), out = [];
  queues.push(m.done.filter((s) => !m.rows.some((p) => p.name === s.row)));
  while (out.length < most && queues.some((q) => q.length)) {
    for (const q of queues) {
      if (!q.length || out.length >= most) continue;
      const [e] = q.splice(Math.max(0, q.findIndex((s) => !days.has(s.date))), 1);
      days.add(e.date); out.push({ day: +e.date.slice(8), project: named(e.row), text: quoted(e) });
    }
  }
  const room = m.written ? Math.min(3, most) : most;   // written lines stand alone
  m.rows.forEach((p) => { if (out.length < room && !m.done.some((s) => s.row === p.name)) out.push({ day: p.active[0], project: named(p.name), text: about(p).join(', ') || amounts(p).join(', ') }); });
  return out.sort((a, b) => a.day - b.day);
}
const weekday = (m, d) => WEEKDAY[new Date(m.y, m.i, d).getDay()];
// A shipped photograph in two colours, filling a box; the box in one colour where the pictures did not load.
const photo = (name, dark, light, x, y, w, h, d = 0) => {
  const src = STILLS[name] && toned('still:' + name, dark, light);
  return src ? `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" class="fade" style="--d:${d}ms"><image href="${src}" x="0" y="${(h / 2 - SCENES[name].at * Math.max(h, w * 16 / 9)).toFixed(0) > 0 ? 0 : Math.max(h - Math.max(h, w * 16 / 9), h / 2 - SCENES[name].at * Math.max(h, w * 16 / 9)).toFixed(0)}" width="${w}" height="${Math.max(h, w * 16 / 9).toFixed(0)}" preserveAspectRatio="xMidYMid slice"/></svg>` : rect(x, y, w, h, dark, 'class="fade"');
};

// January, after "bauhaus principles" (a81117): the month in lower case, its projects stepping down the sheet.
function mJanuary(m) {
  const [bg, ink] = way([
    ['#f4f1ea', '#1a1a18'],
    ['#ff6136', '#26101d'],
    ['#1723ad', '#f4f2dc'],
    ['#dbff28', '#11362b'],
    ['#491833', '#ffbade'],
  ], m.paletteOffset);
  const gw = W - 2 * M, ps = m.rows.slice(0, 5), n = ps.length, colW = n > 1 ? 430 : gw, top = 560, foot = 1520, step = (foot - top) / Math.max(1, n);
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  const word = m.name.toLowerCase(), ws = fit(word, 'its', gw - 90), base = 170 + 0.74 * ws;
  s += t(M - ws * 0.04, base, word, 'its', ws, { fill: ink, c: 'rise' }) + rect(W - M - 30, 180, 30, 30, ink, 'class="pop" style="--d:300ms"');
  ps.forEach((p, i) => {
    const x = M + (n > 1 ? i * (gw - colW) / (n - 1) : 0), y = top + i * step, d = 200 + i * 110;
    const N = oneLine(named(p.name), 'its', 42, colW), text = gist(m, p) === amounts(p).join(', ') ? '' : gist(m, p);
    s += `<g class="fade" style="--d:${d}ms">` + t(x, y, N.ls[0], 'its', N.size, { fill: ink }) + para(x, y + 42, amounts(p).join(', '), 'itm', 29, 34, colW, 2, { fill: ink }).svg;
    const used = wrap(amounts(p).join(', '), 'itm', 29, colW).slice(0, 2).length;
    if (text) s += para(x, y + 42 + used * 34 + 6, m.written ? text : text[0].toUpperCase() + text.slice(1), 'itm', 29, 34, colW, Math.max(1, Math.min(3, Math.floor((step - 82 - used * 34) / 34))), { fill: ink, op: 0.72 }).svg;
    s += '</g>';
  });
  const end = plural(m.days, 'day'), es = Math.min(330, fit(end, 'its', gw - 150));
  if (whole(m)) s += t(W - M, foot + 40, clip(whole(m), 'its', 46, gw), 'its', 46, { fill: ink, anchor: 'end', c: 'fade', d: 380 });
  s += rect(M, 1796 - 30, 30, 30, ink, 'class="pop" style="--d:500ms"') + t(W - M + es * 0.02, 1796, end, 'its', es, { fill: ink, anchor: 'end', c: 'rise', d: 400 });
  return s;
}

// February, after the theatre's "Октябрь" (c6ef92): the month up the side, a dated box for each thing done.
function mFebruary(m) {
  const [bg, ink, accent] = way([
    ['#ffffff', '#1a1a18', '#ff4a3f'],
    ['#18112e', '#fdeae7', '#ffaccc'],
    ['#ffe64c', '#1a1725', '#3822b7'],
    ['#c3e9fd', '#08283a', '#ab1554'],
    ['#163e34', '#f6f2da', '#caff65'],
  ], m.paletteOffset);
  const x0 = 356, x1 = W - M, gut = 30, cw = (x1 - x0 - gut) / 2, top = 170, foot = 1800;
  const es = entries(m, 12), rowsN = Math.max(3, Math.ceil(es.length / 2)), rh = (foot - top) / rowsN;
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  const vs = Math.min(fit(m.name, 'gb', foot - top + 30), 250 / (CAP + (/[pgyj]/.test(m.name) ? 0.2 : 0)));
  s += t(0, 0, m.name, 'gb', vs, { fill: accent, tf: `translate(${M - 12 + CAP * vs} ${foot}) rotate(-90)`, c: 'fade' });
  es.forEach((e, i) => {
    const x = x0 + Math.floor(i / rowsN) * (cw + gut), y = top + (i % rowsN) * rh, d = 150 + i * 60, room = Math.floor((rh - 176) / 31) + 1;
    s += `<g class="fade" style="--d:${d}ms">` + rect(x, y, cw, 5, ink) + t(x - 4, y + 92, String(e.day).padStart(2, '0'), 'gb', 96, { fill: accent }) + t(x + cw, y + 38, weekday(m, e.day), 'itm', 26, { fill: ink, anchor: 'end' });
    s += t(x, y + 132, clip(e.project, 'its', 28, cw), 'its', 28, { fill: ink }) + para(x, y + 166, e.text, 'itm', 27, 31, cw, Math.max(1, room), { fill: ink, op: 0.75 }).svg + '</g>';
  });
  return s;
}

// March, after "FCMA 20 ans" (4b9f42): a ruled sheet, a project in each band, a circle for each day on it; days in a row run together.
function mMarch(m) {
  const [bg, ink] = way([
    ['#8fd0bd', '#14201c'],
    ['#fec6d9', '#601530'],
    ['#ffb62f', '#321e06'],
    ['#272257', '#ccc6ff'],
    ['#182a22', '#f9efae'],
  ], m.paletteOffset);
  const x1 = W - M, gw = W - 2 * M, ps = m.rows.slice(0, 6);
  let s = rect(0, 0, W, H, bg) + furniture(0, ink), rules = '';
  const head = `${m.name} ${m.y}`, hs = fit(head, 'h', gw + 10), hb = 150 + CAPH * hs;
  s += t(M - hs * 0.04, hb, head, 'h', hs, { fill: ink, c: 'rise' });
  const y0 = hb + 44, rh0 = 84;
  rules += `M ${M} ${y0} H ${x1} M ${M} ${y0 + rh0} H ${x1} M ${M + gw / 3} ${y0} V ${y0 + rh0} M ${M + 2 * gw / 3} ${y0} V ${y0 + rh0} `;
  [plural(m.days, 'day'), counted(m), m.commits ? plural(m.commits, 'commit') : plural(m.prompts, 'prompt')].forEach((v, i) => { s += t(M + i * gw / 3 + (i ? 18 : 0), y0 + 58, clip(v, 'h', 46, gw / 3 - 26), 'h', 46, { fill: ink }); });
  const top = y0 + rh0, foot = 1800, rh = Math.min(330, (foot - top) / Math.max(1, ps.length)), pitch = (gw - 46) / (m.len - 1);
  ps.forEach((p, i) => {
    const y = top + i * rh, d = 180 + i * 90, cy = y + rh - 46, r = 23, N = oneLine(named(p.name), 'h', 62, gw * 0.78);
    rules += `M ${M} ${y + rh} H ${x1} `;
    s += t(M, y + 66, N.ls[0], 'h', N.size, { fill: ink, c: 'rise', d }) + t(x1, y + 50, plural(p.days, 'day'), 'h', 36, { fill: ink, anchor: 'end', c: 'fade', d });
    if (rh > 175) s += t(M, y + 106, clip(gist(m, p, 1), 'h', 29, gw), 'h', 29, { fill: ink, c: 'fade', d: d + 80 });
    const on = new Set(p.active);
    s += `<g fill="${ink}" class="fade" style="--d:${d + 160}ms">` + Array.from({ length: m.len }, (_, k) => k + 1).map((day) => {
      const cx = M + r + (day - 1) * pitch;
      return on.has(day) ? circle(cx.toFixed(1), cy, r, ink) : circle(cx.toFixed(1), cy, 4, ink);
    }).join('') + '</g>';
  });
  return s + path(rules, ink, 2.5);
}

// April, after "Stadttheater Zürich 1963" (46fcb7): red construction lines on blue, the projects larger line by line down to the month.
function mApril(m) {
  const [bg, guide, fg] = way([
    ['#1a72b8', '#ff4b3a', '#ffffff'],
    ['#4a197b', '#dba0ff', '#fff3cd'],
    ['#ae1535', '#ffb190', '#fff7e7'],
    ['#eff25b', '#708825', '#192514'],
    ['#092d36', '#32b494', '#a8f9e3'],
  ], m.paletteOffset);
  const x1 = W - M, gw = W - 2 * M, cols = [M, M + gw / 3, M + 2 * gw / 3, x1], foot = 1800;
  let s = rect(0, 0, W, H, bg), guides = cols.map((x) => `M ${x} 0 V ${H}`).join(' ') + ' ';
  const hr = (y) => { guides += `M 0 ${y} H ${W} `; };
  // From the foot up: the year, the month, then the projects, each smaller than the one under it.
  const ys = Math.min(fit(String(m.y), 'its', gw), 330 / capOf('its')); let y = foot, body = t(x1 + ys * 0.02, y, String(m.y), 'its', ys, { fill: fg, anchor: 'end', c: 'rise', d: 420 });
  hr(y); y -= capOf('its') * ys; hr(y); y -= 34;
  const ms = Math.min(fit(m.name, 'its', gw * 0.8), 190 / capOf('its'));
  body += t(x1, y, m.name, 'its', ms, { fill: fg, anchor: 'end', c: 'rise', d: 340 }); hr(y); y -= capOf('its') * ms * 1.06; hr(y); y -= 34;
  const ps = m.rows.slice(0, 5), sizes = [86, 66, 52, 42, 34];
  ps.forEach((p, i) => {
    const size = Math.min(sizes[i], fit(named(p.name), 'its', gw - 190));
    body += t(x1, y, named(p.name), 'its', size, { fill: fg, anchor: 'end', c: 'rise', d: 280 - i * 50 }) + t(M, y, plural(p.days, 'day'), 'itm', Math.max(29, size * 0.5), { fill: fg, c: 'fade', d: 280 - i * 50 });
    hr(y + 10); y -= size * 0.74 + 34;
  });
  // The room above: what was done, in three columns.
  const es = entries(m, 9), top = 176, room = y - top - 10, per = Math.ceil(es.length / 3), eh = room / Math.max(1, per), cw = gw / 3 - 26;
  es.forEach((e, i) => {
    const x = cols[Math.floor(i / per)] + (i >= per ? 14 : 0), ey = top + (i % per) * eh, ls = Math.max(1, Math.floor((eh - 86) / 32));
    body += `<g class="fade" style="--d:${420 + i * 40}ms">` + t(x, ey + 22, `${e.day} ${m.name}`, 'itm', 27, { fill: fg }) + t(x, ey + 55, clip(e.project, 'its', 27, cw), 'its', 27, { fill: fg }) + para(x, ey + 88, e.text, 'itm', 27, 32, cw, Math.min(5, ls), { fill: fg }).svg + '</g>';
  });
  hr(top - 24);
  return s + path(guides, guide, 2) + furniture(0, fg) + body;
}

// May, after "Native Sun, SXSW '19" (260ae6): the top project across the head, photographs and the dates under it, the month at the foot.
function mMay(m) {
  const [bg, ink, shadow, light] = way([
    ['#f6f5f1', '#e8131e', '#6d0209', '#ffd8d2'],
    ['#f6b6cf', '#401766', '#270e51', '#febdde'],
    ['#0c3535', '#c0ffd2', '#031a22', '#82e8da'],
    ['#ffdb74', '#40220b', '#531810', '#ffb959'],
    ['#192063', '#fce9bc', '#101145', '#cbc2ff'],
  ], m.paletteOffset);
  const x1 = W - M, gw = W - 2 * M, top = m.projects[0], split = M + 400;
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  const N = fitName(top ? named(top.name) : plural(m.days, 'day'), 'itm', gw, 330, 2, 0.88);
  s += setName(N, M - N.size * 0.04, 150, 'itm', { fill: ink });
  const y0 = 150 + N.h + 50 + N.tail, month = m.full, fs = Math.min(fit(`${month} ’${String(m.y).slice(2)}`, 'itm', gw - (month.length < 6 ? 260 : 0)), 270 / capOf('itm')), footTop = 1800 - capOf('itm') * fs - 44;
  const ph = (footTop - y0 - 20) / 2;
  s += photo('megaphone-stage', shadow, light, M, Math.round(y0), 360, Math.round(ph), 200) + photo('phone-room', shadow, light, M, Math.round(y0 + ph + 20), 360, Math.round(ph), 280);
  const es = entries(m, 7), eh = (footTop - y0) / Math.max(3, es.length); let rules = '';
  es.forEach((e, i) => {
    const y = y0 + i * eh, ls = Math.max(1, Math.floor((eh - 64) / 33) + 1);
    rules += `M ${split} ${y.toFixed(1)} H ${x1} `;
    s += `<g class="fade" style="--d:${240 + i * 60}ms">` + t(split, y + 38, `${String(m.i + 1).padStart(2, '0')}.${String(e.day).padStart(2, '0')}`, 'its', 29, { fill: ink }) + t(x1, y + 38, clip(e.project, 'its', 29, x1 - split - 120), 'its', 29, { fill: ink, anchor: 'end' });
    s += para(x1, y + 74, e.text, 'itm', 29, 33, x1 - split - 60, Math.min(4, ls), { fill: ink, anchor: 'end' }).svg + '</g>';
  });
  rules += `M ${split} ${footTop.toFixed(1)} H ${x1} `;
  s += path(rules, ink, 2.5);
  s += t(M - fs * 0.04, 1800, month, 'itm', fs, { fill: ink, c: 'rise', d: 300 }) + t(x1, 1800, `’${String(m.y).slice(2)}`, 'itm', fs, { fill: ink, anchor: 'end', c: 'rise', d: 380 });
  if (month.length < 6) { const a = M + tw(month, 'itm', fs) + 20, b = x1 - tw(`’${String(m.y).slice(2)}`, 'itm', fs) - 20; if (b - a > 90) s += photo('dog-sun', shadow, light, Math.round(a), Math.round(1800 - capOf('itm') * fs), Math.round(b - a), Math.round(capOf('itm') * fs), 420); }
  return s;
}

// June, after "La noche de los museos" (8115c5): three columns, a third of the month in each, its dates on their side in yellow.
function mJune(m) {
  const [bg, ink, accent] = way([
    ['#ffffff', '#1a1a18', '#ffe600'],
    ['#0f1239', '#f9f3dd', '#4f42bd'],
    ['#ffeac9', '#3e130b', '#ff8555'],
    ['#c6f4fd', '#072c46', '#4dbcb4'],
    ['#421236', '#ffe9f6', '#ad294e'],
  ], m.paletteOffset);
  const gw = W - 2 * M, gap = 30, cw = (gw - 2 * gap) / 3, foot = 1800;
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  // The month set large in the accent colour behind everything, up the sheet.
  const bs = Math.min(fit(m.full, 'gb', 1330), 330 / CAP);
  s += t(0, 0, m.full, 'gb', bs, { fill: accent, tf: `translate(${W / 2 + CAP * bs / 2} ${foot}) rotate(-90)`, c: 'fade' });
  const hs = fit(m.name, 'its', 520);
  s += t(M - hs * 0.04, 160 + capOf('its') * Math.min(hs, 170), m.name, 'its', Math.min(hs, 170), { fill: ink, c: 'rise' }) + lines(W - M, 186, [`${plural(m.days, 'day')} at work`, counted(m), m.commits && plural(m.commits, 'commit'), m.prompts && plural(m.prompts, 'prompt')].filter(Boolean), 'its', 30, 37, { fill: ink, anchor: 'end' });
  const cuts = [[1, 10], [11, 20], [21, m.len]];
  cuts.forEach(([a, b], k) => {
    const x = M + k * (cw + gap), top = [400, 520, 400][k], d = 150 + k * 120, label = `${a}–${Math.min(b, Math.max(a, m.last))}`, hit = (v) => v >= a && v <= b;
    const ns = Math.min(fit(label, 'gb', 250), (cw - 60) / CAP);
    s += rect(x + 54, top, cw - 54, 250, ink, `class="grow" style="--d:${d}ms"`) + t(0, 0, 'DAYS', 'its', 44, { fill: ink, tf: `translate(${x + 38} ${top + 250}) rotate(-90)`, c: 'fade', d });
    s += t(x + 54 + (cw - 54) / 2, top + 125 + CAP * Math.min(ns, fit(label, 'gb', cw - 84)) / 2, label, 'gb', Math.min(ns, fit(label, 'gb', cw - 84)), { fill: accent, anchor: 'middle', c: 'fade', d: d + 80 });
    // The projects of these days, then what was committed in them.
    const ps = m.rows.map((p) => ({ ...p, here: p.active.filter(hit).length })).filter((p) => p.here).sort((p, q) => q.here - p.here).slice(0, 3);
    let y = top + 300;
    ps.forEach((p) => {
      const N = wrap(named(p.name).replace(/-/g, '- '), 'its', 31, cw).map((l) => l.replace(/- /g, '-')).slice(0, 2);
      s += `<g class="fade" style="--d:${d + 160}ms">` + rect(x, y - 2, cw, 2.5, ink) + t(x, y + 32, plural(p.here, 'day'), 'itm', 27, { fill: ink }) + lines(x, y + 68, N, 'its', 31, 34, { fill: ink }) + '</g>';
      y += 68 + (N.length - 1) * 34 + 30;
    });
    if (!ps.length) s += t(x, y + 32, 'No project', 'itm', 29, { fill: ink });
    y += 10;
    m.done.filter((q) => hit(+q.date.slice(8))).forEach((q) => {
      const P = para(x, y + 58, quoted(q), 'itm', 27, 32, cw, 4, { fill: ink });
      if (P.bottom > foot) return;
      s += `<g class="fade" style="--d:${d + 240}ms">` + rect(x, y, cw, 1.5, ink) + t(x, y + 27, clip(`${+q.date.slice(8)} ${Mon(isoDate(q.date))}, ${named(q.row)}`, 'its', 25, cw), 'its', 25, { fill: ink }) + P.svg + '</g>';
      y = P.bottom + 24;
    });
  });
  return s;
}

// July, after the Maria Canals competition (63600d): the month in large white figures on the left, its projects' days on the right.
function mJuly(m) {
  const [bg, fg, accent] = way([
    ['#0d0d0d', '#ffffff', '#f0382b'],
    ['#e6ff47', '#162a1c', '#743881'],
    ['#2245af', '#fef1db', '#fffc5b'],
    ['#ffd2bc', '#421326', '#9a1536'],
    ['#162d23', '#b8fcb6', '#ffb06d'],
  ], m.paletteOffset);
  const gw = W - 2 * M, cw = (gw - 40) / 2, x2 = M + cw + 40, top = 380, foot = 1800, rh = (foot - top) / 4;
  let s = rect(0, 0, W, H, bg) + furniture(0, fg), rules = '';
  [[m.name, fg, String(m.y), accent], ['What you', fg, 'What you', fg], ['did', fg, 'worked on', fg]].forEach(([a, ca, b, cb], i) => {
    const y = 176 + i * 58;
    s += t(M, y, a, 'its', 42, { fill: i ? ca : accent, c: 'fade', d: i * 60 }) + t(x2, y, b, 'its', 42, { fill: cb, c: 'fade', d: i * 60 }); rules += `M ${M} ${y + 16} H ${W - M} `;
  });
  const left = [[m.days, m.days === 1 ? 'day with a commit or a prompt' : 'days with a commit or a prompt'], m.split ? [m.rows.length, `things in ${whole(m)}`] : [m.project_count, m.project_count === 1 ? 'project' : 'projects'], [m.commits, `${m.commits === 1 ? 'commit' : 'commits'}${[m.kinds.feature && plural(m.kinds.feature, 'feature'), m.kinds.fix && (m.kinds.fix === 1 ? '1 fix' : `${int(m.kinds.fix)} fixes`)].filter(Boolean).map((x, i) => (i ? ' and ' : ', ') + x).join('')}${m.kinds.feature || m.kinds.fix ? ' among them' : ''}`], [m.prompts, `prompts in ${plural(m.conversations, 'conversation')}`]].filter(([n]) => n);
  const ns = Math.min(200, ...left.map(([n]) => fit(int(n), 'its', cw)));
  const cell = (x, i, n, a, b) => { const y = top + i * rh; return t(x - ns * 0.04, y + capOf('its') * ns, int(n), 'its', ns, { fill: fg, c: 'rise', d: 120 + i * 80, count: n }) + `<g class="fade" style="--d:${260 + i * 80}ms">` + (a ? t(x, y + capOf('its') * ns + 60, clip(a, 'its', 32, cw), 'its', 32, { fill: fg }) : '') + para(x, y + capOf('its') * ns + (a ? 98 : 64), b, 'itm', 29, 35, cw - 10, 2, { fill: fg, op: 0.85 }).svg + '</g>'; };
  left.forEach(([n, b], i) => { s += cell(M, i, n, '', b); });
  m.rows.slice(0, 4).forEach((p, i) => { s += cell(x2, i, p.days, named(p.name), gist(m, p, 1)); });
  [1, 2, 3].forEach((i) => { rules += `M ${M} ${top + i * rh - 34} H ${W - M} `; });
  return s + path(rules, fg, 1.5, 'opacity="0.7"');
}

// August, after "Sep tem ber 03" (c6682c): the month broken down the sheet, its days a calendar where the days worked run into one black shape.
function mAugust(m) {
  const [bg, ink, other, reverse] = way([
    ['#c9ccca', '#111110', '#f4f5f3', '#ffffff'],
    ['#ffc36b', '#461444', '#fff6dc', '#fff0db'],
    ['#c6b6fa', '#23194f', '#faff7f', '#ffffff'],
    ['#142b47', '#fcc2cf', '#485794', '#182444'],
    ['#95dbc5', '#083836', '#fbf5b5', '#fffced'],
  ], m.paletteOffset);
  const x1 = W - M, gw = W - 2 * M, cw = gw / 7, top = 640, rows = Math.ceil((m.first + m.len) / 7), full = m.written && !PRIVATE, ch = Math.min(full ? 112 : 130, 690 / rows), lead = m.rows[0], on = new Set(m.active), hot = new Set(lead ? lead.active : []);
  let s = rect(0, 0, W, H, bg) + furniture(0, ink);
  // The name in three steps, as the reference breaks September.
  const cut = { January: ['Jan', 'u', 'ary'], February: ['Feb', 'ru', 'ary'], August: ['Au', 'gu', 'st'], September: ['Sep', 'tem', 'ber'], October: ['Oc', 'to', 'ber'], November: ['No', 'vem', 'ber'], December: ['De', 'cem', 'ber'] }[m.name] || [m.name], ns = 210;
  let nx = M - 10; cut.forEach((p, i) => { s += t(nx, 150 + CAPH * ns + i * 148, p, 'h', ns, { fill: ink, c: 'rise', d: i * 90 }); nx += tw(p, 'h', ns) * 0.62; });
  s += lines(x1, 180, [String(m.y), plural(m.days, 'day'), counted(m), m.commits ? plural(m.commits, 'commit') : '', m.prompts ? plural(m.prompts, 'prompt') : ''].filter(Boolean), 'h', 36, 44, { fill: ink, anchor: 'end' });
  let grid = ''; for (let i = 0; i <= 7; i++) grid += `M ${(M + i * cw).toFixed(1)} ${top} V ${top + rows * ch} `; for (let r = 0; r <= rows; r++) grid += `M ${M} ${top + r * ch} H ${x1} `;
  s += path(grid, ink, 1.5);
  // Days next to each other, across or down, join.
  const at = (d) => { const k = m.first + d - 1; return [k % 7, Math.floor(k / 7)]; }, mid = (d) => { const [c, r] = at(d); return [M + (c + 0.5) * cw, top + (r + 0.5) * ch]; }, rad = ch / 2 - 5;
  const shape = (set, col, d0) => { let a = '', b = ''; set.forEach((d) => { const [x, y] = mid(d); b += rect((x - cw / 2 + 5).toFixed(1), (y - rad).toFixed(1), (cw - 10).toFixed(1), (2 * rad).toFixed(1), col, `rx="${rad}"`); if (set.has(d + 1) && at(d)[0] < 6) a += rect(x.toFixed(1), (y - rad).toFixed(1), cw.toFixed(1), (2 * rad).toFixed(1), col); }); return `<g class="fade" style="--d:${d0}ms">${a}${b}</g>`; };
  s += shape(on, other, 260) + shape(hot, ink, 420);
  for (let d = 1; d <= m.len; d++) { const [x, y] = mid(d); s += t(x, y + 11, String(d), 'h', 31, { fill: hot.has(d) ? reverse : ink, anchor: 'middle', op: d > m.last ? 0.35 : undefined }); }
  let y = top + rows * ch + 56;
  if (lead) { s += rect(M, y - 25, 52, 30, ink, 'rx="15"') + t(M + 66, y, clip(named(lead.name), 'hb', 31, 400), 'hb', 31, { fill: ink }) + rect(M + gw * 0.6, y - 25, 52, 30, other, 'rx="15"') + t(M + gw * 0.6 + 66, y, 'everything else', 'h', 31, { fill: ink }); }
  // The projects under it, one to a rule.
  const ps = m.rows.slice(0, 5), py = y + 38, rh = (1806 - py) / Math.max(1, ps.length); let rules = '';
  ps.forEach((p, i) => {
    const ry = py + i * rh, N = oneLine(named(p.name), 'h', 42, gw * 0.43); rules += `M ${M} ${ry} H ${x1} `;
    s += `<g class="fade" style="--d:${420 + i * 70}ms">` + t(M, ry + rh / 2 + 13, N.ls[0], 'h', N.size, { fill: ink }) + told(M + gw * 0.45, ry + rh / 2 + 11, m, p, 'h', gw * 0.4, ink) + t(x1, ry + rh / 2 + 13, plural(p.days, 'day'), 'h', 36, { fill: ink, anchor: 'end' }) + '</g>';
  });
  return s + path(rules, ink, 1.5);
}

// September, after "Swiss Design" (f3a95f): a red block, the month, and a mountain that is the prompts of each day.
function mSeptember(m) {
  const [bg, ink, accent, grid, shadow, light, face, counter] = way([
    ['#ecebe7', '#1a1a18', '#f0150f', '#c4c3bd', '#2c2c2a', '#e9e8e3', '#141413', '#ffffff'],
    ['#ffd3b8', '#40102c', '#9a164d', '#e39d98', '#610e30', '#ff9956', '#390b2a', '#ffe8d2'],
    ['#d1edf9', '#0b254a', '#2146cb', '#a4c1dc', '#123577', '#e4fbff', '#051f52', '#ffffff'],
    ['#201839', '#f1e5ff', '#d9ff60', '#463957', '#522291', '#f4a8fe', '#180832', '#24193a'],
    ['#eee682', '#173d31', '#065743', '#c3be5b', '#173f36', '#b6e298', '#062d22', '#ffffff'],
  ], m.paletteOffset);
  const gw = W - 2 * M, key = (d) => `${m.month}-${String(d).padStart(2, '0')}`;
  let s = rect(0, 0, W, H, bg);
  s += path(`M ${W / 3} 0 V ${H} M ${2 * W / 3} 0 V ${H} M 0 480 H ${W} M 0 960 H ${W}`, grid, 1.5) + rect(2 * W / 3, 0, W / 3, 430, accent, 'class="grow"') + furniture(0, ink).replace(/(<text x="1016" y="95"[^>]*)fill="[^"]*"/, `$1fill="${counter}"`);
  const N = m.name.length > 6 ? { ls: [m.name.slice(0, -6) ? m.name.slice(0, m.name.length - 5) : m.name, m.name.slice(m.name.length - 5)] } : { ls: [m.name] }, size = Math.min(200, ...N.ls.map((l) => fit(l, 'its', 580)));
  N.ls.forEach((l, i) => { s += t(M - size * 0.05, 170 + capOf('its') * size + i * size * 0.9, l, 'its', size, { fill: ink, c: 'rise', d: i * 90 }); });
  let y = 170 + capOf('its') * size + (N.ls.length - 1) * size * 0.9 + (/[pgyj]/.test(N.ls[N.ls.length - 1]) ? 70 : 50);
  s += rect(M, y, 170, 10, accent, 'class="growx" style="--d:240ms"'); y += 74;
  s += lines(M, y, [clip(`${plural(m.days, 'day')}, ${counted(m)}.`, 'itm', 54, gw)], 'itm', 54, 60, { fill: ink, c: 'fade', d: 280 }); y += 76;
  m.rows.slice(0, 5).forEach((p, i) => {
    const PN = oneLine(named(p.name), 'its', 38, 430);
    s += `<g class="fade" style="--d:${340 + i * 70}ms">` + t(M, y, PN.ls[0], 'its', PN.size, { fill: ink }) + t(M + 450, y, plural(p.days, 'day'), 'itm', 32, { fill: ink }) + told(M + 590, y, m, p, 'itm', gw - 590, ink) + '</g>'; y += (m.written || m.split) && !PRIVATE ? 76 : 58;
  });
  // The mountain: a point for each day, as high as its prompts (or, in a month of commits only, its projects).
  const day = Array.from({ length: m.len }, (_, i) => i + 1), raw = day.map((d) => A.days[key(d)] || 0), vals = sum(raw) ? raw : day.map((d) => m.rows.filter((p) => p.active.includes(d)).length), mx = Math.max(1, ...vals), base = 1920, peakY = y + 60, floor = 1730;
  const px = day.map((_, i) => W * i / (m.len - 1)), py = vals.map((v) => floor - (floor - peakY) * Math.pow(v / mx, 0.7)), tex = TEXTURES.marble ? toned('tex:marble', shadow, light) : '', u = `mt${++UID}`;
  const outline = `M 0 ${base} L ${px.map((x, i) => `${x.toFixed(1)} ${py[i].toFixed(1)}`).join(' L ')} L ${W} ${base} Z`;
  s += `<clipPath id="${u}"><path d="${outline}"/></clipPath><g class="grow" style="--d:200ms"><g clip-path="url(#${u})">` + rect(0, 0, W, H, '#8d8c86') + (tex ? `<image href="${tex}" x="0" y="${H - 1080 * 1.2}" width="${W}" height="${1080 * 1.2}" preserveAspectRatio="xMidYMid slice"/>` : '');
  // Each peak has a dark face on its right, with a ragged ridge running down from the top.
  px.forEach((x, i) => {
    const l = py[i - 1] ?? base, r = py[i + 1] ?? base; if (py[i] > l || py[i] > r || vals[i] === 0) return;
    let e = i + 1; while (e < px.length - 1 && py[e + 1] >= py[e]) e++;
    if (e === i || e >= px.length) return;
    const h = base - py[i], rr = rng(i + 7), ridge = Array.from({ length: 7 }, (_, k) => `${(x + (rr() - 0.35) * h * 0.11 * (k + 1) / 2).toFixed(1)} ${(py[i] + h * (k + 1) / 7).toFixed(1)}`);
    s += `<path d="M ${x.toFixed(1)} ${py[i].toFixed(1)} L ${px.slice(i + 1, e + 1).map((a, k) => `${a.toFixed(1)} ${py[i + 1 + k].toFixed(1)}`).join(' L ')} L ${(px[e] || W).toFixed(1)} ${base} L ${ridge.slice().reverse().join(' L ')} Z" fill="${face}" opacity="0.82"/>`;
  });
  const top = vals.indexOf(mx); s += '</g></g>' + rect(0, 1806, W, H - 1806, face);
  const lx = Math.max(M, Math.min(W - M, px[top])), end = lx > W * 0.6;
  s += t(end ? lx - 24 : lx + 24, py[top] + (vals[top + (end ? -1 : 1)] > mx * 0.8 ? -20 : 4), `${niceDate(new Date(m.y, m.i, top + 1))}, ${sum(raw) ? plural(mx, 'prompt') : plural(mx, 'project')}`, 'its', 31, { fill: ink, anchor: end ? 'end' : 'start', c: 'fade', d: 600 }) + circle(px[top].toFixed(1), py[top].toFixed(1), 9, accent, 'class="pop" style="--d:600ms"');
  return s + furniture(0, ink, true, '#ffffff').slice(furniture(0, ink, false).length);
}

// October, after "Make or Break" (c29676): the projects in blue on torn highlighter, marked up by hand in red.
function mOctober(m) {
  const [bg, ink, marker, pen, tagInk] = way([
    ['#f4ece0', '#2316d8', '#dcff45', '#e2231a', '#ffffff'],
    ['#ffd5db', '#382241', '#ffa296', '#981137', '#fff5ea'],
    ['#d5e6fb', '#132d47', '#7bf0c9', '#b11b35', '#ffffff'],
    ['#1e1636', '#fff4de', '#7332a9', '#ff9c72', '#221531'],
    ['#fff1a6', '#123c35', '#f9b557', '#8c1955', '#fffae0'],
  ], m.paletteOffset);
  const gw = W - 2 * M, ps = m.rows.slice(0, 4), one = ps[0];
  let s = rect(0, 0, W, H, bg) + furniture(0, ink), marks = '', y = 250;
  const tag = whole(m) ? clip(`${whole(m)}, ${m.name} ${m.y}`, 'its', 44, gw - 44) : `${m.name} ${m.y}`, tagW = tw(tag, 'its', 44) + 44;
  // Each name on its own strip of highlighter, the edges torn.
  const strip = (x, top, w, h, seed) => { const r = rng(seed), j = () => (r() - 0.5) * 18; const up = Array.from({ length: 9 }, (_, i) => `${(x + w * i / 8).toFixed(0)} ${(top + j()).toFixed(0)}`), down = Array.from({ length: 9 }, (_, i) => `${(x + w * (8 - i) / 8).toFixed(0)} ${(top + h + j()).toFixed(0)}`); return `<path d="M ${up.join(' L ')} L ${down.join(' L ')} Z" fill="${marker}" class="growx" style="--d:${seed * 80}ms"/>`; };
  const caps = [190, 130, 104, 86], items = ps.map((p, i) => ({ p, N: fitName(named(p.name).toUpperCase(), 'gb', gw - 120, caps[i] * 2, i ? 1 : 2, 0.9, caps[i]) }));
  let body = '';
  items.forEach(({ p, N }, i) => {
    const w = Math.max(...N.ls.map((l) => tw(l, 'gb', N.size))), x = M + 30 + (i % 2) * 18;
    s += strip(x - 34, y - 28, w + 68, N.h + 56, i + 1);
    body += setName(N, x, y, 'gb', { fill: ink, d: 120 + i * 90 });
    const note = i ? plural(p.days, 'day') : `${plural(p.days, 'day')}!`;
    if (!i) { // the top one ringed by hand
      const cx = x + w / 2, cy = y + N.h / 2, rx = w / 2 + 50, ry = N.h / 2 + 46;
      marks += path(`M ${cx - rx * 0.7} ${cy - ry * 0.86} C ${cx + rx * 0.5} ${cy - ry * 1.3} ${cx + rx * 1.12} ${cy - ry * 0.6} ${cx + rx} ${cy + ry * 0.1} C ${cx + rx * 0.9} ${cy + ry * 1.1} ${cx - rx * 0.6} ${cy + ry * 1.25} ${cx - rx * 0.98} ${cy + ry * 0.2} C ${cx - rx * 1.1} ${cy - ry * 0.7} ${cx - rx * 0.2} ${cy - ry * 1.15} ${cx + rx * 0.42} ${cy - ry * 0.98}`, pen, 6, 'stroke-linecap="round" class="draw" pathLength="1" style="--d:700ms"');
      y += N.h + 70;
      body += t(x + 10, y + 46, note, 'hand', 78, { fill: pen, c: 'fade', d: 900 }) + para(x + 30 + tw(note, 'hand', 78), y + 40, about(p).join(', '), 'hand', 52, 50, gw - 80 - tw(note, 'hand', 78), 2, { fill: pen, c: 'fade', d: 950 }).svg;
      y += 116;
    } else {
      const room = gw - (x - M) - w - 50, txt = room > 150 ? t(x + w + 48, y + N.h * 0.86, note, 'hand', 60, { fill: pen, c: 'fade', d: 900 + i * 60 }) : '';
      body += txt; marks += squiggle(x, x + w, y + N.h + 14, pen, 4); y += N.h + 76;
    }
  });
  s = s + rect(M, 150, tagW, 62, ink, 'class="pop"') + t(M + 22, 196, tag, 'its', 44, { fill: tagInk }) + body + marks;
  // The running order: what was done, by date.
  const box = `${plural(m.days, 'day')} of work`, bw = tw(box, 'its', 42) + 44; y += 14;
  s += `<rect x="${M}" y="${y}" width="${bw}" height="66" fill="none" stroke="${ink}" stroke-width="3" stroke-dasharray="8 7"/>` + t(M + 22, y + 48, box, 'its', 42, { fill: ink }); y += 124;
  const es = entries(m, 9), lh = 40, dx = 170; let shown = 0, first = y;
  for (const e of es) {
    const P = para(M + dx, y, e.text.includes(e.project) ? e.text : `${e.project}: ${e.text[0].toLowerCase() === e.text[0] || /^(?:[A-Z]{2}|I\b)/.test(e.text) ? e.text : e.text[0].toLowerCase() + e.text.slice(1)}`, 'itm', 33, lh, gw - dx - 40, 2, { fill: ink });
    if (P.bottom > 1796) break;
    s += `<g class="fade" style="--d:${420 + shown * 60}ms">` + t(M + 30, y, niceDate(new Date(m.y, m.i, e.day)), 'its', 33, { fill: ink }) + P.svg + '</g>'; y = P.bottom + 54; shown++;
  }
  if (shown > 1) s += path(`M ${M + 14} ${first - 30} H ${M} V ${y - 50} H ${M + 14}`, pen, 4, 'class="draw" pathLength="1" style="--d:1000ms"');
  return s;
}

// November, after the "QMStd" stack (c4b9c1): a sheet for each project, the one worked on most in front.
function mNovember(m) {
  const [bg, ink, ...cols] = way([
    ['#0c0c0c', '#141413', '#ff4a43', '#ffb9c4', '#e79bf2', '#8fc4a4', '#f7ee5c', '#9a78f0'],
    ['#132e2d', '#0b2523', '#e3fa5c', '#8cddaa', '#5dbbbc', '#9dd5fa', '#c4b4fa', '#fbb7c8'],
    ['#451126', '#2e0c21', '#ffcbe3', '#f68cb1', '#ffab76', '#ffda61', '#eaf4a5', '#a9c8a9'],
    ['#211856', '#181337', '#93d3ff', '#85aaff', '#cb96fa', '#f6b5fb', '#ffe3b5', '#fff888'],
    ['#37251a', '#281c12', '#fff4db', '#f4cb83', '#f3aa69', '#fa916b', '#ed867d', '#c2aa98'],
  ], m.paletteOffset);
  const ps = m.rows.slice(0, 6), n = ps.length, dx = 26, dy = 122, gw = W - 2 * M, sw = gw - dx * (n - 1), top = 260 + dy * (n - 1), foot = 1806;
  let s = rect(0, 0, W, H, bg) + furniture(0, '#ffffff');
  s += t(M, 220, `${m.name} ${m.y}`, 'its', 76, { fill: '#ffffff', c: 'rise' }) + (whole(m) ? t(W - M, 220, clip(whole(m), 'its', 46, gw - tw(`${m.name} ${m.y}`, 'its', 76) - 40), 'its', 46, { fill: '#ffffff', anchor: 'end', c: 'fade' }) : '');
  ps.slice().reverse().forEach((p, k) => {
    const i = n - 1 - k, x = M + i * dx, y = top - i * dy, d = 120 + k * 110;
    s += `<g class="drop" style="--d:${d}ms">` + rect(x, y, sw, foot - y - i * 34, cols[i]);
    const N = fitName(named(p.name), 'its', i ? sw - 230 : sw - 60, i ? 76 : 280, i ? 1 : 2, 0.9, i ? 74 : 240);
    if (i) s += t(x + 26, y + 84, N.ls[0], 'its', N.size, { fill: ink }) + t(x + sw - 26, y + 82, plural(p.days, 'day'), 'itm', 38, { fill: ink, anchor: 'end' });
    else {
      const ny = y + 34 + N.h + 40, lx = x + 250, rw = x + sw - 30 - lx;
      s += N.ls.map((l, j) => t(x + 26 - N.size * 0.03, y + 34 + N.k * N.size + j * N.size * N.pitch, l, 'its', N.size, { fill: ink })).join('');
      s += rect(x + 30, ny, sw - 60, 3, ink);
      const big = plural(p.days, 'day'), vs = Math.min(fit(big, 'its', foot - ny - 70), 190 / capOf('its'));
      s += t(0, 0, big, 'its', vs, { fill: ink, tf: `translate(${x + 30 + capOf('its') * vs} ${foot - 34}) rotate(-90)` });
      let ly = ny + 46;
      amounts(p).slice(1).concat(about(p).length ? [about(p).join(', ')] : []).forEach((a) => { const P = para(lx, ly, a, 'its', 34, 40, rw, 2, { fill: ink }); s += P.svg + rect(lx, P.bottom + 16, rw, 2, ink); ly = P.bottom + 58; });
      const own = m.done.filter((q) => q.row === p.name);
      for (const e of m.split ? [...own, ...m.done.filter((q) => !own.includes(q))] : own) { const P = para(lx, ly, quoted(e), 'itm', 31, 37, rw, 3, { fill: ink }); if (P.bottom > foot - 50) break; s += P.svg + rect(lx, P.bottom + 16, rw, 1.5, ink); ly = P.bottom + 56; }
    }
    s += '</g>';
  });
  return s;
}

// December, after "Concentration" (ee44e8): the month up the side in orange, a disc for each day, a photograph at the foot.
function mDecember(m) {
  const [bg, ink, hot, shadow, light, number = hot] = way([
    ['#cdbb9e', '#1b1712', '#ee3a0c', '#1b1510', '#dccbad'],
    ['#b6dafe', '#121e49', '#3236b6', '#08163a', '#95cde4', '#b6dafe'],
    ['#401126', '#ffdccc', '#ff9a65', '#300819', '#ffbdad'],
    ['#dae697', '#152e25', '#006455', '#0a332b', '#edeec5', '#dae697'],
    ['#201e43', '#f4efff', '#f5d54b', '#110d2a', '#bfa8ef'],
  ], m.paletteOffset);
  const x1 = W - M, colX = 330, gw = x1 - colX, top = 160, foot = 1806;
  let s = rect(0, 0, W, H, bg) + path(`M ${colX - 34} 0 V ${H} M ${colX - 20} 0 V ${H} M ${colX + gw / 2 + 8} 0 V 1130 M 0 ${top - 24} H ${W}`, ink, 1.5) + furniture(0, ink);
  const vs = Math.min(fit(m.full, 'its', foot - top), 210 / capOf('its'));
  s += t(0, 0, m.full, 'its', vs, { fill: hot, tf: `translate(${M} ${top}) rotate(90)`, c: 'fade' }).replace(`translate(${M} ${top})`, `translate(${M + 6} ${top})`);
  // The month's days, seven to a row.
  const dw = gw / 2 - 20, p7 = dw / 7, rows = Math.ceil((m.first + m.len) / 7), on = new Set(m.active); let discs = '';
  for (let d = 1; d <= m.len; d++) { const k = m.first + d - 1, cx = colX + (k % 7 + 0.5) * p7, cy = top + (Math.floor(k / 7) + 0.5) * p7; discs += on.has(d) ? circle(cx.toFixed(1), cy.toFixed(1), (p7 * 0.5).toFixed(1), hot) : d <= m.last ? circle(cx.toFixed(1), cy.toFixed(1), 6, ink) : circle(cx.toFixed(1), cy.toFixed(1), 5, 'none', `stroke="${ink}" stroke-width="1.5"`); }
  s += `<g class="fade" style="--d:200ms">${discs}</g>`;
  const hx = colX + gw / 2 + 28;
  s += lines(hx, top + 46, [`${plural(m.days, 'day')}${m.last < m.len ? ' so far' : ''},`, clip(counted(m), 'its', 46, x1 - hx)], 'its', Math.min(50, fit(`${plural(m.days, 'day')} so far,`, 'its', x1 - hx)), 52, { fill: ink, c: 'rise', d: 120 }) + lines(hx, top + 150, [m.commits && plural(m.commits, 'commit'), m.prompts && plural(m.prompts, 'prompt')].filter(Boolean), 'itm', 34, 42, { fill: ink, c: 'fade', d: 200 });
  // The projects in two columns of small text.
  const ps = m.rows.slice(0, 4), py = top + rows * p7 + 66, cw = gw / 2 - 26; let low = py;
  [0, 1].forEach((c) => { let y = py; ps.filter((_, i) => i % 2 === c).forEach((p, j) => {
    const x = c ? hx : colX, N = oneLine(named(p.name), 'its', 36, cw), list = about(p).length ? about(p).join(', ') : '', q = PRIVATE ? null : m.done.find((e) => e.row === p.name);
    s += `<g class="fade" style="--d:${280 + (c + j * 2) * 80}ms">` + t(x, y, N.ls[0], 'its', N.size, { fill: ink }); let P = para(x, y + 38, amounts(p).join(', '), 'itm', 28, 33, cw, 2, { fill: ink }); s += P.svg;
    if (q || list) { P = para(x, P.bottom + 38, q ? q.text : list, 'itm', 28, 33, cw, 3, { fill: ink }); s += P.svg; }
    s += '</g>'; y = P.bottom + 62; low = Math.max(low, y);
  }); });
  const fy = Math.min(1240, low - 10);
  s += photo('cat-window', shadow, light, colX, Math.round(fy), gw, Math.round(foot - fy), 300);
  s += t(colX + 18, foot - 22, String(m.i + 1), 'its', 300, { fill: number, c: 'rise', d: 420 });
  return s;
}

// The kinds of work, after "Having thought, decide" (8535f3): a grid of fine lines with a kind at each step, its disc as large
// as its days. A year of one kind is told by what the commits were: features, fixes. At the foot how many kinds there were, the figure cut into slices.
const REST = 'Everything else', GIVEN = WORK.types.filter((g) => g.name !== REST);
const EVERY = GIVEN.length > 1 ? GIVEN : WORK.kinds.length > 1 ? WORK.kinds : GIVEN.length && WORK.rows.length < 2 ? GIVEN : WORK.rows.map((p) => ({ ...p, name: named(p.name) })), KINDS = EVERY.slice(0, 9);
function mTypes() {
  const bg = '#f3f3f4', ink = '#2a14ff', n = KINDS.length, x1 = W - M, gw = W - 2 * M, cw = gw / 5, top = 400, foot = 1210, rh = Math.min(260, (foot - top) / n), mx = KINDS[0].days;
  let s = rect(0, 0, W, H, bg) + furniture(0, ink), rules = '', nodes = '';
  s += lines(M - 4, 236, ['The kinds', 'of work —'], 'itm', 104, 98, { fill: ink, c: 'rise' });
  for (let c = 1; c < 5; c++) rules += `M ${(M + c * cw).toFixed(1)} ${top} V ${foot + 60} `;
  // Where each kind's words start, and which cell holds its disc.
  const at = [[0, 4], [2, 1], [0, 3], [2, 0], [1, 4], [2, 1], [0, 4]], rMax = Math.min(cw / 2 - 10, Math.max(rh / 2 - 8, 60));
  KINDS.forEach((g, i) => {
    const y = top + i * rh, [a, c] = at[i % 7], d = 160 + i * 90, x = M + a * cw + (a ? 14 : 0), big = Math.min(i ? 62 : 78, rh * 0.5, fit(g.name, 'itm', (c > a ? (c - a) * cw : x1 - x) - 30));
    rules += `M ${M} ${y.toFixed(1)} H ${x1} `;
    for (let k = 1; k < 5; k++) nodes += rect((M + k * cw - 7).toFixed(1), (y - 7).toFixed(1), 14, 14, ink, 'rx="3"');
    const r = Math.max(8, rMax * Math.sqrt(g.days / mx));
    s += circle((M + (c + 0.5) * cw).toFixed(1), (y + rh / 2).toFixed(1), r.toFixed(1), ink, `class="pop" style="--d:${d}ms"`);
    const much = `${plural(g.days, 'day')}, ${g.project_count ? plural(g.project_count, 'project') : g.commits ? plural(g.commits, 'commit') : plural(g.prompts, 'prompt')}`, by = y + (rh - capOf('itm') * big - 42) / 2 + capOf('itm') * big;
    s += `<g class="fade" style="--d:${d}ms">` + rect((x - 6).toFixed(1), (y + 10).toFixed(1), (Math.max(tw(g.name, 'itm', big), tw(much, 'itm', 31)) + 14).toFixed(1), (rh - 20).toFixed(1), bg) + t(x.toFixed(1), by.toFixed(1), g.name, 'itm', big, { fill: ink }) + t(x.toFixed(1), (by + 40).toFixed(1), much, 'itm', 31, { fill: ink }) + '</g>';
  });
  s = s.replace(rect(0, 0, W, H, bg), rect(0, 0, W, H, bg) + path(rules, ink, 2) + `<g class="fade">${nodes}</g>`);
  // The figure: whole in the middle, a slice of it on each side.
  const fig = String(EVERY[0].active ? n : EVERY.length), fs = 480 / capOf('its'), fw = tw(fig, 'its', fs), base = 1806, slice = (gw - fw) / 4 - 14;
  const cut = (x, w, dx, sc, d) => { const u = `ks${++UID}`; return `<clipPath id="${u}"><rect x="${x.toFixed(1)}" y="1200" width="${w.toFixed(1)}" height="620"/></clipPath><g clip-path="url(#${u})">` + t(dx.toFixed(1), base, fig, 'its', fs * sc, { fill: ink, c: 'rise', d }) + '</g>'; };
  const mid = M + 2 * (slice + 14) + 0;
  s += t(mid.toFixed(1), base, fig, 'its', fs, { fill: ink, c: 'rise', d: 200 });
  [[0, 0.84], [1, 0.92]].forEach(([k, sc]) => {
    const xl = M + k * (slice + 14), xr = x1 - slice - k * (slice + 14), w = fw * sc;
    s += cut(xl, slice, xl - w * 0.06, sc, 320 + (1 - k) * 90) + cut(xr, slice, xr + slice - w * 0.94, sc, 320 + (1 - k) * 90);
  });
  const R0 = (fw * 1.15) / 2; [-1, 0, 1].forEach((k) => { s += circle((mid + fw / 2 + k * fw * 0.55).toFixed(1), (base - 250).toFixed(1), Math.min(R0 + 60, 300).toFixed(1), 'none', `stroke="${ink}" stroke-width="1.5" opacity="0.6" class="fade" style="--d:600ms"`); });
  return s;
}

// Who the work was for, after "hello, let's talk about margins" (49d5bc): the first of them up the side in its boxes, how many
// there were at its foot, what was done for each above a photograph.
const companyNo = (g, i) => (g.row ? named(g.name) : PRIVATE && g.name !== REST ? `Company ${i + 1}` : g.name);
function mCompanies() {
  const bg = '#e2ded0', red = '#ff2a00', x1 = W - M, named1 = WORK.companies.filter((g) => g.name !== REST), given = named1.length === 1 && named1[0].name === 'Own projects' ? [] : named1, asRow = (p) => ({ ...p, row: true, projects: [], project_count: 0 });
  // With one company, or none but their own, the boxes hold what was worked on.
  const real = given.length ? given : WORK.rows.map(asRow), all = (given.length > 1 ? WORK.companies : WORK.rows.map(asRow)).slice(0, 6 - (given.length > 1)), colW = 236, x0 = M + colW + 16, gw = x1 - x0, top = 160, foot = 1806, gap = 14;
  let s = rect(0, 0, W, H, bg) + furniture(0, red), boxes = '';
  const box = (x, y, w, h) => { boxes += `M ${x} ${y} h ${w} v ${h} h ${-w} Z `; };
  // Up the side: the first name, the second in smaller letters, and the count.
  const cs = Math.min(fit(String(real.length), 'its', colW + 10), 250 / capOf('its')), cy = foot - capOf('its') * cs - 24, side = cy - gap - top, h1 = side * (real.length > 1 ? 0.66 : 1);
  const up = (label, y, h, wide, d) => { const z = Math.min(fit(label, 'its', h + 6), wide / capOf('its')); return t(0, 0, label, 'its', z, { fill: red, tf: `translate(${M + 2} ${y}) rotate(90)`, c: 'fade', d }); };
  s += up(companyNo(real[0], 0), top, h1, colW - 22, 80); box(M, top, colW, h1 / 2 - gap / 2); box(M, top + h1 / 2 + gap / 2, colW, h1 / 2 - gap / 2);
  if (real[1]) { s += up(companyNo(real[1], 1), top + h1 + gap, side - h1 - gap, 110, 180); box(M, top + h1 + gap, colW, side - h1 - gap); }
  s += t(M - cs * 0.04, foot, String(real.length), 'its', cs, { fill: red, c: 'rise', d: 260 }); box(M, cy, colW, foot - cy);
  // Each of them, with its largest projects.
  s += lines(x0 + 2, top + 56, given.length ? ['Who you', 'worked for.'] : ['Where your', 'days went.'], 'its', 80, 78, { fill: red, c: 'rise' });
  let y = top + 220;
  all.forEach((g, i) => {
    const names = []; let seen = new Set();
    g.projects.forEach((p) => { const v = PRIVATE ? projectNo(p.name) : p.name; if (v !== g.name && !seen.has(v) && v !== 'Another project') { seen.add(v); names.push(v); } });
    const most = i ? 2 : 4; let k = Math.min(names.length, 12); const textOf = () => names.slice(0, k).join(', ') + (g.project_count > k && k ? ` and ${g.project_count - k} more` : '');
    while (k > 1 && wrap(textOf(), 'itm', 31, gw - 24).length > most) k--;
    const body = wrap(g.row ? about(g).join(', ') || amounts(g).slice(1).join(', ') : k ? textOf() : plural(g.project_count, 'project'), 'itm', 31, gw - 24).slice(0, most);
    s += `<g class="fade" style="--d:${200 + i * 90}ms">` + t(x0 + 4, y + 40, clip(companyNo(g, i), 'its', 42, gw - 190), 'its', 42, { fill: red }) + t(x1 - 4, y + 40, plural(g.days, 'day'), 'its', 42, { fill: red, anchor: 'end' }) + lines(x0 + 4, y + 82, body, 'itm', 31, 37, { fill: red }) + '</g>';
    const h = 82 + (body.length - 1) * 37 + 22; box(x0, y, gw, h); y += h + gap;
  });
  box(x0, top, gw / 2 - gap / 2, 206); box(x0 + gw / 2 + gap / 2, top, gw / 2 - gap / 2, 206);
  s += photo('hand-sea', '#1c1c1c', '#d6d6d6', x0, Math.round(y), gw, Math.round(foot - y), 320);
  return s + path(boxes, red, 1.5, 'opacity="0.75"');
}

// The project of the year, after "bauhaus, form follows human" (b72a83): its name across the fold, a red disc cut by it as large
// as its share of the days, and on the black a light for each day it was worked on.
function mProject() {
  const p = WORK.projects[0], red = '#e63b24', cream = '#f1e9e0', ink = C.ink, half = 600, x1 = W - M, all = new Set(WORK.projects.flatMap((q) => q.active)).size;
  let s = rect(0, 0, W, H, cream) + path(`M ${half} 0 V 1130`, ink, 1.5) + furniture(0, ink);
  s += t(M, 190, WORK.project_count > 1 ? 'You worked most on' : 'You worked on one thing', 'its', 46, { fill: ink, c: 'fade' });
  const N = fitName(named(p.name), 'its', W - 2 * M, 430, 3, 0.86);
  s += setName(N, M - N.size * 0.04, 230, 'its', { fill: ink });
  const y0 = 230 + N.h + 60 + N.tail * 0.7, r = Math.min(350, (1480 - y0) / 2), cy = y0 + r;
  const u = `pj${++UID}`;
  s += `<clipPath id="${u}"><rect x="0" y="0" width="${half}" height="${H}"/></clipPath><g clip-path="url(#${u})">` + circle(half, cy, r, red, 'class="pop"') + '</g>';
  const pc = share(p.days, Math.max(all, 1)); s += t(half - 26, cy + 40, pc, 'its', Math.min(150, fit(pc, 'its', r - 60)), { fill: '#ffffff', anchor: 'end', c: 'fade', d: 300 }) + t(half - 28, cy + 92, 'of the year’s', 'itm', 32, { fill: '#ffffff', anchor: 'end', c: 'fade', d: 360 }) + t(half - 28, cy + 130, 'working days', 'itm', 32, { fill: '#ffffff', anchor: 'end', c: 'fade', d: 360 });
  // The right side: from when to when, and how much.
  const fx = half + 30; let y = y0 + 40;
  [['from', niceDate(isoDate(p.first))], ['to', niceDate(isoDate(p.last))]].forEach(([a, b], i) => { s += t(fx, y, a, 'itm', 32, { fill: red, c: 'fade', d: 200 }) + t(fx, y + 62, b, 'its', 62, { fill: ink, c: 'rise', d: 200 + i * 80 }) + rect(fx, y + 88, 70, 3, ink); y += 144; });
  amounts(p).forEach((a, i) => { s += t(fx, y, a, 'its', 42, { fill: ink, c: 'fade', d: 360 + i * 60 }); y += 52; });
  const by = Math.max(cy + r, y) + 20, d0 = new Date(+YEAR, 0, 1, 12), on = new Set(p.active);
  s += rect(half, by, W - half, H - by, ink);
  // A light for each day of the year, a column for each week.
  const weeks = 27, gx = (x1 - fx) / 14, start = isoDate(DATA.start), total = daysApart(start, isoDate(DATA.end)) + 1, cols = 14, cell = Math.min(gx, (1800 - by - 60) / Math.ceil(total / cols)); let dots = '';
  for (let i = 0; i < Math.min(total, 366); i++) { const iso = new Date(start.getTime() + i * 864e5), key = `${iso.getFullYear()}-${String(iso.getMonth() + 1).padStart(2, '0')}-${String(iso.getDate()).padStart(2, '0')}`, cx = fx + (i % cols + 0.5) * gx, dy = by + 44 + (Math.floor(i / cols) + 0.5) * cell; dots += circle(cx.toFixed(1), dy.toFixed(1), on.has(key) ? (cell * 0.38).toFixed(1) : 2.4, '#ffffff'); }
  s += `<g class="fade" style="--d:420ms">${dots}</g>`;
  // The left foot: what it was about.
  let ly = Math.max(cy + r, y) + 70; const list = about(p).length ? about(p) : WORK.projects.slice(1, 6).map((q) => `${named(q.name)}, ${plural(q.days, 'day')}`);
  s += t(M, ly, about(p).length ? 'mostly' : 'then', 'itm', 32, { fill: red }); ly += 46;
  const lh = Math.min(48, (1790 - ly) / Math.max(1, list.length - 1));
  s += lines(M, ly, list.map((l) => clip(l, 'its', 40, half - M - 30)), 'its', 40, lh, { fill: ink, c: 'fade', d: 420 });
  s += rect(0, H - 90, half, 90, cream);
  return s + furniture(0, ink).slice(furniture(0, ink, false).length).replace(/(text-anchor="end" )fill="[^"]*"/, '$1fill="#ffffff"');
}

// The year's topics, after the pill stacks (752e32, 87ad54): the words the year was about, each a pill, larger the more it came up.
function mTopics() {
  const bg = '#0b0b0b', gw = W - 2 * M + 40, pal = [['#ffef1f', '#0b0b0b'], ['#ff1f1f', '#ffffff'], ['#ffffff', '#0b0b0b'], ['#2ee65a', '#0b0b0b'], ['#8a4dff', '#ffffff'], ['#ff6a13', '#0b0b0b'], ['#ff9ad5', '#0b0b0b'], ['#1c2bff', '#ffffff']];
  const all = WORK.topics, mx = Math.max(1, all[0].count), top = 470, foot = 1730, gap = 12;
  let s = rect(0, 0, W, H, bg) + furniture(0, '#ffffff');
  s += lines(M, 150 + capOf('its') * 108, ['What your year', 'was about'], 'its', 108, 104, { fill: '#ffffff', c: 'rise' });
  // Rows of equal height, the largest topics in the middle of the stack; as many as the sheet holds.
  const layout = (k) => {
    const rows = []; let cur = [], w = 0, size = 0;
    all.slice(0, 30).forEach((o) => {
      const z = size || Math.round(k * (0.36 + 0.64 * Math.sqrt(o.count / mx))), pw = tw(o.topic, 'itm', z) + z * 1.05;
      if (cur.length && w + gap + pw > gw) { rows.push({ cur, w, size }); cur = []; w = 0; size = 0; const z2 = Math.round(k * (0.36 + 0.64 * Math.sqrt(o.count / mx))); cur = [{ ...o, pw: Math.min(gw, tw(o.topic, 'itm', z2) + z2 * 1.05) }]; w = cur[0].pw; size = z2; return; }
      size = z; cur.push({ ...o, pw: Math.min(gw, pw) }); w += (cur.length > 1 ? gap : 0) + pw;
    });
    if (cur.length) rows.push({ cur, w, size });
    return rows;
  };
  let k = 190, rows; for (; k > 60; k -= 4) { rows = layout(k); if (sum(rows.map((r) => r.size * 1.46 + gap)) <= foot - top && rows.every((r) => r.w <= gw + 1)) break; }
  const order = []; rows.forEach((r, i) => (i % 2 ? order.push(r) : order.unshift(r)));
  const tall = sum(rows.map((r) => r.size * 1.46 + gap)); let y = top + (foot - top - tall) / 2, n = 0;
  order.forEach((r) => {
    let x = W / 2 - r.w / 2; const h = r.size * 1.46;
    r.cur.forEach((o) => {
      const line3 = n % 6 === 4, [fill, ink] = line3 ? ['none', '#ffffff'] : pal[(n * 3 + SEED) % pal.length];
      s += `<g class="pop" style="--d:${n * 45}ms">` + `<rect x="${(x + 1.5).toFixed(1)}" y="${y.toFixed(1)}" width="${(o.pw - 3).toFixed(1)}" height="${h.toFixed(1)}" rx="${(h / 2).toFixed(1)}" fill="${fill}"${line3 ? ' stroke="#ffffff" stroke-width="3"' : ''}/>`
        + (PRIVATE ? rect((x + r.size * 0.52).toFixed(1), (y + h / 2 - r.size * 0.16).toFixed(1), (o.pw - r.size * 1.04).toFixed(1), (r.size * 0.32).toFixed(1), ink, `rx="${(r.size * 0.08).toFixed(1)}"`) : t((x + o.pw / 2).toFixed(1), (y + h / 2 + r.size * 0.26).toFixed(1), o.topic, 'itm', r.size, { fill: ink, anchor: 'middle' })) + '</g>';
      x += o.pw + gap; n++;
    });
    y += h + gap;
  });
  return s + t(M, 1800, PRIVATE ? 'Larger means it came up more. The words are kept back.' : `Larger means it came up more. ${all[0].topic[0].toUpperCase() + all[0].topic.slice(1)} did ${int(all[0].count)} times.`, 'itm', 32, { fill: '#ffffff', c: 'fade', d: 600 });
}

// The timeline, after the graduation show's "13" (ab73fa): the year as a technical drawing on blue, a line for each project
// from its first day to its last, with a tick for each day worked on.
function mTimeline() {
  const bg = '#1b4aa8', fg = '#ffffff', x0 = M, x1 = W - M, gw = x1 - x0, d0 = isoDate(DATA.start), d1 = isoDate(DATA.end), first = new Date(d0.getFullYear(), d0.getMonth(), 1, 12), last = new Date(d1.getFullYear(), d1.getMonth() + 1, 0, 12);
  const span = Math.max(1, daysApart(first, last)), at = (d) => x0 + gw * daysApart(first, d) / span, ps = WORK.rows.slice().sort((a, b) => (a.first < b.first ? -1 : a.first > b.first ? 1 : b.days - a.days));
  let s = rect(0, 0, W, H, bg) + furniture(0, fg);
  // The year drawn as an outline, between its construction lines.
  const ys = fit(YEAR, 'its', 560), yb = 170 + capOf('its') * ys;
  s += t(M - ys * 0.03, yb, YEAR, 'its', ys, { c: 'rise' }).replace('<text ', `<text fill="none" stroke="${fg}" stroke-width="3" `);
  let guides = `M 0 170 H ${W} M 0 ${yb.toFixed(1)} H ${W} `;
  s += lines(x1, 170 + 44, ['Everything you', 'worked on'], 'its', 46, 52, { fill: fg, anchor: 'end', c: 'fade', d: 120 }) + t(x1, yb - 14, WORK.split ? clip(whole(WORK), 'itm', 29, 420) : WORK.project_count > ps.length ? `The ${ps.length} longest of ${int(WORK.project_count)} projects` : plural(ps.length, 'project'), 'itm', 29, { fill: fg, anchor: 'end', c: 'fade', d: 180 });
  const top = yb + 84, foot = 1770, rh = Math.min(260, (foot - top) / Math.max(1, ps.length)), bottom = top + rh * ps.length;
  for (let mo = new Date(first); mo <= last; mo = new Date(mo.getFullYear(), mo.getMonth() + 1, 1, 12)) {
    const x = at(mo), next = new Date(mo.getFullYear(), mo.getMonth() + 1, 1, 12), w = (next > last ? x1 : at(next)) - x, label = w > 70 ? Mon(mo) : MONTH[mo.getMonth()][0];
    guides += `M ${x.toFixed(1)} ${(yb + 24).toFixed(1)} V ${bottom.toFixed(1)} `;
    s += t(x + 8, yb + 56, label, 'its', 30, { fill: fg }) + `<path d="M ${(x - 7).toFixed(1)} ${(bottom - 2).toFixed(1)} h 14 l -7 12 Z" fill="${fg}"/>`;
  }
  guides += `M ${x1} ${(yb + 24).toFixed(1)} V ${bottom.toFixed(1)}`;
  s += path(guides, fg, 1.5, 'opacity="0.45"');
  const ns = Math.min(52, rh * 0.36, ...ps.map((p) => fit(`${named(p.name)}  ${plural(p.days, 'day')}`, 'its', gw - 10))), bh = Math.min(80, rh * 0.32), dayW = Math.max(3, gw / span);
  ps.forEach((p, i) => {
    const y = top + i * rh, xa = at(isoDate(p.first)), xb = at(isoDate(p.last)), cy = y + ns + 16 + bh / 2, d = 160 + i * 60;
    const label = `${named(p.name)}`, extra = plural(p.days, 'day'), lw = tw(label, 'its', ns) + 14 + tw(extra, 'itm', ns), lx = Math.max(x0, Math.min(xa, x1 - lw));
    s += `<g class="fade" style="--d:${d}ms">` + rect((lx - 6).toFixed(1), (y + 4).toFixed(1), (lw + 12).toFixed(1), (ns + 6).toFixed(1), bg) + t(lx.toFixed(1), y + ns, label, 'its', ns, { fill: fg }) + t((lx + lw).toFixed(1), y + ns, extra, 'itm', ns, { fill: fg, anchor: 'end', op: 0.85 });
    s += rect(xa.toFixed(1), (cy - 1).toFixed(1), Math.max(1, xb - xa).toFixed(1), 2, fg) + p.active.map((k) => rect(at(isoDate(k)).toFixed(1), (cy - bh / 2).toFixed(1), dayW.toFixed(1), bh.toFixed(1), fg)).join('');
    s += [xa, xb + dayW].map((x) => rect((x - 5).toFixed(1), (cy - 5).toFixed(1), 10, 10, bg, `stroke="${fg}" stroke-width="2.5"`)).join('') + '</g>';
  });
  return s + t(x0, 1812, 'A tick is a day with a commit or a prompt.', 'itm', 28, { fill: fg });
}

const BY_MONTH = [mJanuary, mFebruary, mMarch, mApril, mMay, mJune, mJuly, mAugust, mSeptember, mOctober, mNovember, mDecember];
// Each month's poster is one function for as long as the page is open, so a poster picked to share stays picked after Shuffle.
const MONTHS = WORK.months.filter((m) => m.projects.length).map((m) => { const M1 = monthOf(m), fn = () => BY_MONTH[M1.i](M1); Object.defineProperty(fn, 'name', { value: 'm_' + m.month }); return fn; });
// The second half of the run: what the year was about, its months in order, and the timeline.
const yearPosters = () => (WORK.projects.length ? [WORK.topics.length && mTopics, mTypes, mCompanies, AGENTS.length && mAgents, LABS.length && mLabs, mProject, ...MONTHS, mTimeline].filter(Boolean) : []);
