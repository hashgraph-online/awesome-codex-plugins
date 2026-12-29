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

// Back to the top in one turn of the wheel, from the left edge and, where the
// page is not there then, from its middle: an app's list at the left edge has a
// scroller of its own, which took the turn, and the page stood at its end while
// its logo and its first words were looked for. A page that neither turn
// brings there is sent there.
async function toTop(cdp, { width, height, viewportHeight }) {
  for (const x of [8, Math.floor(width / 2)]) {
    await wheel(cdp, x, Math.floor(viewportHeight / 2), -(height + viewportHeight));
    await sleep(600);
    if ((await metrics(cdp)).scrollY <= 0) return;
  }
  await cdp.send("Runtime.evaluate", { expression: "window.scrollTo({ top: 0, left: 0, behavior: 'instant' })" }).catch(() => {});
  await sleep(600);
}

// Wheel down a screen at a time until the bottom, re-reading the height so
// lazily loaded content extends the walk. If the page does not move (the
// pointer sits on an inner scroller), retry once from the left edge. Then
// back to the top.
async function walk(cdp) {
  let m = await metrics(cdp);
  const step = Math.max(200, Math.floor(m.viewportHeight * 0.8));
  const midY = Math.floor(m.viewportHeight / 2);
  for (let i = 0; i < 80 && timeLeft() > 20_000; i++) {
    if (m.scrollY + m.viewportHeight >= m.height - 2) break;
    const before = m.scrollY;
    await wheel(cdp, Math.floor(m.width / 2), midY, step);
    await sleep(STEP_PAUSE_MS);
    m = await metrics(cdp);
    if (m.scrollY === before) {
      await wheel(cdp, 8, midY, step);
      await sleep(STEP_PAUSE_MS);
      m = await metrics(cdp);
      if (m.scrollY === before) break;
    }
  }
  await sleep(800);
  await toTop(cdp, m);
}

