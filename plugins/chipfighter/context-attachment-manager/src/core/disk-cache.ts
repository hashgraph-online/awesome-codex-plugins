import { lstatSync, realpathSync, unlinkSync, utimesSync, type Dirent, type Stats } from "node:fs";
import { lstat, readdir, readFile, realpath, unlink } from "node:fs/promises";
import { join } from "node:path";
import { panelCacheDirOf, pixelCacheDirOf } from "./paths.ts";
import { PLATFORM_NAME } from "./routes.ts";

export const PIXEL_CACHE_BUDGET_BYTES = 64 * 1024 ** 2;
export const PANEL_CACHE_BUDGET_BYTES = 64 * 1024 ** 2;
export const CONTENT_DIGEST = /^[0-9a-f]{64}$/;
export const ORPHAN_GRACE_MS = 60 * 60_000;
const STRICT_CAM_IMAGE_TMP = /^[0-9a-f]{64}\.[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.tmp$/;
const UNLINK_BATCH_SIZE = 32;

// Explicit recency works even on filesystems that do not update access times.
export function cachedFile(path: string, maxSize: number, touch = false): boolean {
  try {
    const file = lstatSync(path);
    if (!file.isFile() || file.size === 0 || file.size > maxSize) return false;
    const now = Date.now();
    if (touch && now - file.mtimeMs >= 60_000) {
      try { utimesSync(path, new Date(now), new Date(now)); } catch { /* a cache write or sweep raced us */ }
    }
    return true;
  } catch { return false; }
}

async function directories(path: string, names: RegExp): Promise<string[]> {
  try {
    if (!(await lstat(path)).isDirectory() || await realpath(path) !== path) return [];
    return (await readdir(path, { withFileTypes: true }))
      .filter(entry => entry.isDirectory() && names.test(entry.name))
      .map(entry => entry.name);
  } catch { return []; }
}

type CacheFolder = { path: string; digestPrefix?: string };
async function trim(folders: CacheFolder[], budget: number): Promise<void> {
  const entries: { path: string; folder: string; file: Stats; bytes: number }[] = [];
  let total = 0;
  for (const folder of folders) {
    try {
      if (!(await lstat(folder.path)).isDirectory() || await realpath(folder.path) !== folder.path) continue;
      for (const entry of await readdir(folder.path, { withFileTypes: true })) {
        if (!entry.isFile()) continue;
        const name = entry.name;
        const temp = /^(?<digest>[a-f0-9]{64})(?:\.(?:\d+|[a-f0-9-]{36}))?\.tmp$/.exec(name)?.groups?.digest;
        const digest = temp ?? name;
        if (!CONTENT_DIGEST.test(digest) || !digest.startsWith(folder.digestPrefix ?? "")) continue;
        try {
          const path = join(folder.path, name);
          const file = await lstat(path);
          if (!file.isFile() || file.nlink !== 1) continue;
          if (temp && Date.now() - file.mtimeMs < 60 * 60_000) continue;
          // Tiny fingerprint payloads still occupy a block on typical filesystems.
          const bytes = Math.max(Math.ceil(file.size / 4096) * 4096, (file.blocks ?? 0) * 512, 4096);
          entries.push({ path, folder: folder.path, file, bytes });
          total += bytes;
        } catch { /* another process removed the file */ }
      }
    } catch { /* a cache folder may disappear during update */ }
  }
  if (total <= budget) return;
  entries.sort((a, b) => a.file.mtimeMs - b.file.mtimeMs);
  for (const entry of entries) {
    if (total <= budget) break;
    try {
      if (await realpath(entry.folder) !== entry.folder) continue;
      const current = await lstat(entry.path);
      const old = entry.file;
      if (!current.isFile() || current.nlink !== 1 || current.dev !== old.dev || current.ino !== old.ino ||
          current.mtimeMs !== old.mtimeMs || current.ctimeMs !== old.ctimeMs || current.size !== old.size) continue;
      await unlink(entry.path);
      total -= entry.bytes;
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code === "ENOENT") total -= entry.bytes;
    }
  }
}

// Only the long-lived proxy schedules this sweep. It is shared across the panel and platform processes via disk.
export async function pruneDiskCaches(root: string, pixelBudget = PIXEL_CACHE_BUDGET_BYTES, panelBudget = PANEL_CACHE_BUDGET_BYTES): Promise<void> {
  try { root = await realpath(root); } catch { return; }
  if ((await directories(root, /^cache$/)).includes("cache")) {
    const pixels = pixelCacheDirOf(root);
    const shards = await directories(pixels, /^[a-f0-9]{2}$/);
    await trim(shards.map(shard => ({ path: join(pixels, shard), digestPrefix: shard })), pixelBudget);
    await trim([{ path: panelCacheDirOf(root) }], panelBudget);
  }
}

export type OrphanSweepOptions = {
  graceMs?: number;
  canWrite?: () => boolean;
  writeGeneration?: () => number;
  now?: number;
};

export type OrphanSweepResult = { scanned: number; deleted: number; skippedPlatforms: string[] };

