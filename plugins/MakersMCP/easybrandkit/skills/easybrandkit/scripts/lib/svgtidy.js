"use strict";

// What the browser does with a drawing beside the cleaning of svgclean.js: it judges one
// before anything is drawn, takes out what is not drawn and every name that says
// something, and compares two. Functions of the browser, handed over as text, that see
// nothing of this file but what their text is given with. Two kits have this file, and
// it names neither.

// Functions and constants as the text of one function, `main` being the last of them.
function asText(main, constants, functions) {
  const written = (value) => (value instanceof RegExp ? String(value) : JSON.stringify(value));
  const all = Object.entries(constants).map(([name, value]) => `const ${name} = ${written(value)};`);
  return `async function (...given) {\n${[...all, ...functions.map(String)].join("\n")}\nreturn (${main}).apply(this, given);\n}`;
}

// ─── judged before it is drawn ────────────────────────────────────────────

// Reads an SVG and draws nothing: "", or what in it cannot be taken, as the end of the
// sentence "mark.svg ...". `most` parts at most once its `use` are followed.
function judged(text, most) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const root = doc.documentElement;
  if (doc.getElementsByTagName("parsererror").length || root.localName !== "svg")
    return "is no valid XML; save it anew from the program it was drawn with";
  if (!(root instanceof SVGSVGElement))
    return 'does not say that it is an SVG; its first tag needs xmlns="http://www.w3.org/2000/svg"';
  // Of other names are the notes of drawing programs, which nobody draws.
  const all = [root, ...root.querySelectorAll("*")].filter((el) => el.namespaceURI === root.namespaceURI);
  const styles = [...root.querySelectorAll("style, [style]")];
  const css = styles.map((el) => plainCss(el.localName === "style" ? el.textContent : el.getAttribute("style")));
  const MOVES = /^(?:animate|animateColor|animateMotion|animateTransform|set|discard)$/;
  const STILL = "(?:none|initial|unset|inherit|revert)\\s*(?:!important\\s*)?(?:[;}]|$)";
  const STYLED = new RegExp(`(?:^|[\\s;{])(?:-\\w+-)?animation(?:-name)?\\s*:\\s*(?!${STILL})`, "i");
  if (all.some((el) => MOVES.test(el.localName)) || css.some((one) => /@(?:-\w+-)?keyframes\b/i.test(one) || STYLED.test(one)))
    return "moves; give a still drawing";
  // One for a program of its own, as Illustrator writes it, is drawn by no browser.
  const isWeb = (el) => el.localName === "foreignObject" && !el.hasAttribute("requiredExtensions");
  if (all.some(isWeb)) return "holds a part of a web page (foreignObject); export it as plain SVG";
  const OUTSIDE = "draws a part from an address outside the file; put that part into the file, or draw it as lines";
  if ([...doc.childNodes].some((node) => node.nodeType === 7 && node.target === "xml-stylesheet")) return OUTSIDE;
  if (css.some((one) => /@import/i.test(one))) return OUTSIDE;
  for (const address of [...all.flatMap(addressesOf), ...css.flatMap(addresses)]) {
    if (!address || address.startsWith("#")) continue;
    if (!/^data:/i.test(address)) return OUTSIDE;
    if (/^data:image\/svg/i.test(address)) return "holds a drawing inside a picture; put its parts into the file itself";
    if (/^data:image\/(?!png|jpe?g|webp)/i.test(address)) return "holds a picture that is no JPEG, PNG or WebP; export it again";
  }
  if (all.length > most || drawnElements(doc, root) > most) {
    const bound = String(most).replace(/\B(?=(\d{3})+$)/g, ",");
    return `comes to more than ${bound} parts once all its copies (use) are drawn; export it simpler`;
  }
  return "";
}

