// Purpose: P2 — the image timeline of one thread, read from its rollout (read-only): every image occurrence in
// history order with a stable id (IMG-001…), turn number, name, size and content hashes. The CLI and the proxy both
// derive it from the same files, so they agree on ids without sharing state.
// v0.1-11 — a panel read on a new process used to walk every rollout folder on each call and decode every PNG for its
// pixel fingerprint (1.2 s for 12 screenshots). Now the tree is walked in full once a minute and only the folders of
// today and yesterday in between; fingerprints can be shared between processes through a cache folder. Rollouts
// Codex compressed after a week without activity (.jsonl.zst) are read as well.
// v0.1-10 — the first line of recent rollouts, so a panel opened on a new chat can find the thread that started there.
// v0.1-12 — archived tasks (<CODEX_HOME>/archived_sessions) are looked up too: a fork's history may start in a page of
// a task the user has archived since. v0.1-13 — if that page is gone for good (its task deleted), the rest is read and
// the gap reported, instead of failing.
// v0.3 — an image the model fetched with our tool (cam_view_image) is kept apart as a copy of the original: no id.
// v0.8 — what the model noted about the images in record lines at the end of its replies (notes.ts), by image id.
// 0.11.2 — and what it had noted by Codex's latest compaction, for the placeholders and the list of the images from
// before it: they stay as they are until the next compaction, so the prompt cache reads past them.
// Input: the sessions directory and a thread id. Output: ThreadIndex (in memory; files are parsed incrementally).

import { AsyncLocalStorage } from "node:async_hooks";
import { ActiveRollout } from "./active-rollout.ts";
import { changesReaderTools } from "./history-readers.ts";
import { isAscii, isUtf8 } from "node:buffer";
import { createHash, randomUUID, type Hash } from "node:crypto";
import { closeSync, existsSync, lstatSync, openSync, readdirSync, readFileSync, readSync, statSync } from "node:fs";
import { basename, dirname, join, relative, toNamespacedPath } from "node:path";
import { isMainThread } from "node:worker_threads";
import { zstdDecompressSync } from "node:zlib";
import { sqliteHome } from "./codexconfig.ts";
import { SEGMENT_NAME, segmentHeads, validCut } from "./segments.ts";
import { inferRecalled } from "./recalled.ts";
import { notePanelFields, panelCompactionKeys, panelRecord } from "./panel-record.ts";
import { PanelCache, PanelCacheMiss, panelKeyDigest, restoredPicture, type PanelSlice } from "./panel-cache.ts";
import { nativeVideoImageKeys } from "./video-native.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { record as jsonObject, matchesMemberCount, unambiguousJson } from "../protocols/json-fields.ts";
import { readLines, readRecord } from "../../core/jsonl.ts";
import { imageDigest, rememberImageDigest, validImageBase64 } from "../../core/images.ts";
import { CACHE_BUDGET_BYTES, LruCache } from "../../core/memory.ts";
import { addNotes, copyNotes, type Notes } from "../../core/notes.ts";
import { pixelHashOfData } from "../../core/pixels.ts";
import { smallPng } from "../../core/png.ts";
import type { FetchedCopy, IndexedImage as SessionImage, SessionIndex } from "../../core/session.ts";

type Json = Record<string, any>;
// v0.11: the shape of the index and awaitingLine are the core's (core/session.ts); a Codex image also carries where it
// sits in its item (ImageRef).
export type IndexedImage = ImageRef & SessionImage;
// compaction (0.11.2): Codex's latest compaction: how many items of the history came before it, and the notes as they
// stood then.
type CodexCopy = FetchedCopy & { compacted?: boolean; item?: number; alias?: string };
export type ThreadIndex = Omit<SessionIndex<IndexedImage>, "copies"> & {
  inheritedHistory?: true;
  conflictingImageTurn?: true;
  copies: Map<string, CodexCopy>;
  // Legacy flat tool frames keep their original panel IDs and manual marks.
  // They are not independently recoverable screenshots.
  nativeVideoKeys?: ReadonlySet<string>;
  aliases?: Map<string, IndexedImage>;
  compaction?: {
    before: number; notes: Map<string, Notes>; marker?: Json; replacement?: Json[]; summaries?: Set<number>;
    lastAction?: number;
  };
  // Revocation anywhere in this turn also bars reads on a retry of its prefix.
  readerDisabled?: boolean;
  readerToolsChanged?: boolean;
  requestAmbiguous?: boolean;
  // Only a matched MCP invocation has a known action and a trustworthy
  // start for consecutive reads. The invocation itself stays out of items.
  fetch?: { turn: string; start: number; item: Json };
  requestTurn?: { start: number; disabled: string[] | null; compactions?: number[]; compactionThrough?: number };
  // Original item positions of earlier turns still visible after the last
  // compaction. Only used to reproduce the wording of earlier placeholders.
  earlierTurns?: Map<number, { id: string; start: number; end: number }>;
};
export type Parsed = { offset: number; type: string; payload: Json; timestamp: string | null };
type FileStamp = { ino: number; size: number; mtimeMs: number; ctimeMs: number };
export type ForkWitness = { file: string; stamp: FileStamp }[];
export type ForkWork = { scanned: number; rechecked: number; scanMs: number; verifyMs: number; openMs: number; workerMs: number };
export type ForkObservation = { work?: ForkWork; witness?: ForkWitness; compactedReplay?: true };
type FileCache = FileStamp & {
  scannedTo?: number; parsedTo: number; firstInvalid?: number; weight: number; records: Parsed[];
  header?: Buffer; boundary?: Buffer;
  socketDigest?: string;
};
const sameFile = (a: FileStamp, b: FileStamp) =>
  a.ino === b.ino && a.size === b.size && a.mtimeMs === b.mtimeMs && a.ctimeMs === b.ctimeMs;

const files = new LruCache<FileCache>(128, (cache) => cache.weight);
const prefixBudget = CACHE_BUDGET_BYTES * 3 / 4;

// Input parsing, image selection and audio alignment may all need the same
// page, even if it didn't fit in the LRU. Share only the parsed file, never
// the chosen head, inherited range or result of strict verification.
type RequestHistory = {
  pages?: Map<string, FileCache | WeakRef<FileCache>>; bytes: number; active?: ActiveRollout;
  reopen?: { file: string; stamp: FileStamp };
  fork?: ForkObservation;
};
const requests = new AsyncLocalStorage<RequestHistory>();

export function withHistoryCache<T>(run: () => T, active?: ActiveRollout, fork?: ForkObservation): T {
  const request: RequestHistory = { pages: new Map(), bytes: 0, active, fork };
  let pending = false;
  try {
    const result = requests.run(request, run);
    if (result instanceof Promise) {
      pending = true;
      return result.finally(() => { delete request.pages; }) as T;
    }
    return result;
  } finally {
    // Descendant timers can outlive the request.
    if (!pending) delete request.pages;
  }
}

// A display-only hint for the proxy's child list. Do not open another
// file just to produce it and never use this for permissions or routing.
export function knownStandaloneForStats(thread: string) {
  const pages = requests.getStore()?.pages;
  if (pages?.size !== 1) return false;
  const [value] = pages.values();
  const page = value instanceof WeakRef ? value.deref() : value;
  return page?.firstInvalid == null && standalone(page?.records[0], thread);
}

// A saved direct fork has its own rollout. A side chat has none, and a
// fresh subagent has no inherited cut. Only skip panel discovery when the
// worker already saw the actual child header, never on a client hint alone.
export function knownForkForStats(thread: string, parent: string) {
  const pages = requests.getStore()?.pages;
  if (!pages || parent === thread) return false;
  for (const value of pages.values()) {
    const page = value instanceof WeakRef ? value.deref() : value;
    const first = page?.records[0], p = first?.payload;
    if (first?.type === "session_meta" && !first.offset && page?.firstInvalid == null &&
        p?.id === thread && p.forked_from_id === parent && p.history_base && validCut(p.history_base) &&
        ["cli","vscode"].includes(p.source) && !p.parent_thread_id && !p.subagent_kind) return true;
  }
  return false;
}

function standalone(first: Parsed | undefined, thread: string) {
  if (!first || first.type !== "session_meta" || first.offset !== 0) return false;
  const meta = first.payload;
  return meta.id === thread && ["cli","vscode"].includes(meta.source) &&
    !meta.parent_thread_id && !meta.forked_from_id && !meta.history_base;
}

// Retry only the failed local read. A missing path already has its own
// throttled rediscovery, and malformed or changed evidence is final.
function interrupted(error: unknown) {
  const code = (error as NodeJS.ErrnoException)?.code;
  return code === "EBUSY" || code === "EAGAIN" || code === "EINTR" || code === "ESTALE" || code === "EIO";
}

export function retryRead<T>(read: () => T): T {
  try { return read(); }
  catch (error) {
    if (!interrupted(error)) throw error;
    return read();
  }
}

function walk(directory: string): string[] {
  let entries;
  try { entries = retryRead(() => readdirSync(directory, { withFileTypes: true })); }
  catch (error) {
    // An incomplete walk could hide a competing segment for a whole minute.
    if (interrupted(error)) throw error;
    return [];
  }
  return entries.flatMap((entry) => {
    const full = join(directory, entry.name);
    return entry.isDirectory() ? walk(full) : entry.isFile() ? [full] : [];
  });
}

// Index media while its bytes are available. A later explicit fetch reads just the owning line of a plain rollout.
const indexedPixels = new WeakMap<object, string | null>();
// A verified fetch also rereads small inline media. Keep their source out of the
// serialized item and record the offset in the decompressed byte stream.
type Source = {
  file: string; offset: number; length: number;
  audioDigest?: string;
  audioLoaders?: Map<number, () => string>;
};
const sources = new WeakMap<object, Source>();
const contextProofs = new WeakMap<object, { source: Source; digest: string }>();
const deferredImageUrls = new WeakMap<object, (matchingInput?: boolean) => string>();
const panelKept = new WeakMap<Parsed, string[]>();
const hashedPanelKeys = new WeakSet<Parsed>();
const panelOrigins = new WeakMap<object, string>();
const stalePanels = new Set<string>();

// An edit followed by growth can look like an append at both boundaries.
// If the original no longer matches, never serve the old bytes or keep trying
// that page's stale preview offsets. The next panel read rebuilds it.
export function invalidatePanelImage(item: object) {
  const file = panelOrigins.get(item);
  if (!file) return;
  files.delete("panel\0" + file);
  if (stalePanels.size >= 128) stalePanels.delete(stalePanels.values().next().value!);
  stalePanels.add(file);
}

function audioParts(item: Json): Json[] | undefined {
  if (Array.isArray(item.output)) return item.output;
  if (item.type === "message" && item.role === "user" && Array.isArray(item.content)) return item.content;
}

// A single non-Latin character can make a JSON source containing many MB
// of base64 a two-byte V8 string. Separate long, unescaped ASCII values
// before decoding that source. Leave every delimiter and all keys intact.
export function parseLine(line: Buffer): Json {
  return parseFields(line);
}

// The index consumes these slices synchronously. Other callers receive
// ordinary JSON values, including escaped strings and non-ASCII tool text.
function parseFields(line: Buffer, binary?: Map<string, Buffer>): Json {
  const large = 64 * 1024;
  if (line.length < large || (!binary && isAscii(line))) return JSON.parse(line.toString("utf8"));
  const chunks: Buffer[] = [];
  const values = new Map<string, Buffer>();
  let from = 0, previous = 0;
  for (let start = line.indexOf(34); start >= 0; start = line.indexOf(34, previous)) {
    let end = start;
    for (;;) {
      end = line.indexOf(34, end + 1);
      if (end < 0) throw new Error("incomplete JSON string");
      let i = end;
      while (line[i - 1] === 92) i--;
      if ((end - i) % 2 === 0) break;
    }
    previous = end + 1;
    if (end - start <= large) continue;
    let next = previous;
    while ([9, 10, 13, 32].includes(line[next])) next++;
    if (line[next] === 58) continue;
    const bytes = line.subarray(start + 1, end);
    if (!plainField(bytes)) continue;
    const key = randomUUID();
    values.set(key, bytes);
    chunks.push(line.subarray(from, start + 1), Buffer.from(key));
    from = end;
  }
  if (from === 0) return JSON.parse(line.toString("utf8"));
  chunks.push(line.subarray(from));
  return JSON.parse(Buffer.concat(chunks).toString("utf8"), (key, v) => {
    const view = typeof v === "string" && v.length === 36 ? values.get(v) : undefined;
    if (!view) return v;
    if (binary && (key === "image_url" || key === "audio_url" || key === "result" || key === "encrypted_content")) {
      if (key === "image_url" && !/^data:[^;,]+;base64,/.test(view.subarray(0, 512).toString("latin1")))
        return view.toString("latin1");
      binary.set(v, view);
      return v;
    }
    return view.toString("latin1");
  });
}

