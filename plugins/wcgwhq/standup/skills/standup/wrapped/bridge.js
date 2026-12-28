// The posters inside an agent app (MCP Apps, ui://standup/wrapped.html): JSON-RPC with the host
// over postMessage, as app/bridge.js does for the report. The host sends standup_wrapped's result
// (the year's numbers); the pictures, about 5 MB, come after it from standup_wrapped_pictures, a few
// at a time, so no one message is large and the model never sees them. Then the player starts.
(function () {
  'use strict';
  const PROTOCOL = '2026-01-26';
  const BATCH = 700 * 1024; // bytes of pictures asked for in one call
  const stage = document.getElementById('stage');
  document.documentElement.classList.add('in-app');
  let nextId = 1, caps = {}, started = false, initialized = Promise.resolve();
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
  const wait = (text) => stage.setAttribute('data-wait', text);
  const call = (args) => request('tools/call', { name: 'standup_wrapped_pictures', arguments: args }, 60000)
    .then((r) => { if (!r || r.isError || !r.structuredContent) throw new Error('No pictures.'); return r.structuredContent; });

  // Every picture by folder, as wrapped() takes them. A host that can't call the server gets
  // the posters that need no picture.
  async function pictures() {
    const pic = { plates: {}, textures: {}, scenes: {}, cutouts: {} };
    if (!caps.serverTools) return pic;
    try {
      const index = await call({});
      const batches = [[]];
      let size = 0;
      for (const [key, bytes] of Object.entries(index.pictures || {})) {
        if (size + bytes > BATCH && batches[batches.length - 1].length) { batches.push([]); size = 0; }
        batches[batches.length - 1].push(key); size += bytes;
      }
      const sizes = index.sizes || {};
      for (const got of await Promise.all(batches.map((names) => call({ names })))) {
        for (const [key, url] of Object.entries(got.pictures || {})) {
          const [folder, name] = key.split('/');
          if (!pic[folder]) continue;
          pic[folder][name] = folder === 'cutouts' ? { src: url, ...(sizes[name] || {}) } : url;
        }
      }
    } catch (e) { /* the posters without pictures still play */ }
    return pic;
  }

  // Posters saved go to the app's own download where it has one, all in one request; else plain downloads.
  const base64 = (blob) => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1]); r.onerror = no; r.readAsDataURL(blob); });
  async function save(files) {
    if (caps.downloadFile) {
      const contents = await Promise.all(files.map(async (f) => ({ type: 'resource', resource: { uri: `file:///${f.name}`, mimeType: f.type, blob: await base64(f) } })));
      const r = await request('ui/download-file', { contents }, 120000).catch(() => null);
      if (r && !r.isError) return;
    }
    for (const f of files) {
      const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(f), download: f.name });
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    }
  }
  // Links (X, LinkedIn) open the way the app allows: its open-link request, else a new window.
  function open(url) {
    if (caps.openLinks) return request('ui/open-link', { url }).catch(() => window.open(url, '_blank', 'noopener'));
    window.open(url, '_blank', 'noopener');
  }

  async function take(result) {
    if (started) return;
    const text = ((result && result.content) || []).filter((c) => c.type === 'text').map((c) => c.text).join('\n');
    // A long year isn't read within one call. The agent calls again, and that call brings the posters.
    if (result && result._meta && result._meta['standup/wait']) { wait('Still reading your year. The posters come next.'); return; }
    const data = result && !result.isError && result.structuredContent;
    if (!data || !data.asks) { wait(text || "Standup couldn't read this year."); return; }
    started = true;
    await initialized; // the host's capabilities say whether the view may ask for the pictures
    wait('Developing the pictures…');
    wrapped(data, await pictures(), { save, open });
  }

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
    if (m.method === 'ui/notifications/tool-result') take(m.params || {});
    else if (m.method === 'ui/notifications/tool-cancelled' && !started) wait('Wrapped was cancelled.');
  });

  let lastH = 0;
  new ResizeObserver(() => {
    const r = document.documentElement.getBoundingClientRect(), height = Math.ceil(r.height);
    if (height !== lastH) { lastH = height; notify('ui/notifications/size-changed', { width: Math.ceil(r.width), height }); }
  }).observe(document.documentElement);

  if (window.parent === window) wait('This opens inside an agent app, or with standup_mcp.py --view wrapped.');
  else {
    initialized = request('ui/initialize', { protocolVersion: PROTOCOL, appInfo: { name: 'standup-wrapped', version: '1.0.0' }, appCapabilities: { availableDisplayModes: ['inline'] } }, 60000)
      .then((r) => {
        caps = (r && r.hostCapabilities) || {};
        // In the browser page (standup_mcp.py --view) the frame is the whole window: size like the file does.
        if (r && r.hostInfo && r.hostInfo.name === 'standup') document.documentElement.classList.remove('in-app');
        notify('ui/notifications/initialized');
      })
      .catch(() => notify('ui/notifications/initialized'));
  }
})();
