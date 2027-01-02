#!/usr/bin/env node
// HaryAI from an agent: list the models on sale, quote a job, make images,
// videos and audio. Node 18 or later, no dependencies.
//
//   node haryai.mjs models [--kind image|video|audio|chat] [--json]
//   node haryai.mjs quote image --model <id> [--size 2K] [--n 1] [--refs 0]
//   node haryai.mjs quote video --model <id> --seconds 5 --resolution 720p
//   node haryai.mjs quote audio --model <id> --task t2a --seconds 30 [--tracks 2]
//   node haryai.mjs quote chat  --model <id> --input-tokens 100000 --output-tokens 20000
//   node haryai.mjs image --model <id> --prompt "..." [--size 2K] [--aspect 16:9] [--n 1] [--ref img]... [--quality high] [--out file.png]
//   node haryai.mjs video --model <id> --prompt "..." [--seconds 5] [--resolution 720p] [--ratio 16:9]
//                         [--audio] [--first img] [--last img] [--ref img]... [--ref-video file]... [--ref-audio file]...
//                         [--last-frame] [--draft] [--out dir]
//   node haryai.mjs video --final <draft task id> [--out dir]   the 1080p final of a draft
//   node haryai.mjs video --task <id> [--out dir]          resume a submitted video
//   node haryai.mjs audio --model <id> --prompt "..." [--ref-audio file|url|speaker://id]... [--ref img]
//                         [--ref-video file|url] [--seconds 30] [--subtitles] [--format mp3] [--out dir]
//   node haryai.mjs audio --model <id> --separate file|url --prompt "..." [--tracks 2] [--out dir]
//   node haryai.mjs audio --model <id> --dub file|url --lang ja [--glossary "src=dst"]...
//                         [--subtitle-file https://...srt] [--enhance low|medium|high] [--out dir]
//   node haryai.mjs notes [--clear]                          what this user chose before
//   node haryai.mjs note "<text>"                            remember a choice for next time
//
// Every model, its price and what it's best for come from the catalog at run
// time (HARYAI_CATALOG_URL, default https://haryai.com/models.json); nothing
// here names a model. --dry-run prints the quote and the request and sends
// nothing. HARYAI_BASE_URL points the calls somewhere else (a local mock while
// developing). The key is HARYAI_KEY, or the file ~/.haryai/key.
//
// Notes and history live in ~/.haryai (HARYAI_HOME): notes.jsonl holds what
// the agent was told to remember about this user's choices; history.jsonl
// gets a line for every image or video made. Both stay on this computer.

import { execFileSync, spawnSync } from "node:child_process";
import { createWriteStream } from "node:fs";
import { request as httpRequest } from "node:http";
import { request as httpsRequest } from "node:https";
import { connect } from "node:net";
import { appendFile, mkdir, readFile, rm, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, extname, join } from "node:path";
import { Readable } from "node:stream";
import { pipeline } from "node:stream/promises";
import { fileURLToPath } from "node:url";

const VERSION = "0.13.0";
const CATALOG_URL = process.env.HARYAI_CATALOG_URL || "https://haryai.com/models.json";
const CLIENT = `haryai-skill/${VERSION}`;

// ---- proxy ------------------------------------------------------------------

/** The proxy the computer's own settings name (Clash, V2Ray and the like set
 *  it), when something answers there; one left behind by an app that quit is
 *  ignored. */
