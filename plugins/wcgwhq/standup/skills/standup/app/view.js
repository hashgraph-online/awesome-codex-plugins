// Standup report view. render(el, report, {minute, period, today}) draws one report.
// Colours come from the hour, the way the site's sun dial paints the page.
(function () {
  // ---- The sky, ported from the website's sun dial ----
  const SKY = [
    [0, [18, 19, 24]], [300, [22, 23, 34]], [375, [62, 44, 60]], [420, [242, 216, 204]],
    [480, [245, 230, 210]], [600, [241, 243, 242]], [960, [241, 243, 242]], [1080, [243, 224, 194]],
    [1140, [238, 204, 180]], [1200, [58, 40, 62]], [1275, [26, 28, 46]], [1440, [18, 19, 24]],
  ];
  const mix = (a, b, t) => a.map((v, i) => Math.round(v + (b[i] - v) * t));
  const rgb = (c) => `rgb(${c[0]} ${c[1]} ${c[2]})`;
  const lum = (c) => {
    const f = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  };
  const ratio = (a, b) => { const x = lum(a) + 0.05, y = lum(b) + 0.05; return x > y ? x / y : y / x; };
  const DAY = [241, 243, 242], NIGHT = [18, 19, 24];
  const sky = (m) => {
    for (let i = 1; i < SKY.length; i++) {
      if (m <= SKY[i][0]) { const [m0, c0] = SKY[i - 1], [m1, c1] = SKY[i]; return mix(c0, c1, (m - m0) / (m1 - m0)); }
    }
    return SKY[0][1];
  };
  // Categorical slots from the validated dataviz palette, light and dark steps.
  const SERIES = { light: ['#257de0', '#f47230', '#00b894', '#f2a600'], dark: ['#338ced', '#e76624', '#00a888', '#d28e05'] };
  function paint(el, m) {
    const raw = sky(m);
    const light = lum(raw) > 0.18;
    const ink = light ? [26, 26, 24] : [236, 235, 230];
    let paper = raw;
    for (let t = 0.05; ratio(ink, paper) < 7 && t <= 1; t += 0.05) paper = mix(raw, light ? DAY : NIGHT, t);
    let soft = 0.31;
    while (soft > 0 && ratio(mix(ink, paper, soft), paper) < 4.5) soft -= 0.02;
    const blue = light ? [21, 93, 252] : [81, 162, 255];
    let accent = blue;
    for (let t = 0.1; ratio(accent, paper) < 3 && t <= 1; t += 0.1) accent = mix(blue, ink, t);
    const set = (k, v) => el.style.setProperty(k, typeof v === 'string' ? v : rgb(v));
    set('--paper', paper); set('--ink', ink); set('--muted', mix(ink, paper, Math.max(0, soft)));
    set('--rule', mix(paper, ink, 0.18)); set('--accent', accent);
    set('--sun', light ? [217, 138, 0] : [255, 192, 77]);
    SERIES[light ? 'light' : 'dark'].forEach((c, i) => set(`--s${i + 1}`, c));
    el.style.colorScheme = light ? 'light' : 'dark';
    el.dataset.sky = m < 330 || m >= 1230 ? 'night' : m < 480 ? 'dawn' : m < 1050 ? 'day' : 'dusk';
    return light;
  }

  // ---- Small words ----
  const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const WORDS = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];
  const word = (n) => (n <= 12 ? WORDS[n] : String(n));
  const plural = (n, w, p) => `${n} ${n === 1 ? w : p || w + 's'}`;
  const compact = (n) => (n >= 1e9 ? (n / 1e9).toFixed(1) + 'B' : n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(n >= 1e4 ? 0 : 1) + 'K' : String(n)).replace('.0', '');
  const money = (n) => (n >= 1000 ? '$' + Math.round(n).toLocaleString('en-US') : n >= 100 ? '$' + Math.round(n) : '$' + n.toFixed(2));
  const DOW = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const FULLMON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const date = (s) => new Date(s + 'T12:00:00');
  // A month and all of it both fold into a typical week; only a week is laid out day by day.
  const isLong = (d) => d.kind === 'month' || d.kind === 'all';
  // Dates as the engine writes them, YYYY-MM-DD, in local time.
  const iso = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`;
  const addDays = (k, n) => { const x = date(k); x.setDate(x.getDate() + n); return iso(x); };
  const monday = (k) => addDays(k, -((date(k).getDay() + 6) % 7));
  const monthStart = (k) => k.slice(0, 8) + '01';
  const addMonths = (k, n) => { const x = date(monthStart(k)); x.setMonth(x.getMonth() + n); return iso(x); };
  // The span a scope covers around a date: the day, its Monday-to-Sunday week, its month, or everything.
  function range(scope, a, o = {}) {
    if (scope === 'week') { const s = monday(a); return { start: s, end: addDays(s, 6) }; }
    if (scope === 'month') { const s = monthStart(a); return { start: s, end: addDays(addMonths(s, 1), -1) }; }
    if (scope === 'all') return { start: o.first || a, end: o.today || a };
    return { start: a, end: a };
  }
  const hourName = (h) => (h === 0 ? 'midnight' : h === 12 ? 'noon' : h < 12 ? `${h}am` : `${h - 12}pm`);
  const minOf = (stamp) => +stamp.slice(11, 13) * 60 + +stamp.slice(14, 16);
  const FAMILY = [['opus', 'Opus'], ['sonnet', 'Sonnet'], ['haiku', 'Haiku'], ['fable', 'Fable']];
  const family = (name) => FAMILY.findIndex(([k]) => name.toLowerCase().includes(k));

  const hi = (x) => `<span class="hi">${x}</span>`;

  // ---- Reading the report ----
  function read(rep) {
    const w = rep.window || {};
    const kind = w.kind === 'all' ? 'all' : w.kind === 'month' ? 'month' : w.kind === 'week' || w.start !== w.end ? 'week' : 'day';
    const commits = rep.commits || [];
    const turns = (rep.worked_on || []).flatMap((s) => (s.turns || []).map((t) => ({ at: t.at, repo: s.repo, title: s.title })));
    const byRepo = new Map();
    const row = (repo) => byRepo.get(repo) || byRepo.set(repo, { repo, commits: 0, turns: 0, wip: 0, titles: [] }).get(repo);
    commits.forEach((c) => row(c.repo).commits++);
    (rep.activity || []).forEach((a) => { const r = row(a.repo); r.turns = Math.max(r.turns, a.turns || 0); r.wip = a.uncommitted_files || 0; });
    (rep.worked_on || []).forEach((s) => { const r = row(s.repo); if (s.title && !r.titles.includes(s.title)) r.titles.push(s.title); if (!r.turns) r.turns += (s.turns || []).length; });
    const own = new Set(rep.unit?.personal || []);
    const projects = [...byRepo.values()].filter((p) => !own.has(p.repo)).sort((a, b) => b.commits - a.commits || b.turns - a.turns);
    const totalTurns = projects.reduce((a, p) => a + p.turns, 0);
    const models = Object.entries(rep.tokens?.by_model || {}).map(([name, v]) => ({ name, fam: family(name), out: v.output || 0, cost: v.cost_usd || 0 }));
    const fams = FAMILY.map(([, label], i) => {
      const ms = models.filter((m) => m.fam === i);
      return { label, slot: i, out: ms.reduce((a, m) => a + m.out, 0), cost: ms.reduce((a, m) => a + m.cost, 0), names: ms.map((m) => m.name) };
    }).filter((f) => f.cost > 0 || f.out > 0);
    const other = models.filter((m) => m.fam < 0);
    if (other.length) fams.push({ label: 'Other', slot: -1, out: other.reduce((a, m) => a + m.out, 0), cost: other.reduce((a, m) => a + m.cost, 0), names: other.map((m) => m.name) });
    const cells = (rep.hours?.cells || []).filter((c) => !own.has(c.project));
    return { cells, w, kind, current: kind === 'day' || !w.complete, commits, turns, projects, totalTurns, fams, cost: rep.tokens?.cost_usd_estimate || 0,
      out: rep.tokens?.totals?.output || 0, pricesAsOf: rep.tokens?.prices_as_of, unit: rep.unit || {},
      personal: { commits: rep.personal_commits || [], cost: rep.personal_tokens?.cost_usd_estimate || 0 } };
  }

  // ---- The opinion: one numeral, one deadpan line, three notes ----
  const dur = (m) => (m < 60 ? `${m}m` : `${Math.floor(m / 60)}h${m % 60 ? ` ${m % 60}m` : ''}`);
  function sum(cells, k) { return cells.reduce((a, c) => a + c[k], 0); }
  function byHour(cells) {
    const m = new Map();
    cells.forEach((c) => { const k = c.date + ' ' + c.hour; const x = m.get(k) || m.set(k, { date: c.date, hour: c.hour, asks: 0, agent: 0, out: 0, commits: 0 }).get(k); x.asks += c.asks; x.agent += c.agent; x.out += c.out; x.commits += c.commits; });
    return [...m.values()];
  }
  function verdict(d) {
    if (!d.cells.length) return verdictOld(d);
    const agent = sum(d.cells, 'agent'), asks = sum(d.cells, 'asks'), n = d.commits.length;
    const hours = byHour(d.cells);
    const projects = new Set(d.cells.filter((c) => c.agent).map((c) => c.project)).size;
    const num = agent >= 120 ? Math.round(agent / 60) : agent;
    const what = `${agent >= 120 ? 'Hours' : 'Minutes'} of agent work${projects > 1 ? ` across ${projects} projects` : projects ? ` in ${d.cells.find((c) => c.agent).project}` : ''}`;
    const away = hours.filter((h) => !h.asks).reduce((a, h) => a + h.agent, 0);
    const peak = [...hours].sort((a, b) => b.agent - a.agent)[0];
    let line;
    if (!agent) line = asks ? 'You asked. Nobody has started yet.' : n ? 'No agents today. You did this one by hand.' : 'Nothing yet. The day is still young.';
    else if (peak.agent >= 90) line = `${word(Math.round(peak.agent / 60))} agents at once${d.kind === 'day' ? '' : ` on ${DOW[date(peak.date).getDay()]}`}, around ${hourName(peak.hour)}.`;
    else if (away / agent >= 0.4) line = `${Math.round((away / agent) * 100)}% of it happened while you weren't typing.`;
    else if (n) line = `Busiest around ${hourName(peak.hour)}${d.kind === 'day' ? '' : ` on ${DOW[date(peak.date).getDay()]}`}.`;
    else line = agent >= 180 ? 'Plenty of work. Nothing committed yet.' : 'Nothing committed yet.';
    const spend = `${hi(compact(d.out))} tokens out, about ${hi(money(d.cost))}.`;
    const lede = `You asked ${hi(asks.toLocaleString('en-US'))} ${asks === 1 ? 'time' : 'times'}. ${n ? `${hi(n)} ${n === 1 ? 'commit' : 'commits'} landed. ` : ''}${spend[0].toUpperCase() + spend.slice(1)}`;
    return { num, what, line, lede, agent, asks, away, peak };
  }
  function verdictOld(d) {
    const v = verdictCore(d);
    const spend = `${hi(compact(d.out))} tokens out, about ${hi(money(d.cost))}`;
    v.lede = v.num === d.commits.length && d.commits.length
      ? `Agents took ${hi(compact(d.totalTurns))} turns along the way. ${spend[0].toUpperCase() + spend.slice(1)}.`
      : `${spend[0].toUpperCase() + spend.slice(1)} so far.`;
    return v;
  }
  function verdictCore(d) {
    const n = d.commits.length;
    const repos = d.projects.filter((p) => p.commits).length;
    if (d.kind === 'day') {
      if (!n && d.totalTurns) return { num: d.totalTurns, what: `Agent turns in ${plural(d.projects.length, 'project')}`, line: 'No commits yet. Everything is still on the bench.' };
      if (!n) return { num: 0, what: 'Commits', line: 'Nothing yet. The day is still young.' };
      const hours = d.commits.map((c) => +c.date.slice(11, 13));
      const dark = hours.filter((h) => h >= 21 || h < 5).length;
      let line;
      if (dark / n >= 0.4) line = `${word(dark)} of them after dark.`;
      else { const peak = mode(hours); line = `Most of them around ${hourName(peak)}.`; }
      return { num: n, what: `Commits in ${plural(repos, 'project')}`, line };
    }
    const byDay = count(d.commits.map((c) => c.date.slice(0, 10)));
    const [bestDay, bestN] = [...byDay.entries()].sort((a, b) => b[1] - a[1])[0] || [];
    if (!n) return { num: 0, what: 'Commits', line: d.totalTurns ? `${compact(d.totalTurns)} agent turns, and not one commit.` : 'A quiet one.' };
    const when = bestDay ? date(bestDay) : null;
    const [second, secondN] = [...byDay.entries()].sort((a, b) => b[1] - a[1])[1] || [];
    const pair = second && secondN >= bestN * 0.8 ? [bestDay, second].sort().map((x) => DOW[date(x).getDay()]) : null;
    const line = d.kind === 'week'
      ? pair ? `${pair[0]} and ${pair[1]} did most of it.` : `${DOW[when.getDay()]} did ${bestN / n >= 0.4 ? 'most of the lifting' : 'the most'}: ${bestN}.`
      : bestN / n >= 0.25 ? `${bestN} of them on ${DOW[when.getDay()]} the ${ordinal(when.getDate())}.` : `${byDay.size} days with commits. The best one had ${bestN}.`;
    return { num: n, what: `Commits in ${plural(repos, 'project')}`, line };
  }
  function notes(d, v) {
    const out = [];
    if (d.cells.length && v.agent) {
      const p = v.peak;
      const when = d.kind === 'day' ? `${hourName(p.hour)}` : `${hourName(p.hour)} on ${DOW[date(p.date).getDay()]} the ${ordinal(date(p.date).getDate())}`;
      out.push(`Busiest hour: <b>${when}</b>, with <b>${dur(p.agent)}</b> of agent work in it.`);
      if (v.away >= 30) out.push(`Agents worked <b>${dur(v.away)}</b> in hours you didn't type a word.`);
      const top = [...count(d.cells.flatMap((c) => Array(c.agent ? 1 : 0).fill(c.project))).keys()];
      const per = new Map(); d.cells.forEach((c) => per.set(c.project, (per.get(c.project) || 0) + c.agent));
      const [tp, tm] = [...per.entries()].sort((a, b) => b[1] - a[1])[0];
      if (per.size > 1 && tm / v.agent >= 0.4) out.push(`<b>${esc(tp)}</b> took ${Math.round((tm / v.agent) * 100)}% of the agents' time.`);
    }
    const wip = d.projects.filter((p) => p.wip >= 10).sort((a, b) => b.wip - a.wip)[0];
    if (wip && d.current) out.push(`<b>${wip.wip}</b> files uncommitted in <b>${esc(wip.repo)}</b>. None of it has shipped.`);
    const totOut = d.fams.reduce((a, f) => a + f.out, 0);
    const pricey = [...d.fams].sort((a, b) => b.cost / d.cost - b.out / totOut - (a.cost / d.cost - a.out / totOut))[0];
    if (pricey && d.cost && totOut) {
      const c = Math.round((pricey.cost / d.cost) * 100), o = Math.round((pricey.out / totOut) * 100);
      if (c - o >= 10) out.push(`${pricey.label} wrote <b>${o}%</b> of the output and cost <b>${c}%</b> of the bill.`);
    }
    if (!d.cells.length && d.kind === 'day' && d.commits.length >= 3) {
      const h = mode(d.commits.map((c) => +c.date.slice(11, 13)));
      const k = d.commits.filter((c) => +c.date.slice(11, 13) === h).length;
      out.push(`Busiest hour: <b>${hourName(h)}</b>, with ${plural(k, 'commit')}.`);
    }
    if (!d.cells.length && d.kind !== 'day') {
      const days = new Set(d.commits.map((c) => c.date.slice(0, 10))).size;
      const quiet = (d.w.days || 7) - days;
      if (isLong(d) && d.commits.length) out.push(`Commits on <b>${days}</b> of ${d.w.days} days. ${quiet > 6 ? 'The rest were for thinking, presumably.' : ''}`);
      const top = d.projects[0];
      if (top && top.commits && d.commits.length) out.push(`<b>${esc(top.repo)}</b> took ${Math.round((top.commits / d.commits.length) * 100)}% of the commits.`);
    }
    if (!d.cells.length && d.commits.length && d.cost) out.push(`About <b>${money(d.cost / d.commits.length)}</b> of tokens per commit.`);
    return out.slice(0, 3);
  }
  const count = (xs) => xs.reduce((m, x) => m.set(x, (m.get(x) || 0) + 1), new Map());
  const mode = (xs) => [...count(xs).entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0])[0][0];
  const ordinal = (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');

  function sunGlyph(x, y, r, night) {
    return night
      ? `<circle cx="${x}" cy="${y}" r="${r}" fill="url(#su-moon)"/>`
      : `<circle cx="${x}" cy="${y}" r="${r * 2.2}" fill="url(#su-bloom)"/><circle cx="${x}" cy="${y}" r="${r}" fill="url(#su-ball)"/>`;
  }
  const DEFS = `<defs>
    <radialGradient id="su-ball" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="#fff3d6"/><stop offset="0.38" stop-color="#ffc04d"/><stop offset="1" stop-color="#ff5a2b"/></radialGradient>
    <radialGradient id="su-bloom"><stop offset="0.2" stop-color="#ffc04d" stop-opacity="0.45"/><stop offset="1" stop-color="#ffc04d" stop-opacity="0"/></radialGradient>
    <radialGradient id="su-moon" cx="0.36" cy="0.3" r="0.85"><stop offset="0" stop-color="#fff"/><stop offset="0.45" stop-color="#ecebe6"/><stop offset="1" stop-color="#a9a8a0"/></radialGradient>
  </defs>`;

  const fmtMin = (m) => { const h = Math.floor(m / 60) % 24; return `${h % 12 || 12}:${String(m % 60).padStart(2, '0')}${h < 12 ? 'am' : 'pm'}`; };

  // The day as a barcode: every commit a thin line at its exact minute. style 'sky' prints
  // the lines across a band coloured like the sky at each hour; 'ink' prints them on paper
  // over a thin sky strip that serves as the clock. A week stacks one row per day.
  function barcode(d, W, o) {
    const style = o.chart === 'ink' ? 'ink' : 'sky';
    const week = d.kind === 'week';
    const days = [];
    if (week) { const st = date(d.w.start); for (let i = 0; i < (d.w.days || 7); i++) { const x = new Date(st); x.setDate(x.getDate() + i); days.push(iso(x)); } }
    else days.push(d.w.start);
    const labelW = week ? 70 : 0, numW = week ? 46 : 0, x0 = labelW, pw = W - labelW - numW;
    const rowH = week ? 24 : 72, gap = week ? 10 : 0, peakH = week ? 0 : 30, strip = style === 'ink' ? 8 : 0;
    const top = peakH, rowsH = days.length * rowH + (days.length - 1) * gap;
    const H = top + rowsH + (strip ? strip + 6 : 0) + 26;
    const X = (min) => x0 + (min / 1440) * pw;
    const gid = 'su-sky-' + (barcode.n = (barcode.n || 0) + 1);
    const stops = SKY.map(([m, c]) => `<stop offset="${(m / 1440).toFixed(4)}" stop-color="${rgb(c)}"/>`).join('');
    let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Commits through the ${week ? 'week' : 'day'}, one line per commit">
      <defs><linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x0}" x2="${x0 + pw}" y1="0" y2="0">${stops}</linearGradient>${DEFS.slice(6, -7)}</defs>`;
    const lineOn = (min) => (style === 'ink' ? 'var(--ink)' : lum(sky(min)) > 0.18 ? '#1a1a18' : '#ecebe6');
    days.forEach((day, r) => {
      const y = top + r * (rowH + gap), cs = d.commits.filter((c) => c.date.startsWith(day));
      const future = o.today && day > o.today, isToday = o.isToday || (o.today && day === o.today);
      if (style === 'sky') s += `<rect x="${x0}" y="${y}" width="${pw}" height="${rowH}" rx="3" fill="url(#${gid})" stroke="var(--rule)" ${future ? 'opacity="0.25"' : ''}/>`;
      else s += `<line class="${future ? 'rail future' : 'rail'}" x1="${x0}" x2="${x0 + pw}" y1="${y + rowH}" y2="${y + rowH}"/>`;
      cs.forEach((c) => {
        const mm = minOf(c.date), x = X(mm);
        s += `<rect x="${(x - (week ? 0.75 : 1)).toFixed(1)}" y="${y + (style === 'sky' ? 4 : 0)}" width="${week ? 1.5 : 2}" height="${rowH - (style === 'sky' ? 8 : 1)}" fill="${lineOn(mm)}"/>`;
        s += `<rect class="hit" x="${(x - 4).toFixed(1)}" y="${y}" width="8" height="${rowH}" data-tip="${esc(`<b>${esc(c.subject)}</b>${esc(c.repo)} · ${week ? c.date.slice(5) : c.date.slice(11)}`)}"/>`;
      });
      if (isToday && o.nowMin != null) {
        const xn = X(o.nowMin);
        s += `<rect x="${xn.toFixed(1)}" y="${y}" width="${(x0 + pw - xn).toFixed(1)}" height="${rowH}" fill="var(--paper)" opacity="0.6"/>`;
        s += sunGlyph(xn.toFixed(1), (y + rowH / 2).toFixed(1), week ? 5 : 8, o.nowMin < 330 || o.nowMin >= 1230);
      }
      if (week) {
        const dd = date(day);
        s += `<text class="day-name" x="0" y="${y + rowH / 2 + 4}">${DOW[dd.getDay()].slice(0, 3).toUpperCase()} ${dd.getDate()}</text>`;
        if (!future) s += `<text class="day-num" x="${W}" y="${y + rowH / 2 + 7}" text-anchor="end" font-size="20" ${cs.length ? '' : 'style="fill:var(--muted)"'}>${cs.length}</text>`;
      }
    });
    // The busiest hour gets a bracket and a count.
    if (!week && d.commits.length >= 3) {
      const mins = d.commits.map((c) => minOf(c.date)).sort((a, b) => a - b);
      let best = [0, 0, 0];
      mins.forEach((m0, i) => { const k = mins.filter((m) => m >= m0 && m < m0 + 60).length; if (k > best[0]) best = [k, m0, Math.max(...mins.filter((m) => m >= m0 && m < m0 + 60))]; });
      const [k, a, b] = best, xa = X(a), xb = Math.max(X(b), xa + 6), yb = top - 8;
      const c = (xa + xb) / 2, anchor = c > W - 110 ? 'end' : c < 110 ? 'start' : 'middle';
      const mid = anchor === 'end' ? xb : anchor === 'start' ? xa : c;
      s += `<path d="M${xa.toFixed(1)} ${yb + 5}V${yb}H${xb.toFixed(1)}V${yb + 5}" fill="none" stroke="var(--ink)" stroke-width="1"/>`;
      s += `<text class="hour" x="${mid.toFixed(1)}" y="${yb - 6}" text-anchor="${anchor}" style="fill:var(--ink)">${k} in an hour from ${fmtMin(a)}</text>`;
    }
    const axisY = top + rowsH + (strip ? 6 : 0);
    if (strip) s += `<rect x="${x0}" y="${axisY}" width="${pw}" height="${strip}" rx="2" fill="url(#${gid})" stroke="var(--rule)"/>`;
    [[0, '12am', 'start'], [6, '6am', 'middle'], [12, 'noon', 'middle'], [18, '6pm', 'middle'], [24, '12am', 'end']].forEach(([h, name, anchor]) => {
      s += `<text class="hour" x="${X(h * 60).toFixed(1)}" y="${axisY + strip + 18}" text-anchor="${anchor}">${name}</text>`;
    });
    return s + '</svg>';
  }

  // The map: a punchcard of the period, fitted to the card it sits on. Columns are the hours;
  // rows are the projects of one day, or the days of a week or a month. Each hour is a tile
  // shaded by how long agents worked in it, a dot for your asks, a tick on the row's baseline
  // for each commit at the minute it landed. The sky washes the columns so night reads as night.
  // Agent work as one hatch growing denser: the same diagonal lines, thicker each step (about a
  // fifth, two fifths, two thirds of the ground), then solid. Each SVG carries its own patterns,
  // so they take the colours of the card they sit on.
  let hatchN = 0;
  function hatch() {
    const id = 'su-h' + ++hatchN;
    const p = (k, w, body) => `<pattern id="${id}-${k}" patternUnits="userSpaceOnUse" width="${w}" height="${w}" patternTransform="rotate(45)"><rect width="${w}" height="${w}" class="map-hbg"/>${body}</pattern>`;
    const defs = [0.85, 1.7, 2.7].map((w, i) => p(i + 1, 4, `<rect width="${w}" height="4" class="map-hl"/>`)).join('');
    return { defs, fill: (step) => (step >= 1 && step <= 3 ? ` style="fill:url(#${id}-${step})"` : '') };
  }

  function punchcard(d, W, Hb, o, v) {
    const rows = [];
    if (d.kind === 'day') {
      const per = new Map();
      d.cells.forEach((c) => per.set(c.project, (per.get(c.project) || 0) + c.agent * 3 + c.asks * 10 + c.commits * 20));
      d.commits.forEach((c) => per.set(c.repo, (per.get(c.repo) || 0) + 20));
      const top = [...per.entries()].sort((a, b) => b[1] - a[1]).map(([p]) => p);
      const keep = top.slice(0, top.length > 6 ? 5 : 6), rest = new Set(top.slice(keep.length));
      keep.forEach((p) => rows.push({ key: p, label: p, cells: d.cells.filter((c) => c.project === p) }));
      if (rest.size) rows.push({ key: 'other', label: `${rest.size} more`, cells: d.cells.filter((c) => rest.has(c.project)) });
    } else {
      const st = date(d.w.start);
      for (let i = 0; i < (d.w.days || 7); i++) {
        const x = new Date(st); x.setDate(x.getDate() + i);
        const day = iso(x);
        rows.push({ key: day, day, label: d.kind === 'week' ? `${DOW[x.getDay()].slice(0, 3)} ${x.getDate()}` : `${DOW[x.getDay()].slice(0, 2)} ${x.getDate()}`, weekend: x.getDay() % 6 === 0, cells: d.cells.filter((c) => c.date === day) });
      }
    }
    if (!rows.length) rows.push({ key: 'none', label: '', cells: [] });
    // A month is a row a day, 28 to 31 of them: thinner gaps, shorter totals.
    const narrow = W < 420, many = rows.length > 10;
    // On a phone a project's name sits above its row, so the hours keep the full width.
    const above = narrow && d.kind === 'day', HEAD = above ? 17 : 0;
    const labelW = above ? 0 : d.kind === 'day' ? Math.min(140, W * 0.22) : narrow ? 50 : 60, totW = narrow ? 38 : 64;
    const colW = (W - labelW - totW) / 24;
    const CALL = 22, AX = 34, LANE = 0, gap = narrow || many ? 1.5 : 2, SEP = 8;
    const avail = Hb - CALL - AX, minHist = d.kind === 'day' ? 44 : 30, maxHist = Math.max(d.kind === 'day' ? 120 : 72, avail * 0.42);
    const ideal = colW * (d.kind === 'day' ? 1.25 : 1) + LANE + HEAD;
    const rowH = Math.max(7 + LANE + HEAD, Math.min(ideal, (avail - minHist - SEP) / rows.length));
    const tw = colW - gap, th = Math.min(colW * (d.kind === 'day' ? 1.2 : 1), rowH - LANE - HEAD) - gap;
    const gridH = rows.length * rowH;
    const HIST = Math.max(minHist, Math.min(maxHist, avail - gridH - SEP));
    const G0 = CALL + HIST + SEP, H = G0 + gridH + AX;
    const X = (h) => labelW + h * colW;
    const fs = rowH - HEAD < 14 ? 10.5 : 12.5;
    const grid = rows.map((r) => { const g = Array.from({ length: 24 }, () => ({ asks: 0, agent: 0, out: 0, commits: 0, projects: new Map(), agents: new Map() })); r.cells.forEach((c) => { const x = g[c.hour]; x.asks += c.asks; x.agent += c.agent; x.out += c.out; x.commits += c.commits; if (c.agent || c.asks) x.projects.set(c.project, (x.projects.get(c.project) || 0) + c.agent); for (const [a, m] of Object.entries(c.agents || {})) x.agents.set(a, (x.agents.get(a) || 0) + m); }); return g; });
    const maxA = Math.max(1, ...grid.flat().map((x) => x.agent)), maxQ = Math.max(1, ...grid.flat().map((x) => x.asks));
    const totals = grid.map((g) => g.reduce((a, x) => a + x.agent, 0)), maxT = Math.max(1, ...totals);
    const gid = 'su-sky-' + (barcode.n = (barcode.n || 0) + 1), H8 = hatch();
    // Commits counted per row and hour from the commits themselves (they exist without agent cells too).
    const ofRow = (r) => d.commits.filter((c) => (d.kind === 'day' ? c.repo === r.key || (r.key === 'other' && !rows.some((q) => q.key === c.repo)) : c.date.startsWith(r.day)));
    rows.forEach((r, i) => { grid[i].forEach((x) => (x.commits = 0)); ofRow(r).forEach((c) => grid[i][+c.date.slice(11, 13)].commits++); });
    const maxC = Math.max(1, ...grid.flat().map((x) => x.commits));
    const stops = SKY.map(([m, c]) => `<stop offset="${(m / 1440).toFixed(4)}" stop-color="${rgb(c)}"/>`).join('');
    let s = `<svg class="su-map" viewBox="0 0 ${W} ${H}" width="${W}" height="${Math.min(H, Hb)}" role="img" aria-label="Agent work, your asks and commits, hour by hour">
      <defs><linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${X(0)}" x2="${X(24)}" y1="0" y2="0">${stops}</linearGradient>${DEFS.slice(6, -7)}${H8.defs}</defs>
      <rect class="cross" data-k="col" x="0" y="${CALL}" width="${colW}" height="${HIST + SEP + gridH}" rx="3"/>
      <rect class="cross" data-k="row" x="0" y="0" width="${W}" height="${rowH}" rx="3"/>`;
    const nowDay = o.isToday ? d.w.start : o.today;
    const live = o.nowMin != null && (o.isToday || (o.today && d.kind !== 'day' && d.w.start <= o.today && o.today <= d.w.end));
    // The peak: the busiest hour across everything, the same one the headline names.
    let peak = v && v.peak && v.agent ? v.peak : null;
    let peakRow = -1;
    if (peak) peakRow = d.kind === 'day' ? -1 : rows.findIndex((r) => r.day === peak.date);
    rows.forEach((r, i) => {
      const y = G0 + i * rowH, ty = y + HEAD + (rowH - LANE - HEAD - th) / 2, cy = ty + th / 2;
      const future = r.day && o.today && r.day > o.today;
      const isNow = live && !!r.day && r.day === nowDay;
      s += `<line class="lane" x1="${X(0)}" x2="${X(24)}" y1="${y + rowH - 0.5}" y2="${y + rowH - 0.5}"/>`;
      // Rows too tight for every label (a month on a phone) name only the 1st and each Monday.
      const tight = rowH < 11;
      const fit = above ? Math.floor((W - totW) / (fs * 0.62)) : 16;
      const name = tight && r.day && !(date(r.day).getDay() === 1 || r.day.endsWith('-01')) ? '' : [...r.label].length > fit ? [...r.label].slice(0, fit - 1).join('') + '…' : r.label;
      s += `<text class="map-label${r.weekend ? ' weekend' : ''}${isNow ? ' now' : ''}" x="0" y="${(above ? y + 11 : cy + fs * 0.36).toFixed(1)}" font-size="${fs}">${esc(name)}</text>`;
      grid[i].forEach((x, h) => {
        const tx = X(h) + gap / 2;
        // An hour after now is still to come, unless it already holds work: the data wins over the clock.
        const ahead = !x.agent && !x.asks && !x.commits && (future || (o.nowMin != null && (d.kind === 'day' ? o.isToday : !!r.day && r.day === nowDay) && h * 60 > o.nowMin));
        const rx = Math.min(3, th / 3).toFixed(1);
        if (ahead) { s += `<rect x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" width="${tw.toFixed(1)}" height="${th.toFixed(1)}" rx="${rx}" class="map-ahead"/>`; return; }
        const step = x.agent ? Math.min(4, 1 + Math.floor(Math.sqrt(x.agent / maxA) * 4)) : 0;
        s += `<rect x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" width="${tw.toFixed(1)}" height="${th.toFixed(1)}" rx="${rx}" class="map-t${step}"${H8.fill(step)}/>`;
        // An hour you asked in has its corner folded down, bigger the more you asked. It follows the
        // tile's rounded corner, and inverts on the darkest tiles so it always shows.
        if (x.asks) {
          const k = Math.min(tw, th) * (0.34 + 0.3 * Math.sqrt(x.asks / maxQ)), R = +rx, x1 = tx + tw, y0 = ty;
          s += `<path class="map-you${step >= 3 ? ' on-dark' : ''}" d="M${(x1 - k).toFixed(1)} ${y0.toFixed(1)}H${(x1 - R).toFixed(1)}Q${x1.toFixed(1)} ${y0.toFixed(1)} ${x1.toFixed(1)} ${(y0 + R).toFixed(1)}V${(y0 + k).toFixed(1)}Z"/>`;
        }
        // An hour with commits gets a solid dot in the middle, bigger the more landed, ringed in the sheet.
        if (x.commits) {
          const m = Math.min(tw, th), r0 = Math.max(2.6, m * (0.16 + 0.14 * Math.sqrt(x.commits / maxC)));
          s += `<circle class="map-commit" cx="${(tx + tw / 2).toFixed(1)}" cy="${(ty + th / 2).toFixed(1)}" r="${r0.toFixed(1)}"/>`;
        }
        if (!x.agent && !x.asks && !x.commits) return;
        const head = d.kind === 'day' ? `${hourName(h)} · ${esc(r.label)}` : `${DOW[date(r.day).getDay()]} ${date(r.day).getDate()} ${MON[date(r.day).getMonth()]} · ${hourName(h)}`;
        const who = [...x.agents.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([a]) => a).join(', ');
        const bits = [x.agent && `${dur(x.agent)} of agent work${who ? ` (${esc(who)})` : ''}`, x.asks && plural(x.asks, 'ask'), x.commits && plural(x.commits, 'commit'), x.out && `${compact(x.out)} tokens out`].filter(Boolean);
        const where = d.kind === 'day' ? '' : [...x.projects.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([p]) => p).join(', ');
        s += `<rect class="hit" data-col="${h}" data-row="${i}" x="${X(h).toFixed(1)}" y="${y}" width="${colW.toFixed(1)}" height="${rowH}" data-tip="${esc(`<b>${head}</b>${bits.join('<br>')}${where ? `<br><span class=dim>${esc(where)}</span>` : ''}`)}"/>`;
      });
      // The row's total: the time, and a bar measured against the busiest row.
      if (!future && totals[i] && rowH >= 11) {
        const t = totals[i], bw = (totW - 8) * (t / maxT);
        s += `<text class="map-tot" x="${W}" y="${(cy + fs * 0.36 - (rowH - HEAD >= 20 ? 3 : 0)).toFixed(1)}" text-anchor="end" font-size="${fs}">${narrow || many ? (t >= 60 ? (t / 60).toFixed(t >= 600 ? 0 : 1) + 'h' : t + 'm') : dur(t)}</text>`;
        if (rowH - HEAD >= 20) s += `<rect class="map-t4" x="${(W - bw).toFixed(1)}" y="${(cy + 6).toFixed(1)}" width="${bw.toFixed(1)}" height="2" rx="1"/>`;
      }
    });
    // Above the grid, the hours added up: on a day the bars read as agents at once.
    const hist = Array.from({ length: 24 }, (_, h) => grid.reduce((a, g, i) => a + (rows[i].day && o.today && rows[i].day > o.today ? 0 : g[h].agent), 0));
    const maxH = Math.max(60, ...hist), HB = CALL + HIST, k = (HIST - 4) / maxH;
    if (d.kind === 'day') {
      // Round agent counts, about three lines whatever the peak.
      const per = maxH / 60 / 3, stepA = 60 * ([1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find((x) => x >= per) || Math.ceil(per));
      for (let a = stepA; a <= maxH; a += stepA) {
        const yy = HB - a * k;
        s += `<line class="map-grid" x1="${X(0)}" x2="${X(24)}" y1="${yy.toFixed(1)}" y2="${yy.toFixed(1)}"/><text class="map-scale" x="${W}" y="${(yy + 3.5).toFixed(1)}" text-anchor="end">${plural(a / 60, 'agent')}</text>`;
      }
    }
    s += `<line class="lane" x1="${X(0)}" x2="${X(24)}" y1="${HB}" y2="${HB}"/>`;
    hist.forEach((a, h) => {
      if (!a) return;
      const bh = Math.max(1.5, a * k);
      s += `<rect class="map-bar" x="${(X(h) + gap / 2).toFixed(1)}" y="${(HB - bh).toFixed(1)}" width="${tw.toFixed(1)}" height="${bh.toFixed(1)}" rx="${Math.min(2, tw / 4).toFixed(1)}"/>`;
      s += `<rect class="hit" data-col="${h}" data-row="-1" x="${X(h).toFixed(1)}" y="${CALL}" width="${colW.toFixed(1)}" height="${HIST}" data-tip="${esc(`<b>${hourName(h)}${d.kind === 'day' ? '' : `, all ${d.kind}`}</b>${dur(a)} of agent work${d.kind === 'day' ? `<br><span class=dim>about ${(a / 60).toFixed(1)} agents at once</span>` : ''}`)}"/>`;
    });
    // Mark the peak hour: a pin above its column, and the tile (or the column, on a day) outlined.
    if (peak) {
      const xc = X(peak.hour) + colW / 2;
      const text = (peak.agent >= 90 ? `${word(Math.round(peak.agent / 60))} agents at once` : `Busiest hour, ${dur(peak.agent)}`) + (d.kind === 'day' ? '' : `, ${DOW[date(peak.date).getDay()].slice(0, 3)}${d.kind === 'week' ? '' : ` ${date(peak.date).getDate()}`} ${hourName(peak.hour)}`);
      const top = d.kind === 'day' ? HB - hist[peak.hour] * k : CALL + 2;
      const anchor = xc < 70 ? 'start' : xc > W - 70 ? 'end' : 'middle';
      s += `<text class="map-call" x="${(anchor === 'start' ? X(peak.hour) : anchor === 'end' ? X(peak.hour + 1) : xc).toFixed(1)}" y="${Math.max(14, top - 11).toFixed(1)}" text-anchor="${anchor}">${esc(text)}</text>`;
      s += `<path class="map-pin" d="M${(xc - 3.5).toFixed(1)} ${(Math.max(14, top - 11) + 3).toFixed(1)}h7l-3.5 4z"/>`;
      if (peakRow >= 0) {
        const y = G0 + peakRow * rowH, ty = y + HEAD + (rowH - LANE - HEAD - th) / 2;
        s += `<rect class="map-peak" x="${(X(peak.hour) + gap / 2 - 1.5).toFixed(1)}" y="${(ty - 1.5).toFixed(1)}" width="${(tw + 3).toFixed(1)}" height="${(th + 3).toFixed(1)}" rx="${Math.min(4, th / 3 + 1.5).toFixed(1)}"/>`;
      }
    }
    // The clock: the sky as a strip under the grid, the sun or moon at now.
    const ay = G0 + gridH + 7;
    s += `<rect class="map-clock" x="${X(0)}" y="${ay}" width="${24 * colW}" height="5" rx="2.5" fill="url(#${gid})" stroke="var(--rule)" stroke-width="0.5"/>`;
    if (live && d.kind === 'day') s += sunGlyph(X(o.nowMin / 60).toFixed(1), ay + 2.5, 4, o.nowMin < 330 || o.nowMin >= 1230);
    [[0, '12am', 'start'], [6, '6am', 'middle'], [12, 'noon', 'middle'], [18, '6pm', 'middle'], [24, '12am', 'end']].forEach(([h, name, anchor]) => {
      s += `<text class="hour" x="${X(h).toFixed(1)}" y="${ay + 22}" text-anchor="${anchor}">${name}</text>`;
    });
    return s + '</svg>';
  }
  function LEGEND(kind) {
    if (kind === 'all') return `<p class="su-legend"><span><svg viewBox="0 0 54 12" style="width:63px">${[1, 2, 3, 4].map((k, i) => `<rect x="${i * 14}" y="0" width="12" height="12" rx="2.5" class="map-t${k}"/>`).join('')}</svg>Agent time, a day</span><span><svg viewBox="0 0 12 12"><rect x="1" y="4" width="3" height="8" class="map-commit-bar"/><rect x="5" y="1" width="3" height="11" class="map-commit-bar"/><rect x="9" y="6" width="3" height="6" class="map-commit-bar"/></svg>Commits, a week</span></p>`;
    const h = hatch();
    return `<p class="su-legend"><span><svg viewBox="0 0 54 12" style="width:63px"><defs>${h.defs}</defs>${[1, 2, 3, 4].map((k, i) => `<rect x="${i * 14}" y="0" width="12" height="12" rx="2.5" class="map-t${k}"${h.fill(k)}/>`).join('')}</svg>Agents at work</span><span><svg viewBox="0 0 12 12"><rect x="0" y="0" width="12" height="12" rx="2.5" class="map-t0"/><path class="map-you" d="M5 0H9.5Q12 0 12 2.5V7Z"/></svg>You asked</span><span><svg viewBox="0 0 12 12"><rect x="0" y="0" width="12" height="12" rx="2.5" class="map-t0"/><circle cx="6" cy="6" r="3.2" class="map-commit"/></svg>A commit</span></p>`;
  }

  // All of it: every day since the first, as a calendar, a block a year. A column a week, a row a
  // weekday, each day shaded by its agent time on the map's four steps (solid here: the cells are
  // too small for hatching), the busiest day ringed. Under each year its commits, a bar a week, on
  // the same columns. Under it all, the hours of the day across the whole period.
  function allMap(d, W, Hb, o) {
    const first = o.first || d.w.start, last = o.today || d.w.end;
    const agent = new Map(), asks = new Map(), commits = new Map(), hours = Array(24).fill(0);
    d.cells.forEach((c) => { agent.set(c.date, (agent.get(c.date) || 0) + c.agent); asks.set(c.date, (asks.get(c.date) || 0) + c.asks); hours[c.hour] += c.agent; });
    d.commits.forEach((c) => { const k = c.date.slice(0, 10); commits.set(k, (commits.get(k) || 0) + 1); });
    const y0 = +first.slice(0, 4), y1 = +last.slice(0, 4), years = []; for (let y = y0; y <= y1; y++) years.push(y);
    const narrow = W < 420, labelW = narrow ? 28 : 40, fs = narrow ? 8.5 : 9.5;
    const colW = (W - labelW) / 53, g = colW > 8 ? 2 : 1, cell = colW - g, rowH = colW;
    const CB = narrow ? 12 : 18, GAP = narrow ? 14 : 20, T0 = 14;
    // A row per weekday while the years fit; past that, one row of weeks per year.
    const weekly = T0 + years.length * (7 * rowH + 4 + CB + GAP) + 92 > Hb, ROWS = weekly ? 1 : 7, BLOCK = ROWS * rowH + 4 + CB;
    const inRange = (day, y) => day.slice(0, 4) === String(y) && day >= first && day <= last;
    // One square: a day, or a week (k is its Monday) added up within the year.
    const sq = (k, y) => {
      if (!weekly) return inRange(k, y) ? { x: agent.get(k) || 0, q: asks.get(k) || 0, c: commits.get(k) || 0 } : null;
      let x = 0, q = 0, c = 0, any = false;
      for (let r = 0; r < 7; r++) { const day = addDays(k, r); if (!inRange(day, y)) continue; any = true; x += agent.get(day) || 0; q += asks.get(day) || 0; c += commits.get(day) || 0; }
      return any ? { x, q, c } : null;
    };
    const weeks = years.flatMap((y) => { const out = []; for (let k = monday(`${y}-01-01`); k <= `${y}-12-31`; k = addDays(k, 7)) out.push([k, y]); return out; });
    const squares = weekly ? weeks.map(([k, y]) => [k, sq(k, y)]) : [...agent.keys()].map((k) => [k, { x: agent.get(k) }]);
    let best = ['', 0]; squares.forEach(([k, v]) => { if (v && v.x > best[1]) best = [k, v.x]; });
    const top = Math.max(1, best[1]), step = (x) => (x ? Math.min(4, 1 + Math.floor(Math.sqrt(x / top) * 4)) : 0);
    const wtop = Math.max(1, ...weeks.map(([k, y]) => { let n = 0; for (let r = 0; r < 7; r++) { const day = addDays(k, r); if (inRange(day, y)) n += commits.get(day) || 0; } return n; }));
    const calH = T0 + years.length * (BLOCK + GAP), P0 = calH + 26, PH = Math.max(44, Math.min(80, Hb - P0 - 30)), H = P0 + PH + 22;
    const when = (k) => { const dd = date(k); return `${weekly ? 'Week of ' : DOW[dd.getDay()] + ' '}${dd.getDate()} ${MON[dd.getMonth()]} ${dd.getFullYear()}`; };
    // Too many years to fit even as weeks: the whole map scales down to the card.
    let s = `<svg class="su-map su-allmap"${weekly ? ' data-weekly="1"' : ''} viewBox="0 0 ${W} ${H}" width="${W}" height="${Math.min(H, Hb)}" role="img" aria-label="Every ${weekly ? 'week' : 'day'} since ${esc(first)}, shaded by agent time; commits a week; the hours of the day">`;
    // Month names once, over the columns where each month starts.
    for (let m = 0; m < 12; m++) {
      const k = `${y1}-${String(m + 1).padStart(2, '0')}-01`, i = Math.round((date(k) - date(monday(`${y1}-01-01`))) / 6048e5);
      if (!narrow || m % 3 === 0) s += `<text class="map-scale" x="${(labelW + i * colW).toFixed(1)}" y="10">${MON[m]}</text>`;
    }
    years.forEach((y, yi) => {
      const B0 = T0 + yi * (BLOCK + GAP), start = monday(`${y}-01-01`);
      s += `<text class="map-label" x="0" y="${(B0 + Math.min(rowH, 12) * 0.9).toFixed(1)}" font-size="${fs}">${y}</text>`;
      for (let i = 0, k = start; k <= `${y}-12-31`; i++, k = addDays(k, 7)) {
        let n = 0;
        for (let r = 0; r < ROWS; r++) {
          const key = weekly ? k : addDays(k, r), v = sq(key, y);
          if (!v) continue;
          const { x, q, c } = v, tx = labelW + i * colW, ty = B0 + r * rowH;
          n += c;
          s += `<rect x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" width="${cell.toFixed(1)}" height="${cell.toFixed(1)}" rx="${Math.min(2, cell / 4).toFixed(1)}" class="map-t${step(x)}"/>`;
          if (key === best[0]) s += `<rect class="map-peak" x="${(tx - 1.5).toFixed(1)}" y="${(ty - 1.5).toFixed(1)}" width="${(cell + 3).toFixed(1)}" height="${(cell + 3).toFixed(1)}" rx="2"/>`;
          if (x || c) s += `<rect class="hit" x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" width="${colW.toFixed(1)}" height="${rowH.toFixed(1)}" data-tip="${esc(`<b>${when(key)}</b>${[x && `${dur(x)} of agent work`, q && plural(q, 'ask'), c && plural(c, 'commit')].filter(Boolean).join('<br>')}`)}"/>`;
        }
        if (n) { const bh = Math.max(1.5, (n / wtop) * CB), by = B0 + ROWS * rowH + 4 + CB - bh; s += `<rect class="map-commit-bar" x="${(labelW + i * colW).toFixed(1)}" y="${by.toFixed(1)}" width="${cell.toFixed(1)}" height="${bh.toFixed(1)}"/><rect class="hit" x="${(labelW + i * colW).toFixed(1)}" y="${B0 + ROWS * rowH + 4}" width="${colW.toFixed(1)}" height="${CB}" data-tip="${esc(`<b>Week of ${date(k).getDate()} ${MON[date(k).getMonth()]} ${date(k).getFullYear()}</b>${plural(n, 'commit')}`)}"/>`; }
      }
      s += `<line class="lane" x1="${labelW}" x2="${W}" y1="${B0 + BLOCK}" y2="${B0 + BLOCK}"/>`;
    });
    if (best[1]) { const bd = date(best[0]); s += `<text class="map-call" x="${W}" y="${calH - 2}" text-anchor="end">Busiest ${weekly ? 'week' : 'day'}: ${bd.getDate()} ${MON[bd.getMonth()]} ${bd.getFullYear()}, ${dur(best[1])}</text>`; }
    // The hours of the day, the whole period added up.
    const hx0 = labelW, hw = (W - labelW) / 24, htop = Math.max(1, ...hours);
    s += `<text class="map-label" x="0" y="${P0 + PH * 0.5}" font-size="${fs}">${narrow ? '' : 'Hours'}</text>`;
    s += `<line class="lane" x1="${hx0}" x2="${W}" y1="${P0 + PH}" y2="${P0 + PH}"/>`;
    hours.forEach((a, hh) => { if (!a) return; const bh = Math.max(1.5, (a / htop) * PH); s += `<rect class="map-bar" x="${(hx0 + hh * hw + 1).toFixed(1)}" y="${(P0 + PH - bh).toFixed(1)}" width="${(hw - 2).toFixed(1)}" height="${bh.toFixed(1)}" rx="1.5"/><rect class="hit" x="${(hx0 + hh * hw).toFixed(1)}" y="${P0}" width="${hw.toFixed(1)}" height="${PH}" data-tip="${esc(`<b>${hourName(hh)}</b>${dur(a)} of agent work, all of it`)}"/>`; });
    [[0, '12am', 'start'], [6, '6am', 'middle'], [12, 'noon', 'middle'], [18, '6pm', 'middle'], [24, '12am', 'end']].forEach(([hh, name, anchor]) => { s += `<text class="hour" x="${(hx0 + hh * hw).toFixed(1)}" y="${P0 + PH + 16}" text-anchor="${anchor}">${name}</text>`; });
    return s + '</svg>';
  }

  // A month: a calendar of plates. A day with commits is inked in proportion; the count is the picture.
  function monthCal(d, today) {
    const start = date(d.w.start), n = d.w.days || 30;
    const byDay = count(d.commits.map((c) => c.date.slice(0, 10)));
    const max = Math.max(1, ...byDay.values());
    let h = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((x) => `<div class="wd">${x}</div>`).join('');
    for (let i = 0; i < (start.getDay() + 6) % 7; i++) h += '<div class="d out"></div>';
    for (let i = 0; i < n; i++) {
      const x = new Date(start); x.setDate(x.getDate() + i);
      const day = iso(x), c = byDay.get(day) || 0, future = today && day > today;
      const k = c ? 12 + Math.round(Math.sqrt(c / max) * 78) : 0;
      const lead = c ? [...count(d.commits.filter((m) => m.date.startsWith(day)).map((m) => m.repo)).entries()].sort((a, b) => b[1] - a[1])[0][0] : '';
      h += `<div class="d${c ? ' on' : ''}${future ? ' ahead' : ''}${k > 46 ? ' deep' : ''}" style="${c ? `--k:${k}%` : ''}" data-tip="${esc(`<b>${DOW[x.getDay()]} ${x.getDate()} ${MON[x.getMonth()]}</b>${future ? 'still ahead' : plural(c, 'commit') + (lead ? ', mostly ' + esc(lead) : '')}`)}"><span class="n">${x.getDate()}</span>${c ? `<span class="c">${c}</span>` : ''}</div>`;
    }
    return `<div class="su-cal">${h}</div>`;
  }

  // ---- The logo, and the sky's bodies, moulded as on the site's sun dial (SunDial.astro) ----
  const LOGO = `<svg class="su-logo" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="6" fill="var(--ink)"/><rect x="5" y="23" width="10" height="3" fill="var(--paper)"/><path d="M19.5 8v6a2.5 2.5 0 0 0 5 0V8" fill="none" stroke="var(--paper)" stroke-width="3"/></svg>`;
  const DEFS_SKY = `<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
    <radialGradient id="sd-ball" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="#fff3d6"/><stop offset="0.38" stop-color="#ffc04d"/><stop offset="1" stop-color="#ff5a2b"/></radialGradient>
    <radialGradient id="sd-bloom"><stop offset="0.2" stop-color="#ffc04d" stop-opacity="0.5"/><stop offset="0.5" stop-color="#ffc04d" stop-opacity="0.16"/><stop offset="1" stop-color="#ffc04d" stop-opacity="0"/></radialGradient>
    <radialGradient id="sd-corona"><stop offset="0.68" stop-color="#fff" stop-opacity="0.75"/><stop offset="1" stop-color="#ffc04d" stop-opacity="0"/></radialGradient>
    <radialGradient id="sd-ember" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#ff8d5e" stop-opacity="0.2"/><stop offset="1" stop-color="#c8380f"/></radialGradient>
    <radialGradient id="sd-moon-bloom"><stop offset="0.25" stop-color="#ecebe6" stop-opacity="0.28"/><stop offset="1" stop-color="#ecebe6" stop-opacity="0"/></radialGradient>
    <radialGradient id="sd-moon" cx="0.36" cy="0.3" r="0.85"><stop offset="0" stop-color="#fff"/><stop offset="0.45" stop-color="#ecebe6"/><stop offset="1" stop-color="#a9a8a0"/></radialGradient>
    <radialGradient id="sd-puff" cx="0.36" cy="0.28" r="0.85"><stop offset="0" stop-color="#fff"/><stop offset="0.55" stop-color="#ecebe6"/><stop offset="1" stop-color="#a9a8a0"/></radialGradient>
    <linearGradient id="printer-top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8d5e"/><stop offset="1" stop-color="#ff5a2b"/></linearGradient>
    <linearGradient id="printer-front" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a2b"/><stop offset="1" stop-color="#c8380f"/></linearGradient>
    <linearGradient id="gear-top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#555965"/><stop offset="1" stop-color="#2e3038"/></linearGradient>
    <linearGradient id="gear-front" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2e3038"/><stop offset="1" stop-color="#17181c"/></linearGradient>
    <linearGradient id="sd-belly" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ecebe6" stop-opacity="0"/><stop offset="1" stop-color="#a9a8a0"/></linearGradient>
  </defs></svg>`;
  const RAYS = Array.from({ length: 16 }, (_, i) => i % 2
    ? `<path d="M22.7 6.5L24 -0.5L25.3 6.5Z" transform="rotate(${i * 22.5} 24 24)"/>`
    : `<path d="M22.1 6.5L24 -7L25.9 6.5Z" transform="rotate(${i * 22.5} 24 24)"/>`).join('');
  const SUN = `<g class="sd-sun"><g class="sd-air"><circle cx="24" cy="24" r="46" fill="url(#sd-bloom)"/><g class="sd-rays" fill="#ffc04d">${RAYS}</g><circle cx="24" cy="24" r="18.5" fill="url(#sd-corona)"/></g>
    <circle cx="24" cy="24" r="13.5" fill="url(#sd-ball)"/><circle class="sd-ember" cx="24" cy="24" r="13.5" fill="url(#sd-ember)"/>
    <ellipse cx="19.5" cy="18" rx="4" ry="2.3" fill="#fff" opacity="0.8" transform="rotate(-30 19.5 18)"/><circle cx="29" cy="30" r="5" fill="#fff" opacity="0.1"/></g>`;
  const MOON = `<g class="sd-moon"><circle class="sd-air" cx="24" cy="24" r="40" fill="url(#sd-moon-bloom)"/><circle class="sd-air" cx="24" cy="24" r="17" fill="none" stroke="#ecebe6" stroke-width="0.6" opacity="0.35"/>
    <circle cx="24" cy="24" r="13" fill="url(#sd-moon)"/><circle cx="28.5" cy="20" r="2.6" fill="#a9a8a0" opacity="0.7"/><circle cx="21" cy="29" r="1.9" fill="#a9a8a0" opacity="0.7"/><circle cx="29.5" cy="29.5" r="1.2" fill="#a9a8a0" opacity="0.7"/>
    <path d="M24 11a13 13 0 0 1 0 26 16 16 0 0 0 0-26z" fill="#17181c" opacity="0.22"/></g>`;
  const CLOUD = `<svg viewBox="0 0 64 38" aria-hidden="true"><ellipse cx="32" cy="31.5" rx="21" ry="4.5" fill="#a9a8a0"/><circle cx="12" cy="25" r="7" fill="url(#sd-puff)"/><circle cx="52" cy="24.5" r="8" fill="url(#sd-puff)"/><circle cx="20" cy="20" r="10.5" fill="url(#sd-puff)"/><circle cx="43" cy="18.5" r="11" fill="url(#sd-puff)"/><circle cx="31" cy="14.5" r="13" fill="url(#sd-puff)"/><ellipse cx="32" cy="29" rx="19" ry="5" fill="url(#sd-belly)"/></svg>`;
  // The night sky behind everything: the same stars every time, every fifth one twinkling.
  let seed = 20261111;
  const rnd = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
  const STARS = Array.from({ length: 70 }, (_, i) => { const s = rnd() < 0.18 ? 3 : rnd() < 0.5 ? 2 : 1; return `<i${i % 5 === 0 ? ' class="tw"' : ''} style="left:${(rnd() * 100).toFixed(1)}%;top:${(rnd() * 100).toFixed(1)}%;width:${s}px;height:${s}px;animation-delay:${(rnd() * 4).toFixed(1)}s"></i>`; }).join('');
  const ARC_R = 78.444;
  const arcH = (t) => (Math.sqrt(ARC_R * ARC_R - (100 * t - 50) ** 2) - (ARC_R - 18)) / 18;
  let uid = 0;

  // ---- Small parts ----
  const VOICES = [['plain', 'Plain'], ['pirate', 'Pirate'], ['genz', 'Gen Z'], ['corporate', 'Corporate'], ['oneliner', 'One-liner'], ['observational', 'Observational']];
  const SLIPS = ['Summary', 'Update', 'Map', 'Receipt'];
  // The site's copy key: two sheets that become a tick.
  const COPY_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><rect class="k-sheets" x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path class="k-sheets" d="M10.5 3.5v-.5a1.5 1.5 0 0 0-1.5-1.5H4A1.5 1.5 0 0 0 2.5 3v5A1.5 1.5 0 0 0 4 9.5h.5"/><path class="k-tick" d="m3.5 8.5 3 3 6-7"/></svg>`;
  // The lockup every card carries top left: the mark and the name, so a saved card says where it came from.
  const LOCK = `<span class="ps-lock">${LOGO}<b>standup</b></span>`;
  const SAVE_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><path class="k-sheets" d="M8 2.5v7.5M4.75 7 8 10.25 11.25 7M3 13h10"/><path class="k-tick" d="m3.5 8.5 3 3 6-7"/></svg>`;
  const PEN_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><path class="k-sheets" d="M10.8 2.7a1.6 1.6 0 0 1 2.3 2.3L6 12.1l-3.1.8.8-3.1z"/><path class="k-sheets" d="M9.6 3.9l2.5 2.5"/></svg>`;
  const PULL_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 12.5v-9M4.5 7 8 3.5 11.5 7"/></svg>`;

  // A torn edge. A tear bar leaves small teeth that are never quite even: each one a little wider
  // or deeper than the last, the odd one torn deeper. Drawn to the paper's real width, so nothing
  // repeats, and as a mask, so the paper's own shadow follows it.
  function tear(w, seed, flip) {
    let s = seed * 7919 + 104729;
    const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const H = 8, f = (y) => (flip ? H - y : y).toFixed(2), X = (x) => x.toFixed(2);
    let x = 0, d = `M0 ${f(H)} L0 ${f(4)}`;
    while (x < w) {
      const step = 2.2 + r() * 2.6, tip = 0.4 + r() * 1.5, low = 3.4 + r() * 2.6 + (r() < 0.05 ? 1.8 : 0);
      d += ` L${X(x + step * 0.25)} ${f(tip + (low - tip) * (0.5 + r() * 0.2))} L${X(x + step * 0.5)} ${f(tip)}`
         + ` L${X(x + step * 0.74)} ${f(tip + (low - tip) * (0.45 + r() * 0.2))} L${X(x + step)} ${f(low)}`;
      x += step;
    }
    d += ` L${X(w)} ${f(H)} Z`;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${X(w)}" height="${H}" viewBox="0 0 ${X(w)} ${H}" preserveAspectRatio="none"><path d="${d}"/></svg>`;
    return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`;
  }
  const CHEVRON_DOWN = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6.5 4 4 4-4"/></svg>`;
  const CHEVRON = (d) => `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="${d < 0 ? 'M9.5 3.5 5 8l4.5 4.5' : 'm6.5 3.5 4.5 4.5-4.5 4.5'}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

  // What each line of an update is: the title (the first line), a project (a plain line with
  // items under it), an item (•), a detail (◦), or a note (any other plain line, like a footer).
  function lineKinds(lines) {
    const next = (i) => lines.slice(i + 1).find((l) => l.trim()) || '';
    let first = true;
    return lines.map((l, i) => {
      if (!l.trim()) return 'gap';
      if (first) { first = false; return 'title'; }
      if (/^\s*•/.test(l)) return 'item';
      if (/^\s*◦/.test(l)) return 'sub';
      return /^\s*•/.test(next(i)) ? 'proj' : 'note';
    });
  }
  // The update as written, set like a printout: the title, each project, its items with their
  // names in ink, details under them.
  function updateHTML(text) {
    const lines = text.split('\n'), kinds = lineKinds(lines);
    return lines.map((line, i) => {
      const k = kinds[i];
      if (k === 'gap') return '';
      if (k === 'item') {
        const at = line.indexOf('→');
        return at < 0 ? `<p class="u-item">${esc(line)}</p>` : `<p class="u-item"><b>${esc(line.slice(0, at))}</b>${esc(line.slice(at))}</p>`;
      }
      return `<p class="u-${k}">${esc(line.trim())}</p>`;
    }).join('');
  }

  // ---- Copy for an app ----
  // The update is written in plain characters (•, the status marks, →), so it pastes as it is
  // anywhere. The app only adds its own bold to the title and the project names: apps with a
  // rich-text box take HTML, the others their own markup.
  const APPS = [['slack', 'Slack'], ['teams', 'Teams'], ['gchat', 'Google Chat'], ['email', 'Email'], ['whatsapp', 'WhatsApp'], ['discord', 'Discord'], ['plain', 'Plain text']];
  const APP_NAME = Object.fromEntries(APPS);
  const RICH = new Set(['slack', 'teams', 'gchat', 'email']), MARK = { whatsapp: '*', discord: '**' };
  const APP_KEY = 'standup.paste-app';
  const savedApp = () => { try { return APP_NAME[localStorage.getItem(APP_KEY)] ? localStorage.getItem(APP_KEY) : null; } catch (e) { return null; } };
  const keepApp = (a) => { try { localStorage.setItem(APP_KEY, a); } catch (e) { /* not kept here */ } };
  function forApp(text, app) {
    const lines = text.replace(/\s+$/, '').split('\n'), kinds = lineKinds(lines);
    const head = (l, i) => kinds[i] === 'title' || kinds[i] === 'proj';
    if (MARK[app]) return { plain: lines.map((l, i) => (head(l, i) ? `${MARK[app]}${l.trim()}${MARK[app]}` : l)).join('\n') };
    if (!RICH.has(app)) return { plain: lines.join('\n') };
    // Slack-style *bold* and `code` from a markup style become the real thing.
    const inline = (h) => h.replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,:;!?]|$)/g, '$1<b>$2</b>').replace(/`([^`\n]+)`/g, '<code>$1</code>');
    const html = lines.map((l, i) => {
      if (!l.trim()) return '<div><br></div>';
      const h = inline(esc(l).replace(/^ +/, (sp) => '&nbsp;'.repeat(sp.length)));
      return `<div>${head(l, i) ? `<b>${h}</b>` : h}</div>`;
    }).join('');
    return { plain: lines.join('\n'), html: `<meta charset="utf-8"><div>${html}</div>` };
  }
  // A copy event carries plain text and HTML together, and works in a frame the clipboard API is
  // shut out of. Where it can't, the clipboard API; where neither can, the caller says so.
  async function copyFor(text, app) {
    const { plain, html } = forApp(text, app);
    let done = false;
    const on = (e) => { e.clipboardData.setData('text/plain', plain); if (html) e.clipboardData.setData('text/html', html); e.preventDefault(); done = true; };
    const back = document.activeElement, ta = document.createElement('textarea');
    ta.value = plain; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    document.body.appendChild(ta); ta.select();
    document.addEventListener('copy', on);
    try { document.execCommand('copy'); } catch (e) { /* not here */ }
    document.removeEventListener('copy', on); ta.remove();
    if (back && back.focus) back.focus({ preventScroll: true });
    if (done) return true;
    try {
      if (html && window.ClipboardItem) await navigator.clipboard.write([new ClipboardItem({ 'text/plain': new Blob([plain], { type: 'text/plain' }), 'text/html': new Blob([html], { type: 'text/html' }) })]);
      else await navigator.clipboard.writeText(plain);
      return true;
    } catch (e) { return false; }
  }

  // The receipt: a real one. Thermal paper, torn top and bottom, one narrow column with dotted
  // leaders, the total in big type and, at the foot, a barcode printed from the commits themselves:
  // one bar at the minute each one landed.
  function receipt(d, rep, unitName) {
    const row = (a, b, cls = '') => `<p class="rc-row ${cls}"><span>${esc(a)}</span><i></i><b>${b}</b></p>`;
    const sec = (cap, rows) => rows.length ? `<section><h4>${cap}</h4>${rows.join('')}</section>` : '';
    const t = rep.tokens?.totals || {};
    const models = Object.entries(rep.tokens?.by_model || {}).filter(([, v]) => (v.output || 0) > 0).sort((a, b) => (b[1].cost_usd || 0) - (a[1].cost_usd || 0));
    const shown = models.slice(0, 4), more = models.slice(4);
    const agentMin = sum(d.cells, 'agent'), asks = sum(d.cells, 'asks');
    const pc = d.personal.commits;
    // Bars across the window: a day is midnight to midnight, a week or a month runs day by day.
    const t0 = date(d.w.start).getTime(), span = (date(d.w.end).getTime() - t0) / 864e5 + 1;
    const at = (c) => ((date(c.date.slice(0, 10)).getTime() - t0) / 864e5 + minOf(c.date) / 1440) / span;
    // Bars that would land on the same spot are drawn once: a year of commits stays a few hundred nodes.
    const bars = [...new Set(d.commits.map((c) => (4 + Math.round(at(c) * 768) / 4).toFixed(2)))].map((x) => `<rect x="${x}" y="0" width="${d.commits.length > 60 ? 0.7 : 1.2}" height="34"/>`).join('');
    const kind = { day: 'END OF DAY', week: 'END OF WEEK', month: 'END OF MONTH', all: 'GRAND TOTAL' }[d.kind];
    const kv = (a, b) => `<p class="rc-kv"><span>${a}</span><span>${b}</span></p>`;
    const unit = esc((unitName || '').toUpperCase());
    // Printed the way a till prints its header: the name in double height, then the facts, left and right.
    return `<div class="rc-paper">
      <header class="rc-lock">${LOCK}</header>
      <header class="rc-top"><p class="rc-brand">STANDUP</p><p class="rc-kind">${kind}</p>
        ${d.kind === 'day' ? kv(`DATE ${esc(d.w.start)}`, unit && `UNIT ${unit}`) : kv(`FROM ${esc(d.w.start)}`, `TO ${esc(d.w.end)}`) + (unit ? kv(`UNIT ${unit}`, '') : '')}
      </header>
      ${sec('WORK', [d.cells.length && row('agent time', dur(agentMin)), d.cells.length && row('your asks', asks.toLocaleString('en-US')), row('commits', d.commits.length)].filter(Boolean))}
      ${sec('COMMITS', d.projects.filter((p) => p.commits).slice(0, 6).map((p) => row(p.repo, p.commits)))}
      ${sec('NOT COMMITTED YET', d.projects.filter((p) => p.wip).slice(0, 4).map((p) => row(p.repo, plural(p.wip, 'file'))))}
      ${sec('TOKENS', [row('output', compact(t.output || 0)), row('fresh input', compact(t.fresh_input || 0)), row('cache reads', compact(t.cache_read || 0)), row('total', compact(t.grand_total || 0), 'rc-dim')])}
      ${sec('BY MODEL', shown.map(([name, v]) => row(`${name}  ${compact(v.output || 0)}`, v.cost_usd == null ? '—' : money(v.cost_usd))).concat(more.length ? [row(`${more.length} more`, money(more.reduce((a, [, v]) => a + (v.cost_usd || 0), 0)), 'rc-dim')] : []))}
      <div class="rc-total"><span>TOTAL</span><b>≈ ${money(d.cost)}</b></div>
      <p class="rc-note">Estimated at API list prices${d.pricesAsOf ? ` of ${esc(d.pricesAsOf)}` : ''}.</p>
      ${models.filter(([, v]) => v.priced_as).map(([name, v]) => `<p class="rc-note">${esc(name)} at ${esc(v.priced_as)} prices.</p>`).join('')}
      ${pc.length || d.personal.cost ? `<p class="rc-note">Personal, kept apart: ${esc([...new Set(pc.map((c) => c.repo))].join(', ') || (d.unit.personal || []).join(', '))}, ${plural(pc.length, 'commit')}, about ${money(d.personal.cost)}.</p>` : ''}
      ${d.commits.length ? `<figure class="rc-code"><svg viewBox="0 0 200 34" preserveAspectRatio="none" aria-hidden="true">${bars}</svg><figcaption>${plural(d.commits.length, 'commit')}, one bar each, at the minute it landed</figcaption></figure>` : ''}
      <p class="rc-bye">TOKENS ARE NON-REFUNDABLE</p>
    </div>`;
  }

  // ---- The summary: a poster ----
  // Built the way the Wrapped posters are: a grid of ruled cells on one flat colour, every cell
  // holding one real number with its name, and a cell with nothing to say struck through rather
  // than left blank. Day, week and month each get their own sheet, so a screenshot says which it is.
  // Its colours are a pair for the time of day it is read: light pairs by day, warm at dawn and
  // dusk, dark at night. Which pair of those comes from the period itself, so the same report at
  // the same hour always looks the same, and the next day's looks different. Every pair is AA or
  // better for the small labels (5.6:1 to 14.3:1), the way randoma11y picks them.
  const SHEETS = {
    dawn: [['#ffd2bf', '#2b1a4a'], ['#f4b6c7', '#1a1a18'], ['#ffe9a8', '#5a1f3c'], ['#c9d8ff', '#1d2a6b']],
    day: [['#ffe82d', '#1a1a18'], ['#7dffa6', '#1a1a18'], ['#9fd0ff', '#1a1a18'], ['#f4b6c7', '#1a1a18'], ['#fff7e0', '#1450dc']],
    dusk: [['#ff5a2b', '#1a1a18'], ['#ffb04a', '#2a1530'], ['#e8a0ff', '#1f0f33'], ['#2d1b4e', '#ffb04a']],
    night: [['#16171f', '#ffe82d'], ['#1b2147', '#f4b6c7'], ['#1450dc', '#ffffff'], ['#0f2e24', '#7dffa6'], ['#1a1a18', '#9fd0ff']],
  };
  const phase = (m) => (m < 330 || m >= 1230 ? 'night' : m < 480 ? 'dawn' : m < 1050 ? 'day' : 'dusk');
  const sheet = (d, m) => {
    const set = SHEETS[phase(m)], key = `${d.kind}${d.w.start}`;
    let h = 7; for (const c of key) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return set[h % set.length];
  };
  // The day as first drawn: the number, the line, and the day in eight three-hour blocks.
  function posterDay(d, v, o = {}) {
    const asks = d.cells.length ? sum(d.cells, 'asks') : null;
    const stat = (val, label, area) => val == null || val === ''
      ? `<div class="ps-cell ps-x" style="grid-area:${area}" aria-hidden="true"></div>`
      : `<div class="ps-cell ps-stat" style="grid-area:${area}"><b>${val}</b><span>${label}</span></div>`;
    const stats = [
      stat(asks == null ? null : asks.toLocaleString('en-US'), asks === 1 ? 'ask' : 'asks', 's1'),
      stat(d.commits.length.toLocaleString('en-US'), d.commits.length === 1 ? 'commit' : 'commits', 's2'),
      stat(d.out ? compact(d.out) : null, 'tokens out', 's3'),
      stat(d.cost ? money(d.cost) : null, 'list price', 's4'),
    ].join('');
    const top = (line) => `<div class="ps-cell ps-big" style="grid-area:num"><span class="su-num" data-n="${v.num}" style="--len:${Math.max(2, v.num.toLocaleString('en-US').length)}">${v.num.toLocaleString('en-US')}</span></div>
      <div class="ps-cell ps-what" style="grid-area:what"><span>${esc(v.what)}</span></div>
      <div class="ps-cell ps-hook" style="grid-area:hook"><p>${esc(line || v.line)}</p></div>`;
    const head = top();
    const byDate = new Map();
    if (d.cells.length) d.cells.forEach((c) => byDate.set(c.date, (byDate.get(c.date) || 0) + c.agent));
    else d.commits.forEach((c) => { const k = c.date.slice(0, 10); byDate.set(k, (byDate.get(k) || 0) + 1); });
    const show = (m) => (d.cells.length ? (m ? dur(m) : '') : m ? String(m) : '');
    const today = o.today || '';

    if (d.kind === 'day') {
      // The day as a programme: eight three-hour blocks, each as long as the agents worked in it.
      const BLOCKS = [['12–3am', 'after midnight'], ['3–6am', 'before dawn'], ['6–9am', 'early'], ['9–12', 'morning'], ['12–3pm', 'midday'], ['3–6pm', 'afternoon'], ['6–9pm', 'evening'], ['9–12pm', 'late']];
      const hours = Array(24).fill(0);
      if (d.cells.length) d.cells.forEach((c) => (hours[c.hour] += c.agent)); else d.commits.forEach((c) => (hours[+c.date.slice(11, 13)] += 1));
      const vals = BLOCKS.map((_, i) => hours[i * 3] + hours[i * 3 + 1] + hours[i * 3 + 2]);
      const top = Math.max(...vals), peak = top ? vals.indexOf(top) : -1;
      const live = d.w.start === today && o.nowMin != null;
      const rows = BLOCKS.map(([h, name], i) => {
        const ahead = live && i * 180 > o.nowMin && !vals[i];
        const cls = i === peak ? 'is-peak' : ahead ? 'is-ahead' : vals[i] ? '' : 'is-none';
        return `<div class="pr-row ${cls}"><span class="pr-h">${h}</span><span class="pr-n">${ahead ? 'to come' : name}</span><i style="--v:${top ? (vals[i] / top).toFixed(3) : 0}"></i><b>${show(vals[i])}</b></div>`;
      }).join('');
      return `<div class="ps ps-day">${head}<div class="ps-cell ps-prog" style="grid-area:list"><span class="ps-cap">${d.cells.length ? 'Agent work, three hours at a time' : 'Commits, three hours at a time'}</span><div class="pr">${rows}</div></div>${stats}</div>`;
    }

    return '';
  }

  // Four sheets, each after a different Wrapped poster, so a screenshot says which period it is:
  // a day is a programme (Peak 3 PM), a week a stack of weekdays (Thursdays), a month a skyline
  // (November), all of it the letters in cells (Standup Wrapped). Same colours, same ruled cells.
  function poster(d, v, o = {}) {
    const agentMode = d.cells.length > 0;
    const asks = agentMode ? sum(d.cells, 'asks') : null;
    const show = (m) => (agentMode ? (m ? dur(m) : '') : m ? String(m) : '');
    const short = (m) => (agentMode ? (m >= 60 ? `${Math.round(m / 60)}h` : `${m}m`) : String(m));
    const today = o.today || '';
    const cell = (area, cls, html) => `<div class="ps-cell ${cls}" style="grid-area:${area}">${html}</div>`;
    const stat = (area, val, label) => val == null || val === '' ? `<div class="ps-cell ps-x" style="grid-area:${area}" aria-hidden="true"></div>` : cell(area, 'ps-stat', `<b>${val}</b><span>${label}</span>`);
    const nAsks = asks == null ? null : asks.toLocaleString('en-US'), nCommits = d.commits.length.toLocaleString('en-US');
    const tokens = d.out ? compact(d.out) : null, price = d.cost ? money(d.cost) : null;
    const byDate = new Map();
    if (agentMode) d.cells.forEach((c) => byDate.set(c.date, (byDate.get(c.date) || 0) + c.agent));
    else d.commits.forEach((c) => { const k = c.date.slice(0, 10); byDate.set(k, (byDate.get(k) || 0) + 1); });
    const total = agentMode ? sum(d.cells, 'agent') : d.commits.length;
    const num = (n, suf = '') => `<b class="su-num" data-n="${n}" data-suf="${suf}">${n.toLocaleString('en-US')}${suf}</b>`;
    const bigTotal = agentMode ? (total >= 120 ? num(Math.round(total / 60), 'h') : num(total, 'm')) : num(total);

    if (d.kind === 'day') return posterDay(d, v, o);

    if (d.kind === 'week') {
      // The weekdays stacked, one band each, the same size, so the type stays one size. Each band
      // carries its day hour by hour: a bar per hour, as tall as the work in it, on one shared scale.
      const days = Array.from({ length: 7 }, (_, i) => addDays(d.w.start, i));
      const vals = days.map((k) => byDate.get(k) || 0), top = Math.max(...vals), pk = top ? vals.indexOf(top) : -1;
      const hrs = days.map(() => Array(24).fill(0));
      if (agentMode) d.cells.forEach((c) => { const i = days.indexOf(c.date); if (i >= 0) hrs[i][c.hour] += c.agent; });
      else d.commits.forEach((c) => { const i = days.indexOf(c.date.slice(0, 10)); if (i >= 0) hrs[i][+c.date.slice(11, 13)]++; });
      const hmax = Math.max(1, ...hrs.flat());
      const spark = (h) => `<svg class="wb-h" viewBox="0 0 24 10" preserveAspectRatio="none" aria-hidden="true"><path class="wb-base" d="M0 9.85H24"/>${h.map((x, i) => (x ? `<rect x="${i + 0.14}" y="${(10 - Math.max(0.6, (x / hmax) * 10)).toFixed(2)}" width="0.72" height="${Math.max(0.6, (x / hmax) * 10).toFixed(2)}"/>` : '')).join('')}</svg>`;
      const bands = days.map((k, i) => {
        const ahead = today && k > today && !vals[i], none = !vals[i] && !ahead, wd = DOW[date(k).getDay()];
        return `<div class="wb${i === pk ? ' is-pk' : ''}${ahead ? ' is-ahead' : ''}${none ? ' is-none' : ''}"><span class="wb-n"><span class="wb-full">${wd}</span><span class="wb-abbr">${wd.slice(0, 3)}</span></span>${ahead ? '<span></span>' : spark(hrs[i])}<span class="wb-v">${ahead ? 'to come' : vals[i] ? short(vals[i]) : '0'}</span></div>`;
      }).join('') + '<div class="wb wb-axis" aria-hidden="true"><span></span><span class="wb-ax"><i>12am</i><i>6am</i><i>noon</i><i>6pm</i><i>12am</i></span><span></span></div>';
      const best = pk >= 0 ? DOW[date(days[pk]).getDay()] : null;
      return `<div class="ps ps-week">
        <div class="ps-cell wk-bands" style="grid-area:bands">${bands}</div>
        ${cell('num', 'wk-num', `${bigTotal}<span>${esc(v.what)}</span>`)}
        ${cell('what', 'wk-hook', `<p>${best ? `<b>${best}</b> ` : ''}${esc(best && agentMode ? `did ${short(top)} of it.` : v.line)}</p>`)}
        ${stat('s1', nAsks, 'asks')}${stat('s2', nCommits, 'commits')}${stat('s3', tokens, 'tokens out')}${stat('s4', price, 'at list price')}
      </div>`;
    }

    if (d.kind === 'month') {
      // The month as a calendar: a ruled cell a day, Monday first, shaded by the day's work on four
      // steps (the map's scale), the busiest day ringed. Cells outside the month are struck through.
      const n = d.w.days || 30, days = Array.from({ length: n }, (_, i) => addDays(d.w.start, i));
      const vals = days.map((k) => byDate.get(k) || 0), top = Math.max(...vals), pk = top ? vals.indexOf(top) : -1;
      const lead = (date(d.w.start).getDay() + 6) % 7, weeks = Math.ceil((lead + n) / 7);
      const step = (x) => (x ? Math.min(4, 1 + Math.floor(Math.sqrt(x / top) * 4)) : 0);
      const cells = [];
      for (let i = 0; i < weeks * 7; i++) {
        const j = i - lead;
        if (j < 0 || j >= n) { cells.push('<span class="mc is-out ps-x" aria-hidden="true"></span>'); continue; }
        const k = days[j], x = vals[j], ahead = today && k > today && !x;
        const cls = ahead ? 'is-ahead' : x ? `s${step(x)}${j === pk ? ' is-pk' : ''}` : 'is-none';
        const say = `${DOW[date(k).getDay()]} ${j + 1}: ${ahead ? 'still to come' : x ? (agentMode ? `${dur(x)} of agent work` : plural(x, 'commit')) : 'no work'}`;
        cells.push(`<span class="mc ${cls}" role="img" aria-label="${esc(say)}"><b class="mc-d">${j + 1}</b>${x ? `<i class="mc-v">${short(x)}</i>` : ''}</span>`);
      }
      const head = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((w) => `<span class="mc-h"><span class="wb-full">${w}</span><span class="wb-abbr">${w[0]}</span></span>`).join('');
      const big = agentMode && total >= 120 ? Math.round(total / 60) : total;
      const unit = agentMode ? (total >= 120 ? 'hours' : 'minutes') : 'commits';
      const worked = vals.filter(Boolean).length, name = FULLMON[date(d.w.start).getMonth()];
      const lo = Math.min(...vals.filter(Boolean)), sw = (k) => `<i class="mc-sw s${k}"></i>`;
      return `<div class="ps ps-month">
        <div class="ps-cell ps-big" style="grid-area:num"><span class="su-num" data-n="${big}" style="--len:${Math.max(3, String(big).length + 1)}">${big.toLocaleString('en-US')}</span></div>
        ${cell('what', 'ps-what', `<span>${unit} of ${agentMode ? 'agent work' : 'work'} in ${name}</span>`)}
        ${cell('hook', 'ps-hook', `<p>${worked} of ${n} days with work.${pk >= 0 ? ` The ${ordinal(pk + 1)} was the biggest, ${short(top)}.` : ''}</p>`)}
        ${cell('key', 'mo-key', top ? `<span class="mo-k">${short(lo)}</span>${[1, 2, 3, 4].map(sw).join('')}<span class="mo-k">${short(top)}</span>` : '')}
        <div class="ps-cell mo-cal" style="grid-area:cal;grid-template-rows:auto repeat(${weeks}, minmax(var(--mc-min, 0px), 1fr))">${head}${cells.join('')}</div>
        ${stat('s1', nAsks, asks === 1 ? 'ask' : 'asks')}${stat('s2', nCommits, d.commits.length === 1 ? 'commit' : 'commits')}${stat('s3', tokens, 'tokens out')}${stat('s4', price, 'list price')}
      </div>`;
    }

    // All of it: the words in cells, a cell per letter and a struck one per space; the numbers
    // under them; the hours as digits; every week since the first, a bar each.
    const start = o.first || d.w.start, sd = date(start);
    const weeks = new Map(); d.commits.forEach((c) => { const k = monday(c.date.slice(0, 10)); weeks.set(k, (weeks.get(k) || 0) + 1); });
    const wkeys = []; for (let k = monday(start); k <= (o.today || d.w.end); k = addDays(k, 7)) wkeys.push(k);
    const wtop = Math.max(1, ...wkeys.map((k) => weeks.get(k) || 0));
    const strip = wkeys.map((k, i) => { const c = weeks.get(k) || 0, h = c ? Math.max(2, (c / wtop) * 40) : 0.6; return `<rect x="${i}" y="${(40 - h).toFixed(2)}" width="0.62" height="${h.toFixed(2)}"/>`; }).join('');
    let best = ['', 0]; byDate.forEach((m, k) => { if (m > best[1]) best = [k, m]; });
    let run = 0, longest = 0, prev = null;
    [...new Set(d.commits.map((c) => c.date.slice(0, 10)).concat([...byDate.keys()]))].sort().forEach((k) => { run = prev && addDays(prev, 1) === k ? run + 1 : 1; longest = Math.max(longest, run); prev = k; });
    const repos = new Set(d.commits.map((c) => c.repo).concat(d.cells.map((c) => c.project))).size;
    const worked = new Set(d.commits.map((c) => c.date.slice(0, 10)).concat(d.cells.filter((c) => c.agent || c.asks).map((c) => c.date))).size;
    const bd = best[0] ? date(best[0]) : null;
    const letters = 'ALL OF IT'.split('').map((ch) => ch === ' ' ? '<div class="ps-cell ps-x al-l" aria-hidden="true"></div>' : `<div class="ps-cell al-l"><span>${ch}</span></div>`).join('');
    const stats = [[nAsks, 'asks'], [nCommits, 'commits'], [tokens, 'tokens out'], [price, 'at list price'], [String(repos), 'repos'], [worked.toLocaleString('en-US'), 'days with work'],
      [longest > 1 ? `${longest}d` : null, 'longest streak'], [bd ? `${bd.getDate()} ${MON[bd.getMonth()]}` : null, bd ? `biggest day, ${short(best[1])}` : ''], [worked && agentMode ? dur(Math.round(total / worked)) : null, 'a working day']]
      // Two rows on the nine columns: the four totals first, the list price widest; then the five smaller facts.
      .map(([x, l], i) => { const sp = `--span:${[2, 2, 2, 3, 1, 2, 2, 2, 2][i]}`; return x == null ? `<div class="ps-cell ps-x al-s" style="${sp}" aria-hidden="true"></div>` : `<div class="ps-cell al-s" style="${sp}"><span>${esc(l)}</span><b>${x}</b></div>`; }).join('');
    const hrs = agentMode ? Math.round(total / 60) : total, digits = String(hrs).split('');
    const dig = digits.map((ch) => `<div class="ps-cell al-d"><span>${ch}</span></div>`).join('');
    return `<div class="ps ps-all">${letters}${stats}${dig}<div class="ps-cell al-what" style="grid-column:span ${9 - digits.length}"><b>${agentMode ? 'hours' : 'commits'}</b><span>${esc(agentMode ? `of agent work since ${sd.getDate()} ${MON[sd.getMonth()]} ${sd.getFullYear()}` : `since ${sd.getDate()} ${MON[sd.getMonth()]} ${sd.getFullYear()}`)}</span></div>
      <div class="ps-cell al-strip"><span>Every week since ${sd.getDate()} ${MON[sd.getMonth()]} ${sd.getFullYear()}, a bar for its commits</span><svg viewBox="0 0 ${wkeys.length} 40" preserveAspectRatio="none" aria-hidden="true">${strip}</svg></div></div>`;
  }

  // ---- The minimap: the four cards in small, under the pile ----
  // Each one is a little drawing of its own card, from the same numbers: the poster in its colours
  // with its number, the update as lines of text, the map as the day in tiles, the receipt as a
  // torn strip. The card on top is lifted. They are the way to jump; the arrows step.
  function minis(d, v, colours) {
    const hours = Array(24).fill(0);
    if (d.cells.length) d.cells.forEach((c) => (hours[c.hour] += c.agent)); else d.commits.forEach((c) => (hours[+c.date.slice(11, 13)] += 1));
    const top = Math.max(1, ...hours);
    const tiles = hours.map((m) => `<i style="--a:${m ? (0.25 + 0.75 * m / top).toFixed(2) : 0}"></i>`).join('');
    const art = {
      Summary: `<span class="mm-poster" style="--sheet:${colours[0]};--pk:${colours[1]}"><b>${esc(v.num)}</b></span>`,
      Update: '<span class="mm-text"><i></i><i></i><i></i><i></i><i></i></span>',
      Map: `<span class="mm-poster mm-map" style="--sheet:${colours[0]};--pk:${colours[1]}"><span class="mm-tiles">${tiles}</span></span>`,
      Receipt: '<span class="mm-strip"><i></i><i></i><i></i><i></i><i></i><i></i></span>',
    };
    return SLIPS.map((name, i) => `<button type="button" data-i="${i}" aria-label="${name}"><span class="mm">${art[name]}</span><span class="mm-name">${name}</span></button>`).join('');
  }

  // ---- The horizon: the site's sun dial, opened from the sun in the header ----
  function dialHTML(id) {
    return `<div class="su-dial" data-uid="${id}">
      <div class="sd-field">
        <svg class="sd-arcs" viewBox="0 0 100 18" preserveAspectRatio="none" aria-hidden="true">
          <defs><clipPath id="${id}-past"><rect class="sd-past" x="0" y="-2" width="0" height="22"/></clipPath></defs>
          <path class="sd-wash" d="M0 18A78.444 78.444 0 0 1 100 18Z" clip-path="url(#${id}-past)"/>
          <path class="sd-arc" d="M0 18A78.444 78.444 0 0 1 100 18"/>
          <path class="sd-trail" d="M0 18A78.444 78.444 0 0 1 100 18" clip-path="url(#${id}-past)"/>
        </svg>
        <span class="sd-cloud" style="left:24%;bottom:30%">${CLOUD}</span>
        <span class="sd-cloud sd-cloud-far" style="left:71%;bottom:50%">${CLOUD}</span>
        <div class="sd-body"><svg class="sd-shape" viewBox="0 0 48 48" aria-hidden="true">${SUN}${MOON}</svg>
          <div class="sd-tag"><span class="sd-time"></span><span class="sd-hint">Drag the sun</span><button class="sd-now" type="button" hidden>Now</button></div>
        </div>
      </div>
      <input class="sd-range" type="range" min="0" max="1435" step="5" aria-label="Hour, for the colours">
      <div class="sd-rail" aria-hidden="true"><span class="sd-burn"></span>${[0, 0.25, 0.5, 0.75, 1].map((a, i) => `<span class="sd-tick" style="--at:${a}">${['12am', '6am', 'noon', '6pm', '12am'][i]}</span>`).join('')}</div>
    </div>`;
  }

  // ---- When: a day, a week, a month or all of it ----
  // A period has a scope and the date it is anchored on. Today and yesterday are a press away;
  // the calendar picks any other day, week or month.
  const CAL_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><rect x="2.5" y="3.5" width="11" height="10" rx="1.5"/><path d="M2.5 6.5h11M5.5 2v3M10.5 2v3"/></svg>`;
  const yearOf = (k) => +k.slice(0, 4);
  const dayName = (k, today) => { const x = date(k); return `${DOW[x.getDay()]} ${x.getDate()} ${MON[x.getMonth()]}${yearOf(k) !== yearOf(today) ? ` ${yearOf(k)}` : ''}`; };
  const spanName = (r, today) => {
    const s = date(r.start), e = date(r.end), y = yearOf(r.end) !== yearOf(today) ? ` ${yearOf(r.end)}` : '';
    return s.getMonth() === e.getMonth() ? `${s.getDate()}–${e.getDate()} ${MON[s.getMonth()]}${y}` : `${s.getDate()} ${MON[s.getMonth()]} – ${e.getDate()} ${MON[e.getMonth()]}${y}`;
  };
  const monthName = (k) => `${FULLMON[date(k).getMonth()]} ${yearOf(k)}`;
  function quick(scope, today) {
    if (scope === 'day') return [['Today', today], ['Yesterday', addDays(today, -1)]];
    if (scope === 'week') return [['This week', monday(today)], ['Last week', addDays(monday(today), -7)]];
    if (scope === 'month') return [['This month', monthStart(today)], ['Last month', addMonths(today, -1)]];
    return [];
  }
  // What a period is called: its quick name if it has one, else its dates.
  function periodName(scope, a, o, short) {
    const r = range(scope, a, o), q = quick(scope, o.today).find(([, k]) => range(scope, k).start === r.start);
    if (scope === 'all') return 'All of it';
    if (q) return q[0];
    return scope === 'day' ? (short ? dayName(a, o.today).replace(/^(\w{3})\w*/, '$1') : dayName(a, o.today)) : scope === 'week' ? spanName(r, o.today) : monthName(r.start);
  }
  // The period: a segmented control of three keys, Today, Yesterday and the calendar, with a raised
  // pill under the one on show that slides when it changes. The calendar picks any day, week or
  // month, or all of it, and its key then carries that period's name.
  function whenHTML(scope, a, o) {
    const y = addDays(o.today, -1), r = range(scope, a, o);
    const on = (k) => scope === 'day' && r.start === k, picked = !on(o.today) && !on(y);
    const key = (k, name, cls) => `<button type="button" class="seg-k ${cls}" data-a="${k}" aria-pressed="${on(k)}">${name}</button>`;
    return `<div class="su-when"><div class="su-seg" role="group" aria-label="Period"><span class="seg-pill" aria-hidden="true"></span>${key(o.today, 'Today', 'seg-t')}${key(y, 'Yesterday', 'seg-y')}<button type="button" class="seg-k seg-cal" data-pick aria-haspopup="dialog" aria-expanded="false" aria-pressed="${picked}" aria-label="${picked ? esc(periodName(scope, a, o)) : 'Pick a day, a week or a month'}" title="Pick a day, a week or a month">${CAL_ICON}${picked ? `<span>${esc(periodName(scope, a, o, true))}</span>` : ''}</button></div></div>`;
  }
  // The header is always one line. Where the picker doesn't fit whole, the quick keys that aren't
  // on show step out, Yesterday first; then a long period name ends in an ellipsis.
  const FITS = ['', 'no-y', 'no-quick'];
  function seg(el, reduce) {
    const track = el.querySelector('.su-seg'); if (!track) return;
    const bar = track.closest('.su-bar'), pill = track.querySelector('.seg-pill');
    const g = window.gsap;
    const box = (b) => (b ? { x: b.offsetLeft, y: b.offsetTop, width: b.offsetWidth, height: b.offsetHeight } : { x: 0, y: 0, width: 0, height: 0 });
    const rect = () => {
      if (bar) for (const fit of FITS) { bar.dataset.fit = fit; if (bar.scrollWidth <= bar.clientWidth + 1) break; }
      return box(track.querySelector('.seg-k[aria-pressed="true"]'));
    };
    const place = (r) => (g ? g.set(pill, r) : Object.assign(pill.style, { transform: `translate(${r.x}px,${r.y}px)`, width: r.width + 'px', height: r.height + 'px' }));
    // A key pressed: it shows pressed and the pill goes to it at once, while its report loads.
    el._segTo = (b) => {
      track.querySelectorAll('.seg-k').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      const r = box(b);
      if (g && !reduce) g.to(pill, { ...r, duration: 0.42, ease: 'power3.inOut', overwrite: true }); else place(r);
      el._segFrom = null;
    };
    const to = rect(), from = el._segFrom;
    el._segFrom = null;
    if (g && !reduce && from && from.width) g.fromTo(pill, from, { ...to, duration: 0.42, ease: 'power3.inOut' });
    else place(to);
    if (window.ResizeObserver) { el._segRO && el._segRO.disconnect(); (el._segRO = new ResizeObserver(() => place(rect()))).observe(bar || track); }
    // Remember where the pill is, so the next render can slide it from here.
    track.addEventListener('pointerdown', () => {
      el._segFrom = g ? { x: g.getProperty(pill, 'x'), y: g.getProperty(pill, 'y'), width: pill.offsetWidth, height: pill.offsetHeight } : null;
    }, true);
  }

  // The calendar under "Pick a ...": a month of days for a day or a week, a year of months for a
  // month. Days with work carry a dot, darker the more there was, so the empty ones are plain to see
  // before anyone picks one. Nothing after today and nothing before the first record can be picked.
  function heat(o, keys) {
    const v = keys.reduce((a, k) => a + (o.days?.[k] || 0), 0);
    if (!v) return 0;
    const top = o.daysTop || 1;
    return Math.min(3, 1 + Math.floor((2.999 * Math.log1p(v / keys.length)) / Math.log1p(top)));
  }
  function calHTML(scope, a, view, o, mark = true) {
    const ok = (k) => k <= o.today && (!o.first || k >= (scope === 'day' ? o.first : scope === 'week' ? monday(o.first) : monthStart(o.first)));
    const cur = mark ? range(scope, a, o).start : null;
    if (scope === 'month') {
      const y = yearOf(view);
      const cells = MON.map((m, i) => {
        const k = `${y}-${String(i + 1).padStart(2, '0')}-01`, r = range('month', k), keys = [];
        for (let x = k; x <= r.end; x = addDays(x, 1)) keys.push(x);
        return `<button type="button" class="cal-m" data-k="${k}" data-h="${heat(o, keys)}" aria-pressed="${k === cur}" ${ok(k) ? '' : 'disabled'} aria-label="${FULLMON[i]} ${y}"><span>${m}</span><i></i></button>`;
      }).join('');
      return `<div class="cal-head"><button type="button" class="cal-nav" data-nav="-12" aria-label="Previous year" ${yearOf(o.first || view) >= y ? 'disabled' : ''}>${CHEVRON(-1)}</button><b>${y}</b><button type="button" class="cal-nav" data-nav="12" aria-label="Next year" ${yearOf(o.today) <= y ? 'disabled' : ''}>${CHEVRON(1)}</button></div><div class="cal-months">${cells}</div>`;
    }
    const m0 = monthStart(view), start = monday(m0), end = addDays(monday(addDays(addMonths(m0, 1), -1)), 6), rows = [];
    for (let w = start; w <= end; w = addDays(w, 7)) {
      const days = Array.from({ length: 7 }, (_, i) => addDays(w, i));
      const cell = (k) => `<span class="cal-d${k.slice(0, 7) !== m0.slice(0, 7) ? ' is-out' : ''}${k === o.today ? ' is-today' : ''}" data-h="${heat(o, [k])}">${+k.slice(8)}<i></i></span>`;
      rows.push(scope === 'week'
        ? `<button type="button" class="cal-row" data-k="${w}" aria-pressed="${w === cur}" ${ok(w) ? '' : 'disabled'} aria-label="Week of ${dayName(w, o.today)}">${days.map(cell).join('')}</button>`
        : `<div class="cal-row">${days.map((k) => `<button type="button" class="cal-b" data-k="${k}" aria-pressed="${k === cur}" ${ok(k) ? '' : 'disabled'} aria-label="${dayName(k, o.today)}">${cell(k)}</button>`).join('')}</div>`);
    }
    const prevOk = !o.first || m0 > monthStart(o.first), nextOk = m0 < monthStart(o.today);
    return `<div class="cal-head"><button type="button" class="cal-nav" data-nav="-1" aria-label="Previous month" ${prevOk ? '' : 'disabled'}>${CHEVRON(-1)}</button><b>${monthName(m0)}</b><button type="button" class="cal-nav" data-nav="1" aria-label="Next month" ${nextOk ? '' : 'disabled'}>${CHEVRON(1)}</button></div>
      <div class="cal-dow" aria-hidden="true">${['M', 'T', 'W', 'T', 'F', 'S', 'S'].map((x) => `<span>${x}</span>`).join('')}</div><div class="cal-grid${scope === 'week' ? ' is-weeks' : ''}">${rows.join('')}</div>`;
  }
  // Empty selections are normal here (each sheet animates its own parts), so GSAP need not warn.
  window.gsap && window.gsap.config({ nullTargetWarn: false });

  function picker(el, scope, a, o, reduce) {
    const key = el.querySelector('[data-pick]');
    if (!key) return;
    const g = window.gsap;
    // The tab the calendar shows: the period's own scope, a day's for all of it.
    let pop = null, view = range(scope, a, o).start, sc = scope === 'all' ? 'day' : scope;
    const f0 = date(o.first || view);
    const SCS = [['day', 'Day'], ['week', 'Week'], ['month', 'Month']];
    const close = (back) => {
      if (!pop) return;
      const p = pop; pop = null; key.setAttribute('aria-expanded', 'false');
      document.removeEventListener('pointerdown', outside, true);
      if (g && !reduce) g.to(p, { autoAlpha: 0, y: -4, duration: 0.12, ease: 'power2.in', onComplete: () => p.remove() }); else p.remove();
      if (back) key.focus();
    };
    const outside = (e) => { if (pop && !pop.contains(e.target) && !key.contains(e.target)) close(false); };
    const fill = (focusKey) => {
      pop.innerHTML = `<div class="su-picker cal-tabs" role="group" aria-label="Pick by">${SCS.map(([k, n]) => `<button type="button" data-sc="${k}" aria-pressed="${k === sc}">${n}</button>`).join('')}</div>${calHTML(sc, a, view, o, sc === scope)}<button type="button" class="cal-all" data-all aria-pressed="${scope === 'all'}"><b>All of it</b><span>since ${f0.getDate()} ${MON[f0.getMonth()]} ${f0.getFullYear()}</span></button>`;
      const t = (focusKey && pop.querySelector(`[data-k="${focusKey}"]:not([disabled])`)) || pop.querySelector('[aria-pressed="true"]:not([disabled])') || pop.querySelector('[data-k]:not([disabled])');
      t && t.focus({ preventScroll: true });
    };
    const open = () => {
      pop = document.createElement('div');
      pop.className = 'su-pop'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', key.getAttribute('aria-label'));
      const when = el.querySelector('.su-when');
      when.appendChild(pop);
      key.setAttribute('aria-expanded', 'true');
      fill();
      if (g && !reduce) g.fromTo(pop, { autoAlpha: 0, y: -6, scale: 0.98 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.2, ease: 'power3.out' });
      document.addEventListener('pointerdown', outside, true);
      // Tabbing out of the calendar closes it.
      pop.addEventListener('focusout', (e) => { if (e.relatedTarget && !pop?.contains(e.relatedTarget) && e.relatedTarget !== key) close(false); });
      pop.addEventListener('click', (e) => {
        const nav = e.target.closest('[data-nav]'), pickd = e.target.closest('[data-k]'), tab = e.target.closest('[data-sc]');
        if (tab) { sc = tab.dataset.sc; fill(); pop.querySelector(`[data-sc="${sc}"]`).focus(); }
        else if (e.target.closest('[data-all]')) { close(false); o.onPick && o.onPick('all', a); }
        else if (nav) { const n = +nav.dataset.nav; view = addMonths(view, n); fill(); pop.querySelector(`[data-nav="${n}"]:not([disabled])`)?.focus(); }
        else if (pickd && !pickd.disabled) { close(false); o.onPick && o.onPick(sc, pickd.dataset.k); }
      });
      // Arrow keys walk the calendar: a day at a time, a week up or down, a month at a time in the year.
      pop.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') { e.preventDefault(); close(true); return; }
        const at = document.activeElement?.dataset?.k;
        const step = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: sc === 'month' ? -3 : -7, ArrowDown: sc === 'month' ? 3 : 7 }[e.key];
        if (!at || !step) return;
        e.preventDefault();
        const next = sc === 'month' ? addMonths(at, step) : sc === 'week' ? addDays(at, step > 0 ? 7 : -7) : addDays(at, step);
        if (next.slice(0, sc === 'month' ? 4 : 7) !== view.slice(0, sc === 'month' ? 4 : 7)) view = next;
        fill(next);
      });
    };
    key.addEventListener('click', () => (pop ? close(true) : open()));
    el._bin.push(() => document.removeEventListener('pointerdown', outside, true));
  }

  // ---- Nothing to show ----
  // When a period is empty the view says so in the poster's own grammar, and gives one obvious
  // thing to do next: go to the nearest period that has work, run the check, or try again.
  function nearest(scope, a, o, dir) {
    const keys = o.dayKeys || [], r = range(scope, a, o);
    const k = dir < 0 ? [...keys].reverse().find((x) => x < r.start) : keys.find((x) => x > r.end && x <= o.today);
    return k ? range(scope, k).start : null;
  }
  // ---- Asking the agent ----
  // Where the view can't do a thing itself, it says so on the card, shows the prompt that does
  // it, and keeps saying what happened: in the message box, sent, copied, or what to try instead.
  const TICK = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="m3.5 8.5 3 3 6-7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  const ASK_SAY = {
    slow: 'This app hasn’t sent the report yet, and it may still come. Or send your agent this prompt: the report opens as new cards in the chat.',
    period: 'These cards can’t load another period in this app. Your agent can: send it this prompt and the report opens as new cards in the chat.',
    write: 'Your agent writes the update. Send it this prompt and the update shows in the new cards in the chat.',
    check: 'Your agent runs the check. Send it this prompt and it answers in the chat.',
    setup: 'These cards can’t save settings in this app. Your agent can: send it this prompt and it saves your answers for every update.',
    forget: 'These cards can’t change your style in this app. Your agent can: send it this prompt and the line is gone from every update.',
    kept: 'It’s in your message box. Press Enter to send it.',
    sent: 'Sent. Your agent answers in the chat; a report comes back as new cards.',
    taken: 'Passed to the app. If it’s waiting in your message box, press Enter to send it.',
    refused: 'The app didn’t take it. Copy the prompt, paste it into your message box and press Enter.',
    copied: 'Copied. Paste it into your message box and press Enter.',
    nocopy: `This app blocks copying, so the prompt is selected: press ${/Mac|iP/.test(navigator.platform) ? '⌘C' : 'Ctrl+C'}, paste it into your message box and press Enter.`,
  };
  // In the browser view there is no chat to send to: the prompt is copied into the agent instead.
  const ASK_SAY_LOCAL = {
    write: 'Your agent writes the update. Copy this prompt into it and the update opens here as new cards.',
    check: 'Your agent runs the check. Copy this prompt into it and it answers there.',
    copied: 'Copied. Paste it into your agent and press Enter.',
    nocopy: `Copying is blocked here, so the prompt is selected: press ${/Mac|iP/.test(navigator.platform) ? '⌘C' : 'Ctrl+C'}, paste it into your agent and press Enter.`,
  };
  const askSay = (key, local) => (local && ASK_SAY_LOCAL[key]) || ASK_SAY[key] || '';
  const ASK_DONE = { kept: 'In your message box', sent: 'Sent', taken: 'Passed to the app' };
  function askHTML(ask, o) {
    const name = ask.scope ? periodName(ask.scope, ask.anchor, o) : '';
    const lower = name.charAt(0).toLowerCase() + name.slice(1);
    const title = ask.kind === 'period' || ask.kind === 'slow' ? `Ask your agent for ${/^(Today|Yesterday|This|Last|All)\b/.test(name) ? lower : name}.`
      : { write: 'Ask your agent to write the update.', setup: 'Ask your agent to save your setup.', forget: 'Ask your agent to forget it.' }[ask.kind] || 'Ask your agent to run the check.';
    const from = ask.from && ask.from.scope ? periodName(ask.from.scope, ask.from.anchor, o) : 'the report';
    return `<header class="slip-head ps-head"><span class="ps-lock">${LOGO}<b>standup</b></span><span>${esc(name || 'Your agent')}</span></header>
      <div class="ps ps-ask${o.local ? ' is-local' : ''}">
        <div class="ps-cell ps-msg" style="grid-area:msg"><p class="ps-title">${esc(title)}</p><p class="ps-line" aria-live="polite">${esc(askSay(ask.kind, o.local))}</p></div>
        <button type="button" class="ps-cell ps-alt" data-ask="back" style="grid-area:back"><span>Back to</span><b>${esc(from)}</b></button>
        <div class="ps-cell ps-prc" style="grid-area:pr"><span>The prompt</span><p class="ps-pr">${esc(ask.text)}</p></div>
        ${o.local ? `<button type="button" class="ps-cell ps-go" data-ask="copy" style="grid-area:go"><span>Copy the prompt</span>${CHEVRON(1)}</button>`
    : `<button type="button" class="ps-cell ps-go" data-ask="send" style="grid-area:go"><span>Send to the chat</span>${CHEVRON(1)}</button>
        <button type="button" class="ps-cell ps-alt" data-ask="copy" style="grid-area:cp"><span>Or</span><b>Copy the prompt</b></button>`}
      </div>`;
  }
  function wireAsk(el, opts) {
    const line = el.querySelector('.ps-ask .ps-line');
    el.querySelectorAll('.ps-ask [data-ask]').forEach((b) => b.addEventListener('click', async () => {
      const act = b.dataset.ask;
      if (act === 'back') { opts.onAsk('back'); return; }
      if (b.dataset.state === 'busy') return;
      b.dataset.state = 'busy';
      const said = await opts.onAsk(act);
      delete b.dataset.state;
      if (!el.contains(b)) return;
      line.textContent = askSay(said, opts.local);
      if (act === 'send' && ASK_DONE[said]) { b.dataset.state = 'done'; b.innerHTML = `<span>${ASK_DONE[said]}</span>${TICK}`; }
      if (act === 'copy' && said === 'copied') { b.dataset.state = 'done'; const t = b.querySelector('b'); if (t) t.textContent = 'Copied'; else b.innerHTML = `<span>Copied</span>${TICK}`; }
      if (said === 'nocopy') { const p = el.querySelector('.ps-pr'), r = document.createRange(); r.selectNodeContents(p); const s = getSelection(); s.removeAllRanges(); s.addRange(r); }
      const cell = line.closest('.ps-msg');
      if (window.gsap && !matchMedia('(prefers-reduced-motion: reduce)').matches) window.gsap.fromTo(cell, { backgroundColor: 'color-mix(in srgb, var(--pk) 14%, var(--sheet))' }, { backgroundColor: 'var(--sheet)', duration: 0.9, ease: 'power2.out', clearProps: 'backgroundColor' });
    }));
  }

  // ---- Make it yours ----
  // The first report asks four things once, on a card of its own, after a welcome that names them:
  // where the update is posted, who reads it, the voice, and which projects are personal. "Not now"
  // goes straight to the report. Later the key beside the save key opens it again (no welcome),
  // with what Standup has learned from corrections and a key to forget each line.
  const SLIDERS_ICON = `<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 4.5h4M9.5 4.5h4M2.5 11.5h7M12.5 11.5h1"/><circle cx="8" cy="4.5" r="1.5"/><circle cx="11" cy="11.5" r="1.5"/></svg>`;
  const SETUP_SAMPLE = { plain: 'went public', pirate: 'hoisted the colours, she sails public now', genz: 'went public and she is not taking questions',
    corporate: 'pleased to report a successful public listing', oneliner: 'went public. A tool that tells you what you did, built by someone who needed it',
    observational: 'went public. Now strangers can watch me forget my own day' };
  const AUDIENCE = [['team', 'My team', 'No token or cost numbers'], ['boss', 'My boss', 'No token or cost numbers'], ['me', 'Just me', 'Tokens and cost too']];
  const SETUP_Q = {
    welcome: ['Make Standup yours.', 'Four quick questions, so every update is worded and counted your way. Change any answer later.'],
    app: ['Where do you post it?', 'The copy key bolds the update the way this app reads it.'],
    audience: ['Who reads it?', 'Numbers stay out of anything a team or a boss reads.'],
    voice: ['Pick a voice.', 'Every voice keeps the facts. Change it any time on the update card.'],
    projects: ['Which are personal?', 'Tap a project to make it personal: it stays out of the work totals. Tap its name to rename it.'],
    learned: ['What it learned.', 'Your corrections, kept for every update. Forget a line and it stops.'],
  };
  const setupSteps = (sp) => [...(sp.mode === 'first' ? ['welcome'] : []), 'app', 'audience', 'voice', 'projects', ...(sp.mode === 'edit' && sp.learned.length ? ['learned'] : [])];
  const PENCIL = '<svg class="ps-pencil" viewBox="0 0 16 16" aria-hidden="true"><path d="M10.8 2.7a1.6 1.6 0 0 1 2.3 2.3L6 12.1l-3.1.8.8-3.1zM9.6 3.9l2.5 2.5"/></svg>';
  function newSetup(mode, rep, d, st) {
    const set = (rep.settings && rep.settings.setup) || {}, personal = set.personal || [];
    const repos = [...new Set([...d.projects.map((p) => p.repo), ...personal])].filter(Boolean).slice(0, 10);
    return { mode, step: 0, said: '', learned: ((rep.settings && rep.settings.learned) || []).map((l) => ({ line: l, gone: false })),
      a: { paste_app: set.paste_app || st.app || 'slack', audience: set.audience || null, voice: set.voice || null },
      repos, personal0: new Set(personal), personal: new Set(personal), names: {} };
  }
  // A voice's sample: the user's own first item when the update is written, else Standup's launch day.
  const firstOutcome = (text) => { const l = (text || '').split('\n').find((x) => /^\s*•/.test(x) && x.includes('→')); return l ? l.slice(l.indexOf('→') + 1).trim() : ''; };
  function setupHTML(sp, texts, o) {
    const steps = setupSteps(sp), kind = steps[sp.step], last = sp.step === steps.length - 1;
    const [q, line] = SETUP_Q[kind];
    // One answer per question: each option carries a radio mark that fills when it is the one.
    const opt = (k, on, inner, cls = '') => `<button type="button" class="ps-cell ps-opt ${cls}" data-pick="${esc(k)}" aria-pressed="${on}"><i class="ps-mark" aria-hidden="true"></i>${inner}</button>`;
    const asks = steps.filter((k) => k !== 'welcome'), n = asks.indexOf(kind) + 1;
    let opts = '';
    if (kind === 'welcome') opts = asks.slice(0, 4).map((k, i) => `<div class="ps-cell ps-intro"><span>0${i + 1}</span><b>${esc({ app: 'Where you post it', audience: 'Who reads it', voice: 'The voice', projects: 'Personal projects' }[k])}</b></div>`).join('');
    if (kind === 'app') opts = APPS.map(([k, name]) => opt(k, sp.a.paste_app === k, `<b>${name}</b>`)).join('');
    if (kind === 'audience') opts = AUDIENCE.map(([k, name, what]) => opt(k, sp.a.audience === k, `<b>${name}</b><span>${what}</span>`)).join('');
    if (kind === 'voice') opts = VOICES.map(([k, name]) => opt(k, (sp.a.voice || 'plain').replace(/[^a-z]/g, '') === k,
      `<svg class="voice-icon" viewBox="0 0 56 48" aria-hidden="true">${(window.SU_VOICES || {})[k] || ''}</svg><b>${name}</b><span>${esc(firstOutcome(texts[k]) || SETUP_SAMPLE[k])}</span>`, 'ps-voice')).join('');
    // Each project is a tile: tapping it flips it between work and personal (personal is inked, like
    // a chosen answer), and its name, at the foot, is the field it is renamed in.
    if (kind === 'projects') opts = sp.repos.length ? sp.repos.map((r) => { const on = sp.personal.has(r);
      return `<div class="ps-cell ps-tile${on ? ' is-on' : ''}">
        <button type="button" class="ps-flip" data-personal="${esc(r)}" aria-pressed="${on}" aria-label="${esc(r)} is personal"></button>
        <span class="ps-kind ps-roll" aria-hidden="true"><span>${on ? 'Personal' : 'Work'}</span></span><i class="ps-switch" aria-hidden="true"></i>
        <label class="ps-name">${PENCIL}<input type="text" value="${esc(sp.names[r] || r)}" data-name="${esc(r)}" aria-label="What the update calls ${esc(r)}" spellcheck="false"></label></div>`; }).join('')
      : '<div class="ps-cell ps-proj"><p>No projects in this report yet.</p></div>';
    if (kind === 'learned') opts = sp.learned.map((l, i) => `<div class="ps-cell ps-proj ps-learn${l.gone ? ' is-gone' : ''}"><p>${esc(l.line.replace(/^\d{4}-\d{2}-\d{2}:\s*/, ''))}</p><button type="button" class="ps-tog" data-forget="${i}"${l.gone ? ' disabled' : ''}>${l.gone ? 'Forgotten' : 'Forget'}</button></div>`).join('');
    const back = kind === 'welcome' ? ['Not now', 'Show my report'] : sp.step ? ['Back', SETUP_Q[steps[sp.step - 1]][0]] : ['Close', 'Back to the report'];
    const go = kind === 'welcome' ? 'Start' : last ? 'Save' : 'Next';
    // The head counts the questions with a rail of ticks: the ones answered are full, this one fills.
    const rail = n ? `<span class="ps-steps" role="img" aria-label="Question ${n} of ${asks.length}">${asks.map((_, i) => `<i${i < n - 1 ? ' class="is-done"' : i === n - 1 ? ' class="is-now"' : ''}></i>`).join('')}</span>` : '';
    return `<header class="slip-head ps-head">${LOCK}<span class="ps-where">${n ? 'Make it yours' : `${asks.length} questions · about a minute`}${rail}</span></header>
      <div class="ps ps-setup ps-su-${kind}">
        <div class="ps-cell ps-msg" style="grid-area:msg"><p class="ps-title"><span class="ps-rise">${esc(sp.said ? 'Saved.' : q)}</span></p><p class="ps-line" aria-live="polite">${esc(sp.said || line)}</p></div>
        <button type="button" class="ps-cell ps-alt" data-su="back" style="grid-area:back"><span>${back[0]}</span><b>${esc(back[1])}</b></button>
        <div class="ps-opts" style="grid-area:opts">${opts}</div>
        <button type="button" class="ps-cell ps-go" data-su="next" style="grid-area:go"><span class="ps-roll"><span>${go}</span></span>${last ? TICK : CHEVRON(1)}</button>
      </div>`;
  }
  // What the answers change, for the server; and the same in words, for a prompt to the agent.
  function setupAnswers(sp) {
    const out = {}, words = [];
    const appName = APP_NAME[sp.a.paste_app];
    if (sp.a.paste_app) { out.paste_app = sp.a.paste_app; words.push(sp.a.paste_app === 'plain' ? 'I paste it as plain text' : `I post it to ${appName}`); }
    if (sp.a.audience) { out.audience = sp.a.audience; words.push({ team: 'my team reads it', boss: 'my boss reads it', me: 'it is just for me' }[sp.a.audience]); }
    if (sp.a.voice) { out.voice = sp.a.voice === 'oneliner' ? 'one-liner' : sp.a.voice; words.push(`${VOICES.find(([k]) => k === sp.a.voice)[1]} voice`); }
    const add = [...sp.personal].filter((r) => !sp.personal0.has(r)), drop = [...sp.personal0].filter((r) => !sp.personal.has(r));
    if (add.length) { out.personal_add = add; words.push(`${add.join(', ')} ${add.length > 1 ? 'are' : 'is'} personal`); }
    if (drop.length) { out.personal_remove = drop; words.push(`${drop.join(', ')} ${drop.length > 1 ? 'are' : 'is'} work, not personal`); }
    const names = Object.fromEntries(Object.entries(sp.names).filter(([r, n]) => n.trim() && n.trim() !== r).map(([r, n]) => [r, n.trim()]));
    if (Object.keys(names).length) { out.names = names; words.push(...Object.entries(names).map(([r, n]) => `call ${r} “${n}”`)); }
    return { out, prompt: `Save my Standup setup: ${words.join(', ') || 'nothing to change'}.` };
  }
  // A label that changes rolls: the old words leave upward, the new come up from below.
  function roll(box, text, g, dir = 1) {
    const old = box.lastElementChild, nu = document.createElement('span');
    nu.textContent = text; box.append(nu);
    if (!g) return old && old.remove();
    g.killTweensOf(box.children);
    if (old) g.to(old, { yPercent: -110 * dir, duration: 0.28, ease: 'power2.in', onComplete: () => old.remove() });
    g.from(nu, { yPercent: 110 * dir, duration: 0.42, ease: 'power3.out', delay: old ? 0.1 : 0 });
  }
  // Ink spreads from where the cell was pressed: the new colour grows in a circle over the old.
  function ink(cell, e, on, g) {
    if (!g) return;
    const r = cell.getBoundingClientRect(), x = e && e.clientX ? e.clientX - r.left : r.width / 2, y = e && e.clientY ? e.clientY - r.top : r.height / 2;
    const reach = Math.hypot(Math.max(x, r.width - x), Math.max(y, r.height - y)) + 2;
    const i = document.createElement('i');
    i.className = 'ps-ink'; i.style.background = on ? 'var(--pk)' : 'var(--sheet)';
    cell.style.background = on ? 'var(--sheet)' : 'var(--pk)';
    cell.prepend(i);
    g.fromTo(i, { clipPath: `circle(0px at ${x}px ${y}px)` }, { clipPath: `circle(${reach}px at ${x}px ${y}px)`, duration: 0.5, ease: 'power3.out',
      onComplete: () => { i.remove(); cell.style.background = ''; } });
  }
  // The answers' grid stays ruled to its last cell: blank cells finish a short row.
  function fillRow(box) {
    box.querySelectorAll('.ps-pad').forEach((x) => x.remove());
    const cols = getComputedStyle(box).gridTemplateColumns.split(' ').length, n = box.children.length;
    for (let i = (cols - (n % cols)) % cols; i > 0; i--) box.insertAdjacentHTML('beforeend', '<div class="ps-cell ps-pad" aria-hidden="true"></div>');
  }
  // What moves when a question comes and goes: the words and marks in the cells. The cells and
  // their rules stay, so the sheet never shows its ink through a gap.
  const INSIDE = '.ps-opts > .ps-cell > :not(.ps-flip):not(.ps-ink)';
  // Their CSS has its own opacity, transitions and rotate/translate (hover, chosen): the tween ends
  // on plain values and then hands every property back to the stylesheet.
  const CLEAR = 'opacity,visibility,transform,translate,rotate,scale,transition';
  // A question arrives: its title rises out of its line, the tick on the rail fills, the answers
  // come in one after another in reading order. Going back runs it downward.
  function enterSetup(el, sp, g) {
    const ps = el.querySelector('.ps-setup'), opts = ps.querySelector('.ps-opts');
    fillRow(opts);
    if (window.ResizeObserver) { const ro = new ResizeObserver(() => fillRow(opts)); ro.observe(opts); el._bin.push(() => ro.disconnect()); }
    if (!g) return;
    const dir = sp.dir || 1, first = !sp.dir;
    const tl = g.timeline({ defaults: { ease: 'power3.out' } });
    if (first) tl.from(el.querySelector('.slip-blank'), { autoAlpha: 0, y: 18, scale: 0.985, duration: 0.6, ease: 'power4.out' });
    tl.from(ps.querySelector('.ps-rise'), { yPercent: 110 * dir, duration: 0.5, ease: 'power4.out' }, first ? 0.15 : 0)
      .from(ps.querySelector('.ps-line'), { autoAlpha: 0, y: 8 * dir, duration: 0.45, clearProps: CLEAR }, '<0.12')
      .fromTo(opts.querySelectorAll(INSIDE), { autoAlpha: 0, y: 14 * dir, transition: 'none' }, { autoAlpha: 1, y: 0, transition: 'none', duration: 0.45, stagger: 0.025, clearProps: CLEAR }, '<0.02')
      .from(ps.querySelector('.ps-alt b'), { autoAlpha: 0, x: -6 * dir, duration: 0.4, clearProps: CLEAR }, '<');
    const now = el.querySelector('.ps-steps .is-now');
    if (now) tl.fromTo(now, { '--f': 0 }, { '--f': 1, duration: 0.6, ease: 'power2.inOut' }, first ? 0.3 : 0.1);
    el._bin.push(() => tl.kill());
  }
  function wireSetup(el, st, opts, again) {
    const sp = st.setup, steps = setupSteps(sp), kind = steps[sp.step];
    const g = !window.gsap || matchMedia('(prefers-reduced-motion: reduce)').matches ? null : window.gsap;
    const ps = el.querySelector('.ps-setup');
    let leaving = false;
    // Leaving a question: its title sinks back into its line and the answers fall away, then the next is drawn.
    const leave = (dir, then) => {
      if (leaving) return; leaving = true;
      if (!g) return then();
      ps.style.pointerEvents = 'none';
      const tl = g.timeline({ onComplete: then, defaults: { ease: 'power2.in' } });
      tl.to(ps.querySelector('.ps-rise'), { yPercent: -110 * dir, duration: 0.26 })
        .to(ps.querySelector('.ps-line'), { autoAlpha: 0, y: -6 * dir, duration: 0.22 }, 0)
        .to(ps.querySelectorAll(INSIDE), { autoAlpha: 0, y: -10 * dir, duration: 0.2, stagger: 0.01 }, 0.02)
        .to(ps.querySelector('.ps-alt b'), { autoAlpha: 0, duration: 0.18 }, 0);
      // A chosen cell washes back to paper, so the next question starts on a clean sheet.
      ps.querySelectorAll('.ps-opt[aria-pressed="true"], .ps-tile.is-on').forEach((c) => {
        tl.set(c, { transition: 'none' }, 0).to(c, { backgroundColor: getComputedStyle(c).color, duration: 0.22, ease: 'power1.inOut' }, 0.06);
      });
      el._bin.push(() => tl.kill());
    };
    const go = (n) => leave(n > sp.step ? 1 : -1, () => { sp.dir = n > sp.step ? 1 : -1; sp.step = n; sp.said = ''; again(); });
    // Out of the questions: the card lifts away and the report's controls come back.
    const done = () => {
      const out = () => { st.setup = null; st.setupSeen = true; st.navIn = true; again(); };
      if (!g || leaving) return out();
      leaving = true;
      const tl = g.timeline({ onComplete: out });
      tl.to(el.querySelector('.slip-blank'), { autoAlpha: 0, y: -14, scale: 0.985, duration: 0.38, ease: 'power2.in' });
      el._bin.push(() => tl.kill());
    };
    ps.querySelector('[data-su="back"]').addEventListener('click', () => (sp.step ? go(sp.step - 1) : done()));
    // Only the card's answers: the nav's calendar key carries data-pick too.
    ps.querySelectorAll('.ps-opt[data-pick]').forEach((b) => b.addEventListener('click', (e) => {
      if (leaving) return;
      const k = b.dataset.pick;
      if (kind === 'app') sp.a.paste_app = k; else if (kind === 'audience') sp.a.audience = k; else if (kind === 'voice') sp.a.voice = k;
      ps.querySelectorAll('.ps-opt[data-pick]').forEach((x) => x.setAttribute('aria-pressed', x === b));
      ink(b, e, true, g);
      if (g) g.fromTo(b.querySelector('.ps-mark'), { scale: 0.3 }, { scale: 1, duration: 0.45, ease: 'back.out(3)' });
      // A choice is the answer: the card moves on, after a beat to see it taken.
      const t = setTimeout(() => el.contains(b) && go(sp.step + 1), g ? 320 : 0);
      el._bin.push(() => clearTimeout(t));
    }));
    ps.querySelectorAll('[data-personal]').forEach((b) => b.addEventListener('click', (e) => {
      const r = b.dataset.personal, on = !sp.personal.has(r), tile = b.closest('.ps-tile');
      if (on) sp.personal.add(r); else sp.personal.delete(r);
      b.setAttribute('aria-pressed', on); tile.classList.toggle('is-on', on);
      ink(tile, e, on, g);
      roll(tile.querySelector('.ps-kind'), on ? 'Personal' : 'Work', g, on ? 1 : -1);
    }));
    ps.querySelectorAll('[data-name]').forEach((i) => i.addEventListener('input', () => { sp.names[i.dataset.name] = i.value; }));
    ps.querySelectorAll('[data-forget]').forEach((b) => b.addEventListener('click', async () => {
      const l = sp.learned[+b.dataset.forget];
      b.disabled = true; b.textContent = 'Forgetting…';
      const r = await opts.onForget(l.line);
      if (r === 'forgotten') { l.gone = true; b.closest('.ps-learn').classList.add('is-gone'); b.textContent = 'Forgotten'; }
      else if (r !== 'asked') { b.disabled = false; b.textContent = 'Forget'; el.querySelector('.ps-setup .ps-line').textContent = 'The app didn’t change it. Try again.'; }
    }));
    const next = ps.querySelector('[data-su="next"]'), say = next.querySelector('.ps-roll');
    // Save: the key says what it is doing as it does it, a bar runs along its foot while the app
    // saves, the tick draws itself when it has, and the title says so before the card goes.
    next.addEventListener('click', async () => {
      if (leaving) return;
      if (sp.step < steps.length - 1) return go(sp.step + 1);
      if (next.dataset.state) return;
      next.dataset.state = 'busy';
      roll(say, 'Saving', g);
      const { out, prompt } = setupAnswers(sp);
      st.setupSeen = true;
      const r = await opts.onSetup(out, prompt);
      if (!el.contains(next)) return;
      delete next.dataset.state;
      if (r === 'asked') { st.setup = null; return; }
      if (r !== 'saved') {
        roll(say, 'Save', g, -1);
        ps.querySelector('.ps-line').textContent = 'The app didn’t save it. Try again.';
        if (g) g.fromTo(next, { x: -6 }, { x: 0, duration: 0.5, ease: 'elastic.out(1, 0.3)' });
        return;
      }
      if (out.paste_app) { st.app = out.paste_app; keepApp(out.paste_app); }
      if (out.voice) st.voice = out.voice.replace(/[^a-z]/g, '');
      sp.said = 'Every update from now on: ' + prompt.replace(/^Save my Standup setup: /, '').replace(/\.$/, '') + '.';
      next.dataset.state = 'done';
      roll(say, 'Saved', g);
      roll(ps.querySelector('.ps-title'), 'Saved.', g);
      ps.querySelector('.ps-line').textContent = sp.said;
      if (g) {
        const tick = next.querySelector('path'), len = tick.getTotalLength();
        g.fromTo(tick, { strokeDasharray: len, strokeDashoffset: len }, { strokeDashoffset: 0, duration: 0.5, ease: 'power2.out', delay: 0.15 });
        g.fromTo(next.querySelector('svg'), { scale: 0.6 }, { scale: 1, duration: 0.6, ease: 'back.out(2.5)', delay: 0.1 });
      }
      const t = setTimeout(() => el.contains(next) && done(), g ? 1500 : 600);
      el._bin.push(() => clearTimeout(t));
    });
    enterSetup(el, sp, g);
  }

  function blankHTML(d, o, scope, a) {
    const r = range(scope, a, o), live = r.end >= o.today, name = periodName(scope, a, o);
    const lower = name.charAt(0).toLowerCase() + name.slice(1);
    const where = scope === 'day' ? (live ? 'today' : `on ${dayName(a, o.today)}`) : live ? lower : scope === 'week' ? `in the week of ${dayName(r.start, o.today)}` : `in ${name}`;
    const target = (k) => (scope === 'day' ? (k === addDays(o.today, -1) ? 'yesterday' : dayName(k, o.today)) : scope === 'week' ? (k === addDays(monday(o.today), -7) ? 'last week' : `the week of ${dayName(k, o.today)}`) : k === addMonths(o.today, -1) ? 'last month' : monthName(k));
    let title, line, act, label, alt = '';
    if (o.error) { title = 'Couldn’t read this one.'; line = o.error; act = 'retry'; label = 'Try again'; }
    else if (!o.dayKeys || !o.dayKeys.length) { title = 'No work found yet.'; line = 'Standup reads the git commits and agent sessions on this computer. The check shows which folders it can see.'; act = 'check'; label = 'Run the check'; }
    else {
      const prev = nearest(scope, a, o, -1), next = nearest(scope, a, o, 1);
      title = live ? `Nothing yet ${lower === 'today' ? 'today' : lower}.` : `Nothing ${where}.`;
      line = live ? 'No commits and no agent sessions so far. It fills in as you work.' : 'No commits and no agent sessions.';
      if (prev) { act = `go:${prev}`; label = `See ${target(prev)}`; }
      if (next && !live) alt = `<button type="button" class="ps-cell ps-alt" data-act="go:${next}" style="grid-area:alt"><span>Next with work</span><b>${esc(target(next))}</b></button>`;
    }
    const x = (area) => `<div class="ps-cell ps-x" style="grid-area:${area}" aria-hidden="true"></div>`;
    return `<div class="ps ps-blank${alt ? '' : ' no-alt'}">
      <div class="ps-cell ps-msg" style="grid-area:msg"><p class="ps-title">${esc(title)}</p><p class="ps-line">${esc(line)}</p></div>
      ${x('x1')}${x('x2')}
      ${act ? `<button type="button" class="ps-cell ps-go" data-act="${act}" style="grid-area:go"><span>${esc(label)}</span>${CHEVRON(1)}</button>` : x('go')}
      ${alt || x('alt')}
    </div>`;
  }

  // A card never breaks its grid. Text that runs past its cell's foot loses whole lines from its end,
  // which ends in an ellipsis, the last text in the cell first. While the card or a cell still
  // overflows, the longest text on the card gives a line, handing its row's room to the rest; then
  // the lines that turn out to fit come back. A big number shrinks to its cell's width; a headline
  // that shares its cell with words gives some size before the words do, and any other number
  // shrinks to its cell's height only when the text has nothing left to give.
  const SHRINK = '.ps-stat b, .al-s b, .wk-num .su-num, .al-what b', HEAD = '.wk-num .su-num, .al-what b';
  const CLAMP = '.ps-what > span, .ps-hook p, .wk-num > span, .wk-hook p, .ps-stat > span, .al-s > span, .al-what > span, .al-strip > span, .ps-ask .ps-title, .ps-blank .ps-title, .ps-msg .ps-line';
  function fit(root) {
    const over = (x) => x.scrollHeight > x.clientHeight + 1;
    // A cell spills when what is in it passes its padding at the foot.
    const spill = (cell) => {
      const cs = getComputedStyle(cell), foot = cell.getBoundingClientRect().bottom - parseFloat(cs.paddingBottom) - parseFloat(cs.borderBottomWidth) + 0.5;
      return [...cell.children].some((c) => c.getBoundingClientRect().bottom > foot);
    };
    const lineH = (t) => { const cs = getComputedStyle(t); return parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2; };
    const lines = (t) => Math.round(t.getBoundingClientRect().height / lineH(t));
    // Rigid down its cell, so what doesn't fit shows as a spill instead of being sliced by a squeeze.
    const rigid = (x) => { x.style.flexShrink = getComputedStyle(x.parentElement).flexDirection.startsWith('column') ? '0' : ''; };
    const clamp = (t, n) => Object.assign(t.style, n
      ? { display: '-webkit-box', webkitBoxOrient: 'vertical', overflow: 'hidden', webkitLineClamp: String(n) }
      : { display: '', webkitBoxOrient: '', overflow: '', webkitLineClamp: '' });
    const shrink = (b, until, floor) => {
      let size = parseFloat(getComputedStyle(b).fontSize);
      const min = parseFloat(b.dataset.size) * floor;
      while (until() && size > min) { size *= 0.92; b.style.fontSize = `${size.toFixed(1)}px`; }
    };
    root.classList.add('is-fitting');
    root.querySelectorAll('.ps').forEach((ps) => {
      const texts = [...ps.querySelectorAll(CLAMP)], nums = [...ps.querySelectorAll(SHRINK)];
      // The big letters and numbers are drawn to their cell's size, so they never spill.
      const cells = [...ps.querySelectorAll('.ps-cell:not(.ps-big, .al-l, .al-d)')];
      const bad = () => over(ps) || cells.some(spill);
      texts.forEach((t) => { clamp(t, 0); rigid(t); });
      nums.forEach((b) => {
        b.style.fontSize = ''; rigid(b);
        b.dataset.size = parseFloat(getComputedStyle(b).fontSize);
        shrink(b, () => b.scrollWidth > b.clientWidth + 1, 0.45);
      });
      ps.querySelectorAll(HEAD).forEach((b) => { const cell = b.closest('.ps-cell'); shrink(b, () => spill(cell), 0.6); });
      const cut = new Map(), give = (t) => { const n = lines(t); if (n < 2) return false; if (!cut.has(t)) cut.set(t, n); clamp(t, n - 1); return true; };
      cells.forEach((cell) => texts.filter((t) => cell.contains(t)).reverse().forEach((t) => { while (spill(cell) && give(t)); }));
      for (let i = 0; i < 60 && bad(); i++) {
        const t = texts.filter((x) => lines(x) > 1).sort((x, y) => lines(y) - lines(x))[0];
        if (!t || !give(t)) break;
      }
      for (let back = true, i = 0; back && i < 60; i++) {
        back = false;
        [...cut].reverse().forEach(([t, full]) => {
          const n = +t.style.webkitLineClamp, whole = n + 1 >= full;
          clamp(t, whole ? 0 : n + 1);
          if (bad()) clamp(t, n);
          else if (whole) cut.delete(t);
          else back = true;
        });
      }
      nums.forEach((b) => { const cell = b.closest('.ps-cell'); shrink(b, () => spill(cell), 0.45); });
    });
    root.classList.remove('is-fitting');
  }

  // Every render starts clean: what the last one left running (observers, tweens, listeners on the
  // page) stops first, and the control that had the focus has it again after.
  function render(el, rep, opts) {
    const a = document.activeElement, key = a && a !== el && el.contains(a) ? focusKey(a) : null;
    (el._bin || []).splice(0).forEach((f) => f());
    el._bin = [];
    build(el, rep, opts);
    const back = key && el.querySelector(key);
    if (back) back.focus({ preventScroll: true });
  }
  const focusKey = (a) => {
    const at = [...a.attributes].filter((x) => x.name.startsWith('data-') && !/^data-(tip|state|used)$/.test(x.name));
    return at.length ? a.tagName.toLowerCase() + at.map((x) => `[${x.name}="${CSS.escape(x.value)}"]`).join('') : null;
  };

  function build(el, rep, opts) {
    const st = (el._state = el._state || { voice: opts.voice || 'plain', app: savedApp() || 'slack', slide: opts.slide || 0, minute: opts.minute, real: opts.minute });
    if (opts.slide != null && !el._rendered) st.slide = opts.slide;
    if (opts.minute !== st.real) st.real = st.minute = opts.minute;
    const d = read(rep), v = verdict(d);
    el.classList.add('su');
    const id = `su${++uid}`;
    const s = date(d.w.start), e = date(d.w.end);
    // Where the nav stands: the scope and the date it is anchored on. The day index (date → how much
    // work) feeds the calendar's dots and the blank state's way out.
    const ask = opts.ask, scope = ask && ask.scope ? ask.scope : opts.scope || d.kind, anchor = ask && ask.anchor ? ask.anchor : opts.anchor || d.w.start;
    const dayKeys = opts.days ? Object.keys(opts.days).filter((k) => opts.days[k] > 0).sort() : null;
    const o = { today: opts.today || d.w.end, first: opts.first || (dayKeys && dayKeys[0]), days: opts.days, dayKeys,
      daysTop: opts.days ? Math.max(1, ...Object.values(opts.days)) : 1, onPick: opts.onPick, onRetry: opts.onRetry, error: opts.error, nowMin: opts.nowMin ?? st.real, local: !!opts.local };
    const empty = !d.commits.length && !d.cells.length && !d.totalTurns && !(d.cost > 0);
    // The first report with any work asks the setup questions, once; the key in the bar asks them again.
    if (!st.app0) { st.app0 = true; if (!savedApp() && rep.settings?.setup?.paste_app) st.app = rep.settings.setup.paste_app; }
    if (!st.setup && !st.setupSeen && opts.onSetup && rep.settings?.setup?.done === false && !ask && !opts.error && !empty) st.setup = newSetup('first', rep, d, st);
    const setup = !ask && !opts.error ? st.setup : null;
    const blank = ask || opts.error || setup || empty;
    const f0 = date(o.first || d.w.start);
    const when = d.kind === 'day' ? `${DOW[s.getDay()].slice(0, 3)} ${s.getDate()} ${MON[s.getMonth()]}`
      : d.kind === 'month' ? (d.w.label || `${FULLMON[s.getMonth()]} ${s.getFullYear()}`)
      : d.kind === 'all' ? `since ${f0.getDate()} ${MON[f0.getMonth()]} ${f0.getFullYear()}` : `${s.getDate()} ${MON[s.getMonth()]} – ${e.getDate()} ${MON[e.getMonth()]}`;
    const tag = { day: 'EOD', week: 'EOW', month: 'EOM', all: 'All of it' }[d.kind];
    const texts = rep.updates || {};
    const lockup = `<header class="slip-head ps-head">${LOCK}<span>${esc(when)}</span></header>`;
    const head = (i, title, extra) => `<header class="slip-head"><span>Standup ${tag} · ${esc(when)}</span></header><h3 class="slip-title">${title}${extra ? ` <span class="su-muted">${extra}</span>` : ''}</h3>`;
    // The voice only changes the update, so the six voices live in the update's own header.
    // The six voices sit in the update's header line: small characters, the chosen one's name beside them.
    const voicesHTML = `<div class="su-voices" role="group" aria-label="Voice"><span class="voice-now" aria-hidden="true">${VOICES.find(([x]) => x === st.voice)[1]}</span>${VOICES.map(([k, name]) => `<button type="button" data-voice="${k}" aria-pressed="${k === st.voice}" aria-label="${name}" title="${name}"><svg class="voice-icon" viewBox="0 0 56 48" aria-hidden="true">${(window.SU_VOICES || {})[k] || ''}</svg></button>`).join('')}</div>`;
    const updateBody = () => texts[st.voice]
      ? `<div class="slip-body u-text">${updateHTML(texts[st.voice])}</div><div class="slip-foot"><span class="cp-say" aria-live="polite"></span><div class="su-cp"><button class="su-key" data-act="copy" type="button">${COPY_ICON}<span>Copy for ${APP_NAME[st.app]}</span></button><button class="su-key su-apps" data-act="apps" type="button" aria-haspopup="menu" aria-expanded="false" aria-label="Copy for another app" title="Copy for another app">${CHEVRON_DOWN}</button></div></div>`
      : `<div class="slip-body slip-empty"><p>Not written yet.</p><p class="su-muted">Your agent writes all six voices at once.</p><button class="su-key" data-act="write" type="button">${PEN_ICON}<span>Write the update</span></button></div>`;
    el.innerHTML = `<div class="su-sky" aria-hidden="true"><div class="su-glow"></div><div class="su-rays"></div><div class="su-stars">${STARS}</div></div>${DEFS_SKY}<div class="su-in">
      <div class="su-bar${setup ? ' is-setup' : ''}">
        <span class="su-name">${LOGO}<bdi>standup</bdi></span>
        ${whenHTML(scope, anchor, o)}
      </div>
      ${blank ? `<div class="su-stage"><div class="su-pile is-blank"><article class="slip slip-poster slip-blank" style="--sheet:${sheet(d, st.minute)[0]};--pk:${sheet(d, st.minute)[1]}" aria-label="${esc(ask ? 'Ask your agent' : setup ? 'Make it yours' : periodName(scope, anchor, o))}">${ask ? askHTML(ask, o) : setup ? setupHTML(setup, texts, o) : `${lockup}${blankHTML(d, o, scope, anchor)}`}</article></div></div><div class="su-foot${setup ? ' is-setup' : ''}"><div class="su-skyk"><button class="su-skybtn su-sun" type="button" aria-haspopup="dialog" aria-expanded="false" aria-label="Time of day, for the colours"><svg viewBox="0 0 48 48" aria-hidden="true">${SUN}${MOON}</svg><span class="sk-time"></span></button><div class="su-pop su-skypop" role="dialog" aria-label="Time of day" hidden>${dialHTML(id)}</div></div></div>` : `<div class="su-stage">
      <button class="su-key su-arrow" data-dir="-1" type="button" aria-label="Previous card">${CHEVRON(-1)}</button>
      <button class="su-key su-arrow" data-dir="1" type="button" aria-label="Next card">${CHEVRON(1)}</button>
      <div class="su-pile" tabindex="0" role="region" aria-roledescription="carousel" aria-label="Report cards. Swipe, or use the arrow keys.">
        <article class="slip slip-poster" style="--sheet:${sheet(d, st.minute)[0]};--pk:${sheet(d, st.minute)[1]}" aria-roledescription="slide" aria-label="Summary">${lockup}${poster(d, v, o)}</article>
        <article class="slip" aria-roledescription="slide" aria-label="Update"><header class="slip-head u-head">${LOCK}<span class="u-tail"><span>${tag} · ${esc(when)}</span>${voicesHTML}</span></header>${updateBody()}</article>
        <article class="slip slip-poster slip-map" style="--sheet:${sheet(d, st.minute)[0]};--pk:${sheet(d, st.minute)[1]}" aria-roledescription="slide" aria-label="Map"><header class="slip-head ps-head">${LOCK}<span>${tag} · ${esc(when)}</span></header>
          <div class="ps ps-map${d.cells.length ? '' : ' no-legend'}"><div class="ps-cell ps-mt" style="grid-area:title"><h3>${d.cells.length ? (d.kind === 'all' ? 'Every day' : d.kind === 'month' ? 'Every day, hour by hour' : 'Hour by hour') : isLong(d) ? 'Commits by day' : 'Every commit'}</h3></div>${d.cells.length ? `<div class="ps-cell ps-lg" style="grid-area:legend">${LEGEND(d.kind)}</div>` : ''}<div class="ps-cell ps-mapcell" style="grid-area:map"><div class="su-mapbox"></div></div></div>
        </article>
        <article class="slip slip-receipt" aria-roledescription="slide" aria-label="Receipt"><div class="rc">${receipt(d, rep, opts.unitName)}</div><p class="rc-more" aria-hidden="true">${PULL_ICON}<span></span></p></article>
      </div>
      </div>
      <div class="su-foot"><div class="su-skyk"><button class="su-skybtn su-sun" type="button" aria-haspopup="dialog" aria-expanded="false" aria-label="Time of day, for the colours"><svg viewBox="0 0 48 48" aria-hidden="true">${SUN}${MOON}</svg><span class="sk-time"></span></button><div class="su-pop su-skypop" role="dialog" aria-label="Time of day" hidden>${dialHTML(id)}</div></div><nav class="su-mini" aria-label="Cards">${minis(d, v, sheet(d, st.minute))}</nav>${opts.onSetup || opts.onSave ? `<div class="su-acts">${opts.onSetup ? `<button class="su-skybtn su-mine" type="button" data-act="mine" aria-label="Make it yours">${SLIDERS_ICON}<span class="dk-tip">Make it yours</span></button>` : ''}${opts.onSave ? `<button class="su-skybtn su-save" type="button" data-act="save" aria-label="Save this card as a picture">${SAVE_ICON}<span class="sv-name">Export</span><span class="sv-say" aria-live="polite"></span></button>` : ''}</div>` : ''}</div>`}
    </div>
    <div class="su-tip" role="tooltip"></div>`;

    const pile = el.querySelector('.su-pile'), slips = [...pile.children], n = slips.length;
    // Save: the top card as a PNG, handed to the host to keep.
    const sv = el.querySelector('[data-act="save"]');
    if (sv) sv.addEventListener('click', async () => {
      if (sv.dataset.state === 'busy') return;
      sv.dataset.state = 'busy';
      let done;
      try { done = await opts.onSave(await picture(el, slips[st.slide]), `standup-${SLIPS[st.slide].toLowerCase()}-${d.w.start || opts.today}.png`); } catch (e) { done = 'failed'; }
      sv.dataset.state = done;
      sv.lastChild.textContent = { saved: 'Saved', copied: 'Copied', failed: 'Couldn’t save here' }[done] || '';
      clearTimeout(sv._t); sv._t = setTimeout(() => { delete sv.dataset.state; sv.lastChild.textContent = ''; }, 2200);
    });
    const mine = el.querySelector('[data-act="mine"]');
    if (mine) mine.addEventListener('click', () => { st.setup = newSetup('edit', rep, d, st); render(el, rep, opts); });
    const still = opts.still || !window.gsap || matchMedia('(prefers-reduced-motion: reduce)').matches;
    // The nav: a scope keeps the date; a quick key or the calendar moves it.
    // While another period loads, the one on show can be picked again to go back to it.
    el.querySelectorAll('.su-seg [data-a]').forEach((b) => b.addEventListener('click', () => {
      if (b.getAttribute('aria-pressed') === 'true' && !el.classList.contains('is-busy')) return;
      el._segTo && el._segTo(b);
      opts.onPick && opts.onPick('day', b.dataset.a);
    }));
    seg(el, still);
    picker(el, scope, anchor, o, still);
    const recolour = (m) => {
      const [a, b] = sheet(d, m);
      el.querySelectorAll('.slip-poster, .mm-poster').forEach((x) => { x.style.setProperty('--sheet', a); x.style.setProperty('--pk', b); });
    };
    // Fitted now and again when the cards change width.
    fit(el);
    if (document.fonts) document.fonts.ready.then(() => fit(el));
    let fitW = pile.clientWidth;
    const refit = new ResizeObserver(() => { if (pile.clientWidth !== fitW) { fitW = pile.clientWidth; fit(el); } });
    refit.observe(pile);
    el._bin.push(() => refit.disconnect());
    // Back from the questions: the controls they hid come in.
    if (st.navIn && !setup) {
      st.navIn = false;
      if (!still) window.gsap.from(el.querySelectorAll('.su-bar > :not(.su-name), .su-foot > *'), { autoAlpha: 0, y: -8, duration: 0.5, ease: 'power3.out', stagger: 0.06, delay: 0.1 });
    }
    if (blank) {
      el.querySelectorAll('.ps-blank [data-act]').forEach((b) => b.addEventListener('click', () => {
        const act = b.dataset.act;
        if (act.startsWith('go:')) opts.onPick && opts.onPick(scope, act.slice(3));
        else if (act === 'check') opts.onCheck && opts.onCheck();
        else if (act === 'retry') opts.onRetry && opts.onRetry();
      }));
      if (ask) wireAsk(el, opts);
      if (setup) wireSetup(el, st, opts, () => render(el, rep, opts));
      horizon(el, st, recolour);
      if (!still && !setup) window.gsap.from(el.querySelectorAll('.ps-blank > *, .ps-ask > *'), { autoAlpha: 0, y: 8, duration: 0.45, ease: 'power3.out', stagger: 0.05 });
      el._rendered = true;
      return;
    }
    // The map is drawn to the size of its card (every card is the same size).
    const box = el.querySelector('.su-mapbox');
    const W = Math.max(240, box.clientWidth || 560), Hb = Math.max(200, box.clientHeight || 320);
    box.innerHTML = d.cells.length && d.kind === 'all' ? allMap(d, W, Hb, opts) : d.cells.length ? punchcard(d, W, Hb, { ...opts, nowMin: opts.isToday || d.kind !== 'day' ? opts.nowMin ?? st.real : null }, v)
      : d.kind === 'month' ? monthCal(d, opts.today) : barcode(d, W, { ...opts, chart: 'ink', nowMin: opts.nowMin ?? st.real });
    // Years that don't fit a row per weekday are drawn a week to a square; the legend says so.
    if (box.querySelector('[data-weekly]')) {
      const lg = el.querySelector('.ps-lg .su-legend span'), title = el.querySelector('.slip-map .ps-mt h3');
      if (lg) lg.lastChild.textContent = 'Agent time, a week';
      if (title) title.textContent = 'Every week';
    }

    const motion = deck(el, pile, slips, st, opts);
    // Moving the hour repaints the poster too: its colours are the time of day's.
    horizon(el, st, recolour);
    const wire = () => {
      const c = el.querySelector('[data-act="copy"]');
      if (c) wireCopy(el, c, st, () => texts[st.voice]);
      const w = el.querySelector('[data-act="write"]');
      if (w) w.addEventListener('click', () => opts.onWrite && opts.onWrite());
    };
    wire();
    // A voice swaps the text in place.
    el.querySelectorAll('.su-voices button').forEach((b) => b.addEventListener('click', () => {
      st.voice = b.dataset.voice;
      el.querySelectorAll('.su-voices button').forEach((x) => x.setAttribute('aria-pressed', x === b));
      el.querySelector('.voice-now').textContent = b.getAttribute('aria-label');
      const slip = slips[1];
      slip.querySelectorAll('.slip-body, .slip-foot').forEach((x) => x.remove());
      slip.insertAdjacentHTML('beforeend', updateBody());
      wire();
      motion.arrive(1);
    }));
    tips(el);
    el._rendered = true;
  }

  // The copy key copies for the app last chosen; the key beside it opens the list of apps, and
  // choosing one copies for it straight away. The line beside them says what happened and what
  // to do next, and where nothing could be copied it selects the text for the keyboard.
  function wireCopy(el, key, st, text) {
    const foot = key.closest('.slip-foot'), say = foot.querySelector('.cp-say'), more = foot.querySelector('[data-act="apps"]');
    const tell = (msg, state) => {
      say.textContent = msg; key.dataset.state = state;
      clearTimeout(key._t); key._t = setTimeout(() => { delete key.dataset.state; say.textContent = ''; }, state === 'copied' ? 2600 : 6000);
    };
    const copy = async () => {
      const app = st.app;
      if (await copyFor(text(), app)) return tell(app === 'plain' ? 'Copied. Paste it anywhere.' : app === 'email' ? 'Copied. Paste it into your email.' : `Copied. Paste it into ${APP_NAME[app]}.`, 'copied');
      const body = foot.parentNode.querySelector('.u-text'), sel = getSelection();
      if (body && sel) { body.classList.add('is-sel'); const r = document.createRange(); r.selectNodeContents(body); sel.removeAllRanges(); sel.addRange(r); }
      tell(`This app won’t let the card copy. The text is selected: press ${/Mac|iP/.test(navigator.platform) ? '⌘C' : 'Ctrl+C'}.`, 'nocopy');
    };
    key.addEventListener('click', copy);
    let menu = null;
    el._bin.push(() => close(false));
    const close = (back) => {
      if (!menu) return;
      menu.remove(); menu = null; more.setAttribute('aria-expanded', 'false');
      document.removeEventListener('pointerdown', outside, true);
      if (back) more.focus();
    };
    const outside = (e) => { if (menu && !menu.contains(e.target) && !more.contains(e.target)) close(false); };
    more.addEventListener('click', () => {
      if (menu) return close(true);
      menu = document.createElement('div');
      menu.className = 'su-pop su-appmenu'; menu.setAttribute('role', 'menu'); menu.setAttribute('aria-label', 'Copy for');
      menu.innerHTML = APPS.map(([k, name]) => `<button type="button" role="menuitemradio" aria-checked="${k === st.app}" data-app="${k}"><span>${name}</span>${TICK}</button>`).join('');
      more.parentNode.appendChild(menu); more.setAttribute('aria-expanded', 'true');
      (menu.querySelector('[aria-checked="true"]') || menu.firstChild).focus();
      document.addEventListener('pointerdown', outside, true);
      menu.addEventListener('click', (e) => {
        const b = e.target.closest('[data-app]');
        if (!b) return;
        st.app = b.dataset.app; keepApp(st.app);
        key.lastChild.textContent = `Copy for ${APP_NAME[st.app]}`;
        close(false); key.focus(); copy();
      });
      menu.addEventListener('keydown', (e) => {
        const items = [...menu.children], i = items.indexOf(document.activeElement);
        if (e.key === 'Escape' || e.key === 'Tab') { e.preventDefault(); close(true); }
        else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length].focus(); }
        else if (e.key === 'Home' || e.key === 'End') { e.preventDefault(); items[e.key === 'Home' ? 0 : items.length - 1].focus(); }
      });
    });
  }

  // ---- The deck: a pile of cards. Throw the top one away and it slides back in underneath ----
  function deck(el, pile, slips, st, opts) {
    const g = window.gsap, n = slips.length, later = [];
    const still = opts.still || !g;
    const reduce = still || matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Where a card rests at each depth of the pile: lower, a touch smaller, turned a little.
    const TILT = [0, -2.2, 1.6, -1.1];
    const rest = (k) => ({ x: 0, y: k * 11, scale: 1 - k * 0.04, rotation: TILT[k] || 0, '--shade': k ? 0.04 + k * 0.035 : 0, zIndex: 10 - k });
    let dir = 1; // which way the pile is fanned: the next card under the top (1), or the previous (-1)
    const depth = (i, cur = st.slide, way = dir) => ((way > 0 ? i - cur : cur - i) + n * 4) % n;
    const steps = el.querySelectorAll('.su-mini button');
    const mark = (i, animate) => {
      steps.forEach((b, k) => b.setAttribute('aria-current', k === i ? 'true' : 'false'));
      slips.forEach((s, k) => { const top = k === i; s.inert = !top; s.setAttribute('aria-hidden', String(!top)); });
    };
    const layout = (way, dur) => slips.forEach((s, i) => {
      const r = rest(depth(i, st.slide, way));
      if (!g) { s.style.transform = `translateY(${r.y}px) scale(${r.scale}) rotate(${r.rotation}deg)`; s.style.zIndex = r.zIndex; s.style.setProperty('--shade', r['--shade']); return; }
      dur ? g.to(s, { ...r, duration: dur, ease: 'power2.out', overwrite: 'auto' }) : g.set(s, r);
    });
    if (g) g.set(slips, { transformOrigin: '50% 100%' });

    // The receipt is a strip of paper seen through a window the size of the pile; the window never
    // grows. A short receipt fits. A long one runs on past the bottom, and you pull it up: by hand,
    // with the wheel or with the arrow keys. It moves like paper: it follows the hand, carries on a
    // little when let go, and gives a little at either end.
    const rslip = el.querySelector('.slip-receipt'), rwin = rslip.querySelector('.rc'), rpaper = rslip.querySelector('.rc-paper');
    const more = rslip.querySelector('.rc-more');
    let py = 0, pmin = 0, ptw = null, tornAt = 0;
    const clampY = (y) => Math.max(pmin, Math.min(0, y));
    const band = (y) => (y > 0 ? y * 0.32 : y < pmin ? pmin + (y - pmin) * 0.32 : y);
    let rows = [];
    const left = (y = py) => {
      if (pmin >= 0) return;
      const edge = rwin.clientHeight - y - 36;
      const n = rows.filter((r) => r > edge).length;
      more.lastChild.textContent = n ? plural(n, 'more line') : '';
    };
    // The window fades the paper where more of it runs on past an edge, and the hint goes once you reach the end.
    const paint = (y) => {
      const a = Math.min(1, Math.max(0, -y / 40)), b = pmin < 0 ? Math.min(1, Math.max(0, (y - pmin) / 60)) : 0;
      rwin.style.setProperty('--fa', `${a * 30}px`);
      rwin.style.setProperty('--fb', `${b * 56}px`);
      more.style.opacity = b;
      left(y);
    };
    const place = (y) => { g ? g.set(rpaper, { y }) : (rpaper.style.transform = `translateY(${y}px)`); paint(y); };
    const glide = (y, dur, ease = 'power3.out') => {
      py = y; ptw && ptw.kill();
      if (!g || reduce) { place(y); return; }
      ptw = g.to(rpaper, { y, duration: dur, ease, onUpdate: () => paint(g.getProperty(rpaper, 'y')) });
    };
    // The window stops short of the pile's foot by the depth of the stack, so at the back of the
    // pile the strip stays hidden behind the cards in front of it.
    const fit = () => {
      const room = pile.clientHeight + 12 - 34, full = rpaper.offsetHeight, w = rpaper.clientWidth;
      rslip.style.height = `${Math.min(full, room)}px`;
      pmin = Math.min(0, room - full);
      rslip.classList.toggle('is-long', pmin < 0);
      if (w && w !== tornAt) { tornAt = w; rpaper.style.setProperty('--tear-top', tear(w, 3)); rpaper.style.setProperty('--tear-bot', tear(w, 11, true)); }
      rows = [...rpaper.querySelectorAll('.rc-row, .rc-total, .rc-code')].map((r) => r.offsetTop + r.offsetHeight);
      py = clampY(py); place(py);
    };
    fit();
    const ro = new ResizeObserver(() => fit());
    ro.observe(pile);
    layout(dir, 0);
    mark(st.slide);

    // What each card does as it lands on top: numbers count, the map fills in, the receipt prints.
    let landing;
    const arrive = (i) => {
      if (reduce) return;
      landing && landing.progress(1).kill();
      const s = slips[i], card = SLIPS[i], tl = (landing = g.timeline({ defaults: { ease: 'power3.out' } }));
      if (card === 'Update') tl.from(s.querySelectorAll('.u-title, .u-item, .u-sub, .slip-foot, .slip-empty > *'), { y: 10, autoAlpha: 0, duration: 0.5, stagger: 0.045 }, 0.05);
      if (card === 'Summary') {
        const num = s.querySelector('.su-num'), target = num ? +num.dataset.n : 0, c = { v: 0 };
        if (num) tl.to(c, { v: target, duration: 1.1, ease: 'expo.out', onUpdate: () => (num.textContent = Math.round(c.v).toLocaleString('en-US') + (num.dataset.suf || '')) }, 0.05)
        tl.from(s.querySelectorAll('.ps-what > *, .ps-hook > *, .ps-prog > *, .wb:not(.wb-axis) > *, .wk-num > *, .wk-hook, .mo-key > *, .al-l > *, .al-s > *, .al-d > *, .al-what > *, .ps-stat > *'), { y: 10, autoAlpha: 0, duration: 0.5, stagger: { amount: 0.5 } }, 0.1)
          .from(s.querySelectorAll('.pr-row i'), { scaleX: 0, transformOrigin: '0% 50%', duration: 0.5, stagger: { amount: 0.35 } }, 0.25)
          .from(s.querySelectorAll('.mc:not(.is-out)'), { autoAlpha: 0, scale: 0.6, duration: 0.45, ease: 'back.out(1.6)', stagger: { amount: 0.5, grid: 'auto', from: 'start' } }, 0.15)
          .from(s.querySelectorAll('.al-strip rect'), { scaleY: 0, transformOrigin: '50% 100%', duration: 0.5, stagger: { amount: 0.4 } }, 0.3);
        s.querySelectorAll('.al-strip rect').forEach((r) => (r.style.transformBox = 'fill-box'));
      }
      if (card === 'Map') {
        const tiles = s.querySelectorAll('.su-map rect.map-t1, .su-map rect.map-t2, .su-map rect.map-t3, .su-map rect.map-t4, .su-map .map-you');
        tl.from(s.querySelectorAll('.su-map .map-bar'), { scaleY: 0, transformOrigin: '50% 100%', duration: 0.6, stagger: { amount: 0.35 } }, 0.05)
          .from(tiles, { scale: 0.2, autoAlpha: 0, transformOrigin: '50% 50%', duration: 0.45, ease: 'back.out(2)', stagger: { amount: 0.5, from: 'start' } }, 0.1)
          .from(s.querySelectorAll('.su-map .map-call, .su-map .map-pin, .su-map .map-peak'), { autoAlpha: 0, y: -6, duration: 0.4 }, 0.55);
        s.querySelectorAll('.su-map rect').forEach((r) => (r.style.transformBox = 'fill-box'));
      }
      // The receipt prints: the paper feeds out top to bottom, then the lines come up in order.
      if (card === 'Receipt') {
        ptw && ptw.kill(); py = 0; place(0);
        tl.fromTo(rwin, { clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 -2% 0)', duration: 0.9, ease: 'power2.inOut' }, 0)
          .from(s.querySelectorAll('.rc-top > *, .rc-paper h4, .rc-row, .rc-total, .rc-note, .rc-code, .rc-bye'), { autoAlpha: 0, duration: 0.2, stagger: 0.02, ease: 'none' }, 0.1)
          .set(rwin, { clearProps: 'clipPath' });
        // A long one lifts a finger's width and settles back, so you know it moves.
        if (pmin < 0) tl.to(rpaper, { y: -34, duration: 0.45, ease: 'power2.out', onUpdate: () => paint(g.getProperty(rpaper, 'y')) }, 1.15)
          .to(rpaper, { y: 0, duration: 0.9, ease: 'elastic.out(1, 0.55)', onUpdate: () => paint(g.getProperty(rpaper, 'y')) });
      }
    };

    // Throw the top card one way: it flies, the next card rises, then the thrown one tucks in underneath.
    let flight;
    const throwTop = (way, speed = 1700, quick = 1) => {
      flight && flight.progress(1);
      const top = slips[st.slide], Wd = pile.clientWidth;
      if (dir !== way) { dir = way; layout(way, 0.18); }
      const next = (st.slide + way + n) % n;
      const from = g ? +g.getProperty(top, 'x') : 0;
      st.slide = next;
      mark(next, true);
      if (reduce) { layout(dir, 0); g && g.fromTo(slips[next], { autoAlpha: 0.4 }, { autoAlpha: 1, duration: still ? 0 : 0.2 }); return; }
      const out = -way * Wd * 1.12;
      const fly = Math.min(0.5, Math.max(0.22, Math.abs(out - from) / Math.max(900, speed))) / quick;
      const tl = (flight = g.timeline());
      tl.to(top, { x: out, y: -18, rotation: -way * 16, duration: fly, ease: 'power2.out', overwrite: true }, 0)
        .set(top, { zIndex: 1 }, fly)
        .to(top, { ...rest(n - 1), zIndex: 1, duration: 0.55 / quick, ease: 'power3.inOut' }, fly);
      slips.forEach((s, i) => {
        if (s === top) return;
        const k = depth(i);
        tl.to(s, { ...rest(k), duration: 0.5 / quick, ease: 'power3.out' }, (k === 0 ? 0.04 : 0.1) / quick);
      });
      tl.add(() => slips.forEach((s, i) => g.set(s, { zIndex: rest(depth(i)).zIndex })));
      if (quick === 1) tl.add(() => arrive(next), 0.12);
      return tl;
    };
    // Going straight to a card riffles through the ones between, the short way round.
    const go = (target) => {
      const fwd = (target - st.slide + n) % n;
      if (!fwd) return;
      const way = fwd <= n - fwd ? 1 : -1, count = way > 0 ? fwd : n - fwd;
      if (!g || reduce) { st.slide = target; layout(dir, 0); mark(target, false); return; }
      for (let k = 0; k < count; k++) later.push(g.delayedCall(k * 0.11, () => throwTop(way, 2400, k === count - 1 ? 1 : 1.8)));
    };

    // Dragging: the card follows the finger, leans into the throw, and lifts off the pile.
    let drag = null;
    const stars = el.querySelector('.su-stars');
    const isTop = (t) => t.closest('.slip') === slips[st.slide];
    const onDown = (ev) => {
      if (!g || reduce || ev.button > 0 || !isTop(ev.target) || ev.target.closest('button, a, input')) return;
      flight && flight.progress(1);
      const paper = slips[st.slide] === rslip && pmin < 0;
      if (paper && ptw) { ptw.kill(); landing && landing.progress(1); py = g.getProperty(rpaper, 'y'); }   // a finger stops moving paper
      drag = { x0: ev.clientX, y0: ev.clientY, id: ev.pointerId, on: false, paper, py0: py, samples: [[performance.now(), 0]] };
    };
    const onMove = (ev) => {
      if (!drag || ev.pointerId !== drag.id) return;
      const dx = ev.clientX - drag.x0, dy = ev.clientY - drag.y0;
      if (!drag.on) {
        const up = Math.abs(dy) > 6 && Math.abs(dy) > Math.abs(dx);
        if (up && !drag.paper) { drag = null; return; }
        if (!up && Math.abs(dx) < 6) return;
        drag.on = up ? 'paper' : 'card'; drag.samples = [[performance.now(), up ? dy : dx]];
        pile.setPointerCapture(ev.pointerId); el.classList.add('is-dragging', up ? 'is-pulling' : 'is-throwing');
      }
      if (drag.on === 'paper') {
        const y = band(drag.py0 + dy);
        g.set(rpaper, { y }); paint(y);
        drag.samples.push([performance.now(), dy]); if (drag.samples.length > 6) drag.samples.shift();
        return;
      }
      const way = dx < 0 ? 1 : -1;
      if (way !== dir) { dir = way; layout(way, 0.2); }
      const Wd = pile.clientWidth, top = slips[st.slide], p = Math.min(1, Math.abs(dx) / (Wd * 0.6));
      g.set(top, { x: dx, y: -Math.min(14, Math.abs(dx) * 0.05), rotation: dx / Wd * 11, '--lift': p });
      const under = slips.find((s, i) => depth(i) === 1), a = rest(1), b = rest(0);
      g.set(under, { y: a.y + (b.y - a.y) * p * 0.6, scale: a.scale + (b.scale - a.scale) * p * 0.6, rotation: a.rotation * (1 - p * 0.6) });
      // The night sky leans a little the other way, so the pile feels like it floats in front of it.
      g.set(stars, { x: -dx * 0.04 });
      drag.samples.push([performance.now(), dx]); if (drag.samples.length > 6) drag.samples.shift();
    };
    const onUp = (ev) => {
      if (!drag || ev.pointerId !== drag.id) return;
      const was = drag; drag = null;
      el.classList.remove('is-dragging', 'is-pulling', 'is-throwing');
      if (!was.on) return;
      el.classList.add('was-dragging'); setTimeout(() => el.classList.remove('was-dragging'), 0);
      if (was.on === 'paper') {
        // Let go: past an end it springs back; otherwise it carries on with the hand's speed and
        // eases to a stop, with a small bump if that speed runs it into an end.
        const [ta, ya] = was.samples[0], [tb, yb] = was.samples[was.samples.length - 1];
        const v = performance.now() - tb > 80 ? 0 : ((yb - ya) / Math.max(1, tb - ta)) * 1000;
        const y = was.py0 + yb;
        if (y > 0 || y < pmin) return glide(clampY(y), 0.6, 'power3.out');
        const aim = y + v * 0.32, end = clampY(aim);
        return glide(end, Math.min(1.1, Math.max(0.3, Math.abs(v) / 1700)), aim !== end && Math.abs(v) > 600 ? 'back.out(1.4)' : 'power3.out');
      }
      g.to(stars, { x: 0, duration: 1.2, ease: 'power3.out' });
      const [t0, x0] = was.samples[0], [t1, x1] = was.samples[was.samples.length - 1];
      const vel = ((x1 - x0) / Math.max(1, t1 - t0)) * 1000, Wd = pile.clientWidth;
      const top = slips[st.slide];
      g.to(top, { '--lift': 0, duration: 0.5 });
      if (Math.abs(x1) > Wd * 0.26 || (Math.abs(vel) > 420 && Math.sign(vel) === Math.sign(x1))) throwTop(x1 < 0 ? 1 : -1, Math.abs(vel));
      else {
        g.to(top, { x: 0, y: 0, rotation: 0, duration: 0.75, ease: 'elastic.out(1, 0.55)' });
        layout(dir, 0.4);
      }
    };
    pile.addEventListener('pointerdown', onDown);
    pile.addEventListener('pointermove', onMove);
    pile.addEventListener('pointerup', onUp);
    pile.addEventListener('pointercancel', onUp);
    // A click right after a drag is not a click.
    pile.addEventListener('click', (ev) => { if (el.classList.contains('was-dragging')) ev.stopPropagation(); }, true);
    pile.addEventListener('keydown', (ev) => {
      const step = { ArrowDown: -64, ArrowUp: 64, PageDown: -rwin.clientHeight * 0.8, PageUp: rwin.clientHeight * 0.8, Home: 1e6, End: -1e6 }[ev.key];
      if (step && slips[st.slide] === rslip && pmin < 0) { ev.preventDefault(); glide(clampY(py + step), 0.5); return; }
      if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') { ev.preventDefault(); g ? throwTop(ev.key === 'ArrowRight' ? 1 : -1) : go((st.slide + (ev.key === 'ArrowRight' ? 1 : n - 1)) % n); }
    });
    // A sideways swipe on a trackpad throws a card too, once per gesture.
    let wheel = 0, wheelAt = 0;
    pile.addEventListener('wheel', (ev) => {
      if (Math.abs(ev.deltaX) <= Math.abs(ev.deltaY)) {
        // Up and down over a long receipt moves the paper, until it runs out; then the page scrolls.
        if (slips[st.slide] !== rslip || pmin >= 0) return;
        const y = clampY(py - ev.deltaY);
        if (y !== py) { ev.preventDefault(); glide(y, 0.35); }
        return;
      }
      ev.preventDefault();
      const now = performance.now();
      if (now - wheelAt < 380) { wheelAt = now; return; }
      wheel += ev.deltaX;
      if (Math.abs(wheel) > 40) { throwTop(wheel > 0 ? 1 : -1, 2000); wheel = 0; wheelAt = now; }
    }, { passive: false });
    el.querySelectorAll('.su-arrow').forEach((b) => b.addEventListener('click', () => (g ? throwTop(+b.dataset.dir) : go((st.slide + +b.dataset.dir + n) % n))));
    steps.forEach((b) => b.addEventListener('click', () => go(+b.dataset.i)));
    if (!opts.still && el._rendered !== true) g && later.push(g.delayedCall(0.05, () => arrive(st.slide)));
    el._bin.push(() => { ro.disconnect(); later.forEach((c) => c.kill()); flight && flight.kill(); landing && landing.kill(); ptw && ptw.kill(); g && g.killTweensOf(slips); });
    return { go, arrive };
  }

  // ---- The sky: colours from the minute, the sun or moon on its arc, rays and stars behind ----
  // The horizon shows the time the report was read, with the sky to match. Pull the sky sideways
  // and the day slides under the sun: the whole view, the poster with it, takes that hour's colours.
  // Let go and it carries on a little. "Now" brings it back.
  function horizon(el, st, recolour) {
    const dial = el.querySelector('.su-dial'), field = dial.querySelector('.sd-field');
    const time = dial.querySelector('.sd-time'), past = dial.querySelector('.sd-past'), tagEl = dial.querySelector('.sd-tag');
    const now = dial.querySelector('.sd-now'), range = dial.querySelector('.sd-range');
    const btn = el.querySelector('.su-sun'), pop = el.querySelector('.su-skypop'), btnTime = btn.querySelector('.sk-time');
    let shown = '';
    const place = (m) => {
      st.minute = m;
      const light = paint(el, m);
      if (el.dataset.sky !== shown) { shown = el.dataset.sky; recolour(m); }
      now.hidden = Math.abs(m - st.real) < 5;
      range.value = m;
      const t = m / 1440, h = arcH(t);
      // The arc is drawn far wider than the view, so you see the stretch of sky around the sun:
      // it keeps the sun near the middle and slides the day under it, until an end of the day
      // comes into view.
      const vw = dial.clientWidth, w = field.offsetWidth;
      // When the whole day fits (the dial in its popover), it simply sits centred and the sun moves.
      dial.style.setProperty('--fx', `${(w <= vw ? (vw - w) / 2 : Math.min(vw * 0.38, Math.max(vw * 0.62 - w, vw / 2 - t * w))).toFixed(1)}px`);
      dial.style.setProperty('--t', t.toFixed(4));
      dial.style.setProperty('--h', h.toFixed(4));
      dial.dataset.sky = el.dataset.sky;
      el.dataset.night = el.dataset.sky === 'night' ? 'true' : 'false';
      past.setAttribute('width', (t * 100).toFixed(2));
      time.textContent = fmtMin(m);
      btn.dataset.sky = el.dataset.sky; btnTime.textContent = fmtMin(m);
      // Rays fan out from wherever the sun is: on the dial while it is open, else the sun in the header.
      const r = el.getBoundingClientRect(), f = field.getBoundingClientRect(), b = btn.querySelector('svg').getBoundingClientRect();
      const x = pop.hidden ? b.left - r.left + b.width / 2 : f.left - r.left + t * f.width, y = pop.hidden ? b.top - r.top + b.height / 2 : f.bottom - r.top - h * f.height;
      el.style.setProperty('--sun-x', `${x.toFixed(0)}px`);
      el.style.setProperty('--sun-y', `${y.toFixed(0)}px`);
      el.style.setProperty('--rays', light && el.dataset.sky !== 'night' ? (0.04 + 0.06 * (1 - h)).toFixed(3) : '0');
      // The time label slides inward near the edges.
      const half = tagEl.offsetWidth / 2, cx = f.left - r.left + t * f.width;
      const pr = pop.hidden ? r : dial.getBoundingClientRect(), px = pop.hidden ? cx : f.left - pr.left + t * f.width;
      tagEl.style.setProperty('--shift', `${(Math.max(0, half + 8 - px) - Math.max(0, px + half + 8 - pr.width)).toFixed(1)}px`);
    };
    place(st.minute);
    const g = window.gsap, clamp = (m) => Math.max(0, Math.min(1435, m));
    let pull = null, glide = null;
    const to = (m, dur = 0.9, ease = 'power3.out') => {
      glide && glide.kill();
      if (!g || matchMedia('(prefers-reduced-motion: reduce)').matches) return place(Math.round(clamp(m)));
      const o = { m: st.minute };
      glide = g.to(o, { m: clamp(m), duration: dur, ease, onUpdate: () => place(Math.round(o.m)) });
    };
    dial.addEventListener('pointerdown', (ev) => {
      if (ev.button > 0 || ev.target.closest('button, input')) return;
      glide && glide.kill();
      pull = { x: ev.clientX, m: st.minute, id: ev.pointerId, on: false, s: [[performance.now(), ev.clientX]] };
    });
    dial.addEventListener('pointermove', (ev) => {
      if (!pull || ev.pointerId !== pull.id) return;
      const dx = ev.clientX - pull.x;
      if (!pull.on) { if (Math.abs(dx) < 4) return; pull.on = true; dial.setPointerCapture(ev.pointerId); dial.classList.add('is-pulling'); dial.dataset.used = ''; }
      // The arc is --w wide and holds the whole day, so a hand's width of sky is that share of it.
      // A whole day on show: the sun follows the hand. A wider day: the sky slides under the sun.
      const dir = field.offsetWidth <= dial.clientWidth ? 1 : -1;
      place(Math.round(clamp(pull.m + dir * (dx / field.offsetWidth) * 1440) / 5) * 5);
      pull.s.push([performance.now(), ev.clientX]); if (pull.s.length > 6) pull.s.shift();
    });
    const release = (ev) => {
      if (!pull || ev.pointerId !== pull.id) return;
      const p = pull; pull = null; dial.classList.remove('is-pulling');
      if (!p.on) {
        // A tap on a whole day moves the sun to that hour.
        const f = field.getBoundingClientRect();
        if (field.offsetWidth <= dial.clientWidth && ev.type === 'pointerup') dial.dataset.used = '', to(Math.round(((ev.clientX - f.left) / f.width) * 1440 / 5) * 5, 0.7, 'power3.inOut');
        return;
      }
      const [ta, xa] = p.s[0], [tb, xb] = p.s[p.s.length - 1];
      const v = performance.now() - tb > 80 ? 0 : ((xb - xa) / Math.max(1, tb - ta)) * 1000;
      to(st.minute + (field.offsetWidth <= dial.clientWidth ? 1 : -1) * ((v * 0.35) / field.offsetWidth) * 1440, Math.min(1.2, Math.max(0.35, Math.abs(v) / 1500)));
    };
    dial.addEventListener('pointerup', release);
    dial.addEventListener('pointercancel', release);
    range.addEventListener('input', () => { dial.dataset.used = ''; glide && glide.kill(); place(+range.value); });
    now.addEventListener('click', () => to(st.real, 1, 'power3.inOut'));
    const ro = new ResizeObserver(() => place(st.minute));
    ro.observe(el);
    // The sun under the cards opens the dial; a click outside, Esc or the sun again closes it.
    const outside = (e) => { if (!pop.contains(e.target) && !btn.contains(e.target)) close(); };
    const close = () => {
      if (pop.hidden) return;
      pop.hidden = true; btn.setAttribute('aria-expanded', 'false');
      document.removeEventListener('pointerdown', outside, true);
      document.removeEventListener('keydown', esc);
      place(st.minute);
    };
    btn.addEventListener('click', () => {
      if (!pop.hidden) return close();
      pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
      // Open just above the sun, kept inside the row.
      const row = btn.closest('.su-foot').getBoundingClientRect(), br = btn.getBoundingClientRect();
      pop.style.bottom = `${(row.bottom - br.top + 8).toFixed(0)}px`;
      pop.style.left = `${Math.max(0, Math.min(br.left - row.left - 8, row.width - pop.offsetWidth)).toFixed(0)}px`;
      place(st.minute);
      if (g && !matchMedia('(prefers-reduced-motion: reduce)').matches) g.fromTo(pop, { autoAlpha: 0, y: 6, scale: 0.98 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.2, ease: 'power3.out' });
      document.addEventListener('pointerdown', outside, true);
      document.addEventListener('keydown', esc);
      range.focus({ preventScroll: true });
    });
    function esc(e) { if (e.key === 'Escape') { close(); btn.focus(); } }
    el._bin.push(() => { ro.disconnect(); glide && glide.kill(); close(); });
  }

  // Hover: a tooltip, and the row and column of the hour lit like a crosshair.
  function tips(el) {
    const tip = el.querySelector('.su-tip');
    const svg = el.querySelector('.su-map');
    const col = svg && svg.querySelector('.cross[data-k="col"]'), row = svg && svg.querySelector('.cross[data-k="row"]');
    el.querySelectorAll('.su-mapbox').forEach((box) => {
      box.addEventListener('pointermove', (ev) => {
        const t = ev.target.closest('[data-tip]');
        if (!t || el.classList.contains('is-dragging')) { tip.style.opacity = 0; svg && svg.classList.remove('is-pointing'); return; }
        tip.innerHTML = t.getAttribute('data-tip');
        if (svg && t.dataset.col != null) {
          col.setAttribute('x', t.getAttribute('x')); row.setAttribute('y', t.getAttribute('y')); row.style.display = t.dataset.row === '-1' ? 'none' : '';
          svg.classList.add('is-pointing');
        }
        const r = el.getBoundingClientRect();
        let x = ev.clientX - r.left + 14, y = ev.clientY - r.top - 14 - tip.offsetHeight;
        x = Math.min(x, r.width - tip.offsetWidth - 8);
        if (y < 0) y = ev.clientY - r.top + 18;
        tip.style.left = x + 'px'; tip.style.top = y + 'px'; tip.style.opacity = 1;
      });
      box.addEventListener('pointerleave', () => { tip.style.opacity = 0; svg && svg.classList.remove('is-pointing'); });
    });
  }

  // ---- A card as a picture ----
  // The card as it is on screen, drawn into a PNG through an SVG foreignObject. The page already
  // holds every style and font, so nothing is fetched. A card fills the picture edge to edge; the
  // receipt is a strip of paper, so it lies on a dark ground. The update and the receipt come out
  // at full length; the controls on a card stay behind.
  async function picture(el, slip) {
    const long = !slip.classList.contains('slip-poster');
    const paper = slip.classList.contains('slip-receipt');
    const w = slip.offsetWidth, h = slip.offsetHeight, pad = paper ? Math.round(Math.max(32, w * 0.1)) : 0;
    const frame = document.createElement('div');
    frame.className = `${el.className} is-picture`;
    frame.setAttribute('style', el.getAttribute('style') || '');
    for (const a of el.attributes) if (a.name.startsWith('data-')) frame.setAttribute(a.name, a.value);
    Object.assign(frame.style, { position: 'fixed', left: '-100000px', top: '0', width: `${w + 2 * pad}px`, padding: `${pad}px`, boxSizing: 'border-box', borderRadius: '0', background: paper ? '#1c1b19' : 'transparent' });
    const card = slip.cloneNode(true);
    card.removeAttribute('aria-hidden');
    Object.assign(card.style, { position: 'relative', inset: 'auto', transform: 'none', translate: 'none', rotate: 'none', scale: 'none',
      opacity: '1', visibility: 'visible', zIndex: 'auto', width: `${w}px`, height: long ? 'auto' : `${h}px` });
    card.style.setProperty('--shade', '0'); card.style.setProperty('--lift', '0');
    if (paper) card.style.filter = 'none'; else Object.assign(card.style, { borderRadius: '0', boxShadow: 'none' });
    if (long && !paper) card.style.minHeight = `${w}px`;
    card.querySelectorAll('.rc').forEach((r) => { r.style.height = 'auto'; r.style.setProperty('--fa', '0px'); r.style.setProperty('--fb', '0px'); });
    card.querySelectorAll('.rc-paper').forEach((p) => { p.style.transform = 'none'; p.style.translate = 'none'; });
    frame.appendChild(card);
    document.body.appendChild(frame);
    const W = frame.offsetWidth, H = frame.offsetHeight;
    frame.style.position = 'relative'; frame.style.left = '0';
    const xhtml = new XMLSerializer().serializeToString(frame);
    frame.remove();
    const css = [...document.querySelectorAll('style')].map((x) => x.textContent).join('\n').replace(/]]>/g, ']]]]><![CDATA[>');
    const s = Math.min(3, Math.max(2, 2400 / W), 8000 / H);
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${Math.round(W * s)}" height="${Math.round(H * s)}" viewBox="0 0 ${W} ${H}"><foreignObject width="${W}" height="${H}"><div xmlns="http://www.w3.org/1999/xhtml"><style><![CDATA[${css}]]></style>${xhtml}</div></foreignObject></svg>`;
    const img = new Image();
    img.src = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
    await img.decode();
    const c = document.createElement('canvas');
    c.width = Math.round(W * s); c.height = Math.round(H * s);
    c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    return new Promise((ok, no) => c.toBlob((b) => (b ? ok(b) : no(new Error('No picture'))), 'image/png'));
  }

  // Wrapped (wrapped/template.html) builds its frame from the same parts.
  window.StandupView = { render, paint, STARS, COPY_ICON, SAVE_ICON };
})();