// Reject control codes before substituting a value. For an ASCII word
// any byte below 0x20 sets a high bit on subtraction. Quotes are already
// delimited and escapes always go through JSON.parse.
function plainField(bytes: Buffer) {
  if (!isAscii(bytes) || bytes.includes(92)) return false;
  let i = 0;
  for (; (bytes.byteOffset + i) % 4; i++) if (bytes[i] < 32) return false;
  const words = new Uint32Array(bytes.buffer, bytes.byteOffset + i, (bytes.length-i) >>> 2);
  for (let n = 0; n < words.length; n++) if ((words[n] - 0x20202020) & 0x80808080) return false;
  for (i += words.length * 4; i < bytes.length; i++) if (bytes[i] < 32) return false;
  return true;
}

// Cap dense JSON before JSON.parse can turn even one line into millions
// of objects. A long media string costs no extra structural units. This
// is a resource bound only; the normal strict JSON checks still follow.
function forkStructure(text: string) {
  const tokens = /["[\]{},:]/g;
  let members = 0, depth = 0, units = 0;
  for (let hit = tokens.exec(text); hit; hit = tokens.exec(text)) {
    const token = hit[0];
    if (token === '"') {
      // Use native substring search to skip large media. JSON.parse below
      // still validates every character and escape in the original text.
      let end = hit.index;
      for (;;) {
        end = text.indexOf('"', end + 1);
        if (end < 0) throw Error("invalid fork record");
        let i = end;
        while (text[i - 1] === "\\") i--;
        if ((end - i) % 2 === 0) break;
      }
      tokens.lastIndex = end + 1;
      continue;
    }
    if (token === "{" || token === "[") depth++;
    if (token === "}" || token === "]") depth--;
    if (token === ":") members++;
    if (++units > 65_536 || depth > 128) throw Error("complex fork record");
  }
  return { members, weight: units * 32 };
}

const FORK_ROW_BYTES = 16 * 1024 ** 2;
const FORK_COMPACTION_BYTES = 48 * 1024 ** 2;

type RowCache = Pick<FileCache, "weight" | "records" | "firstInvalid">;
function parseRecord(line: Buffer, offset: number, file: string, cache: RowCache, parsed?: Json,
  mode: boolean | "worker" | "panel" = false, capture?: PanelCache, slice?: PanelSlice): void {
  const panel = mode === "panel";
  if (panel && slice?.event) {
    cache.records.push({ offset, type: "event_msg", payload: {}, timestamp: null });
    cache.weight += 512;
    return;
  }
  if (panel && slice?.kept) {
    const marker = { offset, type: "compacted", payload: { replacement_history: [] }, timestamp: null };
    panelKept.set(marker, slice.kept);
    hashedPanelKeys.add(marker);
    cache.records.push(marker);
    cache.weight += 512 + 272 * slice.kept.length;
    return;
  }
  const socket = panel ? false : mode;
  const compactAll = parsed !== undefined;
  // A compaction can repeat many large ASCII media strings alongside
  // non-ASCII text. Count ASCII delimiters in a one-byte view and let
  // parseLine separate those values before decoding the UTF-8 source.
  const large = socket === "worker" && line.length > FORK_ROW_BYTES;
  const binary = !compactAll && line.length >= 64 * 1024 ? new Map<string, Buffer>() : undefined;
  const text = socket === "worker" && !binary ? line.toString("utf8") : undefined;
  const structure = socket === "worker" ? forkStructure(text ?? line.toString("latin1")) : undefined;
  let record: Json;
  try { record = parsed ?? (text === undefined ? parseFields(line, binary) : JSON.parse(text)); }
  catch { cache.firstInvalid ??= offset; return; }
  if (socket) {
    if (!jsonObject(record) || !jsonObject(record.payload) ||
        !(structure ? matchesMemberCount(record, structure.members) : unambiguousJson(line.toString("utf8"), record)) ||
        (offset === 0) !== (record.type === "session_meta")) throw Error("invalid fork record");
    if (large && (record.type !== "compacted" || !Array.isArray(record.payload.replacement_history)))
      throw Error("long fork record");
    const base = offset ? baseOf(cache.records[0]) : record.payload.history_base;
    if ("ordinal" in record && record.ordinal !== (base ? base.end_ordinal_exclusive : 0) + cache.records.length)
      throw Error("conflicting fork ordinal");
  }
  // The panel may skip a damaged line. A subsequent fetch from that same cache
  // must know about the gap, but a fork ending before the damage is unaffected.
  if (!record || typeof record !== "object") { cache.firstInvalid ??= offset; return; }
  if (!isUtf8(line) || typeof record.type !== "string" || !record.type ||
    (record.type === "response_item" && (!record.payload?.type || typeof record.payload.type !== "string"))) {
    cache.firstInvalid ??= offset;
  }
  // Project only for the dedicated panel cache. The general reader, handoff
  // and all verification paths keep their own rows.
  if (capture && binary) notePanelFields(capture, record, line, offset, binary, panel);
  if (panel) {
    if (record.type === "compacted" && Array.isArray(record.payload?.replacement_history)) {
      // Keep each marker, since a fork can end before a later compaction.
      const marker = { offset, type: "compacted", payload: { replacement_history: [] }, timestamp: null };
      const keys = panelCompactionKeys(record.payload.replacement_history, binary);
      if (binary) capture?.finishLine(line, offset, keys);
      const serialized = JSON.stringify(keys);
      panelKept.set(marker, JSON.parse(serialized));
      cache.records.push(marker);
      cache.weight += 512 + serialized.length * 4;
      return;
    }
    record = panelRecord(record);
  }
  // The worker transport index consumes these events' positions and kinds.
  // scanPage still hashes every original byte, including these rows.
  if (structure && !large && (record.type === "token_usage_record" || (record.type === "event_msg" &&
      (record.payload.type === "item_completed" || record.payload.type === "token_count"))) &&
      (record.timestamp == null || (typeof record.timestamp === "string" && record.timestamp.length <= 128))) {
    const payload = record.type === "event_msg" ? { type: record.payload.type } : {};
    // Detach even short strings from the original JSON. Charge structural
    // work on discarded nodes as well, to bound a chain of dense events.
    cache.records.push(JSON.parse(JSON.stringify({ offset, type: record.type, payload, timestamp: record.timestamp ?? null })));
    cache.weight += 512 + structure.weight / 4;
    return;
  }
  if (structure) cache.weight += structure.weight;
  let retained = line.length;
  let longTextBytes = 0;
  let replacementMedia = 0;
  let strings = 0;
  let hasAudio = false;
  const source: Source = { file, offset, length: slice?.length ?? line.length };
  if (!panel && !compactAll && record.type === "turn_context" && record.payload && typeof record.payload === "object")
    contextProofs.set(record.payload, { source, digest:createHash("sha256").update(line).update("\n").digest("hex") });
  if (compactAll && (!record.payload || typeof record.payload !== "object")) throw new Error("missing rollout payload");
  if ((panel || compactAll || line.length >= 4096) && record.payload && typeof record.payload === "object") {
    const deferred: { path: string[]; digest?: ReturnType<typeof imageDigest>; pixels?: string | null; check?: boolean }[] = [];
    function visit(value: Json, path: string[]): void {
      for (const [key, child] of Object.entries(value)) {
        if (child && typeof child === "object") { visit(child, [...path, key]); continue; }
        if (typeof child !== "string") continue;
        const bytes = child.length === 36 ? binary?.get(child) : undefined;
        if (capture && bytes && record.type === "response_item" && key === "audio_url") capture.skip(line, bytes);
        // The panel keeps positions and types for native video grouping.
        // It never reads audio. Defer even small images to verify a preview
        // against its own original record on every grid read.
        if (panel && key === "audio_url") { value[key] = ""; continue; }
        if (!bytes && !compactAll && child.length < 4096 &&
            !(panel && (key === "image_url" || (key === "result" && child)))) continue;
        const head = bytes ? bytes.subarray(0, 512).toString("latin1") : child;
        const inline = key === "image_url" && (value.type === "input_image" || value.type === "output_image")
          ? /^data:([^;,]+);base64,/.exec(head) : null;
        if (socket === "worker" && inline && inline[1].length > 256) throw Error("invalid fork media type");
        const audio = key === "audio_url" && value.type === "input_audio" && /^data:audio\//i.test(head);
        const generated = key === "result" && value.type === "image_generation_call";
        // Events can repeat entire tool logs or media under different keys.
        // Opaque reasoning isn't used to align requests (compaction markers are).
        const check = !panel && !compactAll && (record.type === "event_msg" ||
          (record.type === "response_item" && value.type === "reasoning" && key === "encrypted_content"));
        if (!inline && !audio && !generated && !check && !(record.type === "event_msg" && path.includes("images"))) {
          // Long text occupies one or two bytes per code unit. Reserve the
          // higher object estimate for structure, keys and short strings.
          if (!compactAll) {
            if (bytes) value[key] = bytes.toString("latin1");
            const length = bytes?.length ?? Buffer.byteLength(child);
            retained -= length;
            if (panel) longTextBytes += length;
            strings += bytes ? bytes.length + 128 : child.length * (/[^\x00-\xff]/.test(child) ? 2 : 1) + 128;
          }
          continue;
        }
        if (audio) hasAudio = true;
        const data = bytes ? bytes.subarray(inline?.[0].length ?? 0) : inline ? child.slice(inline[0].length) : child;
        const mime = inline?.[1] ?? "image/png";
        const cached = panel && (inline || generated) ? restoredPicture(slice, child) : undefined;
        const digest = cached ? { contentId: cached.image[0], mime, base64Chars: cached.bytes - (inline?.[0].length ?? 0),
          width: cached.image[2], height: cached.image[3] } : (inline || generated) && !check ?
          imageDigest(value, data, socket === "worker" ? JSON.parse(JSON.stringify(mime)) : mime) : undefined;
        const pixels = cached ? cached.image[1] : digest ? pixelHashOfData(digest, typeof data === "string" ? data :
          () => Buffer.from(data.toString("latin1"), "base64"), socket === "worker" ? 12_000_000 : undefined) : null;
        if (capture && bytes && digest && record.type === "response_item") capture.skip(line, bytes, digest, pixels);
        deferred.push({ path: [...path, key], digest, pixels, check });
        const released = compactAll ? child.length : (bytes?.length ?? Buffer.byteLength(child)) - 128;
        retained -= released;
        if (large && path[0] === "replacement_history") replacementMedia += released;
        value[key] = "";
      }
    }
    visit(record.payload, []);
    // Only deferred media may exceed the ordinary per-row allowance.
    // Check before detaching the retained fields with a JSON round trip.
    if (large && line.length - replacementMedia > FORK_ROW_BYTES) throw Error("long fork record");
    if (deferred.length || panel) {
      // Detach short parsed strings that V8 may represent as slices of a large JSON source.
      const serialized = JSON.stringify(record);
      if (panel) {
        // Charge only the retained projection and the deferred locators.
        // Measuring after installing the getters would fetch every original.
        retained = Buffer.byteLength(serialized) - longTextBytes + deferred.length * 192;
      }
      record = JSON.parse(serialized);
      if (panel && deferred.length) panelOrigins.set(record.payload, file);
      const proof = deferred.some(d => d.check) ? createHash("sha256").update(line).update("\n").digest("hex") : undefined;
      for (const { path, digest, pixels, check } of deferred) {
        let owner = record.payload;
        for (const step of path.slice(0, -1)) owner = owner[step];
        if (digest) { rememberImageDigest(owner, digest); indexedPixels.set(owner, pixels ?? null); }
        const loader = loadField(source, path, digest?.contentId, check ? proof : undefined);
        if (path.at(-1) === "image_url") deferredImageUrls.set(owner, loader);
        if (path.at(-1) === "audio_url" && path.length === 3 && record.type === "response_item" &&
            (path[0] === "output" || path[0] === "content")) {
          (source.audioLoaders ??= new Map()).set(Number(path[1]), loader);
        }
        Object.defineProperty(owner, path.at(-1)!, { enumerable: true, get: loader });
      }
    }
  }
  // Bind even small, non-deferred clips to the complete original line.
  if (!panel && record.type === "response_item" && record.payload && typeof record.payload === "object") {
    hasAudio ||= audioParts(record.payload)?.some(part => part?.type === "input_audio") ?? false;
    sources.set(record.payload, source);
  }
  if (hasAudio && cache.firstInvalid === undefined) {
    source.audioDigest = createHash("sha256").update(line).update("\n").digest("hex");
  }
  cache.weight += Math.max(128, retained) * 4 + strings;
  cache.records.push({ offset, type: record.type, payload: record.payload ?? {}, timestamp: record.timestamp ?? null });
}

// Cross-host validation owns the file and byte range. Reuse the same deferred
// image references, including for small uploads, without following parent pages.
export function compactRolloutRecord(line: Buffer, offset: number, file: string, parsed: Json) {
  const cache: RowCache = { weight: 0, records: [] };
  parseRecord(line, offset, file, cache, parsed);
  if (cache.firstInvalid !== undefined) throw new Error("invalid rollout record");
  return { row: cache.records[0], weight: cache.weight };
}

// A multi-image fetch from one archived page can share its decompression. The weak reference lets GC reclaim it.
let lastArchive: { file: string; stamp: FileStamp; digest: string; data: WeakRef<Buffer> } | undefined;
function archiveData(file: string, verifyBytes = false): Buffer {
  const stamp = statSync(file);
  if (!verifyBytes && lastArchive?.file === file && sameFile(lastArchive.stamp, stamp)) {
    const data = lastArchive.data.deref();
    if (data) return data;
  }
  const bytes = readFileSync(file);
  const digest = createHash("sha256").update(bytes).digest("hex");
  const prior = lastArchive?.file === file && lastArchive.digest === digest ? lastArchive.data.deref() : undefined;
  const data = prior ?? zstdDecompressSync(bytes);
  lastArchive = { file, stamp, digest, data: new WeakRef(data) };
  return data;
}

function readAt(file: string, offset: number, length: number): Json {
  return retryRead(() => file.endsWith(".zst")
    ? parseLine(archiveData(file).subarray(offset, offset + length))
    : readRecord(file, offset, length, parseLine));
}

function loadField(source: Source, path: string[], contentId?: string, proof?: string) {
  return (matchingInput = false) => {
    const { file, offset, length } = source;
    const plain = file.replace(/\.zst$/, "");
    const current = existing(plain);
    if (!current) throw missing(plain);
    const expected = proof ?? (path.at(-1) === "audio_url" ? source.audioDigest : undefined);
    // Only the streaming request reader may resolve the exact digest of
    // a URL already supplied by the client from the active read handle.
    // Ordinary accessors and explicit retrieval keep their own fresh open.
    const record = expected ? checkedRecord(current, source, expected) :
      matchingInput && contentId && !current.endsWith(".zst")
        ? checkedRow(current,source,false,{},true).raw! : readAt(current, offset, length);
    let value = record.payload;
    for (const step of path) value = value[step];
    if (contentId) {
      const data = path.at(-1) === "image_url" ? value.slice(value.indexOf(",") + 1) : value;
      if (createHash("sha256").update(data).digest("hex") !== contentId) throw new Error("rollout image changed");
    }
    return value;
  };
}

const missing = (plain: string) => Object.assign(new Error(`rollout missing: ${basename(plain)}`), { code: "ENOENT" });

// A rollout is kept under its plain name; Codex may have compressed it (.jsonl.zst), or turned a compressed one back
// into plain text to append to it.
function existing(plain: string): string | null {
  return existsSync(plain) ? plain : existsSync(`${plain}.zst`) ? `${plain}.zst` : null;
}

// Codex appends to the active file. Sample the header and last complete line
// before extending it in case the same inode was truncated and regrew.
// Individual fetches still verify the original bytes independently.
function sameBoundary(file: string | number, cache: FileCache) {
  const { header, boundary: tail } = cache;
  if (!tail) return cache.parsedTo === 0;
  const fd = typeof file === "number" ? file : openSync(file, "r");
  try {
    const matches = (part: Buffer, offset: number) => {
      const bytes = Buffer.allocUnsafe(part.length);
      return readSync(fd, bytes, 0, bytes.length, offset) === bytes.length && bytes.equals(part);
    };
    return (!header || matches(header, 0)) && matches(tail, cache.parsedTo - tail.length);
  } finally { if (typeof file !== "number") closeSync(fd); }
}

function records(plain: string, until = Infinity): FileCache {
  return retryRead(() => scanPage(plain, until));
}

// A worker may walk several pages. Check the limit as chunks arrive,
// including an unterminated tail, before joining or decoding any record.
function readForkLines(file: string | number, start: number, end: number, visit: (line: Buffer, offset: number) => void, work?: ForkWork) {
  const started = performance.now();
  const fd = typeof file === "number" ? file : openSync(file, "r");
  if (work) work.openMs += performance.now() - started;
  try {
    let offset = start;
    const parts: Buffer[] = [];
    let limit = FORK_ROW_BYTES;
    function checkLength(length: number) {
      if (length <= limit) return;
      // The type hint may straddle chunks. It only permits buffering;
      // parseRecord still checks the actual row and all duplicate keys.
      if (length > FORK_COMPACTION_BYTES ||
          !/"type"\s*:\s*"compacted"/.test(Buffer.concat(parts, 4096).toString("latin1")))
        throw Error("long fork record");
      limit = FORK_COMPACTION_BYTES;
    }
    for (let position = start; position < end;) {
      const buf = Buffer.allocUnsafe(Math.min(end - position, 256 * 1024));
      const count = readSync(fd, buf, 0, buf.length, position);
      if (!count) throw Error("short fork page");
      const chunk = buf.subarray(0, count);
      let from = 0;
      for (let nl = chunk.indexOf(10); nl >= 0; nl = chunk.indexOf(10, from)) {
        checkLength(position + nl - offset);
        const last = chunk.subarray(from, nl);
        visit(parts.length ? Buffer.concat([...parts, last]) : last, offset);
        parts.length = 0;
        limit = FORK_ROW_BYTES;
        from = nl + 1;
        offset = position + from;
      }
      position += count;
      checkLength(position - offset);
      if (from < count) parts.push(chunk.subarray(from));
    }
    return offset;
  } finally { if (typeof file !== "number") closeSync(fd); }
}

type SocketScan = { stamp: FileStamp; remaining: number; weightLimit?: number; child:boolean };
function scanPage(plain: string, until: number, mode?: SocketScan | "panel", disk?: { root: string; fresh?: boolean }): FileCache {
  const panel = mode === "panel";
  const socket = panel ? undefined : mode;
  const file = existing(plain);
  if (!file) throw missing(plain);
  const stat = statSync(file);
  if (socket && (file !== plain || !sameFile(socket.stamp, stat))) throw Error("fork changed");
  const request = panel ? undefined : requests.getStore();
  // The normal reader can advance concurrently, including beyond a
  // parent's cut. Share one eviction budget but never mix proof domains.
  const weightLimit = socket?.weightLimit;
  const worker = weightLimit !== undefined;
  const cacheKey = panel ? "panel\0" + file : worker ? "worker-fork\0" + file : socket ? "fork\0" + file : file;
  const local = request?.pages?.get(cacheKey);
  let cache = (local instanceof WeakRef ? local.deref() : local) ?? files.get(cacheKey);
  const compressed = file.endsWith(".zst");
  // Opening a large active file again on the first append can dominate
  // parsing. Keep its existing read-only handle from the first scan.
  let source = request?.pages && request.active && until === Infinity && !compressed &&
    (cache ? stat.ino === cache.ino && stat.size > cache.size : stat.size >= 4 * 1024 ** 2)
    ? request.active.borrow(file,stat) ?? file : file;
  // A cache hit needs no file descriptor. If a later omission check or
  // header read actually needs bytes, it may replace an expired lease on
  // this one standalone, active page. Never infer that from a path alone.
  if (request?.pages && request.active && !socket && !compressed && until === Infinity &&
      stat.size >= 4 * 1024 ** 2 && cache && sameFile(cache, stat) && cache.parsedTo === stat.size &&
      cache.firstInvalid === undefined && /[\\/]sessions[\\/]/.test(file) && !/[\\/]archived_sessions[\\/]/.test(file)) {
    const first = cache.records[0], name = SEGMENT_NAME.exec(basename(file));
    if (name && !name[2] && standalone(first, name[1]) && first.payload.subagent_kind == null &&
        (first.payload.thread_source == null || first.payload.thread_source === "user") &&
        (first.payload.agent_name == null || first.payload.agent_name === "/root"))
      request.reopen = { file, stamp: stat };
  }
  let hash: Hash | undefined;
  if (socket) {
    // A permissively parsed page cannot become a transport proof. On
    // growth, two boundary samples cannot rule out an edited turn_context.
    if (!cache?.socketDigest || cache.ino !== stat.ino || cache.parsedTo > until) cache = undefined;
    if (cache && cache.records.length > socket.remaining) throw Error("too many fork records");
    if (cache && worker && cache.weight > weightLimit) throw Error("large fork index");
    if (cache && sameFile(cache, stat) && cache.parsedTo === until) return cache;
    // Never borrow an ancestor's descriptor. On the growing child use
    // the same revalidated fd for both the old-prefix hash and the tail.
    const work = request?.fork?.work;
    if (worker && socket.child && request?.pages && request.active && until === stat.size) {
      const started = performance.now();
      source = request.active.borrow(file,stat) ?? file;
      if (work) work.openMs += performance.now() - started;
    }
    if (cache && stat.size > cache.size) {
      const started = performance.now();
      hash = forkPrefix(source, cache);
      if (work) {
        work.rechecked += cache.parsedTo;
        work.verifyMs += performance.now() - started;
      }
      if (worker && !hash) {
        files.delete(cacheKey);
        request?.pages?.delete(cacheKey);
        throw Error("fork prefix changed");
      }
      if (hash && cache.parsedTo === until) {
        // A parent grew outside the fork. Keep its proven visible prefix.
        Object.assign(cache, { size: stat.size, mtimeMs: stat.mtimeMs, ctimeMs: stat.ctimeMs });
        return cache;
      }
    }
    if (!hash) { cache = undefined; hash = createHash("sha256"); }
  }
  if (!cache || (!socket && !sameFile(cache, stat) &&
      (cache.ino !== stat.ino || compressed || stat.size <= cache.size || !sameBoundary(source, cache)))) {
    cache = { ino: stat.ino, size: 0, mtimeMs: 0, ctimeMs: 0, parsedTo: 0, weight: 0, records: [] };
  }
  // Index only complete lines through the inherited boundary. A later read of
  // the same file may extend that prefix or ask for the whole active segment.
  const end = compressed ? until : Math.min(stat.size, until);
  if (cache.parsedTo < end && (cache.scannedTo ?? 0) < end) {
    // Publish only after a successful scan. Keep a complete prefix if a
    // single file would otherwise evict itself on every small append.
    const next: FileCache = { ...cache, records: cache.records.slice(), socketDigest: undefined,
      size: stat.size, mtimeMs: stat.mtimeMs, ctimeMs: stat.ctimeMs };
    let prefix: FileCache | undefined;
    let capture: PanelCache | undefined;
    const visit = (line: Buffer, offset: number, slice?: PanelSlice) => {
      const { weight, firstInvalid } = next;
      const count = next.records.length;
      if (socket && count >= socket.remaining) throw Error("too many fork records");
      parseRecord(line, offset, file, next, undefined, panel ? "panel" : worker ? "worker" : !!socket, capture, slice);
      capture?.finishLine(line, offset);
      if (worker && next.weight > weightLimit) throw Error("large fork index");
      if (socket && next.firstInvalid !== undefined) throw Error("invalid fork record");
      hash?.update(line).update("\n");
      // A page rotation may leave a small abandoned text turn on disk.
      // Check original bytes before trusting any projected event fields.
      if (worker && offset && end - offset <= ABORT_TAIL_BYTES) {
        const claim = abortedTextClaim(JSON.parse(line.toString("utf8")), next.records[0].payload.id);
        if (claim !== undefined) abortClaims.set(next.records[count], claim ? JSON.parse(JSON.stringify(claim)) : "");
      }
      if (weight <= prefixBudget && next.weight > prefixBudget) {
        prefix = { ...next, weight, firstInvalid, records: next.records.slice(0, count), parsedTo: offset, scannedTo: offset };
      }
      if (!compressed) {
        if (offset === 0) next.header = Buffer.from(line.subarray(0, 256));
        const tail = line.subarray(-255);
        next.boundary = Buffer.allocUnsafe(tail.length + 1);
        tail.copy(next.boundary);
        next.boundary[tail.length] = 10;
      }
    };
    if (compressed) {
      const raw = archiveData(file);
      const data = raw.subarray(0, end);
      let offset = cache.parsedTo;
      for (let nl = data.indexOf(10, offset); nl >= 0; nl = data.indexOf(10, offset)) {
        visit(data.subarray(offset, nl), offset);
        offset = nl + 1;
      }
      next.parsedTo = offset;
      next.scannedTo = data.length === raw.length ? Infinity : data.length;
    } else {
      if (worker) {
        const work = request?.fork?.work;
        const started = performance.now();
        const prior = work?.openMs ?? 0;
        next.parsedTo = readForkLines(source, cache.parsedTo, end, visit, work);
        if (work) {
          work.scanned += end - cache.parsedTo;
          work.scanMs += performance.now() - started - (work.openMs - prior);
        }
      } else {
        const hints = !socket && end - cache.parsedTo >= 65536 ? PanelCache.start(file, stat, end, disk?.root) : undefined;
        let start = cache.parsedTo;
        if (panel && hints && disk && !disk.fresh && !start && !stalePanels.has(file)) {
          try { start = hints.restore(end, visit); }
          catch (error) {
            if (!(error instanceof PanelCacheMiss)) throw error;
            return scanPage(plain, until, "panel", { root: disk.root, fresh: true });
          }
        }
        capture = hints;
        next.parsedTo = readLines(source, start, end, visit);
        const invalidated = panel && (disk?.fresh === true || stalePanels.has(file));
        if (next.firstInvalid === undefined) hints?.save(cache.parsedTo, next.parsedTo, invalidated);
        if (panel) stalePanels.delete(file);
      }
      next.scannedTo = end;
    }
    if (hash && next.parsedTo === end) next.socketDigest = hash.digest("hex");
    cache = next;
    // A complete page preserves the endpoint identity used by 413 feedback.
    // Keep the shorter prefix only when the entire page cannot fit.
    if (cache.weight + cacheKey.length * 2 + 128 <= CACHE_BUDGET_BYTES) files.set(cacheKey, cache);
    else if (prefix && !socket) files.set(cacheKey, prefix);
  }
  if (request?.pages && local !== cache) {
    // A slow upload must not pin an unbounded chain of ancestors. Above
    // the shared budget allow GC to drop even an in-flight page.
    if (local && !(local instanceof WeakRef)) request.bytes -= local.weight;
    if (request.bytes + cache.weight <= CACHE_BUDGET_BYTES) {
      request.pages.set(cacheKey, cache);
      request.bytes += cache.weight;
    } else request.pages.set(cacheKey, new WeakRef(cache));
  }
  return cache;
}

// Every rollout segment by id: a thread's first segment uses the thread id itself, later pages are named
// <thread>_<segment>. A fork's history_base points into its parent's segments, so bases are looked up globally.
// Codex files each rollout under <sessions>/YYYY/MM/DD of the day it was created (local time), so new threads, forks
// and later pages all land in today's folder: between full walks only today's and yesterday's folders (local and UTC)
// are listed again. Archived tasks move to <CODEX_HOME>/archived_sessions, which full walks include (a task's own
// folder wins). A file moved elsewhere is found by the next full walk, or at once when a read misses it (at most one
// such extra walk every 5 s, so a history whose page was deleted does not walk the tree on every poll).
type Tree = {
  walkedAt: number;
  missedAt: number;
  segments: Map<string, string>;
  threadOf: Map<string, string>;
  duplicates?: Map<string, Set<string>>;
};
const FULL_WALK_MS = 60_000;
const MISSED_WALK_MS = 5_000;
const trees = new LruCache<Tree>(4, (tree) => tree.segments.size * 1024);
const archivedOf = (sessionsDir: string) => join(dirname(sessionsDir), "archived_sessions");

export function recentFolders(sessionsDir: string, now = Date.now()): string[] {
  const pad = (n: number) => String(n).padStart(2, "0");
  const folders = new Set<string>();
  for (const at of [now, now - 86_400_000]) {
    const day = new Date(at);
    folders.add(join(sessionsDir, String(day.getFullYear()), pad(day.getMonth() + 1), pad(day.getDate())));
    folders.add(join(sessionsDir, String(day.getUTCFullYear()), pad(day.getUTCMonth() + 1), pad(day.getUTCDate())));
  }
  return [...folders];
}

function addSegment(tree: Tree, file: string): void {
  const match = SEGMENT_NAME.exec(basename(file));
  if (!match) return;
  const id = match[2] ?? match[1];
  const plain = file.replace(/\.zst$/, "");
  const previous = tree.segments.get(id);
  if (previous && previous !== plain) {
    const duplicates = tree.duplicates ??= new Map();
    const paths = duplicates.get(id) ?? new Set<string>();
    duplicates.set(id, paths.add(previous).add(plain));
  }
  tree.segments.set(id, plain);
  tree.threadOf.set(id, match[1]);
}

function allSegments(sessionsDir: string, missed = false): Tree {
  const now = Date.now();
  let tree = trees.get(sessionsDir);
  const again = missed && (!tree || now - tree.missedAt >= MISSED_WALK_MS);
  if (!tree || again || now - tree.walkedAt > FULL_WALK_MS) {
    tree = { walkedAt: now, missedAt: again ? now : tree?.missedAt ?? 0, segments: new Map(), threadOf: new Map() };
    for (const file of [...walk(archivedOf(sessionsDir)), ...walk(sessionsDir)]) addSegment(tree, file);
    trees.set(sessionsDir, tree);
    return tree;
  }
  const previousSize = tree.segments.size;
  for (const folder of recentFolders(sessionsDir, now)) {
    let names: string[];
    try { names = retryRead(() => readdirSync(folder)); }
    catch (error) {
      if (interrupted(error)) throw error;
      continue;
    }
    for (const name of names) addSegment(tree, join(folder, name));
  }
  if (tree.segments.size !== previousSize) trees.set(sessionsDir, tree);
  return tree;
}

// Reads that miss a file (moved or deleted since the last full walk) walk the tree again once.
function withSegments<T>(sessionsDir: string, read: (tree: Tree) => T): T {
  try { return read(allSegments(sessionsDir)); } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code !== "ENOENT") throw error;
    return read(allSegments(sessionsDir, true));
  }
}

