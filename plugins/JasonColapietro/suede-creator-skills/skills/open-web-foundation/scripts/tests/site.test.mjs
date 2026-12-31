import test from "node:test";
import assert from "node:assert/strict";
import { scan } from "../lib/scan.mjs";
import { serve, healthy, page, tree } from "./helpers.mjs";

async function run(routes, opts = {}) {
  const s = await serve(routes);
  try {
    const report = await scan({ url: `${s.origin}/`, ...opts });
    return { report, hits: s.hits, origin: s.origin, get: (id) => report.results.find((r) => r.id === id) };
  } finally { await s.close(); }
}
const status = (r, id) => `${id}=${r.get(id)?.status}`;

test("a healthy site has no failed checks", async () => {
  const r = await run(healthy());
  assert.deepEqual(r.report.results.filter((x) => x.status === "fail").map((x) => `${x.id}: ${x.evidence}`), []);
  assert.equal(r.report.pages.length, 2);
});

// [name, route overrides, checks that must fail]
const cases = [
  ["noindex home", { "/": page({ head: '<meta name="robots" content="noindex">' }) }, ["seo.home-indexable"]],
  ["X-Robots-Tag noindex", { "/": { body: page(), headers: { "x-robots-tag": "noindex" } } }, ["seo.home-indexable"]],
  ["robots blocks everything", { "/robots.txt": "User-agent: *\nDisallow: /" }, ["seo.robots-open"]],
  ["missing robots and sitemap", { "/robots.txt": undefined, "/sitemap.xml": undefined }, ["seo.robots-txt", "seo.sitemap"]],
  ["sitemap lists a dead URL", { "/sitemap.xml": "<urlset><url><loc>{{origin}}/gone</loc></url></urlset>" }, ["seo.sitemap-urls"]],
  ["duplicate titles", { "/about": page({ path: "/about" }) }, ["seo.title-unique"]],
  ["missing title, description, h1", { "/": page().replace(/<title>.*<\/title>/, "").replace(/<meta name="description"[^>]*>/, "").replace(/<h1>.*<\/h1>/, "") }, ["seo.title", "seo.description", "seo.h1"]],
  ["canonical points home from an inner page", { "/about": page({ path: "/about", title: "About", canonical: "{{origin}}/" }) }, ["seo.canonical-target"]],
  ["relative canonical", { "/": page({ canonical: "/" }) }, ["seo.canonical"]],
  ["broken internal link", { "/": page({ body: '<a href="/nope">Pricing</a>' }) }, ["seo.internal-links"]],
  ["redirect chain", { "/": page({ body: '<a href="/a">A</a>' }), "/a": { status: 302, headers: { location: "/b" } }, "/b": { status: 302, headers: { location: "/about" } } }, ["seo.redirects"]],
  ["AI search bot blocked", { "/robots.txt": "User-agent: OAI-SearchBot\nDisallow: /\n" }, ["geo.ai-search-access"]],
  ["broken JSON-LD", { "/": page({ head: '<script type="application/ld+json">{bad</script>' }) }, ["geo.jsonld-valid"]],
  ["empty SPA shell", { "/": '<!doctype html><html lang="en"><head><title>App</title></head><body><div id="root"></div><script type="module" src="/a.js"></script></body></html>' }, ["render.raw-content"]],
  ["soft 404", { "*": page() }, ["render.not-found"]],
  ["server error page", { "/": page({ body: '<a href="/boom">x y</a>' }), "/boom": { status: 500, body: "x" } }, ["render.no-5xx"]],
  ["article without feed, author or date", { "/": page({ body: '<a href="/blog/one">One</a>' }), "/blog/one": page({ path: "/blog/one", title: "One", head: '<meta property="og:type" content="article">' }) }, ["pub.feed", "pub.author", "pub.date"]],
  ["social tags missing", { "/": page().replace(/<meta property="og:[^>]*>/g, "").replace(/<meta name="twitter[^>]*>/, "") }, ["social.og", "social.card"]],
  ["social image is dead", { "/og.png": undefined }, ["social.image"]],
  ["images without alt or size", { "/": page({ body: '<img src="/a.png">' }) }, ["a11y.img-alt", "perf.img-dimensions"]],
  ["unlabelled controls", { "/": page({ body: '<input name="email"><button><svg></svg></button><a href="/about"><svg></svg></a>' }) }, ["a11y.labels", "a11y.names"]],
  ["zoom disabled", { "/": page().replace("initial-scale=1", "initial-scale=1, user-scalable=no") }, ["a11y.zoom"]],
  ["blocking head script, no viewport", { "/": page({ head: '<script src="/x.js"></script>' }).replace(/<meta name="viewport"[^>]*>/, "") }, ["perf.blocking-scripts", "perf.viewport"]],
  ["bare security headers", { "/": page() }, ["sec.nosniff", "sec.csp", "sec.framing", "sec.referrer"]],
  ["session cookie readable by script", { "/": { body: page(), headers: { "set-cookie": "session=1; Path=/" } } }, ["sec.cookies"]],
  ["no lang", { "/": page({ lang: "" }) }, ["i18n.lang"]],
  ["hreflang without return link", { "/": page({ head: '<link rel="alternate" hreflang="en" href="{{origin}}/"><link rel="alternate" hreflang="es" href="{{origin}}/about">' }) }, ["i18n.hreflang"]],
  ["invalid hreflang code", { "/": page({ head: '<link rel="alternate" hreflang="en-UK" href="{{origin}}/">' }) }, ["i18n.hreflang"]],
];
for (const [name, routes, expected] of cases) {
  test(`detects: ${name}`, async () => {
    const r = await run(healthy(routes));
    for (const id of expected) assert.equal(status(r, id), `${id}=fail`);
  });
}