// CSS without its comments and with its escapes solved, so that a word in it is found
// however it is written.
function plainCss(css) {
  const signOf = (all, hex, letter) => (hex ? String.fromCodePoint(Math.min(parseInt(hex, 16) || 0xfffd, 0x10ffff)) : letter);
  return css.replace(/\/\*[^]*?(?:\*\/|$)/g, " ").replace(/\\([0-9a-f]{1,6})\s?|\\([^])/gi, signOf);
}

// Each url() of a value, without its quotes.
function addresses(value) {
  if (!/url\(/i.test(value)) return [];
  const all = value.matchAll(/url\(\s*(?:"([^"]*)"|'([^']*)'|([^)"']*))/gi);
  return [...all].map(([, double, single, plain]) => (double ?? single ?? plain).trim());
}
function addressesOf(el) {
  return [...el.attributes].flatMap(({ localName, namespaceURI, value }) => {
    if (localName === "href" || localName === "src") return el.localName === "a" ? [] : [value.trim()];
    return namespaceURI || localName === "style" ? [] : addresses(value);
  });
}

// How many elements are drawn once every `use` stands for what it names: 1,074 bytes
// of them, each naming ten of the next, took 1.1 GB. Counted from the leaves up, each
// element once; one that names what it stands in is not followed, as Chrome does not.
function drawnElements(doc, root) {
  const total = new Map();
  const stack = [[root, false]];
  const open = new Set();
  const partsOf = (element) => {
    const parts = [...element.children];
    const address = () => element.getAttribute("href") || element.getAttributeNS("http://www.w3.org/1999/xlink", "href") || "";
    const href = element.localName === "use" ? address() : "";
    const named = href.trim().startsWith("#") ? doc.getElementById(href.trim().slice(1)) : null;
    return named ? [...parts, named] : parts;
  };
  while (stack.length) {
    const [element, left] = stack.pop();
    if (left) {
      open.delete(element);
      total.set(element, partsOf(element).reduce((sum, part) => sum + (total.get(part) || 0), 1));
    } else if (!total.has(element) && !open.has(element)) {
      open.add(element);
      stack.push([element, true]);
      for (const part of partsOf(element)) if (!total.has(part) && !open.has(part)) stack.push([part, false]);
    }
  }
  return total.get(root);
}

// ─── what is not drawn ────────────────────────────────────────────────────

const SVG = "http://www.w3.org/2000/svg";
const HOLDERS = "defs, symbol, clipPath, mask, pattern, marker, linearGradient, radialGradient, filter";
const SHAPES = "path, rect, circle, ellipse, line, polyline, polygon, text, image, use";

// The clean drawing without what is not drawn and without its names: { text, hidden, w,
// h, dark }, `hidden` the parts that were there and not seen and `dark` whether it had
// other colors for a dark screen, or { why }: "size" or "words". The browser itself is
// asked what it draws, so the drawing stands in the page meanwhile.
function tidied(text) {
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const root = document.importNode(doc.documentElement, true);
  const sides = sidesOf(root);
  if (!sides) return { why: "size" };
  const dark = lightAlone(root);
  const own = root.getAttribute("style");
  const share = 500 / Math.max(sides.w, sides.h);
  const placed = { position: "absolute", left: "0", top: "0", margin: "0", width: `${sides.w * share}px`, height: `${sides.h * share}px` };
  for (const [name, value] of Object.entries(placed)) root.style.setProperty(name, value, "important");
  document.body.replaceChildren(root);
  try {
    const hidden = withoutHidden(root);
    for (const el of root.querySelectorAll("title, desc, metadata")) el.remove();
    const words = wordsIn(root);
    if (words.some((el) => !facesIn(root).has(familyOf(el)))) return { why: "words" };
    if (own === null) root.removeAttribute("style");
    else root.setAttribute("style", own);
    withoutNames(root, words.length > 0);
    root.setAttribute("viewBox", sides.box.join(" "));
    for (const el of [...root.querySelectorAll("g, defs")].reverse()) if (!el.children.length && !el.id) el.remove();
    return { text: new XMLSerializer().serializeToString(root), hidden, w: sides.w, h: sides.h, dark };
  } finally {
    document.body.replaceChildren();
  }
}

// The box of a drawing and the sides it is shown with, or null where neither is told.
function sidesOf(root) {
  const box = (root.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
  const boxed = box.length === 4 && box.every(Number.isFinite) && box[2] > 0 && box[3] > 0;
  const [w, h] = ["width", "height"].map((side) => pixels(root.getAttribute(side)));
  if (w === 0 || h === 0 || (!boxed && !(w && h))) return null;
  if (!boxed) return { box: [0, 0, w, h], w, h };
  const shape = box[2] / box[3];
  return { box, w: w || (h ? h * shape : box[2]), h: h || (w ? w / shape : box[3]) };
}

// A length as pixels, 0 for none at all, or null for one that hangs on what is around
// it, as a share does.
function pixels(value) {
  const length = /^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?)\s*(px|pt|pc|mm|cm|in|)\s*$/i.exec(value || "");
  if (!length) return null;
  const unit = { px: 1, "": 1, pt: 4 / 3, pc: 16, mm: 96 / 25.4, cm: 96 / 2.54, in: 96 }[length[2].toLowerCase()];
  return Math.max(0, Number(length[1]) * unit);
}

// Its style sheets without a rule that hangs on the screen, so that every reader sees
// the drawing that was looked at: of the colors for a light and for a dark screen the
// light ones stay. Whether there were any.
function lightAlone(root) {
  const SCHEME = /prefers-color-scheme/i;
  let dark = false;
  const flat = (rules) =>
    [...rules].flatMap((rule) => {
      if (rule instanceof CSSMediaRule) {
        const asks = SCHEME.test(rule.conditionText);
        dark = dark || asks;
        return asks && matchMedia(rule.conditionText).matches ? flat(rule.cssRules) : [];
      }
      if (rule instanceof CSSSupportsRule) return CSS.supports(rule.conditionText) ? flat(rule.cssRules) : [];
      return rule instanceof CSSStyleRule || rule instanceof CSSFontFaceRule ? [rule.cssText] : [];
    });
  for (const style of [...root.querySelectorAll("style")]) {
    const media = style.getAttribute("media");
    dark = dark || SCHEME.test(media || "");
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(style.textContent);
    style.textContent = media && !matchMedia(media).matches ? "" : flat(sheet.cssRules).join("\n");
    for (const { name } of [...style.attributes]) style.removeAttribute(name);
  }
  return dark;
}

// The ids that some part of the drawing names.
function namedIds(root) {
  const URL = /url\(\s*["']?#([^"')]+)["']?\s*\)/g;
  const ids = new Set();
  for (const el of [root, ...root.querySelectorAll("*")]) {
    if (el.localName === "style") for (const [, id] of el.textContent.matchAll(URL)) ids.add(id);
    for (const { localName, value } of el.attributes) {
      if (localName === "href" && value.startsWith("#")) ids.add(value.slice(1));
      for (const [, id] of value.matchAll(URL)) ids.add(id);
    }
  }
  return ids;
}

// Takes out the parts the browser does not draw, and gives how many of them showed
// something: a part that is there to be used and is not, one that is hidden, clear or
// outside, and one that is neither filled nor lined.
function withoutHidden(root) {
  let hidden = 0;
  // Those of a <switch> the browser passes over.
  for (const chooser of root.querySelectorAll("switch")) {
    const children = [...chooser.children].filter((el) => el.localName !== "style");
    const taken = children.find(speaksHere);
    for (const el of children) if (el !== taken) el.remove();
  }
  for (const el of root.querySelectorAll("[systemLanguage]")) if (!speaksHere(el)) el.remove();
  for (const el of root.querySelectorAll("text")) if (!el.textContent.trim() && !el.closest(HOLDERS)) el.remove();
  hidden += withoutUnused(root);
  const ids = namedIds(root);
  const box = root.getBoundingClientRect();
  for (const el of root.querySelectorAll(`g, svg, switch, ${SHAPES}`)) {
    if (!el.isConnected || el.closest(HOLDERS)) continue;
    if ([el, ...el.querySelectorAll("[id]")].some(({ id }) => id && ids.has(id))) continue;
    if (!isUnseen(el, box, root)) continue;
    el.remove();
    hidden++;
  }
  // What only a hidden part used is used by nobody now.
  withoutUnused(root);
  return hidden;
}
function speaksHere(el) {
  const asked = el.getAttribute("systemLanguage");
  if (asked === null) return true;
  const mine = navigator.languages.map((one) => one.toLowerCase());
  const known = asked.toLowerCase().split(",").map((one) => one.trim()).filter(Boolean);
  return known.some((one) => mine.some((own) => own === one || own.startsWith(`${one}-`)));
}
function withoutUnused(root) {
  let hidden = 0;
  for (let found = true; found; ) {
    found = false;
    const ids = namedIds(root);
    for (const el of root.querySelectorAll(`defs > *, ${HOLDERS}`)) {
      if (!el.isConnected || ["defs", "style"].includes(el.localName)) continue;
      if ([el, ...el.querySelectorAll("[id]")].some(({ id }) => id && ids.has(id))) continue;
      if (el.querySelector("style")) continue;
      // A gradient or a clip nobody uses shows nothing, and is no part to look for.
      if (el.localName === "symbol" || el.matches(`g, ${SHAPES}`)) hidden++;
      el.remove();
      found = true;
    }
  }
  return hidden;
}
function isUnseen(el, box, root) {
  const look = getComputedStyle(el);
  if (look.display === "none" || look.opacity === "0") return true;
  if (look.visibility !== "visible" && !el.children.length) return true;
  const marked = [look.markerStart, look.markerMid, look.markerEnd].some((one) => one && one !== "none");
  for (let at = el; at && at !== root.parentNode; at = at.parentElement) if (getComputedStyle(at).filter !== "none") return false;
  if (el.matches("g, svg, switch") || marked) return false;
  const { left, right, top, bottom, width, height } = el.getBoundingClientRect();
  if ((width || height) && (right < box.left || left > box.right || bottom < box.top || top > box.bottom)) return true;
  if (el.matches("image, use") || (el.localName === "text" && el.children.length)) return false;
  const none = (paint, share) => paint === "none" || share === "0" || /^rgba\(.*, 0\)$/.test(paint);
  return none(look.fill, look.fillOpacity) && (none(look.stroke, look.strokeOpacity) || parseFloat(look.strokeWidth) === 0);
}

// ─── its words and its names ──────────────────────────────────────────────

// The parts of the drawing with a word in them.
function wordsIn(root) {
  const written = (el) => [...el.childNodes].some((node) => (node.nodeType === 3 || node.nodeType === 4) && node.data.trim());
  return [...root.querySelectorAll("text, text *")].filter(written);
}
function firstFamily(list) {
  const [, double, single, plain] = /^\s*(?:"((?:\\[^]|[^"\\])*)"|'((?:\\[^]|[^'\\])*)'|([^,]*))/.exec(list || "");
  return plainCss(double ?? single ?? plain).trim().toLowerCase();
}
function familyOf(el) {
  return firstFamily(getComputedStyle(el).fontFamily);
}
// The fonts the file itself holds, by their names in small letters.
function facesIn(root) {
  const rules = [...root.querySelectorAll("style")].flatMap(({ sheet }) => [...sheet.cssRules]);
  const held = rules.filter((rule) => rule instanceof CSSFontFaceRule && /url\(["']?data:/i.test(rule.style.getPropertyValue("src")));
  return new Set(held.map((rule) => firstFamily(rule.style.getPropertyValue("font-family"))));
}

// The words a drawing's attributes have beside numbers, colors and names. Any other word
// is no value of a drawing: a browser passes over it, and a person reads it.
const VALUES = [
  "none", "auto", "normal", "inherit", "initial", "in", "ex", "em", "px", "pt", "pc", "mm", "cm", "deg", "rad", "grad", "turn", "rem", "vw",
  "vh",
  "userSpaceOnUse", "objectBoundingBox", "userSpace", "strokeWidth", "pad", "reflect", "repeat", "start", "middle", "end",
  "auto-start-reverse", "xMinYMin", "xMidYMin", "xMaxYMin", "xMinYMid", "xMidYMid", "xMaxYMid", "xMinYMax", "xMidYMax", "xMaxYMax",
  "meet", "slice", "matrix", "translate", "translateX", "translateY", "rotate", "scale", "scaleX", "scaleY", "skewX", "skewY", "over",
  "out", "atop", "xor", "lighter", "arithmetic", "multiply", "screen", "darken", "lighten", "overlay", "color-dodge", "color-burn",
  "hard-light",
  "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity", "saturate", "hueRotate", "luminanceToAlpha",
  "identity", "table", "discrete", "linear", "gamma", "erode", "dilate", "fractalNoise", "turbulence", "stitch", "noStitch", "duplicate",
  "wrap", "R", "G", "B", "A", "true", "false", "spacing", "spacingAndGlyphs", "align", "exact", "left", "right", "preserve", "default",
];
const SOURCES = ["SourceGraphic", "SourceAlpha", "BackgroundImage", "BackgroundAlpha", "FillPaint", "StrokePaint"];
// Properties and attributes of words alone.
const OF_WORDS = new RegExp(`^(?:${[
  "font", "letter-spacing", "word-", "text-", "line-height", "white-space", "writing-mode", "direction", "unicode-bidi", "dominant-",
  "alignment-", "baseline-", "glyph-", "tab-size", "hyphen",
].join("|")})`);
const NO_USE = new RegExp(`^(?:${[
  "aria-", "data-", "role$", "lang$", "xml:", "version$", "baseProfile$", "systemLanguage$", "media$", "cursor$", "pointer-events$",
  "will-change$", "animation", "transition", "content$", "font-language-override$", "font-palette$",
].join("|")})`);

// The settings of a font people use, by the four letters each is called.
const SETTING =
  /^"(?:liga|clig|calt|kern|dlig|hlig|smcp|c2sc|lnum|onum|pnum|tnum|zero|frac|case|salt|swsh|titl|ss\d\d|cv\d\d|wght|wdth|opsz|slnt|ital)"/;

// Every name of the drawing's own made one of a letter and a number, and every value
// that is none taken out.
function withoutNames(root, words) {
  const names = { "#": new Map(), ".": new Map(), "-": new Map(), r: new Map(), f: new Map() };
  const named = (kind, letter, name) => {
    if (!names[kind].has(name)) names[kind].set(name, `${letter}${names[kind].size + 1}`);
    return names[kind].get(name);
  };
  const all = [root, ...root.querySelectorAll("*")];
  const ids = namedIds(root);
  const valuesOf = (el) => (el.localName === "style" ? el.textContent : [...el.attributes].map(({ value }) => value).join(" "));
  const vars = new Set(all.flatMap((el) => [...valuesOf(el).matchAll(/var\(\s*(--[^\s,)]+)/g)]).map(([, name]) => name));
  const to = {
    id: (name) => named("#", "p", name),
    className: (name) => named(".", "c", name),
    property: (name) => named("-", "--v", name),
    result: (name) => named("r", "r", name),
    family: (name) => named("f", "f", firstFamily(name)),
  };
  const faces = facesIn(root);
  // Asked for now, as each rule is changed where it stands.
  const used = new Set(wordsIn(root).map(familyOf));
  // What stands in a style, less what says nothing here, with the new names.
  const declared = (style) => {
    for (const name of [...style]) {
      const spare = NO_USE.test(name) || name === "color-scheme" || (!words && OF_WORDS.test(name));
      const ownIdle = name.startsWith("--") && !(vars.has(name) && isDrawn(style.getPropertyValue(name)));
      if (spare || ownIdle) style.removeProperty(name);
    }
    const family = style.getPropertyValue("font-family");
    if (family) {
      if (faces.has(firstFamily(family))) style.setProperty("font-family", to.family(family));
      else style.removeProperty("font-family");
    }
    for (const name of ["font-feature-settings", "font-variation-settings"]) {
      const settings = style.getPropertyValue(name).split(",");
      if (settings.some((one) => /["']/.test(one) && !SETTING.test(one.trim()))) style.removeProperty(name);
    }
    // The names a font has on somebody's computer, and what kind a file says it is of.
    const source = style.getPropertyValue("src");
    if (source) style.setProperty("src", fontFile(source));
    const URL = /url\(\s*["']?#([^"')]+)["']?\s*\)|url\("[^"]*"\)|--[\w\u0080-\uffff-]+/g;
    return style.cssText.replace(URL, (whole, id) => {
      if (id) return `url("#${to.id(id)}")`;
      return whole.startsWith("--") ? to.property(whole) : whole;
    });
  };

  const classes = new Set();
  for (const el of root.querySelectorAll("style")) {
    const kept = [...el.sheet.cssRules].flatMap((rule) => {
      if (rule instanceof CSSFontFaceRule)
        return used.has(firstFamily(rule.style.getPropertyValue("font-family"))) ? [`@font-face { ${declared(rule.style)} }`] : [];
      const matching = rule instanceof CSSStyleRule ? selectorsOf(rule.selectorText).filter(matchesOne) : [];
      const inside = matching.length ? declared(rule.style) : "";
      if (!inside) return [];
      const selector = matching.join(", ").replace(/([.#])((?:\\[0-9a-f]{1,6}\s?|\\[^]|[\w\u0080-\uffff-])+)/gi, (whole, sign, name) => {
        const plain = plainCss(name);
        if (sign === ".") classes.add(plain);
        else ids.add(plain);
        return sign + (sign === "." ? to.className(plain) : to.id(plain));
      });
      return [`${selector} { ${inside} }`];
    });
    el.kept = kept.join("\n");
  }
  for (const el of all) {
    if (!el.isConnected || el.localName === "style") continue;
    for (const attribute of [...el.attributes]) {
      if (attribute.namespaceURI === "http://www.w3.org/2000/xmlns/") continue;
      const now = renamed(el, attribute, { to, ids, classes, declared, words, faces });
      if (now) el.setAttributeNS(attribute.namespaceURI, attribute.name, now);
      else el.removeAttributeNS(attribute.namespaceURI, attribute.localName);
    }
    if (el.closest("text")) continue;
    for (const node of [...el.childNodes]) if (node.nodeType !== 1) node.remove();
  }
  for (const el of root.querySelectorAll("style")) {
    if (el.kept) el.textContent = el.kept;
    else el.remove();
  }
}
// Whether a value of the drawing's own is one something can be drawn with, and no word.
function isDrawn(value) {
  return ["fill", "stroke-width", "stroke-dasharray", "transform", "filter", "font-weight"].some((name) => CSS.supports(name, value));
}
// The selectors of a list, by the commas that stand in no brackets.
function selectorsOf(list) {
  const found = [""];
  let deep = 0;
  for (const sign of list) {
    if (sign === "(") deep++;
    if (sign === ")") deep--;
    if (sign === "," && !deep) found.push("");
    else found[found.length - 1] += sign;
  }
  return found.map((one) => one.trim());
}
// Whether a selector finds something, and names nothing that is no part of a drawing:
// "rect:not(ada)" says a word and finds all of them.
function matchesOne(selector) {
  if (/:lang\(/i.test(selector)) return false;
  const names = selector.replace(/[.#:]+(?:\\[^]|[\w\u0080-\uffff-])+/g, " ").match(/[a-z\u0080-\uffff_][\w\u0080-\uffff-]*/gi) || [];
  const isPart = (name) => /^(?:n|of|odd|even)$/.test(name) || document.createElementNS(SVG, name).constructor !== SVGElement;
  try {
    return names.every(isPart) && document.querySelector(selector) !== null;
  } catch {
    return false;
  }
}
// The files of a font face without the names beside them.
function fontFile(source) {
  const bare = source.replace(/\b(?:local|format|tech)\((?:"[^"]*"|'[^']*'|[^)"']*)\)/g, "");
  return [...bare.matchAll(/url\("[^"]*"\)/g)].map(([file]) => file).join(", ");
}

// What an attribute says with the new names, "" for one that goes.
function renamed(el, { name, localName, value }, { to, ids, classes, declared, words, faces }) {
  if (name === "id") return ids.has(value) ? to.id(value) : "";
  if (name === "class") return value.split(/\s+/).filter((one) => classes.has(one)).map(to.className).join(" ");
  if (name === "style") return declared(el.style);
  if (localName === "href") {
    if (!value.startsWith("#")) return value;
    return ids.has(value.slice(1)) ? `#${to.id(value.slice(1))}` : "";
  }
  if (name === "xml:space" && words) return value === "preserve" ? value : "";
  if (NO_USE.test(name) || (!words && OF_WORDS.test(name))) return "";
  if (name === "font-family") return faces.has(firstFamily(value)) ? to.family(value) : "";
  if (name === "result") return to.result(value);
  if (name === "in" || name === "in2") return SOURCES.includes(value) ? value : to.result(value);
  if (name === "d" || name === "path") return pathOf(value);
  if (name === "points") return pointsOf(value, el.points ? 2 * el.points.numberOfItems : 0);
  const now = value
    .replace(/url\(\s*["']?#([^"')]+)["']?\s*\)/g, (whole, id) => `url(#${to.id(id)})`)
    .replace(/--[\w\u0080-\uffff-]+/g, to.property);
  return isValue(name, now) ? now : "";
}

// Whether an attribute's text is a value of a drawing: one the browser takes for that
// name, or numbers and the words of VALUES.
function isValue(name, value) {
  if (/^[\w-]+$/.test(name) && CSS.supports(name, value)) return !/["']/.test(value);
  const rest = value.replace(/url\(#p\d+\)/g, " ").replace(/[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?/gi, " ");
  return /^[\s,;()%\w-]*$/.test(rest) && (rest.match(/[\w-]+/g) || []).every((word) => VALUES.includes(word));
}

// The part of a path a browser draws: up to the first sign that is none of a path.
function pathOf(text) {
  const COUNT = { m: 2, l: 2, h: 1, v: 1, c: 6, s: 4, q: 4, t: 2, a: 7, z: 0 };
  const SPACE = /[\s,]*/y;
  const NUMBER = /[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/y;
  const FLAG = /[01]/y;
  let at = 0;
  const take = (pattern) => {
    pattern.lastIndex = at;
    const found = pattern.exec(text);
    if (found) at = pattern.lastIndex;
    return found;
  };
  // How much of the text was read as a whole step, and whether the last one was.
  let good = 0;
  let whole = true;
  while (whole) {
    take(SPACE);
    const letter = (text[at] || "").toLowerCase();
    const count = COUNT[letter];
    if (count === undefined || (good === 0 && letter !== "m")) break;
    at++;
    if (!count) good = at;
    // The numbers of one letter can come again and again.
    for (let more = count > 0; more; ) {
      const began = at;
      let n = 0;
      while (n < count && take(SPACE) && take(count === 7 && (n === 3 || n === 4) ? FLAG : NUMBER)) n++;
      more = n === count;
      if (more) good = at;
      else whole = n === 0 && good === began;
    }
    at = good;
  }
  return text.slice(0, good).trim();
}
// The first `count` numbers of a list of points, as many as the browser says it took: of
// a list with a word behind it some take all before the word, and some take none.
function pointsOf(text, count) {
  const NUMBER = /[\s,]*[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?/iy;
  let end = 0;
  for (let n = 0; n < count && NUMBER.exec(text); n++) end = NUMBER.lastIndex;
  return text.slice(0, end).trim();
}

// ─── drawn beside each other ──────────────────────────────────────────────

// A drawing's points, its longer side `size` of them, or null where it cannot be drawn.
// Whether a browser draws letters with a font, given in base64.
async function opens(font) {
  const bytes = Uint8Array.from(atob(font), (sign) => sign.charCodeAt(0));
  return new FontFace("asked", bytes).load().then(() => true, () => false);
}

async function inked(text, size) {
  const image = new Image();
  image.src = `data:image/svg+xml,${encodeURIComponent(text)}`;
  try {
    await image.decode();
  } catch {
    return null;
  }
  const [w, h] = [image.naturalWidth || size, image.naturalHeight || size];
  const [wide, high] = [w, h].map((side) => Math.max(1, Math.round((side * size) / Math.max(w, h))));
  const pen = new OffscreenCanvas(wide, high).getContext("2d", { willReadFrequently: true });
  pen.drawImage(image, 0, 0, wide, high);
  return pen.getImageData(0, 0, wide, high);
}

// Two drawings on `size` points: the share of the inked points of the first that differ
// by more than three steps of 255, or a word: "none" where the first cannot be drawn,
// "gone" the second, "size" for two shapes, "empty" for one that shows nothing.
async function compare(one, other, size) {
  const [first, second] = [await inked(one, size), await inked(other, size)];
  if (!first) return "none";
  if (!second) return "gone";
  if (first.width !== second.width || first.height !== second.height) return "size";
  let [off, ink] = [0, 0];
  for (let at = 0; at < first.data.length; at += 4) {
    if (first.data[at + 3] > 8) ink++;
    if ([0, 1, 2, 3].some((k) => Math.abs(first.data[at + k] - second.data[at + k]) > 3)) off++;
  }
  return ink ? off / ink : "empty";
}

// How many of a drawing's shapes make no difference to it: under another one, in the
// color of what is below, or too thin. The drawing is drawn without each of the first
// `most` of them, for `ms` at most. { unseen, looked, all }
async function countUnseen(text, { most, ms, size }) {
  const until = Date.now() + ms;
  const doc = new DOMParser().parseFromString(text, "image/svg+xml");
  const file = () => new XMLSerializer().serializeToString(doc);
  const shapes = [...doc.documentElement.querySelectorAll(SHAPES)].filter((el) => !el.closest(HOLDERS));
  const { data } = await inked(text, size);
  const whole = new Uint32Array(data.buffer);
  let [unseen, looked] = [0, 0];
  for (const el of shapes.slice(0, most)) {
    if (Date.now() > until) break;
    const [parent, next] = [el.parentNode, el.nextSibling];
    el.remove();
    const less = await inked(file(), size);
    parent.insertBefore(el, next);
    if (less && new Uint32Array(less.data.buffer).every((point, at) => point === whole[at])) unseen++;
    looked++;
  }
  return { unseen, looked, all: shapes.length };
}

// ─── as texts ─────────────────────────────────────────────────────────────

const judge = asText("judged", {}, [judged, plainCss, addresses, addressesOf, drawnElements]);
const tidy = asText("tidied", { SVG, HOLDERS, SHAPES, VALUES, SOURCES, OF_WORDS, NO_USE, SETTING }, [
  tidied, sidesOf, pixels, lightAlone, namedIds, withoutHidden, speaksHere, withoutUnused, isUnseen, wordsIn, firstFamily, familyOf,
  facesIn, withoutNames, isDrawn, selectorsOf, matchesOne, fontFile, renamed, isValue, pathOf, pointsOf, plainCss,
]);
const fontOpens = asText("opens", {}, [opens]);
const sameDrawing = asText("compare", {}, [compare, inked]);
const unseenShapes = asText("countUnseen", { HOLDERS, SHAPES }, [countUnseen, inked]);

module.exports = { asText, judge, tidy, fontOpens, sameDrawing, unseenShapes, pathOf, pointsOf };
