// Purpose: v0.1-11 — pixel fingerprints of PNG images, so the same picture saved with different bytes counts as the same
// content (v0.11: moved here from thread-index.ts, docs/history/v0.11/plan.md). The engine and the plugin services (Codex
// starts one per task) share them through a folder in the data directory, so a new process does not decode every PNG
// again. Only fingerprints are stored, never image content. Unset: memory only (tests). "-" marks a PNG our decoder
// cannot read.
// Input: an image's digest and base64. Output: the sha256 of its decoded pixels, or null.

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { cachedFile, CONTENT_DIGEST } from "./disk-cache.ts";
import type { ImageDigest } from "./images.ts";
import { LruCache } from "./memory.ts";
import { decodePng, PngBudgetExceeded } from "./png.ts";

const pixelHashes = new LruCache<string | null>(10_000);
let pixelCacheDir: string | null = null;
export function setPixelCache(dir: string | null): void { pixelCacheDir = dir; }

function storedPixelHash(contentId: string): string | null | undefined {
  if (!pixelCacheDir || !CONTENT_DIGEST.test(contentId)) return undefined;
  try {
    const file = join(pixelCacheDir, contentId.slice(0, 2), contentId);
    if (!cachedFile(file, 128, true)) return undefined;
    const text = readFileSync(file, "utf8").trim();
    return text === "-" ? null : CONTENT_DIGEST.test(text) ? text : undefined;
  } catch { return undefined; }
}

function storePixelHash(contentId: string, hash: string | null): void {
  if (!pixelCacheDir || !CONTENT_DIGEST.test(contentId)) return;
  try {
    const folder = join(pixelCacheDir, contentId.slice(0, 2));
    mkdirSync(folder, { recursive: true });
    writeFileSync(join(folder, contentId), hash ?? "-", { flag: "wx" });
  } catch { /* best effort; another process may have written it first */ }
}

export function pixelHashOfData(ref: Pick<ImageDigest, "contentId" | "mime">, value: string | (() => Buffer), maxPixels?: number): string | null {
  if (ref.mime !== "image/png") return null;
  if (!pixelHashes.has(ref.contentId)) {
    let hash = storedPixelHash(ref.contentId);
    if (hash === undefined) {
      try { hash = decodePng(typeof value === "string" ? Buffer.from(value, "base64") : value(), maxPixels).pixelSha256; }
      catch (error) {
        // A local scheduling limit must not poison the shared fingerprint cache.
        if (error instanceof PngBudgetExceeded) throw error;
        hash = null;
      }
      storePixelHash(ref.contentId, hash);
    }
    pixelHashes.set(ref.contentId, hash);
  }
  return pixelHashes.get(ref.contentId) ?? null;
}
