import { all, accessibleName, inHidden, visibleText } from "./html.mjs";
import { isAllowed, namesAgent } from "./robots.mjs";

const SEARCH_BOTS = ["OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Claude-User"];
const TRAINING_BOTS = ["GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Applebot-Extended", "meta-externalagent"];
const ANALYTICS = [/googletagmanager\.com\/(gtm|gtag)/, /google-analytics\.com/, /plausible\.io|data-domain=.*plausible/, /posthog/i, /usefathom\.com/, /cloudflareinsights\.com/, /\/_vercel\/insights|va\.vercel-scripts\.com/, /umami/i, /matomo|piwik/i, /segment\.(com|io)\/analytics/, /mixpanel/i, /cdn\.amplitude\.com/, /simpleanalytics/i, /clarity\.ms/, /static\.hotjar\.com/, /js\.hs-scripts\.com/];
const ENTITY = /^(Organization|Corporation|Person|WebSite|.*Business|.*Store|.*Organization|ProfessionalService|Restaurant|Dentist|Physician|Attorney)$/;
const ARTICLE = /^(Article|BlogPosting|NewsArticle|TechArticle|Report)$/;
const types = (n) => [n["@type"]].flat().map(String);
const path = (u) => { const x = new URL(u); return x.pathname + x.search; };
const same = (a, b) => a.replace(/\/$/, "") === b.replace(/\/$/, "");
const LANG = /^[a-z]{2,3}(-[A-Za-z]{4})?(-([A-Z]{2}|[a-z]{2}|\d{3}))?(-[A-Za-z0-9]{5,8})*$/;
const languageNames = new Intl.DisplayNames(["en"], { type: "language", fallback: "none" });
const regionNames = new Intl.DisplayNames(["en"], { type: "region", fallback: "none" });

function validLang(code) {
  if (!LANG.test(code)) return false;
  try {
    const l = new Intl.Locale(code);
    // en-UK is the usual mistake: UK is an alias, the ISO region is GB.
    return Boolean(languageNames.of(l.language)) && (!l.region || (Boolean(regionNames.of(l.region)) && !/-uk$/i.test(code)));
  } catch { return false; }
}

