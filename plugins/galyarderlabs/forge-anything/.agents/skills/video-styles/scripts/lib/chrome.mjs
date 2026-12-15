// Find Chrome or Edge, open one page in it, and talk to that page. No npm packages: DevTools protocol over Node's built-in WebSocket.
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

/** path of a Chrome or Edge binary. Set CHROME=/path/to/chrome to override. */
export function findChrome() {
  const found = [
    process.env.CHROME,
    'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  ].filter(Boolean).find((p) => existsSync(p));
  if (!found) throw new Error('No Chrome or Edge found. Set CHROME=/path/to/chrome');
  return found;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(fn, ms, what) {
  const end = Date.now() + ms;
  for (;;) { try { const v = await fn(); if (v) return v; } catch { /* not there yet */ } if (Date.now() > end) throw new Error('timeout waiting for ' + what); await sleep(100); }
}

const open = new Set();
process.on('exit', () => open.forEach((p) => { try { p.kill(); } catch { /* already gone */ } }));

/**
 * Open a local HTML file. Returns { evaluate, send, screenshot, goto, close }.
 * gpu: true uses the real graphics card (fast for 3D); false uses the software renderer (same pixels on every machine).
 */
export async function openPage(file, { size = [720, 1280], query = '', gpu = false, timeout = 60000 } = {}) {
  const profile = mkdtempSync(join(tmpdir(), 'reel-chrome-'));
  const proc = spawn(findChrome(), [
    '--headless=new', '--remote-debugging-port=0', '--remote-allow-origins=*', `--window-size=${size.join(',')}`, '--hide-scrollbars', '--force-device-scale-factor=1',
    ...(gpu ? [process.platform === 'win32' ? '--use-angle=d3d11' : '--use-angle=default'] : ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']), '--ignore-gpu-blocklist', '--allow-file-access-from-files', '--no-first-run', '--disable-extensions',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', `--user-data-dir=${profile}`, 'about:blank',
  ], { stdio: 'ignore' });
  open.add(proc);
  let ws; const close = async () => { try { ws?.close(); } catch { /* closed */ } proc.kill(); open.delete(proc); await sleep(400); try { rmSync(profile, { recursive: true, force: true }); } catch { /* Windows may still hold a lock; the temp folder is cleaned later */ } };
  try {
    // port 0: Chrome picks a free port and writes it to this file, so parallel renders can never collide
    const port = await until(() => readFileSync(join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0].trim(), 20000, 'Chrome to start');
    const target = await until(async () => (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === 'page'), 20000, 'Chrome');
    ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((res, rej) => { ws.onopen = res; ws.onerror = () => rej(new Error('cannot connect to Chrome DevTools')); });
    let id = 0, dead = false; const pending = new Map(), listeners = new Set();
    ws.onmessage = (m) => { const d = JSON.parse(m.data), p = d.id && pending.get(d.id); if (p) { pending.delete(d.id); d.error ? p.rej(new Error(d.error.message)) : p.res(d.result); } else if (d.method) listeners.forEach((l) => l(d)); };
    ws.onclose = () => { dead = true; pending.forEach((p) => p.rej(new Error('Chrome closed'))); pending.clear(); };
    const send = (method, params = {}) => new Promise((res, rej) => { if (dead) return rej(new Error('Chrome closed')); pending.set(++id, { res, rej }); ws.send(JSON.stringify({ id, method, params })); });
    const evaluate = async (expression) => { const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
    await send('Page.enable'); await send('Runtime.enable'); await send('Emulation.setDeviceMetricsOverride', { width: size[0], height: size[1], deviceScaleFactor: 1, mobile: false });
    /** load a page, wait until window.__ready (or window.renderAt exists), throw if it reports window.__error */
    const goto = async (f, q = '') => {
      const loaded = new Promise((res) => { const l = (d) => { if (d.method === 'Page.loadEventFired') { listeners.delete(l); res(); } }; listeners.add(l); });
      await send('Page.navigate', { url: pathToFileURL(resolve(f)).href + (q ? '?' + q : '') }); await loaded;
      await until(() => evaluate('window.__ready === true || (window.__ready === undefined && typeof window.renderAt === "function")'), timeout, 'the page (window.__ready)');
      const err = await evaluate('window.__error ? String(window.__error) : ""'); if (err) throw new Error('page error: ' + err);
    };
    /** a picture of the whole page as a Buffer */
    const screenshot = async (format = 'png', quality = 92) => Buffer.from((await send('Page.captureScreenshot', format === 'png' ? { format } : { format, quality })).data, 'base64');
    if (file) await goto(file, query); return { evaluate, send, screenshot, goto, close };
  } catch (e) { await close(); throw e; }
}
