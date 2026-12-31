import { existsSync, readFileSync, readdirSync, realpathSync, statSync } from "node:fs";
import { isAbsolute, join, relative, sep } from "node:path";
import { gunzipSync } from "node:zlib";
import { parseHtml, all, rawText, squash } from "./html.mjs";
import { parseRobots, isAllowed } from "./robots.mjs";

export const AGENT = "OpenWebFoundation";
const UA = `Mozilla/5.0 (compatible; ${AGENT}/1.0; +https://github.com/JasonColapietro/open-geo)`;
const MAX_BYTES = 5_000_000;
const RISKY = /(log-?out|sign-?out|unsubscribe|delete|remove|add-to-cart|\/cdn-cgi\/)/i;
const NOT_PAGE = /\.(?!html?$|php$|aspx?$)[a-z0-9]{2,5}$/i;
export const isLocal = (host) => /^(localhost|127\.|\[::1\]|0\.0\.0\.0)|\.(localhost|test|invalid)$/.test(host);

async function readBody(res) {
  const chunks = [];
  let size = 0;
  if (res.body) for await (const c of res.body) {
    chunks.push(c);
    if ((size += c.length) > MAX_BYTES) break;
  }
  return Buffer.concat(chunks);
}

export function httpTransport() {
  return async (url, { method = "GET", follow = true } = {}) => {
    const hops = [];
    let at = url;
    for (;;) {
      const res = await fetch(at, { method, redirect: "manual", signal: AbortSignal.timeout(15000), headers: { "user-agent": UA, accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" } });
      const next = res.status >= 300 && res.status < 400 && res.headers.get("location");
      if (next && follow && hops.length < 10) {
        await res.body?.cancel();
        hops.push({ url: at, status: res.status });
        at = new URL(next, at).href;
        // Public scans never get steered onto a private host by a redirect.
        if (!/^https?:$/.test(new URL(at).protocol) || (isLocal(new URL(at).hostname) && !isLocal(new URL(url).hostname))) throw new Error(`refused redirect to ${at}`);
        continue;
      }
      let body = Buffer.alloc(0);
      if (method === "HEAD") await res.body?.cancel(); else body = await readBody(res);
      return { url: at, status: res.status, headers: res.headers, hops, body };
    }
  };
}

export function dirFiles(dir) {
  const out = [];
  (function rec(d, rel) {
    for (const e of readdirSync(d, { withFileTypes: true })) {
      if (e.name === "node_modules" || e.name === ".git") continue;
      if (e.isDirectory()) rec(join(d, e.name), `${rel}${e.name}/`);
      else if (e.isFile()) out.push(rel + e.name);
    }
  })(dir, "/");
  return out.sort();
}

const TYPES = { html: "text/html", htm: "text/html", xml: "application/xml", txt: "text/plain", png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", webp: "image/webp", avif: "image/avif", gif: "image/gif", svg: "image/svg+xml" };
export function dirTransport(dir) {
  const root = realpathSync(dir);
  return async (url) => {
    const path = decodeURIComponent(new URL(url).pathname);
    const base = join(root, path);
    let found, requested;
    for (const candidate of [base, `${base}.html`, join(base, "index.html")]) {
      if (candidate !== root && !candidate.startsWith(root + sep)) continue;
      if (!existsSync(candidate)) continue;
      const resolved = realpathSync(candidate);
      const rel = relative(root, resolved);
      if (isAbsolute(rel) || rel === ".." || rel.startsWith(".." + sep)) continue;
      if (statSync(resolved).isFile()) {
        found = resolved;
        requested = candidate;
        break;
      }
    }
    const type = found ? TYPES[found.split(".").pop().toLowerCase()] ?? "application/octet-stream" : "text/plain";
    const at = requested?.endsWith(`${sep}index.html`) && !path.endsWith("/") && !path.endsWith("index.html") ? `${url}/` : url;
    return { url: at, status: found ? 200 : 404, headers: new Headers({ "content-type": type }), hops: [], body: found ? readFileSync(found) : Buffer.alloc(0) };
  };
}

const attrsOf = (doc, tag) => all(doc, tag).map((n) => n.attrs);
export function readPage(res) {
  const html = res.body.toString("utf8");
  const doc = parseHtml(html);
  const metas = attrsOf(doc, "meta");
  const meta = (name) => metas.find((m) => (m.name ?? m.property)?.toLowerCase() === name)?.content?.trim() ?? "";
  const links = attrsOf(doc, "link");
  const rel = (r) => links.filter((l) => (l.rel ?? "").toLowerCase().split(/\s+/).includes(r));
  const base = URL.parse(attrsOf(doc, "base")[0]?.href ?? "", res.url)?.href ?? res.url;
  const jsonld = all(doc, "script").filter((s) => /^application\/ld\+json/i.test(s.attrs.type ?? "")).map((s) => {
    try { return { data: JSON.parse(rawText(s)) }; } catch (e) { return { error: e.message }; }
  });
  const nodes = [];
  (function flat(v) {
    if (Array.isArray(v)) v.forEach(flat);
    else if (v && typeof v === "object") { if (v["@type"]) nodes.push(v); Object.values(v).forEach(flat); }
  })(jsonld.map((j) => j.data));
  const robots = `${metas.filter((m) => /^(robots|googlebot)$/i.test(m.name ?? "")).map((m) => m.content).join(",")}`;
  return {
    url: res.url, status: res.status, headers: res.headers, hops: res.hops, html, doc, meta, rel, jsonld, nodes, base,
    title: squash(all(doc, "head").flatMap((h) => all(h, "title")).concat(all(doc, "title").filter((t) => t.parent.tag !== "svg")).map(rawText)[0] ?? ""),
    canonicals: rel("canonical").map((l) => l.href ?? ""),
    metaNoindex: /\b(noindex|none)\b/i.test(robots),
    headerNoindex: /\b(noindex|none)\b/i.test(res.headers.get("x-robots-tag") ?? ""),
    anchors: all(doc, "a").filter((a) => a.attrs.href !== undefined),
  };
}

const locs = (xml) => [...xml.matchAll(/<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]]+?)\s*(?:\]\]>)?\s*<\/loc>/gi)].map((m) => m[1].replaceAll("&amp;", "&"));
const isHtml = (r) => /html/i.test(r.headers.get("content-type") ?? "");
const strip = (u) => { const x = new URL(u); x.hash = ""; return x.href; };

