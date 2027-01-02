"use strict";

// The site's own logos as it draws them, its look (colours and typefaces),
// and what its head and links say about it: icons, social preview images,
// the web manifest, app store listings and social media pages.
//
// Marks are <img> and outermost <svg> elements, plus elements named "logo" or
// "brand" that draw the logo themselves (CSS background, styled text). A
// mark is kept when it sits in the page header (the bar at the top) or the
// page footer (the block that ends the page), inside a link to the home page,
// or is named after the brand; customer, partner and payment strips are
// skipped, and so are the icons and badges of the social networks and stores
// the page links to (see readSnapshot). Everything is read from one DOM
// snapshot, on a thread of its own (see findLogos): no extra request, no page
// JavaScript, until the marks are cut out one by one. Once cut, a mark in the
// page body that sits on a picture is dropped (an event's lockup over a
// photo), and a mark the page draws as SVG is saved as a vector too.

const fs = require("fs");
const path = require("path");
const zlib = require("zlib");
const { Worker } = require("worker_threads");
const { inOwnWorld, pageFailed } = require("./chrome");
const { capture, metrics, nearest, OWN_MEMBER, OVERLAY_STYLES, openShare, overlaysOf, keepAround } = require("./page");
const { sleep, outOfTime, timeLeft, LONGEST_TIMER } = require("./time");
const { plainText, noEndSlashes, xmlText } = require("./text");
const { isDark } = require("./brandyml");
const { hexOf } = require("./color");
const { SVG_FILE, WHY_NONE, holdsCode } = require("./svgclean");

const LOGO_MAX = 6;
// How many later copies of a mark's picture file are kept with it (see
// readSnapshot): a page can show one picture many thousand times, and each
// copy kept goes back from the snapshot's thread with its address. Kept
// all, findLogos on a page of 20,000 pictures at one long address was still
// running after 120 s.
const COPIES_MAX = 5;
const LOGO_MARGIN = 12;
// The least margin a cut is taken in to, and how much a ground changes its color
// within a pixel of the page at most: what changes at once is the end of a bar, a
// line or a picture.
const MARGIN_LEAST = 2;
const GROUND_STEP = 6;
const THIRD_PARTY = /partner|client|customer|reference|sponsor|testimonial|marquee|carousel|swiper|slider|badge|payment|award|certificat/i;
// Whole class or id tokens, so a card's "card-header" or a dialog's
// "modal-footer" is not the page's header or footer.
const HEADER_TOKEN = /^(site-|page-|main-|global-)?(header|navbar|nav-bar|topbar|top-bar|masthead)([_-].*)?$/i;
const FOOTER_TOKEN = /^(site-|page-|main-|global-)?footer([_-].*)?$/i;
const MARK_TOKEN = /^([a-z0-9]+[_-]+)*(logo(type|mark)?|wordmark|brand)([_-]+[a-z0-9]+)*$/i;
// "brand" alone is a color or a design system's name as well: GitHub's "Sign
// in" is a Primer_Brand__Button, and it came back as a logo.
const LOGO_TOKEN = /^([a-z0-9]+[_-]+)*(logo(type|mark)?|wordmark)([_-]+[a-z0-9]+)*$/i;
// No class or id this long names a logo, and a site can write one to keep
// these patterns busy for minutes, or give an element more classes than any
// real one has.
const hasToken = (hint, pattern) => hint.split(/\s+/, 200).some((token) => token.length <= 100 && pattern.test(token));
// No class, label or role says more than fits in this many characters. An
// address does not end there, so src, href and content are read whole.
const LONG_VALUE = 2_048;
const WHOLE_VALUES = new Set(["src", "href", "content"]);
// JSON-LD read from a page, far more than a real page has.
const LD_BLOCKS = 1_000;
const LD_CHARS = 15_000_000;
const LOGO_WORD = /logo|brand/i;
// A picture whose text is a sentence shows what the sentence says: "Nine tiles
// representing GitLab platform capabilities arranged around the GitLab logo".
const NAME_MOST = 60;
// But a firm writes more than its name on its own logo, as "Acme - Family
// dentistry in downtown Springfield": where the mark can only be the site's,
// so much is read.
const OWN_NAME_MOST = 200;
// How many words of a name are looked at, and above how many a site's own name
// for itself is taken for a slogan.
const NAME_WORDS = 40;
const SITE_NAME_WORDS = 5;
// What a picture in a link home is when its class, its id or its file says so:
// the house beside "Home", a language's flag, the arrow of a menu.
const SIGN_WORD = /(^|[^a-z])(home|house|flags?|chevron|arrow|caret|hamburger|menu|search|cart|basket|globe|language)([^a-z]|$)/i;
// Where a site's home is, by the path of a link: its root, a language's or a
// country's root, and the names such a page has.
const HOME_PATH = /^\/(?:([a-z]{2})(?:[-_]([a-z]{2,4}))?(?:\/|$))?(?:([a-z]{2})(?:[-_]([a-z]{2,4}))?(?:\/|$))?(?:(?:index|default|home)(?:\.[a-z]{3,5})?\/?)?$/i;
const HOME_WORD = /(^|[^a-z])(home ?page|home|logo|brand)([^a-z]|$)/i;
// What stands beside the brand's name in what a link home says of itself:
// "Acme home", "Acme, zur Startseite", "Back to the Acme homepage".
const BESIDE_NAME = /^(\p{L}{1,3}|home|homepage|page|back|start|startseite|anasayfa|sayfa|accueil|inicio|início|pagina|página|official|website|site)$/u;
// What a menu's first entry says, beside a house or nothing.
const SAYS_HOME = /^(home( ?page)?|start|ana ?sayfa|startseite|accueil|inicio|início|página inicial|pagina iniziale|strona główna|hem|hjem|forside|etusivu|domů|domov|acasă|főoldal|naslovna|početna|αρχική|главная|головна|начало|الرئيسية|בית|ホーム|首页|首頁|홈|trang chủ|beranda|หน้าแรก)$/i;
// How far down the page a link home with a mark in it is the header's, though
// nothing around it says header, or the header stands below an advertisement,
// and how large it is at most: a hero's picture can lead home too.
const HEADER_DOWN = 500;
const GUESSED_WIDTH = 640;
const GUESSED_HEIGHT = 160;
// A mark without a name is there no flag from this size on, and none beside the
// logo either.
const GUESSED_LEAST = 20;
// How large the icon of a menu's entry is at most.
const ENTRY_MOST = 32;
// How far down a bar at the top of a page begins at most.
const BAR_DOWN = 120;
// What stands behind the brand's name and "logo" in the class of its logo.
const LOGO_PART = /^(type|mark|icon|text|word|wordmark|symbol|img|image|svg)?$/;
// Letters of nobody's alphabet, which an icon font draws its pictures with.
const GLYPHS = /^[\s\uE000-\uF8FF\u{F0000}-\u{10FFFD}]+$/u;
// What is worked out from a value, once per value. A snapshot holds each
// string once, so one line of a page's script can give one very long value
// to every element, and working it out for each of them could use up the
// run's time.
const once = (work) => {
  const known = new Map();
  return (value) => {
    if (!known.has(value)) known.set(value, work(value));
    return known.get(value);
  };
};
const matches = (pattern) => once((text) => pattern.test(text));
const BRAND_STOPWORDS = new Set(["home", "the", "and", "www", "site", "app", "official", "web"]);
const IMAGE_META = new Set([
  "og:image", "og:image:url", "og:image:secure_url", "og:logo",
  "twitter:image", "twitter:image:src", "msapplication-tileimage",
]);
// A bot check served instead of the page (a CAPTCHA, "Just a moment…"):
// read as a site, it gave a kit named "Human Verification" in the check
// provider's orange. A form's reCAPTCHA or Turnstile script on a real home
// page is common, so a script counts only on a short page with no logo.
const CHALLENGE_TITLE = /human verification|just a moment|attention required|access denied|verify you are human|are you a robot|security check|checking your browser|pardon our interruption|ddos-guard|one more step|request blocked|captcha/i;
const CHALLENGE_SRC = /challenges\.cloudflare\.com|hcaptcha\.com|google\.com\/recaptcha|recaptcha\.net|captcha-delivery\.com|px-cdn\.net|perimeterx|awswaf/i;
const SOCIAL_HOSTS = [
  [/^instagram\.com$/, "instagram"],
  [/^(facebook|fb)\.com$/, "facebook"],
  [/^(twitter|x)\.com$/, "x"],
  [/^linkedin\.com$/, "linkedin"],
  [/^(youtube\.com|youtu\.be)$/, "youtube"],
  [/^tiktok\.com$/, "tiktok"],
  [/^pinterest\.[a-z.]+$/, "pinterest"],
  [/^threads\.(net|com)$/, "threads"],
  [/^github\.com$/, "github"],
  [/^medium\.com$/, "medium"],
  [/^t\.me$/, "telegram"],
  [/^discord\.(gg|com)$/, "discord"],
];
// The hosts of a country, or of a language there, that a network gives its
// pages on, which a site links as it links the network's own.
const OF_A_COUNTRY = /^[a-z]{2}\.(?=(linkedin|pinterest)\.com$)|^[a-z]{2}-[a-z]{2}\.(?=facebook\.com$)/;
// Whose icon a mark in a link is, by the link's host: the stores and the
// networks above, and more networks whose icons stand beside theirs.
const ICON_HOSTS = [
  ...SOCIAL_HOSTS,
  [/^(apps|itunes)\.apple\.com$/, "appstore"],
  [/^play\.google\.com$/, "googleplay"],
  [/^appgallery\.(cloud\.)?huawei\.com$/, "appgallery"],
  [/^(galaxystore|apps)\.samsung\.com$/, "galaxystore"],
  [/^apps\.microsoft\.com$/, "microsoftstore"],
  [/^chromewebstore\.google\.com$/, "chromewebstore"],
  [/^addons\.mozilla\.org$/, "firefoxaddons"],
  [/^(wa\.me|whatsapp\.com)$/, "whatsapp"],
  [/^bsky\.app$/, "bluesky"],
  [/^reddit\.com$/, "reddit"],
  [/^snapchat\.com$/, "snapchat"],
  [/^vimeo\.com$/, "vimeo"],
  [/^twitch\.tv$/, "twitch"],
  [/^xing\.com$/, "xing"],
];
// What names each of them, in words of small letters with a space between two:
// its type, but for these.
const ICON_NAMES = {
  x: /twitter|(^| )x( |$)/,
  linkedin: /linked ?in/,
  youtube: /you ?tube/,
  xing: /(^| )xing( |$)/,
  appstore: /app ?store|itunes|(^| )apple( |$)/,
  googleplay: /google|play ?store/,
  appgallery: /app ?gallery|huawei/,
  galaxystore: /galaxy ?store|samsung/,
  microsoftstore: /microsoft|windows/,
  chromewebstore: /(^| )chrome( |$)/,
  firefoxaddons: /firefox/,
};
// The most an icon of theirs has on each side, in CSS pixels.
const ICON_MOST = 64;

function absoluteUrl(raw, base) {
  try {
    const url = new URL(String(raw || "").trim(), base);
    return /^https?:$/.test(url.protocol) ? url.href : "";
  } catch {
    return "";
  }
}

function pathOf(url) {
  try {
    return decodeURIComponent(new URL(url).pathname).toLowerCase();
  } catch {
    return "";
  }
}

// The brand is the site's own name: og:site_name, else the first label of a
// host name (acme.com → acme). Matched against paths and labels, never host
// names, so images served from the brand's own CDN are not all "logos". The end
// of the site's address is no part of its name: with "com" out of "Acme.com"
// every "company" and every other firm's ".com" was the brand's.
function brandTokens(pageUrl, siteName) {
  const tokens = new Set();
  let ends = [];
  try {
    const host = new URL(pageUrl).hostname.replace(/^www\./, "");
    if (!/^[\d.]+$/.test(host) && !host.includes(":")) {
      const [first, ...rest] = host.toLowerCase().split(".");
      tokens.add(first);
      ends = rest;
    }
  } catch {
    // No host name to take a brand from.
  }
  const name = String(siteName || "").toLowerCase().replace(/\.([a-z]+)(?![\p{L}\p{N}])/gu, (whole, end) => (ends.includes(end) ? " " : whole));
  for (const word of name.split(/[^\p{L}\p{N}]+/u)) tokens.add(word);
  return [...tokens].filter((token) => token.length >= 3 && !BRAND_STOPWORDS.has(token));
}

// An app store listing or a social profile, as one canonical URL; share and
// intent links and bare home pages are not the brand's own pages, and neither
// is a link no one would write, which a site can make long to keep the
// patterns here busy.
function brandLink(raw, base) {
  if (String(raw || "").length > 2_000) return null;
  let url;
  try {
    url = new URL(String(raw || "").trim(), base);
  } catch {
    return null;
  }
  if (!/^https?:$/.test(url.protocol)) return null;
  const host = url.hostname.toLowerCase().replace(/^(www|m|mobile)\./, "");
  const id = url.pathname.match(/\/id(\d{5,})/);
  if (/^(apps|itunes)\.apple\.com$/.test(host) && id) {
    // A developer page lists the maker's apps; its id is not an app's.
    const kind = /\/developer\//.test(url.pathname) ? "developer" : "app";
    return { type: "appstore", url: `https://apps.apple.com/${kind}/id${id[1]}` };
  }
  // A package name is letters, digits, dots and underscores, as stores.js
  // classify takes it: anything else, as a line break, a < or a > the address
  // carries escaped, is not a listing.
  const pkg = url.searchParams.get("id");
  if (host === "play.google.com" && url.pathname.startsWith("/store/apps/details") && /^[\w.]+$/.test(pkg || "")) {
    return { type: "googleplay", url: `https://play.google.com/store/apps/details?id=${pkg}` };
  }
  const page = noEndSlashes(url.pathname);
  if (!page || /\/(sharer|share|intent|sharearticle|dialog)(\/|\.|$)|\/pin\/create/i.test(page)) return null;
  const network = host.replace(OF_A_COUNTRY, "");
  for (const [pattern, type] of SOCIAL_HOSTS) {
    if (pattern.test(network)) return { type, url: `https://${host}${page}` };
  }
  return null;
}

