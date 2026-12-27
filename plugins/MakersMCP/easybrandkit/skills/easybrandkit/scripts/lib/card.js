"use strict";

// card.png: the kit on one picture, to look at or to share. The site's name
// and address, its first screen, its logos as cut, its colors with their hex
// values and the names of its fonts, drawn in a tab of its own from data the
// kit already holds: no request goes out. An address on this computer or in a
// private network is left off, as it says nothing to whom the card is shown.

const fs = require("fs");
const path = require("path");
const { browserWait } = require("./chrome");
const { capture, resetPictureWait } = require("./page");
const { notPublicByForm } = require("./address");
const { hostShown } = require("./readurl");
const { standFor } = require("./stand");

const CARD = { width: 1600, height: 900, scale: 1.5 };

const escape = (text) => String(text).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// Black or white text, whichever reads better on the swatch.
function inkOn(hex) {
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 ? "#111111" : "#ffffff";
}

const ROLE_NAMES = { button: "Buttons", logo: "Logo", heading: "Headings", link: "Links", header: "Header", footer: "Footer", surface: "Surface" };

function cardHtml(kit, dir) {
  const image = (file) => `data:image/png;base64,${fs.readFileSync(path.join(dir, file)).toString("base64")}`;
  const at = new URL(kit.url);
  const host = notPublicByForm(at) ? "" : hostShown(at.hostname.replace(/^www\./, ""));
  const logos = kit.logos.slice(0, 3);
  const colors = kit.colors.slice(0, 6);
  const screen = kit.screenshots[0];
  // Each name in its own font where the kit has it (see fontfaces.js), in a
  // box of the line's height, whatever that font says of its own.
  const faces = kit.faces || {};
  const named = (role) => (faces[role] ? `<span class="own" id="${role}" style="font-family:own-${role}">${escape(kit.fonts[role])}</span>` : escape(kit.fonts[role]));
  const fonts = [kit.fonts.heading && `Headings: ${named("heading")}`, kit.fonts.body && `Body: ${named("body")}`].filter(Boolean);
  const own = Object.entries(faces).flatMap(([role, files]) => files.map(({ font, weight }) => `@font-face{font-family:own-${role};font-weight:${weight};src:url(data:font/ttf;base64,${font})}`));
  if (own.length) own.push(".own{display:inline-block;max-width:100%;height:33px;line-height:33px;overflow:hidden;white-space:nowrap;vertical-align:bottom}");
  // Every word of the card that comes from the site.
  const words = [kit.name, host, kit.fonts.heading, kit.fonts.body].join(" ");
  return `<!doctype html><html><head><meta charset="utf-8"><style>
  *{box-sizing:border-box;margin:0}
  html,body{width:${CARD.width}px;height:${CARD.height}px;background:#f4f3ef;color:#111;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,${standFor(words, kit.lang)}}
  .card{display:flex;flex-direction:column;height:100%;padding:56px 64px 44px}
  .top{display:flex;align-items:baseline;gap:20px}
  h1{font-size:56px;line-height:1;letter-spacing:-0.02em;font-weight:700}
  .host{font-size:24px;color:#6b6a66}
  .body{flex:1;display:flex;align-items:center;gap:48px;margin-top:24px;min-height:0}
  .screen{flex:0 0 ${screen ? "58%" : "0"};display:${screen ? "block" : "none"}}
  .screen img{width:100%;border-radius:14px;box-shadow:0 18px 50px rgba(0,0,0,.16);display:block}
  .facts{flex:1;display:flex;flex-direction:column;gap:30px;min-width:0}
  .label{font-size:15px;letter-spacing:.08em;text-transform:uppercase;color:#8a8984;margin-bottom:12px;font-weight:600}
  .logos{display:flex;flex-wrap:wrap;gap:12px}
  .logos img{height:76px;max-width:100%;border-radius:10px;border:1px solid rgba(0,0,0,.08);display:block}
  .none{font-size:20px;color:#8a8984}
  .swatches{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
  .swatch{height:84px;border-radius:10px;padding:12px 14px;display:flex;flex-direction:column;justify-content:space-between;border:1px solid rgba(0,0,0,.08)}
  .swatch b{font:600 18px ui-monospace,SFMono-Regular,Menlo,monospace}
  .swatch span{font-size:14px;opacity:.85}
  .fonts{font-size:22px;line-height:1.5}
  .foot{margin-top:28px;font:500 20px ui-monospace,SFMono-Regular,Menlo,monospace;color:#6b6a66}
  ${own.map((rule) => `${rule}\n  `).join("")}</style></head><body><div class="card">
  <div class="top"><h1>${escape(kit.name)}</h1>${host && `<div class="host">${escape(host)}</div>`}</div>
  <div class="body">
    <div class="screen">${screen ? `<img src="${image(screen.file)}">` : ""}</div>
    <div class="facts">
      <div><div class="label">Logos</div>${logos.length ? `<div class="logos">${logos.map((logo) => `<img src="${image(logo.file)}">`).join("")}</div>` : `<div class="none">No logo found</div>`}</div>
      <div><div class="label">Colors</div>${colors.length ? `<div class="swatches">${colors.map((color) => `<div class="swatch" style="background:${color.hex};color:${inkOn(color.hex)}"><b>${color.hex}</b><span>${escape(ROLE_NAMES[color.role] || color.role)}</span></div>`).join("")}</div>` : `<div class="none">No solid colors found</div>`}</div>
      <div><div class="label">Fonts</div><div class="fonts">${fonts.length ? fonts.join("<br>") : "Not found"}</div></div>
    </div>
  </div>
  <div class="foot">github.com/MakersMCP/easybrandkit</div>
  </div></body></html>`;
}

