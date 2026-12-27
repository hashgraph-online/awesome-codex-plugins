#!/usr/bin/env node
// brief-it: capture screenshots and build one self-contained HTML note. Zero dependencies, Node 18+.
//   node brief-it.mjs capture <jobs.json>        jobs: see capture.mjs (Node 22+ for selector/clip/actions)
//   node brief-it.mjs build <note.json> [out]    out defaults to ~/.brief-it/<slug>.html; prints {"file","words","warnings"}
import fs from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const LIMITS = { words: 150, shots: 4, access: 4, changes: 6, status: 4 };
const LABELS = {
  en: { access: 'Where to find it', shots: 'Screens', changes: 'What changed', status: 'Status' },
  es: { access: 'Dónde está', shots: 'Pantallas', changes: 'Qué cambia', status: 'Estado' },
  ca: { access: 'On és', shots: 'Pantalles', changes: 'Què canvia', status: 'Estat' },
  fr: { access: 'Où le trouver', shots: 'Écrans', changes: 'Ce qui change', status: 'État' },
  de: { access: 'Wo es ist', shots: 'Screens', changes: 'Was sich ändert', status: 'Status' },
  it: { access: 'Dove si trova', shots: 'Schermate', changes: 'Cosa cambia', status: 'Stato' },
  pt: { access: 'Onde está', shots: 'Ecrãs', changes: 'O que muda', status: 'Estado' },
};
const DEFAULT_BRAND = {
  theme: 'light', radius: '12px',
  font: { family: 'Inter, system-ui, -apple-system, "Segoe UI", sans-serif' },
  mono: 'ui-monospace, SFMono-Regular, Menlo, monospace',
  colors: { bg: '#f6f6f4', surface: '#ffffff', ink: '#16181d', muted: '#5d6370', border: '#e3e3df', accent: '#2f5bd3', accentInk: '#ffffff' },
};

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
// Inline `code` and **bold** only; everything else is plain text.
const inline = s => esc(s).replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>');
const words = s => String(s ?? '').split(/\s+/).filter(Boolean).length;
const slug = s => String(s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'brief-it';

function dataUri(file) {
  const b = fs.readFileSync(file);
  const sig = b.slice(0, 4).toString('latin1');
  const mime = sig === 'wOF2' ? 'font/woff2' : sig === 'wOFF' ? 'font/woff' : /^(\0\x01\0\0|OTTO|true)$/.test(sig) ? 'font/ttf' : b[0] === 0x89 ? 'image/png' : b[0] === 0xff ? 'image/jpeg' : b.slice(8, 12).toString() === 'WEBP' ? 'image/webp'
    : /<svg[\s>]/.test(b.slice(0, 2000).toString()) ? 'image/svg+xml' : null;
  if (!mime) throw new Error(`not an image (PNG, JPEG, WebP, SVG) or font (WOFF2, WOFF, TTF/OTF): ${file}`);
  return `data:${mime};base64,${b.toString('base64')}`;
}

export function build(note, base) {
  const warnings = [];
  for (const k of ['title', 'summary']) if (!note[k]) throw new Error(`note.${k} is required`);
  const lists = Object.fromEntries(['access', 'shots', 'changes', 'status'].map(k => [k, note[k] || []]));
  for (const [k, v] of Object.entries(lists)) if (v.length > LIMITS[k]) throw new Error(`${k}: ${v.length} items, at most ${LIMITS[k]}. Cut it down.`);
  if (!lists.access.length) warnings.push('no access entries: say where and how to open it');
  const text = [note.title, note.summary, ...lists.access.flatMap(a => [a.label, a.where, a.note]), ...lists.shots.map(s => s.caption),
    ...lists.changes, ...lists.status.flatMap(s => (typeof s === 'string' ? [s] : [s.label, s.value]))].join(' ');
  const n = words(text);
  if (n > LIMITS.words) warnings.push(`${n} words, aim for ${LIMITS.words} or fewer`);

  const b = { ...DEFAULT_BRAND, ...note.brand, colors: { ...DEFAULT_BRAND.colors, ...note.brand?.colors }, font: { ...DEFAULT_BRAND.font, ...note.brand?.font } };
  const c = b.colors, L = { ...(LABELS[note.lang] || LABELS[String(note.lang).slice(0, 2)] || LABELS.en), ...note.labels };
  const logo = b.logo ? (/^<svg/.test(b.logo.trim()) ? b.logo : `<img src="${dataUri(resolve(base, b.logo))}" alt="">`) : '';
  const fontLink = b.font.import ? `<link rel="stylesheet" href="${esc(b.font.import)}">` : '';
  const fontFace = b.font.files ? Object.entries(b.font.files).map(([w, f]) => `@font-face{font-family:"${b.font.name}";font-weight:${w};src:url(${dataUri(resolve(base, f))})}`).join('') : '';

  const section = (area, title, body) => body ? `<section class="${area}"><h2>${esc(title)}</h2>${body}</section>` : '';
  const access = lists.access.map(a => `<li><div class="al">${inline(a.label)}</div><div class="aw">${a.where ? `<span>${inline(a.where)}</span>` : ''}${
    a.url ? `<a href="${esc(a.url)}">${esc(a.url.replace(/^https?:\/\//, ''))}</a>` : ''}${a.note ? `<small>${inline(a.note)}</small>` : ''}</div></li>`).join('');
  const shots = lists.shots.map((s, i) => `<figure class="${s.wide || (i === 0 && lists.shots.length !== 2) ? 'wide' : ''}"><img src="${dataUri(resolve(base, s.src))}" alt="${esc(s.alt || s.caption || '')}">${
    s.caption ? `<figcaption>${inline(s.caption)}</figcaption>` : ''}</figure>`).join('');
  const changes = lists.changes.map(x => `<li>${inline(x)}</li>`).join('');
  const status = lists.status.map(s => typeof s === 'string' ? `<li>${inline(s)}</li>` : `<li><span>${inline(s.label)}</span>${inline(s.value)}</li>`).join('');

  const html = fs.readFileSync(join(HERE, '../assets/template.html'), 'utf8');
  const vars = {
    lang: esc(note.lang || 'en'), title: esc(note.title), search: esc(note.search || `${note.title}. ${note.summary}`.slice(0, 590)),
    scheme: b.theme === 'dark' ? 'dark' : 'light', fontLink, fontFace, font: b.font.family, mono: b.mono, radius: b.radius,
    bg: c.bg, surface: c.surface, ink: c.ink, muted: c.muted, border: c.border, accent: c.accent, accentInk: c.accentInk,
    logo, project: esc(note.project || ''), date: esc(note.date || ''), h1: inline(note.title), summary: inline(note.summary),
    layout: shots ? 'split' : 'single',
    sections: section('a-access', L.access, access && `<ul class="access">${access}</ul>`) + section('a-shots', L.shots, shots && `<div class="shots">${shots}</div>`)
      + section('a-changes', L.changes, changes && `<ul class="changes">${changes}</ul>`) + section('a-status', L.status, status && `<ul class="status">${status}</ul>`),
  };
  return { html: html.replace(/\{\{(\w+)\}\}/g, (_, k) => vars[k] ?? ''), words: n, warnings };
}

async function main([cmd, file, out]) {
  if (cmd === 'capture' && file) {
    const { capture } = await import('./capture.mjs');
    const jobs = JSON.parse(fs.readFileSync(file, 'utf8'));
    const res = await capture(jobs.map(j => ({ w: 1440, h: 900, scale: 2, ...j, file: resolve(dirname(file), j.file) })));
    console.log(JSON.stringify(res.map((r, i) => ({ file: jobs[i].file, ...r }))));
    return res.every(r => r.ok) ? 0 : 1;
  }
  if (cmd === 'build' && file) {
    const note = JSON.parse(fs.readFileSync(file, 'utf8'));
    const r = build(note, dirname(resolve(file)));
    const target = resolve(out || join(process.env.BRIEF_IT_HOME || join(homedir(), '.brief-it'), `${slug(note.title)}.html`));
    fs.mkdirSync(dirname(target), { recursive: true });
    fs.writeFileSync(target, r.html);
    console.log(JSON.stringify({ file: target, bytes: Buffer.byteLength(r.html), words: r.words, warnings: r.warnings }));
    return 0;
  }
  console.error('usage: brief-it.mjs capture <jobs.json> | build <note.json> [out.html]');
  return 2;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then(code => process.exit(code), e => { console.error(e.message); process.exit(1); });
}