export function siteChecks(s) {
  const out = [];
  const notes = [];
  const put = (id, status, evidence = "", urls = []) => out.push({ id, status, evidence, urls: urls.slice(0, 10) });
  // A platform's own noindex header on a preview host says nothing about production.
  const noindex = (p) => p.metaNoindex || (p.headerNoindex && !s.hosted);
  const pages = s.pages.filter((p) => !noindex(p));

  const each = (id, list, problem, okText) => {
    if (!list.length) return put(id, "na", "No applicable page was sampled.");
    const bad = list.map((p) => [p, problem(p)]).filter(([, m]) => m);
    if (!bad.length) return put(id, "pass", okText ?? `${list.length} page(s) checked.`);
    put(id, "fail", `${bad.length} of ${list.length} page(s). ${path(bad[0][0].url)}: ${bad[0][1]}`, bad.map(([p]) => p.url));
    out.at(-1).share = 1 - bad.length / list.length;
  };
  const header = (id, name, ok = Boolean) => {
    if (!s.live) return put(id, "unknown", "Response headers need a live URL.");
    const v = s.home.headers.get(name) ?? "";
    put(id, ok(v) ? "pass" : "fail", v ? `${name}: ${v.slice(0, 160)}` : `${name} is not sent on the home page.`);
  };

  // Technical SEO
  if (s.home.headerNoindex && s.hosted) put("seo.home-indexable", s.home.metaNoindex ? "fail" : "unknown", "Preview host sends X-Robots-Tag: noindex. Check the production response.");
  else put("seo.home-indexable", noindex(s.home) ? "fail" : "pass", noindex(s.home) ? `Home page is noindex via ${s.home.metaNoindex ? "meta robots" : "X-Robots-Tag"}.` : "No noindex on the home page.");
  const blocked = ["Googlebot", "Bingbot"].filter((b) => !isAllowed(s.robots, b, "/"));
  put("seo.robots-open", blocked.length ? "fail" : "pass", blocked.length ? `robots.txt blocks / for ${blocked.join(" and ")}.` : "Googlebot and Bingbot may crawl /.");
  put("seo.robots-txt", s.robotsOk && s.robots.sitemaps.length ? "pass" : "fail", !s.robotsOk ? "/robots.txt is missing or is not plain text." : s.robots.sitemaps.length ? `Sitemap: ${s.robots.sitemaps[0]}` : "robots.txt has no Sitemap line.");
  put("seo.sitemap", s.sitemap.found ? "pass" : "fail", s.sitemap.found ? `${s.sitemap.urls.length} URL(s) listed.` : "No sitemap in robots.txt or at the usual paths.");
  if (!s.sitemap.found) put("seo.sitemap-urls", "na", "No sitemap to check.");
  else {
    const bad = [];
    let checked = 0;
    for (const raw of new Set(s.sitemap.urls)) {
      const u = s.local(raw, s.origin);
      const r = u && s.seen.get(u);
      if (u && new URL(u).origin !== s.origin) { checked++; bad.push([raw, "is on another host"]); continue; }
      if (!r) continue;
      checked++;
      const pg = s.pages.find((p) => same(p.url, r.url));
      if (r.status === 0 || r.status === 429 || r.status === 403) checked--;
      else if (r.hops.length) bad.push([raw, "redirects"]);
      else if (r.status !== 200) bad.push([raw, `returns ${r.status}`]);
      else if (pg && noindex(pg)) bad.push([raw, "is noindex"]);
    }
    put("seo.sitemap-urls", bad.length ? "fail" : checked ? "pass" : "unknown", bad.length ? `${bad.length} of ${checked} checked: ${bad[0][0]} ${bad[0][1]}.` : `${checked} URL(s) checked.`, bad.map(([u]) => u));
    if (bad.length) out.at(-1).share = 1 - bad.length / checked;
  }
  each("seo.title", pages, (p) => !p.title && "no title");
  const byTitle = Map.groupBy(pages.filter((p) => p.title), (p) => p.title);
  const selfCanonical = (p) => !p.canonicals[0] || same(s.local(p.canonicals[0], p.base) ?? "", p.url);
  each("seo.title-unique", pages.length > 1 ? pages.filter((p) => p.title && selfCanonical(p)) : [], (p) => byTitle.get(p.title).filter(selfCanonical).length > 1 && `"${p.title.slice(0, 80)}" is shared`);
  each("seo.description", pages, (p) => !p.meta("description") && "no meta description");
  each("seo.h1", pages, (p) => !all(p.doc, "h1").some((h) => accessibleName(h)) && "no h1 with text");
  each("seo.canonical", pages, (p) => (!p.canonicals.length ? "no canonical" : new Set(p.canonicals).size > 1 ? "conflicting canonicals" : !/^https?:\/\//i.test(p.canonicals[0]) && `canonical "${p.canonicals[0].slice(0, 80)}" is not absolute`));
  each("seo.canonical-target", pages.filter((p) => p.canonicals.length), (p) => {
    const t = s.local(p.canonicals[0], p.base);
    return (!t || !same(t, p.url)) && `canonical points to ${p.canonicals[0].slice(0, 120)}`;
  });
  const links = [...s.linkedFrom].map(([u, from]) => ({ u, from, r: s.seen.get(u) })).filter((l) => l.r && ![0, 401, 403, 429].includes(l.r.status));
  const dead = links.filter((l) => l.r.status >= 400);
  put("seo.internal-links", dead.length ? "fail" : links.length ? "pass" : "na", dead.length ? `${dead.length} of ${links.length} broken. ${path(dead[0].from)} links to ${path(dead[0].u)} (${dead[0].r.status}).` : `${links.length} link target(s) checked.`, dead.map((l) => l.u));
  if (dead.length) out.at(-1).share = 1 - dead.length / links.length;
  const chains = links.filter((l) => l.r.hops.length > 1);
  put("seo.redirects", !s.live ? "unknown" : chains.length ? "fail" : links.length ? "pass" : "na", !s.live ? "Redirects need a live URL." : chains.length ? `${path(chains[0].u)} takes ${chains[0].r.hops.length} hops.` : "No chain of two or more hops.", chains.map((l) => l.u));

  // GEO
  const shut = SEARCH_BOTS.filter((b) => !isAllowed(s.robots, b, "/"));
  put("geo.ai-search-access", shut.length ? "fail" : "pass", shut.length ? `robots.txt blocks ${shut.join(", ")}.` : `Allowed: ${SEARCH_BOTS.join(", ")}.`);
  const training = TRAINING_BOTS.filter((b) => namesAgent(s.robots, b) && !isAllowed(s.robots, b, "/"));
  if (training.length) notes.push(`robots.txt opts out of these training crawlers: ${training.join(", ")}. This is the owner's choice and does not affect the score.`);
  each("geo.jsonld-valid", s.pages.filter((p) => p.jsonld.length), (p) => p.jsonld.find((j) => j.error) && "a JSON-LD block does not parse");
  const ent = s.home.nodes.find((n) => types(n).some((t) => ENTITY.test(t) && t !== "WebSite") && n.name);
  put("geo.entity", ent?.url ? "pass" : "fail", ent ? `${types(ent)[0]}: ${String(ent.name).slice(0, 80)}${ent.url ? "" : " has no url"}` : "No Organization, business or Person JSON-LD with a name.");
  const about = s.pages.some((p) => p.anchors.some((a) => /about|contact|team|company/i.test(`${a.attrs.href} ${visibleText(a)}`)));
  put("geo.about", about ? "pass" : "fail", about ? "Linked from a sampled page." : "No about or contact link found.");

  // Rendering
  each("render.raw-content", pages, (p) => {
    const n = visibleText(p.doc).split(" ").filter(Boolean).length;
    const shell = all(p.doc, "div").some((d) => /^(root|app|__next|__nuxt)$/.test(d.attrs.id ?? "") && !visibleText(d));
    return (n < 20 || (shell && n < 60)) && `${n} words before JavaScript runs`;
  });
  if (!s.live) put("render.not-found", s.has404 ? "pass" : "unknown", s.has404 ? "404.html is in the build." : "No 404.html in the build. Check what the host returns.");
  else put("render.not-found", [404, 410].includes(s.probe.status) ? "pass" : [0, 401, 403, 429].includes(s.probe.status) ? "unknown" : "fail", `A made-up URL returned ${s.probe.status || "no response"}${s.probe.hops.length ? " after a redirect" : ""}.`);
  const boom = [...s.seen].filter(([, r]) => r.status >= 500);
  put("render.no-5xx", !s.live ? "unknown" : boom.length ? "fail" : "pass", !s.live ? "Server errors need a live URL." : boom.length ? `${path(boom[0][0])} returned ${boom[0][1].status}.` : `${s.seen.size} URL(s) requested.`, boom.map(([u]) => u));
  const https = s.origin.startsWith("https:");
  const isLocalHttp = !https && s.preview;
  if (!s.live) put("render.https-redirect", "unknown", "Needs a live URL.");
  else if (!https) put("render.https-redirect", isLocalHttp ? "na" : "fail", isLocalHttp ? "Local server." : "The site itself is served over http.");
  else {
    const to = s.plain.headers.get("location") ?? "";
    put("render.https-redirect", s.plain.status === 0 ? "unknown" : s.plain.status >= 300 && s.plain.status < 400 && /^https:/i.test(to) ? "pass" : "fail", s.plain.status === 0 ? "Port 80 did not answer." : `http:// returned ${s.plain.status}${to ? ` to ${to.slice(0, 120)}` : ""}.`);
  }

  // Publishing
  const articles = pages.filter((p) => p.meta("og:type") === "article" || p.nodes.some((n) => types(n).some((t) => ARTICLE.test(t))));
  const artNode = (p) => p.nodes.find((n) => types(n).some((t) => ARTICLE.test(t)));
  if (!articles.length) put("pub.feed", "na", "No article was sampled.");
  else {
    const feed = s.pages.some((p) => p.rel("alternate").some((l) => /(rss|atom)\+xml|feed\+json/.test(l.type ?? "")));
    put("pub.feed", feed ? "pass" : "fail", feed ? "Feed is linked with rel=alternate." : `${articles.length} article(s) sampled and no feed is linked.`);
  }
  each("pub.author", articles, (p) => !(artNode(p)?.author || p.meta("author") || p.meta("article:author")) && "no author in markup");
  each("pub.date", articles, (p) => !(artNode(p)?.datePublished || p.meta("article:published_time") || all(p.doc, "time").some((t) => t.attrs.datetime)) && "no publish date in markup");

  // Social
  each("social.og", pages, (p) => { const m = ["og:title", "og:description", "og:url", "og:image"].filter((k) => !p.meta(k)); return m.length && `missing ${m.join(", ")}`; });
  const og = s.home.meta("og:image");
  if (!og) put("social.image", "na", "Home page has no og:image.");
  else if (!/^https?:\/\//i.test(og)) put("social.image", "fail", `og:image "${og.slice(0, 100)}" is not absolute.`);
  else {
    const ok = s.imageRes?.status === 200 && /^image\//.test(s.imageRes.headers.get("content-type") ?? "");
    const offBuild = !s.live && s.image && new URL(s.image).origin !== s.origin;
    put("social.image", offBuild || !s.imageRes?.status ? "unknown" : ok ? "pass" : "fail", ok ? "Home og:image loads." : `Home og:image returned ${s.imageRes?.status || "no response"} (${s.imageRes?.headers.get("content-type") ?? "no type"}).`);
  }
  each("social.card", pages, (p) => !p.meta("twitter:card") && "no twitter:card");

  // Accessibility
  const count = (n, what) => n && `${n} ${what}`;
  each("a11y.img-alt", s.pages.filter((p) => all(p.doc, "img").length), (p) => count(all(p.doc, "img").filter((i) => i.attrs.alt === undefined && !inHidden(i) && !["presentation", "none"].includes(i.attrs.role)).length, "image(s) without alt"));
  const fields = (p) => all(p.doc, "input", "select", "textarea").filter((f) => !["hidden", "submit", "button", "reset", "image"].includes((f.attrs.type ?? "").toLowerCase()) && !inHidden(f));
  each("a11y.labels", s.pages.filter((p) => fields(p).length), (p) => {
    const labels = new Set(all(p.doc, "label").map((l) => l.attrs.for).filter(Boolean));
    const wrapped = (n) => { for (let x = n.parent; x; x = x.parent) if (x.tag === "label") return true; return false; };
    return count(fields(p).filter((f) => !(f.attrs["aria-label"] || f.attrs["aria-labelledby"] || f.attrs.title || labels.has(f.attrs.id) || wrapped(f))).length, "field(s) without a label");
  });
  each("a11y.names", s.pages, (p) => count([...p.anchors, ...all(p.doc, "button")].filter((n) => !inHidden(n) && !accessibleName(n)).length, "link(s) or button(s) without a name"));
  each("a11y.main", pages, (p) => ![...all(p.doc, "main")].length && !/role=["']?main/i.test(p.html) && "no main landmark");
  each("a11y.skip-link", pages, (p) => !p.anchors.slice(0, 3).some((a) => /^#.+/.test(a.attrs.href) && /skip|jump/i.test(accessibleName(a))) && "no skip link");
  each("a11y.zoom", s.pages.filter((p) => p.meta("viewport")), (p) => { const v = p.meta("viewport"); const max = /maximum-scale\s*=\s*([\d.]+)/.exec(v); return (/user-scalable\s*=\s*(no|0)/.test(v) || (max && Number(max[1]) < 2)) && `viewport is "${v.slice(0, 100)}"`; });

  // Performance
  each("perf.viewport", s.pages, (p) => !/width\s*=/.test(p.meta("viewport")) && "no viewport width");
  each("perf.img-dimensions", s.pages.filter((p) => all(p.doc, "img").length), (p) => count(all(p.doc, "img").filter((i) => !inHidden(i) && !(i.attrs.width && i.attrs.height) && !/aspect-ratio|position:\s*absolute|(^|;)\s*height:/.test(i.attrs.style ?? "")).length, "image(s) without width and height"));
  each("perf.blocking-scripts", s.pages, (p) => count(all(p.doc, "head").flatMap((h) => all(h, "script")).filter((x) => x.attrs.src && !("async" in x.attrs) && !("defer" in x.attrs) && x.attrs.type !== "module" && !("nomodule" in x.attrs)).length, "blocking script(s) in head"));
  if (!s.live) put("perf.compression", "unknown", "Needs a live URL.");
  else if (isLocalHttp) put("perf.compression", "na", "Local server.");
  else header("perf.compression", "content-encoding", (v) => /br|gzip|zstd|deflate/.test(v));
  const measured = s.assets.filter((a) => a.status === 200);
  const short = measured.filter((a) => !(Number(/max-age=(\d+)/.exec(a.headers.get("cache-control") ?? "")?.[1] ?? 0) >= 2592000));
  put("perf.static-cache", !s.live ? "unknown" : !measured.length || isLocalHttp ? "na" : short.length ? "fail" : "pass", !measured.length ? "No fingerprinted asset found." : short.length ? `${path(short[0].url)}: ${short[0].headers.get("cache-control") ?? "no Cache-Control"}` : `${measured.length} asset(s) checked.`, short.map((a) => a.url));

  // Security
  put("sec.https", !s.live ? "unknown" : https ? "pass" : isLocalHttp ? "na" : "fail", !s.live ? "Needs a live URL." : https ? "HTTPS." : isLocalHttp ? "Local server." : "Served over http.");
  each("sec.mixed-content", s.prod.startsWith("https:") ? s.pages : [], (p) => {
    const n = all(p.doc, "script", "img", "iframe", "link", "form", "source", "video", "audio").find((x) => (x.tag !== "link" || /stylesheet|icon|preload/.test(x.attrs.rel ?? "")) && /^http:\/\//i.test(x.attrs.src ?? x.attrs.action ?? (x.tag === "link" ? x.attrs.href : "") ?? "") && !/^http:\/\/(localhost|127\.)/.test(x.attrs.src ?? ""));
    return n && `${n.tag} loads ${(n.attrs.src ?? n.attrs.action ?? n.attrs.href).slice(0, 100)}`;
  });
  if (s.live && !https) put("sec.hsts", "na", "HSTS applies to HTTPS responses.");
  else header("sec.hsts", "strict-transport-security", (v) => Number(/max-age="?(\d+)/i.exec(v)?.[1] ?? 0) > 0);
  const csp = s.home.headers.get("content-security-policy") ?? "";
  const metaCsp = all(s.home.doc, "meta").some((m) => /^content-security-policy$/i.test(m.attrs["http-equiv"] ?? ""));
  if (metaCsp && !csp) put("sec.csp", "pass", "Set with a meta tag."); else if (!csp && s.home.headers.get("content-security-policy-report-only")) put("sec.csp", "fail", "Report-Only is set. Review the reports, then enforce it.");
  else header("sec.csp", "content-security-policy");
  if (/frame-ancestors/i.test(csp)) put("sec.framing", "pass", "CSP frame-ancestors is set."); else header("sec.framing", "x-frame-options");
  header("sec.nosniff", "x-content-type-options", (v) => /nosniff/i.test(v));
  if (s.home.meta("referrer")) put("sec.referrer", "pass", "Set with a meta tag."); else header("sec.referrer", "referrer-policy");
  const cookies = s.pages.flatMap((p) => p.headers.getSetCookie().map((c) => [p.url, c])).filter(([, c]) => /^(?!.*csrf)[^=]*(sess|auth|token|jwt|sid)[^=]*=/i.test(c.split(";")[0]));
  const weak = cookies.filter(([, c]) => !/;\s*httponly/i.test(c) || (https && !/;\s*secure/i.test(c)));
  put("sec.cookies", !s.live ? "unknown" : !cookies.length ? "na" : weak.length ? "fail" : "pass", !s.live ? "Needs a live URL." : !cookies.length ? "No session cookie on sampled public pages." : weak.length ? `Cookie "${weak[0][1].split("=")[0]}" is missing HttpOnly${https ? " or Secure" : ""}.` : `${cookies.length} cookie(s) checked.`, weak.map(([u]) => u));

  // Marketing
  const src = s.home.html;
  const found = ANALYTICS.filter((r) => r.test(src));
  const bundled = all(s.home.doc, "script").some((x) => x.attrs.src);
  put("mkt.analytics", found.length ? "pass" : bundled ? "unknown" : s.live && !s.preview ? "fail" : "unknown", found.length ? "Tag found in the home page source." : bundled ? "No tag in the HTML. It may load from a bundle or tag manager." : "No analytics tag in the HTML.");
  const configs = [...src.matchAll(/gtag\(\s*['"]config['"]\s*,\s*['"]([A-Z0-9-]+)['"]/g), ...src.matchAll(/['"](GTM-[A-Z0-9]+)['"]\s*\)/g)].map((m) => m[1]);
  const dupe = configs.find((x, i) => configs.indexOf(x) !== i);
  put("mkt.duplicate-tags", !found.length ? "na" : dupe ? "fail" : "pass", dupe ? `${dupe} is configured more than once.` : found.length ? "Each tag ID is configured once." : "No tag found.");

  // Internationalization
  each("i18n.lang", s.pages, (p) => { const l = all(p.doc, "html")[0]?.attrs.lang ?? ""; return !validLang(l) && (l ? `lang="${l.slice(0, 30)}" is not valid` : "no lang attribute"); });
  const alts = (p) => p.rel("alternate").filter((l) => l.hreflang);
  const byUrl = new Map(s.pages.map((p) => [p.url.replace(/\/$/, ""), p]));
  each("i18n.hreflang", pages.filter((p) => alts(p).length), (p) => {
    const list = alts(p);
    const bad = list.find((l) => l.hreflang.toLowerCase() !== "x-default" && !validLang(l.hreflang));
    if (bad) return `"${bad.hreflang.slice(0, 20)}" is not a valid code`;
    const to = (l) => s.local(l.href ?? "", p.base);
    if (!list.some((l) => same(to(l) ?? "", p.url))) return "the page does not list itself";
    const miss = list.map(to).find((u) => { const q = u && byUrl.get(u.replace(/\/$/, "")); return q && !alts(q).some((l) => same(s.local(l.href ?? "", q.base) ?? "", p.url)); });
    return miss && `${path(miss)} does not link back`;
  });
  if (s.skippedLinks) notes.push(`${s.skippedLinks} further internal link target(s) were not requested.`);
  if (s.prod !== s.origin) notes.push(`Production URLs were judged against ${s.prod}.`);
  return { results: out, notes };
}
