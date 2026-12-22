// MCP can attest to a request for opaque references. Only the engine can decide whether
// these references are live and belong to the current tool call, then read the originals.
import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";
import { closeSync, constants, fstatSync, lstatSync, mkdirSync, mkdtempSync, openSync, readFileSync, renameSync, rmdirSync, unlinkSync, writeFileSync } from "node:fs";
import { isAbsolute, join } from "node:path";

type Host = "codex" | "claude" | "antigravity";
const REF = /^REF-[0-9a-f]{24}$/;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const MARKER = /^\[CAM_REF_V1 ([a-f0-9REF,-]+) ([a-f0-9]{24}) ([a-f0-9]{64})\]$/;

export function newRef(): string {
  return `REF-${randomBytes(12).toString("hex")}`;
}

export function isRefList(ids: unknown): ids is string[] {
  if (!Array.isArray(ids) || !ids.length || ids.length > 20) return false;
  for (const id of ids) if (typeof id !== "string" || !REF.test(id)) return false;
  return new Set(ids).size === ids.length;
}

// Route malformed and mixed calls here too, before the ordinary lookup can log ids or pages.
export function hasRef(args: Record<string, unknown>): boolean {
  return /REF-|CAM_REF_V1/i.test(JSON.stringify(args));
}

// The root is CAM's own data directory. Never traverse a redirected state/handoff directory.
// On Windows these files inherit the user profile's ACL.
function privatePath(path: string, folder: boolean, mask: number): void {
  const stat = lstatSync(path);
  if (!(folder ? stat.isDirectory() : stat.isFile() && stat.size === 32 && stat.nlink === 1)
    || (process.getuid && (stat.uid !== process.getuid() || (stat.mode & mask) !== 0))) {
    throw new Error("Invalid handoff key store");
  }
}

export function receiptKey(root: string): Buffer {
  if (!isAbsolute(root)) throw new Error("Invalid handoff root");
  const state = join(root, "state"), dir = join(state, "handoff");
  for (const path of [root, state, dir]) {
    mkdirSync(path, { recursive: true, mode: 0o700 });
    privatePath(path, true, path === dir ? 0o077 : 0o022);
  }
  const store = join(dir, "receipt");
  if (!lstatSync(store, { throwIfNoEntry: false })) {
    // Rename a complete directory. Neither POSIX nor Windows will replace the
    // nonempty directory if a concurrent engine/MCP process published first.
    const temp = mkdtempSync(join(dir, ".receipt-"));
    const staged = join(temp, "key");
    try {
      writeFileSync(staged, randomBytes(32), { flag: "wx", mode: 0o600, flush: true });
      renameSync(temp, store);
    } catch (error) {
      if (lstatSync(staged, { throwIfNoEntry: false })) unlinkSync(staged);
      rmdirSync(temp);
      if (!lstatSync(store, { throwIfNoEntry: false })) throw error;
    }
  }
  privatePath(store, true, 0o077);
  const path = join(store, "key");
  privatePath(path, false, 0o077);
  const fd = openSync(path, constants.O_RDONLY | constants.O_NOFOLLOW);
  try {
    const stat = fstatSync(fd);
    if (!stat.isFile() || stat.size !== 32 || stat.nlink !== 1) throw new Error("Invalid handoff key");
    const key = readFileSync(fd);
    if (key.length !== 32) throw new Error("Invalid handoff key");
    return key;
  } finally { closeSync(fd); }
}

function validTarget(host: Host, session: string, turn: string, itemId: string): boolean {
  return typeof itemId === "string" && /^[A-Za-z0-9_-]{1,256}$/.test(itemId)
    && typeof session === "string" && UUID.test(session)
    && (host === "claude" || (host === "antigravity" && itemId === "cam_view_image")
      || (host === "codex" && typeof turn === "string" && UUID.test(turn)));
}

// Only Codex supplies a turn. Claude exposes a tool_use_id, Antigravity only the tool
// name. The engine checks the native call and active turn against its in-memory grants.
function sign(key: Buffer, host: Host, session: string, turn: string, ids: string[], itemId: string, nonce: string): Buffer {
  const payload = JSON.stringify(["CAM_REF_V1", host, session, host === "codex" ? turn : null, itemId, ids, nonce]);
  return createHmac("sha256", key).update(payload).digest();
}

export function makeReceipt(root: string, host: Host, session: string, turn: string, ids: unknown, itemId: string): string | null {
  if (!isRefList(ids) || !validTarget(host, session, turn, itemId)) return null;
  try {
    const nonce = randomBytes(12).toString("hex");
    const mac = sign(receiptKey(root), host, session, turn, ids, itemId, nonce);
    return `[CAM_REF_V1 ${ids.join(",")} ${nonce} ${mac.toString("hex")}]`;
  } catch { return null; }
}

export function verifyReceipt(text: string, key: Buffer, host: Host, session: string, turn: string, itemId: string): string[] | null {
  if (typeof text !== "string" || text.length > 700 || !Buffer.isBuffer(key) || key.length !== 32 || !validTarget(host, session, turn, itemId)) return null;
  const match = MARKER.exec(text);
  if (!match) return null;
  const ids = match[1].split(",");
  if (!isRefList(ids)) return null;
  const mac = sign(key, host, session, turn, ids, itemId, match[2]);
  return timingSafeEqual(mac, Buffer.from(match[3], "hex")) ? ids : null;
}