async function pool(items, n, fn) {
  const queue = [...items];
  await Promise.all(Array.from({ length: n }, async () => { while (queue.length) await fn(queue.shift()); }));
}

export async function collect({ url, dir, origin: declared, maxPages, maxLinks = 150 }) {
  const live = !dir;
  const get = live ? httpTransport() : dirTransport(dir);
  const safe = async (u, o) => { try { return await get(u, o); } catch (e) { return { url: u, status: 0, error: e.message, headers: new Headers(), hops: [], body: Buffer.alloc(0) }; } };

  const start = live ? url : "http://build.invalid/";
  const first = await safe(start);
  if (first.status === 0) throw new Error(`could not fetch ${start}: ${first.error}`);
  const files = live ? [] : dirFiles(dir);
  if (!live && !files.some((f) => /\.html?$/i.test(f))) throw new Error(`could not fetch pages: no HTML files in ${dir}`);
  const origin = new URL(first.url).origin;
  const home = readPage(first);

  // Preview and local builds usually declare production URLs. Judge them against that origin.
  const robotsRes = await safe(`${origin}/robots.txt`);
  const robotsOk = robotsRes.status === 200 && !isHtml(robotsRes);
  const robots = parseRobots(robotsOk ? robotsRes.body.toString("utf8") : "");
  const host = new URL(origin).hostname;
  const hosted = /\.(vercel\.app|netlify\.app|pages\.dev|onrender\.com|fly\.dev)$/.test(host);
  const preview = isLocal(host) || hosted;
  const guess = [home.canonicals[0], robots.sitemaps[0]].map((u) => URL.parse(u ?? "")?.origin).find((o) => o && o !== "null");
  const prod = declared ? new URL(declared).origin : preview && guess ? guess : origin;
  const local = (href, base) => {
    const u = URL.parse(href, base);
    if (!u || !/^https?:$/.test(u.protocol)) return null;
    return strip(u.origin === prod ? origin + u.pathname + u.search : u.href);
  };
  const inside = (u) => u && new URL(u).origin === origin;
  const crawlable = (u) => inside(u) && !RISKY.test(u) && isAllowed(robots, AGENT, new URL(u).pathname + new URL(u).search);

  // Sitemaps, following one level of index files.
  const sitemap = { found: false, urls: [], sources: [] };
  const queue = robots.sitemaps.length ? robots.sitemaps.map((s) => local(s, `${origin}/`)).filter(inside) : [`${origin}/sitemap.xml`, `${origin}/sitemap-index.xml`, `${origin}/sitemap_index.xml`];
  for (let i = 0; i < queue.length && i < 12; i++) {
    const r = await safe(queue[i]);
    if (r.status !== 200) continue;
    let xml = r.body;
    if (xml[0] === 0x1f && xml[1] === 0x8b) try { xml = gunzipSync(xml, { maxOutputLength: MAX_BYTES * 4 }); } catch { continue; }
    xml = xml.toString("utf8");
    if (!/<(urlset|sitemapindex)\b/i.test(xml)) continue;
    sitemap.found = true;
    sitemap.sources.push(queue[i]);
    if (/<sitemapindex\b/i.test(xml)) queue.push(...locs(xml).map((l) => local(l, origin)).filter((u) => inside(u) && !queue.includes(u)));
    else sitemap.urls.push(...locs(xml));
  }

  // Crawl breadth-first, preferring route patterns not sampled yet.
  const pages = [];
  const seen = new Map([[strip(start), first], [strip(first.url), { ...first, hops: [] }]]);
  const linkedFrom = new Map();
  const pending = [];
  const patterns = new Map();
  const pattern = (u) => new URL(u).pathname.split("/").filter(Boolean).slice(0, -1).join("/") || "/";
  const add = (u) => { if (crawlable(u) && !new URL(u).search && !NOT_PAGE.test(new URL(u).pathname) && !seen.has(u) && !pending.includes(u)) pending.push(u); };
  const taken = new Set();
  const take = (p) => {
    const key = p.url.replace(/\/$/, "");
    if (taken.has(key)) return;
    taken.add(key);
    pages.push(p);
    for (const a of p.anchors) {
      const u = local(a.attrs.href, p.base);
      if (!inside(u) || !crawlable(u)) continue;
      if (!linkedFrom.has(u)) linkedFrom.set(u, p.url);
      add(u);
    }
  };
  if (isHtml(first)) take(home);
  for (const f of files) if (/\.html?$/i.test(f) && !/^\/(404|500)(\/index)?\.html?$/i.test(f)) add(origin + encodeURI(f.replace(/index\.html?$/i, "").replace(/\.html?$/i, "")));
  for (const u of sitemap.urls) add(local(u, origin));
  while (pending.length && pages.length < maxPages) {
    pending.sort((a, b) => (patterns.get(pattern(a)) ?? 0) - (patterns.get(pattern(b)) ?? 0));
    const batch = pending.splice(0, Math.min(4, maxPages - pages.length));
    const got = await Promise.all(batch.map(async (u) => [u, await safe(u)]));
    for (const [u, r] of got) {
      patterns.set(pattern(u), (patterns.get(pattern(u)) ?? 0) + 1);
      seen.set(u, r);
      const final = strip(r.url);
      if (!inside(final) || (final !== u && seen.has(final)) || !isHtml(r)) continue;
      seen.set(final, r);
      if (r.status === 200) take(readPage(r));
    }
  }

  // Verify remaining internal links and sitemap entries without downloading them.
  const targets = [...new Set([...linkedFrom.keys(), ...sitemap.urls.map((u) => local(u, origin)).filter(crawlable)])].filter((u) => !seen.has(u) && !new URL(u).search);
  await pool(targets.slice(0, maxLinks), 4, async (u) => {
    let r = await safe(u, { method: "HEAD" });
    if ([0, 403, 404, 405, 501].includes(r.status)) r = await safe(u);
    seen.set(u, r);
  });

  const probe = await safe(`${origin}/open-web-foundation-missing-page-7f3a`);
  const image = local(home.meta("og:image"), home.base);
  const imageRes = image ? await safe(image) : null;
  let plain = null;
  if (live && origin.startsWith("https:")) plain = await safe(`http://${new URL(origin).host}/`, { follow: false });
  const assets = [];
  if (live) {
    const hashed = [...new Set([...all(home.doc, "script").map((s) => s.attrs.src), ...home.rel("stylesheet").map((l) => l.href)].filter(Boolean).map((h) => local(h, home.base)).filter(inside))].filter((u) => /[._-](?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{8,}\.(js|css)$/.test(new URL(u).pathname));
    for (const u of hashed.slice(0, 3)) assets.push(await safe(u, { method: "HEAD" }));
  }
  return { live, origin, prod, preview, hosted, home, pages, robots, robotsOk, sitemap, seen, linkedFrom, probe, has404: files.some((f) => /^\/404(\/index)?\.html?$/i.test(f)), image, imageRes, plain, assets, local, skippedLinks: Math.max(0, targets.length - maxLinks) };
}