// A single-page app can show a bare loading screen for a long time (25 s on
// one site, in a fresh browser). The page is looked at once in any case, and
// then, up to 30 s while the run has the time for it, until it is taller than
// the screen or has a link or an image. Says "content" once the page shows
// some, "loader" when it is still a bare loader after the whole wait, and
// "no time" when the run had no time left to wait that long.
async function waitForContent(cdp) {
  for (let waited = 0; ; waited += 1_000) {
    const m = await metrics(cdp);
    if (m.height > m.viewportHeight + 50) return "content";
    const snap = await cdp.send("DOMSnapshot.captureSnapshot", { computedStyles: [] });
    const names = (((snap.documents || [])[0] || {}).nodes || {}).nodeName || [];
    if (names.some((i) => snap.strings[i] === "A" || snap.strings[i] === "IMG")) return "content";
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
const OVERLAY_STYLES = ["position", "z-index", "opacity", "background-color", "background-image", "backdrop-filter", "overflow-x", "overflow-y", "visibility"];
const DRAWN = new Set(["#text", "IMG", "svg", "VIDEO", "CANVAS"]);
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
    return boxes.length ? { boxes, extent: around(boxes), picture, large: picture && isLarge(boxes[0], screen), paint: paints[i] || 0 } : null;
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
      const thing = drawn ? thingOf(node, i, [x, y, w, h]) : null;
      if (thing && shown) (of ? of.drawn : under).push(thing);
      if (thing && of) {
        of.things++;
        if (dialogAbove(node)) of.dialog++;
      }
      if (shown && of && of.pieces.length <= PIECES_MOST) {
        const seen = common([x, y, w, h], windowOf(node));
        const solid = drawn ? 1 : solidity(styleOf(i, 3), styleOf(i, 4), styleOf(i, 5)) * Number(styleOf(i, 2) || 1);
        if (solid && hasSize(seen)) of.pieces.push({ at: seen, paint: paints[i] || 0, solid, glass: !drawn && isGlass(styleOf(i, 5)) });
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
  return { pinned, under, words, names, parents, attributesOf, pinnedAbove, dialogAbove, unseenAbove, textOf, shown: (node) => placeOf.has(node) && !unseenAbove(node) };
}

// The ground of the whole of a box, its own or that of a box in it: how solid it
// is, and from which place in the order of painting on.
function groundOf([x, y, w, h], pieces) {
  let ground = null;
  for (const { at: [px, py, pw, ph], paint, solid, glass } of pieces) {
    if (px > x + 2 || py > y + 2 || px + pw < x + w - 2 || py + ph < y + h - 2) continue;
    if (!ground || solid > ground.solid) ground = { solid, paint, glass };
  }
  return ground;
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
// box is an overlay.
function overlaysOf(doc, strings, styleOf, viewportWidth, viewportHeight) {
  const screen = [0, 0, viewportWidth, viewportHeight];
  const overlays = new Set();
  const read = pinnedOf(doc, strings, styleOf, screen);
  const { pinned, under, names, parents, attributesOf, pinnedAbove, dialogAbove, unseenAbove, words } = read;
  let asked = 0;
  const asks = (node) => asked++ < BARS_MOST && asksAboutCookies(node, read);
  const told = [];
  for (const [node, box] of pinned) {
    const { bounds, held, drawn } = box;
    box.at = bounds[2] > 0 && bounds[3] > 0 ? bounds : held ? [held[0], held[1], held[2] - held[0], held[3] - held[1]] : null;
    if (!box.at) continue;
    const [, y, , h] = box.at;
    const ownBar = OWN_BARS.has(names[node]) && h <= viewportHeight * 0.5;
    // A box around a dialog alone is that dialog, and one nobody sees is kept
    // ready for later.
    if (unseenAbove(node) || dialogAbove(node) || saysConsent(attributesOf(node)) || (box.things && box.dialog === box.things) || (ownBar && y + h / 2 > viewportHeight / 2 && asks(node))) overlays.add(node);
    else if (ownBar || isPageChrome(box.at, viewportWidth, viewportHeight)) for (const one of drawn) under.push(one);
    else {
      overlays.add(node);
      box.seen = common(box.at, screen);
      box.large = isLarge(box.seen, screen);
      box.ground = groundOf(box.seen, box.pieces);
      if (box.large || (hasSize(box.seen) && y < viewportHeight * TOP_PART)) told.push([node, box]);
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
  const own = new Set();
  let looks = 0;
  let walled = false;
  for (const [node, box] of told.slice(0, MANY_OVERLAYS)) {
    const { seen, drawn, pieces, ground, large } = box;
    if (overlayAbove(node) || (walled && !large && seen[3] > viewportHeight * TOP_PART)) continue;
    const dims = Boolean(ground) && ground.solid < 1;
    const few = large && !dims ? A_FEW : 0;
    const whole = ground ? [{ at: seen, paint: ground.paint }] : pieces.length > PIECES_MOST ? [{ at: seen, paint: Infinity }] : pieces;
    // A sheet of glass with pictures alone under it and the page's words over
    // it is a background: drawn shapes, blurred.
    const sheet = large && dims && ground.glass;
    const behindWords = sheet && words.some((one) => one.paint > ground.paint && !apart(seen, one.extent));
    const covers = (thing) => {
      // A sheet of glass as large as the screen stands on a wallpaper.
      if (apart(seen, thing.extent) || (sheet && (thing.large || (thing.picture && behindWords)))) return false;
      looks += whole.length * thing.boxes.length;
      return whole.some(({ at, paint }) => thing.paint < paint && reachesOver(at, thing, viewportHeight));
    };
    let covered = 0;
    if (isGlassHeader(box, viewportHeight) ? asks(node) : dims || !own.has(kindOf(node))) {
      for (const thing of under) {
        if (covers(thing)) covered++;
        if (covered > few || looks > LOOKS_MOST) break;
      }
    }
    if (looks > LOOKS_MOST) break;
    if (covered > few) {
      walled = walled || (large && dims && under.some((thing) => !thing.large && covers(thing)));
      continue;
    }
    overlays.delete(node);
    if (large && kindOf(node)) own.add(kindOf(node));
    for (const one of drawn) under.push(one);
  }
  return overlays;
}

// Hides the overlays, all but those up to a height that hold one of the nodes
// in keep: a site's header can float some way below the top edge.
async function hideOverlays(cdp, viewportWidth, viewportHeight, keep = [], tallest = viewportHeight * 0.5) {
  const snap = await cdp.send("DOMSnapshot.captureSnapshot", { computedStyles: OVERLAY_STYLES, includePaintOrder: true });
  const doc = (snap.documents || [])[0];
  if (!doc || !doc.layout) return 0;
  const strings = snap.strings || [];
  const styleOf = (i, k) => strings[(doc.layout.styles[i] || [])[k]] || "";
  const overlays = overlaysOf(doc, strings, styleOf, viewportWidth, viewportHeight);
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
      const at = attributes.indexOf("style");
      const style = at >= 0 && at % 2 === 0 ? attributes[at + 1] : "";
      await cdp.send("DOM.setAttributeValue", {
        nodeId,
        name: "style",
        value: `${style};display:none !important`,
      });
      hidden++;
    } catch {
      // A node that vanished meanwhile needs no hiding.
    }
  }
  await sleep(300);
  return hidden;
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

module.exports = { metrics, walk, waitForContent, nearest, isPageChrome, OWN_MEMBER, OVERLAY_STYLES, overlaysOf, keepAround, hideOverlays, freeScroll, resetPictureWait, capture };