// The network or the store an address is on, or "". A share link, its home
// page and any host of its own below the network's, as ads.x.com, count
// too, unlike for brandLink(): the network's icon goes with each of them.
function iconHost(raw, base) {
  let host = "";
  try {
    const url = new URL(String(raw || "").trim(), base);
    if (/^https?:$/.test(url.protocol)) host = url.hostname.toLowerCase();
  } catch {
    // No address.
  }
  for (; host.includes("."); host = host.slice(host.indexOf(".") + 1)) {
    const at = ICON_HOSTS.find(([pattern]) => pattern.test(host));
    if (at) return at[1];
  }
  return "";
}

// The styles the snapshot has of each element, which styleOf below gives by
// their places here.
const STYLES = [...new Set(["visibility", "opacity", "background-color", "overflow-x", "overflow-y", "color", "font-family", "position", "z-index", "background-image", "mask-image", ...OVERLAY_STYLES, "display"])];
const DISPLAY = STYLES.indexOf("display");

// The marks, the look and the links of the page as it stands, read from one
// DOM snapshot on a thread of its own, for as long as the run still has. It
// takes a moment on a real page, but how long it takes is up to what the page
// holds, and on the main thread a page built for it would keep Ctrl-C, a kill
// and the run's own time limit from working. alsoNamed: more names the brand
// goes by, such as the app a store listing named when its maker's domain says
// something else (Things on culturedcode.com).
// screenHeight: how much of the page one screen shows.
async function findLogos(cdp, pageUrl, pageWidth, pageHeight, alsoNamed = "", screenHeight = 900) {
  const stage = await openShare(cdp);
  const snap = await cdp.send("DOMSnapshot.captureSnapshot", {
    computedStyles: STYLES,
    includePaintOrder: true,
  });
  return new Promise((resolve, reject) => {
    let worker;
    const done = (settle, value) => {
      clearTimeout(limit);
      if (worker) worker.terminate();
      settle(value);
    };
    const limit = setTimeout(() => done(reject, pageFailed(`The run's time ran out while the kit read ${pageUrl}, so no kit was made. Try again, or give it more time with --timeout.`, "took too long to read", true)), Math.max(1_000, Math.min(LONGEST_TIMER, timeLeft())));
    // Not by what the error says, which can hold words of the page's.
    const failed = (err) => {
      const large = err && (err.code === "ERR_WORKER_OUT_OF_MEMORY" || err.name === "DataCloneError");
      done(reject, pageFailed(`${pageUrl} ${large ? "is too large to read" : "could not be read"}, so no kit was made.`, large ? "is too large to read" : "ended the kit's read with an error"));
    };
    try {
      worker = new Worker(path.join(__dirname, "logos-thread.js"), { workerData: { snap, pageUrl, pageWidth, pageHeight, alsoNamed, screenHeight, stage } });
    } catch (err) {
      failed(err);
      return;
    }
    worker.once("message", (found) => done(resolve, found));
    worker.once("error", failed);
    worker.once("exit", failed);
  });
}

