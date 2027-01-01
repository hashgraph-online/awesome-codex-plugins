import { createServer } from "node:http";
import { execFile } from "node:child_process";
import { mkdtempSync, mkdirSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const CLI = join(dirname(fileURLToPath(import.meta.url)), "..", "foundation.mjs");

// routes: path -> string | { status, headers, body } | (req, origin) => same
export async function serve(routes) {
  const hits = [];
  const server = createServer((req, res) => {
    hits.push(`${req.method} ${req.url}`);
    const origin = `http://${req.headers.host}`;
    let r = routes[req.url] ?? routes["*"] ?? { status: 404, body: "<h1>Not found</h1>" };
    if (typeof r === "function") r = r(req, origin);
    if (typeof r === "string") r = { body: r };
    const type = /\.xml$/.test(req.url) ? "application/xml" : /\.txt$/.test(req.url) ? "text/plain" : "text/html; charset=utf-8";
    res.writeHead(r.status ?? 200, { "content-type": type, ...r.headers });
    res.end(req.method === "HEAD" ? undefined : (r.body ?? "").replaceAll("{{origin}}", origin));
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  const origin = `http://127.0.0.1:${server.address().port}`;
  return { origin, hits, close: () => new Promise((ok) => { server.closeAllConnections(); server.close(ok); }) };
}

export function tree(files) {
  const dir = mkdtempSync(join(tmpdir(), "owf-"));
  for (const [path, body] of Object.entries(files)) {
    mkdirSync(dirname(join(dir, path)), { recursive: true });
    writeFileSync(join(dir, path), body);
  }
  return dir;
}

export function cli(...args) {
  return new Promise((ok) => execFile(process.execPath, [CLI, ...args], { env: { ...process.env, GITHUB_STEP_SUMMARY: "", GITHUB_OUTPUT: "" } },
    (err, stdout, stderr) => ok({ code: err ? err.code : 0, stdout, stderr })));
}

const words = "Our workshop repairs acoustic guitars for working players, with a written estimate before any work begins and photographs of every stage. ".repeat(3);

export function page({ path = "/", title = "Guitar repair in Ohio", description = "Acoustic guitar repair with a written estimate.", head = "", body = "", lang = ' lang="en"', canonical } = {}) {
  return `<!doctype html><html${lang}><head><meta charset="utf-8"><title>${title}</title>
<meta name="description" content="${description}"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="canonical" href="${canonical ?? `{{origin}}${path}`}">
<meta property="og:title" content="${title}"><meta property="og:description" content="${description}">
<meta property="og:url" content="{{origin}}${path}"><meta property="og:image" content="{{origin}}/og.png">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Organization","name":"Fret House","url":"{{origin}}/"}</script>
${head}</head><body><a href="#main">Skip to content</a><header><nav><a href="/">Home</a> <a href="/about">About</a></nav></header>
<main id="main"><h1>${title}</h1><p>${words}</p>${body}</main></body></html>`;
}

const HEADERS = {
  "content-security-policy": "default-src 'self'; frame-ancestors 'none'", "x-content-type-options": "nosniff",
  "referrer-policy": "strict-origin-when-cross-origin", "content-encoding": "identity",
};

export function healthy(overrides = {}) {
  const h = (body) => ({ body, headers: HEADERS });
  return {
    "/": h(page()),
    "/about": h(page({ path: "/about", title: "About Fret House", description: "Who runs the workshop." })),
    "/robots.txt": "User-agent: *\nAllow: /\nSitemap: {{origin}}/sitemap.xml\n",
    "/sitemap.xml": `<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{{origin}}/</loc></url><url><loc>{{origin}}/about</loc></url></urlset>`,
    "/og.png": { headers: { "content-type": "image/png" }, body: "png" },
    ...overrides,
  };
}