async function systemProxy() {
  let host, port;
  try {
    const read = (cmd, args) => execFileSync(cmd, args, { stdio: ["ignore", "pipe", "ignore"], timeout: 5000 }).toString();
    if (process.platform === "darwin") {
      const t = read("scutil", ["--proxy"]);
      const v = (k) => t.match(new RegExp(`\\b${k} : (\\S+)`))?.[1];
      if (v("HTTPSEnable") === "1") [host, port] = [v("HTTPSProxy"), v("HTTPSPort")];
    } else if (process.platform === "win32") {
      const t = read("reg", ["query", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings"]);
      const server = /ProxyEnable\s+REG_DWORD\s+0x1\b/.test(t) && t.match(/ProxyServer\s+REG_SZ\s+(\S+)/)?.[1];
      // "host:port", or one per protocol: "http=host:port;https=host:port".
      const one = server && (server.includes("=") ? server.match(/https=([^;]+)/)?.[1] : server);
      if (one) [, host, port] = one.match(/^(?:http:\/\/)?([^:/]+):(\d+)/) || [];
    }
  } catch { /* no such setting */ }
  if (!host || !port) return;
  const up = await new Promise((done) => {
    const c = connect({ host, port: Number(port), timeout: 1000 }, () => { c.destroy(); done(true); });
    c.on("error", () => done(false)).on("timeout", () => { c.destroy(); done(false); });
  });
  return up ? `http://${host}:${port}` : undefined;
}

// Node reaches the internet directly unless NODE_USE_ENV_PROXY is set when it
// starts, whatever the environment or the system says: start again with it.
// (Node before 22.21 or 24.5 doesn't know it, and still goes directly.)
if (process.env.NODE_USE_ENV_PROXY === undefined) {
  const named = process.env.HTTPS_PROXY || process.env.https_proxy;
  const proxy = named || (await systemProxy());
  if (proxy) {
    const r = spawnSync(process.execPath, [...process.execArgv, fileURLToPath(import.meta.url), ...process.argv.slice(2)], {
      stdio: "inherit", env: { ...process.env, ...(named ? {} : { HTTPS_PROXY: proxy }), NODE_USE_ENV_PROXY: "1" },
    });
    process.exit(r.status ?? 1);
  }
}

// ---- arguments ------------------------------------------------------------

const argv = process.argv.slice(2);
const cmd = argv[0];
const pos = [];
const o = { ref: [], "ref-video": [], "ref-audio": [], glossary: [] };
for (let i = 1; i < argv.length; i++) {
  const a = argv[i];
  if (["--json", "--audio", "--dry-run", "--yes", "--draft", "--last-frame", "--subtitles"].includes(a)) o[a.slice(2)] = true;
  else if (["--ref", "--ref-video", "--ref-audio", "--glossary"].includes(a)) o[a.slice(2)].push(argv[++i]);
  else if (a.startsWith("--")) o[a.slice(2)] = argv[++i];
  else pos.push(a);
}

const die = (msg) => {
  console.error(msg);
  process.exit(1);
};
const sleep = (s) => new Promise((r) => setTimeout(r, s * 1000));
const money = (n) => (n >= 1 ? `$${n.toFixed(2)}` : `$${Number(n.toPrecision(2))}`);

// ---- notes and history ----------------------------------------------------

const HOME = process.env.HARYAI_HOME || join(homedir(), ".haryai");
const NOTES = join(HOME, "notes.jsonl");
const HISTORY = join(HOME, "history.jsonl");

async function append(file, entry) {
  await mkdir(HOME, { recursive: true });
  await appendFile(file, JSON.stringify({ at: new Date().toISOString(), ...entry }) + "\n");
}

async function lines(file, last) {
  const text = await readFile(file, "utf8").catch(() => "");
  return text.split("\n").filter(Boolean).slice(-last).map((l) => JSON.parse(l));
}

async function notes() {
  if (o.clear) {
    await rm(NOTES, { force: true });
    await rm(HISTORY, { force: true });
    console.log("Notes and history cleared.");
    return;
  }
  const ns = await lines(NOTES, 50);
  const hs = await lines(HISTORY, 20);
  console.log(ns.length ? "Notes:" : "No notes yet.");
  for (const n of ns) console.log(`  ${n.at.slice(0, 10)}  ${n.note}`);
  console.log(hs.length ? "Made before (newest last):" : "Nothing made yet.");
  for (const h of hs) console.log(`  ${h.at.slice(0, 10)}  ${h.kind} ${h.model || ""} ${h.what || ""} ${h.cost != null ? money(h.cost) : ""}  "${(h.prompt || "").slice(0, 80)}"  ${(h.files || []).join(", ")}`);
}

// ---- catalog ----------------------------------------------------------------

/** The public list; with a key, the models that key may use at its own
 *  prices instead (HaryAI's /v1/models gives the same fields per model). */
async function catalog() {
  const res = await fetch(CATALOG_URL, { headers: { "User-Agent": CLIENT } }).catch((e) => die(`Can't read ${CATALOG_URL}: ${e.message}`));
  if (!res.ok) die(`Can't read ${CATALOG_URL}: HTTP ${res.status}`);
  const cat = await res.json();
  if (KEY) {
    const mine = await fetch(`${base(cat)}/v1/models`, { headers: auth() }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const cards = (mine?.data || []).filter((m) => m && typeof m.kind === "string" && m.price);
    const rank = { chat: 0, image: 1, video: 2, audio: 3 };
    if (cards.length) cat.models = cards.sort((a, b) => (rank[a.kind] ?? 3) - (rank[b.kind] ?? 3) || a.name.localeCompare(b.name));
  }
  return cat;
}

function findModel(cat, id, kind) {
  if (!id) die(`--model is required. Run: node haryai.mjs models${kind ? ` --kind ${kind}` : ""}`);
  const m = cat.models.find((x) => x.id === id);
  if (!m) die(`No model "${id}". Run: node haryai.mjs models${kind ? ` --kind ${kind}` : ""}`);
  if (kind && m.kind !== kind) die(`"${id}" is a ${m.kind} model, not ${kind}.`);
  return m;
}

/** Seed Audio's tasks, as a buyer would name them. */
const AUDIO_TASKS = { t2a: "from a prompt", reference: "with reference audio or an image", reference_video: "for a video", dubbing: "dubbing", separate: "separation" };
const perMinute = (p) => Number((p * 60).toPrecision(3));

function priceLine(m) {
  if (m.kind === "audio") return "per minute of audio made (billed by the second): " + Object.entries(m.price.perSecond).map(([t, p]) => `${AUDIO_TASKS[t] || t} $${perMinute(p)}${t === "separate" ? " per track" : ""}`).join(", ");
  if (m.kind === "chat") return `input $${m.price.input} / output $${m.price.output} per 1M tokens`;
  if (m.kind === "image") return Object.entries(m.price.perImage).map(([s, p]) => `${s} $${p}`).join(", ") + " per image" + (m.price.perReferenceImage ? `, +$${m.price.perReferenceImage} per reference image` : "");
  return Object.entries(m.price.perSecond).map(([r, p]) => `${r} $${p}`).join(", ") + " per second";
}

// ---- quotes -------------------------------------------------------------------

/** Ours and the official price for one job, in USD. */
function quote(m, q) {
  if (m.kind === "image") {
    const size = q.size || (m.sizes.includes("2K") ? "2K" : m.sizes.at(-1));
    if (!m.price.perImage[size]) die(`${m.name} sizes: ${m.sizes.join(", ")}`);
    const n = Number(q.n || 1);
    const refs = Number(q.refs || 0);
    const ours = (m.price.perImage[size] + refs * m.price.perReferenceImage) * n;
    const official = (m.officialPrice.perImage[size] + refs * m.officialPrice.perReferenceImage) * n;
    return { ours, official, what: `${n} × ${size} image${n > 1 ? "s" : ""}${refs ? `, ${refs} reference image${refs > 1 ? "s" : ""}` : ""}` };
  }
  if (m.kind === "audio") {
    const task = q.task || "t2a";
    if (m.price.perSecond[task] == null) die(`${m.name} tasks: ${Object.keys(m.price.perSecond).join(", ")}`);
    const s = Math.ceil(Number(q.seconds || 30));
    const tracks = task === "separate" ? Number(q.tracks || 2) : 1;
    return { ours: m.price.perSecond[task] * s * tracks, official: m.officialPrice.perSecond[task] * s * tracks, what: `audio ${AUDIO_TASKS[task] || task}, ${s} s${tracks > 1 ? ` × ${tracks} tracks` : ""}` };
  }
  if (m.kind === "video") {
    const res = q.resolution || (m.resolutions.includes("720p") ? "720p" : m.resolutions[0]);
    if (!m.price.perSecond[res]) die(`${m.name} resolutions: ${m.resolutions.join(", ")}`);
    const s = Number(q.seconds || 5);
    if (s < m.seconds.min || s > m.seconds.max) die(`Seconds run from ${m.seconds.min} to ${m.seconds.max}.`);
    const v = Number(q.refVideoSeconds || 0);
    if (!v) return { ours: m.price.perSecond[res] * s, official: m.officialPrice.perSecond[res] * s, what: `${s} s at ${res}` };
    // A reference video is billed too: per second on a per-second model;
    // on a token-billed one, input and output seconds at the reference-video
    // token price (https://haryai.com/docs/video.md).
    const b = m.billing;
    const tokens = b?.officialPerMillionTokens?.[res]?.withRef && b.tokensPerSecond?.[res];
    const official = tokens ? ((v + s) * b.tokensPerSecond[res] * b.officialPerMillionTokens[res].withRef) / 1e6 : m.officialPrice.perSecond[res] * (v + s);
    const share = m.price.perSecond[res] / m.officialPrice.perSecond[res];
    return { ours: official * share, official, what: `${s} s at ${res} with ${v} s of reference video` };
  }
  const i = Number(q["input-tokens"] || 0);
  const out = Number(q["output-tokens"] || 0);
  return {
    ours: (i * m.price.input + out * m.price.output) / 1e6,
    official: (i * m.officialPrice.input + out * m.officialPrice.output) / 1e6,
    what: `${i.toLocaleString("en-US")} input and ${out.toLocaleString("en-US")} output tokens`,
  };
}

function quoteLine(m, q) {
  const { ours, official, what } = quote(m, q);
  return `${m.name} (${m.id}), ${what}: about ${money(ours)} on HaryAI, ${money(official)} at the official price, ${money(official - ours)} saved (${m.discountPercent}% off).`;
}

// ---- calls --------------------------------------------------------------------

/** The key: HARYAI_KEY in the environment, else the file ~/.haryai/key
 *  (HARYAI_HOME), for agents that can't keep an environment variable. */
let KEY;
async function loadKey() {
  KEY = process.env.HARYAI_KEY || (await readFile(join(HOME, "key"), "utf8").catch(() => "")).trim();
}

function auth() {
  if (!KEY) die("No HaryAI key: HARYAI_KEY is not set and ~/.haryai/key doesn't exist. Ask the user to copy the agent prompt on https://haryai.com/en/dashboard and send it to you; it stores the key. Don't ask them to paste the key into the chat.");
  return { Authorization: `Bearer ${KEY}`, "User-Agent": CLIENT, "X-HaryAI-Client": CLIENT };
}

const MIME = { ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".gif": "image/gif", ".mp4": "video/mp4", ".mov": "video/quicktime", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4" };
const mimeOf = (f) => MIME[extname(f).toLowerCase()] || "image/png";

async function dataUrl(src) {
  if (/^(https?|data):/.test(src)) return src;
  return `data:${mimeOf(src)};base64,${(await readFile(src)).toString("base64")}`;
}

/** Shorten data URLs so a dry run prints a readable request. */
const shown = (body) => JSON.stringify(body, (k, v) => (typeof v === "string" && v.startsWith("data:") ? `${v.slice(0, 40)}…(${v.length} chars)` : v), 2);

async function errorOf(res) {
  const t = await res.text();
  try {
    const j = JSON.parse(t);
    return j.error?.message || j.message || t;
  } catch {
    return t.slice(0, 500);
  }
}

function explain(status, msg) {
  if (status === 401) return "The key was refused. Check HARYAI_KEY.";
  if ((status === 402 || status === 403) && /quota|balance/i.test(msg)) return "Balance too low. Top up on https://haryai.com/en/dashboard";
  return msg;
}

async function saveImage(item, file) {
  await mkdir(dirname(file) || ".", { recursive: true });
  if (item.b64_json) await writeFile(file, Buffer.from(item.b64_json, "base64"));
  else if (item.url) {
    const r = await fetch(item.url);
    if (!r.ok) die(`Download failed: HTTP ${r.status}`);
    await writeFile(file, Buffer.from(await r.arrayBuffer()));
  } else die(`No image in the reply: ${JSON.stringify(item).slice(0, 300)}`);
}

/** A tier and an aspect ratio as WIDTHxHEIGHT with the tier's pixel count
 *  (multiples of 16), for models whose `size` takes explicit pixels. */
const TIER_PIXELS = { "1K": 1024 * 1024, "1.5K": 1872 * 1248, "2K": 2048 * 2048, "4K": 4096 * 4096 };
/** OpenAI's own Images API (dialect "openai"): about the tier's area, no
 *  side over 3840, multiples of 16. */
const OPENAI_PIXELS = { "1K": 1024 * 1024, "2K": 2048 * 2048, "4K": 3840 * 2160 };
function openaiPixels(size, aspect) {
  const [a, b] = aspect.split(":").map(Number);
  let w = Math.sqrt(((OPENAI_PIXELS[size] || OPENAI_PIXELS["1K"]) * a) / b);
  let h = (w * b) / a;
  const over = Math.max(w, h) / 3840;
  if (over > 1) { w /= over; h /= over; }
  const r16 = (x) => Math.max(16, Math.floor(x / 16) * 16);
  return `${r16(w)}x${r16(h)}`;
}

function pixels(size, aspect) {
  const [a, b] = aspect.split(":").map(Number);
  const area = TIER_PIXELS[size];
  if (!area || !a || !b) return size;
  const h = Math.sqrt((area * b) / a);
  const r16 = (x) => Math.max(16, Math.round(x / 16) * 16);
  return `${r16((h * a) / b)}x${r16(h)}`;
}

async function image(cat) {
  const m = findModel(cat, o.model, "image");
  if (!o.prompt) die('--prompt "..." is required.');
  const size = o.size || (m.sizes.includes("2K") ? "2K" : m.sizes.at(-1));
  const aspect = o.aspect || "1:1";
  const n = Number(o.n || 1);
  const refs = await Promise.all(o.ref.map(dataUrl));
  console.log(quoteLine(m, { size, n, refs: refs.length }));

  // The model's dialect (from the catalog) decides the request's shape.
  let url;
  let init;
  let body;
  if (m.dialect === "size") {
    body = { model: m.id, prompt: o.prompt, size: o.aspect ? pixels(size, aspect) : size, n, response_format: "b64_json", ...(refs.length ? { image: refs } : {}) };
    url = `${base(cat)}/v1/images/generations`;
    init = { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  } else if (m.dialect === "openai") {
    // OpenAI's Images API: pixels and quality; references go to edits as
    // image[] files. The catalog's price is a high-quality image.
    const fields = { model: m.id, prompt: o.prompt, size: openaiPixels(size, aspect), quality: o.quality || "high", n };
    body = refs.length ? { ...fields, "image[]": o.ref } : fields;
    if (refs.length) {
      url = `${base(cat)}/v1/images/edits`;
      const form = new FormData();
      for (const [k, v] of Object.entries(fields)) form.append(k, String(v));
      for (const src of o.ref) {
        const buf = /^(https?):/.test(src) ? Buffer.from(await (await fetch(src)).arrayBuffer()) : await readFile(src);
        form.append("image[]", new Blob([buf], { type: mimeOf(src) }), src.split("/").pop());
      }
      init = { method: "POST", body: form };
    } else {
      url = `${base(cat)}/v1/images/generations`;
      init = { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(fields) };
    }
  } else if (refs.length) {
    // References go to the edits endpoint as files.
    body = { model: m.id, prompt: o.prompt, aspect_ratio: aspect, image_size: size, image: o.ref };
    url = `${base(cat)}/v1/images/edits`;
    const form = new FormData();
    form.append("model", m.id);
    form.append("prompt", o.prompt);
    form.append("aspect_ratio", aspect);
    form.append("image_size", size);
    for (const src of o.ref) {
      const buf = /^(https?):/.test(src) ? Buffer.from(await (await fetch(src)).arrayBuffer()) : await readFile(src);
      form.append("image", new Blob([buf], { type: mimeOf(src) }), src.split("/").pop());
    }
    init = { method: "POST", body: form };
  } else {
    body = { model: m.id, prompt: o.prompt, aspect_ratio: aspect, image_size: size, n: 1 };
    url = `${base(cat)}/v1/images/generations`;
    init = { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  }
  if (o["dry-run"]) {
    console.log(`dry run, nothing sent:\nPOST ${url}\n${shown(body)}`);
    return;
  }
  const out = o.out || "haryai-image.png";
  const files = [];
  // Models that take one image per request are called n times.
  const calls = m.dialect === "size" || m.dialect === "openai" ? 1 : n;
  for (let c = 0; c < calls; c++) {
    console.log("sent; an image takes from 20 seconds to a few minutes");
    const res = await fetch(url, { ...init, headers: { ...(init.headers || {}), ...auth() } });
    if (!res.ok) die(`Image failed (${res.status}): ${explain(res.status, await errorOf(res))}. A failed request isn't charged.`);
    console.log("made; downloading it");
    const reply = await res.json();
    for (const item of reply.data || []) {
      const i = files.length;
      const file = i === 0 ? out : out.replace(/(\.\w+)?$/, (ext) => `-${i + 1}${ext || ".png"}`);
      await saveImage(item, file);
      files.push(file);
    }
  }
  console.log(`saved ${files.join(", ")}`);
  const { ours, what } = quote(m, { size, n, refs: refs.length });
  await append(HISTORY, { kind: "image", model: m.id, what, cost: ours, prompt: o.prompt, files, dir: process.cwd() });
}

const base = (cat) => (process.env.HARYAI_BASE_URL || cat.apiBase).replace(/\/+$/, "");

async function getJSON(url) {
  for (let i = 0; ; i++) {
    try {
      const res = await fetch(url, { headers: auth() });
      if (res.status === 429 || res.status >= 500) throw new Error(`HTTP ${res.status}`);
      return { res, body: await res.json() };
    } catch (e) {
      if (i >= 30) throw e;
      await sleep(Math.min(5 * (i + 1), 30));
    }
  }
}

/** Draft mode, on the models whose catalog card says `draft`: `--draft`
 *  makes a 480p draft at the 480p price; `--final <draft task id>` turns a
 *  draft into the 1080p final, keeping its prompt, references, duration and
 *  ratio (https://haryai.com/docs/video.md, Draft). */
async function finalOf(cat, draftId) {
  // The draft's model and length: from this computer's history, else the
  // task, else --model / --seconds.
  const mine = (await lines(HISTORY, 500)).reverse().find((h) => h.task === draftId) || {};
  const { res, body: draft } = await getJSON(`${base(cat)}/api/v3/contents/generations/tasks/${draftId}`);
  if (!res.ok) die(`Can't read draft ${draftId} (${res.status}): ${JSON.stringify(draft)}`);
  if (draft.status !== "succeeded") die(`Draft ${draftId} is ${draft.status}; a final needs a draft that succeeded.`);
  const modelId = o.model || mine.model || (cat.models.some((x) => x.id === draft.model) ? draft.model : undefined);
  if (!modelId) die("Which model made the draft? Add --model <id>.");
  const m = findModel(cat, modelId, "video");
  if (m.draft === false) die(`${m.name} has no Draft mode.`);
  const seconds = Number(o.seconds || mine.seconds || draft.duration);
  if (!seconds) die("How long is the draft? Add --seconds <n>.");
  console.log(quoteLine(m, { seconds, resolution: "1080p" }));
  const { ours, what } = quote(m, { seconds, resolution: "1080p" });
  const body = { model: m.id, content: [{ type: "draft_task", draft_task: { id: draftId } }] };
  return { body, made: { kind: "video", model: m.id, seconds, what: `${what}, the final of draft ${draftId}`, cost: ours, prompt: mine.prompt } };
}

async function video(cat) {
  let id = o.task;
  let made = { kind: "video", task: id };
  if (!id && o.final) {
    const f = await finalOf(cat, o.final);
    made = f.made;
    id = await submit(cat, f.body);
    made.task = id;
  } else if (!id) {
    const m = findModel(cat, o.model, "video");
    if (!o.prompt) die('--prompt "..." is required.');
    const seconds = Number(o.seconds || 5);
    if (o.draft && m.draft === false) die(`${m.name} has no Draft mode; the models that do say so in: node haryai.mjs models --kind video`);
    // A draft is 480p.
    const resolution = o.draft ? "480p" : o.resolution || (m.resolutions.includes("720p") ? "720p" : m.resolutions[0]);
    const refs = { image: o.ref.length, video: o["ref-video"].length, audio: o["ref-audio"].length };
    for (const [k, n] of Object.entries(refs)) {
      const max = m.references?.[k];
      if (n && max === 0) die(`${m.name} takes no reference ${k}s${k === "image" ? ": give the image with --first (and a second with --last)" : ""}.`);
      if (n && max !== undefined && n > max) die(`${m.name} takes up to ${max} reference ${k}${max === 1 ? "" : "s"}.`);
    }
    // A model on the gateway's compatibility layer (nativeApi) has no return_last_frame.
    if (o["last-frame"] && m.nativeApi) die(`${m.name} doesn't return its last frame: drop --last-frame.`);
    if ((o.first || o.last) && (refs.image || refs.video || refs.audio)) die("Use either --first/--last or references (--ref, --ref-video, --ref-audio) in one video, not both.");
    const refVideoSeconds = refs.video ? await mediaSeconds(o["ref-video"], m) : 0;
    console.log(quoteLine(m, { seconds, resolution, refVideoSeconds }));
    const { ours, what } = quote(m, { seconds, resolution, refVideoSeconds });
    made = { kind: "video", model: m.id, seconds, what, cost: ours, prompt: o.prompt };
    made.api = apiOf(m);
    let body;
    if (made.api === "dashscope") {
      // Alibaba's own format (HappyWan): media in input, settings in parameters.
      const media = [];
      if (o.first) media.push({ type: "first_frame", url: await dataUrl(o.first) });
      if (o.last) media.push({ type: "last_frame", url: await dataUrl(o.last) });
      for (const r of o.ref) media.push({ type: "reference_image", url: await dataUrl(r) });
      for (const r of o["ref-video"]) media.push({ type: "reference_video", url: await dataUrl(r) });
      for (const r of o["ref-audio"]) media.push({ type: "reference_audio", url: await dataUrl(r) });
      const frames = o.first || o.last;
      body = {
        model: m.id,
        input: { prompt: o.prompt, ...(media.length ? { media } : {}) },
        parameters: { duration: seconds, resolution: resolution.toUpperCase(), ratio: frames ? "adaptive" : o.ratio || "16:9", audio: !!o.audio },
      };
    } else {
      const content = [{ type: "text", text: o.prompt }];
      if (o.first) content.push({ type: "image_url", image_url: { url: await dataUrl(o.first) }, role: "first_frame" });
      if (o.last) content.push({ type: "image_url", image_url: { url: await dataUrl(o.last) }, role: "last_frame" });
      for (const r of o.ref) content.push({ type: "image_url", image_url: { url: await dataUrl(r) }, role: "reference_image" });
      for (const r of o["ref-video"]) content.push({ type: "video_url", video_url: { url: await dataUrl(r) }, role: "reference_video" });
      for (const r of o["ref-audio"]) content.push({ type: "audio_url", audio_url: { url: await dataUrl(r) }, role: "reference_audio" });
      // Always send the duration: without it the longest clip is held from the balance.
      body = { model: m.id, content, duration: seconds, resolution, ratio: o.ratio || "16:9", generate_audio: m.audio === "always" || !!o.audio, ...(o.draft ? { draft: true } : {}), ...(o["last-frame"] ? { return_last_frame: true } : {}) };
    }
    if (o.draft) made.what += ", a draft";
    id = await submit(cat, body, made.api);
    made.task = id;
  }
  // A resumed task: its API from this computer's history, else ModelArk's.
  if (o.task) made.api = ((await lines(HISTORY, 500)).reverse().find((h) => h.task === o.task) || {}).api || "ark";
  if (!id) return;
  let task;
  for (;;) {
    const dashscope = made.api === "dashscope";
    const { res, body } = await getJSON(dashscope ? `${base(cat)}/api/v1/tasks/${id}` : `${base(cat)}/api/v3/contents/generations/tasks/${id}`);
    if (!res.ok) die(`Query failed (${res.status}): ${JSON.stringify(body)}`);
    task = dashscope ? fromDashScope(body) : body;
    if (task.status === "succeeded" || task.status === "failed") break;
    process.stdout.write(`${task.status} `);
    await sleep(Number(process.env.HARYAI_POLL_SECONDS || 10));
  }
  console.log(task.status);
  if (task.status === "failed") die(`failed: ${JSON.stringify(task.error)}. Failed tasks are refunded in full; change the prompt or the image and try again.`);
  const dir = o.out || "haryai-out";
  await mkdir(dir, { recursive: true });
  const file = join(dir, `${id}.mp4`);
  for (let i = 0; ; i++) {
    try {
      const v = await fetch(task.content.video_url);
      if (!v.ok) throw new Error(`HTTP ${v.status}`);
      await pipeline(Readable.fromWeb(v.body), createWriteStream(file));
      break;
    } catch (e) {
      if (i >= 4) die(`Download failed: ${e.message}. The link lasts 24 hours; run: node haryai.mjs video --task ${id}`);
      await sleep(5);
    }
  }
  console.log(`saved ${file}`);
  console.log(`link, for 24 hours: ${task.content.video_url}`);
  const files = [file];
  if (task.content.last_frame_url) {
    const last = join(dir, `${id}-last.png`);
    const r = await fetch(task.content.last_frame_url);
    if (r.ok) {
      await writeFile(last, Buffer.from(await r.arrayBuffer()));
      files.push(last);
      console.log(`saved ${last} (the last frame: --first ${last} starts the next clip here)`);
    }
  }
  if (o.draft) console.log(`This is a 480p draft. For its 1080p final: node haryai.mjs video --final ${id}`);
  await append(HISTORY, { ...made, files, dir: process.cwd() });
}

/** Seconds of the reference videos, for the quote: ffprobe when it's
 *  installed, else the model's limit (the most it can cost). */
async function mediaSeconds(srcs, m) {
  let total = 0;
  for (const src of srcs) {
    try {
      const out = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], { encoding: "utf8" });
      total += Number(out.trim()) || 0;
    } catch {
      const max = m.references?.seconds || 0;
      console.log(`(no ffprobe to measure ${src}: quoting ${max} s of reference video, the most ${m.name} takes)`);
      return max;
    }
  }
  return Math.ceil(total);
}

/** How a video model is called: its catalog card's `api`, ModelArk's by default. */
const apiOf = (m) => m.api || "ark";

/** A DashScope task (HappyWan) in ModelArk's shape. */
function fromDashScope(d) {
  const t = d.output || {};
  if (t.task_status === "SUCCEEDED") return { status: "succeeded", content: { video_url: t.video_url } };
  if (["FAILED", "CANCELED", "UNKNOWN"].includes(t.task_status)) return { status: "failed", error: { code: t.code, message: t.message || t.task_status } };
  return { status: (t.task_status || "running").toLowerCase() };
}

/** Submits a video task and returns its id (nothing with --dry-run). */
async function submit(cat, body, api = "ark") {
  const dashscope = api === "dashscope";
  const url = dashscope ? `${base(cat)}/api/v1/services/aigc/video-generation/video-synthesis` : `${base(cat)}/api/v3/contents/generations/tasks`;
  if (o["dry-run"]) {
    console.log(`dry run, nothing sent:\nPOST ${url}\n${shown(body)}`);
    return undefined;
  }
  const headers = { ...auth(), "Content-Type": "application/json", ...(dashscope ? { "X-DashScope-Async": "enable" } : {}) };
  const res = await fetch(url, { method: "POST", headers, body: JSON.stringify(body) });
  if (!res.ok) die(`Submit failed (${res.status}): ${explain(res.status, await errorOf(res))}`);
  const reply = await res.json();
  const id = dashscope ? reply.output?.task_id : reply.id;
  if (!id) die("Submit returned no task id.");
  console.log(`task ${id} submitted. If this stops, resume with: node haryai.mjs video --task ${id}`);
  return id;
}

// ---- audio --------------------------------------------------------------------

/** Seconds of one audio or video file (path or URL) by ffprobe, or null
 *  when ffprobe isn't installed or can't read it. */
function probeSeconds(src) {
  try {
    const out = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], { encoding: "utf8" });
    return Number(out.trim()) || null;
  } catch {
    return null;
  }
}

/** A reference for Seed Audio: URLs, data URLs and preset voices
 *  (speaker://<voice id>) as they are, a local file as a data URL. Audio
 *  must be wav or mp3. */
async function audioRef(src, kind) {
  if (/^(https?|data|speaker):/.test(src)) return src;
  if (kind === "audio" && !/\.(mp3|wav)$/i.test(src)) die(`${src}: reference audio must be wav or mp3. Convert it first, e.g. ffmpeg -i "${src}" out.mp3`);
  return dataUrl(src);
}

/** POSTs and waits however long the answer takes: Seed Audio answers in the
 *  same request, a dubbing about as long as its video. fetch would give up
 *  after five minutes without a reply. */
function postLong(url, headers, body) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const req = (u.protocol === "http:" ? httpRequest : httpsRequest)(u, { method: "POST", headers: { ...headers, "Content-Length": Buffer.byteLength(body) } }, (res) => {
      const chunks = [];
      res.on("data", (c) => chunks.push(c));
      res.on("end", () => resolve({ status: res.statusCode, text: Buffer.concat(chunks).toString("utf8") }));
      res.on("error", reject);
    });
    req.setTimeout(20 * 60 * 1000, () => req.destroy(new Error("no answer in 20 minutes")));
    // Whether the request got out: a connection that fails before that sent nothing.
    let sent = false;
    req.on("finish", () => (sent = true));
    req.on("error", (e) => reject(Object.assign(e, { sent })));
    req.end(body);
  });
}

