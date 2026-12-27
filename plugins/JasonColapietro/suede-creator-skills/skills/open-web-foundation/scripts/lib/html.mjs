// Small tolerant HTML reader. Zero dependencies; reads markup, never runs it.
const VOID = new Set("area base br col embed hr img input link meta param source track wbr".split(" "));
const RAW = new Set(["script", "style", "textarea", "title", "noscript"]);
const HIDDEN = new Set(["script", "style", "template", "noscript", "head", "svg"]);
const ENT = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " " };

export function decode(s) {
  return s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e) => {
    if (e[0] !== "#") return ENT[e.toLowerCase()] ?? m;
    const n = /^#x/i.test(e) ? parseInt(e.slice(2), 16) : Number(e.slice(1));
    return n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : m;
  });
}

const TAG = /<!--[\s\S]*?(?:-->|$)|<![^>]*>|<\/([a-z][^\s/>]*)[^>]*>|<([a-z][^\s/>]*)((?:[^>"']|"[^"]*"|'[^']*')*)>/gi;
const ATTR = /([^\s=/"'>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?/g;

export function parseHtml(html) {
  const root = { tag: "#root", attrs: {}, children: [], parent: null };
  let cur = root;
  let at = 0;
  const text = (s) => { if (s) cur.children.push({ text: decode(s) }); };
  TAG.lastIndex = 0;
  const re = new RegExp(TAG);
  for (let m; (m = re.exec(html)); ) {
    text(html.slice(at, m.index));
    at = re.lastIndex;
    if (m[1]) {
      const tag = m[1].toLowerCase();
      let n = cur;
      while (n && n.tag !== tag) n = n.parent;
      if (n?.parent) cur = n.parent;
    } else if (m[2]) {
      const attrs = {};
      for (const a of m[3].matchAll(ATTR)) attrs[a[1].toLowerCase()] ??= decode(a[2] ?? a[3] ?? a[4] ?? "");
      const node = { tag: m[2].toLowerCase(), attrs, children: [], parent: cur };
      cur.children.push(node);
      if (VOID.has(node.tag) || (m[3].trimEnd().endsWith("/") && node.tag !== "script")) continue;
      if (RAW.has(node.tag)) {
        const close = new RegExp(`</${node.tag}[^>]*>`, "ig");
        close.lastIndex = at;
        const c = close.exec(html);
        const raw = html.slice(at, c ? c.index : html.length);
        node.children.push({ text: node.tag === "title" || node.tag === "textarea" ? decode(raw) : raw });
        at = re.lastIndex = c ? close.lastIndex : html.length;
      } else cur = node;
    }
  }
  text(html.slice(at));
  return root;
}

export function* walk(node) {
  for (const c of node.children) if (c.tag) { yield c; yield* walk(c); }
}
export const all = (node, ...tags) => [...walk(node)].filter((n) => tags.includes(n.tag));
export const squash = (s) => s.replace(/\s+/g, " ").trim();

const isHidden = (n) => "hidden" in n.attrs || n.attrs["aria-hidden"] === "true";
function collect(node, skip) {
  let out = "";
  for (const c of node.children) {
    if (c.text !== undefined) out += c.text;
    else if (!skip(c)) out += ` ${collect(c, skip)} `;
  }
  return out;
}
export const rawText = (node) => collect(node, () => false);
export const visibleText = (node) => squash(collect(node, (n) => HIDDEN.has(n.tag) || isHidden(n)));
export const inHidden = (node) => { for (let n = node; n?.attrs; n = n.parent) if (isHidden(n) || n.tag === "template") return true; return false; };

export function accessibleName(node) {
  if (node.attrs["aria-label"]?.trim()) return squash(node.attrs["aria-label"]);
  if (node.attrs["aria-labelledby"]) return node.attrs["aria-labelledby"];
  const parts = [visibleText(node)];
  for (const n of walk(node)) {
    if (n.tag === "img" && n.attrs.alt) parts.push(n.attrs.alt);
    if (n.attrs["aria-label"]) parts.push(n.attrs["aria-label"]);
    if (n.tag === "title") parts.push(rawText(n));
  }
  return squash(parts.join(" ")) || squash(node.attrs.title ?? "");
}
