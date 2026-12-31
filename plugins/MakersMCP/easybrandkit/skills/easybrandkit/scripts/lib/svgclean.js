"use strict";

// A drawing somebody else made, turned into one that holds a drawing and nothing else:
// no script, no address, no word that is not drawn, no trace of the program or the
// person that made it. Two kits have this file, and it names neither (see cleanDrawing
// for what a kit gives it).
//
// Three looks, one behind the other. The browser reads the file and makes a new tree of
// what KEEPS lists (SVG_FILE); svgtidy.js takes out what is not drawn and the names that
// are left; and holdsCode() reads the text that came of it here, where nothing of the
// drawing's can change the answer. Then the browser draws both beside each other.

const { judge, tidy, fontOpens, sameDrawing, unseenShapes, asText } = require("./svgtidy");

// What a vector may hold, and nothing else: the elements a drawing is made of,
// the attributes they have, the names a style may set and the functions its
// values may call, those that name an address by themselves, as image-set(),
// left out. A name that ends in * stands for every name that starts so. Both
// looks at a drawing go by this one list, the browser's own cleaning (see
// SVG_FILE) and the last look at the text that is written (see holdsCode).
const list = (names) => names.trim().split(/\s+/);
const KEEPS = {
  elements: list(`
    svg g defs symbol use switch path rect circle ellipse line polyline polygon text tspan textPath title desc style image
    linearGradient radialGradient stop clipPath mask pattern marker filter feBlend feColorMatrix feComponentTransfer
    feComposite feConvolveMatrix feDiffuseLighting feDisplacementMap feDistantLight feDropShadow feFlood feFuncA feFuncB
    feFuncG feFuncR feGaussianBlur feImage feMerge feMergeNode feMorphology feOffset fePointLight feSpecularLighting
    feSpotLight feTile feTurbulence animateTransform animateMotion mpath
  `),
  attributes: list(`
    id class lang role aria-* xml:space xml:lang version baseProfile viewBox preserveAspectRatio systemLanguage type media x
    y width height d points cx cy r rx ry x1 y1 x2 y2 fx fy fr pathLength transform gradientTransform gradientUnits
    spreadMethod offset patternUnits patternContentUnits patternTransform clipPathUnits maskUnits maskContentUnits
    markerUnits markerWidth markerHeight refX refY orient dx dy rotate textLength lengthAdjust startOffset method spacing
    side path filterUnits primitiveUnits in in2 result mode operator values k1 k2 k3 k4 stdDeviation edgeMode order
    kernelMatrix divisor bias targetX targetY kernelUnitLength preserveAlpha surfaceScale diffuseConstant specularConstant
    specularExponent azimuth elevation z pointsAtX pointsAtY pointsAtZ limitingConeAngle tableValues slope intercept
    amplitude exponent baseFrequency numOctaves seed stitchTiles scale xChannelSelector yChannelSelector radius
    attributeType begin dur end min max restart repeatCount repeatDur calcMode keyTimes keySplines keyPoints from to by
    additive accumulate origin
  `),
  styles: list(`
    alignment-baseline animation* background* baseline-shift block-size border* box-shadow box-sizing clip clip-path
    clip-rule color color-interpolation color-interpolation-filters color-profile color-rendering color-scheme contain
    content-visibility cx cy d direction display dominant-baseline enable-background fill fill-opacity fill-rule filter
    flood-color flood-opacity font* glyph-orientation-* height image-rendering inline-size isolation kerning letter-spacing
    lighting-color line-height margin* marker marker-start marker-mid marker-end mask* max-height max-width min-height
    min-width mix-blend-mode offset* opacity outline* overflow* padding* paint-order perspective* pointer-events r rotate rx
    ry scale shape-inside shape-padding shape-rendering size-adjust solid-color solid-opacity src stop-color stop-opacity
    stroke stroke-* tab-size text-* transform transform-box transform-origin transform-style transition* translate
    unicode-bidi unicode-range user-select vector-effect visibility white-space* width will-change word-break word-spacing
    word-wrap writing-mode x y position top right bottom left ascent-override descent-override line-gap-override
  `),
  functions: list(`
    rgb rgba hsl hsla hwb lab lch oklab oklch color color-mix light-dark icc-color var calc min max clamp round mod rem abs
    sign sin cos tan asin acos atan atan2 pow sqrt hypot log exp matrix matrix3d translate translate3d translatex translatey
    translatez scale scale3d scalex scaley scalez rotate rotate3d rotatex rotatey rotatez skew skewx skewy perspective blur
    brightness contrast drop-shadow grayscale hue-rotate invert opacity saturate sepia linear-gradient radial-gradient
    conic-gradient repeating-linear-gradient repeating-radial-gradient repeating-conic-gradient polygon circle ellipse inset
    rect xywh path ray shape cubic-bezier steps linear format local tech selector not is where has lang dir nth-child
    nth-last-child nth-of-type nth-last-of-type
  `),
  // The kinds of file a data: address may hold: the pictures that are only
  // pixels, and fonts.
  pictures: list(`
    image/png image/jpeg image/jpg image/gif image/webp image/avif img/png img/jpeg img/jpg
  `),
  fonts: list(`
    font/* application/font-* application/x-font-* application/octet-stream application/vnd.ms-fontobject
    application/vnd.ms-opentype
  `),
};
const SVG_NS = "http://www.w3.org/2000/svg";
const XLINK_NS = "http://www.w3.org/1999/xlink";

function listed(list, name) {
  return KEEPS[list].some((one) => (one.endsWith("*") ? name.startsWith(one.slice(0, -1)) : name === one));
}

// Whether the address is a data: address in base64 of a kind the list has.
function dataIn(list, address) {
  const data = /^data:([\w.+-]+\/[\w.+-]+)(?:;[\w-]+=[\w-]+)*;base64,[\w+/=%\s-]*$/i.exec(address);
  return Boolean(data) && listed(list, data[1].toLowerCase());
}

