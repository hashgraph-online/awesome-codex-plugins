// Common native evidence shared by host readers and the handoff coordinator.
import { crc32 } from "node:zlib";
import type { Upload } from "./registry.ts";
import type { Host } from "./store.ts";

export type Peer = { host: Host; session: string; turn?: string; account?: string; step?: number };
export type NativeSession = {
  project: string;
  stamp: string;
  step?: number;
  startedAt?: string;
  owner?: { user: string; account: string };
  turns: {
    id: string; promptId?: string; prompt: string; complete: boolean; uploads: Upload[]; cam?: boolean;
    at?: number; reply?: string;
    calls?: { id: string; callId: string; name: string }[];
    receipts?: { marker: string; ids: string[] }[];
  }[];
};
export type NativeTurn = NativeSession["turns"][number];
export const reviewReadBytes = 512 * 1024 ** 2;

// One budget per resolution, shared by the target and every candidate. Even a
// cache hit must rehash its bytes before the witness can be trusted.
export function nativeReadBudget(maxBytes = 64 * 1024 ** 2) {
  return { remaining: maxBytes, files: 0, exceeded: false };
}
// The timeline already decodes pixels. Additionally require canonical base64,
// a complete file, correct checksums and no extra bytes behind its terminator.
export function validPng(data: string, bytes = Buffer.from(data, "base64")) {
  if (bytes.length < 45 || bytes.toString("base64") !== data || bytes.toString("ascii", 12, 16) !== "IHDR" ||
    !bytes.subarray(-12).equals(Buffer.from("0000000049454e44ae426082", "hex"))) return false;
  for (let at = 8; at < bytes.length;) {
    if (at + 12 > bytes.length) return false;
    const end = at + 8 + bytes.readUInt32BE(at);
    if (end + 4 > bytes.length || bytes.readUInt32BE(end) !== crc32(bytes.subarray(at + 4, end))) return false;
    const type = bytes.toString("ascii", at + 4, at + 8);
    if ((type === "IEND") !== (end + 4 === bytes.length) || type === "IHDR" && at !== 8) return false;
    at = end + 4;
  }
  return true;
}