// What a snapshot holds, on findLogos's thread: it only reads what it is given.
function readSnapshot({ snap, pageUrl, pageWidth, pageHeight, alsoNamed, screenHeight, stage }) {
  const doc = (snap.documents || [])[0];
  const empty = { marks: [], icons: [], images: [], manifest: "", links: [], siteName: "", title: "", lang: "", description: "", challenge: "", brand: { colors: [], fonts: {} }, wordTargets: [] };
  if (!doc || !doc.nodes || !doc.layout) return empty;
  const strings = snap.strings || [];
  const str = (index) => (typeof index === "number" && index >= 0 ? strings[index] || "" : "");
  const nodes = doc.nodes;
  const names = (nodes.nodeName || []).map(str);
  const parents = nodes.parentIndex || [];
  const attrName = once((index) => str(index).toLowerCase());
  const shortValue = once((index) => str(index).slice(0, LONG_VALUE));
  const attrCache = new Map();
  const attrs = (i) => {
    if (!attrCache.has(i)) {
      const out = {};
      const list = (nodes.attributes || [])[i] || [];
      for (let k = 0; k + 1 < list.length; k += 2) {
        const name = attrName(list[k]);
        out[name] = WHOLE_VALUES.has(name) ? str(list[k + 1]) : shortValue(list[k + 1]);
      }
      attrCache.set(i, out);
    }
    return attrCache.get(i);
  };
  const roleOf = (i) => (attrs(i).role || "").toLowerCase();
  // Whether an element's class or id says something: asked of each by itself,
  // since none of these looks for anything with a space in it.
  const hintSays = (work) => {
    const answer = once(work);
    return (a) => Boolean((a.class && answer(a.class)) || (a.id && answer(a.id)));
  };
  const namedMark = hintSays((value) => hasToken(value, MARK_TOKEN));
  const namedLogo = hintSays((value) => hasToken(value, LOGO_TOKEN));
  const namedHeader = hintSays((value) => hasToken(value, HEADER_TOKEN));
  const namedFooter = hintSays((value) => hasToken(value, FOOTER_TOKEN));
  const namedThirdParty = hintSays((value) => THIRD_PARTY.test(value));
  const base = str(doc.baseURL) || str(doc.documentURL) || pageUrl;
  const absolute = once((raw) => absoluteUrl(raw, base));
  const pathIn = once(pathOf);
  const fileIn = once((urlPath) => urlPath.split("/").pop());
  const thirdPartyPath = matches(THIRD_PARTY);
  const saysLogo = matches(LOGO_WORD);
  const layoutIndex = new Map();
  doc.layout.nodeIndex.forEach((nodeIndex, li) => layoutIndex.set(nodeIndex, li));
  const boxOf = (i) => {
    const li = layoutIndex.get(i);
    return li === undefined ? null : doc.layout.bounds[li] || null;
  };
  // Its place in the order the browser paints the page in.
  const paintOf = (i) => (doc.layout.paintOrders || [])[layoutIndex.get(i)] || 0;
  const styleOf = (i, k) => {
    const li = layoutIndex.get(i);
    return li === undefined ? "" : str((doc.layout.styles[li] || [])[k]);
  };
  const currentSrc = new Map();
  const rare = nodes.currentSourceURL;
  if (rare && rare.index) rare.index.forEach((nodeIndex, k) => currentSrc.set(nodeIndex, str(rare.value[k])));
  // Where a link leads: "home", "maybe" where its address has a query or a
  // fragment besides, as /?ref=nav and #top have, "abroad" for the root of
  // another language, or "". The site is the same one with www. and without, by
  // http and by https. The root of a language is home where the page is in it,
  // by its address or by what <html> says it is written in, or where the page
  // does not say: on a page in Turkish, /en is a switch to English, and its flag
  // came back as a logo. But /us is the home of a page in English, too, and a
  // template can say English on any page. The page's own address is home, as a
  // site can move its root on to /europe.
  const siteOf = (url) => (/^https?:$/.test(url.protocol) ? url.host.replace(/^www\./, "") : "");
  const slashed = (at) => (at.endsWith("/") ? at : `${at}/`);
  let page = null;
  try {
    page = new URL(str(doc.documentURL) || pageUrl);
  } catch {
    // A page without an address has no home link either.
  }
  const ownPath = page ? slashed(pathIn(page.href) || page.pathname) : "";
  const language = attrs(names.indexOf("HTML")).lang || "";
  const homeOf = once((raw) => {
    if (raw === undefined) return "";
    let to;
    try {
      to = new URL(raw, base);
    } catch {
      return "";
    }
    if (!page || !siteOf(page) || siteOf(to) !== siteOf(page)) return "";
    const root = to.pathname.match(HOME_PATH);
    if (slashed(to.pathname) !== ownPath) {
      if (!root) return "";
      const places = root.slice(1).filter(Boolean).map((part) => part.toLowerCase());
      const says = language.toLowerCase().split(/[-_]/);
      if (places.length && language && !ownPath.startsWith(slashed(to.pathname)) && !places.some((part) => says.includes(part))) return "abroad";
    }
    return to.search || to.hash || /^\s*#/.test(raw) ? "maybe" : "home";
  });

  // The head and the links: icons, social preview images, the manifest, the
  // site name, and app store and social media pages. Meta tags and JSON-LD
  // first, the links on the page as the fallback.
  const icons = [];
  const images = [];
  const links = [];
  let manifest = "";
  let siteName = "";
  let title = "";
  let challengeScript = false;
  let description = "";
  let ogDescription = "";
  const imageUrls = new Set();
  const linkUrls = new Set();
  const addImage = (property, raw) => {
    const url = absolute(raw);
    if (!url || imageUrls.has(url)) return;
    imageUrls.add(url);
    images.push({ property, url });
  };
  const linkOf = once((raw) => brandLink(raw, base));
  const addLink = (raw, from) => {
    const link = linkOf(raw);
    if (!link || linkUrls.has(link.url)) return;
    linkUrls.add(link.url);
    links.push({ ...link, from });
  };
  const ldJson = [];
  const isChallengeSrc = matches(CHALLENGE_SRC);
  const shortText = once((text) => plainText(text, 200));
  const longText = once((text) => plainText(text, 2_000));
  const titleText = once((text) => plainText(text));
  names.forEach((name, i) => {
    const a = attrs(i);
    if (name === "LINK") {
      const rel = (a.rel || "").toLowerCase();
      const href = absolute(a.href);
      if (!href) return;
      if (/(^|\s)(icon|apple-touch-icon(-precomposed)?|mask-icon)(\s|$)/.test(rel)) {
        icons.push({ rel: plainText(rel, 100), href, sizes: plainText(a.sizes, 100) });
      }
      if (/(^|\s)manifest(\s|$)/.test(rel)) manifest = href;
    } else if (name === "META") {
      const key = (a.property || a.name || a.itemprop || "").toLowerCase();
      const content = a.content || "";
      if (key === "og:site_name") siteName = shortText(content);
      if (key === "description" && !description) description = longText(content);
      if (key === "og:description" && !ogDescription) ogDescription = longText(content);
      if (IMAGE_META.has(key)) addImage(key, content);
      const appId = content.length > 300 ? "" : (content.match(/app-id=([\w.]+)/) || [])[1] || content.trim();
      if ((key === "apple-itunes-app" || key === "al:ios:app_store_id" || key === "twitter:app:id:iphone") && /^\d{5,}$/.test(appId)) {
        addLink(`https://apps.apple.com/app/id${appId}`, "meta");
      }
      if ((key === "google-play-app" || key === "al:android:package" || key === "twitter:app:id:googleplay") && /^[\w.]+\.[\w.]+$/.test(appId)) {
        addLink(`https://play.google.com/store/apps/details?id=${appId}`, "meta");
      }
    } else if (name === "#text" && parents[i] >= 0 && names[parents[i]] === "SCRIPT") {
      if (/ld\+json/i.test(attrs(parents[i]).type || "")) ldJson.push(str((nodes.nodeValue || [])[i]));
    } else if (name === "#text" && parents[i] >= 0 && names[parents[i]] === "TITLE" && !title) {
      title = titleText(str((nodes.nodeValue || [])[i]));
    } else if ((name === "SCRIPT" || name === "IFRAME") && isChallengeSrc(a.src || "")) {
      challengeScript = true;
    }
  });
  const walkLd = (value) => {
    if (Array.isArray(value)) return value.forEach(walkLd);
    if (!value || typeof value !== "object") return;
    const logo = value.logo;
    if (typeof logo === "string") addImage("ld+json:logo", logo);
    else if (logo && typeof logo === "object") addImage("ld+json:logo", logo.url || logo.contentUrl);
    for (const same of [].concat(value.sameAs || [])) addLink(same, "ld+json");
    for (const key of ["@graph", "publisher", "brand", "organization", "author"]) walkLd(value[key]);
  };
  // The same block on many elements says what it says once.
  let ldRead = 0;
  for (const text of [...new Set(ldJson)].slice(0, LD_BLOCKS)) {
    ldRead += text.length;
    if (ldRead > LD_CHARS) break;
    try {
      walkLd(JSON.parse(text));
    } catch {
      // Broken JSON-LD carries nothing usable.
    }
  }
  const linkPlace = nearest(parents, (p) => (names[p] === "FOOTER" ? "footer" : names[p] === "HEADER" || names[p] === "NAV" ? "header" : ""));
  names.forEach((name, i) => {
    if (name !== "A") return;
    addLink(attrs(i).href, linkPlace(parents[i]) || "page");
  });
  if (icons.length === 0) {
    const fallback = absolute("/favicon.ico");
    if (fallback) icons.push({ rel: "default", href: fallback, sizes: "" });
  }

  // Some sites give their slogan for a name, "Acme: ship your agents faster" or
  // "Ship your agents faster | Acme", and then every picture of an agent was the
  // brand's. The name is the part with the fewest words.
  const wordCount = (text) => text.split(/\s+/).length;
  const named = wordCount(siteName) > SITE_NAME_WORDS ? siteName.split(/\s*[|:–—·]\s+|\s+-\s+/).reduce((least, part) => (part && wordCount(part) < wordCount(least) ? part : least)) : siteName;
  const brand = brandTokens(pageUrl, `${named} ${alsoNamed}`);
  const closedBrand = new Set(brand.map((token) => token.replace(/[^\p{L}\p{N}]+/gu, "")));

  // Every ancestor of an <img> or <svg>: a "logo" wrapper around one is
  // captured through the image, not a second time as itself.
  const wrapsImage = new Set();
  const isMarkName = (name) => name === "IMG" || name === "svg";
  names.forEach((name, i) => {
    if (!isMarkName(name)) return;
    for (let p = parents[i]; p >= 0 && !wrapsImage.has(p); p = parents[p]) wrapsImage.add(p);
  });
  const svgAbove = nearest(parents, (p) => names[p] === "svg");
  const insideSvg = (i) => svgAbove(parents[i]);
  const inside = ([x, y, w, h], [bx, by, bw, bh], share) => {
    const cut = Math.max(0, Math.min(x + w, bx + bw) - Math.max(x, bx)) * Math.max(0, Math.min(y + h, by + bh) - Math.max(y, by));
    return cut >= share * w * h;
  };

  const backgroundOf = nearest(parents, (p) => hexOf(styleOf(p, 2)));
  // Whole words that make up the name count too, without what stands between
  // them: a site at vuejs.org says "Vue.js", one at mercedes-benz.com
  // "Mercedes Benz".
  const wordsOf = (text) => text.toLowerCase().split(/[^\p{L}\p{N}]+/u, NAME_WORDS).filter(Boolean);
  const longest = Math.max(0, ...[...closedBrand].map((name) => name.length));
  // The place behind the last word of a name that begins at from, or 0.
  const nameEnd = (words, from) => {
    let end = 0;
    for (let at = from, closed = ""; at < words.length && closed.length < longest; at++) if (closedBrand.has((closed += words[at]))) end = at + 1;
    return end;
  };
  const namesBrand = once((text) => {
    const lower = text.toLowerCase();
    if (brand.some((token) => lower.includes(token))) return true;
    const words = wordsOf(text);
    return words.some((word, from) => nameEnd(words, from));
  });
  // Whether a text calls a thing by that name, as "Acme", "The Acme logo" and
  // "Logo of Acme, white" do, and does not only tell of the brand: "Learn more
  // about Acme on Taste" was on a magazine's logo, "Google logo, an Acme
  // integration" on Google's and "Offrir Le Monde" on the gift beside that
  // paper's own. Before the name stand short words and those for a logo alone.
  const callsIt = once((text) => {
    if (!namesBrand(text)) return false;
    const words = wordsOf(text);
    const first = words.findIndex((word, from) => brand.some((token) => word.includes(token)) || nameEnd(words, from));
    return words.slice(0, Math.max(0, first)).every((word) => word.length <= 3 || LOGO_WORD.test(word));
  });
  // Whether a text is that name, with up to two words more behind it.
  const isTitle = once((text) => {
    const words = text.split(/\s+/, 5).filter(Boolean);
    return words.length > 0 && words.length <= 4 && (namesBrand(words[0]) || closedBrand.has(words.slice(0, 2).join("").toLowerCase()));
  });
  // Whether it is the name and nothing more than a link home says of itself:
  // "Acme", "Acme home", but not "Open the Acme menu" or "Try Acme".
  const isName = once((text) => {
    const words = wordsOf(text);
    let named = false;
    for (let from = 0; from < words.length; ) {
      const end = nameEnd(words, from);
      if (!end && !BESIDE_NAME.test(words[from]) && !LOGO_WORD.test(words[from])) return false;
      named = named || end > 0;
      from = end || from + 1;
    }
    return named;
  });
  // Whether it is the name alone, "Acme" and not "Try Acme".
  const isOnlyName = once((text) => {
    const words = wordsOf(text);
    let at = 0;
    for (let end = 0; at < words.length && (end = nameEnd(words, at)); ) at = end;
    return words.length > 0 && at === words.length;
  });
  // The network or the store a link leads to, or "". A site that is itself such
  // a network links its own mark to itself.
  const ownNetwork = iconHost(pageUrl);
  const networkOf = once((raw) => {
    const type = iconHost(raw, base);
    return type === ownNetwork ? "" : type;
  });
  // Whether a text names that one, but for the brand's own name in it where the
  // brand has that name too, as The GitHub Blog has.
  const namesNetwork = once((type) => {
    const name = ICON_NAMES[type] || new RegExp(type);
    const ofBrand = brand.filter((token) => name.test(token));
    return once((text) => {
      let words = text.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, " ");
      for (const token of ofBrand) words = words.replaceAll(token, " ");
      return name.test(words);
    });
  });
  // Whether a link leads to somebody else's site: to a host that is neither the
  // page's, one above or below it, nor one with the brand's name.
  const elsewhere = once((raw) => {
    let to = "";
    try {
      to = siteOf(new URL(raw, base));
    } catch {
      // No address, so nobody's.
    }
    const here = page ? siteOf(page) : "";
    return Boolean(to && here && to !== here && !to.endsWith(`.${here}`) && !here.endsWith(`.${to}`) && !namesBrand(to));
  });
  const linkAbove = nearest(parents, (p) => (names[p] === "A" ? p + 1 : 0));
  const anchorOf = (i) => (linkAbove(i) || 0) - 1;
  const leadsHome = (link) => (link < 0 ? "" : homeOf(attrs(link).href));
  // The words a visitor reads in each link, and all it says with those that
  // are only for a screen reader, as the "Home" beside a logo often is: in a
  // box of a pixel, faded out or off the page.
  const wordsIn = new Map();
  const toldIn = new Map();
  // The same of each element with words of its own or up to three levels below
  // it, and the first of their places in the page.
  const wordsNear = new Map();
  const unseen = nearest(parents, (p) => {
    const box = boxOf(p);
    if (!box) return 0;
    const cut = [styleOf(p, 3), styleOf(p, 4)].some((v) => v && v !== "visible");
    return (cut && Math.min(box[2], box[3]) <= 1) || parseFloat(styleOf(p, 1)) === 0 ? 1 : 0;
  });
  // The links home that draw a picture by CSS, on a canvas or with the glyph of
  // an icon font, each with the first element that does.
  const draws = new Map();
  // Whether a mark is the sign of the name right behind it: in the closest box
  // that holds both there is that name and nothing more. An app of one page has
  // its logo so, in no link, as there is nowhere to go. An arrow stands behind the
  // name of a menu.
  const beforeName = (i) => {
    for (let p = parents[i], up = 0; p >= 0 && up < 3; p = parents[p], up++) {
      const near = wordsNear.get(p);
      if (near) return near.first > i && isOnlyName(near.words);
    }
    return false;
  };
  const pictured = once((css) => /url\(\s*["']?[^"'#\s)]/i.test(css));
  const saysSign = once((text) => SIGN_WORD.test(text));
  const isSign = (a, file) => [a.class || "", a.id || "", file].some(saysSign);
  names.forEach((name, i) => {
    const box = boxOf(i);
    if (!box || styleOf(i, 0) === "hidden") return;
    const written = str((doc.layout.text || [])[layoutIndex.get(i)]);
    const glyph = Boolean(written.trim()) && GLYPHS.test(written) && !insideSvg(i);
    if (name === "#text" && !glyph) {
      const link = anchorOf(parents[i]);
      const around = boxOf(parents[i]);
      if (insideSvg(i)) return;
      const said = shortText(str((nodes.nodeValue || [])[i]));
      if (!said) return;
      const add = (all) => {
        const had = all.get(link) || "";
        if (had.length <= 200) all.set(link, `${had} ${said}`.trim());
      };
      if (link >= 0) add(toldIn);
      if (!around || Math.min(box[2], box[3], around[2], around[3]) <= 1 || box[0] + box[2] <= 0 || box[1] + box[3] <= 0 || unseen(parents[i])) return;
      if (link >= 0) add(wordsIn);
      for (let p = parents[i], up = 0; p >= 0 && up < 3; p = parents[p], up++) {
        const near = wordsNear.get(p);
        if (!near) wordsNear.set(p, { first: i, words: said });
        else if (near.words.length <= 200) near.words += ` ${said}`;
      }
    } else if (box[2] >= 12 && box[3] >= 10 && (glyph || name === "CANVAS" || pictured(styleOf(i, 9)) || pictured(styleOf(i, 10)))) {
      const link = anchorOf(i);
      if (!leadsHome(link) || draws.has(link)) return;
      // A sign by its own class or by one around it, as an icon font's "fa-home"
      // draws its house in front of nothing. The link itself can be called
      // home-link; one called icon-home is a house.
      for (let p = i, depth = 0; p >= link && depth < 60; p = parents[p], depth++) {
        if (isSign(attrs(p), "") && (p !== link || /ico/i.test(attrs(p).class || ""))) return;
      }
      draws.set(link, i);
    }
  });
  // Whether a class or an id is the name of the brand's logo, "AcmeLogo",
  // "logo-acme" or "acme-logo-icon", and not a component's, "acme-logo-grid".
  const namedOwnLogo = hintSays((value) =>
    value.split(/\s+/, 200).some((token) => {
      const closed = token.length <= 100 ? token.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "") : "";
      return [...closedBrand].some((name) => closed === `logo${name}` || (closed.startsWith(`${name}logo`) && LOGO_PART.test(closed.slice(name.length + 4))));
    }),
  );
  // The words for a drawing that stand in it, as <title> right under <svg>.
  const titleIn = new Map();
  names.forEach((name, i) => {
    if (name !== "#text" || names[parents[i]] !== "title" || names[parents[parents[i]]] !== "svg") return;
    const svg = parents[parents[i]];
    if (!titleIn.has(svg)) titleIn.set(svg, shortText(str((nodes.nodeValue || [])[i])));
  });
  // Whether an element is called a logo, by its class, by its id or by its own
  // name, as a component's <acme-logo> or <p-wordmark> is.
  const calledLogo = (i) => namedLogo(attrs(i)) || (names[i].includes("-") && hasToken(names[i], LOGO_TOKEN));
  const candidates = [];
  const unsure = new Set();
  // Marks in the page body of a first screen that nothing but such a class
  // names: an app without a header has its logo there.
  const byClass = [];
  // What else is known of a mark: the link it is in, whether that leads home,
  // what it stands for there (see siteMarks) and whether nothing around it says
  // header (guessed).
  const about = new Map();
  const logoLinks = new Set();
  // drawn: a link home that draws its logo itself, or the element in it that does.
  const consider = (i, kind, drawn = false) => {
    const name = names[i];
    const own = attrs(i);
    const box = boxOf(i);
    if (!box) return;
    const [x, y, w, h] = box;
    if (!(w >= 12 && h >= 10 && w <= 800 && h <= 400)) return;
    // Off the page (a drawer parked at -9999 px) or not drawn. A closed menu
    // fades its panel to opacity 0 (not inherited, so every element up the
    // tree is checked) or folds it into a box that clips it.
    if (x < 0 || y < 0 || x + w > pageWidth + 1 || y + h > pageHeight + 1) return;
    if (styleOf(i, 0) === "hidden") return;

    const src = kind === "img" ? currentSrc.get(i) || absolute(own.src) : "";
    const srcPath = pathIn(src);
    const link = anchorOf(i);
    const linked = link < 0 ? {} : attrs(link);
    const leads = leadsHome(link);
    const network = link < 0 ? "" : networkOf(linked.href);
    const away = link >= 0 && !leads && !network && elsewhere(linked.href);
    let where = "page";
    let lower = false;
    let inButton = name === "BUTTON" || roleOf(i) === "button";
    const ofButton = [];
    let wrapped = false;
    let thirdParty = namedThirdParty(own) || thirdPartyPath(srcPath);
    for (let p = i, depth = 0; p >= 0 && depth < 60; p = parents[p], depth++) {
      if (p !== i) {
        const parentBox = boxOf(p);
        if (parseFloat(styleOf(p, 1)) === 0) return;
        // <html> and <body> scroll the page rather than clip it, even with
        // overflow-x: hidden and a viewport-high box. A box in a line cuts nothing.
        const clips = names[p] !== "HTML" && names[p] !== "BODY" && styleOf(p, DISPLAY) !== "inline" && [styleOf(p, 3), styleOf(p, 4)].some((v) => v && v !== "visible");
        if (clips && parentBox && !inside(box, parentBox, 0.8)) return;
        const a = attrs(p);
        const role = roleOf(p);
        // The page header is a bar at the top, the page footer the block that
        // ends the page: a <header> around a hero or an article is neither.
        if (where === "page" && parentBox) {
          const [, by, , bh] = parentBox;
          const headerLike = names[p] === "HEADER" || names[p] === "NAV" || role === "banner" || role === "navigation" || namedHeader(a);
          const footerLike = names[p] === "FOOTER" || role === "contentinfo" || namedFooter(a);
          if (headerLike && by <= BAR_DOWN && bh <= 400) where = "header";
          else if (footerLike && by + bh >= pageHeight * 0.9 - 50) where = "footer";
          else if (headerLike && bh <= 400 && by <= 2 * HEADER_DOWN) lower = true;
        }
        // What stands between a mark and its link, that link included, or
        // close around one in none.
        if (link >= 0 ? p >= link : depth <= 3) {
          if (names[p] === "BUTTON" || role === "button") {
            inButton = true;
            ofButton.push(a["aria-label"], a.title);
          }
          if (depth <= 8 && calledLogo(p)) wrapped = true;
        }
        if (depth < 8 && namedThirdParty(a)) thirdParty = true;
      }
    }
    if (thirdParty) return;

    // The brand's name counts in what a reader is told (alt, title, label)
    // and in the file's name; class names often carry a site-wide prefix.
    // Not in the folders above the file: a product page under /things/
    // keeps every picture there, the press logos too, and Apple's logo came
    // back as a Things logo. Asked of each text by itself, since neither looks
    // for anything with a space in it. A sentence is no name, and what a link
    // to somebody else's site says is of that site: "Ask AI about Webflow" was
    // on the icon of OpenAI.
    const upTo = (most) => (text) => text && text.length <= most;
    const told = [own.alt, own.title, own["aria-label"], titleIn.get(i)];
    const labels = told.filter(upTo(NAME_MOST));
    const ofLink = link < 0 || away ? ofButton.filter(upTo(NAME_MOST)) : [linked["aria-label"], linked.title].filter(upTo(NAME_MOST));
    // A name in letters in the header, "Acme" or "Acme Docs", where "Sign up
    // for Acme" is a button in the brand's color. In the footer, GitHub's class
    // for a link says brand, and "GitHub Skills" is one of the menu's.
    const said = link < 0 ? "" : wordsIn.get(link) || "";
    const titled = kind === "css" && where === "header" && isTitle(said);
    // "brand" in a class is a color's name as well, so there it counts only in
    // a link home, or in neither a link nor a button.
    const ofClass = [own.class || "", own.id || ""];
    const file = fileIn(srcPath);
    const inPage = where === "page";
    const atTop = y < BAR_DOWN && Math.min(w, h) >= GUESSED_LEAST;
    const sign = kind !== "css" && link < 0 && (!inPage || atTop) && beforeName(i);
    const logoHit = wrapped || sign || labels.some(saysLogo) || saysLogo(srcPath) || (leads || (link < 0 && !inButton) ? ofClass.some(saysLogo) : ofClass.some((text) => /logo/i.test(text)));
    // A link to #, to /?ref=nav or to the root of another language can be the
    // logo's, a menu's or a switch: it is the logo's where the brand's name or
    // its class says so, and in the header and the footer also where a logo is
    // told of, or where what stands in it is larger than an icon. What looks
    // like a language's root can be a product's, as /su on getir.com, so there
    // the name has to be all that is said.
    const big = w > ICON_MOST || h > ICON_MOST;
    const meant = () =>
      titled || [...labels, ...ofLink, file].some(leads === "maybe" ? namesBrand : isName) || isName(toldIn.get(link) || "") ||
      [...ofLink, linked.class || "", linked.id || ""].some((text) => HOME_WORD.test(text) || saysLogo(text)) || (!inPage && (logoHit || big));
    const homeLink = leads === "home" || (Boolean(leads) && meant());
    // In a link home every mention is of the brand, and in the header or the
    // footer where the mark is in no link.
    const its = homeLink || (link < 0 && !inPage);
    const named = its ? namesBrand : callsIt;
    const itselfNamed = titled || (its ? told.filter(upTo(OWN_NAME_MOST)) : labels).some(named) || namesBrand(file);
    const brandHit = sign || itselfNamed || ofLink.some(named);
    if (kind === "css" && !drawn && !calledLogo(i) && (inButton || link >= 0) && !homeLink && !titled) return;
    if (inButton && !homeLink && !logoHit && (kind === "css" || ![...labels, ...ofLink].some(isName))) return;
    // An icon beside the words of a link to another page is that link's, though
    // its title names the brand: an arrow stood behind "Acme Games".
    if (link >= 0 && !homeLink && !network && !big && !itselfNamed && !logoHit && !ofLink.some(isName)) return;
    const words = homeLink ? said : "";
    const otherWords = Boolean(words) && !namesBrand(words);
    const guessed = (homeLink || sign) && inPage && (lower || y < HEADER_DOWN) && w <= GUESSED_WIDTH && h <= GUESSED_HEIGHT;
    if (guessed) where = "header";
    const keep =
      where === "header" ? homeLink || brandHit || logoHit
      : where === "footer" ? homeLink || brandHit
      : brandHit && logoHit;
    const classOnly = !keep && where === "page" && y < screenHeight && !drawn && !network && !away && !labels.length && [i, parents[i], parents[parents[i]]].some((p) => p >= 0 && namedOwnLogo(attrs(p)));
    if (!(keep || classOnly) || (drawn && (otherWords || where !== "header"))) return;
    // Beside other words in the header's link home stands the icon of a menu's
    // entry, or a crest beside the name of a public body in letters.
    const crest = otherWords && where === "header" && Math.min(w, h) > ENTRY_MOST;
    // An icon that nothing but its place names: its link leads home, or stands
    // in a box called logo. A small one where nothing says header is a flag or an
    // arrow before it is a logo, and one drawn by CSS the house of a menu.
    const bare = !big && !crest && !brandHit && !(link >= 0 ? logoHit || isName(toldIn.get(link) || "") : labels.some(saysLogo) || saysLogo(srcPath) || ofClass.some(saysLogo));
    if (bare && (drawn || (guessed && Math.min(w, h) < GUESSED_LEAST))) return;

    // A mark in a link to a network or a store is mostly that one's icon or
    // badge, however its title or its link's names the brand: "Go to the
    // LinkedIn page of Acme" made three icons a hospital's logos. The site's own
    // logo can lead there too, as an app's to its listing and a tool's to its
    // repository. So one is left out where it names the network, in what a
    // reader is told of it, its file, its class or its id, or, where it does not
    // name the brand itself, in what its link says. One of an icon's size counts
    // in no footer, where such icons stand. Elsewhere it can be either, and so
    // can one that names no brand, and a picture in the footer that does not say
    // it is a logo, as a photo of an Instagram feed: each of these counts only
    // where the header and the footer have no other. So does one in a link to
    // any other site that does not say both, an icon in no link in a box called
    // logo, as the phone beside it, and in a link home what is called a house, a
    // flag or an arrow and is larger than an icon, what stands beside the word
    // "Home", and in the footer what stands beside any words but the brand's name.
    let doubt = false;
    let entry = false;
    if (network) {
      const small = !big;
      const toldOf = [linked["aria-label"] || "", linked.title || ""];
      if ((small && where === "footer") || [...labels, file, own.class || "", own.id || "", ...(itselfNamed ? [] : toldOf)].some(namesNetwork(network))) return;
      doubt = small || !brandHit || (where === "footer" && !logoHit);
    } else if (away) {
      doubt = !brandHit || !logoHit;
    } else if (link < 0) {
      doubt = bare && where !== "page";
    } else if (homeLink && !itselfNamed && !logoHit) {
      const house = !drawn && isSign(own, file);
      if (house && !big) return;
      if (house || SAYS_HOME.test(words)) doubt = true;
      else if (otherWords && where === "header") entry = !crest;
      else if (otherWords) doubt = true;
    }
    // The colour it sits on as CSS has it: the first element up from it with
    // a background, white when none has one. The cut's own pixels have the
    // last word (captureLogos): CSS says white under a logo on a hero photo.
    const mark = { kind, where, x, y, w, h, src, alt: plainText(own.alt), background: backgroundOf(i) || "#ffffff", backendNodeId: (nodes.backendNodeId || [])[i] };
    (classOnly ? byClass : candidates).push(mark);
    about.set(mark, { link, home: homeLink, bare, entry, guessed: guessed || drawn, named: brandHit, called: [...labels, ...ofLink].some(isName) });
    if (doubt) unsure.add(mark);
    if (link >= 0 && !bare) logoLinks.add(link);
  };
  names.forEach((name, i) => {
    if (name === "IMG") consider(i, "img");
    else if (name === "svg") {
      if (!insideSvg(i)) consider(i, "svg");
    } else if (!wrapsImage.has(i) && (namedMark(attrs(i)) || calledLogo(i))) consider(i, "css");
  });
  // How surely a mark in the header or the footer is the site's own, 0 the most:
  // what a link home holds, what stands in no link or has the brand's name and
  // nothing more on it, an icon in a link home that nothing names, and all else.
  // An icon in one link with a logo is its sign.
  const levelOf = (mark) => {
    const { home, link, bare, called } = about.get(mark);
    return home ? (bare && !logoLinks.has(link) ? 2 : 0) : link < 0 || called ? 1 : 3;
  };
  // Of the marks there, the site's own. Where a link home holds its logo, what
  // stands in a link to another page is a section's or a product's: the paper's
  // gift offer, the PHP 8.6 release. Not so with the brand's name alone on it,
  // as the logo of a help site leads to the firm's main one, and one can lead to
  // /tr/ana-sayfa: an icon that leads home beside it is a house, an arrow or a
  // search. Beside a logo in a link home such an icon can be its sign, but one of
  // a flag's size is the page's own language in a switch. And an icon beside the
  // words of a menu's entry is that entry's.
  const siteMarks = (marks) => {
    const plain = marks.filter((mark) => !about.get(mark).entry);
    const best = Math.min(...plain.map(levelOf), 4);
    if (best === 0) return plain.filter((mark) => levelOf(mark) < 2 || (levelOf(mark) === 2 && Math.min(mark.w, mark.h) >= GUESSED_LEAST));
    if (best === 1) return plain.filter((mark) => levelOf(mark) === 1);
    return best === 2 ? plain : marks;
  };
  const certain = (where, guessed) => candidates.filter((c) => c.where === where && !unsure.has(c) && about.get(c).guessed === guessed);
  // A header without a picture of its own logo: the link home can draw it. The
  // link is cut out whole, as the name often stands beside the drawing.
  if (![...certain("header", false), ...certain("header", true)].some((c) => !about.get(c).entry)) {
    for (const [link, i] of draws) {
      const [, , w, h] = boxOf(link) || [0, 0, 0, 0];
      consider(w >= 12 && h >= 10 ? link : i, "css", true);
    }
  }
  // The header's own marks, or else those of one link home that nothing says is
  // the header's: with the brand's name before one without, then the first down
  // the page. A menu's entry is the last resort.
  const ofHeader = certain("header", false);
  const guesses = certain("header", true).sort((a, b) => about.get(b).named - about.get(a).named || about.get(a).bare - about.get(b).bare || a.y - b.y || a.x - b.x);
  const header =
    guesses.length && !ofHeader.some((c) => !about.get(c).entry) ? guesses.filter((c) => about.get(c).link === about.get(guesses[0]).link) : siteMarks(ofHeader);
  const sure = [...header, ...siteMarks(certain("footer", false)), ...certain("page", false)];
  const found = sure.some((c) => c.where !== "page") ? sure : candidates.length || byClass.length > 2 ? candidates : byClass;

  // Header marks first, then the footer, then the page, in each the surest
  // first and then top to bottom.
  // One file per image, even when a page loads it twice under a build hash
  // (acme-logo.IozOd3nk.png is acme-logo.png), and one per drawn logo (a
  // "brand" link and the "brand" text inside it). The later <img> copies of
  // a mark's picture file are kept with it (copies, the first COPIES_MAX), in
  // the same order: one whose picture came takes the mark's place when the
  // mark's own did not show (see captureLogos), as when the header's request for a logo failed
  // and the same logo in the footer, marked lazy, was asked for again later
  // and came.
  const rank = { header: 0, footer: 1, page: 2 };
  found.sort((a, b) => rank[a.where] - rank[b.where] || levelOf(a) - levelOf(b) || a.y - b.y || a.x - b.x);
  const byKey = new Map();
  const marks = [];
  const fileKey = once((src) => fileIn(pathIn(src)).replace(/\.[a-z0-9_-]{6,12}(?=\.[a-z0-9]+$)/i, ""));
  for (const c of found) {
    const key =
      c.kind === "img" && c.src
        ? fileKey(c.src)
        : `${c.kind}:${c.where}:${Math.round(c.w)}x${Math.round(c.h)}`;
    const mark = byKey.get(key);
    if (mark) {
      if (mark.copies && mark.copies.length < COPIES_MAX) mark.copies.push(c);
      continue;
    }
    if (marks.some((m) => m.where === c.where && inside([c.x, c.y, c.w, c.h], [m.x - 1, m.y - 1, m.w + 2, m.h + 2], 1))) continue;
    byKey.set(key, c);
    marks.push(c.kind === "img" && c.src ? Object.assign(c, { copies: [] }) : c);
    if (marks.length >= LOGO_MAX) break;
  }
  // What lies over the page says nothing of the brand: a cookie bar's button is
  // often its vendor's color, and a dialog can wait unseen, at an opacity of 0.
  const overlays = overlaysOf(doc, strings, (li, k) => str((doc.layout.styles[li] || [])[STYLES.indexOf(OVERLAY_STYLES[k])]), pageWidth, screenHeight, stage);
  keepAround(overlays, doc, marks.filter((mark) => mark.where === "header").map((mark) => mark.backendNodeId), screenHeight * 0.5);
  const over = nearest(parents, (p) => overlays.has(p));

  const challenge = marks.length === 0 && (CHALLENGE_TITLE.test(title) || (challengeScript && pageHeight < 1200)) ? title || "a bot check" : "";
  return {
    marks,
    icons,
    images,
    manifest,
    links,
    siteName,
    title,
    lang: language,
    description: description || ogDescription,
    challenge,
    brand: brandLook(names, parents, roleOf, boxOf, styleOf, paintOf, over, pageWidth, pageHeight),
    wordTargets: wordTargets(names, parents, roleOf, boxOf, styleOf, over, nodes.backendNodeId || [], pageWidth, pageHeight),
  };
}

// The brand's look as the page draws it: the colours of its buttons and
// headings, of the links in its text, its header and footer backgrounds and
// its large surfaces, and its heading and body typefaces. Only solid colours
// count: a 10% tint behind a card is not a brand colour. Buttons and links
// count only in colour: white, grey and black ones (a language switch,
// footer links) say nothing of the brand. A link's colour is that of its words:
// where they have one of their own, the link keeps the browser's blue, and nobody
// sees that.
const solidHex = (css) => hexOf(css, 0.9);

const colourful = (hex) => {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16));
  return Math.max(r, g, b) - Math.min(r, g, b) >= 40;
};