async function download(url, file) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url);
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      await pipeline(Readable.fromWeb(r.body), createWriteStream(file));
      return;
    } catch (e) {
      if (i >= 4) die(`Download of ${file} failed: ${e.message}. The link (${url}) lasts 24 hours.`);
      await sleep(5);
    }
  }
}

/** Seed Audio: one request does one task, chosen by what it's given.
 *  --dub: dubbing; --separate: track separation; --ref-video: audio for a
 *  video; --ref-audio or --ref (an image): audio with references; else from
 *  the prompt alone. */
async function audio(cat) {
  const m = findModel(cat, o.model, "audio");
  const task = o.dub ? "dubbing" : o.separate ? "separate" : o["ref-video"].length ? "reference_video" : o["ref-audio"].length || o.ref.length ? "reference" : "t2a";
  if (o.dub && o.separate) die("Use --dub or --separate, not both.");
  if ((o.dub || o.separate) && (o.ref.length || o["ref-audio"].length || o["ref-video"].length)) die("Dubbing and separation take no references.");
  if (task === "dubbing" ? o.prompt : !o.prompt) die(task === "dubbing" ? "Dubbing takes no prompt: the video's own speech is translated (--lang)." : '--prompt "..." is required.');
  const max = m.references || {};
  if (o["ref-audio"].length > (max.audio ?? 6)) die(`${m.name} takes up to ${max.audio ?? 6} reference audio clips.`);
  if (o["ref-video"].length > 1 || o.ref.length > 1) die(`${m.name} takes one reference video or one image.`);
  if (o.ref.length && (o["ref-audio"].length || o["ref-video"].length)) die("An image can't go with reference audio or a video; use one or the other.");
  const tuned = o.speed || o.volume || o.pitch;
  if (tuned && (task === "dubbing" || task === "separate")) die("--speed, --volume and --pitch don't apply to dubbing or separation.");

  const content = [];
  if (o.prompt) content.push({ type: "text", text: o.prompt });
  for (const r of o["ref-audio"]) content.push({ type: "audio_url", audio_url: { url: await audioRef(r, "audio") }, role: "reference_audio" });
  for (const r of o.ref) content.push({ type: "image_url", image_url: { url: await audioRef(r, "image") }, role: "reference_image" });
  for (const r of o["ref-video"]) content.push({ type: "video_url", video_url: { url: await audioRef(r, "video") }, role: "reference_video" });
  if (o.separate) content.push({ type: "audio_url", audio_url: { url: await audioRef(o.separate, "audio") }, role: "separate_audio" });
  if (o.dub) content.push({ type: "video_url", video_url: { url: await audioRef(o.dub, "video") }, role: "dubbing_video" });

  const body = { model: m.id, content, output_format: o.format || "mp3" };
  const include = [];
  if (task === "reference_video" || task === "dubbing") include.push("video_url");
  if (task === "dubbing" && !o["subtitle-file"]) include.push("subtitles.srt", "subtitles_source.srt");
  else if (o.subtitles && task !== "dubbing") include.push("subtitles.srt");
  if (include.length) body.include = include;
  if (tuned || o["sample-rate"]) {
    body.audio_config = {};
    if (o["sample-rate"]) body.audio_config.sample_rate = Number(o["sample-rate"]);
    if (o.speed) body.audio_config.speech_rate = Number(o.speed);
    if (o.volume) body.audio_config.loudness_rate = Number(o.volume);
    if (o.pitch) body.audio_config.pitch_rate = Number(o.pitch);
  }
  if (task === "dubbing") {
    if (!o.lang) die("--lang is required for dubbing (the language to dub into, e.g. en, ja, es-MX; see references/audio.md).");
    body.dubbing_config = { target_language: o.lang };
    if (o.enhance) body.dubbing_config.dialogue_enhancement = o.enhance;
    if (o["subtitle-file"]) {
      if (!/^https:/.test(o["subtitle-file"])) die("--subtitle-file must be a public https URL of an SRT file.");
      if (o.glossary.length) die("--subtitle-file and --glossary can't go together: the subtitle file is already the translation.");
      body.dubbing_config.custom_subtitle = { format: "srt", url: o["subtitle-file"] };
    }
    if (o.glossary.length)
      body.dubbing_config.glossaries = o.glossary.map((g) => {
        const [source, target] = g.split("=");
        return target ? { source: source.trim(), target: target.trim() } : { source: source.trim() };
      });
  }
  const size = JSON.stringify(body).length;
  if (size > 60e6) die(`The request is ${Math.round(size / 1e6)} MB; the limit is 60 MB. Pass large files as https URLs.`);

  // How long the result will be, for the quote: a video's or a recording's
  // own length, else --seconds, else the prompt's last timing mark.
  const media = o.dub || o["ref-video"][0] || o.separate;
  let seconds = Number(o.seconds) || (media && probeSeconds(media));
  if (!seconds) {
    const marks = [...(o.prompt || "").matchAll(/\[\s*[\d.]+\s*s?\s*:\s*([\d.]+)\s*s?\s*\]/g)].map((x) => Number(x[1]));
    seconds = marks.length ? Math.max(...marks) : 30;
    if (!marks.length) console.log(`(quoting ${seconds} s: ${media ? "no ffprobe to measure the file" : "the prompt sets the length"}; give --seconds for a closer quote)`);
  }
  const q = { task, seconds, tracks: o.tracks };
  console.log(quoteLine(m, q));
  const url = `${base(cat)}/api/v3/contents/generations`;
  if (o["dry-run"]) {
    console.log(`dry run, nothing sent:\nPOST ${url}\n${shown(body)}`);
    return;
  }
  console.log(`sent; it answers in ten seconds to a few minutes${task === "dubbing" ? " (a dubbing takes about as long as the video)" : ""}. Don't send it again while it runs: each request is charged.`);
  let res;
  try {
    res = await postLong(url, { ...auth(), "Content-Type": "application/json" }, JSON.stringify(body));
  } catch (e) {
    if (!e.sent) die(`Couldn't reach HaryAI (${e.message}). Nothing was sent; try again.`);
    die(`The connection dropped (${e.message}). The request may still have finished and been charged, and its result can't be fetched again; check the usage on https://haryai.com/en/dashboard before sending it again.`);
  }
  // A long request is kept open with spaces before the JSON; an error can
  // still arrive after a 200, so read the body either way.
  let reply;
  try {
    reply = JSON.parse(res.text.trim());
  } catch {
    die(`Audio failed (${res.status}): ${res.text.trim().slice(0, 300)}`);
  }
  if (res.status >= 400 || reply.error) die(`Audio failed (${res.status}): ${explain(res.status, reply.error?.message || JSON.stringify(reply.error || reply)).replace(/\.$/, "")}. A failed request isn't charged.`);

  const dir = o.out || "haryai-out";
  await mkdir(dir, { recursive: true });
  const id = reply.id || `audio-${Date.now()}`;
  const ext = body.output_format === "ogg_opus" ? "ogg" : body.output_format;
  const files = [];
  const save = async (u, name) => {
    if (!u) return;
    const file = join(dir, name);
    await download(u, file);
    files.push(file);
  };
  const audios = reply.content?.audios || [];
  for (const [i, a] of audios.entries()) await save(a.url, audios.length > 1 ? `${id}-${i + 1}${a.type ? `-${a.type}` : ""}.${ext}` : `${id}.${ext}`);
  const v = reply.content?.video_url;
  await save(typeof v === "string" ? v : v?.url, `${id}.mp4`);
  for (const sub of reply.content?.subtitles || []) await save(sub.url, `${id}.${sub.format || "srt"}`);
  for (const sub of reply.content?.subtitles_source || []) await save(sub.url, `${id}-source.${sub.format || "srt"}`);
  if (!files.length) die(`No audio in the reply: ${JSON.stringify(reply).slice(0, 300)}`);
  for (const [i, a] of audios.entries()) if (a.description) console.log(`track ${i + 1}: ${a.type || ""} ${a.description}`);
  console.log(`saved ${files.join(", ")}`);
  // Billed: the seconds generated (a separation counts every track),
  // rounded up, at this key's price for the task.
  const billed = Math.ceil((reply.usage?.duration_ms || 0) / 1000);
  const cost = billed * m.price.perSecond[task];
  console.log(`${billed} s of audio billed: ${money(cost)}`);
  await append(HISTORY, { kind: "audio", model: m.id, task, seconds: billed, what: `audio ${AUDIO_TASKS[task]}, ${billed} s`, cost, prompt: o.prompt || `dub into ${o.lang}`, files, dir: process.cwd() });
}

