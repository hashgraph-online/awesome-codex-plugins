// One private, short-lived RPC key per listed tool and MCP process.
// Discovery alone never establishes a project or turn grant.
import { randomBytes } from "node:crypto";
import { closeSync, constants, fstatSync, futimesSync, lstatSync, mkdirSync, openSync, readFileSync,
  readdirSync, unlinkSync, writeFileSync, type Stats } from "node:fs";
import { isAbsolute, join } from "node:path";
import { createRequire } from "node:module";
import { hasAudioGrants } from "../../core/media/enabled.ts";

const renewMs = 15_000;
type Lease = { id: string; key: Buffer };
export type MediaKind = "audio" | "video";

export function hasMediaGrants(root: string, kind: MediaKind): boolean {
  if (kind === "audio") return hasAudioGrants(root);
  if (process.env.CAM_VIDEO_TRIAL !== "1") return false;
  try {
    // MCP lists tools synchronously. Keep SQLite off the ordinary startup path.
    const { videoAvailable, VideoStore } = createRequire(import.meta.url)("../../core/media/video-store.ts") as
      typeof import("../../core/media/video-store.ts");
    if (!videoAvailable(root)) return false;
    using store = new VideoStore(root, { readOnly: true });
    return store.hasActiveGrants();
  } catch { return false; }
}

function privateState(s: Stats, mask: number) {
  return !process.getuid || (s.uid === process.getuid() && !(s.mode & mask));
}

function directory(root: string, kind: MediaKind, create = false) {
  if (!isAbsolute(root)) throw Error();
  const leaf = kind === "audio" ? "listeners" : "video-listeners";
  let path = root;
  for (const part of ["", "state", "media", "v1", leaf]) {
    path = join(path, part);
    if (part === leaf && create) mkdirSync(path, { recursive: true, mode: 0o700 });
    const s = lstatSync(path);
    if (!s.isDirectory() || !privateState(s, !part || part === "state" ? 0o022 : 0o077)) throw Error();
  }
  return path;
}

function liveFile(dir: string, id: string) {
  const match = /^([1-9]\d{0,9})-[a-f0-9]{32}$/.exec(id);
  if (!match) throw Error();
  const file = join(dir, id);
  const s = lstatSync(file), age = Date.now() - s.mtimeMs;
  if (!s.isFile() || s.nlink !== 1 || s.size !== 32 || !privateState(s, 0o077) ||
      age < -1000 || age > renewMs * 3) throw Error();
  process.kill(Number(match[1]), 0);
  return file;
}

function announced(root: string, kind: MediaKind): boolean {
  try {
    if (!hasMediaGrants(root, kind)) return false;
    const dir = directory(root, kind);
    return readdirSync(dir).some(id => {
      try { return !!liveFile(dir, id); } catch { return false; }
    });
  } catch { return false; }
}

export const audioAnnounced = (root: string) => announced(root, "audio");
export const videoAnnounced = (root: string) => announced(root, "video");

export function audioRpcKey(root: string, id: string, kind: MediaKind = "audio"): Buffer {
  const fd = openSync(liveFile(directory(root, kind), id), constants.O_RDONLY | constants.O_NOFOLLOW);
  try {
    const s = fstatSync(fd);
    if (!s.isFile() || s.size !== 32 || s.nlink !== 1 || !privateState(s, 0o077)) throw Error();
    const key = readFileSync(fd);
    if (key.length !== 32) throw Error();
    return key;
  } finally { closeSync(fd); }
}

// Never revive an expired listing merely because a later grant exists.
export function audioPublisher(root: string, kind: MediaKind = "audio") {
  let lease: Lease | undefined, fd: number | undefined, timer: NodeJS.Timeout | undefined;
  function stop() {
    clearInterval(timer);
    process.off("exit", stop);
    if (fd !== undefined) {
      try { closeSync(fd); } catch { /* Already closed. */ }
      try { if (lease) unlinkSync(join(directory(root, kind), lease.id)); } catch { /* Expires on its own. */ }
    }
    fd = undefined;
    lease = undefined;
  }
  function current() {
    try {
      if (lease && hasMediaGrants(root, kind) && audioRpcKey(root, lease.id, kind).equals(lease.key)) return lease;
    } catch { /* Missing or redirected state. */ }
    stop();
    return null;
  }
  function list() {
    if (current()) return true;
    try {
      if (!hasMediaGrants(root, kind)) return false;
      lease = { id: process.pid + "-" + randomBytes(16).toString("hex"), key: randomBytes(32) };
      fd = openSync(join(directory(root, kind, true), lease.id), "wx", 0o600);
      writeFileSync(fd, lease.key);
      process.once("exit", stop);
      timer = setInterval(() => {
        try {
          if (current() && fd !== undefined) futimesSync(fd, new Date(), new Date());
        } catch { stop(); }
      }, renewMs).unref();
      return true;
    } catch { stop(); return false; }
  }
  return { kind, list, current, stop };
}
