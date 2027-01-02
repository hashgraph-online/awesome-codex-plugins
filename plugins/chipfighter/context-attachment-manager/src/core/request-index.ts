// Purpose: v0.11 — what the core keeps of a session on a platform that shows no panel (docs/history/v0.11/plan.md 3.8): an id
// for each image its requests carried, in the order they first appeared, and the image itself, so the model can fetch
// it back by id (cam_view_image). The platform's own records are never read: everything comes from its requests, which
// send their conversation in requests. Keep the only retrievable copy for as long as its index exists. Ids go by
// content, so the same picture keeps its id wherever it appears.
// Input/Output: under <data dir>/platforms/<platform>/: sessions/<key>.json, e.g. { "images": { "<content id>":
// { "id": "IMG-001", "mime": "image/png", "turn": 1, "kind": "upload", "width": 640, "height": 480 } } }; images/<content
// id>, the image as it was sent; refs/<ref>.json, the exact session and original for a model-visible reference.

import { createHash, randomBytes, randomUUID } from "node:crypto";
import { closeSync, lstatSync, mkdirSync, openSync, readFileSync, renameSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { CONTENT_DIGEST } from "./disk-cache.ts";
import { CORE_IMAGE_REF, type ImageKind } from "./images.ts";
import { PLATFORM_NAME } from "./routes.ts";
import { SESSION_KEY, sessionKeyOf } from "./selection.ts";

export const CORE_FETCH_REF_MARKER = "CAM image references v1";
export type Seen = { id: string; mime: string | null; turn: number; kind: ImageKind; width: number | null; height: number | null; ref?: string };
export type RequestIndex = { platform: string; key: string; images: Map<string, Seen>; firstPrompt: boolean; changed: boolean };
type ImageReference = { session: string; id: string; contentId: string };
type StoredImage = { seen: Seen; data: string | null };

export const namedRequestSession = (platform: string, named: string): string => sessionKeyOf(`${platform}\n${named}`);

export function platformDirOf(root: string, platform: string): string {
  if (!PLATFORM_NAME.test(platform)) throw new Error(`not a platform name: ${platform}`);
  return join(root, "platforms", platform);
}

const sessionFile = (root: string, platform: string, key: string) => {
  if (!SESSION_KEY.test(key)) throw new Error(`not a session key: ${key}`);
  return join(platformDirOf(root, platform), "sessions", `${key}.json`);
};

const writeWhole = (file: string, text: string | Iterable<string>) => {
  const staged = `${file}.${randomUUID()}.tmp`;
  const fd = openSync(staged, "wx");
  try {
    try {
      if (typeof text === "string") writeFileSync(fd, text);
      else for (const block of text) writeFileSync(fd, block);
    } finally { closeSync(fd); }
    renameSync(staged, file);
  } catch (error) {
    try { unlinkSync(staged); } catch { /* gone */ }
    throw error;
  }
};

const imagesDir = (root: string, platform: string) => join(platformDirOf(root, platform), "images");
const refsDir = (root: string, platform: string) => join(platformDirOf(root, platform), "refs");

// Keep only evidence about a file, never the bytes. The caller supplies
// the index for this session and must still check the published reference.
const verified = new Map<string, string>();
function matchesStored(path: string, contentId: string, length: number): boolean {
  const fingerprint = () => {
    const s = lstatSync(path, { bigint: true });
    return s.isFile() && s.size === BigInt(length)
      ? [s.dev, s.ino, s.size, s.mtimeNs, s.ctimeNs].join("/") : undefined;
  };
  const version = fingerprint();
  if (!version) return false;
  if (verified.get(path) === version) return true;
  if (createHash("sha256").update(readFileSync(path)).digest("hex") !== contentId || fingerprint() !== version) return false;
  if (verified.size >= 2048) verified.delete(verified.keys().next().value!);
  verified.set(path, version);
  return true;
}

// Reuse the already opened index when rechecking a batch. The independent
// reference lookup prevents stale or cross-session numbers authorizing it.
export function verifiedRequestImage(index: RequestIndex, contentId: string, length: number, root: string): string | null {
  const seen = index.images.get(contentId);
  if (!seen?.ref || !CORE_IMAGE_REF.test(seen.ref) || !/^IMG-\d{3,}$/.test(seen.id) ||
      !CONTENT_DIGEST.test(contentId) || !Number.isSafeInteger(length) || length <= 0) return null;
  try {
    const file = join(refsDir(root, index.platform), seen.ref + ".json");
    const stat = lstatSync(file);
    if (!stat.isFile() || stat.size > 4096) return null;
    const ref = JSON.parse(readFileSync(file, "utf8")) as ImageReference;
    if (ref.session !== index.key || ref.id !== seen.id || ref.contentId !== contentId ||
        !matchesStored(join(imagesDir(root, index.platform), contentId), contentId, length)) return null;
    return seen.id + "-" + seen.ref;
  } catch { return null; }
}

export function hasStoredImage(root: string, platform: string, contentId: string): boolean {
  if (!CONTENT_DIGEST.test(contentId)) return false;
  try {
    const file = lstatSync(join(imagesDir(root, platform), contentId), { throwIfNoEntry: false });
    return !!file?.isFile() && file.size > 0;
  } catch { return false; }
}

export function openRequestIndex(platform: string, key: string, root: string): RequestIndex {
  const file = sessionFile(root, platform, key);
  let images = new Map<string, Seen>();
  let firstPrompt = false;
  try {
    const saved = JSON.parse(readFileSync(file, "utf8"));
    if (!saved.images || typeof saved.images !== "object" || Array.isArray(saved.images)) throw new Error("invalid image index");
    images = new Map(Object.entries(saved.images));
    firstPrompt = saved.firstPrompt === true;
  } catch (error) {
    // Starting a new index over a damaged or unreadable one could reassign an existing image ID.
    if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
  }
  return { platform, key, images, firstPrompt, changed: false };
}

export function hasRequestIndex(platform: string, key: string, root: string): boolean {
  try { return lstatSync(sessionFile(root, platform, key), { throwIfNoEntry: false })?.isFile() ?? false; }
  catch { return false; }
}

// The image's id, given the first time its content is seen (with the turn it was seen in), and the image kept once.
// `data` is raw base64.
export function remember(index: RequestIndex, image: { contentId: string; mime: string | null; kind: ImageKind; width: number | null; height: number | null }, data: string | Iterable<string>, turn: number, root: string): Seen {
  if (CONTENT_DIGEST.test(image.contentId) && data && !hasStoredImage(root, index.platform, image.contentId)) {
    const dir = imagesDir(root, index.platform);
    try {
      mkdirSync(dir, { recursive: true });
      writeWhole(join(dir, image.contentId), data);
    } catch { /* an image without a stored copy is forwarded as-is */ }
  }
  const known = index.images.get(image.contentId);
  if (known) return known;
  const seen: Seen = { id: `IMG-${String(index.images.size + 1).padStart(3, "0")}`, mime: image.mime, turn, kind: image.kind, width: image.width, height: image.height };
  index.images.set(image.contentId, seen);
  index.changed = true;
  return seen;
}

export function saveRequestIndex(index: RequestIndex, root: string): void {
  if (!index.changed) return;
  const file = sessionFile(root, index.platform, index.key);
  mkdirSync(join(platformDirOf(root, index.platform), "sessions"), { recursive: true });
  writeWhole(file, JSON.stringify({ images: Object.fromEntries(index.images), ...(index.firstPrompt ? { firstPrompt: true } : {}) }, null, 2));
  index.changed = false;
}

function storedImage(index: RequestIndex, contentId: string, seen: Seen, root: string): StoredImage {
  let data: string | null = null;
  try {
    if (hasStoredImage(root, index.platform, contentId)) {
      const bytes = readFileSync(join(imagesDir(root, index.platform), contentId));
      if (createHash("sha256").update(bytes).digest("hex") === contentId) data = bytes.toString("utf8");
    }
  } catch { /* gone */ }
  return { seen, data };
}

export function seenImage(index: RequestIndex, id: string, root: string): StoredImage | null {
  for (const [contentId, seen] of index.images) if (seen.id === id) return storedImage(index, contentId, seen, root);
  return null;
}

// The engine owns index writes. Reuse an existing reference only for the exact same assignment.
export function ensureImageReference(index: RequestIndex, contentId: string, seen: Seen, root: string): string | null {
  const dir = refsDir(root, index.platform);
  const entry: ImageReference = { session: index.key, id: seen.id, contentId };
  try {
    if (seen.ref !== undefined && !CORE_IMAGE_REF.test(seen.ref)) return null;
    for (let attempt = 0; attempt < 4; attempt++) {
      const ref = seen.ref ?? randomBytes(12).toString("hex").toUpperCase();
      const file = join(dir, `${ref}.json`);
      if (lstatSync(file, { throwIfNoEntry: false })) {
        if (!seen.ref) continue;
        const saved = JSON.parse(readFileSync(file, "utf8")) as ImageReference;
        return saved.session === entry.session && saved.id === entry.id && saved.contentId === entry.contentId
          ? `${seen.id}-${ref}` : null;
      }
      mkdirSync(dir, { recursive: true, mode: 0o700 });
      writeWhole(file, JSON.stringify(entry));
      if (!seen.ref) {
        seen.ref = ref;
        index.changed = true;
      }
      return `${seen.id}-${ref}`;
    }
  } catch {
    return null;
  }
  return null;
}

export function referencedImage(platform: string, id: string, ref: string, root: string, bound: string | null, hostClaim: string | null): (StoredImage & { session: string }) | null {
  if (!CORE_IMAGE_REF.test(ref)) return null;
  try {
    const location = JSON.parse(readFileSync(join(refsDir(root, platform), `${ref}.json`), "utf8")) as ImageReference;
    if (location.id !== id || !CONTENT_DIGEST.test(location.contentId) || (bound && location.session !== bound)) return null;
    const index = openRequestIndex(platform, location.session, root);
    // Without a bridged native session, OpenCode can only use the reference directly for a first-prompt index.
    if (hostClaim && location.session !== hostClaim && !index.firstPrompt) return null;
    const seen = index.images.get(location.contentId);
    if (seen?.id !== id || seen.ref !== ref) return null;
    return { ...storedImage(index, location.contentId, seen, root), session: location.session };
  } catch { return null; }
}