test("blocking training crawlers is an owner choice, reported as a note", async () => {
  const r = await run(healthy({ "/robots.txt": "User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nAllow: /\nSitemap: {{origin}}/sitemap.xml" }));
  assert.equal(r.get("geo.ai-search-access").status, "pass");
  assert.ok(r.report.notes.some((n) => n.includes("GPTBot")));
});

test("intentional noindex inner pages are left alone", async () => {
  const r = await run(healthy({ "/about": page({ path: "/about", title: "Guitar repair in Ohio", head: '<meta name="robots" content="noindex">' }), "/sitemap.xml": "<urlset><url><loc>{{origin}}/</loc></url></urlset>" }));
  assert.equal(r.get("seo.home-indexable").status, "pass");
  assert.notEqual(r.get("seo.title-unique").status, "fail");
});

test("a preview build is judged against its production origin", async () => {
  const prod = (s) => s.replaceAll("{{origin}}", "https://example.com");
  const h = healthy();
  const r = await run({ ...h, "/": prod(page()), "/about": prod(page({ path: "/about", title: "About" })), "/sitemap.xml": prod(h["/sitemap.xml"]) });
  for (const id of ["seo.canonical-target", "seo.sitemap-urls", "social.image"]) assert.equal(status(r, id), `${id}=pass`);
  assert.equal(r.get("sec.https").status, "na");
});

test("the crawl honours robots.txt, the page limit and destructive-looking links", async () => {
  const links = Array.from({ length: 9 }, (_, i) => `<a href="/p${i}">Page ${i}</a>`).join("") + '<a href="/private/x">Private</a><a href="/logout">Log out</a><a href="https://other.example/">Other</a>';
  const inner = Object.fromEntries(Array.from({ length: 9 }, (_, i) => [`/p${i}`, page({ path: `/p${i}`, title: `Page ${i}` })]));
  const r = await run(healthy({ ...inner, "/": page({ body: links }), "/robots.txt": "User-agent: *\nDisallow: /private/" }), { maxPages: 4 });
  assert.equal(r.report.pages.length, 4);
  assert.ok(!r.hits.some((h) => /private|logout/.test(h)), r.hits.join());
});

test("unreachable start URL throws instead of scoring", async () => {
  await assert.rejects(scan({ url: "http://127.0.0.1:9/" }), /could not fetch/i);
});

test("a static build folder is scanned without a server; header checks stay unknown", async () => {
  const p = (o) => page(o).replaceAll("{{origin}}", "https://example.com");
  const dir = tree({
    "index.html": p(), "about/index.html": p({ path: "/about/", title: "About" }), "404.html": "<h1>Not found</h1>",
    "robots.txt": "User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml",
    "sitemap.xml": "<urlset><url><loc>https://example.com/</loc></url><url><loc>https://example.com/about/</loc></url></urlset>", "og.png": "x",
  });
  const report = await scan({ dir });
  const get = (id) => report.results.find((r) => r.id === id).status;
  assert.deepEqual(report.results.filter((r) => r.status === "fail").map((r) => `${r.id} ${r.evidence}`), []);
  assert.equal(get("sec.csp"), "unknown");
  assert.equal(get("render.not-found"), "pass");
  assert.equal(report.pages.length, 2);
});

test("a start URL that redirects does not taint checks on the final site", async () => {

  const s = await serve({ ...healthy(), "/start": { status: 301, headers: { location: "/hop" } }, "/hop": { status: 301, headers: { location: "/" } } });
  try {
    const report = await scan({ url: `${s.origin}/start` });
    for (const id of ["seo.sitemap-urls", "seo.redirects"]) assert.equal(report.results.find((x) => x.id === id).status, "pass", id);
  } finally { await s.close(); }
});

test("a report-only CSP is named so the next step is clear", async () => {
  const r = await run(healthy({ "/": { body: page(), headers: { "content-security-policy-report-only": "default-src 'self'" } } }));
  assert.equal(r.get("sec.csp").status, "fail");
  assert.match(r.get("sec.csp").evidence, /report-only/i);
});