// A button in the brand's color, from 40 px wide: a round search button in
// that color is often the only place a site shows it besides its logo.
function isBrandButton(name, role, background, w, h) {
  return (name === "BUTTON" || name === "A" || role === "button") && Boolean(background) && colourful(background) && w >= 40 && w <= 600 && h >= 24 && h <= 120;
}

// What the page stands on, a solid color or "". Every element with one lies
// over those painted before it, so it is, of the colors that take up the whole
// page, the one that begins to be painted last: as one element, or as a header,
// a main part and a footer that each have it. Only what is inside the page
// counts, as a menu can wait beside it. The body's color goes on behind the
// whole page where <html> has none, however short the body is. With no such
// color it is the one that covers most of the page, and at least half of it,
// where a box inside another of its color, or beside one, counts once: a page
// left on the browser's white has no ground, nor has one with a colored band
// across it, however many boxes the band is built of.
const GROUND_ACROSS = 0.9;
const GROUND_DOWN = 0.95;
function pageGround(names, parents, boxOf, styleOf, paintOf, over, pageWidth, pageHeight) {
  const root = names.indexOf("HTML");
  const rootColor = root < 0 ? "" : solidHex(styleOf(root, 2));
  // Seen through altogether: so is all that is in it.
  const unseen = nearest(parents, (p) => parseFloat(styleOf(p, 1)) === 0);
  const large = [];
  names.forEach((name, i) => {
    const box = boxOf(i);
    const hex = box && name !== "#text" ? solidHex(styleOf(i, 2)) : "";
    if (!hex || styleOf(i, 0) === "hidden" || unseen(i) || over(i)) return;
    const whole = i === root || (name === "BODY" && !rootColor);
    const [x, y, w, h] = whole ? [0, 0, pageWidth, pageHeight] : box;
    const top = Math.max(0, y);
    const across = Math.min(pageWidth, x + w) - Math.max(0, x);
    const down = Math.min(pageHeight, y + h) - top;
    if (across >= pageWidth * 0.5 && down > 0) large.push({ hex, top, across, down, paint: whole ? -1 : paintOf(i) });
  });
  large.sort((a, b) => a.top - b.top || b.down - a.down);
  // How much of the page's height and of its area each color takes up.
  const covers = (boxes) => {
    const colors = new Map();
    for (const { hex, top, across, down, paint } of boxes) {
      const had = colors.get(hex) || { hex, down: 0, area: 0, end: 0, paint };
      const more = Math.max(0, top + down - Math.max(top, had.end));
      colors.set(hex, { hex, down: had.down + more, area: had.area + more * across, end: Math.max(had.end, top + down), paint: Math.min(had.paint, paint) });
    }
    return [...colors.values()];
  };
  const under = covers(large.filter(({ across }) => across >= pageWidth * GROUND_ACROSS)).filter(({ down }) => down >= pageHeight * GROUND_DOWN);
  if (under.length) return under.reduce((last, one) => (one.paint >= last.paint ? one : last)).hex;
  const [most] = covers(large.filter(({ down }) => down >= 80)).sort((a, b) => b.area - a.area);
  return most && most.area >= pageWidth * pageHeight * 0.5 ? most.hex : "";
}

