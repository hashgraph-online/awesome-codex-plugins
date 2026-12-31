// Unlike a panel read, review evidence can leave its originating session.
// Recheck even a cached prefix before using it, including on Windows where
// an equal-length edit can preserve every timestamp.
import { isUtf8 } from "node:buffer";
import { createHash } from "node:crypto";
import { closeSync, openSync, readSync } from "node:fs";
import { isDeepStrictEqual } from "node:util";
import { reviewReadBytes, validPng, type nativeReadBudget } from "../../core/handoff/native.ts";
import { readLines } from "../../core/jsonl.ts";
import { LruCache } from "../../core/memory.ts";
import { record, unambiguousJson } from "../protocols/json-fields.ts";
import { codexSession, isAgentMetadata } from "./session-chain.ts";
import { compactRolloutRecord, type Parsed } from "./thread-index.ts";

type Json = Record<string, any>;
type Snapshot = { size: number; digest: string; weight: number; start: number; count: number; rows: Parsed[] };
const cache = new LruCache<Snapshot>(32, item => item.weight);
const MiB = 1024 ** 2;
const png = "data:image/png;base64,";
const checked = new WeakMap<Parsed, Set<number | null>>();

// Structural validation needs the inline data once, before the ordinary
// indexer replaces it with lazy, occurrence-bound readers.
function pngParts(p: Json) {
  const parts = new Set<number | null>();
  const valid = (s: unknown) => typeof s === "string" && s.length <= 24 * MiB && validPng(s);
  if (p.type === "image_generation_call" && valid(p.result)) parts.add(null);
  const list = p.content ?? p.output;
  if (Array.isArray(list)) for (const [i, part] of list.entries()) {
    const url = part?.image_url;
    if (typeof url === "string" && url.startsWith(png) && valid(url.slice(png.length))) parts.add(i);
  }
  return parts;
}

export function reviewPng(row: Parsed, part: number | null) {
  return checked.get(row)?.has(part) === true;
}

export function check(ok: unknown): asserts ok {
  if (!ok) throw Error("unverified review session");
}

function prefix(file: string, end: number) {
  const hash = createHash("sha256");
  const fd = openSync(file, "r");
  try {
    const bytes = Buffer.allocUnsafe(Math.min(end, 256 * 1024));
    for (let pos = 0; pos < end;) {
      const n = readSync(fd, bytes, 0, Math.min(bytes.length, end - pos), pos);
      check(n > 0);
      hash.update(bytes.subarray(0, n));
      pos += n;
    }
  } finally { closeSync(fd); }
  return hash;
}

// Host events duplicate large images and tool results. Preserve only the
// independent user witness. Compaction replacements are never new inputs.
function retain(raw: Json) {
  const p = raw.payload;
  if (raw.type === "event_msg") {
    check(typeof p.type === "string");
    if (p.type === "item_completed") {
      if (p.item?.type !== "UserMessage") return false;
      check(Array.isArray(p.item.content));
      p.item = { type: p.item.type, content: p.item.content.map((part: Json) =>
        ({ type: part.type, ...(part.type === "text" ? { text: part.text } : {}) })) };
    } else if (p.type === "user_message") {
      for (const key of ["images", "local_images"]) if (p[key] != null) {
        check(Array.isArray(p[key]));
        p[key] = p[key].length;
      }
    } else if (!/^(task_started|task_complete|turn_aborted|error|entered_review_mode)$|rollback|rolled_back|interrupted|cancelled/.test(p.type)) {
      return false;
    }
  } else if (raw.type === "compacted") {
    raw.payload = {};
  } else if (raw.type === "response_item") {
    check(typeof p.type === "string" && p.type);
    // Keep the original item positions, including text-only result rows.
    // No log text is required to assign image numbers to later responses.
    if (p.type === "reasoning") raw.payload = { type: p.type };
    if (p.type === "function_call_output" || p.type === "custom_tool_call_output") {
      if (typeof p.output === "string" || (Array.isArray(p.output) &&
          p.output.every((part: Json) => part?.type === "input_text"))) p.output = [];
    }
  } else if (raw.type !== "session_meta" && raw.type !== "turn_context" && raw.type !== "token_usage_record") return false;
  return true;
}

