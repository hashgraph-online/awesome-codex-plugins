/* extract-brand.js, propose an agency's brand colors and logo from their own website.
 *
 * Canonical logic, written to run INSIDE a page. Two ways to use it:
 *
 *  A. Claude in Chrome, navigate to the agency's site, then run this via
 *     mcp__claude-in-chrome__javascript_tool. Uses the agency's own browser, so it works
 *     regardless of the session's network egress. This is the primary path.
 *  B. Paste into DevTools: the agency opens their site, F12 → Console, pastes this,
 *     copies the JSON. Works everywhere, needs no tooling, no permissions.
 *
 * extract-brand.mjs wraps this same source for headless runs where open-web egress exists.
 *
 * Output is a PROPOSAL. Brand extraction is unreliable by nature, JS-rendered pages, sprite
 * logos, CSS-in-JS, colors that only appear on hover. Never write these into brand.json
 * without showing the agency the swatches and getting confirmation. A client deliverable must
 * never carry a guessed brand.
 */
(() => {
  const toHex = (c) => {
    const m =
      c &&
      c.match(
        /rgba?\(([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\s/]+([\d.]+))?\)/,
      );
    if (!m) return null;
    if (m[4] !== undefined && parseFloat(m[4]) < 0.85) return null; // translucent ≠ brand
    return (
      "#" +
      [m[1], m[2], m[3]].map((v) => (+v).toString(16).padStart(2, "0")).join("")
    );
  };
  // grays, near-white and near-black are page chrome, not brand identity
  const isChrome = (hex) => {
    const r = parseInt(hex.slice(1, 3), 16),
      g = parseInt(hex.slice(3, 5), 16),
      b = parseInt(hex.slice(5, 7), 16);
    const mx = Math.max(r, g, b),
      mn = Math.min(r, g, b);
    const sat = mx === 0 ? 0 : (mx - mn) / mx,
      lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
    return sat < 0.18 || lum > 0.93 || lum < 0.06;
  };

  const weights = new Map();
  const bump = (raw, w, why) => {
    const hex = raw && String(raw).trim().toLowerCase();
    if (!hex || !/^#[0-9a-f]{6}$/.test(hex) || isChrome(hex)) return;
    if (hex === "#0000ee" || hex === "#0645ad") return; // UA default link blue
    const e = weights.get(hex) || { weight: 0, seen: new Set() };
    e.weight += w;
    e.seen.add(why);
    weights.set(hex, e);
  };

  // 1, declared brand signals carry the most confidence
  const theme = document.querySelector('meta[name="theme-color"]')?.content;
  if (theme)
    bump(
      /^#[0-9a-f]{6}$/i.test(theme.trim()) ? theme.trim() : toHex(theme),
      60,
      "theme-color",
    );

  // 2, CSS custom properties, weighted up when the name says brand/primary/accent
  const rootStyle = getComputedStyle(document.documentElement);
  const vars = [];
  for (const p of Array.from(rootStyle)) {
    if (!p.startsWith("--")) continue;
    const v = rootStyle.getPropertyValue(p).trim();
    const hex = /^#[0-9a-f]{6}$/i.test(v)
      ? v
      : /^rgba?\(/.test(v)
        ? toHex(v)
        : null;
    if (!hex) continue;
    vars.push([p, hex.toLowerCase()]);
    bump(hex, /brand|primary|accent/i.test(p) ? 55 : 22, `var(${p})`);
  }

  // 3, computed styles, weighted by rendered area and by role (CTAs are brand-carrying)
  for (const el of Array.from(document.querySelectorAll("body *")).slice(
    0,
    4000,
  )) {
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) continue;
    const area = Math.min(r.width * r.height, 400000);
    const cs = getComputedStyle(el),
      tag = el.tagName.toLowerCase();
    const isCta =
      tag === "button" ||
      (tag === "a" && /btn|button|cta/i.test(el.className || ""));
    const bg = toHex(cs.backgroundColor);
    if (bg)
      bump(bg, (isCta ? 40 : 1) + area / 9000, isCta ? "cta-bg" : "background");
    if (r.height < 220) {
      const fg = toHex(cs.color);
      if (fg) bump(fg, isCta ? 12 : 2, "text");
    }
    if (cs.borderTopWidth !== "0px")
      bump(toHex(cs.borderTopColor), 1.5, "border");
  }

  // 4, tagline candidates. The agency's own positioning line, for the masthead subhead.
  const clean = (t) => (t || "").replace(/\s+/g, " ").trim();
  const taglines = [];
  const pushTag = (t, why, score) => {
    const v = clean(t);
    // a tagline is a phrase, not a paragraph and not a nav item
    if (v.length >= 12 && v.length <= 90 && !/[.!?]\s/.test(v))
      taglines.push({ text: v, why, score });
  };
  pushTag(
    document.querySelector('meta[property="og:description"]')?.content,
    "og:description",
    30,
  );
  pushTag(
    document.querySelector('meta[name="description"]')?.content,
    "meta description",
    25,
  );
  const hero = document.querySelector("h1");
  if (hero) {
    pushTag(hero.textContent, "h1", 40);
    // the line immediately under the h1 is very often the real positioning line
    const sub = hero.nextElementSibling;
    if (sub && /^(P|H2|H3|DIV|SPAN)$/.test(sub.tagName))
      pushTag(sub.textContent, "under h1", 35);
  }
  document
    .querySelectorAll(
      '[class*="tagline" i],[class*="subtitle" i],[class*="strapline" i]',
    )
    .forEach((e) => pushTag(e.textContent, "tagline class", 45));

  // 5, logo candidates. An inline SVG is the best outcome: usable directly, nothing to fetch.
  const abs = (u) => {
    try {
      return new URL(u, location.href).href;
    } catch {
      return null;
    }
  };
  const logos = [];
  const push = (u, why, score) => {
    const a = abs(u);
    if (a) logos.push({ url: a, why, score });
  };
  document
    .querySelectorAll(
      'header img, nav img, a[href="/"] img, [class*="logo" i] img, img[class*="logo" i], img[alt*="logo" i]',
    )
    .forEach((i) => push(i.currentSrc || i.src, "header/nav img", 40));
  const og = document.querySelector('meta[property="og:image"]')?.content;
  if (og) push(og, "og:image", 15);
  document
    .querySelectorAll('link[rel~="icon"],link[rel="apple-touch-icon"]')
    .forEach((l) => push(l.href, l.rel, l.rel.includes("apple") ? 25 : 12));
  const svgs = [];
  document
    .querySelectorAll('header svg, nav svg, [class*="logo" i] svg')
    .forEach((s) => {
      const b = s.getBoundingClientRect();
      if (b.width >= 16 && b.height >= 8 && s.outerHTML.length < 60000)
        svgs.push({
          inlineSvg: s.outerHTML,
          width: Math.round(b.width),
          height: Math.round(b.height),
        });
    });

  return {
    url: location.href,
    title: document.title,
    siteName:
      document.querySelector('meta[property="og:site_name"]')?.content || null,
    themeColor: theme || null,
    cssVars: vars.slice(0, 40),
    colors: Array.from(weights, ([hex, e]) => ({
      hex,
      weight: Math.round(e.weight),
      signals: [...e.seen],
    }))
      .sort((a, b) => b.weight - a.weight)
      .slice(0, 12),
    taglineCandidates: taglines.sort((a, b) => b.score - a.score).slice(0, 5),
    logoCandidates: logos.sort((a, b) => b.score - a.score).slice(0, 8),
    inlineSvgLogos: svgs.slice(0, 3),
    _note:
      "PROPOSAL ONLY, confirm the swatches and the tagline with the agency before writing brand.json, and run the contrast check on anything used for text.",
  };
})();
