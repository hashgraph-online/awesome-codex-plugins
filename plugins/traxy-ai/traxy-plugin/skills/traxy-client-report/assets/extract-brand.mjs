#!/usr/bin/env node
/**
 * extract-brand.mjs, headless wrapper around assets/extract-brand.js.
 *
 *   node extract-brand.mjs https://agency.com [--out brand-extract.json] [--shot shot.png]
 *
 * Only usable where the environment has open-web egress for a browser. Many sandboxes
 * (including Claude's cloud container) do NOT, the egress proxy refuses arbitrary hosts,
 * and WebFetch cannot substitute because it converts pages to markdown and discards CSS.
 * In that case use the Claude-in-Chrome path or the DevTools paste described in
 * extract-brand.js, both of which run in a browser that can already reach the site.
 */
import { createRequire } from "node:module";
import { writeFileSync, readFileSync } from "fs";
import { fileURLToPath, pathToFileURL } from "url";
import { dirname, join, resolve } from "path";

const url = process.argv[2];
if (!url) {
  console.error(
    "usage: node extract-brand.mjs <url> [--out f.json] [--shot f.png]",
  );
  process.exit(2);
}
const arg = (f, d) => {
  const i = process.argv.indexOf(f);
  return i > -1 ? process.argv[i + 1] : d;
};
const OUT = arg("--out", "brand-extract.json"),
  SHOT = arg("--shot", null);
const SNIPPET = readFileSync(
  join(dirname(fileURLToPath(import.meta.url)), "extract-brand.js"),
  "utf8",
);

const PROXY = process.env.HTTPS_PROXY || process.env.https_proxy || null;
// Installed skills have no node_modules: resolve the caller's existing runtime.
const requireFromWorkspace = createRequire(resolve(process.cwd(), "noop.js"));
const playwright = await import(
  pathToFileURL(requireFromWorkspace.resolve("playwright")).href
);
const chromium = playwright.chromium ?? playwright.default?.chromium;
if (!chromium)
  throw new Error(
    "Playwright Chromium is unavailable. Use the manual branding steps.",
  );
const executablePath = process.env.CHROMIUM_PATH || process.env.CHROME_BIN;
const browser = await chromium.launch({
  ...(executablePath ? { executablePath } : {}),
  ...(PROXY ? { proxy: { server: PROXY } } : {}),
});
const page = await browser.newPage({ viewport: { width: 1440, height: 1400 } });

let nav = "ok";
try {
  await page.goto(url, { waitUntil: "networkidle", timeout: 30000 });
} catch {
  try {
    await page.goto(url, { waitUntil: "domcontentloaded", timeout: 30000 });
    nav = "partial";
  } catch (e) {
    console.error(`could not load ${url}: ${e.message}`);
    console.error(
      "If this is a proxy/egress refusal, this environment cannot browse the open web.",
    );
    console.error(
      "Use the Claude-in-Chrome path or the DevTools paste in extract-brand.js instead.",
    );
    await browser.close();
    process.exit(1);
  }
}
await page.waitForTimeout(1200);

const data = await page.evaluate(SNIPPET);
if (SHOT) await page.screenshot({ path: SHOT });
await browser.close();

writeFileSync(
  OUT,
  JSON.stringify(
    { navigation: nav, extractedAt: new Date().toISOString(), ...data },
    null,
    2,
  ),
);
console.log(
  `\n${data.title || url}${data.siteName ? "  (" + data.siteName + ")" : ""}   [nav: ${nav}]`,
);
console.log("\ncolor candidates (weight = prominence):");
for (const c of data.colors.slice(0, 8))
  console.log(
    `   ${c.hex}  w=${String(c.weight).padStart(5)}  ${c.signals.join(", ")}`,
  );
console.log("\ntagline candidates:");
for (const t of (data.taglineCandidates || []).slice(0, 4))
  console.log(`   [${t.why}] "${t.text}"`);
console.log("\nlogo candidates:");
for (const l of data.logoCandidates.slice(0, 5))
  console.log(`   [${l.why}] ${l.url}`);
if (data.inlineSvgLogos.length)
  console.log(
    `   ${data.inlineSvgLogos.length} inline SVG logo(s) captured, usable directly`,
  );
console.log(`\nwrote ${OUT}${SHOT ? ` and ${SHOT}` : ""}\n`);
