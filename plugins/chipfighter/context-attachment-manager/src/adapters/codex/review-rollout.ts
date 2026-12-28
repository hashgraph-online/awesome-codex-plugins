// Unlike a panel read, review evidence can leave its originating session.
// Recheck even a cached prefix before using it, including on Windows where
// an equal-length edit can preserve every timestamp.
import { isUtf8 } from "node:buffer";
import { createHash } from "node:crypto";
import { closeSync, lstatSync, openSync, readSync } from "node:fs";
import { locateNativeSession } from "../../core/handoff/location.ts";
import { validPng, type nativeReadBudget } from "../../core/handoff/native.ts";
import { readLines } from "../../core/jsonl.ts";
import { LruCache } from "../../core/memory.ts";
import { record, unambiguousJson } from "../protocols/json-fields.ts";
import { compactRolloutRecord, type Parsed } from "./thread-index.ts";

type Json = Record<string, any>;
type Snapshot = { size: number; digest: string; weight: number; count: number; rows: Parsed[] };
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

function status(file: string) {
  const s = lstatSync(file, { bigint: true });
  check(s.isFile() && s.nlink === 1n && s.ino && s.size > 0n && s.size <= 512n * 1024n ** 2n);
  return { size: Number(s.size), key: [s.dev, s.ino, s.birthtimeNs, s.size, s.mtimeNs, s.ctimeNs].join(":") };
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

export function reviewRollout(home: string, session: string, budget: ReturnType<typeof nativeReadBudget>) {
  const file = locateNativeSession("codex", session, home);
  const { size, key } = status(file);
  if (budget.exceeded || budget.files >= 33 || size > budget.remaining) {
    budget.exceeded = true;
    throw Error("review read budget exceeded");
  }
  budget.remaining -= size;
  budget.files++;
  const old = cache.get(file);
  let running = createHash("sha256");
  let snapshot: Snapshot = { size: 0, rows: [], digest: "", count: 0, weight: 0 };
  if (old && size >= old.size) {
    const prior = prefix(file, old.size);
    if (prior.copy().digest("hex") === old.digest) {
      running = prior;
      snapshot = size === old.size ? old : { ...old, rows: old.rows.slice() };
    }
  }
  if (snapshot.size < size) {
    const end = readLines(file, snapshot.size, size, (line, offset) => {
      check(++snapshot.count <= 250_000 && line.length <= 64 * MiB && isUtf8(line));
      running.update(line).update("\n");
      const text = line.toString("utf8");
      const raw = JSON.parse(text);
      check(record(raw) && typeof raw.type === "string" && record(raw.payload) && unambiguousJson(text, raw));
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
      check(snapshot.weight <= 128 * MiB);
    });
    check(end === size);
    snapshot.size = size;
    snapshot.digest = running.digest("hex");
  }
  check(status(file).key === key);
  cache.set(file, snapshot);
  const { digest, rows } = snapshot;
  const current = () => locateNativeSession("codex", session, home) === file && status(file).key === key &&
    prefix(file, size).digest("hex") === digest && status(file).key === key;
  return { file, key, digest, rows, current };
}
