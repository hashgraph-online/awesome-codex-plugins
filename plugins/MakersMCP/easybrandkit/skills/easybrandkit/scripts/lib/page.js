"use strict";

// Reading a page as the browser draws it: its size, a walk from top to
// bottom so lazy and scroll-revealed parts render, floating overlays hidden,
// and screenshots that wait for their pictures.

const { timeLeft, sleep } = require("./time");
const { inOwnWorld } = require("./chrome");

const STEP_PAUSE_MS = 350;

async function metrics(cdp) {
  const m = await cdp.send("Page.getLayoutMetrics");
  const viewport = m.cssLayoutViewport || m.layoutViewport || {};
  const visual = m.cssVisualViewport || m.visualViewport || {};
  const content = m.cssContentSize || m.contentSize || {};
  return {
    width: Math.max(1, Math.floor(viewport.clientWidth || 0)),
    viewportHeight: Math.max(1, Math.floor(viewport.clientHeight || 0)),
    scrollY: Math.max(0, Math.floor(visual.pageY || 0)),
    height: Math.max(1, Math.ceil(content.height || 0)),
  };
}

// What the nearest of an element and those above it says, by what own says
// of each one (something truthy), asked once per element: a page can nest its
// elements as deep as it likes, and a walk up from each of them would then
// hold the one thread that answers Ctrl-C and the run's own time limit.
function nearest(parents, own) {
  const known = new Map();
  return (start) => {
    const passed = [];
    let said;
    for (let at = start; at >= 0; at = parents[at]) {
      if (known.has(at)) {
        said = known.get(at);
        break;
      }
      passed.push(at);
      said = own(at);
      if (said) break;
    }
    for (const at of passed) known.set(at, said);
    return said;
  };
}

function wheel(cdp, x, y, deltaY) {
  return cdp.send("Input.dispatchMouseEvent", { type: "mouseWheel", x, y, deltaX: 0, deltaY });
}

// The places across the screen, of its left edge, its middle and its right edge,
// at which a turn of the wheel goes to the page itself. Not where a thing stands
// that takes it: a map or a scene zooms by it, and a list, a table in a box of its
// own or a page within the page scrolls. A large svg counts too, as a map drawn in one
// zooms. Turned over them as the page was walked, a globe came out as a blur of one
// sea, and a table without its first rows. Nor
// where such a thing lies on the pointer's way over the page, turn px of it down or
// up: a browser scrolls by the turn at once and can tell the page of it afterwards,
// and then what came under the pointer hears it.
const WHEEL_PLACES = `((turn) => {
  const y = innerHeight / 2;
  const around = (el) => el.parentElement || el.getRootNode().host;
  const takes = (el) => {
    if (el === document.body || el === document.documentElement) return false;
    if (/^(?:canvas|iframe|object|embed|frame)$/i.test(el.tagName)) return true;
    if (el.localName === "svg" && !el.ownerSVGElement && el.clientWidth >= innerWidth * 0.4 && el.clientHeight >= innerHeight * 0.4) return true;
    const style = getComputedStyle(el);
    return style.touchAction === "none" || (el.scrollHeight > el.clientHeight + 1 && /^(?:auto|scroll)$/.test(style.overflowY));
  };
  const under = (x) => {
    let el = document.elementFromPoint(x, y);
    for (let inner = el; inner && inner.shadowRoot; ) {
      inner = inner.shadowRoot.elementFromPoint(x, y);
      if (!inner || inner === el) break;
      el = inner;
    }
    return el;
  };
  const free = (x) => {
    for (let el = under(x); el; el = around(el)) if (takes(el)) return false;
    return true;
  };
  // What is pinned to the screen does not come under the pointer by a turn.
  const pinned = (el) => {
    for (; el; el = around(el)) if (getComputedStyle(el).position === "fixed") return true;
    return false;
  };
  const places = [8, Math.floor(innerWidth / 2), document.documentElement.clientWidth - 9].filter(free);
  const [from, to] = turn < 0 ? [y + Math.max(turn, -scrollY), y] : [y, y + turn];
  const met = new Set();
  const look = (root) => {
    for (const el of root.querySelectorAll("*")) {
      if (el.shadowRoot) look(el.shadowRoot);
      const r = el.getBoundingClientRect();
      if (r.height < 2 || r.bottom <= from || r.top >= to) continue;
      const over = places.filter((x) => !met.has(x) && r.left <= x && r.right > x);
      if (over.length && takes(el) && !pinned(el)) for (const x of over) met.add(x);
    }
  };
  if (places.length) look(document);
  return places.filter((x) => !met.has(x));
})`;
async function wheelPlaces(cdp, width, turn) {
  const { result } = await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression: `${WHEEL_PLACES}(${Math.round(turn)})`, returnByValue: true, timeout: 4_000 }, 5_000)).catch(() => ({}));
  const found = result && Array.isArray(result.value) ? result.value : [];
  return found.slice(0, 3).filter((x) => typeof x === "number" && x >= 0 && x < width);
}

function scrollTo(cdp, top) {
  return cdp.send("Runtime.evaluate", { expression: `window.scrollTo({ top: ${Math.round(top)}, left: 0, behavior: 'instant' })` }).catch(() => {});
}

// Back to the top in one turn of the wheel, from the left edge where it can be
// and, where the page is not there then, from the next such place, which is looked
// for anew, as other things stand there once the page has moved: an app's list
// at the left edge has a scroller of its own, which took the turn, and the page
// stood at its end while its logo and its first words were looked for. A page
// that neither turn brings there is sent there.
async function toTop(cdp, { width, height, viewportHeight }) {
  const turn = -(height + viewportHeight);
  for (const turned = []; turned.length < 2; ) {
    const x = (await wheelPlaces(cdp, width, turn)).find((place) => !turned.includes(place));
    if (x === undefined) break;
    turned.push(x);
    await wheel(cdp, x, Math.floor(viewportHeight / 2), turn);
    if (await comesToTop(cdp)) return;
  }
  await scrollTo(cdp, 0);
  await comesToTop(cdp);
}

// Whether the page comes to its top, by itself or by the wheel's last turn: one
// that snaps or eases its scrolling is on its way for some time. Asked until it
// says the same three times, as a busy machine can have no new frame between two
// looks, TOP_WAIT_MS at most. One within a tenth of a screen of its top is given
// all of that: an eased page goes its last pixel slowest.
const TOP_WAIT_MS = 5_000;
async function comesToTop(cdp) {
  await sleep(600);
  let last = Infinity;
  let same = 0;
  for (const end = Date.now() + TOP_WAIT_MS; ; ) {
    const { scrollY, viewportHeight } = await metrics(cdp);
    if (scrollY <= 0) return true;
    same = scrollY === last ? same + 1 : 0;
    if (Date.now() >= end || (same >= 2 && scrollY > viewportHeight / 10)) return false;
    last = scrollY;
    await sleep(250);
  }
}

// Wheel down a screen at a time until the bottom, re-reading the height so
// lazily loaded content extends the walk. Where no place on the screen takes
// the turn to the page (see WHEEL_PLACES), or the page does not move by it, a
// script scrolls it. Then back to the top. A page that ends with the screen gets
// no turn at all, only the same time: the one back to its top zoomed into the
// map or the scene such a page is.
async function walk(cdp) {
  let m = await metrics(cdp);
  const step = Math.max(200, Math.floor(m.viewportHeight * 0.8));
  const midY = Math.floor(m.viewportHeight / 2);
  let walked = m.scrollY > 0;
  for (let i = 0; i < 80 && timeLeft() > 20_000; i++) {
    if (m.scrollY + m.viewportHeight >= m.height - 2) break;
    walked = true;
    const before = m.scrollY;
    const [x] = await wheelPlaces(cdp, m.width, step);
    if (x !== undefined) {
      await wheel(cdp, x, midY, step);
      await sleep(STEP_PAUSE_MS);
      m = await metrics(cdp);
      if (m.scrollY !== before) continue;
    }
    await scrollTo(cdp, before + step);
    await sleep(STEP_PAUSE_MS);
    m = await metrics(cdp);
    if (m.scrollY === before) break;
  }
  await sleep(800);
  if (walked) await toTop(cdp, m);
  else await sleep(600);
}