function brandLook(names, parents, roleOf, boxOf, styleOf, paintOf, over, pageWidth, pageHeight) {
  const tally = new Map();
  const add = (role, hex, weight = 1) => {
    if (!hex) return;
    if (!tally.has(role)) tally.set(role, new Map());
    tally.get(role).set(hex, (tally.get(role).get(hex) || 0) + weight);
  };
  const family = once((css) => plainText(String(css || "").split(",")[0].replace(/["']/g, ""), 200));
  const fonts = {};
  const linkAround = nearest(parents, (p) => (names[p] === "A" ? p : 0));
  const inks = new Map();
  names.forEach((name, i) => {
    const box = name === "#text" && boxOf(i);
    const link = box && box[2] > 0 && box[3] > 0 && linkAround(i);
    if (link && !inks.has(link)) inks.set(link, styleOf(i, 5));
  });
  let header = "";
  let footer = "";
  names.forEach((name, i) => {
    const box = boxOf(i);
    if (name === "#text" || !box || !(box[2] > 0 && box[3] > 0)) return;
    if (styleOf(i, 0) === "hidden" || parseFloat(styleOf(i, 1)) === 0 || over(i)) return;
    const [, y, w, h] = box;
    const role = roleOf(i);
    const background = solidHex(styleOf(i, 2));
    if (name === "H1" || name === "H2") {
      add("heading", solidHex(styleOf(i, 5)));
      if (!fonts.heading) fonts.heading = family(styleOf(i, 6));
    }
    if (name === "P" && !fonts.body) fonts.body = family(styleOf(i, 6));
    if (isBrandButton(name, role, background, w, h)) add("button", background);
    const linkColour = name === "A" && !background && /^(P|LI)$/.test(names[parents[i]] || "") ? solidHex(inks.get(i)) : "";
    if (linkColour && colourful(linkColour)) add("link", linkColour);
    if (background && w >= pageWidth * 0.5 && h >= 80) add("surface", background, w * h);
    if (background && !header && (name === "HEADER" || role === "banner") && y <= 120 && h <= 400) header = background;
    if (background && (name === "FOOTER" || role === "contentinfo") && y + h >= pageHeight * 0.9 - 50) footer = background;
  });
  const top = (role, n) => [...(tally.get(role) || new Map()).entries()].sort((p, q) => q[1] - p[1]).slice(0, n).map(([hex]) => hex);
  const colors = [];
  const push = (role, hexes) => {
    for (const hex of hexes) if (hex && !colors.some((c) => c.hex === hex)) colors.push({ hex, role });
  };
  push("button", top("button", 2));
  push("heading", top("heading", 1));
  push("link", top("link", 1));
  push("header", [header]);
  push("footer", [footer]);
  push("surface", top("surface", 3));
  // The list above can file the page's ground under the header or footer.
  return { colors: colors.slice(0, 8), fonts, background: pageGround(names, parents, boxOf, styleOf, paintOf, over, pageWidth, pageHeight) };
}

// The page's own words, for copy that has to say what the product is: its
// headings in reading order (not the footer's column titles or a menu's)
// and what its filled buttons say, top of the page first. Only what a
// visitor can see counts, so a heading in a closed menu stays out. The
// snapshot picks the elements; their text is read as the page renders it
// (innerText), because a snapshot's text pieces lose the line breaks and the
// spaces between them.
function wordTargets(names, parents, roleOf, boxOf, styleOf, over, backendIds, pageWidth, pageHeight) {
  const within = (test) => {
    const above = nearest(parents, (p) => test(names[p], roleOf(p)));
    return (i) => above(parents[i]);
  };
  const inFooter = within((name, role) => name === "FOOTER" || role === "contentinfo");
  const inChrome = within((name, role) => name === "FOOTER" || name === "NAV" || role === "contentinfo" || role === "navigation");
  // A filled button: its own solid background, unlike what it sits on.
  const groundAbove = nearest(parents, (p) => solidHex(styleOf(p, 2)));
  const ground = (i) => groundAbove(parents[i]) || "#ffffff";
  const visible = (i) => {
    const box = boxOf(i);
    if (!box || !(box[2] > 0 && box[3] > 0) || over(i)) return false;
    const [x, y, w, h] = box;
    if (x + w <= 0 || y + h <= 0 || x >= pageWidth || y >= pageHeight) return false;
    for (let p = i, depth = 0; p >= 0 && depth < 60; p = parents[p], depth++) {
      if (styleOf(p, 0) === "hidden" || parseFloat(styleOf(p, 1)) === 0) return false;
    }
    return true;
  };
  const headings = [];
  const buttons = [];
  names.forEach((name, i) => {
    if (/^H[1-3]$/.test(name)) {
      if (headings.length < 30 && visible(i) && !inChrome(i)) headings.push({ kind: "heading", tag: name.toLowerCase(), backendNodeId: backendIds[i] });
      return;
    }
    const role = roleOf(i);
    if (name !== "BUTTON" && name !== "A" && role !== "button") return;
    const box = boxOf(i);
    const fill = solidHex(styleOf(i, 2));
    if (!box || !fill || fill === ground(i) || !(box[2] >= 40 && box[2] <= 400 && box[3] >= 24 && box[3] <= 80)) return;
    if (buttons.length < 30 && visible(i) && !inFooter(i)) buttons.push({ kind: "cta", y: box[1], backendNodeId: backendIds[i] });
  });
  buttons.sort((a, b) => a.y - b.y);
  return [...headings, ...buttons];
}

// "Build faster Build faster": a heading that holds its words twice, one
// copy drawn and one for an effect or a screen reader, says them once.
function sayOnce(text) {
  const mid = (text.length - 1) / 2;
  return Number.isInteger(mid) && text[mid] === " " && text.slice(0, mid) === text.slice(mid + 1) ? text.slice(0, mid) : text;
}

const INNER_TEXT = `function () { return String(this.innerText || this.textContent || ""); }`;

// How long a page's words are read for once the run's time is up: a tab
// that answers gives all of them in a moment.
const WORDS_GRACE = 5_000;

// The page's headings and button labels, read while the tab answers, also
// once the run's time is up, for a few seconds more then. A call the tab
// does not answer ends it, since every other call would wait as long: sixty
// of them would be a minute past the run's limit. Each call waits only what
// is left of that time, a second at least, and none starts once it is up,
// so the read ends a second past it at most. unread says why some were not
// read, for the kit's notes: "time" when the time ran out, "tab" when the
// tab stopped answering, "" when all were read.
async function readWords(cdp, targets) {
  const headings = [];
  const ctas = [];
  const until = Date.now() + Math.max(WORDS_GRACE, timeLeft());
  const waitLeft = () => Math.max(1_000, Math.min(30_000, until - Date.now()));
  let unread = "";
  for (const target of targets) {
    if (headings.length >= 12 && ctas.length >= 6) break;
    if (Date.now() >= until) {
      unread = "time";
      break;
    }
    let text = "";
    try {
      const { object } = await cdp.send("DOM.resolveNode", { backendNodeId: target.backendNodeId }, waitLeft());
      if (!object || !object.objectId) continue;
      if (Date.now() >= until) {
        unread = "time";
        break;
      }
      const { result } = await cdp.send("Runtime.callFunctionOn", { objectId: object.objectId, functionDeclaration: INNER_TEXT, returnByValue: true }, waitLeft());
      text = plainText(sayOnce(plainText((result && result.value) || "", 2_000)), 200);
    } catch (err) {
      if (err.timedOut || err.closed) {
        unread = outOfTime() ? "time" : "tab";
        break;
      }
      // A node the page has replaced since the snapshot: its words are skipped.
      continue;
    }
    if (text.length < 2) continue;
    // A language switch ("EN", "pt-BR") is a button, not something to say.
    if (target.kind === "cta" && /^[a-z]{2}([-_][a-z]{2})?$/i.test(text)) continue;
    if (target.kind === "heading" && headings.length < 12 && !headings.some((h) => h.text === text)) headings.push({ tag: target.tag, text });
    if (target.kind === "cta" && ctas.length < 6 && !ctas.some((c) => c.toLowerCase() === text.toLowerCase())) ctas.push(text);
  }
  return { headings, ctas, unread };
}

// The box where the mark is actually painted. Layout bounds ignore CSS
// transforms, so a logo inside a scaled product mockup was cut from the
// wrong place (the mockup's window buttons came back as "the logo"). When
// the node is gone by now (a header that re-creates its logo when the page
// returns to the top), the snapshot's layout box stands in. Of a picture that the
// boxes around it cut, as a header that shows its logo in two pieces does, it is the
// part they let show: the rest is an empty place in the cut.
const LET_SHOW = `function () {${OWN_MEMBER}
  const [parentOf, boxOf, slotOf] = [own(Node, "parentNode"), own(Element, "getBoundingClientRect"), own(Element, "assignedSlot")];
  const hostOf = own(ShadowRoot, "host");
  const part = [-1e9, -1e9, 1e9, 1e9];
  let { position } = getComputedStyle(this);
  let at = this;
  for (let up = 0; at && up < 200; up++) {
    at = (at instanceof Element && slotOf(at)) || (at instanceof ShadowRoot ? hostOf(at) : parentOf(at));
    if (!(at instanceof Element)) continue;
    if (at === document.body || at === document.documentElement) break;
    const style = getComputedStyle(at);
    // What is placed by itself is cut by the box it is placed in and those around that.
    const holds = style.transform !== "none" || style.filter !== "none" || (position !== "fixed" && style.position !== "static");
    if (/^(?:absolute|fixed)$/.test(position) && !holds) continue;
    position = style.position;
    if ((style.overflowX === "visible" && style.overflowY === "visible") || /^(?:inline|contents)$/.test(style.display)) continue;
    const box = boxOf(at);
    part[0] = Math.max(part[0], box.left);
    part[1] = Math.max(part[1], box.top);
    part[2] = Math.min(part[2], box.right);
    part[3] = Math.min(part[3], box.bottom);
  }
  return part;
}`;
async function letShow(cdp, mark) {
  try {
    return await inOwnWorld(cdp, async (executionContextId) => {
      const { object } = await cdp.send("DOM.resolveNode", { backendNodeId: mark.backendNodeId, executionContextId });
      const { result } = await cdp.send("Runtime.callFunctionOn", { objectId: object.objectId, functionDeclaration: LET_SHOW, returnByValue: true });
      return Array.isArray(result.value) && result.value.every(Number.isFinite) ? result.value : null;
    });
  } catch {
    return null;
  }
}
async function paintedBox(cdp, mark, scrollY) {
  try {
    const { quads = [] } = await cdp.send("DOM.getContentQuads", { backendNodeId: mark.backendNodeId });
    if (quads.length > 0) {
      const xs = quads.flatMap((q) => [q[0], q[2], q[4], q[6]]);
      const ys = quads.flatMap((q) => [q[1], q[3], q[5], q[7]]);
      const boxed = (left, top, right, bottom) => ({ x: left, y: top + scrollY, w: right - left, h: bottom - top });
      const whole = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
      const box = boxed(...whole);
      if (!(box.w >= 12 && box.h >= 10)) return null;
      const part = await letShow(cdp, mark);
      const shown = part && boxed(...whole.map((edge, i) => (i < 2 ? Math.max : Math.min)(edge, part[i])));
      return shown && shown.w >= 12 && shown.h >= 10 && (box.w - shown.w > 1 || box.h - shown.h > 1) ? shown : box;
    }
  } catch {
    // A detached node: fall back to the layout box below.
  }
  return { x: mark.x, y: mark.y, w: mark.w, h: mark.h };
}

// The logo alone, as it stands once the page has settled. Before each
// capture the page's finite animations are finished (a header logo still
// fading in would be caught half see-through), and every element painting
// into the capture is hidden unless it is the mark, inside it, around it
// (its ancestors paint the ground), or a ground behind it (a hero image under
// a see-through header). Without that, the margin cut a line of text under
// one shop's logo in half, caught the tops of the buttons under another's,
// and an open popup's backdrop greyed a third one's header. What lies above
// the mark is found by stacking order, with every element made hit-testable
// for the moment it takes; everything is put back after the capture. A web
// component is looked into, as a page's own script can: the consent dialog of
// one vendor is in one, and its backdrop greyed three logos of 36. It is done
// in the kit's own world, and what an element has is asked of the browser's own
// interfaces, as a form gives its fields by their names before anything of its
// own. A page can have any number of components, so what lies over the mark is
// looked for in 50 of them.
const COMPONENTS_MOST = 50;
const ISOLATE_MARK = `function (r) {${OWN_MEMBER}
  const mark = this;
  const [parentOf, treeOf, holds] = ["parentNode", "getRootNode", "contains"].map((name) => own(Node, name));
  const [boxOf, slotOf, innerOf, show] = ["getBoundingClientRect", "assignedSlot", "shadowRoot", "scrollIntoView"].map((name) => own(Element, name));
  const hostOf = own(ShadowRoot, "host");
  const [allOf, allIn] = [Document, DocumentFragment].map((type) => own(type, "querySelectorAll"));
  const [hitsOf, hitsIn] = [Document, ShadowRoot].map((type) => own(type, "elementsFromPoint"));
  const styles = [HTMLElement, SVGElement].map((type) => [type, own(type, "style")]);
  const nameOf = own(Element, "localName");
  try {
    for (const animation of own(Document, "getAnimations")(document)) {
      const timing = animation.effect && animation.effect.getComputedTiming();
      if (timing && isFinite(timing.endTime)) animation.finish();
    }
  } catch {}
  // What the mark is in, out of the components too, whose edge contains() does
  // not see past. A closed one is known from inside alone.
  const around = new Set();
  const closed = new Map();
  const above = (node) => (node instanceof ShadowRoot ? hostOf(node) : (node instanceof Element && slotOf(node)) || parentOf(node));
  for (let node = above(mark); node && !around.has(node); node = above(node)) {
    around.add(node);
    if (node instanceof ShadowRoot) closed.set(hostOf(node), node);
  }
  const treeIn = (el) => innerOf(el) || closed.get(el);
  const [sx, sy] = [scrollX, scrollY];
  const over = new Set();
  // A veil that lets clicks through is named by no list, so everything takes them
  // meanwhile. By a sheet a script makes, as a page's own rules can forbid a
  // <style> that comes later.
  const probe = new CSSStyleSheet();
  const probed = [];
  const letHit = (tree) => {
    const sheets = own(tree === document ? Document : ShadowRoot, "adoptedStyleSheets")(tree);
    probe.replaceSync("*{pointer-events:auto!important}");
    sheets.push(probe);
    probed.push(sheets);
  };
  try {
    show(mark, { block: "center", inline: "center", behavior: "instant" });
    const { left, top, width, height } = boxOf(mark);
    // A tree's list ends at the mark or at what it is in. In a component's list
    // stand the elements of the trees around it as well, and a mark put into its
    // slot is one of them.
    let looked = 0;
    const look = (tree) => {
      if (++looked > ${COMPONENTS_MOST}) return;
      try {
        letHit(tree);
      } catch {}
      for (const el of (tree === document ? hitsOf : hitsIn)(tree, left + width / 2, top + height / 2)) {
        const other = treeOf(el) !== tree;
        if (holds(mark, el) || (other && around.has(el))) return;
        if (other) continue;
        const inner = treeIn(el);
        if (around.has(el)) return inner && around.has(inner) ? look(inner) : undefined;
        over.add(el);
        if (inner) look(inner);
      }
    };
    look(document);
  } catch {}
  for (const sheets of probed) {
    const at = sheets.lastIndexOf(probe);
    if (at >= 0) sheets.splice(at, 1);
  }
  scrollTo(sx, sy);
  const at = boxOf(mark);
  const [rx, ry] = [r.x - scrollX, r.y - scrollY];
  const hidden = [];
  // The whole document, as some covers are put beside its body.
  const trees = [document];
  for (const tree of trees) {
    for (const el of (tree === document ? allOf : allIn)(tree, "*")) {
      if (holds(mark, el)) continue;
      const inner = treeIn(el);
      if (inner) trees.push(inner);
      const [, styleOf] = styles.find(([type]) => el instanceof type) || [];
      if (around.has(el) || !styleOf) continue;
      // What lies above it is hidden whatever its own box is: that of a dialog
      // is not its backdrop's, and that of a component can have no size. Of the
      // rest, what is in the cut and is not the ground under the whole mark, and
      // a pixel or two past the cut too, as a drawing can reach out of its box.
      if (!over.has(el)) {
        const b = boxOf(el);
        if (!b.width || !b.height || b.right <= rx - 2 || b.left >= rx + r.w + 2 || b.bottom <= ry - 2 || b.top >= ry + r.h + 2) continue;
        if (b.left <= at.left + 1 && b.top <= at.top + 1 && b.right >= at.right - 1 && b.bottom >= at.bottom - 1) continue;
      }
      // What is in a component can say that it is visible itself, and a closed one
      // does not let itself be looked into: there the whole of it is made clear.
      const style = styleOf(el);
      for (const [name, value] of over.has(el) || inner || nameOf(el).includes("-") ? [["visibility", "hidden"], ["opacity", "0"]] : [["visibility", "hidden"]]) {
        hidden.push([style, name, value, style.getPropertyValue(name), style.getPropertyPriority(name)]);
      }
    }
  }
  // The name stands beside the sign as a text of the link that holds both, as in
  // <a><svg></svg>Acme</a>, on 7 of 60 makers' sites: no element of its own to
  // hide, and the cut held its first letter. So the words of all that the mark is
  // in are made clear, those a gradient draws with that gradient, and the mark's
  // own keep their look, which they would take from there.
  const lookOf = (el) => getComputedStyle(el);
  const change = (style, name, value) => hidden.push([style, name, value, style.getPropertyValue(name), style.getPropertyPriority(name)]);
  const styleFor = (el) => (styles.find(([type]) => el instanceof type) || [])[1];
  const words = ["-webkit-text-fill-color", "-webkit-text-stroke-color", "text-shadow"];
  if (styleFor(mark)) {
    const look = lookOf(mark);
    for (const name of words) {
      const value = look.getPropertyValue(name);
      change(styleFor(mark)(mark), name, value === look.color ? "currentcolor" : value);
    }
  }
  for (const el of around) {
    if (!(el instanceof Element) || !styleFor(el)) continue;
    const style = styleFor(el)(el);
    for (const name of words) change(style, name, name === "text-shadow" ? "none" : "transparent");
    change(style, "text-decoration-line", "none");
    if (/^text(, text)*$/.test(lookOf(el).getPropertyValue("-webkit-background-clip"))) {
      change(style, "background-image", "none");
      change(style, "background-color", "transparent");
    }
  }
  window.easybrandkitRestore = () => {
    for (const [style, name, , value, priority] of hidden) {
      if (value) style.setProperty(name, value, priority);
      else style.removeProperty(name);
    }
    window.easybrandkitRestore = null;
  };
  for (const [style, name, value] of hidden) style.setProperty(name, value, "important");
  return hidden.length;
}`;

async function isolateMark(cdp, mark, rect) {
  try {
    const { object } = await inOwnWorld(cdp, (executionContextId) => cdp.send("DOM.resolveNode", { backendNodeId: mark.backendNodeId, executionContextId }));
    if (!object || !object.objectId) return;
    await cdp.send("Runtime.callFunctionOn", {
      objectId: object.objectId,
      functionDeclaration: ISOLATE_MARK,
      arguments: [{ value: rect }],
      returnByValue: true,
    });
    await sleep(150);
  } catch {
    // The logo is cut as it stands. What was hidden is put back all the same: the
    // answer alone can have come too late.
  }
}

async function restorePage(cdp) {
  const expression = "window.easybrandkitRestore && window.easybrandkitRestore()";
  await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression })).catch(() => {});
}

// A PNG text chunk that names the file a site's logo cut. Tools reading the
// kit can tell a logo from an app icon by it: a small header logo cut at 8x
// can come out square and pass for one.
const CRC_TABLE = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
function crc32(buf) {
  let c = 0xffffffff;
  for (const byte of buf) c = CRC_TABLE[(c ^ byte) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function tagPng(png, keyword, text) {
  if (png.length < 33 || png.toString("ascii", 12, 16) !== "IHDR") return png;
  const data = Buffer.from(`${keyword}\0${text}`, "latin1");
  const chunk = Buffer.alloc(12 + data.length);
  chunk.writeUInt32BE(data.length, 0);
  chunk.write("tEXt", 4, "ascii");
  data.copy(chunk, 8);
  chunk.writeUInt32BE(crc32(chunk.subarray(4, 8 + data.length)), 8 + data.length);
  return Buffer.concat([png.subarray(0, 33), chunk, png.subarray(33)]);
}

// The mark's box where it comes to rest. ISOLATE_MARK finishes the page's
// finite animations before the capture, so a box measured before that can be
// stale: the box is measured after them too, and again until it holds still
// (a logo moved by script). One capture held only the left third of a header
// icon, at the capture's edge.
const FINISH_ANIMATIONS = `(() => {
  try {
    document.getAnimations().forEach((a) => {
      const t = a.effect && a.effect.getComputedTiming();
      if (t && isFinite(t.endTime)) a.finish();
    });
  } catch (e) {}
})()`;
async function restingBox(cdp, mark, scrollY) {
  await cdp.send("Runtime.evaluate", { expression: FINISH_ANIMATIONS }).catch(() => {});
  await sleep(150);
  let box = await paintedBox(cdp, mark, scrollY);
  for (let i = 0; box && i < 8; i++) {
    await sleep(200);
    const next = await paintedBox(cdp, mark, scrollY);
    if (!next) break;
    const still = ["x", "y", "w", "h"].every((k) => Math.abs(next[k] - box[k]) < 1);
    box = next;
    if (still) break;
  }
  return box;
}

// Each mark is brought to the middle of the screen and cut out there, as a
// visitor sees it. Cut from beyond the screen, the page is drawn on a screen
// as tall as itself, so a cookie bar fixed to the bottom lands on the
// footer, right over its logo. On the screen, whatever floats over the mark
// is in the frame and hidden with the rest.
const CENTER_MARK = `function () { this.scrollIntoView({ block: "center", inline: "center", behavior: "instant" }); }`;
async function bringIntoView(cdp, mark) {
  try {
    const { object } = await cdp.send("DOM.resolveNode", { backendNodeId: mark.backendNodeId });
    if (object && object.objectId) {
      await cdp.send("Runtime.callFunctionOn", { objectId: object.objectId, functionDeclaration: CENTER_MARK });
      await sleep(300);
    }
  } catch {
    // A detached node: its layout box is cut from wherever it was drawn.
  }
  return (await metrics(cdp)).scrollY;
}

// A header that slides away as the page is scrolled down does not always come
// back once it is at its top again: lumc.nl's stayed at top: -81px there for
// the 4 s it was watched. So before the walk down the page (see kit.js) the
// look of what holds the header's marks is noted, each mark's and that of
// all around it up to the header, as the page shows them to someone who comes
// to it, and where no mark is in the header after the walk, each of them
// that looks otherwise is given that look back. Not the boxes that hold the
// rest of the page too, taller than a header is (see readSnapshot): their
// height grows as the page loads more. A logo that is still fading in as it is
// noted is shown whole first, and what hides one that the page is yet to show
// is not noted. An animation the page holds still stays where it is held: a
// header can be led by one, a script moving it as the page is scrolled, and at
// that one's end it is away. It is kept in the kit's own world.
//
// What an element has is asked of the browser's own interfaces: a form gives
// its fields by their names before anything of its own, and the walk up from
// one with a field named parentElement went on without end.
const OF_ELEMENT = `
  const own = (type, name) => Object.getOwnPropertyDescriptor(type.prototype, name).get;
  const [parentOf, nameOf, isThere, styleOf] = [own(Node, "parentElement"), own(Element, "localName"), own(Node, "isConnected"), own(HTMLElement, "style")];
  const { getAttribute, getBoundingClientRect, getAnimations } = Element.prototype;`;
const HEADER_LOOK = ["position", "top", "right", "bottom", "left", "margin-top", "display", "visibility", "opacity", "transform", "translate", "scale", "height", "max-height", "overflow-x", "overflow-y", "clip-path", "z-index"];
const HEADER_MARKS = 1_000;
const NOTE_HEADER = `(() => {${OF_ELEMENT}
  const says = (el, pattern) => ["class", "id"].some((name) => (getAttribute.call(el, name) || "").split(/\\s+/, 200).some((token) => token.length <= 100 && pattern.test(token)));
  const isHeader = (el) => /^(header|nav)$/.test(nameOf.call(el)) || /^(banner|navigation)$/i.test(getAttribute.call(el, "role") || "") || says(el, ${HEADER_TOKEN});
  const noted = new Map();
  for (const mark of [...document.querySelectorAll("img, svg, [class*=logo i], [class*=brand i], [id*=logo i], [id*=brand i]")].slice(0, ${HEADER_MARKS})) {
    const { width, height, top, bottom, left, right } = getBoundingClientRect.call(mark);
    if (!(width >= 12 && height >= 10) || bottom <= 0 || top + scrollY > 520 || right <= 0 || left >= innerWidth) continue;
    const around = [];
    let header = false;
    for (let el = mark; el && el !== document.body && getBoundingClientRect.call(el).height <= 400; el = parentOf.call(el)) {
      around.push(el);
      header = header || isHeader(el);
    }
    if (!header) continue;
    for (const el of around) {
      if (noted.has(el)) continue;
      for (const one of getAnimations.call(el)) if (one.playState === "running" && one.effect && isFinite(one.effect.getComputedTiming().endTime)) one.finish();
      const look = getComputedStyle(el);
      noted.set(el, ${JSON.stringify(HEADER_LOOK)}.map((name) => [name, look.getPropertyValue(name)]).filter(([name, value]) => !["display none", "visibility hidden", "opacity 0"].includes(name + " " + value)));
    }
  }
  globalThis.easybrandkitHeader = noted;
})()`;
const HEADER_BACK = `((put) => {${OF_ELEMENT}
  const changed = [];
  for (const [el, noted] of globalThis.easybrandkitHeader || []) {
    const now = getComputedStyle(el);
    const other = noted.filter(([name, was]) => now.getPropertyValue(name) !== was);
    if (isThere.call(el) && other.length) changed.push([el, other]);
  }
  for (const [el, other] of put ? changed : []) {
    const style = el instanceof HTMLElement ? styleOf.call(el) : el.style;
    for (const [name, was] of [["transition", "none"], ["animation", "none"], ...other]) style.setProperty(name, was, "important");
  }
  return changed.length;
})`;
// A page that does not answer in time, or has moved on, is read as it stands.
const inHeader = (cdp, expression) =>
  inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { expression, returnByValue: true, contextId }, 5_000)).then(
    ({ result }) => (result && result.value) || 0,
    () => 0,
  );
const noteHeader = (cdp) => inHeader(cdp, NOTE_HEADER);
// How many of them look otherwise now, and how many were given their look back.
const headerAway = (cdp) => inHeader(cdp, `${HEADER_BACK}(false)`);
const putHeaderBack = (cdp) => inHeader(cdp, `${HEADER_BACK}(true)`);

// The SVG file an <img> showed, as the browser loaded it: no second request,
// and nothing fetched from here at an address the page gave. "" when the
// image is not an SVG file or its text is gone.
async function svgSource(cdp, src) {
  const data = String(src || "").match(/^data:image\/svg\+xml(;[^,]*)?,(.*)$/is);
  try {
    if (data) return /;base64/i.test(data[1] || "") ? Buffer.from(data[2], "base64").toString("utf8") : decodeURIComponent(data[2]);
    if (!/\.svg$/.test(pathOf(src))) return "";
    const { frameTree } = await cdp.send("Page.getFrameTree");
    const { content = "", base64Encoded } = await cdp.send("Page.getResourceContent", { frameId: frameTree.frame.id, url: src });
    return base64Encoded ? Buffer.from(content, "base64").toString("utf8") : content;
  } catch {
    return "";
  }
}

// The mark's vector when the page draws it as SVG (an inline <svg>, or an
// <img> of an SVG file), cleaned by the first step of svgclean.js, SVG_FILE.
// That runs in a JavaScript world of the kit's own (see inOwnWorld), since a
// page can change the builtins of its own world and so switch off what is
// dropped there. svg is "" where there is none, and why the word SVG_FILE
// gives for it where the drawing itself is the reason, else "".
const SVG_LIMIT = 2_000_000;
async function vectorOf(cdp, mark) {
  const none = { svg: "", why: "" };
  if (mark.kind !== "svg" && mark.kind !== "img") return none;
  try {
    const text = mark.kind === "img" ? await svgSource(cdp, mark.src) : null;
    if (text === "" || (text && text.length > SVG_LIMIT)) return none;
    const { object } = await inOwnWorld(cdp, (executionContextId) => cdp.send("DOM.resolveNode", { backendNodeId: mark.backendNodeId, executionContextId }));
    if (!object || !object.objectId) return none;
    const { result } = await cdp.send("Runtime.callFunctionOn", {
      objectId: object.objectId,
      functionDeclaration: SVG_FILE,
      arguments: [{ value: text }],
      returnByValue: true,
      awaitPromise: true,
    });
    // As it is written, so the checks read what the file holds: with no
    // control character and nothing unseen raw in it (see text.js xmlText),
    // where Chrome's serializer wrote a page's escapes raw into a logo's
    // title and text, which a terminal ran where the file was shown.
    const svg = xmlText(String((result && result.value) || ""));
    const why = Object.hasOwn(WHY_NONE, svg) ? svg : svg.startsWith("<svg") && svg.length <= SVG_LIMIT && holdsCode(svg) ? "unknown" : "";
    return why || !svg.startsWith("<svg") || svg.length > SVG_LIMIT ? { svg: "", why } : { svg, why };
  } catch {
    return none;
  }
}

// Writes the mark's vector (vectorOf()) as file in dir: the file name, or ""
// for none, and in notes why there is none where the drawing says so, with
// easybrandkit named: in a brand kit's own files "this kit" would be the
// brand's. A file that cannot be written fails the run: what it has of the
// file would otherwise go into the kit.
async function saveVector(cdp, mark, dir, file, notes = [], vector = null) {
  const { svg, why } = vector || (await vectorOf(cdp, mark));
  if (why) notes.push(`${file.replace(/\.svg$/, ".png")} has no vector beside it: ${WHY_NONE[why].replace("this kit", "easybrandkit")}.`);
  if (!svg) return "";
  fs.writeFileSync(path.join(dir, file), svg + "\n", { flag: "wx" });
  return file;
}

// Whether an <img> mark shows its picture: one whose picture did not load,
// as one the kit's proxy refused or a server did not have, shows the
// browser's own broken picture and its alt text instead, which is no logo.
// Asked in the kit's own world, whose image properties are the browser's
// own; a mark that cannot be asked about is taken as it stands.
const LOADED = "function () { return !(this.complete && this.naturalWidth === 0); }";
// What an <img> mark says of its picture as fn, run on it, gives it, or
// null when it cannot be asked.
async function askPicture(cdp, mark, fn) {
  try {
    const { object } = await inOwnWorld(cdp, (executionContextId) => cdp.send("DOM.resolveNode", { backendNodeId: mark.backendNodeId, executionContextId }));
    if (!object || !object.objectId) return null;
    const { result } = await cdp.send("Runtime.callFunctionOn", { objectId: object.objectId, functionDeclaration: fn, returnByValue: true });
    return result ? result.value : null;
  } catch {
    return null;
  }
}
async function pictureShown(cdp, mark) {
  if (mark.kind !== "img") return true;
  return (await askPicture(cdp, mark, LOADED)) !== false;
}

// Whether a copy of a mark's picture file (see findLogos) has its picture
// whole: one still on its way, or that cannot be asked about, is not taken
// in the mark's place.
const CAME = "function () { return this.complete && this.naturalWidth > 0; }";
const pictureCame = async (cdp, copy) => (await askPicture(cdp, copy, CAME)) === true;

// Each mark with a margin of its real background (12 px, or as much of it as holds
// that alone), scaled so the short side reaches 240 px and the long side about
// 1000 px (at most 8x). The files are
// logo-01.png, logo-02.png … in dir, in the order of the marks, with
// logo-01.svg next to a mark the page draws as SVG. An <img> whose picture
// did not load is no mark: the first copy of its picture file on the page
// whose picture came is cut out in its place (see findLogos), and when none
// gives the logo, its address goes into unshown, for the kit to tell why it
// did not load (see kit.js readPage). Without the copy, on Chrome 155, a
// logo whose header picture's request failed and whose footer copy, marked
// lazy, came on a later request was missing from the kit, which said that
// no logo was found on the page. Why a mark drawn as SVG has no vector goes
// into notes, for the kit's own. A mark that is one saved already is left out
// (savedBefore()): it leaves no file and no note, and stands in seen alone,
// which holds every logo found in the order of the marks, as the brand's name
// and the logo's color are read from all of them (see kit.js readPage).
async function captureLogos(cdp, marks, dir, pageWidth, pageHeight, unshown = [], notes = [], seen = []) {
  const written = [];
  const kept = { dir, written, seen, notes, drawn: [] };
  await cdp.send("DOM.getDocument", { depth: 0 });
  for (const own of marks) {
    let mark = own;
    if (!(await pictureShown(cdp, own))) {
      mark = null;
      for (const copy of own.copies || []) {
        if (await pictureCame(cdp, copy)) {
          mark = copy;
          break;
        }
      }
      if (!mark) {
        if (own.src) unshown.push(own.src);
        continue;
      }
    }
    const before = seen.length;
    await cutOut(cdp, mark, pageWidth, pageHeight, kept);
    if (mark !== own && seen.length === before && own.src) unshown.push(own.src);
  }
  return written;
}

// Whether a logo is one saved before it: its vector is the same, byte for
// byte, on a ground of the same kind, light or dark, or, where it has none,
// its cut is. The first one stays, so the header's before the footer's. On
// the other kind of ground the cut shows the mark there, and it is saved. So
// is one on a solid ground after one over a picture, whose cut holds a part
// of that picture. drawn is the vector and the cut of each logo saved, by its
// place in written.
function savedBefore(logo, svg, png, written, drawn) {
  return drawn.some((had, k) => {
    if (!svg) return !had.svg && had.png.equals(png);
    return had.svg === svg && isDark(written[k].background) === isDark(logo.background) && !(written[k].onPicture && !logo.onPicture);
  });
}

// The mark cut out as captureLogos says, added to seen, and to written with
// its files unless it was saved before, or nothing when it gives no logo.
async function cutOut(cdp, mark, pageWidth, pageHeight, { dir, written, seen, notes, drawn }) {
  const scrollY = await bringIntoView(cdp, mark);
  const box = await restingBox(cdp, mark, scrollY);
  if (!box) return;
  const within = (margin) => {
    const x = Math.max(0, box.x - margin);
    const y = Math.max(0, box.y - margin);
    const width = Math.min(pageWidth - x, box.w + 2 * margin);
    const height = Math.min(pageHeight - y, box.h + 2 * margin);
    return { x, y, width, height, scale: Math.min(8, Math.max(2, 240 / height, 1000 / width)) };
  };
  const take = async (margin) => {
    const at = within(margin);
    const shot = await capture(cdp, at.x, at.y, at.width, at.height, at.scale);
    const png = tagPng(Buffer.from(shot.data || "", "base64"), "Source", "easybrandkit logo");
    if (png.length < 33) return null;
    // What the cut sits on, read from its own pixels along the sides where
    // the margin is whole.
    const ground = groundOf(png, Math.round(Math.min(4, margin) * at.scale), {
      top: box.y - margin >= 0,
      left: box.x - margin >= 0,
      bottom: box.y + box.h + margin <= pageHeight,
      right: box.x + box.w + margin <= pageWidth,
    });
    return { png, ground, onPicture: Boolean(ground && !ground.solid), at };
  };
  const { x, y, width, height } = within(LOGO_MARGIN);
  if (!(width > 0 && height > 0)) return;
  await isolateMark(cdp, mark, { x, y, w: width, h: height });
  let cut;
  try {
    cut = await take(LOGO_MARGIN);
    // A mark in the page body on a picture is an event's or a campaign's lockup
    // (Stripe Sessions, white over a photo), not the brand's logo.
    if (!cut || (cut.onPicture && mark.where === "page")) return;
    // A header no higher than its logo, a round bar over a picture: the margin held
    // a piece of what ends there, and the ground was that picture's.
    const margin = evenMargin(cut.png, cut.at, box);
    if (margin >= MARGIN_LEAST && margin < LOGO_MARGIN) cut = (await take(margin)) || cut;
  } finally {
    await restorePage(cdp);
  }
  // A header or footer logo over a hero picture stays, but the color that is not
  // the ground could be the picture's as well as the logo's, so it gives no logo
  // color.
  const { png, ground, onPicture } = cut;
  const background = ground ? ground.hex : mark.background;
  const color = onPicture ? "" : logoInk(png, background);
  const file = `logo-${String(written.length + 1).padStart(2, "0")}.png`;
  const logo = {
    file,
    svg: "",
    where: mark.where,
    kind: mark.kind,
    background,
    onPicture,
    width: png.readUInt32BE(16),
    height: png.readUInt32BE(20),
    color,
    src: mark.src,
    alt: mark.alt,
  };
  const vector = await vectorOf(cdp, mark);
  // The vector of a header's logo is worth having where its cut shows nothing.
  if ((!vector.svg || mark.where === "page") && isBlank(png)) return;
  seen.push(logo);
  if (savedBefore(logo, vector.svg, png, written, drawn)) return;
  fs.writeFileSync(path.join(dir, file), png, { flag: "wx" });
  logo.svg = await saveVector(cdp, mark, dir, file.replace(/\.png$/, ".svg"), notes, vector);
  written.push(logo);
  drawn.push({ svg: vector.svg, png });
}

// The pixels of a PNG as Chrome writes it: 8-bit RGB or RGBA, not
// interlaced. Null for anything else.
function decodePng(png) {
  let pos = 8;
  let width = 0;
  let height = 0;
  let channels = 0;
  const idat = [];
  while (pos + 8 <= png.length) {
    const len = png.readUInt32BE(pos);
    const type = png.toString("ascii", pos + 4, pos + 8);
    const data = png.subarray(pos + 8, pos + 8 + len);
    if (type === "IHDR") {
      if (data[8] !== 8 || data[12] !== 0 || (data[9] !== 2 && data[9] !== 6)) return null;
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      channels = data[9] === 6 ? 4 : 3;
    } else if (type === "IDAT") idat.push(data);
    pos += 12 + len;
  }
  if (!width || !height || !idat.length) return null;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const stride = width * channels;
  const pixels = Buffer.alloc(height * stride);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)];
    for (let x = 0; x < stride; x++) {
      const v = raw[y * (stride + 1) + 1 + x];
      const a = x >= channels ? pixels[y * stride + x - channels] : 0;
      const b = y > 0 ? pixels[(y - 1) * stride + x] : 0;
      const c = x >= channels && y > 0 ? pixels[(y - 1) * stride + x - channels] : 0;
      let p = v;
      if (filter === 1) p = v + a;
      else if (filter === 2) p = v + b;
      else if (filter === 3) p = v + ((a + b) >> 1);
      else if (filter === 4) {
        const pa = Math.abs(b - c);
        const pb = Math.abs(a - c);
        const pc = Math.abs(a + b - 2 * c);
        p = v + (pa <= pb && pa <= pc ? a : pb <= pc ? b : c);
      }
      pixels[y * stride + x] = p & 0xff;
    }
  }
  return { width, height, pixel: (x, y) => pixels.subarray(y * stride + x * channels, y * stride + x * channels + 3) };
}