// Drawn in a window of its own of the browser the kit was read with, opened
// in the background: the page's own tab, whose claims can still be read,
// stays in front of its window and is not told that it is hidden, and the
// card's tab is the one in front of its window, which the browser draws as
// any tab in front. In a tab in the background of the page's window, the
// card's tab was hidden, which the browser draws only for a capture, and on
// a busy machine its capture now and then got no answer for its whole 60 s,
// so the run waited that long and the kit had no card: the browser leaves
// such a capture unanswered, as it does for a hidden tab on about:blank
// that has stood two seconds with nothing new to draw. The tab, the
// connection to it and the capture are each waited for 30 s at most, or
// what the run has left: a kit can do without its card, and the claims
// still to be read need time.
const CARD_WAIT = 30_000;

// Which of the two names the card's page draws in their own fonts alone, once
// those are loaded: one with a letter its font has no form for would stand in
// two, and is drawn as the card's other words.
async function drawnInOwn(cdp, faces) {
  const roles = Object.keys(faces);
  const expression = `Promise.all(${JSON.stringify(roles)}.map((role) => document.fonts.load("22px own-" + role, document.getElementById(role).textContent))).then(() => {})`;
  await cdp.send("Runtime.evaluate", { expression, awaitPromise: true }, browserWait(CARD_WAIT));
  const { root } = await cdp.send("DOM.getDocument", { depth: 0 });
  await cdp.send("CSS.enable");
  const drawn = {};
  for (const role of roles) {
    const { nodeId } = await cdp.send("DOM.querySelector", { nodeId: root.nodeId, selector: `#${role}` });
    const { fonts } = await cdp.send("CSS.getPlatformFontsForNode", { nodeId });
    if (fonts.length && fonts.every((font) => font.isCustomFont)) drawn[role] = faces[role];
  }
  return drawn;
}

async function renderCard(chrome, kit, dir) {
  const target = await chrome.newTab(browserWait(CARD_WAIT), { background: true, window: true });
  try {
    const cdp = await chrome.attach(target, browserWait(CARD_WAIT));
    await cdp.send("Page.enable");
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: CARD.width, height: CARD.height, deviceScaleFactor: 1, mobile: false });
    const { frameTree } = await cdp.send("Page.getFrameTree");
    const show = (faces) => cdp.send("Page.setDocumentContent", { frameId: frameTree.frame.id, html: cardHtml({ ...kit, faces }, dir) });
    const faces = kit.faces || {};
    await show(faces);
    const drawn = Object.keys(faces).length ? await drawnInOwn(cdp, faces).catch(() => ({})) : faces;
    if (Object.keys(drawn).length < Object.keys(faces).length) await show(drawn);
    resetPictureWait();
    const shot = await capture(cdp, 0, 0, CARD.width, CARD.height, CARD.scale, false, browserWait(CARD_WAIT));
    const png = Buffer.from(shot.data || "", "base64");
    if (png.length < 24) return null;
    fs.writeFileSync(path.join(dir, "card.png"), png, { flag: "wx" });
    return { file: "card.png", width: png.readUInt32BE(16), height: png.readUInt32BE(20) };
  } finally {
    await chrome.closeTab(target);
  }
}

module.exports = { renderCard, cardHtml, inkOn };