async function readRealDir(dir: string): Promise<"missing" | "unsafe" | Dirent[]> {
  let info: Stats;
  try { info = await lstat(dir); } catch (error) {
    return (error as NodeJS.ErrnoException).code === "ENOENT" ? "missing" : "unsafe";
  }
  if (!info.isDirectory()) return "unsafe";
  try { if (await realpath(dir) !== dir) return "unsafe"; } catch { return "unsafe"; }
  try { return await readdir(dir, { withFileTypes: true }); } catch { return "unsafe"; }
}

// Safely remove unreferenced platform image blobs and abandoned CAM staging temps under sole engine write authority.
// Any corrupt/unreadable session or ref file skips that platform (fail-closed); any concurrent core write aborts unlink.
export async function prunePlatformOrphans(root: string, options: OrphanSweepOptions = {}): Promise<OrphanSweepResult> {
  const result: OrphanSweepResult = { scanned: 0, deleted: 0, skippedPlatforms: [] };
  const { graceMs = ORPHAN_GRACE_MS, canWrite, writeGeneration, now = Date.now() } = options;
  if (canWrite && !canWrite()) return result;
  try { root = await realpath(root); } catch { return result; }
  const platformsRoot = join(root, "platforms");
  const platforms = await directories(platformsRoot, PLATFORM_NAME);
  for (const platform of platforms) {
    if (canWrite && !canWrite()) return result;
    const startGen = writeGeneration?.();
    const platformPath = join(platformsRoot, platform);
    try {
      if (!(await lstat(platformPath)).isDirectory() || await realpath(platformPath) !== platformPath) {
        result.skippedPlatforms.push(platform);
        continue;
      }
    } catch {
      result.skippedPlatforms.push(platform);
      continue;
    }

    const imagesPath = join(platformPath, "images");
    const imageEntries = await readRealDir(imagesPath);
    if (imageEntries === "missing") continue;
    if (imageEntries === "unsafe") { result.skippedPlatforms.push(platform); continue; }

    const referenced = new Set<string>();
    let unsafe = false;

    const sessionsPath = join(platformPath, "sessions");
    const sessionEntries = await readRealDir(sessionsPath);
    if (sessionEntries === "unsafe") {
      unsafe = true;
    } else if (sessionEntries !== "missing") {
      for (const entry of sessionEntries) {
        if (!entry.isFile()) { unsafe = true; break; }
        try {
          const saved = JSON.parse(await readFile(join(sessionsPath, entry.name), "utf8"));
          if (!saved || typeof saved !== "object" || !saved.images || typeof saved.images !== "object" || Array.isArray(saved.images)) {
            unsafe = true;
            break;
          }
          for (const contentId of Object.keys(saved.images)) {
            if (CONTENT_DIGEST.test(contentId)) referenced.add(contentId);
          }
        } catch {
          unsafe = true;
          break;
        }
      }
    }
    if (unsafe) { result.skippedPlatforms.push(platform); continue; }

    const refsPath = join(platformPath, "refs");
    const refEntries = await readRealDir(refsPath);
    if (refEntries === "unsafe") {
      unsafe = true;
    } else if (refEntries !== "missing") {
      for (const entry of refEntries) {
        if (!entry.isFile()) { unsafe = true; break; }
        try {
          const saved = JSON.parse(await readFile(join(refsPath, entry.name), "utf8"));
          if (!saved || typeof saved !== "object" || typeof saved.contentId !== "string" || !CONTENT_DIGEST.test(saved.contentId)) {
            unsafe = true;
            break;
          }
          referenced.add(saved.contentId);
        } catch {
          unsafe = true;
          break;
        }
      }
    }
    if (unsafe) { result.skippedPlatforms.push(platform); continue; }

    const candidates: { path: string; file: Stats }[] = [];
    for (const entry of imageEntries) {
      if (!entry.isFile()) continue;
      const name = entry.name;
      const isOrphanBlob = CONTENT_DIGEST.test(name) && !referenced.has(name);
      const isCamTemp = STRICT_CAM_IMAGE_TMP.test(name);
      if (!isOrphanBlob && !isCamTemp) continue;
      result.scanned++;
      const filePath = join(imagesPath, name);
      try {
        const file = await lstat(filePath);
        if (!file.isFile() || file.nlink !== 1) continue;
        if (now - file.mtimeMs < graceMs) continue;
        candidates.push({ path: filePath, file });
      } catch { /* vanished during scan */ }
    }

    for (let offset = 0; offset < candidates.length; offset += UNLINK_BATCH_SIZE) {
      if (offset > 0) await new Promise<void>((resolve) => setImmediate(resolve));
      if (canWrite && !canWrite()) return result;
      if (writeGeneration && writeGeneration() !== startGen) {
        result.skippedPlatforms.push(platform);
        break;
      }
      try {
        if (realpathSync(imagesPath) !== imagesPath) {
          result.skippedPlatforms.push(platform);
          break;
        }
      } catch {
        result.skippedPlatforms.push(platform);
        break;
      }
      const batch = candidates.slice(offset, offset + UNLINK_BATCH_SIZE);
      for (const { path, file } of batch) {
        try {
          const current = lstatSync(path);
          if (!current.isFile() || current.nlink !== 1 || current.dev !== file.dev || current.ino !== file.ino ||
              current.mtimeMs !== file.mtimeMs || current.ctimeMs !== file.ctimeMs || current.size !== file.size) continue;
          unlinkSync(path);
          result.deleted++;
        } catch { /* raced removal or permission error */ }
      }
    }
  }
  return result;
}