// How much of a picture, from 0 to 1, is the color most of it has: 1 for one that
// cannot be read. open: a row of points, across of them on each line over the whole
// picture, "1" for each that is to count. They alone are looked at where they are a
// tenth of all or more.
function oneColor(png, open = "", across = 1) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return 1;
  }
  if (!image) return 1;
  const down = open.length / across;
  const points = [...open].flatMap((one, i) => (one === "1" ? [[Math.floor((((i % across) + 0.5) * image.width) / across), Math.floor(((Math.floor(i / across) + 0.5) * image.height) / down)]] : []));
  const looked = open && points.length >= open.length / 10 ? points : Array.from({ length: image.width * image.height }, (_, i) => [i % image.width, Math.floor(i / image.width)]);
  const counts = new Map();
  for (const [x, y] of looked) {
    const [r, g, b] = image.pixel(x, y);
    const color = ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3);
    counts.set(color, (counts.get(color) || 0) + 1);
  }
  return Math.max(0, ...counts.values()) / looked.length;
}

// How much of a picture, from 0 to 1, has an edge in it: of each two points beside or below
// each other on a grid over it, those with a pixel between them that is another than the
// next by more than it is on a ground that goes softly from one color to another. open:
// as above, and not empty. With fewer than a tenth of them, all count.
const EDGE = 8;
function edgesIn(png, open, across) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return 0;
  }
  if (!image) return 0;
  const { width, height } = image;
  const down = open.length / across;
  const all = open.split("1").length - 1 < open.length / 10;
  const counts = (i) => i < open.length && (all || open[i] === "1");
  const placeOf = (i) => [Math.floor((((i % across) + 0.5) * width) / across), Math.floor(((Math.floor(i / across) + 0.5) * height) / down)];
  const far = (x, y, x2, y2) => {
    const other = image.pixel(x2, y2);
    return image.pixel(x, y).some((value, k) => Math.abs(value - other[k]) > EDGE);
  };
  const edge = ([x, y], [x2, y2]) => {
    for (const on = x === x2 ? [0, 1] : [1, 0]; x < x2 || y < y2; x += on[0], y += on[1]) if (far(x, y, x + on[0], y + on[1])) return true;
    return false;
  };
  let [pairs, found] = [0, 0];
  for (let i = 0; i < open.length; i++) {
    for (const other of (i + 1) % across ? [i + 1, i + across] : [i + across]) {
      if (!counts(i) || !counts(other)) continue;
      pairs++;
      if (edge(placeOf(i), placeOf(other))) found++;
    }
  }
  return pairs ? found / pairs : 0;
}