const baseOf = (first?: Parsed): Json | null => first?.type === "session_meta" ? first.payload.history_base ?? null : null;

type SharedCut = { child: Json; parents: Json[] };

function uniqueSegmentFile(tree: Tree, id: string, expectedOwner: string): string {
  const file = tree.segments.get(id);
  const alternatives = tree.duplicates?.get(id);
  if (!file || tree.threadOf.get(id) !== expectedOwner ||
      (alternatives && [...alternatives].some(p => p !== file && existing(p)))) {
    throw new Error("conflicting rollout parent");
  }
  return file;
}

// Walk from a later paginated segment of `ancestor` back to `target`, verifying every
// intermediate cutoff's bytes and record count before accepting a cross-page nested fork.
function ancestorCutOn(tree: Tree, ancestor: string, startCut: Json, target: string): Json {
  const seen = new Set<string>();
  let cut = startCut;
  for (let depth = 0; depth < 32; depth++) {
    if (cut.thread_id === target) return cut;
    if (seen.has(cut.thread_id)) throw new Error("rollout inheritance cycle");
    seen.add(cut.thread_id);
    const file = uniqueSegmentFile(tree, cut.thread_id, ancestor);
    const page = records(file, cut.end_byte_offset);
    const first = page.records[0];
    if (first?.type !== "session_meta" || first.offset !== 0 ||
        (first.payload.id !== ancestor && first.payload.id !== cut.thread_id)) {
      throw new Error("conflicting rollout parent");
    }
    completeRange(page, cut.end_byte_offset);
    const base = baseOf(first);
    if (!validCut(base) || tree.threadOf.get(base.thread_id) !== ancestor) {
      throw new Error("conflicting rollout parent");
    }
    const count = page.records.filter(r => r.offset < cut.end_byte_offset).length;
    if (count !== cut.end_ordinal_exclusive - base.end_ordinal_exclusive) {
      throw new Error("conflicting rollout parent");
    }
    cut = base;
  }
  throw new Error("conflicting rollout parent");
}

