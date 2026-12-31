// Read native evidence in bounded memory. Only the first row of a verified
// page is a header. One continuous stream preserves unfinished turns, item
// positions, ID collisions and cancellation across the cut.
import { isUtf8 } from "node:buffer";
import { closeSync, fstatSync, openSync, readSync } from "node:fs";
import { createHash, type Hash } from "node:crypto";
import { isDeepStrictEqual } from "node:util";
import { LruCache } from "../../core/memory.ts";
import { record, unambiguousJson } from "../protocols/json-fields.ts";
import { isAgentMetadata, pageStamp, type SessionPage } from "./session-chain.ts";
import { parseLine } from "./thread-index.ts";

const MiB = 1024 ** 2;
function check(ok: unknown): asserts ok {
  if (!ok) throw Error("Invalid Codex history");
}

// Keep the unfinished record in the same read buffer. Avoid repeated copies
// of large image rows. No view of this buffer survives parsing.
function* lines(page: SessionPage) {
  const fd = openSync(page.file, "r");
  try {
    check(pageStamp(fstatSync(fd, { bigint: true })) === page.key);
    let bytes = Buffer.allocUnsafe(Math.min(page.end, 256 * 1024));
    let carry = 0;
    for (let pos = 0; pos < page.end;) {
      if (carry === bytes.length) {
        const larger = Buffer.allocUnsafe(Math.min(page.end, 32 * MiB + 1, bytes.length * 2));
        check(larger.length > carry);
        bytes.copy(larger);
        bytes = larger;
      }
      const n = readSync(fd, bytes, carry, Math.min(bytes.length - carry, page.end - pos), pos);
      check(n > 0);
      pos += n;
      const chunk = bytes.subarray(0, carry + n);
      let from = 0;
      for (let i = chunk.indexOf(10, carry); i >= 0; i = chunk.indexOf(10, from)) {
        yield chunk.subarray(from, i);
        from = i + 1;
      }
      carry = chunk.length - from;
      if (from && carry) chunk.copy(bytes, 0, from);
    }
    check(!carry && pageStamp(fstatSync(fd, { bigint: true })) === page.key);
  } finally { closeSync(fd); }
}

// Pending calls and video counts never consume the content of an old message
// or result. Retain only the fields these checks use, indexed by the exact
// bytes (mtime and size alone cannot rule out an in-place edit). Never cache
// permission decisions, arguments, active actions or the media being sent.
const summaries = new LruCache<string>(2048, text => text.length * 2 + 256);
function pendingRow(line: Buffer) {
  if (line.length < 64 * 1024) return parseLine(line);
  const key = createHash("sha256").update(line).digest("hex");
  const cached = summaries.get(key);
  if (cached) return JSON.parse(cached);
  const row = parseLine(line);
  const p = row?.payload;
  if (!record(p)) return row;
  let payload;
  if (row.type === "response_item" && ["message", "reasoning", "function_call_output",
      "custom_tool_call_output", "image_generation_call"].includes(p.type)) {
    payload = { type: p.type, id: p.id, call_id: p.call_id };
  } else if (row.type === "event_msg" && p.type === "item_completed") {
    const { item, ...claims } = p;
    payload = claims;
  } else return row;
  const text = JSON.stringify({ type: row.type, ordinal: row.ordinal, payload });
  if (text.length <= 1024) summaries.set(key, text);
  return row;
}

export function* scopeHistory(pages: SessionPage[], thread: string, mode: "project" | "video" | "media" | "send", chain?: Hash) {
  // Project and video panel scans are isolated in workers. Keep the separate
  // synchronous media delivery budget, including the final pre-send check.
  const limit = mode === "project" || mode === "video" ? 2048 : 256;
  check(pages.reduce((n, p) => n + p.end, 0) <= limit * MiB);
  let count = 0;
  for (const page of pages) {
    let first = true;
    for (const line of lines(page)) {
      check(count < 100_000 && isUtf8(line));
      const row = !first && mode !== "send" ? pendingRow(line) : parseLine(line);
      check(record(row) && typeof row.type === "string" && /^[\w.:@-]{1,256}$/.test(row.type) && record(row.payload));
      check(!("ordinal" in row) || row.ordinal === count);
      count++;
      if (first) {
        check(isDeepStrictEqual(row, page.header));
        first = false;
        continue;
      }
      check(row.type !== "session_meta");
      if (row.type === "inter_agent_communication_metadata") {
        check(isAgentMetadata(row, thread) && unambiguousJson(line.toString("utf8"), row));
        continue;
      }
      if (chain && row.type === "response_item") chain.update(line).update("\n");
      yield row;
    }
    check(!first && (page.ordinal === undefined || page.ordinal === count));
  }
}