// How much of a picture, from 0 to 1, is another than it was on one before it: of the
// fields of a grid over both, those with a pixel that differs by more than a still one
// does. open: as above. Null where the two are not of one size.
const STILL = 2;
function changedIn(png, before, open, across) {
  let pair;
  try {
    pair = [decodePng(png), decodePng(before)];
  } catch {
    return null;
  }
  const [now, was] = pair;
  if (!now || !was || now.width !== was.width || now.height !== was.height) return null;
  const { width, height } = now;
  const down = open.length / across;
  const all = open.split("1").length - 1 < open.length / 10;
  const counted = [...open].flatMap((one, i) => (all || one === "1" ? [i] : []));
  const far = (x, y) => {
    const then = was.pixel(x, y);
    return now.pixel(x, y).some((value, k) => Math.abs(value - then[k]) > STILL);
  };
  const others = new Set();
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) if (far(x, y)) others.add(Math.floor((x * across) / width) + across * Math.floor((y * down) / height));
  return counted.filter((i) => others.has(i)).length / counted.length;
}

// Whether a cut shows nothing but its ground, a color or one that runs into
// another: what stood there had faded out for the next of a row, or is as white
// as the page. A drawing of any kind has edges, where the color a few pixels on
// is another one.
const EDGE_AWAY = 8;
const EDGE_LEAST = 24;
const EDGES_FEW = 0.0005;
function isBlank(png) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return false;
  }
  if (!image) return false;
  let left = (image.width * image.height * EDGES_FEW) / 4;
  for (let y = 0; y < image.height; y += 2) {
    for (let x = 0; x < image.width; x += 2) {
      const [r, g, b] = image.pixel(x, y);
      for (const [nx, ny] of [[x + EDGE_AWAY, y], [x, y + EDGE_AWAY]]) {
        if (nx >= image.width || ny >= image.height) continue;
        const [nr, ng, nb] = image.pixel(nx, ny);
        if (Math.abs(r - nr) + Math.abs(g - ng) + Math.abs(b - nb) >= EDGE_LEAST && --left < 0) return false;
      }
    }
  }
  return true;
}