// A nested fork can start inside the inherited part of its direct parent (including across
// multiple fork levels or an earlier paginated segment of the same ancestor). Require a unique
// verified parent header chain confirming the ancestor and never expose any parent's own messages.
function sharedPrefix(tree: Tree, owner: string, fork: string, child: Json, ancestor: string): SharedCut {
  if (!validCut(child)) throw new Error("conflicting rollout parent");
  const parents: Json[] = [];
  const seen = new Set<string>([owner]);
  let current = fork;
  let prevBase: Json | null = null;
  let minByte = child.end_byte_offset;
  let minOrdinal = child.end_ordinal_exclusive;
  for (let depth = 0; depth < 32; depth++) {
    if (seen.has(current)) throw new Error("rollout inheritance cycle");
    seen.add(current);
    const file = uniqueSegmentFile(tree, current, current);
    const meta = firstRecord(file, true);
    const parentBase = baseOf(meta ?? undefined);
    if (!meta || meta.type !== "session_meta" || meta.payload.id !== current || !validCut(parentBase)) {
      throw new Error("conflicting rollout parent");
    }
    if (prevBase && prevBase.thread_id === parentBase.thread_id &&
        (parentBase.end_byte_offset < prevBase.end_byte_offset ||
         parentBase.end_ordinal_exclusive < prevBase.end_ordinal_exclusive)) {
      throw new Error("conflicting rollout parent");
    }
    const cutOnTarget = parentBase.thread_id === child.thread_id
      ? parentBase
      : tree.threadOf.get(parentBase.thread_id) === ancestor
        ? ancestorCutOn(tree, ancestor, parentBase, child.thread_id)
        : null;
    if (!cutOnTarget || cutOnTarget.end_byte_offset < minByte || cutOnTarget.end_ordinal_exclusive < minOrdinal) {
      throw new Error("conflicting rollout parent");
    }
    parents.push(cutOnTarget);
    prevBase = parentBase;
    minByte = cutOnTarget.end_byte_offset;
    minOrdinal = cutOnTarget.end_ordinal_exclusive;
    const nextFork = meta.payload.forked_from_id;
    if (nextFork === ancestor) return { child, parents };
    if (typeof nextFork !== "string" || !nextFork || nextFork === current) {
      throw new Error("conflicting rollout parent");
    }
    current = nextFork;
  }
  throw new Error("conflicting rollout parent");
}

function completeRange(page: FileCache, end: number) {
  if (page.firstInvalid !== undefined && page.firstInvalid < end) throw new Error("invalid rollout record");
  if (Number.isFinite(end) && (end > page.parsedTo ||
    (end !== page.parsedTo && end !== page.firstInvalid && !page.records.some(r => r.offset === end)))) {
    throw new Error("incomplete inherited rollout range");
  }
}

// Only a complete, unambiguous prefix can be used to resolve an IMG number.
// The active page may still be appending a final line. An inherited page has
// an explicit cutoff in *decompressed* bytes and must cover it exactly.
function verifyPage(page: FileCache, owner: string, segment: string, end: number, base: Json | null, tree: Tree) {
  const first = page.records[0];
  if (first?.type !== "session_meta" || first.offset !== 0 || (first.payload.id !== owner && first.payload.id !== segment)) {
    throw new Error("unverified rollout owner");
  }
  completeRange(page, end);
  if (base !== null) {
    if (!base?.thread_id || typeof base.thread_id !== "string" || !Number.isSafeInteger(base.end_byte_offset) || base.end_byte_offset <= 0) {
      throw new Error("invalid rollout inheritance");
    }
    const parent = tree.threadOf.get(base.thread_id);
    const fork = first.payload.forked_from_id;
    if (fork && parent && parent !== owner && parent !== fork && base.thread_id !== fork) {
      if (segment !== owner || fork === owner || typeof fork !== "string") throw new Error("conflicting rollout parent");
      return sharedPrefix(tree, owner, fork, base, parent);
    }
  }
  return null;
}

// Walk backwards once and join in history order. Only the panel's permissive
// read may report a missing parent and continue after a second directory walk.
function effective(tree: Tree, head: string, strict: boolean, missing: string[] | null, readPage: typeof records): Parsed[] {
  const seen = new Set<string>();
  const pages: Parsed[][] = [];
  const ordinals = new Map<Parsed[], number>();
  let pending: SharedCut | null = null;
  let id = head, end = Infinity;
  for (;;) {
    if (seen.has(id)) throw new Error("rollout inheritance cycle");
    seen.add(id);
    let page: FileCache;
    try {
      const file = tree.segments.get(id);
      if (!file) throw Object.assign(new Error(`rollout segment not found: ${id}`), { code: "ENOENT" });
      const readUntil = pending ? Math.max(end, ...pending.parents.map(p => p.end_byte_offset)) : end;
      page = readPage(file, readUntil);
      // A move is fine. If both paths still exist, a bare number could refer
      // to either version. Plain and compressed forms of one path count once.
      const paths = tree.duplicates?.get(id);
      if (strict && paths && [...paths].some(other => other !== file && existing(other))) throw new Error("ambiguous rollout segment");
    } catch (error) {
      if (id === head || !missing || (error as NodeJS.ErrnoException)?.code !== "ENOENT") throw error;
      if (!missing.includes(id)) missing.push(id);
      break;
    }
    const base = baseOf(page.records[0]);
    const visible = end === Infinity ? page.records : page.records.filter(record => record.offset < end);
    if (pending) {
      const { child, parents } = pending;
      if (base && base.end_ordinal_exclusive !== child.end_ordinal_exclusive - visible.length) {
        throw new Error("conflicting rollout parent");
      }
      for (const parent of parents) {
        completeRange(page, parent.end_byte_offset);
        const count = page.records.filter(r => r.offset < parent.end_byte_offset).length;
        if (count - visible.length !== parent.end_ordinal_exclusive - child.end_ordinal_exclusive) {
          throw new Error("conflicting rollout parent");
        }
      }
      ordinals.set(visible, child.end_ordinal_exclusive);
    }
    if (strict) pending = verifyPage(page, tree.threadOf.get(id)!, id, end, base, tree);
    pages.push(visible);
    if (!base) break;
    id = base.thread_id;
    end = base.end_byte_offset ?? Infinity;
  }
  // Check absolute ordinals against actual records from the start of the
  // complete chain, never against a potentially forged earlier ordinal.
  const result: Parsed[] = [];
  for (const page of pages.reverse()) {
    for (const record of page) result.push(record);
    if (ordinals.has(page) && result.length !== ordinals.get(page)) throw new Error("conflicting rollout parent");
  }
  return result;
}