// What the page shows on the screen by itself: whether there is a field or a button to
// use, its words from the start, each text on a line, and whether there is a picture of
// 100 px or more each way. What stands in a box smaller than half of the screen with
// one of these positions is no part of that, as a cookie bar over a loading screen or the
// panels of an app. The page's elements of their own kind are looked into as well. And two
// signs of a page still on its way: a small box that turns without an end, a thin bar or
// three dots that do, as an app shows beside what it says while it starts (turns), and empty
// bars that pulse in the place of what is to come (bars).
const SHOWS_MOST = 500;
const SHOWS = `((positions, most, size) => {
  const known = new Map();
  const floats = (el) => {
    const way = [];
    let at = el;
    for (; at && !known.has(at); at = at.parentElement || at.getRootNode().host) way.push(at);
    let said = at ? known.get(at) : false;
    for (const one of way.reverse()) {
      const r = one.getBoundingClientRect();
      said = said || (positions.includes(getComputedStyle(one).position) && r.width * r.height < (innerWidth * innerHeight) / 2);
      known.set(one, said);
    }
    return said;
  };
  const shown = (el, least = 1) => {
    const r = el.getBoundingClientRect();
    if (r.width < least || r.height < least || r.bottom <= 0 || r.right <= 0 || r.top >= innerHeight || r.left >= innerWidth) return false;
    return (!el.checkVisibility || el.checkVisibility({ opacityProperty: true, visibilityProperty: true })) && !floats(el);
  };
  const roots = [document];
  for (const root of roots) for (const el of root.querySelectorAll("*")) if (el.shadowRoot && roots.length < 200) roots.push(el.shadowRoot);
  const any = (selector, least) => roots.some((root) => [...root.querySelectorAll(selector)].slice(0, 1_000).some((el) => shown(el, least)));
  const lines = [];
  let length = 0;
  for (const root of roots) {
    const texts = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n = 0; n < 5_000 && length < most && texts.nextNode(); n++) {
      const text = texts.currentNode.data.replace(/\\s+/g, " ").trim().slice(0, most);
      const el = texts.currentNode.parentElement || root.host;
      if (!text || !el || /^(?:SCRIPT|STYLE|NOSCRIPT|TEMPLATE|TITLE|CANVAS)$/i.test(el.tagName) || !shown(el)) continue;
      lines.push(text);
      length += text.length;
    }
  }
  let turns = 0;
  let bars = roots.reduce((sum, root) => sum + [...root.querySelectorAll('[class*="skeleton" i], [class*="shimmer" i]')].slice(0, 200).filter((el) => !el.textContent.trim() && shown(el)).length, 0);
  // A ring that an svg turns by itself has no animation of the page's.
  for (const one of roots.flatMap((root) => [...root.querySelectorAll('svg [repeatCount="indefinite"]')]).slice(0, 200)) {
    const svg = one.ownerSVGElement;
    const r = svg ? svg.getBoundingClientRect() : { width: 0, height: 0 };
    if (Math.min(r.width, r.height) >= 12 && Math.max(r.width, r.height) <= 160 && shown(svg)) turns++;
  }
  const dots = new Map();
  for (const one of [...new Set(roots.flatMap((root) => root.getAnimations()))].slice(0, 1_000)) {
    const { target: el, pseudoElement } = one.effect || {};
    if (!el || one.playState !== "running" || one.effect.getComputedTiming().iterations !== Infinity || !shown(el)) continue;
    const style = getComputedStyle(el, pseudoElement);
    const r = pseudoElement ? { width: parseFloat(style.width), height: parseFloat(style.height) } : el.getBoundingClientRect();
    const [small, large] = [Math.min(r.width, r.height), Math.max(r.width, r.height)];
    const empty = !el.textContent.trim();
    if ((small >= 12 && large <= 160) || (empty && r.height < 8 && r.width >= 40)) turns++;
    else if (large < 12) dots.set(el.parentElement, (dots.get(el.parentElement) || 0) + 1);
    else if (empty && small >= 8 && r.width >= 40 && /^(?:static|relative)$/.test(getComputedStyle(el).position) && !el.querySelector("img, svg, canvas, video, iframe, button, input")) bars += Math.max(1, [...el.querySelectorAll("*")].slice(0, 200).filter((inner) => !inner.childElementCount).length);
  }
  return {
    control: any('button, input:not([type="hidden"]), select, textarea, [role="button"]'),
    words: lines.join("\\n"),
    picture: any("img, svg, canvas, video, iframe", size),
    turns: turns > 0 || [...dots.values()].some((count) => count >= 3),
    bars: bars >= 3,
  };
})`;
async function showsOf(cdp, positions) {
  const { result } = await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression: `${SHOWS}(${JSON.stringify(positions)}, ${SHOWS_MOST}, 100)`, returnByValue: true, timeout: 4_000 }, 5_000)).catch(() => ({}));
  const { control, words, turns, bars } = (result && result.value) || {};
  return { control: control === true, words: typeof words === "string" ? words : "", turns: turns === true, bars: bars === true };
}

// A page without a link or a picture shows content all the same where it has something to
// use or some words to read, as a password maker or a small game has. A Chinese, Japanese
// or Korean sign, a syllable or a word and not a letter, counts as two. Words beside a sign
// that turns are those of an app that starts.
const LETTERS_LEAST = 40;
const saysEnough = ({ control, words, turns, bars }) => !bars && (control || (!turns && (words.match(/\p{L}/gu) || []).length + (words.match(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/gu) || []).length >= LETTERS_LEAST));

// Whether what such a page said at one look after the other (seen) will do: enough, and
// the same at SAME_LOOKS looks in a row, as an app's first buttons can come before the rest
// of it; enough at ENOUGH_LOOKS looks, whatever it says, as a countdown and a headline that
// types itself never say the same twice; or a few words alone, the same but for their
// figures at FEW_LOOKS looks, as "Coming soon" under a name, or a clock. loads: whether it
// says it is loading. still: whether no request of the page is out. A look while one is
// counts for the second of the three alone, and by half.
const SAME_LOOKS = 3;
const ENOUGH_LOOKS = 8;
const FEW_LOOKS = 10;
function saysAllItWill(seen, shows, { loads, still = true }) {
  const now = JSON.stringify(shows);
  const words = now.replace(/\d+/g, "0");
  const enough = saysEnough(shows) && !loads;
  const few = !enough && !loads && still && !shows.turns && !shows.bars && /\p{L}{2}|\d:\d/u.test(shows.words);
  seen.same = enough && still ? (now === seen.now ? seen.same + 1 : 1) : 0;
  seen.enough = enough ? seen.enough + (still ? 1 : 0.5) : 0;
  seen.few = few ? (words === seen.words ? seen.few + 1 : 1) : 0;
  [seen.now, seen.words] = [now, words];
  return seen.same >= SAME_LOOKS || seen.enough >= ENOUGH_LOOKS || seen.few >= FEW_LOOKS;
}
// A line that says the page is loading and nothing else, or trails off.
const LOADING_WORDS = "loading|please wait|one moment(?: please)?|yükleniyor|lütfen bekleyin|wird geladen|lädt|bitte warten|chargement|veuillez patienter|cargando|carregando|aguarde";
const LOADING_LINE = new RegExp(`^(?:${LOADING_WORDS})(?:(?:[\\s,.:;…!–—-]+(?:${LOADING_WORDS}))*[\\s.…]*|(?![\\p{L}\\p{N}]).{0,40}(?:…|\\.{2,3}))$`, "imu");

// A single-page app can show a bare loading screen for a long time (25 s on
// one site, in a fresh browser). The page is looked at once in any case, and
// then, up to 30 s while the run has the time for it, until it is taller than
// the screen, has a link or an image, has said what it will (see saysAllItWill()), or
// shows content by what its caller looks at too (also), as a map that has been drawn.
// Says "content"
// once the page shows some, "loader" when it is still a bare loader after the whole
// wait, and "no time" when the run had no time left to wait that long.
async function waitForContent(cdp, also = async () => false) {
  const seen = { now: "", words: "", same: 0, enough: 0, few: 0 };
  for (let waited = 0; ; waited += 1_000) {
    const m = await metrics(cdp);
    if (m.height > m.viewportHeight + 50) return "content";
    const snap = await cdp.send("DOMSnapshot.captureSnapshot", { computedStyles: [] });
    const names = (((snap.documents || [])[0] || {}).nodes || {}).nodeName || [];
    if (names.some((i) => snap.strings[i] === "A" || snap.strings[i] === "IMG") || (await also(cdp))) return "content";
    const shows = await showsOf(cdp, ["fixed"]);
    if (saysAllItWill(seen, shows, { loads: LOADING_LINE.test(shows.words) })) return "content";
    if (waited >= 30_000) return "loader";
    if (timeLeft() <= 50_000) return "no time";
    await sleep(1_000);
  }
}

// Floating overlays sit over the content: a promo box, a chat bubble, a
// cookie bar, a modal backdrop. Each position:fixed element is one except the
// page's own chrome: a short bar on the top edge (navigation) and a tall,
// narrow bar on the left or right edge (an app's sidebar). Hiding one takes two
// calls to the browser, so no more are hidden than any page has, and none
// once the run has nearly used up its time.
const MANY_OVERLAYS = 500;
function isPageChrome([x, y, width, height], viewportWidth, viewportHeight) {
  const topBar = y <= 20 && height <= viewportHeight * 0.3;
  const sideBar =
    height >= viewportHeight * 0.5 &&
    width <= viewportWidth * 0.35 &&
    (x <= 2 || x + width >= viewportWidth - 2);
  return topBar || sideBar;
}

// What a snapshot's elements are to have of their styles for overlaysOf.
const OVERLAY_STYLES = ["position", "z-index", "opacity", "background-color", "background-image", "backdrop-filter", "overflow-x", "overflow-y", "visibility", "pointer-events"];
const DRAWN = new Set(["#text", "IMG", "svg", "VIDEO", "CANVAS"]);
// Of these the ones a program draws, which can be seen through where nothing is drawn.
const DRAWINGS = new Set(["svg", "CANVAS"]);
// The box a map's library draws in, by the class it gives it. Leaflet lays a map out
// of pictures side by side, so there is no drawing in it to go by.
const MAP_CLASSES = ["leaflet-container", "gm-style", "ol-viewport", "mapboxgl-map", "maplibregl-map", "esri-view"];
const isMap = ({ class: names = "" }) => names.split(/\s+/).some((name) => MAP_CLASSES.includes(name));
const OWN_BARS = new Set(["HEADER", "NAV", "FOOTER"]);
// How many of the page's words and pictures a box that fills the screen can lie
// over and still be the page itself: a loader left under it.
const A_FEW = 1;
// A pinned box that begins in this part of the screen, from its top, can be a
// piece of the page's header, or a side of it. A chat bubble and a cookie bar
// stand lower.
const TOP_PART = 0.15;
// How many pieces of a pinned box are held against what lies under it, one by
// one, and how many such looks one page gets: a page can have any number.
const PIECES_MOST = 500;
const LOOKS_MOST = 20_000_000;
// How much of the screen a drawing fills on a page that is that drawing, as a map
// beside a list does.
const STAGE = 0.6;
// How many buttons pinned side by side are the keys of an app.
const KEYS_LEAST = 3;

