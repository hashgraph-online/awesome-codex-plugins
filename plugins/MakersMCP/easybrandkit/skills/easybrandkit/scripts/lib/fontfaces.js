"use strict";

// The fonts the page had loaded for its headings and its text, for the card
// to draw their two names in (see card.js). They come from the answers the
// browser had for the page: nothing is asked for again, and no font file goes
// into the kit.

const { inOwnWorld } = require("./chrome");
const { sleep } = require("./time");

// As much of the page's fonts as is kept while it is read, one font at most,
// and all that goes into the card's page.
const KEPT_MOST = 8_000_000;
const FACES_MOST = 2_000_000;
const WAIT = 5_000;
// The most of the page's rules looked at, as a page can hold any number.
const RULES_MOST = 2_000;
// What the browser asks for again once its inspector looks at the page's
// styles, and as many addresses of these as are stopped one by one.
const ASKED_AGAIN = /^(Stylesheet|Manifest)$/;
const STOPPED_MOST = 5_000;

const familyOf = (name) => String(name || "").replace(/["']/g, "").trim().toLowerCase();

// The fonts the tab's page gets from here on, by the address its sheets name
// them by, each taken as it has come, as the browser drops an answer once
// others need its room. take() ends that and gives them, once those under way
// are here, and beside them what the page got that rulesOf() has to stop.
function keepFonts(cdp) {
  const again = new Set();
  const asked = new Map();
  const kept = new Map();
  const taking = new Set();
  let room = KEPT_MOST;
  cdp.on("Network.requestWillBeSent", ({ requestId, type, request }) => {
    if (ASKED_AGAIN.test(type) && request && again.size <= STOPPED_MOST) again.add(String(request.url));
    if (type === "Font" && room > 0 && request && !asked.has(requestId)) asked.set(requestId, String(request.url));
  });
  cdp.on("Network.loadingFailed", ({ requestId }) => asked.delete(requestId));
  cdp.on("Network.loadingFinished", ({ requestId }) => {
    const address = asked.get(requestId);
    if (!asked.delete(requestId) || room <= 0) return;
    const one = cdp.send("Network.getResponseBody", { requestId }, WAIT).then(({ body = "", base64Encoded }) => {
      const font = base64Encoded ? body : "";
      const size = Math.floor(font.length * 0.75);
      if (!size || size > Math.min(FACES_MOST, room)) return;
      room -= size;
      kept.set(address, font);
    });
    taking.add(one);
    one.catch(() => {}).then(() => taking.delete(one));
  });
  return async () => {
    room = 0;
    asked.clear();
    await Promise.allSettled([...taking]);
    return { kept, again };
  };
}

// The page's own @font-face rules that are loaded, as the browser tells them
// to its inspector once that looks at the page's styles. It asks for the
// page's style sheets and its manifest again then, so those are stopped for
// that moment, and none goes out. Not all requests of the tab: one a script of
// the page makes meanwhile would fail, and with --facts the page's text is
// read after this, with what it says of that.
async function rulesOf(cdp, again) {
  const rules = [];
  cdp.on("CSS.fontsUpdated", ({ font }) => font && rules.length < RULES_MOST && rules.push(font));
  try {
    await cdp.send("Network.setBlockedURLs", { urls: again.size > STOPPED_MOST ? ["*"] : [...again] }, WAIT);
    await cdp.send("CSS.enable", {}, WAIT);
  } finally {
    await cdp.send("Network.setBlockedURLs", { urls: [] });
  }
  for (let tries = 0; !rules.length && tries < 10; tries++) await sleep(50);
  await cdp.send("CSS.disable", {}, WAIT);
  return rules;
}

const covers = (range) => {
  const parts = String(range || "U+0-10FFFF").slice(0, 10_000).split(",").map((part) => /^\s*u\+([0-9a-f?]+)(?:-([0-9a-f]+))?\s*$/i.exec(part)).filter(Boolean);
  const spans = parts.map(([, from, to]) => [parseInt(from.replace(/\?/g, "0"), 16), parseInt(to || from.replace(/\?/g, "F"), 16)]);
  return (code) => spans.some(([from, to]) => code >= from && code <= to);
};
// The weights a rule gives as numbers, and how far they are from 400, the
// weight the card draws the names in.
const weightsOf = (rule) => String(rule.fontWeight || "400").replace(/normal/g, "400").replace(/bold/g, "700").split(/\s+/).map(Number).filter((n) => n >= 1 && n <= 1000);
const farFrom400 = (rule) => {
  const list = weightsOf(rule);
  return list.length ? Math.max(0, Math.min(...list) - 400, 400 - Math.max(...list)) : 1000;
};

// { heading, body }: for each of the two names of fonts the files that draw
// it, [{ font, weight }], or nothing where the page had not loaded that font
// or it cannot be had, so the name is drawn as any other word of the card's.
async function facesOf(cdp, take, fonts) {
  const { kept, again } = await take();
  const names = Object.entries(fonts).filter(([, name]) => name);
  const look = "[...document.fonts].filter((face) => face.status === 'loaded').slice(0, 2000).map((face) => face.family.slice(0, 200))";
  const { result } = await inOwnWorld(cdp, (contextId) => cdp.send("Runtime.evaluate", { contextId, expression: look, returnByValue: true }, WAIT));
  const loaded = new Set([].concat(result.value || []).map(familyOf));
  if (!names.some(([, name]) => loaded.has(familyOf(name)))) return {};
  const rules = (await rulesOf(cdp, again)).filter((rule) => /^(normal)?$/.test(rule.fontStyle || ""));
  const fileOf = ({ src = "" }) => (/^data:/i.test(src) ? (/^data:[^,]{0,200};base64,([a-z0-9+/=]+)$/i.exec(src) || [])[1] : kept.get(src));
  const faces = {};
  let room = FACES_MOST;
  for (const [role, name] of names) {
    const own = rules
      .filter((rule) => familyOf(rule.fontFamily) === familyOf(name))
      .sort((a, b) => farFrom400(a) - farFrom400(b))
      .map((rule) => ({ font: fileOf(rule), weight: weightsOf(rule).join(" "), has: covers(rule.unicodeRange) }))
      .filter((rule) => rule.font);
    const files = new Map();
    for (const letter of new Set(name)) {
      const one = own.find((rule) => rule.has(letter.codePointAt(0)));
      if (one) files.set(one.font, one.weight);
    }
    const size = [...files.keys()].reduce((sum, font) => sum + font.length * 0.75, 0);
    if (!files.size || size > room) continue;
    room -= size;
    faces[role] = [...files].map(([font, weight]) => ({ font, weight }));
  }
  return faces;
}

module.exports = { keepFonts, facesOf };