export function imageData(items: Json[], ref: ImageRef): string | null {
  try {
    const item = items[ref.item];
    if (ref.part === null) {
      const data = item?.result;
      return typeof data === "string" ? data : null;
    }
    const url = (item?.content ?? item?.output)?.[ref.part]?.image_url;
    return typeof url === "string" ? url.slice(url.indexOf(",") + 1) : null;
  } catch { return null; }
}

// An index may survive more than one fetch. Share a row or decompression only
// within one synchronous batch. Equal file times and sizes do not prove equality
// (two rapid Windows writes can have identical timestamps).
type ReadBatch = {
  page?: { file: string; data: Buffer };
  row?: { item: Json; file: string; digest: string; raw?: Json };
};
const available = new WeakMap<object, { key: string; contentId: string; digest: string }>();

// Hash the exact bytes of a previously verified row, including its terminator.
// After an append the old bytes could also have changed. Check them directly
// without rebuilding the large JSON string or decoding all of its image URLs.
// Native audio records also use this digest at first read.
function checkedRow(file: string, source: Source, hashOnly: boolean, batch: ReadBatch, checkInput = false) {
  return retryRead(() => readRow(file, source, hashOnly, batch, checkInput));
}

function readRow(file: string, { offset, length }: Source, hashOnly: boolean, batch: ReadBatch, checkInput: boolean) {
  const hash = createHash("sha256");
  const size = length + 1;
  let bytes: Buffer;
  if (file.endsWith(".zst")) {
    if (batch.page?.file !== file) batch.page = { file, data: archiveData(file, true) };
    bytes = batch.page.data.subarray(offset, offset + size);
    if (bytes[length] !== 10) throw new Error("incomplete rollout record");
    hash.update(bytes);
  } else {
    bytes = Buffer.allocUnsafe(hashOnly ? Math.min(size, 256 * 1024) : size);
    const scope = checkInput ? requests.getStore() : undefined;
    const borrowed = scope?.pages?.has(file) ? checkHandle(scope, file) :
      scope?.fork?.witness?.some(w => w.file === file) ? scope.active?.forCheck(file) : undefined;
    const fd = borrowed ?? openSync(file, "r");
    try {
      for (let done = 0; done < size;) {
        const start = hashOnly ? 0 : done;
        const n = readSync(fd, bytes, start, Math.min(size - done, bytes.length), offset + done);
        if (!n || (done + n === size && bytes[start + n - 1] !== 10)) throw new Error("incomplete rollout record");
        hash.update(bytes.subarray(start, start + n));
        done += n;
      }
    } finally { if (borrowed === undefined) closeSync(fd); }
  }
  return { digest: hash.digest("hex"), raw: hashOnly ? undefined : parseLine(bytes) };
}

function checkedRecord(file: string, source: Source, expected: string, batch: ReadBatch = {}): Json {
  const row = checkedRow(file, source, false, batch);
  if (row.digest !== expected) throw new Error("rollout record changed");
  return row.raw!;
}

// An append probe samples the head and tail, not every earlier byte.
// Recheck each permission record of the affected turn before using a
// rebuilt WS prefix. A rewritten or missing record retires the proof.
export function verifiedTurnContext(rows: Parsed[], turn: string, through: number) {
  let enabled = false;
  const batch: ReadBatch = {};
  for (let i=through-1; i>=0; --i) {
    const {type,payload} = rows[i];
    if (type === "event_msg" && payload.type === "task_started")
      return enabled && payload.turn_id === turn;
    if (type !== "turn_context") continue;
    const proof = contextProofs.get(payload);
    if (!proof || payload.turn_id !== turn || !Array.isArray(payload.disabled_plugin_ids) ||
        payload.disabled_plugin_ids.some((id:unknown)=>typeof id !== "string" ||
          id.split("@")[0] === "codex-attachment-manager")) return false;
    const {source,digest} = proof;
    if (checkedRow(source.file,source,true,batch,true).digest !== digest) return false;
    enabled = true;
  }
  return false;
}

// Read the whole original once, even for a result containing many clips.
// Replacement histories have lazy fields for serialization but no source here.
export function verifiedAudioParts(item: Json, batch: ReadBatch = {}): Map<number, string> | undefined {
  const source = sources.get(item);
  if (!source?.audioDigest) return;
  try {
    const file = existing(source.file.replace(/\.zst$/, ""));
    if (!file) return;
    const row = checkedRecord(file, source, source.audioDigest, batch);
    const actual = row.payload;
    if (row.type !== "response_item" || actual?.type !== item.type || actual.id !== item.id ||
        actual.call_id !== item.call_id || actual.role !== item.role ||
        actual.internal_chat_message_metadata_passthrough?.turn_id !== item.internal_chat_message_metadata_passthrough?.turn_id) return;
    const parts = audioParts(actual), indexed = audioParts(item);
    if (!parts || !indexed || parts.length !== indexed.length) return;
    const result = new Map<number, string>();
    for (const [i, part] of parts.entries()) {
      if (part?.type !== indexed[i]?.type) return;
      if (part?.type !== "input_audio") continue;
      const url = part.audio_url;
      if (typeof url !== "string" || !url) return;
      const field = Object.getOwnPropertyDescriptor(indexed[i], "audio_url");
      if (!field || (field.get ? field.get !== source.audioLoaders?.get(i) : field.value !== url)) return;
      result.set(i, url);
    }
    if (result.size) return result;
  } catch { /* Changed or unavailable original. */ }
}

// Only a direct, text-only result can be paged back. No getters, file
// arguments or embedded URLs from tool output are evaluated here.
export function toolText(item: Json): string | undefined {
  if (item.type !== "function_call_output" && item.type !== "custom_tool_call_output") return;
  if (typeof item.output === "string") return item.output;
  if (!Array.isArray(item.output) || item.output.length !== 1) return;
  const part = item.output[0];
  if (part?.type === "input_text" && typeof part.text === "string" &&
      Object.keys(part).every(k => k === "type" || k === "text")) return part.text;
}

export function verifiedToolText(item: Json,batch:ReadBatch={}): string | undefined {
  const source = sources.get(item);
  if (!source) return;
  try {
    const file = existing(source.file.replace(/\.zst$/, ""));
    if (!file) return;
    const row = checkedRow(file, source, false, batch).raw;
    const actual = row?.payload;
    if (row?.type !== "response_item" || actual?.type !== item.type || actual.id !== item.id ||
        actual.call_id !== item.call_id || actual.role !== item.role ||
        actual.internal_chat_message_metadata_passthrough?.turn_id !== item.internal_chat_message_metadata_passthrough?.turn_id) return;
    const text = toolText(actual);
    if (text === toolText(item)) return text;
  } catch { /* Changed or unavailable original. */ }
}

function occurrence(index: ThreadIndex, image: IndexedImage) {
  if (index.nativeVideoKeys?.has(image.key) || index.byKey.get(image.key) !== image || !index.images.includes(image) ||
    !image.mime?.startsWith("image/") || image.base64Chars <= 0) return null;
  const item = index.items?.[image.item];
  if (!item) return null;
  const part = image.part === null ? item : (item.content ?? item.output)?.[image.part];
  const source = sources.get(item);
  if (!part || !source) return null;
  const file = existing(source.file.replace(/\.zst$/, ""));
  if (!file) return null;
  return { item, part, source, file };
}

// Fetch through the very occurrence we indexed, without a second number lookup
// on a possibly different branch. A missing or changed original cannot be used.
function verify(index: ThreadIndex, image: IndexedImage, checkOnly: boolean, batch: ReadBatch): string | true | null {
  try {
    const location = occurrence(index, image);
    if (!location) return null;
    const { item, part: owner, source, file } = location;
    const known = checkOnly && available.get(owner);
    const proof = known && known.key === image.key && known.contentId === image.contentId ? known : undefined;
    if (batch.row?.item !== item || batch.row.file !== file || (!proof && !batch.row.raw)) {
      batch.row = { item, file, ...checkedRow(file, source, !!proof, batch, checkOnly) };
    }
    if (proof) return batch.row.digest === proof.digest ? true : null;
    const record = batch.row.raw!;
    const payload = record.payload;
    if (record.type !== "response_item" || payload?.type !== item.type || payload.id !== item.id ||
      payload.role !== item.role || payload.call_id !== item.call_id ||
      payload.internal_chat_message_metadata_passthrough?.turn_id !== item.internal_chat_message_metadata_passthrough?.turn_id) return null;
    let data: string;
    if (image.part === null) {
      data = payload.result;
    } else {
      const part = (payload.content ?? payload.output)?.[image.part];
      const prefix = `data:${image.mime};base64,`;
      if ((part?.type !== "input_image" && part?.type !== "output_image") || !part.image_url?.startsWith(prefix)) return null;
      data = part.image_url.slice(prefix.length);
    }
    if (typeof data !== "string" || data.length !== image.base64Chars || !validImageBase64(data)) return null;
    if (createHash("sha256").update(data).digest("hex") !== image.contentId) return null;
    if (checkOnly) available.set(owner, { digest: batch.row.digest, key: image.key, contentId: image.contentId });
    return data;
  } catch { return null; }
}

export function verifiedImages(index: ThreadIndex) {
  const batch: ReadBatch = {};
  return {
    available: (image: IndexedImage) => !!verify(index, image, true, batch),
    data(image: IndexedImage): string | null {
      const data = verify(index, image, false, batch);
      return typeof data === "string" ? data : null;
    },
  };
}

export function pixelHashOf(items: Json[], ref: ImageRef): string | null {
  const item = items[ref.item];
  const owner = ref.part === null ? item : (item?.content ?? item?.output)?.[ref.part];
  if (owner && indexedPixels.has(owner)) return indexedPixels.get(owner)!;
  const value = imageData(items, ref);
  return value === null ? null : pixelHashOfData(ref, value);
}

// Local summarization can write its own assistant response just before
// 'compacted'. It is not the next task step for the last batch of images.
// Match the actual summary instead of depending on a localized preamble.
function summaryReply(item: Json | undefined, message: unknown) {
  if (typeof message !== "string" || !message || item?.type !== "message" ||
      item.role !== "assistant" || !Array.isArray(item.content)) return false;
  const parts = item.content.flatMap((part: Json) =>
    part?.type === "output_text" && typeof part.text === "string" ? [part.text] : []);
  const summary = message.trim();
  return ["", "\n"].some(separator => {
    const raw = parts.join(separator);
    const text = raw.trim();
    return text && (message.endsWith("\n" + raw) || summary === text || summary.endsWith("\n" + text));
  });
}