// Whether an element blurs or dims what is under it by a filter of its own, as
// a sheet of glass does. A blur of 0 px does nothing.
const isGlass = (filter) => Boolean(filter) && filter !== "none" && filter !== "blur(0px)";

// How much of what is under it a ground hides, from 0 to 1: a wall that dims
// the page has one of half a colour, and one that only blurs it counts as such.
function solidity(color, image, filter) {
  if (/url\(/.test(image)) return 1;
  const alphaOf = (text) => {
    const alpha = /^rgba\((?:[^,]+,){3}\s*([\d.]+)\)$|\/\s*([\d.]+)\)$/.exec(text);
    return alpha ? Number(alpha[1] || alpha[2]) : /^(?:rgb|color|hsl|hwb|lab|lch|oklab|oklch)\(/.test(text) ? 1 : 0;
  };
  const stops = /gradient\(/.test(image) ? image.match(/(?:rgba?|color|oklab|oklch|lab|lch)\([^()]*\)/g) || [] : [];
  return Math.max(isGlass(filter) ? 0.5 : 0, alphaOf(color || ""), stops.length ? Math.min(...stops.map(alphaOf)) : 0);
}

// A box reaches over a line of text or a picture once it does so by more than
// these few pixels each way.
const A_FEW_PIXELS = 4;

// The part two boxes, [x, y, width, height], have in common. One side of it is
// 0 or less where they have none.
function common([x, y, w, h], [x2, y2, w2, h2]) {
  const [left, top] = [Math.max(x, x2), Math.max(y, y2)];
  return [left, top, Math.min(x + w, x2 + w2) - left, Math.min(y + h, y2 + h2) - top];
}
const hasSize = ([, , w, h]) => w > 0 && h > 0;
// Whether they have none, asked millions of times on a page of many boxes, so
// without taking the boxes apart.
const apart = (a, b) => a[0] + a[2] <= b[0] || b[0] + b[2] <= a[0] || a[1] + a[3] <= b[1] || b[1] + b[3] <= a[1];
// Whether a box fills half of the screen.
const isLarge = (box, screen) => hasSize(box) && box[2] * box[3] >= 0.5 * screen[2] * screen[3];
// The box around all of them.
function around(boxes) {
  const [left, top] = [0, 1].map((k) => boxes.reduce((least, box) => Math.min(least, box[k]), Infinity));
  return [left, top, ...[0, 1].map((k) => boxes.reduce((most, box) => Math.max(most, box[k] + box[k + 2]), -Infinity) - [left, top][k])];
}

// Whether a box has the place and the shape of a header: near the top, as low
// as one and long.
const isStrip = ([, y, w, h], viewportHeight) => y < viewportHeight * TOP_PART && h <= viewportHeight * TOP_PART && w >= 4 * h;

// Whether a pinned box, or a piece of one, reaches over a thing of the page: a
// line of a text or a picture. The letters of a line leave blank its upper
// edge, so a quarter of its height has to be reached. A picture is also what a
// page stands on: a button or a bar beside the menu can lie on a banner, and a
// panel on a map of the whole screen. So a picture is covered where its middle
// is, or a tenth of it, and by its middle alone where it fills half of the
// screen or the box is as a header.
function reachesOver(box, { boxes, picture, large }, viewportHeight) {
  return boxes.some((one) => {
    if (apart(box, one)) return false;
    const [x, y, w, h] = common(box, one);
    if (w <= Math.min(A_FEW_PIXELS, one[2] / 2) || h <= Math.min(A_FEW_PIXELS, one[3] / 2)) return false;
    if (!picture) return h > one[3] / 4;
    const [middleX, middleY] = [one[0] + one[2] / 2, one[1] + one[3] / 2];
    if (middleX > x && middleX < x + w && middleY > y && middleY < y + h) return true;
    return !large && !isStrip(box, viewportHeight) && w * h > (one[2] * one[3]) / 10;
  });
}

// The part of the screen each node can be seen in, as what scrolls or cuts off
// around it leaves it: a long label in a narrow side bar goes on, unseen, under
// the pane beside it. <html> and <body> cut off nothing, as theirs is the
// screen's. placeOf says where a node stands in the layout, and a text has the
// style of what it stands in.
function windowsOf(doc, names, placeOf, styleOf, screen) {
  const windows = [];
  names.forEach((name, node) => {
    const above = windows[doc.nodes.parentIndex[node]] || { own: screen, positioned: screen };
    const i = placeOf.get(node);
    if (i === undefined || /^(?:#text|HTML|BODY)$/.test(name)) {
      windows[node] = above;
      return;
    }
    const position = styleOf(i, 0);
    let own = position === "fixed" ? screen : position === "absolute" ? above.positioned : above.own;
    const [cutsX, cutsY] = [6, 7].map((k) => /^(?:hidden|clip|auto|scroll)$/.test(styleOf(i, k)));
    if (cutsX || cutsY) {
      const [x, y, w, h] = doc.layout.bounds[i];
      own = common(own, [cutsX ? x : own[0], cutsY ? y : own[1], cutsX ? w : own[2], cutsY ? h : own[3]]);
    }
    windows[node] = { own, positioned: position === "static" ? above.positioned : own };
  });
  return (node) => (windows[node] || { own: screen }).own;
}

// Whether an element says that it is a dialog, and whether its class or id says
// that it is a cookie bar, also in one word, as "cookiebanner" or
// "privacyNotice". Not "has-cookie-bar" and the like, which stand on what is
// around one.
const saysDialog = (name, { role = "", "aria-modal": modal }) => name !== "HTML" && name !== "BODY" && (name === "DIALOG" || /^\s*(?:alert)?dialog\s*$/i.test(role) || modal === "true");
const CONSENT_NAME = new RegExp(
  "^(?!(?:has|no|is|with|without|hide|show|accept|accepted)[-_])(?:[a-z]{1,12}[-_]{1,2})?" +
    "(?:(?:cookies?|consent|gdpr)(?![a-z])|(?:cookies?|consent|gdpr)(?:banner|bar|box|notice|note|popup|modal|dialog|message|msg|alert|info|law|wall|overlay|layer|panel|prompt|toast|hint|disclaimer|manager|consent|hinweis|leiste)+(?![a-z])|privacy[-_]?(?:banner|bar|notice|popup|prompt)(?![a-z]))",
);
const saysConsent = ({ id = "", class: names = "" }) => `${id} ${names}`.slice(0, 2_000).split(/\s+/).some((word) => CONSENT_NAME.test(word.replace(/([a-z])(?=[A-Z])/g, "$1-").toLowerCase()));

// The word for cookies in the languages that do not all write "cookie".
const COOKIES = /cookie|çerez|クッキー|쿠키|куки|eväste|süti|ciastecz|עוגיות|ملفات تعريف الارتباط/iu;
// How many links a cookie bar has at most, to its rules and the firm's, how many
// nodes of a bar are read, and in how many bars of a page.
const LINKS_FEW = 4;
const BAR_NODES = 1_000;
const BARS_MOST = 50;
// How far from a link, in nodes, the text beside it is looked for.
const BESIDE_NODES = 20;

// Whether a click on the element does something, rather than lead to a page.
function isButton(name, { role = "", type = "", href, class: names = "" }) {
  if (name === "INPUT") return /^(?:submit|button)$/i.test(type);
  return name === "BUTTON" || /^\s*button\s*$/i.test(role) || (name === "A" && (!href || /^\s*(?:#|javascript:)/i.test(href) || /(?:^|[\s_-])(?:btn|button)(?![a-z])/i.test(names)));
}

// Whether the words right beside a link make a sentence with it, as "We use
// cookies" does and "Imprint, Cookies, Terms" or "Privacy and Cookies" do not.
function inSentence(before, after) {
  if (before.includes("©") || !(/\p{L}\s*$/u.test(before) || /^\s*\p{L}/u.test(after))) return false;
  return (`${before}${after}`.match(/\p{L}/gu) || []).length >= 5;
}

// Whether a <header>, <nav> or <footer>, bar, asks about cookies by its own
// words: it speaks of them outside of its buttons and of a list of links, has a
// button and few links. A page's footer has a link or a button "Cookies" among
// others. shown says whether a node is there to see.
function asksAboutCookies(bar, { parents, names, textOf, attributesOf, shown }) {
  const last = Math.min(parents.length, bar + BAR_NODES);
  const kindAt = (n) => (names[n] === "#text" ? "" : isButton(names[n], attributesOf(n)) ? "button" : names[n] === "A" ? "link" : "");
  // What stands in the bar follows it, each node after the one it is in.
  const inside = new Map([[bar, { kind: "", at: bar }]]);
  // The text right beside a node, before it (-1) or after it (1).
  const beside = (node, way) => {
    for (let n = node + way; n > bar && n < last && Math.abs(n - node) <= BESIDE_NODES; n += way) if (parents[n] === parents[node]) return names[n] === "#text" ? textOf(n) : "";
    return "";
  };
  let [speaks, buttons, links] = [false, 0, 0];
  for (let n = bar + 1; n < last && parents[n] >= bar; n++) {
    const kind = kindAt(n);
    const holder = inside.get(parents[n]) || inside.get(bar);
    const control = holder.kind ? holder : { kind, at: n };
    inside.set(n, control);
    if (!shown(n)) continue;
    if (kind === "button") buttons++;
    if (kind === "link") links++;
    if (speaks || names[n] !== "#text" || !COOKIES.test(textOf(n))) continue;
    speaks = !control.kind || (control.kind === "link" && inSentence(beside(control.at, -1), beside(control.at, 1)));
  }
  return speaks && buttons > 0 && links <= LINKS_FEW;
}

// What a box holds to press, each link and button with its words, its label and where it
// leads, what the box says outside of them (loose), whether it can be closed, whether it
// shows a page in a frame (framed), whether it has a field to write in, but for one for an
// address or a number to be reached at, as a newsletter's is (field), and whether all it
// says stands in a toast. Of a text its first WORDS_MOST characters are read. An X closes a
// box that is an offer: one with more than OFFER_MOST things to press, or with a field to
// write in, is a part of the app's, and among three keys with one letter each X is a key.
const OFFER_MOST = 6;
const WORDS_MOST = 2_000;
const TOAST = /(?:^|[\s_-])(?:toast|snack(?:bar)?(?![a-z]))/i;
const isToast = (attributes) => "data-sonner-toast" in attributes || "data-sonner-toaster" in attributes || TOAST.test(`${attributes.id || ""} ${attributes.class || ""}`.slice(0, WORDS_MOST).replace(/([a-z])(?=[A-Z])/g, "$1-"));
const CLOSE_SIGN = /^\s*[×✕✖╳⨯]\s*$/u;
const CLOSES = /^\s*(?:[×✕✖╳⨯]|x|no,? thanks|not now|later|(?:close|dismiss|kapat|schlie(?:ß|ss)en|fermer|cerrar|chiudi|fechar|sluiten|zamknij|закрыть|閉じる|关闭|關閉|닫기)(?![\p{L}\p{N}]).{0,30})\s*$/iu;
function controlsOf(box, { parents, names, textOf, attributesOf, shown }) {
  const last = Math.min(parents.length, box + BAR_NODES);
  const inside = new Map();
  const controls = new Map();
  const loose = [];
  const toasts = new Set();
  let [closes, framed, outside, field, mail] = [false, false, false, false, false];
  for (let n = box; n < last && (n === box || parents[n] >= box); n++) {
    const holder = n !== box && inside.has(parents[n]) ? inside.get(parents[n]) : -1;
    const attributes = attributesOf(n);
    if (toasts.has(parents[n]) || isToast(attributes)) toasts.add(n);
    const button = isButton(names[n], attributes);
    const control = holder >= 0 ? holder : button || names[n] === "A" ? n : -1;
    inside.set(n, control);
    if (control === n) controls.set(n, { button, said: [], label: attributes["aria-label"] || attributes.title || "", href: attributes.href || "", shown: false });
    if (n !== box && !shown(n)) continue;
    if (control >= 0) controls.get(control).shown = true;
    if (names[n] === "IFRAME") framed = true;
    if (names[n] === "INPUT" && /^(?:email|tel)|mail|posta|correo|почт|メール|邮箱|郵箱|메일/iu.test(["type", "name", "placeholder", "autocomplete"].map((name) => attributes[name] || "").join(" "))) mail = true;
    else if (names[n] === "TEXTAREA" || attributes.role === "textbox" || /^(?:|true|plaintext-only)$/i.test(attributes.contenteditable ?? "false") || (names[n] === "INPUT" && /^(?:text|search)?$/i.test(attributes.type || ""))) field = true;
    const words = names[n] === "#text" ? textOf(n) : names[n] === "INPUT" && control === n ? attributes.value || "" : "";
    const said = words.slice(0, WORDS_MOST).replace(/\s+/g, " ").trim();
    if (said && !toasts.has(n)) outside = true;
    if (CLOSE_SIGN.test(said)) closes = true;
    if (/[\p{L}\p{N}×✕✖╳⨯]/u.test(said)) (control < 0 ? loose : controls.get(control).said).push(said);
  }
  const all = [...controls.values()].filter((one) => one.shown).map(({ said, ...one }) => ({ ...one, says: said.join(" ") }));
  field = field && !mail;
  const keyed = all.filter(({ says }) => /^[\p{L}\p{N}]$/u.test(says)).length >= KEYS_LEAST;
  closes = all.length <= OFFER_MOST && !field && !keyed && (closes || all.some(({ says, label }) => CLOSES.test(says) || CLOSES.test(label)));
  return { controls: all, loose: loose.join(" "), closes, framed, field, toast: toasts.size > 0 && !outside };
}

// Whether buttons are the answers to a question about cookies that they alone ask: one
// says yes or no to it, and another the same or leads to its settings. In the languages
// the kit reads, each by the beginning of a word of its own, and in Chinese, Japanese and
// Korean, which write a word right behind another, by the word itself, but for one said to
// be done or not yet so. A link to another page is no answer, and such a bar holds answers
// and settings and nothing else: an app's tabs can be named Accepted and Settings too.
const beginsWord = (words) => new RegExp(`(?:^|[^\\p{L}]|(?<=[\\p{Script=Han}\\p{Script=Hiragana}\\p{Script=Katakana}\\p{Script=Hangul}])(?<![已未]))(?:${words})`, "iu");
const ANSWERS = beginsWord(
  "accept(?!ed|ance)|agree(?!d|ment)|allow(?!ed|ance)|reject(?!ed|ion)|decline(?!d)|refus|deny|necessary|essential(?!s)|akzeptier|zustimm|erlaub|ablehn|annehm|zulass(?!ung)|notwendig|erforderlich|essenziell|autoriser|nécessaire|continuer sans|acept|permitir|rechaz|necesari|aceit|rejeit|recus|necessári|accett|consent|rifiut|necessari|toestaan|weiger|noodzakelijk|akceptuj|zaakceptuj|zgadzam|odrzuć|niezbędn|kabul|izin ver|onayla(?!n)|onaylıyorum|reddet|zorunlu|gerekli|прин(?:ять|имаю|яти)|разреш|дозвол|отклон|відхил|необход|godkänn|avböj|avvis|nødvendig|nödvändig|godta|hyväksy|hylkää|přijmout|odmítnout|elfogad|elutasít|αποδοχή|απόρριψη|accept[ăa]|respinge|同意|接受|允许|允許|許可|受け入れ|承諾|拒否|拒绝|拒絕|必要|必須|必须|동의|수락|허용|거부|필수|قبول|موافق|رفض|אישור|אשר|קבל|דחה|דחייה",
);
const CHOICES = beginsWord(
  "settings|preferences|customi[sz]e|manage|options|einstellung|auswahl|anpass|personnalis|paramètr|paramétr|gérer|configura|personaliza|preferenc|gestion|gerenciar|personalizz|preferenz|gestisci|instelling|aanpass|ustawieni|dostosuj|ayarla|ayarlar|tercih|özelleştir|настро|налашт|inställning|innstilling|indstilling|asetuks|nastaven|beállítás|ρυθμίσ|setări|设置|設定|自定义|カスタマイズ|설정|الإعدادات|إعدادات|הגדרות",
);
function asksForConsent(controls) {
  const pressed = controls.filter(({ button, href }) => button || !href || /^\s*(?:#|javascript:)/i.test(href));
  const kinds = pressed.map(({ says, label }) => (ANSWERS.test(says || label) ? 2 : CHOICES.test(says || label) ? 1 : 0));
  return kinds.length >= 2 && !kinds.includes(0) && kinds.includes(2);
}

// A bar at the screen's foot and as wide as it, that holds buttons and links alone,
// each of a few words: the tabs of an app, or the button a page is made for, as
// "Start" or "Add to cart" with the price beside it. Not one that says more than they
// do, as an offer and a notice do, nor one that can be closed or asks for consent, nor
// one link, or one or two controls that name a price cut or an app, as "Open in the app"
// does. Three or more are tabs without a word on them too, where they lead within the site,
// and in a narrower bar in the middle or one that stands a little above the edge. And one
// with a field to write in, as a chat's is, with a line on what it is beside it.
const MONEY = "(?:\\p{Sc}|[A-Z]{2,3}|kr|zł|Kč|lei|Ft|руб)\\.?";
const PRICES = new RegExp(`^(?:(?:${MONEY})?\\s*\\d[\\d\\s.,'’–-]*(?:${MONEY})?\\s*){1,2}$`, "u");
const LURES = /%|(?:^|[^\p{L}])(?:app(?:s|li|en)?(?!\p{L})|l['’]application|applicazione|uygulama|aplicaci|aplicați|aplicativo|aplikac|sovellu|alkalmazás|приложени|застосун|εφαρμογ)|アプリ|应用|應用|앱|تطبيق|אפליקצי/iu;
const FOOT_WORDS = 30;
const FIELD_WORDS = 120;
const FOOT_SHARE = 0.2;
const FOOT_GAP = 32;
const TABS_LEAST = 3;
function isFootBar(bar, [x, y, w, h], read, viewportWidth, viewportHeight, reading) {
  const gap = viewportHeight - (y + h);
  const centred = Math.abs(x + w / 2 - viewportWidth / 2) <= viewportWidth * 0.05;
  // A chat beside a menu has its field in the middle of the rest.
  if (!(centred || w >= viewportWidth / 2) || h > viewportHeight * FOOT_SHARE || gap < -A_FEW_PIXELS || gap > FOOT_GAP) return false;
  reading();
  const { controls, loose, closes, field } = controlsOf(bar, read);
  if (closes || asksForConsent(controls) || controls.some(({ says }) => says.length > FOOT_WORDS || COOKIES.test(says))) return false;
  if (field) return loose.length <= FIELD_WORDS && !COOKIES.test(loose) && !LURES.test(loose);
  if (!centred || (loose && !(loose.length <= FOOT_WORDS && PRICES.test(loose)))) return false;
  const tabs = controls.length >= TABS_LEAST;
  if (!tabs && (gap > A_FEW_PIXELS || w < viewportWidth * 0.9 || controls.some(({ says }) => LURES.test(says)))) return false;
  const worded = controls.some(({ says }) => /\p{L}{2}/u.test(says));
  if (controls.length === 1) return worded && controls[0].button;
  return worded || (tabs && controls.every(({ button, href }) => button || !/^\s*(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(href)));
}

// Whether a box holds three or more buttons and says nothing else, as the keys of a game do.
const isKeypad = (node, read) => {
  const { controls, loose, closes } = controlsOf(node, read);
  return !loose && !closes && !asksForConsent(controls) && controls.filter(({ button }) => button).length >= KEYS_LEAST && controls.every(({ says }) => says.length <= FOOT_WORDS && !COOKIES.test(says));
};

// Which of some buttons, as [node, [x, y, width, height]], stand side by side as the keys
// of an app do: KEYS_LEAST or more in one block, each no further from another than it is
// large, or in one row. A chat's button, one back to the top above it and one for larger
// letters in the other corner are none.
function keysOf(buttons) {
  const apart = (a, b, k) => Math.max(0, Math.max(a[k], b[k]) - Math.min(a[k] + a[k + 2], b[k] + b[k + 2]));
  const near = (a, b) => [0, 1].every((k) => apart(a, b, k) <= Math.max(a[k + 2], b[k + 2]));
  const inRow = (a, b) => Math.abs(a[1] + a[3] / 2 - b[1] - b[3] / 2) <= 8 && Math.max(a[3], b[3]) <= 1.5 * Math.min(a[3], b[3]);
  const keys = new Set();
  for (const [node, at] of buttons) {
    if (keys.has(node)) continue;
    const block = new Map([[node, at]]);
    for (const one of block.values()) for (const [other, there] of buttons) if (!block.has(other) && near(one, there)) block.set(other, there);
    const row = buttons.filter(([, there]) => inRow(at, there));
    if (block.size >= KEYS_LEAST) for (const other of block.keys()) keys.add(other);
    if (row.length >= KEYS_LEAST) for (const [other] of row) keys.add(other);
  }
  return keys;
}

// Whether a small box pinned over a drawing is there for a visit alone, and no part of
// the app: one that can be closed, as an offer, a welcome or a notice, a toast, one that
// speaks of cookies, one that asks about a visitor's privacy with a button to answer by, a
// chat's button, and one that holds a page in a frame and nothing else, as an ad does. One
// with more to press than an offer has, or with a field to search by, is a panel of the
// app's, whatever in it closes, and so is a narrow one that runs down a side of the screen
// (beside).
const isBeside = ([x, , w, h], viewportWidth, viewportHeight) => h >= viewportHeight * 0.8 && w <= viewportWidth * 0.35 && (x <= FOOT_GAP || x + w >= viewportWidth - FOOT_GAP);
const PRIVACY = /privacy|gdpr|datenschutz|confidentialité|privacidad|privacidade|riservatezza|gizlilik|プライバシー|隐私|隱私|개인정보/iu;
const CHAT = /(?:^|[^\p{L}])(?:live ?)?chat(?:$|[^\p{L}])|message us|talk to us|ask us/iu;
function isForAVisit(node, read, beside) {
  const { controls, loose, closes, framed, toast } = controlsOf(node, read);
  return (closes && !beside) || toast || asksForConsent(controls) || (framed && !loose && !controls.length) || COOKIES.test(loose) || (PRIVACY.test(loose) && controls.some(({ button }) => button)) || (controls.length > 0 && controls.length <= 2 && controls.some(({ says, label }) => CHAT.test(says) || CHAT.test(label)));
}

// On how much of the screen a visitor's pointer meets a large drawing, by points across
// and down it: on most of it in an app that is a map, a game or a scene, of sixty sites
// on 0.53 and more of it in each. A ground drawn under a page, as waves or dots are, lies
// under what the page lays over it, and the pointer meets that: in all of them on none.
// What is pinned over the drawing is looked through, as a panel and a dialog with its
// wall are, in an element of its own kind too. The page does nothing else meanwhile, and
// one of thousands of elements, each in the other, would take minutes: after two seconds
// what was met so far is the answer.
//
// Told beside that share (open): whether the page ends with the screen (ends), as an app
// does that is a drawing, while a hero's moving dots can be met too. It does by its
// height, give or take the margin of <body> and the line a <canvas> stands on, or as
// nobody can scroll it, where no wall over the page does that. And how much of the screen
// the tiles of a map fill that has no class of MAP_CLASSES (tiles): square pictures of one
// size, side by side without a gap. Nothing of it where the page cannot be asked.
const OPEN_LEAST = 0.25;
const ENDS_WITHIN = 24;
const OPEN_SHARE = `((maps, within) => {
  const until = performance.now() + 2_000;
  const [PLAIN, PINNED, DRAWING, NOTHING] = [0, 1, 2, 3];
  const shareOf = (r) => (Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0))) / (innerWidth * innerHeight);
  const bySize = {};
  for (const el of [...document.images].slice(0, 1_000)) {
    const r = el.getBoundingClientRect();
    if (r.width >= 128 && Math.abs(r.width - r.height) <= 1 && shareOf(r) > 0 && [el, el.parentElement].some((one) => one && one.parentElement && one.parentElement.childElementCount >= 4 && getComputedStyle(one).position === "absolute")) (bySize[Math.round(r.width)] = bySize[Math.round(r.width)] || []).push({ el, r });
  }
  const [tiles, filled] = [new Set(), []];
  for (const [size, all] of Object.entries(bySize)) {
    const inLine = (a, b) => Math.abs((a - b) / size - Math.round((a - b) / size)) * size <= 2;
    const field = all.filter(({ r }) => inLine(r.left, all[0].r.left) && inLine(r.top, all[0].r.top));
    const share = Math.min(1, field.reduce((sum, { r }) => sum + shareOf(r), 0));
    if (field.length < 4 || share < 0.5) continue;
    filled.push(share);
    for (const { el } of field) tiles.add(el);
  }
  const isDrawing = (el) => tiles.has(el) || ((/^(?:canvas|svg)$/i.test(el.tagName) || maps.some((name) => el.classList.contains(name))) && shareOf(el.getBoundingClientRect()) >= 0.5);
  let [open, walls] = [0, 0];
  // What an element is or stands in: a large drawing, else something pinned. Each is
  // looked at once, on the way up from the first point that meets what it holds.
  const known = new Map();
  const kindOf = (el) => {
    const way = [];
    let at = el;
    for (; at && !known.has(at); at = at.parentElement || at.getRootNode().host) {
      known.set(at, PLAIN);
      way.push(at);
    }
    let kind = at ? known.get(at) : PLAIN;
    for (const one of way.reverse()) {
      if (kind !== DRAWING && isDrawing(one)) kind = DRAWING;
      else if (kind === PLAIN && getComputedStyle(one).position === "fixed") kind = PINNED;
      known.set(one, kind);
    }
    return kind;
  };
  // What stands at a point, from the top down, behind all that is pinned there.
  const met = (root, x, y, deep) => {
    let found = NOTHING;
    for (const el of root.elementsFromPoint(x, y)) {
      if (performance.now() > until) return PLAIN;
      if (el.getRootNode() !== root) continue;
      let kind = el.shadowRoot && deep < 20 ? met(el.shadowRoot, x, y, deep + 1) : NOTHING;
      if (kind === NOTHING) kind = kindOf(el);
      if (kind !== PINNED) return kind;
      found = PINNED;
    }
    return found;
  };
  for (let i = 0; i < 24; i++) for (let j = 0; j < 14; j++) {
    const at = [((i + 0.5) * innerWidth) / 24, ((j + 0.5) * innerHeight) / 14];
    if (met(document, ...at, 0) === DRAWING) open++;
    const [first] = document.elementsFromPoint(...at);
    if (first && kindOf(first) === PINNED) walls++;
  }
  const [root, body] = [document.documentElement, document.body].map((el) => (el ? getComputedStyle(el).overflowY : ""));
  const held = /^(?:hidden|clip)$/.test(root === "visible" ? body : root) && walls < (24 * 14) / 2;
  const ends = !document.scrollingElement || document.scrollingElement.scrollHeight <= innerHeight + within || held;
  return [open / (24 * 14), ends, Math.max(0, ...filled)];
})(${JSON.stringify(MAP_CLASSES)}, ${ENDS_WITHIN})`;
async function openShare(cdp) {
  const { result } = await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression: OPEN_SHARE, returnByValue: true, timeout: 4_000 }, 5_000)).catch(() => ({}));
  const [open, ends, tiles] = Array.isArray(result && result.value) ? result.value : [];
  return { open: Number(open) || 0, ends: ends === true, tiles: Number(tiles) || 0 };
}
// Whether a page is one drawing, by that: an app that is a map, a game or a scene.
const isOneDrawing = ({ open, ends }) => ends && open >= OPEN_LEAST;

// The pinned boxes of a snapshot, by the place of their nodes, with what each
// draws, and what the page draws on the first screen outside of them, under.
// Nothing that nobody sees is among it, as a link for screen readers or a menu
// kept hidden. <html> and <body> are no such box, as a consent dialog pins them
// with position:fixed to stop the page from scrolling: hidden with the overlays,
// they left one flat color for the first screen. Nor is a text, which has the
// style of what it stands in, or what the page pins behind itself with a
// z-index below 0.
function pinnedOf(doc, strings, styleOf, screen) {
  const names = (doc.nodes.nodeName || []).map((at) => strings[at] || "");
  const parents = doc.nodes.parentIndex || [];
  const paints = doc.layout.paintOrders || [];
  const pinned = new Map();
  const unseen = new Set();
  doc.layout.nodeIndex.forEach((node, i) => {
    const [, , w, h] = doc.layout.bounds[i] || [];
    if (styleOf(i, 2) === "0" || (w > 0 && h > 0 && w <= 1 && h <= 1)) unseen.add(node);
    if (/^(?:#text|HTML|BODY)$/.test(names[node]) || styleOf(i, 0) !== "fixed" || parseInt(styleOf(i, 1), 10) < 0) return;
    pinned.set(node, { bounds: doc.layout.bounds[i] || [], paint: paints[i] || 0, held: null, drawn: [], pieces: [], things: 0, dialog: 0 });
  });
  if (!pinned.size) return { pinned };
  const attributesOf = (node) => {
    const [at, list] = [{}, ((doc.nodes.attributes || [])[node]) || []];
    for (let k = 0; k + 1 < list.length; k += 2) at[strings[list[k]]] = strings[list[k + 1]] || "";
    return at;
  };
  // One above the node's place, so that the first node counts as something.
  const pinnedAbove = nearest(parents, (n) => (pinned.has(n) ? n + 1 : 0));
  const dialogAbove = nearest(parents, (n) => saysDialog(names[n], attributesOf(n)));
  const unseenAbove = nearest(parents, (n) => unseen.has(n));
  const boxAbove = (node) => pinned.get((pinnedAbove(parents[node]) || 0) - 1) || null;
  const placeOf = new Map(doc.layout.nodeIndex.map((node, i) => [node, i]));
  const windowOf = windowsOf(doc, names, placeOf, styleOf, screen);
  const { layoutIndex = [], bounds: lines } = doc.textBoxes || {};
  const linesOf = new Map();
  layoutIndex.forEach((i, k) => (linesOf.has(i) ? linesOf.get(i).push(lines[k]) : linesOf.set(i, [lines[k]])));
  // A text, line by line, or a picture, as far as one sees it.
  const thingOf = (node, i, bounds) => {
    const picture = names[node] !== "#text";
    const boxes = ((!picture && linesOf.get(i)) || [bounds]).map((box) => common(box, windowOf(node))).filter(hasSize);
    return boxes.length ? { boxes, extent: around(boxes), picture, drawing: DRAWINGS.has(names[node]), large: picture && isLarge(boxes[0], screen), paint: paints[i] || 0 } : null;
  };
  // The box of a map counts as a drawing, whatever the map is laid out of.
  const mapOf = (node, i, bounds) => {
    const thing = names[node] === "DIV" && isMap(attributesOf(node)) ? thingOf(node, i, bounds) : null;
    return thing && { ...thing, drawing: true, map: true };
  };
  const under = [];
  doc.layout.nodeIndex.forEach((node, i) => {
    const [x, y, w, h] = doc.layout.bounds[i] || [];
    if (!(w > 0 && h > 0)) return;
    const box = boxAbove(node);
    const of = pinned.get(node) || box;
    if (!unseenAbove(node)) {
      // Many a header keeps a menu hidden in it, and it is not there to see.
      const shown = styleOf(i, 8) !== "hidden";
      const drawn = DRAWN.has(names[node]);
      const thing = drawn ? thingOf(node, i, [x, y, w, h]) : mapOf(node, i, [x, y, w, h]);
      if (thing && shown) (of ? of.drawn : under).push(thing);
      if (thing && of && !thing.map) {
        of.things++;
        if (dialogAbove(node)) of.dialog++;
      }
      if (shown && of && of.pieces.length <= PIECES_MOST) {
        const seen = common([x, y, w, h], windowOf(node));
        const solid = drawn ? 1 : solidity(styleOf(i, 3), styleOf(i, 4), styleOf(i, 5)) * Number(styleOf(i, 2) || 1);
        // The lines an app draws over all of its map, in the box of its panels.
        const lines = DRAWINGS.has(names[node]) && !pinned.has(node);
        const drawing = DRAWINGS.has(names[node]);
        const tint = drawn ? 0 : solidity(styleOf(i, 3), "", "") * Number(styleOf(i, 2) || 1);
        if (solid && hasSize(seen)) of.pieces.push({ at: seen, paint: paints[i] || 0, solid, glass: !drawn && isGlass(styleOf(i, 5)), lines, drawing, tint });
      }
    }
    // A fixed box of no size still shows what overflows it: a shop's cookie
    // banner sat in a 0 px wide fixed wrapper. Such a box is measured by what it
    // holds.
    if (!box) return;
    const [x0, y0, x1, y1] = box.held || [x, y, x + w, y + h];
    box.held = [Math.min(x0, x), Math.min(y0, y), Math.max(x1, x + w), Math.max(y1, y + h)];
  });
  const textOf = (node) => strings[(doc.nodes.nodeValue || [])[node]] || "";
  // The page's words that no box pins, as under gets those of its header too.
  const words = under.filter(({ picture }) => !picture);
  return { pinned, under, words, names, parents, placeOf, attributesOf, pinnedAbove, dialogAbove, unseenAbove, textOf, shown: (node) => placeOf.has(node) && !unseenAbove(node) && styleOf(placeOf.get(node), 8) !== "hidden" };
}

// The ground of the whole of a box, its own or that of a box in it: how solid it
// is, and from which place in the order of painting on. A drawing in it is none, as
// it can be seen through.
function groundOf([x, y, w, h], pieces) {
  let ground = null;
  for (const { at: [px, py, pw, ph], paint, solid, glass, lines } of pieces) {
    if (lines || px > x + 2 || py > y + 2 || px + pw < x + w - 2 || py + ph < y + h - 2) continue;
    if (!ground || solid > ground.solid) ground = { solid, paint, glass };
  }
  return ground;
}

// The boxes that stand in a layer an app pins over all of its page, or in one in it that
// fills half of the screen as well, each as [node, its box]: a wrapper is no box of its
// own, and what is in a box is a part of it.
function boxesIn(layer, { parents, names, placeOf, shown }, bounds, screen) {
  const [boxes, open] = [[], new Set([layer])];
  for (let n = layer + 1; n < parents.length && parents[n] >= layer && boxes.length < BARS_MOST; n++) {
    const at = bounds[placeOf.get(n)];
    if (!open.has(parents[n]) || !at || /^(?:#text|svg|CANVAS)$/.test(names[n]) || !shown(n)) continue;
    const seen = common(at, screen);
    // A wrapper of no size still shows what overflows it.
    if (isLarge(seen, screen) || !hasSize(at)) open.add(n);
    else if (hasSize(seen)) boxes.push([n, at]);
  }
  return boxes;
}

// Whether a box is a header of glass, by what it draws. It covers nothing: a
// text that goes on under it is meant to show through.
const isGlassHeader = ({ ground, pieces }, viewportHeight) => !(ground && ground.solid === 1) && pieces.some(({ glass }) => glass) && isStrip(around(pieces.map(({ at }) => at)), viewportHeight);

// The overlays of a snapshot, as the places of their nodes: each pinned box that
// says it is a dialog or a cookie bar, or that lies over the page. The page itself is never one, nor is a <header>,
// <nav> or <footer> of up to half of the screen, wherever it floats, but for one
// low on the screen that asks about cookies. A box that fills half of the
// screen, and one at its top, is told by what it paints over: under a dialog
// there are words and pictures painted before it, and there is nothing under
// the box an app scrolls its page in, a first screen that stays in place as the
// rest slides over it, a side of a split screen, a button beside the menu or a
// background. Over a wall that dims the page, a box taller than a header is what
// the wall was put up for, whatever is under it. Lower on the screen a smaller
// box is an overlay, but on a page that is one drawing, as a map, a game or an
// editor is: it ends with the screen, a drawing fills most of that, and the pointer
// meets it (share, see openShare()). What such an app pins over it, a panel, a dial, a
// scale or a layer that holds all of them, is its own, but for what is there for a visit
// alone (see isForAVisit()), which goes out of that layer too. So are three or more
// buttons pinned side by side (see keysOf()) or in one box on a page that ends with the
// screen, as the keys of a game on a phone, and the bar of buttons at the foot of any
// page (see isFootBar()).
function overlaysOf(doc, strings, styleOf, viewportWidth, viewportHeight, share = {}) {
  const screen = [0, 0, viewportWidth, viewportHeight];
  const overlays = new Set();
  const read = pinnedOf(doc, strings, styleOf, screen);
  const { pinned, under, names, parents, attributesOf, pinnedAbove, dialogAbove, unseenAbove, words } = read;
  let [asked, feet] = [0, 0];
  const asks = (node) => asked++ < BARS_MOST && asksAboutCookies(node, read);
  const visits = (node, at) => asks(node) || (asked++ < BARS_MOST && isForAVisit(node, read, isBeside(at, viewportWidth, viewportHeight)));
  const told = [];
  const ends = Boolean(share.ends);
  for (const [node, box] of pinned) {
    const { bounds, held, drawn } = box;
    box.at = bounds[2] > 0 && bounds[3] > 0 ? bounds : held ? [held[0], held[1], held[2] - held[0], held[3] - held[1]] : null;
    if (!box.at) continue;
    const [, y, , h] = box.at;
    const ownBar = OWN_BARS.has(names[node]) && h <= viewportHeight * 0.5;
    // A box around a dialog alone is that dialog, and one nobody sees is kept
    // ready for later.
    if (unseenAbove(node) || dialogAbove(node) || saysConsent(attributesOf(node)) || (box.things && box.dialog === box.things) || (ownBar && y + h / 2 > viewportHeight / 2 && asks(node))) overlays.add(node);
    else if (ownBar || isPageChrome(box.at, viewportWidth, viewportHeight) || (feet < BARS_MOST && isFootBar(node, box.at, read, viewportWidth, viewportHeight, () => feet++))) for (const one of drawn) under.push(one);
    else {
      overlays.add(node);
      box.seen = common(box.at, screen);
      box.large = isLarge(box.seen, screen);
      box.ground = groundOf(box.seen, box.pieces);
      box.low = !box.large && y >= viewportHeight * TOP_PART;
      if (box.large || (hasSize(box.seen) && (!box.low || ends))) told.push([node, box]);
    }
  }
  // From the lowest up, each on the page as those before it left it. One in an
  // overlay is hidden with it, and one like the page's own beside it, as of
  // slides pinned one on the other, is the page's as well.
  told.sort((a, b) => a[1].paint - b[1].paint || a[0] - b[0]);
  const overlayAbove = (node) => {
    for (let at = pinnedAbove(parents[node]) || 0; at; at = pinnedAbove(parents[at - 1]) || 0) if (overlays.has(at - 1)) return true;
    return false;
  };
  const kindOf = (node) => {
    const [first] = (attributesOf(node).class || "").trim().split(/\s+/);
    return first || /^(?:SECTION|ARTICLE|LI)$/.test(names[node]) ? `${parents[node]} ${names[node]} ${first}` : "";
  };
  const fills = (extent) => hasSize(common(extent, screen)) && common(extent, screen).slice(2).reduce((w, h) => w * h) >= STAGE * viewportWidth * viewportHeight;
  const onStage = () => isOneDrawing(share) && (share.tiles >= STAGE || under.some(({ drawing, extent }) => drawing && fills(extent)));
  const buttons = new Map();
  for (const [node, { at }] of ends ? told.slice(0, MANY_OVERLAYS) : []) if (isButton(names[node], attributesOf(node))) buttons.set(parents[node], [...(buttons.get(parents[node]) || []), [node, at]]);
  const keys = new Set([...buttons.values()].flatMap((all) => [...keysOf(all)]));
  const own = new Set();
  let looks = 0;
  let walled = false;
  const takes = (node) => styleOf(read.placeOf.get(node), 9) !== "none";
  // What is drawn over all of the page and lets the pointer and the eye through to it, with
  // nothing on it to read or to press, is the page's own: the frame round a game's board, a
  // grain, confetti. One color over all of it is a dialog's dimming.
  const decorates = (node, { large, pieces }) =>
    large &&
    !takes(node) &&
    pieces.length <= PIECES_MOST &&
    pieces.every(({ at, solid, glass, drawing, tint }) => isLarge(at, screen) && (drawing || (solid < 0.5 && tint < 0.1 && !glass))) &&
    !controlsOf(node, read).controls.length;
  for (const [node, box] of told.slice(0, MANY_OVERLAYS)) {
    const { seen, drawn, pieces, ground, large } = box;
    if (overlayAbove(node) || (walled && !large && seen[3] > viewportHeight * TOP_PART)) continue;
    if (decorates(node, box)) {
      overlays.delete(node);
      continue;
    }
    // A wall put up over the drawing has a ground, and what stands on it comes after it.
    const panel = !walled && !(large && ground) && (onStage() || keys.has(node) || (ends && !large && asked++ < BARS_MOST && isKeypad(node, read)));
    if (panel ? (large ? isToast(attributesOf(node)) : visits(node, box.at)) : box.low) continue;
    const dims = Boolean(ground) && ground.solid < 1;
    const few = large && !dims ? A_FEW : 0;
    const whole = ground ? [{ at: seen, paint: ground.paint }] : pieces.length > PIECES_MOST ? [{ at: seen, paint: Infinity }] : pieces;
    // A sheet of glass with pictures alone under it and the page's words over
    // it is a background: drawn shapes, blurred.
    const sheet = large && dims && ground.glass;
    const behindWords = sheet && words.some((one) => one.paint > ground.paint && !apart(seen, one.extent));
    const covers = (thing) => {
      // A sheet of glass as large as the screen stands on a wallpaper.
      if (thing.map || apart(seen, thing.extent) || (sheet && (thing.large || (thing.picture && behindWords)))) return false;
      looks += whole.length * thing.boxes.length;
      return whole.some(({ at, paint }) => thing.paint < paint && reachesOver(at, thing, viewportHeight));
    };
    let covered = 0;
    if (!panel && (isGlassHeader(box, viewportHeight) ? asks(node) : dims || !own.has(kindOf(node)))) {
      for (const thing of under) {
        if (covers(thing)) covered++;
        if (covered > few || looks > LOOKS_MOST) break;
      }
    }
    if (looks > LOOKS_MOST) break;
    if (covered > few) {
      // Over a drawing alone it is a wall where it takes the pointer from that.
      walled = walled || (large && dims && under.some((thing) => (!thing.large || (thing.drawing && takes(node))) && covers(thing)));
      continue;
    }
    overlays.delete(node);
    // What is there for a visit alone goes out of the layer an app pins over all of its page.
    if (panel && large) for (const [one, at] of boxesIn(node, read, doc.layout.bounds, screen)) if (visits(one, at)) overlays.add(one);
    if (large && kindOf(node)) own.add(kindOf(node));
    for (const one of drawn) under.push(one);
  }
  return overlays;
}

// Whether a box its style pins is pinned to a part of the page and not to the screen: the
// browser pins one in a box that is moved, turned, scaled or blurred to that box, as the
// menu and the tabs of an app drawn in the frame of a phone, and it goes with it as the
// page scrolls. One whose holder spans the screen, as the shell of an app or the page's own
// wrapper does that came in moving, or runs from its top to its foot, as an app's column
// does, or has no size, one that hangs out of its holder, as a box put into a header of
// glass does, and one in a box that is pinned itself, are the screen's.
const OF_THE_PAGE = `function () {
  if (getComputedStyle(this).position !== "fixed" || !this.offsetParent) return false;
  const above = (el) => el.assignedSlot || el.parentElement || (el.parentNode && el.parentNode.host) || null;
  const holds = (s) =>
    [s.transform, s.translate, s.rotate, s.scale, s.perspective, s.filter, s.backdropFilter].some((value) => value && value !== "none") ||
    /paint|layout|strict|content/.test(s.contain) || /transform|translate|rotate|scale|perspective|filter|contain/.test(s.willChange);
  let holder = null;
  for (let at = above(this); at; at = above(at)) {
    const s = getComputedStyle(at);
    if (!holder && holds(s)) holder = at;
    if (s.position === "fixed" && !at.offsetParent) return false;
  }
  const [r, own] = [holder || this.offsetParent, this].map((el) => el.getBoundingClientRect());
  const wide = (Math.min(r.right, innerWidth) - Math.max(r.left, 0)) / innerWidth;
  const high = (Math.min(r.bottom, innerHeight) - Math.max(r.top, 0)) / innerHeight;
  const spans = (r.top <= 0.1 * innerHeight && r.bottom >= innerHeight - 1) || r.height >= 1.5 * innerHeight || (wide >= 0.95 && high >= 0.5);
  const [x, y] = [own.left + own.width / 2, own.top + own.height / 2];
  return r.width >= 1 && r.height >= 1 && !spans && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
}`;

// Hides the overlays, all but those up to a height that hold one of the nodes
// in keep: a site's header can float some way below the top edge. What is pinned to a
// part of the page, and does not say it is a cookie bar, stays on the picture too.
async function hideOverlays(cdp, viewportWidth, viewportHeight, keep = [], tallest = viewportHeight * 0.5) {
  const share = await openShare(cdp);
  const snap = await cdp.send("DOMSnapshot.captureSnapshot", { computedStyles: OVERLAY_STYLES, includePaintOrder: true });
  const doc = (snap.documents || [])[0];
  if (!doc || !doc.layout) return 0;
  const strings = snap.strings || [];
  const styleOf = (i, k) => strings[(doc.layout.styles[i] || [])[k]] || "";
  const overlays = overlaysOf(doc, strings, styleOf, viewportWidth, viewportHeight, share);
  const ids = doc.nodes.backendNodeId || [];
  keepAround(overlays, doc, keep, tallest);
  const backendIds = [...overlays].sort((a, b) => a - b).map((node) => ids[node]);
  if (backendIds.length === 0) return 0;
  await cdp.send("DOM.getDocument", { depth: 0 });
  const { nodeIds = [] } = await cdp.send("DOM.pushNodesByBackendIdsToFrontend", {
    backendNodeIds: backendIds.slice(0, MANY_OVERLAYS),
  });
  let hidden = 0;
  for (const nodeId of nodeIds) {
    if (timeLeft() < 5_000) break;
    if (!nodeId) continue;
    try {
      const { attributes = [] } = await cdp.send("DOM.getAttributes", { nodeId });
      const own = new Map(attributes.flatMap((name, k) => (k % 2 ? [] : [[name, attributes[k + 1]]])));
      if (!saysConsent({ id: own.get("id"), class: own.get("class") }) && (await isOfThePage(cdp, nodeId))) continue;
      await cdp.send("DOM.setAttributeValue", {
        nodeId,
        name: "style",
        value: `${own.get("style") || ""};display:none !important`,
      });
      hidden++;
    } catch {
      // A node that vanished meanwhile needs no hiding.
    }
  }
  await sleep(300);
  return hidden;
}

async function isOfThePage(cdp, nodeId) {
  try {
    const { object } = await inOwnWorld(cdp, (executionContextId) => cdp.send("DOM.resolveNode", { nodeId, executionContextId }, 5_000));
    const { result } = await cdp.send("Runtime.callFunctionOn", { objectId: object.objectId, functionDeclaration: OF_THE_PAGE, returnByValue: true }, 5_000);
    return Boolean(result) && result.value === true;
  } catch {
    return false;
  }
}

// Takes out of the overlays those around a node in keep (by the browser's own
// number of it), where they are no taller than tallest.
function keepAround(overlays, doc, keep, tallest) {
  if (!keep.length || !overlays.size) return;
  const kept = new Set(keep);
  const heights = new Map(doc.layout.nodeIndex.map((node, i) => [node, (doc.layout.bounds[i] || [])[3] || 0]));
  (doc.nodes.backendNodeId || []).forEach((id, node) => {
    if (!kept.has(id)) return;
    for (let at = node, depth = 0; at >= 0 && depth < 200; at = doc.nodes.parentIndex[at], depth++) {
      if (overlays.has(at) && heights.get(at) <= tallest) overlays.delete(at);
    }
  });
}

// A dialog often keeps the page from scrolling while it is open: with
// overflow:hidden on <html> or <body>, or with <body> pinned by position:fixed.
// The walk then stayed on the first screen, and what lies below it, the
// footer's logo too, was not in the page as it was read. Undone only where a
// pinned box, as an open dialog's is, lies over the page in its middle or low on
// the screen and is no side bar, and not where the page scrolls inside a pane of
// its own, as some apps do on purpose. <body> gets no scroll of its own: with
// <html> held too and both as tall as the screen, the page would then scroll
// inside it. Nothing is clicked: the dialog stays as it is. Says whether there
// was something to undo.
//
// Each member is read by the getter of its own prototype (OWN_MEMBER), as a
// form's fields and a page's names can stand before them.
const OWN_MEMBER = `
  const own = (type, name) => {
    const { get, value } = Object.getOwnPropertyDescriptor(type.prototype, name);
    return (on, ...rest) => (get || value).apply(on, rest);
  };`;
const FREE_SCROLL = `(() => {${OWN_MEMBER}
  const [rootOf, bodyOf] = ["documentElement", "body"].map((name) => own(Document, name));
  const [boxOf, shadowOf, tallOf, shownOf] = ["getBoundingClientRect", "shadowRoot", "scrollHeight", "clientHeight"].map((name) => own(Element, name));
  const styleOf = own(HTMLElement, "style");
  const [root, body] = [rootOf(document), bodyOf(document)];
  if (!(body instanceof HTMLElement) || !(root instanceof HTMLElement)) return false;
  const pinned = getComputedStyle(body).position === "fixed";
  const held = [root, body].filter((el) => /^(hidden|clip)$/.test(getComputedStyle(el).overflowY));
  if (!pinned && !held.length) return false;
  const fills = ({ left, right, top, bottom }) => (Math.min(right, innerWidth) - Math.max(left, 0)) * (Math.min(bottom, innerHeight) - Math.max(top, 0)) >= innerWidth * innerHeight / 2;
  const side = ({ left, right, width, height }) => height >= innerHeight / 2 && width <= innerWidth * 0.35 && (left <= 2 || right >= innerWidth - 2);
  // All that is in the middle, at the foot and in its two corners, one over the
  // other, as a dialog's backdrop is often a box beside it; a web component's
  // own elements too.
  const seen = new Set([body, root]);
  let over = false;
  let pane = false;
  for (const [x, y] of [[0.5, 0.5], [0.5, 0.95], [0.1, 0.9], [0.9, 0.9]]) {
    const trees = [document];
    for (let at = 0; at < trees.length && at < 50; at++) {
      const there = own(at ? ShadowRoot : Document, "elementsFromPoint")(trees[at], innerWidth * x, innerHeight * y);
      const pinnedFrom = there.findLastIndex((el) => getComputedStyle(el).position === "fixed");
      there.forEach((el, i) => {
        if (seen.has(el)) return;
        seen.add(el);
        const { position, overflowY } = getComputedStyle(el);
        const box = boxOf(el);
        if (position === "fixed" && !side(box)) over = true;
        if (i > pinnedFrom && /^(auto|scroll)$/.test(overflowY) && tallOf(el) > shownOf(el) + 1 && fills(box)) pane = true;
        if (shadowOf(el)) trees.push(shadowOf(el));
      });
    }
  }
  if (!over || pane) return false;
  const set = (el, name, value) => styleOf(el).setProperty(name, value, "important");
  if (held.includes(root)) set(root, "overflow-y", "auto");
  if (held.includes(body)) {
    if (getComputedStyle(body).overflowX !== "visible") set(body, "overflow-x", "clip");
    set(body, "overflow-y", "visible");
  }
  if (pinned) {
    set(body, "position", "static");
    set(body, "top", "auto");
  }
  return true;
})()`;
async function freeScroll(cdp) {
  const { result } = await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression: FREE_SCROLL, returnByValue: true }, 5_000)).catch(() => ({ result: {} }));
  return Boolean(result && result.value === true);
}

// Pictures still on their way when a capture starts: a capture first waits
// until every video in its frame shows a picture, every picture in it has
// loaded and no fade-in in it is still running, 8 s at most for the page.
// This only reads the page.
const PICTURE_WAIT_MS = 8_000;
let pictureWaitLeft = PICTURE_WAIT_MS;
const PENDING_PICTURES = `(clip) => {
  const inFrame = (r) => r.width >= 16 && r.height >= 16 &&
    r.left + scrollX < clip.x + clip.width && r.right + scrollX > clip.x &&
    r.top + scrollY < clip.y + clip.height && r.bottom + scrollY > clip.y;
  const shown = (el) => { const s = getComputedStyle(el); return s.display !== "none" && s.visibility !== "hidden"; };
  let pending = 0;
  for (const el of document.querySelectorAll("video, img")) {
    if (!inFrame(el.getBoundingClientRect()) || !shown(el)) continue;
    if (el.tagName === "VIDEO") {
      // A video with a picture, a poster, an error or no source is done.
      if (el.readyState >= 2 || el.poster || el.error || el.networkState === 3) continue;
      if (el.currentSrc || el.getAttribute("src") || el.querySelector("source[src]")) pending++;
    } else if (!el.complete || !(el.currentSrc || el.getAttribute("src"))) {
      // Still loading, or a lazy picture whose address the page sets once it sees it.
      pending++;
    }
  }
  for (const animation of document.getAnimations()) {
    const effect = animation.effect;
    const timing = effect && effect.getComputedTiming ? effect.getComputedTiming() : null;
    // A fade-in ends; a spinner, a marquee or a carousel's loop does not.
    if (animation.playState !== "running" || !timing || !(timing.endTime <= 3000)) continue;
    if (effect.target && effect.target.getBoundingClientRect && inFrame(effect.target.getBoundingClientRect())) pending++;
  }
  return pending;
}`;

function resetPictureWait() {
  pictureWaitLeft = PICTURE_WAIT_MS;
}

async function waitForPictures(cdp, clip) {
  const expression = `(${PENDING_PICTURES})(${JSON.stringify(clip)})`;
  let waited = false;
  while (pictureWaitLeft > 0 && timeLeft() > 30_000) {
    const pending = await cdp
      .send("Runtime.evaluate", { expression, returnByValue: true }, 5_000)
      .then(({ result }) => Number(result && result.value) || 0, () => 0);
    if (!pending) break;
    waited = true;
    await sleep(250);
    pictureWaitLeft -= 250;
  }
  // The last picture to arrive is painted on the next frame.
  if (waited) await sleep(200);
}

// A frame that lies on the screen is captured as the screen shows it: drawn
// again beyond the viewport, videos and some pictures came out as blank
// boxes. Only a frame that does not fit on the screen (a logo down in the
// footer) is drawn beyond it. The capture is waited for ms at most.
async function capture(cdp, x, y, width, height, scale = 1, beyondViewport = true, ms = 60_000) {
  await waitForPictures(cdp, { x, y, width, height });
  if (beyondViewport) {
    const m = await metrics(cdp);
    const onScreen = x >= 0 && x + width <= m.width + 1 && y >= m.scrollY - 1 && y + height <= m.scrollY + m.viewportHeight + 1;
    if (onScreen) beyondViewport = false;
  }
  return cdp.send(
    "Page.captureScreenshot",
    { format: "png", captureBeyondViewport: beyondViewport, clip: { x, y, width, height, scale } },
    ms,
  );
}

module.exports = { metrics, walk, waitForContent, nearest, isPageChrome, OWN_MEMBER, OVERLAY_STYLES, openShare, isOneDrawing, overlaysOf, keepAround, hideOverlays, freeScroll, resetPictureWait, capture };