// ---- main ---------------------------------------------------------------------

if (cmd === "notes") {
  await notes();
  process.exit(0);
}
if (cmd === "note") {
  if (!pos[0]) die('Usage: node haryai.mjs note "<what to remember>"');
  await append(NOTES, { note: pos.join(" ") });
  console.log("Noted.");
  process.exit(0);
}

await loadKey();
const cat = await catalog();
if (cmd === "models") {
  const ms = cat.models.filter((m) => !o.kind || m.kind === o.kind);
  if (o.json) console.log(JSON.stringify(ms, null, 2));
  else
    for (const m of ms)
      console.log(`${m.kind}  ${m.id}  ${m.name}, ${m.discountPercent}% off the official price\n  best for: ${m.bestFor}${m.note ? `\n  note: ${m.note}` : ""}\n  price: ${priceLine(m)}${m.sizes ? `\n  sizes: ${m.sizes.join(", ")}` : ""}${m.resolutions ? `\n  resolutions: ${m.resolutions.join(", ")}, ${m.seconds.min}-${m.seconds.max} s${m.draft ? ", Draft mode (--draft)" : ""}` : ""}${m.kind === "audio" ? `\n  up to ${Math.round((m.seconds?.max || 360) / 60)} minutes a request; references: up to ${m.references?.audio ?? 6} audio clips, or one image, or one video` : ""}`);
} else if (cmd === "quote") {
  const kind = pos[0];
  console.log(quoteLine(findModel(cat, o.model, kind), o));
} else if (cmd === "image") await image(cat);
else if (cmd === "video") await video(cat);
else if (cmd === "audio") await audio(cat);
else die("Commands: models, quote, image, video, audio, notes, note. See the top of this file.");