export function buildIndex(threadId: string, history: Parsed[], options: { chronologicalNames?: boolean; strict?: boolean } = {}): ThreadIndex {
  const turnNumbers = new Map<string, number>();
  const items: Json[] = [];
  const activeTurn: Array<string | null> = [];
  const notes = new Map<string, Notes>();
  let current: string | null = null;
  const summaries = new Set<number>();
  let recentReply = -1;
  const latest = history.findLast(record => record.type === "compacted" && Array.isArray(record.payload.replacement_history));
  const hashed = latest && hashedPanelKeys.has(latest);
  // v0.10: the latest compaction of Codex: how many items came before it, and the images of the history it kept.
  let compaction: { before: number; kept: Set<string>; notes: Map<string, Notes> } | null = null;
  const interrupted = new Set<number>();
  for (const record of history) {
    if (record.type === "compacted" && Array.isArray(record.payload.replacement_history)) {
      if (recentReply >= 0 && summaryReply(items[recentReply], record.payload.message)) summaries.add(recentReply);
      recentReply = -1;
      if (record === latest) {
        const keys = panelKept.get(record) ?? findImages(record.payload.replacement_history).map(ref => ref.key);
        compaction = { before: items.length, kept: new Set(keys), notes: new Map() };
      }
    }
    if (record.type === "event_msg" && record.payload.type === "task_started" && record.payload.turn_id) {
      current = record.payload.turn_id;
      recentReply = -1;
      if (!turnNumbers.has(current!)) turnNumbers.set(current!, turnNumbers.size + 1);
    }
    if (record.type === "event_msg" && record.payload.type === "turn_aborted" && current) interrupted.add(turnNumbers.get(current)!);
    if (record.type !== "response_item") continue;
    items.push(record.payload);
    activeTurn.push(current);
    const { type, role, content } = record.payload;
    if (type === "message" && role === "assistant" && Array.isArray(content)) recentReply = items.length - 1;
  }
  const images: IndexedImage[] = [];
  const byKey = new Map<string, IndexedImage>();
  const copies = new Map<string, CodexCopy>();
  const aliases = new Map<string, IndexedImage>();
  const refs = findImages(items);
  // A continuation may name its own segment ID. Only the root and
  // explicit fork metadata establish that history crossed a thread.
  const inherited = (history[0]?.type==="session_meta" && history[0].payload.id!==threadId) ||
    history.some(row => row.type === "session_meta" && row.payload.forked_from_id != null);
  const conflicting = refs.some(r => r.turnId != null && r.turnId !== activeTurn[r.item]);
  const nativeVideoKeys = nativeVideoImageKeys(items, refs);
  if (options.strict) {
    const occurrences = new Map<string, ImageRef>();
    for (const ref of refs) {
      const previous = occurrences.get(ref.key);
      if (previous && (previous.contentId !== ref.contentId || previous.mime !== ref.mime)) {
        throw new Error("conflicting rollout image occurrence");
      }
      occurrences.set(ref.key, ref);
    }
  }
  const inferred = inferRecalled(items, refs, images, aliases);
  // A guessed number in an earlier reply must not describe a future
  // upload. An inferred alias starts at its copy, not at its original.
  const issued = new Map<string, number>();
  const nextId = (item: number) => {
    const id = `IMG-${String(issued.size + 1).padStart(3, "0")}`;
    issued.set(id, item);
    return id;
  };
  for (const ref of refs) {
    if (byKey.has(ref.key) || copies.has(ref.key)) continue;
    const turnId = ref.turnId ?? activeTurn[ref.item];
    const turn = turnId ? turnNumbers.get(turnId) ?? null : null;
    const pixelSha256 = pixelHashOf(items, ref);
    // v0.3: what our fetch tool brought back is the same image again, not a new occurrence, so it takes no id (the ids
    // after it stay as they were) and the panel lists it on the original's row. Its content must match that id's.
    const fetched = ref.fetchedId ?? inferred(ref);
    const original = fetched && (aliases.get(fetched) ?? images.find(image => image.id === fetched));
    if (original && (original.contentId === ref.contentId ||
        (ref.fetchedId && pixelSha256 !== null && original.pixelSha256 === pixelSha256))) {
      // An unlabelled copy used to receive its own number. Reserve it so every
      // following image keeps its id, including in tasks created before the fix.
      const alias = ref.fetchedId ? null : nextId(ref.item);
      if (alias) aliases.set(alias, original);
      copies.set(ref.key, { key: ref.key, of: original.id, turn,
        ...(alias ? { alias } : {}),
        ...(compaction && ref.item < compaction.before ? { compacted: !compaction.kept.has(hashed ? panelKeyDigest(ref.key) : ref.key), item: ref.item } : {}) });
      continue;
    }
    const entry: IndexedImage = { ...ref, id: nextId(ref.item), turn, bytes: Math.floor((ref.base64Chars * 3) / 4), pixelSha256 };
    images.push(entry);
    byKey.set(ref.key, entry);
  }
  // Replay the assistant's annotations in their original order. Keep the
  // boundary snapshot independent of corrections after the last compaction.
  for (let item = 0; item < items.length; item++) {
    if (compaction?.before === item) compaction.notes = copyNotes(notes);
    const { type, role, content } = items[item];
    if (type !== "message" || role !== "assistant" || !Array.isArray(content)) continue;
    const active = activeTurn[item];
    const turn = active ? turnNumbers.get(active) ?? null : null;
    for (const part of content) if (part?.type === "output_text" && typeof part.text === "string")
      addNotes(notes, part.text, turn, id => (issued.get(id) ?? Infinity) < item ? id : null, item);
  }
  if (compaction?.before === items.length) compaction.notes = copyNotes(notes);
  // Keep the panel's name lookup across the whole timeline. A request label can
  // only inherit a name known by this occurrence, even within a multi-image item.
  const named = new Map<string, string>();
  const remember = (image: IndexedImage) => {
    if (!image.name) return;
    if (!named.has(image.contentId)) named.set(image.contentId, image.name);
    if (image.pixelSha256 && !named.has("pixels:" + image.pixelSha256)) named.set("pixels:" + image.pixelSha256, image.name);
  };
  if (!options.chronologicalNames) images.forEach(remember);
  for (const entry of images) {
    if (entry.name) remember(entry);
    else entry.name = (entry.pixelSha256 && named.get("pixels:" + entry.pixelSha256)) ?? named.get(entry.contentId) ?? null;
  }
  if (compaction) for (const entry of images)
    if (entry.item < compaction.before && !compaction.kept.has(hashed ? panelKeyDigest(entry.key) : entry.key)) entry.compacted = true;
  return { threadId, images, byKey, turns: turnNumbers.size, turnNumbers, copies, notes, items, interrupted,
    ...(inherited ? { inheritedHistory: true } : {}), ...(conflicting ? { conflictingImageTurn: true } : {}),
    ...(nativeVideoKeys?.size ? { nativeVideoKeys } : {}),
    ...(aliases.size ? { aliases } : {}), ...(compaction ? { compaction: { before: compaction.before, notes: compaction.notes, summaries } } : {}) };
}

function checkHandle(scope: RequestHistory, file: string) {
  const fd = scope.active?.forCheck(file);
  if (fd !== undefined || scope.pages?.size !== 1 || !scope.pages.has(file) || scope.reopen?.file !== file) return fd;
  const { stamp } = scope.reopen;
  delete scope.reopen;
  const current = statSync(file);
  if (sameFile(stamp, current)) return scope.active?.borrow(file, current);
}

// The first line alone (session_meta can be long), read in chunks without parsing the rest of the file.
function firstLine(file: string, strict = false, headerPage?: ActiveRollout): string {
  if (file.endsWith(".zst")) {
    const data = archiveData(file);
    const end = data.indexOf(10);
    if (end < 0 || !isUtf8(data.subarray(0, end))) throw new Error("incomplete rollout header");
    return data.toString("utf8", 0, end);
  }
  const scope = requests.getStore();
  const borrowed = (scope?.pages && checkHandle(scope, file)) ?? headerPage?.borrow(file, statSync(file));
  const fd = borrowed ?? openSync(file, "r");
  try {
    const chunks: Buffer[] = [];
    const chunk = Buffer.alloc(64 * 1024);
    for (let position = 0; ; position += chunk.length) {
      const read = readSync(fd, chunk, 0, chunk.length, position);
      if (read <= 0) break;
      const end = chunk.subarray(0, read).indexOf(0x0a);
      chunks.push(Buffer.from(chunk.subarray(0, end >= 0 ? end : read)));
      if (end >= 0) {
        const line = Buffer.concat(chunks);
        if (strict && !isUtf8(line)) throw new Error("invalid rollout header");
        return line.toString("utf8");
      }
      if (read < chunk.length) break;
    }
    if (strict) throw new Error("incomplete rollout header");
    return Buffer.concat(chunks).toString("utf8");
  } finally {
    if (borrowed === undefined) closeSync(fd);
  }
}

// Head discovery reads every page header. Keep just the headers of archives
// so alternating pages do not repeatedly evict the one decompressed buffer.
const archiveHeaders = new LruCache<{ stamp: FileStamp; header: Parsed; bytes: number }>(128, entry => entry.bytes);

function firstRecord(plain: string, strict = false): Parsed | null {
  try { return retryRead(() => readHeader(plain, strict)); }
  catch (error) {
    if ((error as NodeJS.ErrnoException)?.code === "ENOENT" || interrupted(error)) throw error;
    return null;
  }
}

function readHeader(plain: string, strict: boolean): Parsed {
  const file = existing(plain);
  if (!file) throw missing(plain);
  const stamp = file.endsWith(".zst") ? statSync(file) : null;
  if (stamp) {
    const cached = archiveHeaders.get(file);
    if (cached && sameFile(cached.stamp, stamp)) return cached.header;
  }
  const text = firstLine(file, strict);
  const raw = JSON.parse(text);
  const header = { offset: 0, type: raw.type, payload: raw.payload ?? {}, timestamp: typeof raw.timestamp === "string" ? raw.timestamp : null };
  if (stamp) archiveHeaders.set(file, { stamp, header, bytes: text.length * 4 });
  return header;
}

// Only the fields used to initialize defaults. Never use this cache for a
// rollout proof, original read, or permission check. The selection itself,
// sessionMetaOf and all verified history reads remain independent.
type Start = { origin: { parent: string; at: string } | null; spawn: string | null; at: string | null };
const starts = new LruCache<{ file: string; stamp: FileStamp; value: Start }>(128);
const startPage = new ActiveRollout();

function sessionStart(sessionsDir: string, threadId: string): Start | null {
  const key = `${sessionsDir}\0${threadId}`;
  return withSegments(sessionsDir, tree => {
    if (!tree.segments.has(threadId)) return null;
    const plain = uniqueSegmentFile(tree, threadId, threadId);
    const file = existing(plain);
    if (!file) throw missing(plain);
    const stamp = retryRead(() => statSync(file));
    const cached = starts.get(key);
    if (cached?.file === file && sameFile(cached.stamp, stamp)) return cached.value;
    starts.delete(key);

    // A growing page could also have been truncated and rewritten. Recheck
    // its first line even on growth, reusing at most one idle descriptor.
    const large = file === plain && stamp.size >= 4 * 1024 ** 2 &&
      /[\\/]sessions[\\/]/.test(file) && !/[\\/]archived_sessions[\\/]/.test(file);
    let record: Json;
    try {
      const line = retryRead(() => firstLine(file, true, large ? startPage : undefined));
      record = JSON.parse(line);
      if (record?.type !== "session_meta" || record.payload?.id !== threadId ||
          !unambiguousJson(line, record)) return null;
    } catch (error) {
      if ((error as NodeJS.ErrnoException)?.code === "ENOENT" || interrupted(error)) throw error;
      return null; // Codex may have created the file before writing its first line.
    }
    if (!sameFile(stamp, retryRead(() => statSync(file)))) throw Error("rollout header changed");
    const p = record.payload;
    const at = p.timestamp ?? record.timestamp;
    const fork = p.forked_from_id;
    const spawn = p.source?.subagent?.thread_spawn;
    const parent = !fork && spawn ? spawn.parent_thread_id ?? p.parent_thread_id : null;
    if ((fork != null && typeof fork !== "string") || (at != null && typeof at !== "string") ||
        (parent != null && typeof parent !== "string")) return null;
    const value: Start = {
      origin: fork ? { parent: fork, at: p.timestamp ?? "" } : null,
      spawn: parent ?? null, at: at ?? null,
    };
    // Retain neither a large session_meta nor slices of its JSON source.
    if ([fork, parent, at].every(v => v == null || v.length <= 128))
      starts.set(key, { file, stamp, value: JSON.parse(JSON.stringify(value)) });
    return value;
  });
}

export function forkOrigin(sessionsDir: string, threadId: string): { parent: string; at: string } | null {
  const origin = sessionStart(sessionsDir, threadId)?.origin;
  return origin ? { ...origin } : null;
}

// A subagent started with history is a fork. Only a fresh spawn uses this parent.
export function spawnParent(sessionsDir: string, threadId: string): string | null {
  return sessionStart(sessionsDir, threadId)?.spawn ?? null;
}

// A fork counts from the first ancestor, falling back to its own fork time.
export function threadStartedAt(sessionsDir: string, threadId: string, depth = 0): string | null {
  const start = sessionStart(sessionsDir, threadId);
  const origin = start?.origin;
  if (origin && depth < 16) return threadStartedAt(sessionsDir, origin.parent, depth + 1) ?? (origin.at || null);
  return start?.at ?? null;
}

// Whether the thread has a rollout at all: a thread Codex prepared for a new chat has none until its first message.
export function hasRollout(sessionsDir: string, threadId: string): boolean {
  return allSegments(sessionsDir).segments.has(threadId);
}

// v0.7: the task a side chat came from. Codex keeps a side chat in memory only: its requests and tool calls name the
// task it was forked from (forked_from_thread_id), and it has no rollout of its own (a fork the user made has one, and
// follows the fork rules). null for any other thread.
export function sideChatOrigin(threadId: string, forkedFrom: string | null | undefined, sessionsDir: string): string | null {
  return forkedFrom && forkedFrom !== threadId && !hasRollout(sessionsDir, threadId) ? forkedFrom : null;
}

// The thread's session_meta (where it came from: source, thread_source, forked_from_id, parent_thread_id), or null.
export function sessionMetaOf(sessionsDir: string, threadId: string): Json | null {
  return withSegments(sessionsDir, ({ segments }) => {
    const first = segments.get(threadId);
    const record = first ? firstRecord(first) : null;
    return record?.type === "session_meta" ? record.payload : null;
  });
}

// Resolve the grid's child labels in one directory pass. Cache only display
// names, never metadata used for permissions, ancestry or model requests.
const panelNames = new LruCache<{ stamp: FileStamp; name: string | null }>(1024);
export function panelChildNames(sessionsDir: string, children: string[]): Map<string, string | null> {
  if (!children.length) return new Map();
  let attempted = false;
  return withSegments(sessionsDir, ({ segments }) => {
    const retryMissing = !attempted;
    attempted = true;
    const result = new Map<string, string | null>();
    for (const id of children) {
      const plain = segments.get(id);
      if (!plain) continue;
      try {
        const file = existing(plain);
        if (!file) throw missing(plain);
        const stamp = retryRead(() => statSync(file));
        const prior = panelNames.get(file);
        if (prior && sameFile(prior.stamp, stamp)) {
          result.set(id, prior.name);
          continue;
        }
        const first = firstRecord(plain);
        if (first?.type !== "session_meta") continue;
        const spawn = first.payload.source?.subagent?.thread_spawn;
        const name = spawn?.agent_nickname ?? spawn?.agent_path?.split("/").pop() ?? null;
        result.set(id, name);
        if (name === null || (typeof name === "string" && name.length <= 128))
          panelNames.set(file, { stamp, name: JSON.parse(JSON.stringify(name)) });
      } catch (error) {
        // A moved session warrants one directory refresh. A missing or
        // unreadable label must never prevent browsing the other tasks.
        if (retryMissing && (error as NodeJS.ErrnoException)?.code === "ENOENT") throw error;
      }
    }
    return result;
  });
}

