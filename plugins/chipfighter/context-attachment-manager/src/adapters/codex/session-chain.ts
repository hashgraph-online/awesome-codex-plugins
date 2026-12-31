// Local project and handoff evidence needs one live main conversation.
// Unlike the image timeline this view never follows a fork, an archive,
// a missing page or competing continuations. No image decoding on setup.
import { isUtf8 } from "node:buffer";
import { closeSync, fstatSync, lstatSync, openSync, readSync, type BigIntStats } from "node:fs";
import { basename } from "node:path";
import { isDeepStrictEqual } from "node:util";
import { locateCodexSegments } from "../../core/handoff/location.ts";
import { record, unambiguousJson } from "../protocols/json-fields.ts";
import { isUserThread } from "./binding.ts";
import { nativeOwner } from "./native-boundary.ts";
import { SEGMENT_NAME, segmentHeads, validCut } from "./segments.ts";

type Json = Record<string, any>;
export type SessionPage = {
  id: string; file: string; key: string; identity: string; header: Json; headerBytes: number;
  size: number; end: number; ordinal?: number;
};
function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Unverified Codex session");
}

// Host bookkeeping only. It cannot start a task, authorize a child, change
// a call position or carry a tool result.
export function isAgentMetadata(row: Json, thread: string) {
  const p = row.payload;
  return row.type === "inter_agent_communication_metadata" && record(p) &&
    typeof p.trigger_turn === "boolean" && Object.keys(p).length === 1 &&
    nativeOwner(thread, row) && row.history_base == null;
}

export function pageStamp(s: BigIntStats) {
  check(s.isFile() && s.nlink === 1n && s.ino && s.size > 0n && Number.isSafeInteger(Number(s.size)));
  return [s.dev, s.ino, s.birthtimeNs, s.size, s.mtimeNs, s.ctimeNs].join(":");
}

function readPage(file: string, thread: string, remaining: number): SessionPage {
  const name = SEGMENT_NAME.exec(basename(file));
  check(name && name[1] === thread);
  const s = lstatSync(file, { bigint: true }), key = pageStamp(s), size = Number(s.size);
  const limit = Math.min(4 * 1024 ** 2, size, remaining);
  const fd = openSync(file, "r");
  try {
    check(pageStamp(fstatSync(fd, { bigint: true })) === key);
    const parts: Buffer[] = [];
    for (let offset = 0; offset < limit;) {
      const bytes = Buffer.allocUnsafe(Math.min(16 * 1024, limit - offset));
      const count = readSync(fd, bytes, 0, bytes.length, offset);
      check(count > 0);
      const part = bytes.subarray(0, count), at = part.indexOf(10);
      if (at < 0) { parts.push(part); offset += count; continue; }
      const line = Buffer.concat([...parts, part.subarray(0, at)]);
      check(isUtf8(line));
      const text = line.toString("utf8"), header = JSON.parse(text), p = header?.payload;
      check(record(header) && header.type === "session_meta" && record(p) && unambiguousJson(text, header));
      const { history_base, ...owner } = p;
      check(owner.id === thread && isUserThread(owner) && nativeOwner(thread, owner) &&
        (["cli", "vscode", "appServer", "app_server", "desktop"].includes(owner.source) ||
          (owner.source?.custom === "desktop" && Object.keys(owner.source).length === 1)));
      if (name[2]) {
        check(record(history_base) && typeof history_base.thread_id === "string" &&
          Number.isSafeInteger(history_base.end_byte_offset) && history_base.end_byte_offset > 0);
        // Older recordings only carry a byte cutoff. Modern recordings also
        // specify the absolute ordinal of this page's first row.
        if ("end_ordinal_exclusive" in history_base || "ordinal" in header) check(validCut(history_base));
      } else check(history_base == null);
      check(!("ordinal" in header) || header.ordinal === (history_base?.end_ordinal_exclusive ?? 0));
      check(pageStamp(fstatSync(fd, { bigint: true })) === key);
      return { id: name[2] ?? thread, file, size, key, header, headerBytes: line.length + 1,
        identity: [s.dev, s.ino, s.birthtimeNs].join(":"), end: size };
    }
    throw Error("Incomplete Codex session header");
  } finally { closeSync(fd); }
}

function cutPage(page: SessionPage, base: Json) {
  const end = base.end_byte_offset;
  check(end >= page.headerBytes && end <= page.size);
  const fd = openSync(page.file, "r");
  try {
    const last = Buffer.alloc(1);
    check(pageStamp(fstatSync(fd, { bigint: true })) === page.key &&
      readSync(fd, last, 0, 1, end - 1) === 1 && last[0] === 10);
  } finally { closeSync(fd); }
  page.end = end;
  page.ordinal = base.end_ordinal_exclusive;
  if (page.ordinal !== undefined) check(page.ordinal > (page.header.payload.history_base?.end_ordinal_exclusive ?? 0));
}

export function codexSession(home: string, thread: string) {
  const entries = new Map<string, SessionPage>();
  let remaining = 16 * 1024 ** 2;
  for (const file of locateCodexSegments(thread, home)) {
    const page = readPage(file, thread, remaining);
    check(!entries.has(page.id));
    remaining -= page.headerBytes;
    entries.set(page.id, page);
  }
  const root = entries.get(thread);
  check(root);
  const heads = segmentHeads([...entries.keys()], id => entries.get(id)!.header.payload.history_base?.thread_id);
  check(heads.length === 1);
  const pages: SessionPage[] = [];
  const start = root.header.payload;
  let page = entries.get(heads[0])!;
  for (;;) {
    const p = page.header.payload;
    check(p.cwd === start.cwd && p.creator_user_id === start.creator_user_id &&
      p.creator_account_id === start.creator_account_id && isDeepStrictEqual(p.source, start.source));
    pages.push(page);
    if (page === root) break;
    const base = p.history_base;
    const parent = entries.get(base.thread_id);
    check(parent && !pages.includes(parent));
    cutPage(parent, base);
    page = parent;
  }
  check(pages.length === entries.size);
  pages.reverse();
  const current = () => {
    const files = locateCodexSegments(thread, home);
    return files.length === pages.length && pages.every(p => files.includes(p.file) &&
      pageStamp(lstatSync(p.file, { bigint: true })) === p.key);
  };
  check(current());
  return { pages, current };
}
