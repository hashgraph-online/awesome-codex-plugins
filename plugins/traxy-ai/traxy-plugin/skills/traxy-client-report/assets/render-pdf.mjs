#!/usr/bin/env node
/**
 * render-pdf.mjs, turn the finished report HTML into a PDF, in-session.
 *
 *   node assets/render-pdf.mjs ./traxy-client-report/acme-2026-08.html
 *   node assets/render-pdf.mjs in.html out.pdf
 *
 * Prints backgrounds (the report's brand fills are backgrounds, so without this
 * every card and header comes out white), keeps the stylesheet's own @page
 * margins, and emits no browser header or footer so the repeating page footer in
 * the template is the only thing at the bottom of the page.
 *
 * Exits 0 and prints the output path on success. Exits non-zero with a one-line
 * reason on failure, so a caller can fall back to telling the agency to print it
 * by hand rather than silently attaching nothing.
 */
import { existsSync, statSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";

const input = process.argv[2];
if (!input) {
  console.error("usage: render-pdf.mjs <report.html> [out.pdf]");
  process.exit(2);
}
const src = resolve(input);
if (!existsSync(src)) {
  console.error(`not found: ${src}`);
  process.exit(2);
}
const out = resolve(process.argv[3] || src.replace(/\.html?$/i, ".pdf"));
const url = pathToFileURL(src).href;

const CANDIDATES = [
  process.env.CHROME_BIN,
  "/opt/pw-browsers/chromium-1194/chrome-linux/chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  "/usr/bin/google-chrome",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].filter(Boolean);

function glob1194() {
  try {
    const dirs = execFileSync("sh", [
      "-c",
      "ls -d /opt/pw-browsers/chromium-*/chrome-linux/chrome 2>/dev/null || true",
    ])
      .toString()
      .trim()
      .split("\n")
      .filter(Boolean);
    return dirs;
  } catch {
    return [];
  }
}

function findChrome() {
  return [...CANDIDATES, ...glob1194()].find((p) => {
    try {
      return statSync(p).isFile();
    } catch {
      return false;
    }
  });
}

async function viaPlaywright() {
  // Resolve from the working directory, not from this file: the skill folder has
  // no node_modules, so a bare specifier here would always miss.
  const { createRequire } = await import("node:module");
  const req = createRequire(resolve(process.cwd(), "noop.js"));
  const pw = await import(pathToFileURL(req.resolve("playwright")).href);
  // playwright ships CJS; under ESM the named export can land on `.default`.
  const chromium = pw.chromium || pw.default?.chromium;
  if (!chromium) throw new Error("playwright resolved but exposed no chromium");
  // The bundled browser revision often does not match the installed one, so point
  // Playwright at the binary that is actually on disk instead of letting it look
  // for its own and fail with "Executable doesn't exist".
  const executablePath = findChrome();
  const browser = await chromium.launch({
    ...(executablePath ? { executablePath } : {}),
  });
  try {
    const page = await browser.newPage();
    await page.goto(url, { waitUntil: "load" });
    await page.emulateMedia({ media: "print" });
    await page.pdf({
      path: out,
      printBackground: true,
      preferCSSPageSize: true,
    });
  } finally {
    await browser.close();
  }
}

function viaChromeCli() {
  const bin = findChrome();
  if (!bin) throw new Error("no Chrome or Chromium binary found");
  execFileSync(
    bin,
    [
      "--headless=new",
      "--disable-gpu",
      "--no-pdf-header-footer",
      "--print-to-pdf-no-header",
      `--print-to-pdf=${out}`,
      url,
    ],
    { stdio: "ignore", timeout: 120000 },
  );
}

let mode = "playwright";
try {
  await viaPlaywright();
} catch (e1) {
  mode = "chrome-cli";
  try {
    viaChromeCli();
  } catch (e2) {
    console.error(`could not render a PDF: ${e1.message} / ${e2.message}`);
    process.exit(1);
  }
}

if (!existsSync(out) || statSync(out).size < 1000) {
  console.error("renderer produced no usable PDF");
  process.exit(1);
}
console.log(
  `${out}  (${(statSync(out).size / 1024).toFixed(0)} KB, via ${mode})`,
);