const noteTakers = new LruCache<boolean>();

// v0.8: whether a thread's model writes feature lines (docs/history/v0.8/plan.md): the user's own tasks and their forks, not a
// subagent (started with history or without) or one of Codex's internal tasks. Without a first line yet, yes, and not
// cached: a subagent's first request can come before its rollout is written (v0.7); a user's task's rarely does.
export function writesNotes(sessionsDir: string, threadId: string): boolean {
  const key = `${sessionsDir}\0${threadId}`;
  if (noteTakers.has(key)) return noteTakers.get(key)!;
  const meta = sessionMetaOf(sessionsDir, threadId);
  if (!meta) return true;
  const source = meta.source;
  const own = !(source && typeof source === "object" && ("subagent" in source || "internal" in source));
  noteTakers.set(key, own);
  return own;
}

// Threads whose rollout was first written at or after `since` (ms), with their session_meta, newest last. Only
// today's and yesterday's folders are looked at. For a thread started by a message, the first line is written when
// that message is sent (Codex writes rollouts lazily), so its timestamp tells when the thread started.
export function threadsStartedSince(sessionsDir: string, since: number): Array<{ threadId: string; startedAt: number; meta: Json }> {
  const found: Array<{ threadId: string; startedAt: number; meta: Json }> = [];
  for (const folder of recentFolders(sessionsDir)) {
    let names: string[];
    try { names = readdirSync(folder); } catch { continue; }
    for (const name of names) {
      const match = SEGMENT_NAME.exec(name);
      // First segments only (named after the thread); plain text, since a compressed rollout is a week old.
      if (!match || match[2] || name.endsWith(".zst")) continue;
      const file = join(folder, name);
      try { if (statSync(file).mtimeMs < since) continue; } catch { continue; }
      const record = firstRecord(file);
      if (record?.type !== "session_meta") continue;
      const startedAt = Date.parse(record.timestamp ?? record.payload.timestamp ?? "");
      if (Number.isFinite(startedAt) && startedAt >= since && !found.some((entry) => entry.threadId === match[1])) found.push({ threadId: match[1], startedAt, meta: record.payload });
    }
  }
  return found.sort((a, b) => a.startedAt - b.startedAt);
}

// Reverting a thread can leave several complete branches; Codex records its current rollout in the state database
function registeredHead(sessionsDir: string, threadId: string, heads: string[], segments: Map<string, string>): string | undefined {
  try {
    const home = dirname(sessionsDir);
    const config = join(home, "config.toml");
    const dir = sqliteHome(home, existsSync(config) ? readFileSync(config, "utf8") : "");
    const sqlite = process.getBuiltinModule("node:sqlite");
    if (!sqlite) return undefined;
    const db = new sqlite.DatabaseSync(join(dir, "state_5.sqlite"), { readOnly: true });
    try {
      const path = db.prepare("SELECT rollout_path FROM threads WHERE id = ?").get(threadId)?.rollout_path;
      if (typeof path !== "string") return undefined;
      const active = toNamespacedPath(path.replace(/\.zst$/, ""));
      return heads.find((id) => relative(active, toNamespacedPath(segments.get(id)!)) === "");
    } finally {
      db.close();
    }
  } catch {
    return undefined;
  }
}

// The thread's model-visible history records, following paginated segments back through history_base.
// A non-null list collects gaps for the panel after retrying moved files.
// The model's strict path passes null, and a permanent gap fails the read.
function readHistory(sessionsDir: string, threadId: string, missing: string[] | null, readPage = records): Parsed[] {
  const cached = trees.get(sessionsDir);
  const read = (tree: Tree, gaps: string[] | null) => {
    const { segments, threadOf } = tree;
    const own = [...segments.keys()].filter((id) => threadOf.get(id) === threadId);
    if (!own.length) {
      // A restored old directory won't appear in the recent folders.
      // Refresh a stale listing once, never repeat a just-completed walk.
      const error: NodeJS.ErrnoException = new Error(`no rollout found for thread ${threadId}`);
      if (tree === cached && Date.now() - tree.missedAt >= MISSED_WALK_MS) error.code = "ENOENT";
      throw error;
    }
    const heads = segmentHeads(own, id => baseOf(firstRecord(segments.get(id)!) ?? undefined)?.thread_id);
    const head = heads.length > 1 ? registeredHead(sessionsDir, threadId, heads, segments) : heads[0];
    if (!head) throw new Error(`expected one latest rollout segment for ${threadId}, found ${heads.length}`);
    return effective(tree, head, missing === null, gaps, readPage);
  };
  try { return read(allSegments(sessionsDir), null); } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code !== "ENOENT") throw error;
    return read(allSegments(sessionsDir, true), missing);
  }
}

export function readThreadHistory(sessionsDir: string, threadId: string, missing: string[] = []): Parsed[] {
  return readHistory(sessionsDir, threadId, missing);
}

// Only for the grid and its controls. Resolve the current head, parent cuts,
// file identities and append boundaries exactly as on a full panel read.
export function readPanelHistory(sessionsDir: string, threadId: string, missing: string[], root: string): Parsed[] {
  return readHistory(sessionsDir, threadId, missing,
    (file, until = Infinity) => retryRead(() => scanPage(file, until, "panel", { root })));
}

export function readVerifiedThreadHistory(sessionsDir: string, threadId: string): Parsed[] {
  return readHistory(sessionsDir, threadId, null);
}

// Scheduling only. Even eligible requests run normal selection and rewrite.
// Never move a compressed archive, fork or long history onto the event loop
// just because a new user prompt happened to be short.
export function smallOpening(dir:string, thread:string, turn:string, input:unknown) {
  let url: string | undefined;
  const prefix = "data:image/png;base64,";
  const plain = (v:Json) => v?.type === "message" && ["developer","user","assistant"].includes(v.role) &&
    Array.isArray(v.content) && v.content.every((p:Json)=>{
      if (p && typeof p.text==="string" && (p.type==="input_text" || p.type==="output_text")) return true;
      if (url || v.role!=="user" || p?.type!=="input_image" ||
          typeof p.image_url!=="string" || !p.image_url.startsWith(prefix) || p.image_url.length>160*1024) return false;
      url=p.image_url;
      return smallPng(Buffer.from(p.image_url.slice(prefix.length),"base64"));
    });
  if (!Array.isArray(input) || !input.length || input.length>16) return false;
  // A quick local tool can finish before the first worker is ready.
  // Allow a suffix of complete, ordered text-only pairs in this turn.
  const calls = new Set<string>();
  let ordinary=input.length;
  while (ordinary>=2 && input[ordinary-1]?.type==="function_call_output") {
    const call=input[ordinary-2], result=input[ordinary-1];
    if (call?.type!=="function_call" || !call.call_id || typeof call.call_id!=="string" ||
        calls.has(call.call_id) || typeof call.name!=="string" || typeof call.arguments!=="string" ||
        call.call_id!==result.call_id || typeof result.output!=="string" ||
        Object.keys(call).some(k=>!["type","name","call_id","arguments","id","status"].includes(k)) ||
        Object.keys(result).some(k=>!["type","call_id","output","id","status"].includes(k))) return false;
    calls.add(call.call_id);
    ordinary-=2;
  }
  if (input[ordinary-1]?.role!=="user" || !input.slice(0,ordinary).every(plain)) return false;
  try {
    const tree = allSegments(dir);
    for (const [id,owner] of tree.threadOf) if (owner === thread && id !== owner) return false;
    const file = uniqueSegmentFile(tree,thread,thread);
    const stat = statSync(file);
    if (!stat.isFile() || stat.size > 256*1024) return false;
    let active = false, first = true, valid = true, messages=0, seen=false;
    const end = readLines(file,0,stat.size,line=>{
      if (!valid) return;
      const {type,payload:p} = JSON.parse(line.toString("utf8"),(key,value)=>{
        if (key==="type" && (value==="image_generation_call" || value==="output_image")) valid=false;
        if (key==="image_url") {
          if (!url || seen || value!==url) valid=false;
          seen=true;
        }
        return value;
      });
      if (!valid) return;
      if (first) {
        valid = type==="session_meta" && p.id===thread && !p.history_base && !p.forked_from_id &&
          !p.parent_thread_id && ["cli","vscode","desktop","appServer","app_server"].includes(p.source);
        first = false;
      } else if (type==="event_msg") {
        if (p.type==="task_started") active = p.turn_id === turn;
        if (p.type==="task_complete" || p.type==="turn_aborted") active = false;
      } else if (type==="response_item") {
        const item=input[messages++];
        valid = messages>ordinary ? active && JSON.stringify(p)===JSON.stringify(item) :
          p.type==="message" && p.role===item?.role && JSON.stringify(p.content)===JSON.stringify(item?.content);
      } else if (type!=="turn_context") valid = false;
    });
    return valid && active && end===stat.size && seen===!!url && messages===input.length;
  } catch { return false; }
}

function forkPrefix(file: string | number, prior: FileCache) {
  const fd = typeof file === "number" ? file : openSync(file, "r");
  try {
    const hash = createHash("sha256");
    const buf = Buffer.allocUnsafe(Math.min(prior.parsedTo, 256 * 1024));
    for (let offset = 0; offset < prior.parsedTo;) {
      const n = readSync(fd, buf, 0, Math.min(buf.length, prior.parsedTo - offset), offset);
      if (!n) throw Error("short fork page");
      hash.update(buf.subarray(0, n));
      offset += n;
    }
    return hash.copy().digest("hex") === prior.socketDigest ? hash : undefined;
  } finally { if (typeof file !== "number") closeSync(fd); }
}

// A scheduling hint only. No validation result crosses the worker boundary.
export class ForkNeedsWorker extends Error {
  constructor() { super("large fork"); }
}
export class ForkPagePending extends Error {}
export class ForkPageGrew extends Error {}
const SYNC_FORK_BYTES = 24 * 1024 ** 2;
// Bound total I/O across all visible pages independently of the row,
// retained index, page and record limits. A rechecked prefix plus its
// newly scanned suffix consumes no more than the original visible range.
const WORKER_FORK_BYTES = 2 * 1024 ** 3;

// Only a bounded tail can be superseded by a continuation. Keep a turn
// claim (empty if absent) on each eligible physical row, never its raw
// contents. The page digest and witness still cover the entire suffix.
const ABORT_TAIL_BYTES = 64 * 1024;
const abortClaims = new WeakMap<Parsed, string>();
function abortedTextClaim(row: Json, owner: string): string | undefined {
  const p = row.payload;
  let turn = "";
  function compatible(value: Json): boolean {
    for (const [key, child] of Object.entries(value)) {
      if (key === "disabled_plugin_ids") {
        if (!Array.isArray(child) || child.length) return false;
      } else if (/disabled|revoked/i.test(key) || key === "enabled_plugin_ids" ||
          ["call_id","replacement_history","tools","image_url","audio_url","file_id","images","local_images"].includes(key))
        return false;
      if (child == null) continue;
      if (["thread_id","threadId","session_id","sessionId"].includes(key) && child !== owner) return false;
      if (["turn_id","turnId","root_turn_id"].includes(key)) {
        if (typeof child !== "string" || !child || child.length > 128 || (turn && turn !== child)) return false;
        turn = child;
      }
      if (["parent_thread_id","forked_from_id","forked_from_thread_id","parent_turn_id","subagent_kind","agent_id"].includes(key) ||
          (key === "type" && typeof child === "string" && /(?:image|audio|video|compaction|tool_call|function_call$)/i.test(child)))
        return false;
      if (typeof child === "object" && !compatible(child)) return false;
    }
    return true;
  }
  if (!compatible(row)) return;
  const text = (parts: unknown, kind: string) => Array.isArray(parts) && parts.length > 0 &&
    parts.every(part => part?.type === kind && typeof part.text === "string");
  if (row.type === "world_state") return turn;
  if (row.type === "turn_context") {
    if (Array.isArray(p.disabled_plugin_ids) && p.turn_id === turn) return turn;
  } else if (row.type === "event_msg") {
    if (["task_started","turn_aborted","thread_settings_applied","token_count"].includes(p.type)) return turn;
    if (p.type !== "item_completed") return;
    const item = p.item;
    if ((item?.type === "UserMessage" && text(item.content,"text")) ||
        (item?.type === "AgentMessage" && text(item.content,"Text")) ||
        (item?.type === "Reasoning" && Array.isArray(item.summary_text) && !item.summary_text.length &&
          Array.isArray(item.raw_content) && !item.raw_content.length)) return turn;
  } else if (row.type === "response_item") {
    if (p.type === "message" && !changesReaderTools(p) && ["user","developer","assistant"].includes(p.role) &&
        text(p.content,p.role === "assistant" ? "output_text" : "input_text")) return turn;
    if (p.type === "reasoning" && typeof p.encrypted_content === "string" && Array.isArray(p.summary) &&
        (!p.summary.length || text(p.summary,"summary_text"))) return turn;
    if (p.type === "configuration_update" && Object.keys(p).length === 2 && jsonObject(p.reasoning) &&
        Object.keys(p.reasoning).length === 1 && typeof p.reasoning.effort === "string") return turn;
    if (p.type === "function_call_output" && p.namespace === "agent" && p.name === "mcp_app_sessions" &&
        typeof p.output === "string" && typeof p.id === "string" && p.id) return turn;
  }
}