// CSS read as a browser reads it, in tokens with their escapes decoded, and
// what of it a vector keeps, as text: kind is "sheet" for a style element's
// text, "style" for a style attribute's, or the name of the one property an
// attribute sets. Comments go, an empty one left where two words would run
// together, and so do @import, @namespace and @charset, a property the list
// does not have and one that is not written as a property. An address goes
// too, address says so, and what stands in its place draws what a browser
// draws where nothing comes from it. An id of the drawing itself stays only
// where a browser takes it for that: in any other place, as a background's
// url(#a), it asks for the file or the page itself. unknown: there is
// something this does not know, so nothing can be said of the rest: a rule or
// a function not on the list, a data: address that is no plain picture or
// font, a bracket or a quote never closed. links and beside: a rule here goes
// by the links around a shape or by what stands beside it, which another tree
// can have otherwise.
function cssKept(css, kind) {
  const found = { text: css, address: false, unknown: false, links: false, beside: false };
  if (kind !== "sheet" && kind !== "style" && /^[\w .,#%+-]*$/.test(css)) return found;
  const SPACE = "[ \\t\\r\\n\\f]";
  // One way alone to read a run of hex digits, and the end of the text ends a
  // comment too, as in a browser: a pattern that fails on a long text does not
  // go over it again and again.
  const ESCAPE = `\\\\(?:(?:[0-9a-f]{6}|[0-9a-f]{1,5}(?![0-9a-f]))(?:\\r\\n|${SPACE})?|[^\\r\\n\\f0-9a-f])`;
  const WORD = `(?:--|-?(?:[a-z_\\u0080-\\uffff]|${ESCAPE}))(?:[-\\w\\u0080-\\uffff]|${ESCAPE})*`;
  const quoted = (q) => `${q}[^${q}\\\\\\r\\n\\f]*(?:\\\\(?:\\r\\n|[^])[^${q}\\\\\\r\\n\\f]*)*${q}`;
  const STRING = `${quoted('"')}|${quoted("'")}`;
  const BARE = "[^\"'()\\\\\\u0000-\\u0020\\u007f]*";
  // What each group of TOKEN is. It is made once, as a file can have a
  // hundred thousand of these texts.
  const KINDS = ["", "space", "comment", "string", "call", "at", "word", "hash", "number", "mark"];
  const GROUPS = [
    `${SPACE}+`, "/\\*[^]*?(?:\\*/|$)", STRING, `${WORD}\\(`, `@${WORD}`, WORD, `#(?:[-\\w\\u0080-\\uffff]|${ESCAPE})+`,
    `[-+]?(?:\\d*\\.\\d+|\\d+)(?:e[-+]?\\d+)?(?:%|${WORD})?`, "[-{}()[\\]:;,>+~*.|=!/&%^$?]",
  ];
  const TOKEN = (cssKept.token = cssKept.token || new RegExp(GROUPS.map((group) => `(${group})`).join("|"), "iy"));
  const INNER = `${SPACE}*(?:(${STRING})|(${BARE}(?:${ESCAPE}${BARE})*))${SPACE}*\\)`;
  const ADDRESS = (cssKept.address = cssKept.address || new RegExp(INNER, "iy"));
  // The properties a browser takes an id of the drawing in.
  const REFERS = /^(?:fill|stroke|clip-path|mask|mask-image|filter|marker|marker-start|marker-mid|marker-end|offset-path)$/;
  const plain = (raw) =>
    raw.replace(/\\(?:([0-9a-f]{1,6})(?:\r\n|[ \t\r\n\f])?|(\r\n|[^]))/gi, (all, code, own) => {
      if (!code) return /[\r\n\f]/.test(own) ? "" : own;
      const at = parseInt(code, 16);
      return at === 0 || at > 0x10ffff || (at >= 0xd800 && at <= 0xdfff) ? "\ufffd" : String.fromCodePoint(at);
    });
  const unread = () => new Error("not known");
  const tokens = [];
  let i = 0;
  const is = (token, value) => Boolean(token) && token.kind === "mark" && token.value === value;
  const next = (value) => is(tokens[i], value);
  const blank = (token) => token.kind === "space" || token.kind === "comment";
  const textOf = (list) => list.map((token) => token.text).join("");
  // The tokens up to one of the marks of ends that stands in no bracket.
  const upTo = (ends) => {
    const from = i;
    const open = [];
    for (; i < tokens.length; i++) {
      const { kind: what, value } = tokens[i];
      if (what === "call") open.push(")");
      if (what !== "mark") continue;
      if (!open.length && ends.includes(value)) break;
      if (value === "{" || value === "}") throw unread();
      if (value === "(" || value === "[") open.push(value === "(" ? ")" : "]");
      if ((value === ")" || value === "]") && open.pop() !== value) throw unread();
    }
    if (open.length) throw unread();
    return tokens.slice(from, i);
  };
  // The tokens of a value, or of what stands before a block (name ""), with
  // its addresses judged.
  const judged = (list, name) =>
    list.map((token) => {
      if (token.kind === "at" || (token.kind === "call" && !listed("functions", token.value))) throw unread();
      if (token.kind !== "url") return token;
      if (!name) throw unread();
      if (dataIn("pictures", token.value)) return token;
      const here = token.value.startsWith("#");
      if (here && REFERS.test(name)) return token;
      if ((here && name.startsWith("--")) || /^\s*data:/i.test(token.value)) throw unread();
      found.address = true;
      return { kind: "word", value: "none", text: REFERS.test(name) ? "url(#left-out)" : "none" };
    });
  const declaration = (list) => {
    const solid = list.filter((token) => !blank(token));
    if (!solid.length || solid[0].kind !== "word" || !is(solid[1], ":")) return "";
    const own = solid[0].value.startsWith("--");
    const name = own ? solid[0].value : solid[0].value.toLowerCase();
    const bare = name.replace(/^-(?:webkit|moz|ms|o|epub)-/, "");
    // It sets every property there is, those of no list too.
    if (bare === "all") throw unread();
    // An escape can put any character into a name.
    if (!/^[-\w]+$/.test(name) || (!own && !listed("styles", bare))) return "";
    // Over the page it is pasted into, a drawing would hide it.
    if (bare === "position" && !/^(?:static|relative)$/i.test(solid.slice(2).map((token) => token.value).join(" "))) return "";
    let value = list.slice(list.indexOf(solid[1]) + 1);
    if (bare === "src") {
      // Of the files a font names, those within the text.
      const files = [[]];
      let deep = 0;
      for (const token of value) {
        if (token.kind === "call" || is(token, "(")) deep++;
        if (is(token, ")")) deep--;
        if (is(token, ",") && !deep) files.push([]);
        else files[files.length - 1].push(token);
      }
      const kept = files.filter((file) =>
        file.every((token) => {
          if (token.kind !== "url" || dataIn("fonts", token.value)) return true;
          found.address = true;
          return false;
        }),
      );
      if (!kept.length) return "";
      const asString = (token) => (token.kind === "url" ? { ...token, kind: "string" } : token);
      return `src:${kept.map((file) => textOf(judged(file.map(asString), "src"))).join(",")}`;
    }
    value = judged(value, bare);
    return `${name}:${textOf(value)}`;
  };
  const declarations = (block) => {
    let out = "";
    for (;;) {
      while (i < tokens.length && (blank(tokens[i]) || next(";"))) out += tokens[i++].text;
      if (i === tokens.length && !block) return out;
      if (i === tokens.length) throw unread();
      if (block && next("}")) {
        i++;
        return `${out}}`;
      }
      const kept = declaration(upTo(block ? ";}" : ";"));
      out += kept;
      if (!kept && next(";")) i++;
    }
  };
  const isKept = (name) => listed("attributes", name) || listed("styles", name);
  const selector = (list) => {
    let within = 0;
    let before = null;
    for (const token of list) {
      if (is(token, "[")) within++;
      else if (is(token, "]")) within--;
      else if (within && is(before, "[") && !blank(token) && !(token.kind === "word" && isKept(token.value))) throw unread();
      else if (!within && is(token, "|")) throw unread();
      else if (!within && (is(token, "+") || is(token, "~"))) found.beside = true;
      else if (token.kind === "call") found.beside = found.beside || /^(?:nth-|has$)/.test(token.value);
      else if (!within && token.kind === "word" && !is(before, ".")) {
        if (is(before, ":")) found.beside = found.beside || /^(?:first|last|only|empty)/i.test(token.value);
        found.links = found.links || (is(before, ":") ? /^(?:any-)?link$|^visited$/i : /^(?:a|g|tspan)$/i).test(token.value);
      }
      if (!within || !blank(token)) before = token;
    }
    return textOf(judged(list, ""));
  };
  const sheet = (deep) => {
    let out = "";
    for (;;) {
      while (i < tokens.length && blank(tokens[i])) out += tokens[i++].text;
      if (i === tokens.length && !deep) return out;
      if (i === tokens.length || deep > 5) throw unread();
      if (next("}")) {
        if (!deep) throw unread();
        i++;
        return `${out}}`;
      }
      if (tokens[i].kind === "at") {
        const name = tokens[i++].value.toLowerCase();
        const prelude = upTo("{;");
        const ends = !next("{");
        i++;
        if (/^(?:import|namespace|charset)$/.test(name) && ends) {
          if (name === "import") found.address = true;
          continue;
        }
        if (ends || !/^(?:media|supports|font-face|(?:-webkit-)?keyframes)$/.test(name)) throw unread();
        out += `@${name}${textOf(judged(prelude, ""))}{${name === "font-face" ? declarations(true) : sheet(deep + 1)}`;
        continue;
      }
      const prelude = upTo("{");
      if (!next("{")) throw unread();
      i++;
      out += `${selector(prelude)}{${declarations(true)}`;
    }
  };
  try {
    for (let at = 0; at < css.length; at = TOKEN.lastIndex) {
      TOKEN.lastIndex = at;
      const match = TOKEN.exec(css);
      if (!match) throw unread();
      let group = 1;
      while (match[group] === undefined) group++;
      const what = KINDS[group];
      const raw = match[0];
      const token = { kind: what, value: what === "string" ? plain(raw.slice(1, -1)) : plain(raw), text: raw };
      if (what === "at") Object.assign(token, { value: token.value.slice(1) });
      if (what === "call") Object.assign(token, { value: token.value.slice(0, -1).toLowerCase(), text: token.value });
      if (token.value === "url" && what === "call") {
        ADDRESS.lastIndex = TOKEN.lastIndex;
        const address = ADDRESS.exec(css);
        if (!address) throw unread();
        TOKEN.lastIndex = ADDRESS.lastIndex;
        token.kind = "url";
        token.value = address[1] ? plain(address[1].slice(1, -1)) : plain(address[2]);
        token.text = `url(${address[0]}`;
        // Written as it reads, so that no reader takes it for another.
        if (address[0].includes("\\")) {
          if (/["'()\\\u0000-\u0020\u007f]/.test(token.value)) throw unread();
          token.text = `url(${token.value})`;
        }
      }
      tokens.push(token);
    }
    // A comment between a space or a mark that ends a word and anything else
    // parts nothing.
    const parts = (token) => Boolean(token) && token.kind !== "space" && !(token.kind === "mark" && "{};,:".includes(token.value));
    tokens.forEach((token, at) => {
      if (token.kind === "comment") token.text = parts(tokens[at - 1]) && parts(tokens[at + 1]) ? "/**/" : "";
    });
    if (kind === "sheet") found.text = sheet(0);
    else if (kind === "style") found.text = declarations(false);
    else found.text = textOf(judged(upTo(""), kind));
  } catch {
    found.unknown = true;
  }
  return found;
}

// What a vector keeps of an element's attribute, by the name it is written
// with: its text, or null where it goes, with address and unknown as cssKept
// gives them. A link leads to an id of the drawing itself or, for a
// picture, is a data: picture of the plain kinds: an SVG in one could hold
// anything again.
function attributeKept(element, name, value) {
  if (name === "href" || name === "xlink:href") {
    let from = 0;
    let end = value.length;
    while (from < end && value.charCodeAt(from) <= 32) from++;
    while (end > from && value.charCodeAt(end - 1) <= 32) end--;
    const to = value.slice(from, end);
    if (to.startsWith("#")) return { text: to };
    if (/^(?:image|feImage)$/.test(element) && dataIn("pictures", to)) return { text: to };
    const data = /^data:/i.test(to);
    return { text: null, address: Boolean(to) && !data, unknown: data };
  }
  if (name === "attributeName") return { text: /^(?:transform|gradientTransform|patternTransform)$/.test(value) ? value : null };
  if (name === "style") {
    const kept = cssKept(value, "style");
    return kept.text.trim() ? kept : { ...kept, text: null };
  }
  // HTML's reader takes nearly any character into a name. And src and
  // background are styles, but no attributes of a drawing.
  if (!/^[\w:-]+$/.test(name) || /^(?:src$|background)/.test(name)) return { text: null };
  const LEADS = /\/\/|@import|\burl\s*\(|\b(?:javascript|vbscript|data|file|blob|https?):/i;
  if (listed("attributes", name)) return { text: LEADS.test(value) ? null : value };
  return listed("styles", name) ? cssKept(value, name) : { text: null };
}

// ─── in the browser ───────────────────────────────────────────────────────

const NOT_DRAWN = /^(defs|symbol|clippath|mask|pattern|marker|lineargradient|radialgradient|filter)$/;
const INHERITED = [
  "fill", "fill-opacity", "fill-rule", "stroke", "stroke-width", "stroke-opacity", "stroke-linecap", "stroke-linejoin",
  "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "visibility", "clip-rule", "color", "font-family", "font-size",
  "font-weight", "font-style", "letter-spacing", "text-anchor", "dominant-baseline", "writing-mode", "paint-order",
];
const OWN = {
  opacity: "1", "clip-path": "none", mask: "none", filter: "none", "stop-color": "rgb(0, 0, 0)", "stop-opacity": "1",
  "mix-blend-mode": "normal", contain: "none",
};

function partsOf(el) {
  return [el].concat([].slice.call(el.getElementsByTagName("*")));
}

// A copy of an inline <svg> of the page with the page's styles written onto
// every part as plain attributes (a class in the site's stylesheet,
// currentColor and CSS variables resolved to the colors they came to), without
// the parts the page hides, and with the symbols and gradients it uses from
// elsewhere in the page.
function inlineCopy(source) {
  const NS = SVG_NS;
  const parts = partsOf;
  // An address of the page itself with an id names a part of the drawing.
  const here = document.URL.split("#")[0];
  const local = function (v) {
    return String(v).replace(/url\((["']?)([^"')]*)#([^"')]+)\1\)/g, function (all, quote, address, id) {
      return !address || address === here ? "url(#" + id + ")" : all;
    });
  };
  const root = source.cloneNode(true);
  const from = parts(source);
  const to = parts(root);
  // Asked of the browser's own interface: a drawing can hold a form in a
  // foreignObject, which gives its field named parentNode for it, and the
  // walk up from that field went on without end.
  const parentOf = Object.getOwnPropertyDescriptor(Node.prototype, "parentNode").get;
  const unused = function (el) {
    for (let p = parentOf.call(el); p && p !== source; p = parentOf.call(p)) {
      if (NOT_DRAWN.test(String(p.localName).toLowerCase())) return true;
    }
    return false;
  };
  // Each part's look goes on as plain attributes (fill="#f7f8f8"), which
  // tools reading SVG outside a browser understand. A style attribute over
  // fill="currentColor" left one importer guessing, and a white logo came
  // out black. The root says where it differs from the SVG defaults,
  // a group where it differs from its parent, and every shape carries its
  // own fill and stroke, for readers that skip what the root passes down.
  const DRAWN = /^(path|rect|circle|ellipse|line|polyline|polygon|text|tspan|textpath|use)$/;
  const PAINT = /^(fill|stroke)/;
  const INITIAL = {
    fill: "rgb(0, 0, 0)", "fill-opacity": "1", "fill-rule": "nonzero", stroke: "none", "stroke-width": "1px",
    "stroke-opacity": "1", "stroke-linecap": "butt", "stroke-linejoin": "miter", "stroke-miterlimit": "4",
    "stroke-dasharray": "none", "stroke-dashoffset": "0px", visibility: "visible", "clip-rule": "nonzero", "font-style": "normal",
    "font-weight": "400", "font-size": "16px", "letter-spacing": "normal", "text-anchor": "start", "dominant-baseline": "auto",
    "writing-mode": "horizontal-tb", "paint-order": "normal",
  };
  const TYPE = /^(font-|letter-spacing|text-anchor|dominant-baseline|writing-mode)/;
  const hex = function (v) {
    const m = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(v);
    return m ? "#" + [m[1], m[2], m[3]].map(function (n) { return ("0" + Number(n).toString(16)).slice(-2); }).join("") : v;
  };
  const hasText = source.getElementsByTagName("text").length > 0;
  // content-visibility hides all that is in a group, a text, a <use> and
  // their like in Chrome 155, and nothing of a shape or a picture. In Chrome
  // 159 it hides nothing in a group either. So the browser is asked, by parts
  // made for it, one in the other. What a <use> shows cannot be asked for: it
  // goes as a group does.
  const HOLDS = /^(g|a|switch|svg|use|text|tspan|textPath)$/;
  const answers = {};
  const hides = function (kind) {
    if (kind in answers) return answers[kind];
    const names = /^t/.test(kind) ? ["svg", "text", kind, "tspan"] : ["svg", kind === "use" ? "g" : kind, "g"];
    if (kind === "text") names.splice(1, 1);
    const made = names.map(function (name) { return document.createElementNS(NS, name); });
    made.reduce(function (within, el) {
      el.style.setProperty("all", "initial", "important");
      return within.appendChild(el);
    }, document.documentElement);
    made[made.length - 2].style.setProperty("content-visibility", "hidden", "important");
    const inner = made[made.length - 1];
    answers[kind] = !(inner.checkVisibility && inner.checkVisibility());
    made[0].remove();
    return answers[kind];
  };
  const gone = [];
  for (let i = 0; i < from.length; i++) {
    // An animation has no look, and its fill says how it ends.
    if (/^(animate|animateTransform|animateMotion|set)$/.test(from[i].localName)) continue;
    const cs = getComputedStyle(from[i]);
    const kind = from[i].localName;
    const within = HOLDS.test(kind) && cs.getPropertyValue("content-visibility") === "hidden" && hides(kind);
    const hidden = cs.display === "none" || within;
    if (i > 0 && hidden && !unused(from[i])) { gone.push(to[i]); continue; }
    const up = i > 0 ? getComputedStyle(parentOf.call(from[i])) : null;
    const look = {};
    const drawn = i > 0 && DRAWN.test(String(from[i].localName).toLowerCase());
    INHERITED.forEach(function (prop) {
      const v = cs.getPropertyValue(prop);
      if (!v || (TYPE.test(prop) && !hasText)) return;
      const own = INITIAL[prop] !== v;
      const differs = drawn && PAINT.test(prop) ? own : up ? up.getPropertyValue(prop) !== v : prop === "color" || own;
      if (differs) look[prop] = v;
    });
    Object.keys(OWN).forEach(function (prop) {
      const v = cs.getPropertyValue(prop);
      // Of a drawing's parts, only a text is clipped by it.
      if (prop === "contain" && from[i].localName !== "text") return;
      if (v && v !== OWN[prop]) look[prop] = v;
    });
    // What the page set (a class, fill="currentColor", fill="var(--text)")
    // is replaced by what it came to.
    INHERITED.concat(Object.keys(OWN)).forEach(function (prop) { to[i].removeAttribute(prop); });
    [].slice.call(to[i].attributes).forEach(function (at) {
      if (at.value.indexOf("var(") !== -1) to[i].removeAttribute(at.name);
    });
    to[i].removeAttribute("style");
    // Two of them are no attributes of a drawing.
    const styles = [];
    Object.keys(look).forEach(function (prop) {
      const v = hex(local(look[prop]));
      if (prop === "mix-blend-mode" || prop === "contain") styles.push(prop + ":" + v);
      else to[i].setAttribute(prop, v);
    });
    if (styles.length) to[i].setAttribute("style", styles.join(";"));
  }
  gone.forEach(function (el) { if (el.parentNode) el.parentNode.removeChild(el); });
  const box = source.getBoundingClientRect();
  if (!root.getAttribute("viewBox")) root.setAttribute("viewBox", "0 0 " + box.width + " " + box.height);
  root.setAttribute("width", String(Math.round(box.width * 100) / 100));
  root.setAttribute("height", String(Math.round(box.height * 100) / 100));
  let defs = null;
  for (let round = 0; round < 5; round++) {
    const wanted = [];
    parts(root).forEach(function (el) {
      [].slice.call(el.attributes).forEach(function (at) {
        if (/(^|:)href$/.test(at.name) && at.value.charAt(0) !== "#" && at.value.indexOf("#") !== -1) {
          try {
            if (new URL(at.value, document.baseURI).href.split("#")[0] === here) at.value = at.value.slice(at.value.indexOf("#"));
          } catch {
            // No address at all.
          }
        }
        if (/(^|:)href$/.test(at.name) && at.value.charAt(0) === "#") wanted.push(at.value.slice(1));
        at.value.replace(/url\(#([^)]+)\)/g, function (all, id) { wanted.push(id); return all; });
      });
    });
    let added = false;
    wanted.forEach(function (id) {
      if (parts(root).some(function (el) { return el.getAttribute("id") === id; })) return;
      const used = document.getElementById(id);
      if (!used || used.namespaceURI !== NS) return;
      if (!defs) { defs = document.createElementNS(NS, "defs"); root.insertBefore(defs, root.firstChild); }
      defs.appendChild(used.cloneNode(true));
      added = true;
    });
    if (!added) break;
  }
  return root;
}

// "motion" where a part of the drawing shows only while an <animate> or a <set> runs,
// which are not kept, or where that cannot be told, else "". `moved` are those
// animations, `copies` the clean part of each part, `out` the clean drawing.
async function lostMotion(root, out, moved, copies, file) {
  const XLINK = XLINK_NS;
  const parts = partsOf;
  // An animation that starts as one of them ends goes with them.
  const ids = moved.map(function (el) { return el.id; }).filter(Boolean);
  copies.forEach(function (made, el) {
    const timing = " " + el.getAttribute("begin") + ";" + el.getAttribute("end");
    if (/^animate/.test(el.localName) && ids.some(function (id) { return timing.indexOf(id + ".") !== -1; })) moved.push(el);
  });
  const ofId = function (id) { return parts(root).filter(function (el) { return el.id === id; })[0]; };
  const still = new Set();
  moved.forEach(function (el) {
    const to = el.getAttributeNS(null, "href") || el.getAttributeNS(XLINK, "href");
    const made = copies.get(to ? ofId(to.trim().slice(1)) : el.parentNode);
    if (made) still.add(made);
  });
  const seen = async function () {
    const img = new Image();
    img.src = "data:image/svg+xml," + encodeURIComponent(file());
    await img.decode();
    const scale = Math.min(1, 400 / Math.max(img.naturalWidth, img.naturalHeight, 1));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
    const pen = canvas.getContext("2d", { willReadFrequently: true });
    pen.drawImage(img, 0, 0, canvas.width, canvas.height);
    return pen.getImageData(0, 0, canvas.width, canvas.height).data;
  };
  // What an animation leaves behind once it has ended, or shows as it
  // begins where it never ends, is written onto its part for a look, all of
  // them together. One that waits for a click leaves nothing. False where
  // it cannot be told.
  const before = [];
  const rested = function () {
    return moved.every(function (el) {
      if (!/^(animate|set)$/.test(el.localName)) return true;
      const get = function (name) { return el.getAttribute(name) || ""; };
      const waits = function (one) { return /^\s*([^.\s]+\.)?(?!(begin|end)\b)[a-z]\w*(?![\w.])/i.test(one) || !/\S/.test(one); };
      if (get("begin") && get("begin").split(";").every(waits)) return true;
      const set = el.localName === "set";
      const round = get("repeatCount") === "indefinite" || get("repeatDur") === "indefinite";
      if (!round && get("fill") !== "freeze" && !(set && !/\d/.test(get("dur")))) return true;
      const values = get("values").split(";").map(function (one) { return one.trim(); }).filter(Boolean);
      // One that has only its end begins at what the part is written with.
      if (round && !set && !values.length && !get("from")) return true;
      const value = set ? get("to") : round ? values[0] || get("from") : values.pop() || get("to");
      let name = get("attributeName");
      const to = el.getAttributeNS(null, "href") || el.getAttributeNS(XLINK, "href");
      const made = copies.get(to ? ofId(to.trim().slice(1)) : el.parentNode);
      if (!made) return true;
      const plain = listed("attributes", name);
      if (!value || (!plain && !listed("styles", name))) return false;
      const into = plain ? name : "style";
      before.push([made, into, made.getAttribute(into)]);
      made.setAttribute(into, plain ? value : (made.getAttribute(into) || "") + ";" + name + ":" + value + "!important");
      return true;
    });
  };
  // A picture that cannot be drawn here, as where the page's own rules
  // for its pictures refuse it, is taken for one that shows nothing.
  try {
    const until = Date.now() + 5000;
    const whole = await seen();
    const known = rested();
    const rest = known && before.length ? await seen() : whole;
    before.reverse().forEach(function (was) {
      if (was[2] === null) was[0].removeAttribute(was[1]);
      else was[0].setAttribute(was[1], was[2]);
    });
    if (!known || whole.some(function (v, k) { return v !== rest[k]; })) return "motion";
    for (const made of still) {
      if (Date.now() > until) return "motion";
      const [spot, within] = [made.nextSibling, made.parentNode];
      let less = null;
      if (made !== out) {
        within.removeChild(made);
        less = await seen();
        within.insertBefore(made, spot);
      }
      if (whole.every(function (v, k) { return v === (less ? less[k] : 0); })) return "motion";
    }
  } catch (e) {
    return "motion";
  }
  return "";
}

// The drawing as a vector file. With no text, `this` is an inline <svg>. With
// text, the text is the SVG file an <img> showed.
//
// Either way a new tree is made of it with what KEEPS lists and nothing
// else, in a document that shows and loads nothing: elements of the SVG
// namespace alone, a link around a part of the drawing as a plain group,
// text only where a drawing has it. What it gives is the file's text, or the
// word of WHY_NONE that says why no vector stands for this drawing, or "".
// address: a part of it comes from an address. An <img> loads nothing from
// one, so what a file of its own names there was not in the picture and
// goes; a page does, so there it is no longer the same logo. motion: a part
// shows only while an <animate> or a <set> runs, which are not kept, as
// each can change a link: the drawing is the same picture without that part,
// or cannot be drawn here to be told.
async function vectorOf(source, text) {
  const NS = SVG_NS;
  const XLINK = XLINK_NS;
  let root;
  if (typeof text === "string") {
    const doc = new DOMParser().parseFromString(text, "image/svg+xml");
    root = doc.documentElement;
    if (!root || root.namespaceURI !== NS || doc.getElementsByTagName("parsererror").length) return "";
  } else {
    if (!source || source.namespaceURI !== NS) return "";
    root = inlineCopy(source);
  }
  const clean = new DOMParser().parseFromString('<svg xmlns="' + NS + '"/>', "image/svg+xml");
  const XHTML = "http://www.w3.org/1999/xhtml";
  const TEXT = /^(text|tspan|textPath|title|desc|style)$/;
  const inFile = typeof text === "string";
  const copies = new Map();
  const moved = [];
  let address = false, unknown = false, links = false, beside = false, relinked = false, dropped = false, xlinked = false;
  const judge = function (kept) {
    address = address || Boolean(kept.address);
    unknown = unknown || Boolean(kept.unknown);
    links = links || Boolean(kept.links);
    beside = beside || Boolean(kept.beside);
    return kept.text;
  };
  const copy = function (el, parent) {
    // A browser takes a style element of XHTML for one of the drawing's.
    const drawing = el.namespaceURI === NS || (el.localName === "style" && el.namespaceURI === XHTML);
    let name = drawing ? el.localName : "";
    const link = name === "a";
    if (link) name = /^(text|tspan|textPath)$/.test(parent) ? "tspan" : "g";
    // An animateTransform of anything but a transform is run by no browser.
    const moves = String(el.getAttribute("attributeName"));
    const turns = name !== "animateTransform" || attributeKept(name, "attributeName", moves).text !== null;
    // Nor is a part drawn that asks for an extension a browser does not have,
    // as Illustrator's own data does.
    const asks = el.getAttribute("requiredExtensions");
    const known = function (one) { return one === XHTML || one === "http://www.w3.org/1998/Math/MathML"; };
    const drawn = asks === null || (/\S/.test(asks) && asks.trim().split(/\s+/).every(known));
    if (link) relinked = true;
    if (name === "animate" || name === "set") moved.push(el);
    // HTML in the drawing goes. One that shows something was a part of it.
    const shows = function () { return /\S/.test(el.textContent) || el.querySelector("img, canvas, video, svg, [style*=background i]"); };
    if (name === "foreignObject" && drawn && shows()) unknown = true;
    // The styles of an inline <svg> are on its parts already.
    if (!turns || !drawn || !listed("elements", name) || (name === "style" && !inFile)) return null;
    const made = clean.createElementNS(NS, name);
    copies.set(el, made);
    const own = el.getAttributeNS(null, "href");
    [].slice.call(el.attributes).forEach(function (at) {
      const ns = at.namespaceURI;
      let called = ns ? "" : at.localName;
      if (ns === XLINK && at.localName === "href") called = "xlink:href";
      if (ns === "http://www.w3.org/XML/1998/namespace") called = "xml:" + at.localName;
      if (!called || (!ns && called.indexOf(":") !== -1)) return;
      // A browser that finds an href looks at no xlink:href.
      if (link && /href$/.test(called)) return;
      if (called === "xlink:href" && own !== null && attributeKept(name, "href", own).text === null) return;
      const value = judge(attributeKept(name, called, at.value));
      if (value === null) return;
      if (called === "xlink:href") xlinked = true;
      made.setAttributeNS(ns, called, value);
    });
    const bare = /^(title|desc|style)$/.test(name);
    [].slice.call(el.childNodes).forEach(function (node) {
      if (node.nodeType === 1) {
        const child = bare ? null : copy(node, name);
        if (child) made.appendChild(child);
        else dropped = true;
      } else if ((node.nodeType === 3 || node.nodeType === 4) && (TEXT.test(name) || !/\S/.test(node.nodeValue))) {
        made.appendChild(clean.createTextNode(node.nodeValue));
      }
    });
    if (name === "style") made.textContent = judge(cssKept(made.textContent, "sheet"));
    return made;
  };
  const out = copy(root, "");
  if (!out || out.localName !== "svg") return "";
  if (xlinked) out.setAttributeNS("http://www.w3.org/2000/xmlns/", "xmlns:xlink", XLINK);
  if (unknown || (links && relinked) || (beside && dropped)) return "unknown";
  if (address && !inFile) return "address";
  const file = function () { return new XMLSerializer().serializeToString(out); };
  // More of them than there is time to look at are not looked at.
  if (moved.length > 200) return "motion";
  if (moved.length && (await lostMotion(root, out, moved, copies, file))) return "motion";
  return file();
}

// The text of a function for a JavaScript world of the kit's own, since a page can
// change the builtins of its own world and so switch off what is dropped here.
const SVG_FILE = asText(
  "async function (text) { return vectorOf(this, text); }",
  { SVG_NS, XLINK_NS, KEEPS, NOT_DRAWN, INHERITED, OWN },
  [listed, dataIn, cssKept, attributeKept, partsOf, inlineCopy, lostMotion, vectorOf],
);

// ─── read once more ───────────────────────────────────────────────────────

// Whether the text of a vector holds anything but a drawing, by the same list
// (see KEEPS). What comes back from the page is still the page's, so the file
// is read here too, where nothing of the page's can change the answer, and
// strictly, as XMLSerializer writes one <svg>: a tag, its attributes in
// double quotes, text and character references, each element closed in turn.
// Anything else is taken for no drawing, a comment, a CDATA section, a
// processing instruction and a doctype among them, and so are an element, an
// attribute or a style the list does not have, and one it would change.
function holdsCode(svg) {
  const TAG = /<(\/?)([A-Za-z]+)/y;
  const ATTRIBUTE = / ([A-Za-z][\w:.-]*)="([^"<]*)"/y;
  const END = /(\/?)>/y;
  const from = (pattern, at) => {
    pattern.lastIndex = at;
    return pattern.exec(svg);
  };
  // The text a reader of XML takes, or null where a reference is none.
  const read = (text) => {
    let known = true;
    const plain = text.replace(/&(?:(amp|lt|gt|quot|apos)|#(\d{1,7})|#x([0-9a-fA-F]{1,6}));|&/g, (all, name, ten, sixteen) => {
      if (name) return { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" }[name];
      const code = ten ? Number(ten) : parseInt(sixteen, 16);
      const written = code === 9 || code === 10 || code === 13 || (code >= 32 && code <= 0x10ffff && !(code >= 0xd800 && code <= 0xdfff));
      if (all !== "&" && written) return String.fromCodePoint(code);
      known = false;
      return "";
    });
    return known ? plain : null;
  };
  const same = (kept, text) => !kept.address && !kept.unknown && kept.text === text;
  const open = [];
  let at = 0;
  do {
    const next = svg.indexOf("<", at);
    const top = open[open.length - 1];
    if (next === -1) return true;
    if (next > at) {
      const text = read(svg.slice(at, next));
      if (text === null || (/\S/.test(text) && !/^(?:text|tspan|textPath|title|desc|style)$/.test(top))) return true;
      if (top === "style" && !same(cssKept(text, "sheet"), text)) return true;
    }
    const tag = from(TAG, next);
    if (!tag) return true;
    const [, closing, name] = tag;
    at = TAG.lastIndex;
    if (closing) {
      if (open.pop() !== name) return true;
    } else {
      if (!listed("elements", name) || (!open.length && name !== "svg") || /^(?:title|desc|style)$/.test(top)) return true;
      for (let own = from(ATTRIBUTE, at); own; own = from(ATTRIBUTE, at)) {
        at = ATTRIBUTE.lastIndex;
        const value = read(own[2]);
        if (value === null) return true;
        if (own[1] === "xmlns" || own[1] === "xmlns:xlink") {
          if (value !== (own[1] === "xmlns" ? SVG_NS : XLINK_NS)) return true;
        } else if (!same(attributeKept(name, own[1], value), value)) return true;
      }
    }
    const end = from(END, at);
    if (!end || (closing && end[1])) return true;
    at = END.lastIndex;
    if (!closing && !end[1]) open.push(name);
  } while (open.length);
  return at !== svg.length;
}

// Why a drawing gives no vector, by the word SVG_FILE gives, for a kit's notes on a
// logo it found in a page.
const WHY_NONE = {
  address: "a part of its drawing comes from an address, as a picture or a sprite in a file of its own does, " +
    "and a vector holds nothing from an address",
  motion: "a part of its drawing is animated, and without the animation, which a vector leaves out, the logo may not be whole",
  unknown: "its drawing holds something this kit does not know, and a vector holds only what it knows for a drawing",
};
// ─── the whole way of a file ──────────────────────────────────────────────

const PARTS_MOST = 20000;
// How long one step in the browser may take: nested filters without an end hold it for
// good, and take memory all the while. A computer with much else to do is slow with any
// drawing, so what is said of one names both.
const STEP_MS = 20_000;
const SLOW = `took more than ${STEP_MS / 1000} seconds to draw here; run again once the computer is less busy, or export it simpler`;
const PROOF_SIZE = 800;
// The share of a drawing's inked points that may differ from the one that was given.
const PROOF_SHARE = 0.001;
const SHAPES_MOST = 200;
const SHAPES_MS = 20_000;

const WHY = {
  slow: SLOW,
  unread: "cannot be read as a drawing; export it again as plain SVG",
  address: "draws a part from an address outside the file; put that part into the file, or draw it as lines",
  motion: "moves; give a still drawing",
  unknown: "holds something that is no plain drawing; export it as plain SVG",
  size: "has neither a viewBox nor a width and a height, or one of 0, so nobody can tell its shape; export it again",
  words: "has words in it without their font, which would look different on every computer; " +
    "turn the words into outlines in the drawing program",
  font: "holds a font that no browser can open; turn the words into outlines in the drawing program",
  nothing: "shows nothing; look at the file",
  other: "looks different once everything that is no drawing is taken out; open it in the program that made it, " +
    "delete hidden layers, turn the words into outlines and export it as plain SVG",
};

// Every data: address of a drawing's text, with what `turned` makes of its bytes. A
// reference stands for no sign of base64 here, but for the few a program escapes.
async function withInside(text, turned) {
  const DATA = /data:([\w.+-]+\/[\w.+-]+)(?:;[\w-]+=[\w-]+)*;base64,([\w+/=%\s-]*)/gi;
  const pieces = [];
  let from = 0;
  for (const found of text.matchAll(DATA)) {
    const [whole, type, data] = found;
    const plain = data.replace(/%([0-9a-f]{2})/gi, (all, code) => String.fromCharCode(parseInt(code, 16)));
    const { mime, bytes } = await turned(type.toLowerCase(), Buffer.from(plain, "base64"));
    pieces.push(text.slice(from, found.index), `data:${mime};base64,${bytes.toString("base64")}`);
    from = found.index + whole.length;
  }
  return pieces.join("") + text.slice(from);
}

// An SVG's text made clean: { text, hidden, dark, w, h, unseen, looked, shapes }, or
// { why }, the end of the sentence "mark.svg ...".
//
//   desk.apart(text, ...given)   runs the text of a function in a world of its own of a
//                                blank page, and gives what it gives
//   desk.within(ms, work)        the work, or { late: true } once it took longer, from a
//                                browser that is free again
//   clean.picture(bytes)         a picture inside it made clean, { mime, bytes } or { why }
//   clean.font(bytes)            a font inside it without the names in it, or { why }
async function cleanDrawing(desk, text, clean) {
  class Why extends Error {}
  const refuse = (words) => {
    throw new Why(words);
  };
  const step = async (...asked) => {
    const work = () => desk.apart(...asked).catch((err) => (err.inPage ? refuse(WHY.unread) : Promise.reject(err)));
    const got = await desk.within(STEP_MS, work);
    return got && got.late ? refuse(WHY.slow) : got;
  };
  const inside = async (type, bytes) => {
    const got = await (listed("fonts", type) ? clean.font(bytes) : clean.picture(bytes));
    if (got.why) refuse(got.why);
    // Without it the words would be drawn in a letter of this computer, before and after.
    if (listed("fonts", type) && !(await step(fontOpens, got.bytes.toString("base64")))) refuse(WHY.font);
    return { mime: type, ...got };
  };
  try {
    const wrong = await step(judge, text, PARTS_MOST);
    if (wrong) refuse(wrong);
    const drawing = (await step(SVG_FILE, text)) || "";
    if (!drawing) refuse(WHY.unread);
    if (Object.hasOwn(WHY_NONE, drawing)) refuse(WHY[drawing]);
    if (holdsCode(drawing)) refuse(WHY.unknown);
    const tidied = await step(tidy, drawing);
    if (tidied.why) refuse(WHY[tidied.why]);
    const out = await withInside(tidied.text, inside);
    if (holdsCode(out)) refuse(WHY.unknown);
    const off = await step(sameDrawing, text, out, PROOF_SIZE);
    if (off === "empty" || off === "none") refuse(WHY.nothing);
    if (typeof off !== "number" || off > PROOF_SHARE) refuse(WHY.other);
    const asked = { most: SHAPES_MOST, ms: SHAPES_MS, size: PROOF_SIZE };
    const seen = await desk.within(SHAPES_MS + STEP_MS, () => desk.apart(unseenShapes, out, asked));
    if (seen.late) refuse(WHY.slow);
    const { unseen, looked, all } = seen;
    return { ...tidied, text: out, unseen, looked, shapes: all };
  } catch (err) {
    if (err instanceof Why) return { why: err.message };
    throw err;
  }
}

module.exports = { KEEPS, SVG_FILE, WHY_NONE, STEP_MS, SLOW, holdsCode, cssKept, attributeKept, cleanDrawing };
