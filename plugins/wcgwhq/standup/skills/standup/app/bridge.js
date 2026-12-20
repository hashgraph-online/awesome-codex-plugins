// The view inside an agent app (MCP Apps): JSON-RPC with the host over postMessage.
// The host sends the standup_report call and its result; the nav asks the server for
// other periods through the host; writing the update is asked for in the chat.
(function () {
  'use strict';
  const PROTOCOL = '2026-01-26';
  const el = document.getElementById('app');
  let nextId = 1;
  const pending = new Map();

  const send = (msg) => window.parent.postMessage({ jsonrpc: '2.0', ...msg }, '*');
  const notify = (method, params) => send({ method, params: params || {} });
  function request(method, params, timeout) {
    const id = nextId++;
    send({ id, method, params });
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { pending.delete(id); reject(new Error('No answer from the host.')); }, timeout || 15000);
      pending.set(id, { resolve, reject, timer });
    });
  }

  // ---------- Dates, local ----------
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const day = (k) => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d, 12); };
  const addDays = (k, n) => { const d = day(k); d.setDate(d.getDate() + n); return iso(d); };
  const monday = (k) => addDays(k, -((day(k).getDay() + 6) % 7));
  const today = () => iso(new Date());
  const minuteNow = () => { const d = new Date(); return d.getHours() * 60 + d.getMinutes(); };
  // "All of it" asks from here; the view then starts at the first day with work.
  const ALL_SINCE = '2020-01-01';
  // How long a period may take before the view offers the prompt as well.
  const SLOW_MS = 12000;

  // ---------- State ----------
  const state = { caps: {}, input: null, report: null, scope: 'day', anchor: today(), error: '', seq: 0,
    cache: new Map(), days: {}, first: null };

  // Window flags are replaced on every pick; the rest (the unit, a path, a branch) is kept.
  const WINDOW_FLAGS = { '--since': 1, '--until': 1, '--days': 1, '--week-offset': 1, '--month': 'optional' };
  function scopeArgs() {
    const a = (state.input && state.input.args) || [], out = [];
    for (let i = 0; i < a.length; i++) {
      const w = WINDOW_FLAGS[a[i]];
      if (w === 1) { i++; continue; }
      if (w === 'optional') { if (a[i + 1] && !String(a[i + 1]).startsWith('--')) i++; continue; }
      out.push(a[i]);
    }
    return out;
  }
  const flag = (name) => { const a = (state.input && state.input.args) || [], i = a.indexOf(name); return i >= 0 ? a[i + 1] : null; };

  function call(scope, anchor) {
    const t = today();
    if (scope === 'day') return { period: 'day', args: anchor === t ? [] : ['--since', anchor, '--until', anchor] };
    if (scope === 'week') {
      const off = Math.round((day(monday(anchor)) - day(monday(t))) / 864e5 / 7);
      return { period: 'week', args: off ? ['--week-offset', String(off)] : [] };
    }
    if (scope === 'month') return { period: 'week', args: ['--month', anchor.slice(0, 7)] };
    return { period: 'week', args: ['--since', ALL_SINCE] };
  }
  const keyOf = (scope, anchor) => scope === 'all' ? 'all' : scope === 'week' ? `week:${monday(anchor)}` : scope === 'month' ? `month:${anchor.slice(0, 7)}` : `day:${anchor}`;

  // A long history isn't read within one call: the server says so, and the same call again picks it up.
  const waits = (result) => Boolean(result && result._meta && result._meta['standup/wait']);
  async function report(args, current) {
    let result;
    do result = await request('tools/call', { name: 'standup_report', arguments: args }, 300000);
    while (waits(result) && current());
    return result;
  }

  function parse(result) {
    const text = ((result && result.content) || []).filter((c) => c.type === 'text').map((c) => c.text).join('\n');
    if (!result || result.isError || waits(result)) return { error: text || "Standup couldn't make this report." };
    // The update call keeps the report in _meta, for the view only, so the agent isn't sent it twice.
    const full = result._meta && result._meta['standup/report'];
    if (full && full.window) return { report: full };
    const sc = result.structuredContent;
    if (sc && sc.window) return { report: sc };
    if (sc && sc.updates) return { updates: sc.updates };
    const at = text.indexOf('{');
    try { return { report: JSON.parse(text.slice(at)) }; } catch (e) { return { error: "Couldn't read the report this time." }; }
  }

  // Where a report sits in the nav.
  function placeOf(rep) {
    const w = rep.window || {};
    if (w.kind === 'all' || (w.kind === 'range' && w.start <= ALL_SINCE)) return ['all', w.end];
    if (w.kind === 'month') return ['month', w.start];
    if (w.kind === 'week') return ['week', w.start];
    if (w.start && w.start !== w.end) return ['week', w.start];
    return ['day', w.start || today()];
  }

  // Each report adds its days to the calendar's index; "all of it" says where the work starts.
  function learn(rep, scope) {
    const add = (k, n) => { state.days[k] = (state.days[k] || 0) + n; };
    const w = rep.window || {}, seen = {};
    for (const c of (rep.hours && rep.hours.cells) || []) seen[c.date] = (seen[c.date] || 0) + c.agent + 10 * c.commits;
    for (const c of rep.commits || []) { const k = (c.date || '').slice(0, 10); if (k && !(k in seen)) seen[k] = 10; }
    for (const k of Object.keys(state.days)) if (k >= w.start && k <= w.end) delete state.days[k];
    for (const k in seen) add(k, seen[k]);
    if (scope === 'all') {
      const ks = Object.keys(seen).filter((k) => seen[k] > 0).sort();
      if (ks.length) state.first = ks[0];
      rep.window = { ...w, kind: 'all', start: state.first || w.start };
    }
  }

  function take(result, scope, anchor) {
    const r = parse(result);
    if (r.error) { state.error = r.error; draw(); return; }
    if (r.updates) { fetchFor(r.updates); return; }
    const rep = r.report;
    if (!scope) [scope, anchor] = placeOf(rep);
    learn(rep, scope);
    state.report = rep; state.scope = scope; state.anchor = anchor; state.error = ''; state.ask = null;
    state.cache.set(keyOf(scope, anchor), rep);
    draw();
  }

  // A host that drops _meta passes the update without its report: ask the server for the report.
  async function fetchFor(updates) {
    const input = state.input || {};
    if (!state.caps.serverTools) { state.error = "This app didn't pass the report to the view."; draw(); return; }
    const seq = ++state.seq;
    el.classList.add('is-busy');
    try {
      const result = await report({ period: input.period || 'day', args: input.args || [] }, () => seq === state.seq);
      if (seq !== state.seq) return;
      el.classList.remove('is-busy');
      const r = parse(result);
      if (r.report) r.report.updates = updates;
      take(r.report ? { structuredContent: r.report } : result);
    } catch (e) {
      if (seq !== state.seq) return;
      el.classList.remove('is-busy');
      state.error = e.message; draw();
    }
  }

  async function pick(scope, anchor) {
    const t = today();
    if (anchor > t) anchor = t;
    const key = keyOf(scope, anchor);
    // A newer choice wins: any report still on its way for an older one is dropped.
    if (state.cache.has(key)) { ++state.seq; el.classList.remove('is-busy'); state.ask = null; state.report = state.cache.get(key); state.scope = scope; state.anchor = anchor; state.error = ''; draw(); return; }
    const c = call(scope, anchor), args = [...scopeArgs(), ...c.args];
    // A host that can't call tools: the agent has to fetch it, so the view hands over the prompt.
    const prompt = `Show my standup report for ${phrase(scope, anchor)}${forWhom()}.`;
    if (!state.caps.serverTools) { open('period', prompt, scope, anchor); return; }
    state.ask = null;
    const seq = ++state.seq, from = { scope: state.scope, anchor: state.anchor };
    state.scope = scope; state.anchor = anchor;
    el.classList.add('is-busy');
    // Some apps say they can call the server and then never answer, or hold the call for an
    // approval in the chat. Past a few seconds the view offers the prompt instead; a report that
    // still comes replaces it.
    const handOver = (kind) => { el.classList.remove('is-busy'); state.ask = { kind, text: prompt, scope, anchor, from }; draw(); };
    const slow = setTimeout(() => { if (seq === state.seq) handOver('slow'); }, SLOW_MS);
    try {
      const result = await report({ period: c.period, args }, () => seq === state.seq);
      clearTimeout(slow);
      if (seq !== state.seq) return;
      el.classList.remove('is-busy');
      take(result, scope, anchor);
    } catch (e) {
      clearTimeout(slow);
      // The app refused or never answered: the agent can still fetch it.
      if (seq === state.seq) handOver('period');
    }
  }

  function phrase(scope, anchor) {
    const t = today();
    if (scope === 'day') return anchor === t ? 'today' : anchor === addDays(t, -1) ? 'yesterday' : anchor;
    if (scope === 'week') return monday(anchor) === monday(t) ? 'this week' : `the week of ${monday(anchor)}`;
    if (scope === 'month') return anchor.slice(0, 7) === t.slice(0, 7) ? 'this month' : day(anchor).toLocaleString('en', { month: 'long', year: 'numeric' });
    return `everything since ${state.first || ALL_SINCE}`;
  }
  function forWhom() {
    const unit = flag('--unit'), path = flag('--path');
    return unit ? ` for the ${unit} unit` : path ? ` for ${path}` : '';
  }
  // A card saved as a picture goes to the host's own download where it has one, then to the
  // clipboard, then to a plain browser download.
  async function save(blob, name) {
    if (state.caps.downloadFile) {
      const data = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1]); r.onerror = no; r.readAsDataURL(blob); });
      const r = await request('ui/download-file', { contents: [{ type: 'resource', resource: { uri: `file:///${name}`, mimeType: 'image/png', blob: data } }] }, 120000).catch(() => null);
      if (r && !r.isError) return 'saved';
    }
    try { await navigator.clipboard.write([new ClipboardItem({ 'image/png': blob })]); return 'copied'; } catch (e) { /* not allowed here */ }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    return 'saved';
  }
  // Anything only the agent can do (another period here, writing the update, the check) opens a
  // step in the view: the prompt, a key to send it to the chat, a key to copy it, and a line that
  // says what happened and what to do next. Nothing goes to the chat without the person seeing it.
  function open(kind, text, scope, anchor) {
    state.ask = { kind, text, scope, anchor, from: { scope: state.scope, anchor: state.anchor } };
    draw();
  }
  async function answer(act) {
    const ask = state.ask;
    if (!ask) return '';
    // Back to the period that was on show; a report still on its way for this one is dropped.
    if (act === 'back') { ++state.seq; el.classList.remove('is-busy'); if (ask.from && ask.from.scope) { state.scope = ask.from.scope; state.anchor = ask.from.anchor; } state.ask = null; draw(); return ''; }
    if (act === 'send') {
      const r = await request('ui/message', { role: 'user', content: [{ type: 'text', text: ask.text }] }).catch(() => null);
      if (!r || r.isError) return 'refused';
      // Claude's apps say where the prompt went; other hosts just take it.
      return r._sentToChat ? 'sent' : r._keptInBox ? 'kept' : 'taken';
    }
    try { await navigator.clipboard.writeText(ask.text); return 'copied'; } catch (e) { /* blocked here: try the old way */ }
    const t = document.createElement('textarea');
    t.value = ask.text; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;opacity:0;top:0';
    document.body.appendChild(t); t.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    t.remove();
    return ok ? 'copied' : 'nocopy';
  }

  // Setup answers and forgetting a learned line go to the server where the view can call it;
  // elsewhere they become a prompt for the agent, like any other step only the agent can do.
  async function toolOr(name, args, kind, prompt) {
    if (!state.caps.serverTools) { open(kind, prompt); return 'asked'; }
    const r = await request('tools/call', { name, arguments: args }, 30000).catch(() => null);
    return r && !r.isError ? 'ok' : 'failed';
  }
  // Every report this view holds carries the settings, so all of them learn the change.
  const settle = (fn) => { for (const rep of [state.report, ...state.cache.values()]) if (rep) { rep.settings = rep.settings || {}; fn(rep.settings); } };
  async function setup(answers, prompt) {
    const r = await toolOr('standup_setup', answers, 'setup', prompt);
    if (r !== 'ok') return r;
    settle((s) => {
      s.setup = { ...(s.setup || {}), done: true, ...('paste_app' in answers && { paste_app: answers.paste_app }), ...('audience' in answers && { audience: answers.audience }) };
      if (answers.voice) s.voice = answers.voice;
      const personal = new Set(s.setup.personal || []);
      (answers.personal_add || []).forEach((x) => personal.add(x)); (answers.personal_remove || []).forEach((x) => personal.delete(x));
      s.setup.personal = [...personal];
    });
    return 'saved';
  }
  async function forget(line) {
    const text = line.replace(/^\d{4}-\d{2}-\d{2}:\s*/, '');
    const r = await toolOr('standup_remember', { forget: text }, 'forget', `Forget this Standup preference: “${text}”`);
    if (r !== 'ok') return r;
    settle((s) => { s.learned = (s.learned || []).filter((l) => l !== line); });
    return 'forgotten';
  }

  // An empty report for the blank state when the read failed.
  const empty = (scope, anchor) => ({ unit: {}, window: { start: anchor, end: anchor, kind: scope === 'day' ? undefined : scope },
    commits: [], tokens: {}, worked_on: [], activity: [], hours: { cells: [] } });

  function draw() {
    const now = minuteNow(), t = today();
    const rep = state.error ? empty(state.scope, state.anchor) : state.report;
    if (!rep) return;
    const unitName = flag('--unit') || ((rep.unit && rep.unit.path) || '').split('/').filter(Boolean).pop() || '';
    // Open on the voice the agent wrote: the user's default when it is there, else the first one.
    const written = Object.keys(rep.updates || {}), preferred = String((rep.settings || {}).voice || 'plain').toLowerCase().replace(/[^a-z]/g, '');
    const voice = written.includes(preferred) ? preferred : written[0] || 'plain';
    window.StandupView.render(el, rep, {
      voice, minute: now, nowMin: now, today: t, isToday: state.scope === 'day' && state.anchor === t,
      scope: state.scope, anchor: state.anchor, unitName, error: state.error || null,
      days: Object.keys(state.days).length ? state.days : null, first: state.first,
      onPick: pick,
      onRetry: () => { state.cache.delete(keyOf(state.scope, state.anchor)); state.error = ''; pick(state.scope, state.anchor); },
      ask: state.ask, local: state.local,
      onAsk: answer,
      onSave: save,
      onSetup: setup,
      onForget: forget,
      onCheck: () => open('check', 'Run the Standup check and tell me what it found.'),
      onWrite: () => open('write', `Write my standup update for ${phrase(state.scope, state.anchor)}${forWhom()}, in all six voices.`),
    });
  }

  // The app's own light or dark, where it says, over the system's: the frame then matches the page.
  const theme = (ctx) => { const t = ctx && ctx.theme; if (t === 'light' || t === 'dark') document.documentElement.style.colorScheme = t; };

  // ---------- Messages from the host ----------
  window.addEventListener('message', (event) => {
    if (event.source !== window.parent) return;
    const m = event.data;
    if (!m || m.jsonrpc !== '2.0') return;
    if (m.method === undefined && m.id != null) {
      const p = pending.get(m.id);
      if (!p) return;
      pending.delete(m.id); clearTimeout(p.timer);
      if (m.error) p.reject(new Error(m.error.message || 'The host refused.')); else p.resolve(m.result);
      return;
    }
    if (m.id != null) {
      if (m.method === 'ui/resource-teardown' || m.method === 'ping') send({ id: m.id, result: {} });
      else send({ id: m.id, error: { code: -32601, message: 'Method not found: ' + m.method } });
      return;
    }
    const p = m.params || {};
    if (m.method === 'ui/notifications/tool-input') state.input = p.arguments || {};
    else if (m.method === 'ui/notifications/tool-result') { ++state.seq; el.classList.remove('is-busy'); take(p); }
    else if (m.method === 'ui/notifications/host-context-changed') theme(p);
    else if (m.method === 'ui/notifications/tool-cancelled' && !state.report) { state.error = 'The report was cancelled.'; draw(); }
  });

  // ---------- Size and start ----------
  let lastH = 0;
  new ResizeObserver(() => {
    const r = document.documentElement.getBoundingClientRect(), height = Math.ceil(r.height);
    if (height !== lastH) { lastH = height; notify('ui/notifications/size-changed', { width: Math.ceil(r.width), height }); }
  }).observe(document.documentElement);
  let lastW = 0, redraw;
  new ResizeObserver(() => {
    const w = el.clientWidth;
    if (Math.abs(w - lastW) < 8) return;
    lastW = w; clearTimeout(redraw); redraw = setTimeout(() => state.report && draw(), 150);
  }).observe(el);

  if (window.parent === window) {
    el.innerHTML = '<p class="su-wait">This view opens inside an agent app, or with standup_mcp.py --view.</p>';
  } else {
    request('ui/initialize', {
      protocolVersion: PROTOCOL,
      appInfo: { name: 'standup-report', version: '2.0.0' },
      appCapabilities: { availableDisplayModes: ['inline'] },
    }, 60000).then((r) => { theme(r && r.hostContext); state.caps = (r && r.hostCapabilities) || {}; state.local = !!(r && r.hostInfo && r.hostInfo.name === 'standup'); document.documentElement.classList.toggle('is-local', state.local); notify('ui/notifications/initialized'); if (state.report || state.error) draw(); })
      .catch(() => notify('ui/notifications/initialized'));
  }
})();