function abandonedSuffix(previous: FileCache, next: Parsed, base: Json, rows: Parsed[], dropped: Set<string>) {
  const start = base.end_ordinal_exclusive, count = rows.length - start;
  if (!validCut(base) || previous.records[0].payload.id !== next.payload.id || previous.parsedTo !== previous.size ||
      previous.size - base.end_byte_offset > ABORT_TAIL_BYTES || count < 1 || count > 32 ||
      previous.records.at(-count) !== rows[start] || rows[start]?.offset !== base.end_byte_offset) return false;
  // Never cut a live turn in half, even when the suffix starts a new task.
  for (let i = start - 1; i >= 0; i--) {
    const r = rows[i];
    if (r.type !== "event_msg") continue;
    if (r.payload.type === "task_started") return false;
    if (r.payload.type === "task_complete" || r.payload.type === "turn_aborted") break;
  }
  const until = Date.parse(next.timestamp ?? "");
  let turn = "", context = false, time = -Infinity;
  for (let i = start; i < rows.length; i++) {
    const r = rows[i], p = r.payload, claim = abortClaims.get(r);
    const at = Date.parse(r.timestamp ?? "");
    if (claim === undefined || !(at >= time && at < until)) return false;
    time = at;
    if (!turn) {
      if (r.type !== "event_msg") return false;
      if (i > start && p.type === "thread_settings_applied" && !claim && i + 1 < rows.length &&
          rows[i+1].type === "event_msg" && rows[i+1].payload.type === "task_started") continue;
      if (p.type !== "task_started" || !claim || claim !== p.turn_id || dropped.has(claim)) return false;
      turn = claim;
      dropped.add(turn);
      context = false;
    } else if (claim && claim !== turn) return false;
    else if (r.type === "turn_context") {
      if (context || claim !== turn) return false;
      context = true;
    } else if (r.type === "event_msg" && p.type === "turn_aborted") {
      if (!context || p.turn_id !== turn) return false;
      turn = "";
    } else if (r.type === "event_msg" && (p.type === "task_started" || p.type === "thread_settings_applied")) return false;
  }
  return !turn;
}

// Discover only the child's own pages and the exact parent chain named by
// its original fork cut. Only a compacted replay worker may recognize a fully
// aborted text suffix. A parent-to-child fork still ends at its exact cut.
export function readSocketFork(sessions: string, thread: string, parent: string, mode?: "worker") {
  const worker = mode === "worker";
  if (worker && isMainThread) throw Error("fork worker required");
  const tree = allSegments(sessions);
  const childIds: string[] = [], parentIds = new Set<string>();
  for (const [id, owner] of tree.threadOf) {
    if (owner === parent) parentIds.add(id);
    else if (owner === thread) childIds.push(id);
    if (childIds.length + parentIds.size > 16) throw Error("too many fork pages");
  }
  const stamps = new Map<string, FileStamp>();
  if (!tree.threadOf.has(thread)) throw new ForkPagePending("missing fork child");
  const limit = worker ? WORKER_FORK_BYTES : SYNC_FORK_BYTES;
  if (!worker && childIds.length > 1) {
    // All child continuations must be complete. Their sizes are a lower
    // bound, unlike a parent's physical size beyond an inherited cutoff.
    let lower = 0;
    for (const id of childIds) lower += lstatSync(uniqueSegmentFile(tree,id,thread)).size;
    if (lower > WORKER_FORK_BYTES) throw Error("large fork");
    if (lower > SYNC_FORK_BYTES) throw new ForkNeedsWorker();
  }
  let bytes = limit, remaining = 16_384, weight = 64 * 1024 ** 2;
  function load(id: string, owner: string, inherited?: Json) {
    const file = uniqueSegmentFile(tree, id, owner);
    const stamp = lstatSync(file);
    const archivedParent = worker && requests.getStore()?.fork?.compactedReplay && owner === parent && dirname(file) === archivedOf(sessions);
    if ((!archivedParent && relative(sessions,file).startsWith("..")) || stamps.has(file) || !stamp.isFile() || stamp.nlink !== 1 ||
        existsSync(file + ".zst")) throw Error("unverified fork page");
    stamps.set(file, stamp);
    if (id===thread && !stamp.size) throw new ForkPagePending("empty fork child");
    const end = inherited?.end_byte_offset ?? stamp.size;
    // A legacy two-page fork may have only a byte offset. Retain its
    // whole-file cap. Newer cuts also prove the absolute ordinal.
    if (!Number.isSafeInteger(end) || end > stamp.size || end <= 0 ||
        (inherited && !validCut(inherited) && stamp.size > bytes)) throw Error("large fork");
    if (end > bytes) {
      if (!worker && end <= WORKER_FORK_BYTES - (limit - bytes)) throw new ForkNeedsWorker();
      throw Error("large fork");
    }
    bytes -= end;
    const page = scanPage(file, end, { stamp, remaining, child: owner===thread, weightLimit: worker ? weight : undefined });
    if (page.parsedTo !== end) throw Error("unverified child or paginated fork");
    remaining -= page.records.length;
    weight -= page.weight;
    const first = page.records[0], base = baseOf(first), fork = first.payload.forked_from_id;
    const root = id === owner;
    if (first.payload.id !== owner || (owner === parent ? fork != null :
        root ? fork !== parent : fork != null && fork !== parent)) throw Error("unverified fork owner");
    if (root && owner === parent) {
      if (base !== null) throw Error("nested fork");
    } else {
      const legacy = !worker && root && childIds.length === 1 && base?.thread_id === parent && !("end_ordinal_exclusive" in base);
      if (!base || (!legacy && !validCut(base)) || tree.threadOf.get(base.thread_id) !== (root ? parent : owner))
        throw Error("unverified paginated fork cut");
    }
    verifyPage(page, owner, id, end, base, tree);
    return page;
  }

  const children = new Map<string, FileCache>();
  const child = load(thread, thread);
  const cut = baseOf(child.records[0])!;
  for (const id of childIds) children.set(id, id === thread ? child : load(id, thread));
  const heads = segmentHeads(childIds, id => baseOf(children.get(id)!.records[0])!.thread_id);
  if (heads.length !== 1) throw Error("ambiguous fork head");
  const pages: FileCache[] = [];
  let id = heads[0];
  for (;;) {
    const page = children.get(id);
    if (!page) throw Error("missing fork continuation");
    children.delete(id);
    pages.push(page);
    if (id === thread) break;
    id = baseOf(page.records[0])!.thread_id;
  }
  if (children.size) throw Error("disconnected fork continuation");
  for (let base = cut; ; ) {
    if (!parentIds.delete(base.thread_id)) throw Error("missing fork parent");
    const page = load(base.thread_id, parent, base === cut ? cut : undefined);
    pages.push(page);
    if (base.thread_id === parent) break;
    base = baseOf(page.records[0])!;
  }
  // A parent may have rolled over after the child's inherited endpoint.
  // Accept only a direct, strictly later continuation of that exact page.
  // Verify and witness the header. Never attach its rows to the child.
  if (worker && requests.getStore()?.fork?.compactedReplay && parentIds.size===1 && validCut(cut)) {
    const [id] = parentIds;
    const file = uniqueSegmentFile(tree,id,parent);
    const parentFile = uniqueSegmentFile(tree,cut.thread_id,parent);
    const stamp = lstatSync(file);
    if (!stamp.isFile() || stamp.nlink!==1 || stamps.has(file) || existsSync(file+".zst") ||
        (relative(sessions,file).startsWith("..") && dirname(file)!==archivedOf(sessions))) throw Error("unverified parent continuation");
    const fd = openSync(file,"r");
    const block = Buffer.allocUnsafe(Math.min(stamp.size,256*1024));
    let n;
    try { n=readSync(fd,block,0,block.length,0); } finally { closeSync(fd); }
    const lf = block.subarray(0,n).indexOf(10);
    if (lf<=0 || !isUtf8(block.subarray(0,lf))) throw Error("invalid parent continuation");
    const text=block.toString("utf8",0,lf);
    const row=JSON.parse(text), meta=row?.payload, base=meta?.history_base;
    const root=pages.at(-1)!.records[0].payload;
    if (row?.type!=="session_meta" || !unambiguousJson(text,row) || meta?.id!==parent ||
        meta.forked_from_id!=null || meta.parent_thread_id!=null || !validCut(base) ||
        !["creator_user_id","creator_account_id","cwd","source"].every(k=>meta[k]===root[k]) ||
        base.thread_id!==cut.thread_id || row.ordinal!==base.end_ordinal_exclusive ||
        base.end_ordinal_exclusive<=cut.end_ordinal_exclusive || base.end_byte_offset<=cut.end_byte_offset ||
        base.end_byte_offset>stamps.get(parentFile)!.size) throw Error("ambiguous fork parent");
    stamps.set(file,stamp);
    parentIds.delete(id);
  }
  if (parentIds.size) throw Error("ambiguous fork parent");
  const result: Parsed[] = [];
  const dropped = new Set<string>();
  let previous: FileCache | undefined;
  for (const page of pages.reverse()) {
    const base = baseOf(page.records[0]);
    if (base && base.end_byte_offset !== previous?.parsedTo) {
      if (!worker || !requests.getStore()?.fork?.compactedReplay || !previous ||
          !abandonedSuffix(previous, page.records[0], base, result, dropped)) throw Error("conflicting fork boundary");
      result.length = base.end_ordinal_exclusive;
    }
    if (base?.end_ordinal_exclusive != null && base.end_ordinal_exclusive !== result.length)
      throw Error("conflicting fork boundary");
    for (const row of page.records) result.push(row);
    previous = page;
  }
  if (dropped.size && result.some(r => dropped.has(r.payload.turn_id) ||
      dropped.has(r.payload.internal_chat_message_metadata_passthrough?.turn_id))) throw Error("reused aborted turn");
  for (const [file, stamp] of stamps) {
    const now=lstatSync(file);
    if (sameFile(stamp,now)) continue;
    if (worker && now.isFile() && now.nlink===1 && stamp.ino===now.ino && now.size>stamp.size)
      throw new ForkPageGrew("fork changed");
    throw Error("fork changed");
  }
  const proof = worker && requests.getStore()?.fork;
  if (proof) proof.witness = Array.from(stamps, ([file, { ino, size, mtimeMs, ctimeMs }]) =>
    ({ file, stamp: { ino, size, mtimeMs, ctimeMs } }));
  return result;
}

// Never trust an asynchronous read at send time without checking the
// exact page set and stamps again. This is a veto, not a reusable proof.
export function checkForkWitness(sessions: string, thread: string, parent: string, witness: ForkWitness) {
  if (!witness?.length || witness.length > 16) throw Error("missing fork proof");
  const tree = allSegments(sessions);
  const remaining = new Map(witness.map(({ file, stamp }) => [file, stamp]));
  for (const [id, owner] of tree.threadOf) {
    if (owner !== thread && owner !== parent) continue;
    const file = uniqueSegmentFile(tree, id, owner);
    const expected = remaining.get(file);
    const stat = lstatSync(file);
    if (!expected || !stat.isFile() || stat.nlink !== 1 || !sameFile(expected, stat) || existsSync(file + ".zst"))
      throw Error("fork changed");
    remaining.delete(file);
  }
  if (remaining.size) throw Error("fork changed");
}

export function loadVerifiedThreadIndex(sessionsDir: string, threadId: string): ThreadIndex {
  return buildIndex(threadId, readVerifiedThreadHistory(sessionsDir, threadId), { strict: true });
}

export function loadThreadIndex(sessionsDir: string, threadId: string): ThreadIndex {
  return buildIndex(threadId, readThreadHistory(sessionsDir, threadId));
}

// Verified-on-read lazy readers for already-indexed inline images, without retaining the index itself.
export function lazyImageUrls(sessionsDir: string, threadId: string): Map<string, () => string> {
  return indexedImageUrls(loadThreadIndex(sessionsDir, threadId));
}

export function indexedImageUrls(index: ThreadIndex): Map<string, () => string> {
  const fields = new Map<string, () => string>();
  for (const image of index.images) {
    if (image.part === null) continue;
    const item = index.items?.[image.item];
    const part = (item?.content ?? item?.output)?.[image.part];
    const reader = part ? deferredImageUrls.get(part) : undefined;
    if (reader) fields.set(image.contentId, () => reader(true));
  }
  return fields;
}