function readPage(session: string, file: string, size: number, start: number, priorWeight: number) {
  const old = cache.get(file);
  let running = createHash("sha256");
  let snapshot: Snapshot = { size: 0, rows: [], digest: "", start, count: 0, weight: 0 };
  if (old && old.start === start && size >= old.size) {
    const prior = prefix(file, old.size);
    if (prior.copy().digest("hex") === old.digest) {
      running = prior;
      snapshot = size === old.size ? old : { ...old, rows: old.rows.slice() };
    }
  }
  check(start + snapshot.count <= 250_000 && priorWeight + snapshot.weight <= 128 * MiB);
  if (snapshot.size < size) {
    const end = readLines(file, snapshot.size, size, (line, offset) => {
      const ordinal = start + snapshot.count++;
      check(ordinal < 250_000 && line.length <= 64 * MiB && isUtf8(line));
      running.update(line).update("\n");
      const text = line.toString("utf8");
      const raw = JSON.parse(text);
      check(record(raw) && typeof raw.type === "string" && record(raw.payload) && unambiguousJson(text, raw));
      check(!("ordinal" in raw) || raw.ordinal === ordinal);
      if (raw.type === "inter_agent_communication_metadata") {
        check(isAgentMetadata(raw, session));
        return;
      }
      if (!retain(raw)) return;
      if (raw.type === "response_item" && raw.payload.type !== "reasoning" &&
          !(Array.isArray(raw.payload.output) && !raw.payload.output.length && !raw.payload.content)) {
        const valid = pngParts(raw.payload);
        const { row, weight } = compactRolloutRecord(line, offset, file, raw);
        if (valid.size) checked.set(row, valid);
        snapshot.rows.push(row);
        snapshot.weight += weight;
      } else {
        // Detach short strings that might still reference a large event.
        const lean = JSON.stringify(raw);
        snapshot.rows.push({ ...JSON.parse(lean), offset });
        snapshot.weight += Math.max(512, lean.length * 4);
      }
      check(priorWeight + snapshot.weight <= 128 * MiB);
    });
    check(end === size);
    snapshot.size = size;
    snapshot.digest = running.digest("hex");
  }
  cache.set(file, snapshot);
  return snapshot;
}

export function reviewRollout(home: string, session: string, budget: ReturnType<typeof nativeReadBudget>) {
  function checkBudget(files: number, bytes: number) {
    if (!budget.exceeded && budget.files + files <= 33 && bytes <= budget.remaining && bytes <= reviewReadBytes) return;
    budget.exceeded = true;
    throw Error("review read budget exceeded");
  }
  // Header discovery itself does I/O. Do not scan more candidates after
  // exhausting the shared resolution budget.
  checkBudget(1, 1);
  const chain = codexSession(home, session);
  const bytes = chain.pages.reduce((total, page) => total + page.end, 0);
  checkBudget(chain.pages.length, bytes);
  budget.remaining -= bytes;
  budget.files += chain.pages.length;
  const rows: Parsed[] = [];
  let count = 0, weight = 0;
  const evidence = chain.pages.map(({ file, key, end, ordinal, header }, i) => {
    const page = readPage(session, file, end, count, weight);
    count += page.count;
    weight += page.weight;
    check(ordinal === undefined || count === ordinal);
    // Only the exact continuation header consumed by the chain resolver
    // is transparent. Any later session_meta still fails turn validation.
    check(isDeepStrictEqual(page.rows[0], { ...header, offset: 0 }));
    for (let j = i ? 1 : 0; j < page.rows.length; j++) rows.push(page.rows[j]);
    return { file, key, end, digest: page.digest };
  });
  check(chain.current());
  const current = () => chain.current() && evidence.every(({ file, end, digest }) =>
    prefix(file, end).digest("hex") === digest) && chain.current();
  return { evidence, rows, current };
}