// The color a logo is drawn in: the most common color of the cut that is
// not its background, read from the pixels, so a logo drawn in the brand's
// pink says pink whether it is an SVG fill, an image or a font. Edge pixels
// blend into the background and spread over many shades; the fill does not.
function logoInk(png, background) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return "";
  }
  if (!image) return "";
  const ground = [1, 3, 5].map((k) => parseInt(background.slice(k, k + 2), 16));
  const shades = new Map();
  let seen = 0;
  for (let y = 0; y < image.height; y += 2) {
    for (let x = 0; x < image.width; x += 2) {
      const [r, g, b] = image.pixel(x, y);
      seen++;
      if (Math.abs(r - ground[0]) + Math.abs(g - ground[1]) + Math.abs(b - ground[2]) < 60) continue;
      const key = ((r >> 4) << 8) | ((g >> 4) << 4) | (b >> 4);
      const shade = shades.get(key) || { n: 0, r: 0, g: 0, b: 0 };
      shade.n++;
      shade.r += r;
      shade.g += g;
      shade.b += b;
      shades.set(key, shade);
    }
  }
  let top = null;
  for (const shade of shades.values()) if (!top || shade.n > top.n) top = shade;
  if (!top || top.n < seen * 0.02) return "";
  return "#" + [top.r, top.g, top.b].map((v) => Math.round(v / top.n).toString(16).padStart(2, "0")).join("");
}

// What a cut sits on, from its pixels: the middle color of the band along
// its edges, and whether that band is one solid color (nine in ten of its
// pixels close to the middle one). A photo or a pattern is not. Only the
// sides given are read, since a mark at the page's edge has no margin there.
// Null when no side is left or the PNG cannot be read.
function groundOf(png, band, sides = { top: true, right: true, bottom: true, left: true }) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return null;
  }
  if (!image) return null;
  const { width, height } = image;
  const depth = Math.max(1, Math.min(band, Math.floor(Math.min(width, height) / 4)));
  const step = Math.max(1, Math.floor(Math.max(width, height) / 300));
  const samples = [];
  for (let k = 0; k < depth; k += Math.max(1, Math.floor(depth / 4))) {
    for (let x = 0; x < width; x += step) {
      if (sides.top) samples.push(image.pixel(x, k));
      if (sides.bottom) samples.push(image.pixel(x, height - 1 - k));
    }
    for (let y = depth; y < height - depth; y += step) {
      if (sides.left) samples.push(image.pixel(k, y));
      if (sides.right) samples.push(image.pixel(width - 1 - k, y));
    }
  }
  if (samples.length < 16) return null;
  const middle = [0, 1, 2].map((c) => samples.map((p) => p[c]).sort((p, q) => p - q)[samples.length >> 1]);
  const near = samples.filter((p) => Math.abs(p[0] - middle[0]) + Math.abs(p[1] - middle[1]) + Math.abs(p[2] - middle[2]) < 48).length;
  return { hex: "#" + middle.map((v) => v.toString(16).padStart(2, "0")).join(""), solid: near >= samples.length * 0.9 };
}

// The widest margin around a mark, in whole pixels of the page, that holds nothing
// but its ground, as its cut with LOGO_MARGIN shows it: each pixel further out the
// ground goes on without a step, along all four sides and from one to the next,
// and so does the last row of pixels. 0 where it does not even right beside the
// mark: one over a picture or a pattern, or whose own shadow goes past its box. A
// side that the page cuts short counts as far as it goes.
function evenMargin(png, { x, y, scale }, box) {
  let image;
  try {
    image = decodePng(png);
  } catch {
    return 0;
  }
  if (!image) return 0;
  const { width, height } = image;
  const step = Math.max(1, Math.round(scale));
  const differ = (a, b) => Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1]), Math.abs(a[2] - b[2])) > GROUND_STEP;
  // The colors along the sides of the box that lies so far around the mark's, each
  // a pixel of the page from the next. A side off the cut is not there.
  const around = (far) => {
    const put = (at, size) => Math.min(size - 1, Math.max(0, Math.floor(at * scale)));
    const [left, right] = [put(box.x - far - x, width), put(box.x + box.w + far - x, width)];
    const [top, bottom] = [put(box.y - far - y, height), put(box.y + box.h + far - y, height)];
    const along = (from, to, pixel) => {
      const line = [];
      for (let at = from; at <= to; at += step) line.push([...pixel(at)]);
      return line;
    };
    return [
      box.y - far >= y && along(left, right, (at) => image.pixel(at, top)),
      (box.y + box.h + far - y) * scale < height + 1 && along(left, right, (at) => image.pixel(at, bottom)),
      box.x - far >= x && along(top, bottom, (at) => image.pixel(left, at)),
      (box.x + box.w + far - x) * scale < width + 1 && along(top, bottom, (at) => image.pixel(right, at)),
    ];
  };
  const seen = [];
  for (let half = 1; half <= 2 * LOGO_MARGIN; half++) {
    const sides = around(half / 2);
    const even = sides.every((side, k) => {
      if (!side) return true;
      // The side a pixel closer to the mark begins a pixel later.
      const closer = half > 2 && seen[half - 3][k];
      return !side.some((color, i) => i > 0 && differ(color, side[i - 1])) && !(closer && closer.some((color, i) => differ(color, side[Math.min(side.length - 1, i + 1)])));
    });
    if (!even) return Math.floor((half - 1) / 2);
    seen.push(sides);
  }
  return LOGO_MARGIN;
}

module.exports = { STYLES, findLogos, readSnapshot, noteHeader, headerAway, putHeaderBack, captureLogos, saveVector, readWords, brandLink, brandTokens, tagPng, logoInk, isBlank, oneColor, edgesIn, changedIn, groundOf, CHALLENGE_TITLE, LOADED };
