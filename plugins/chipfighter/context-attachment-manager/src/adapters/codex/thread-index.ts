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
import { isAscii, isUtf8 } from "node:buffer";
import { createHash, randomUUID } from "node:crypto";
import { closeSync, existsSync, openSync, readdirSync, readFileSync, readSync, statSync } from "node:fs";
import { basename, dirname, join, relative, toNamespacedPath } from "node:path";
import { zstdDecompressSync } from "node:zlib";
import { sqliteHome } from "./codexconfig.ts";
import { SEGMENT_NAME, segmentHeads, validCut } from "./segments.ts";
import { inferRecalled } from "./recalled.ts";
import { nativeVideoImageKeys } from "./video-native.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { readLines, readRecord } from "../../core/jsonl.ts";
import { imageDigest, rememberImageDigest } from "../../core/images.ts";
import { CACHE_BUDGET_BYTES, LruCache } from "../../core/memory.ts";
import { addNotes, copyNotes, type Notes } from "../../core/notes.ts";
import { pixelHashOfData } from "../../core/pixels.ts";
import type { FetchedCopy, IndexedImage as SessionImage, SessionIndex } from "../../core/session.ts";

type Json = Record<string, any>;
// v0.11: the shape of the index and awaitingLine are the core's (core/session.ts); a Codex image also carries where it
// sits in its item (ImageRef).
export type IndexedImage = ImageRef & SessionImage;
// compaction (0.11.2): Codex's latest compaction: how many items of the history came before it, and the notes as they
// stood then.
type CodexCopy = FetchedCopy & { compacted?: boolean; item?: number; alias?: string };
export type ThreadIndex = Omit<SessionIndex<IndexedImage>, "copies"> & {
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
type FileCache = FileStamp & {
  scannedTo?: number; parsedTo: number; firstInvalid?: number; weight: number; records: Parsed[];
  header?: Buffer; boundary?: Buffer;
};
const sameFile = (a: FileStamp, b: FileStamp) =>
  a.ino === b.ino && a.size === b.size && a.mtimeMs === b.mtimeMs && a.ctimeMs === b.ctimeMs;

const files = new LruCache<FileCache>(128, (cache) => cache.weight);
const prefixBudget = CACHE_BUDGET_BYTES * 3 / 4;

// Input parsing, image selection and audio alignment may all need the same
// page, even if it didn't fit in the LRU. Share only the parsed file, never
// the chosen head, inherited range or result of strict verification.
type RequestHistory = { pages?: Map<string, FileCache | WeakRef<FileCache>>; bytes: number };
const requests = new AsyncLocalStorage<RequestHistory>();

export function withHistoryCache<T>(run: () => T): T {
  const request: RequestHistory = { pages: new Map(), bytes: 0 };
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
const deferredImageUrls = new WeakMap<object, () => string>();

function audioParts(item: Json): Json[] | undefined {
  if (Array.isArray(item.output)) return item.output;
  if (item.type === "message" && item.role === "user" && Array.isArray(item.content)) return item.content;
}

// A single non-Latin character can make a JSON source containing many MB
// of base64 a two-byte V8 string. Separate long, unescaped ASCII values
// before decoding that source. Leave every delimiter and all keys intact.
export function parseLine(line: Buffer): Json {
  const large = 64 * 1024;
  if (line.length < large || isAscii(line)) return JSON.parse(line.toString("utf8"));
  const chunks: Buffer[] = [];
  const values = new Map<string, string>();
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
    if (!isAscii(bytes) || bytes.includes(92)) continue;
    const value = bytes.toString("latin1");
    if (/[^\x20-\x7e]/.test(value)) continue;
    const key = randomUUID();
    values.set(key, value);
    chunks.push(line.subarray(from, start + 1), Buffer.from(key));
    from = end;
  }
  if (from === 0) return JSON.parse(line.toString("utf8"));
  chunks.push(line.subarray(from));
  return JSON.parse(Buffer.concat(chunks).toString("utf8"), (_, v) =>
    typeof v === "string" && v.length === 36 ? values.get(v) ?? v : v);
}

type RowCache = Pick<FileCache, "weight" | "records" | "firstInvalid">;
function parseRecord(line: Buffer, offset: number, file: string, cache: RowCache, parsed?: Json): void {
  const compactAll = parsed !== undefined;
  let record: Json;
  try { record = parsed ?? parseLine(line); } catch { cache.firstInvalid ??= offset; return; }
  // The panel may skip a damaged line. A subsequent fetch from that same cache
  // must know about the gap, but a fork ending before the damage is unaffected.
  if (!record || typeof record !== "object") { cache.firstInvalid ??= offset; return; }
  if (!isUtf8(line) || typeof record.type !== "string" || !record.type ||
    (record.type === "response_item" && (!record.payload?.type || typeof record.payload.type !== "string"))) {
    cache.firstInvalid ??= offset;
  }
  let retained = line.length;
  let strings = 0;
  let hasAudio = false;
  const source: Source = { file, offset, length: line.length };
  if (compactAll && (!record.payload || typeof record.payload !== "object")) throw new Error("missing rollout payload");
  if ((compactAll || line.length >= 4096) && record.payload && typeof record.payload === "object") {
    const deferred: { path: string[]; digest?: ReturnType<typeof imageDigest>; pixels?: string | null; check?: boolean }[] = [];
    function visit(value: Json, path: string[]): void {
      for (const [key, child] of Object.entries(value)) {
        if (child && typeof child === "object") { visit(child, [...path, key]); continue; }
        if (typeof child !== "string" || (!compactAll && child.length < 4096)) continue;
        const inline = key === "image_url" && (value.type === "input_image" || value.type === "output_image")
          ? /^data:([^;,]+);base64,/.exec(child) : null;
        const audio = key === "audio_url" && value.type === "input_audio" && /^data:audio\//i.test(child);
        const generated = key === "result" && value.type === "image_generation_call";
        // Events can repeat entire tool logs or media under different keys.
        // Opaque reasoning isn't used to align requests (compaction markers are).
        const check = !compactAll && (record.type === "event_msg" ||
          (record.type === "response_item" && value.type === "reasoning" && key === "encrypted_content"));
        if (!inline && !audio && !generated && !check && !(record.type === "event_msg" && path.includes("images"))) {
          // Long text occupies one or two bytes per code unit. Reserve the
          // higher object estimate for structure, keys and short strings.
          if (!compactAll) {
            retained -= Buffer.byteLength(child);
            strings += child.length * (/[^\x00-\xff]/.test(child) ? 2 : 1) + 128;
          }
          continue;
        }
        if (audio) hasAudio = true;
        const data = inline ? child.slice(inline[0].length) : child;
        const digest = (inline || generated) && !check ? imageDigest(value, data, inline?.[1] ?? "image/png") : undefined;
        deferred.push({ path: [...path, key], digest, pixels: digest ? pixelHashOfData(digest, data) : null, check });
        retained -= compactAll ? child.length : Buffer.byteLength(child) - 128;
        value[key] = "";
      }
    }
    visit(record.payload, []);
    if (deferred.length) {
      // Detach short parsed strings that V8 may represent as slices of a large JSON source.
      record = JSON.parse(JSON.stringify(record));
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
  if (record.type === "response_item" && record.payload && typeof record.payload === "object") {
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
  return () => {
    const { file, offset, length } = source;
    const plain = file.replace(/\.zst$/, "");
    const current = existing(plain);
    if (!current) throw missing(plain);
    const expected = proof ?? (path.at(-1) === "audio_url" ? source.audioDigest : undefined);
    let value = (expected ? checkedRecord(current, source, expected) : readAt(current, offset, length)).payload;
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
function sameBoundary(file: string, cache: FileCache) {
  const { header, boundary: tail } = cache;
  if (!tail) return cache.parsedTo === 0;
  const fd = openSync(file, "r");
  try {
    const matches = (part: Buffer, offset: number) => {
      const bytes = Buffer.allocUnsafe(part.length);
      return readSync(fd, bytes, 0, bytes.length, offset) === bytes.length && bytes.equals(part);
    };
    return (!header || matches(header, 0)) && matches(tail, cache.parsedTo - tail.length);
  } finally { closeSync(fd); }
}

function records(plain: string, until = Infinity): FileCache {
  return retryRead(() => scanPage(plain, until));
}

function scanPage(plain: string, until: number): FileCache {
  const file = existing(plain);
  if (!file) throw missing(plain);
  const stat = statSync(file);
  const request = requests.getStore();
  const local = request?.pages?.get(file);
  let cache = (local instanceof WeakRef ? local.deref() : local) ?? files.get(file);
  const compressed = file.endsWith(".zst");
  if (!cache || (!sameFile(cache, stat) &&
      (cache.ino !== stat.ino || compressed || stat.size <= cache.size || !sameBoundary(file, cache)))) {
    cache = { ino: stat.ino, size: 0, mtimeMs: 0, ctimeMs: 0, parsedTo: 0, weight: 0, records: [] };
  }
  // Index only complete lines through the inherited boundary. A later read of
  // the same file may extend that prefix or ask for the whole active segment.
  const end = compressed ? until : Math.min(stat.size, until);
  if (cache.parsedTo < end && (cache.scannedTo ?? 0) < end) {
    // Publish only after a successful scan. Keep a complete prefix if a
    // single file would otherwise evict itself on every small append.
    const next: FileCache = { ...cache, records: cache.records.slice(),
      size: stat.size, mtimeMs: stat.mtimeMs, ctimeMs: stat.ctimeMs };
    let prefix: FileCache | undefined;
    const visit = (line: Buffer, offset: number) => {
      const { weight, firstInvalid } = next;
      const count = next.records.length;
      parseRecord(line, offset, file, next);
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
      next.parsedTo = readLines(file, cache.parsedTo, end, visit);
      next.scannedTo = end;
    }
    cache = next;
    // A complete page preserves the endpoint identity used by 413 feedback.
    // Keep the shorter prefix only when the entire page cannot fit.
    if (cache.weight + file.length * 2 + 128 <= CACHE_BUDGET_BYTES) files.set(file, cache);
    else if (prefix) files.set(file, prefix);
  }
  if (request?.pages && local !== cache) {
    // A slow upload must not pin an unbounded chain of ancestors. Above
    // the shared budget allow GC to drop even an in-flight page.
    if (local && !(local instanceof WeakRef)) request.bytes -= local.weight;
    if (request.bytes + cache.weight <= CACHE_BUDGET_BYTES) {
      request.pages.set(file, cache);
      request.bytes += cache.weight;
    } else request.pages.set(file, new WeakRef(cache));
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
function effective(tree: Tree, head: string, strict: boolean, missing: string[] | null): Parsed[] {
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
      page = records(file, readUntil);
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
function checkedRow(file: string, source: Source, hashOnly: boolean, batch: ReadBatch) {
  return retryRead(() => readRow(file, source, hashOnly, batch));
}

function readRow(file: string, { offset, length }: Source, hashOnly: boolean, batch: ReadBatch) {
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
    const fd = openSync(file, "r");
    try {
      for (let done = 0; done < size;) {
        const start = hashOnly ? 0 : done;
        const n = readSync(fd, bytes, start, Math.min(size - done, bytes.length), offset + done);
        if (!n || (done + n === size && bytes[start + n - 1] !== 10)) throw new Error("incomplete rollout record");
        hash.update(bytes.subarray(start, start + n));
        done += n;
      }
    } finally { closeSync(fd); }
  }
  return { digest: hash.digest("hex"), raw: hashOnly ? undefined : parseLine(bytes) };
}

function checkedRecord(file: string, source: Source, expected: string, batch: ReadBatch = {}): Json {
  const row = checkedRow(file, source, false, batch);
  if (row.digest !== expected) throw new Error("rollout record changed");
  return row.raw!;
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
      batch.row = { item, file, ...checkedRow(file, source, !!proof, batch) };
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
    if (typeof data !== "string" || data.length !== image.base64Chars || data.length % 4 === 1 ||
      (data.endsWith("=") && data.length % 4 !== 0) ||
      !/^[A-Za-z0-9+/]+={0,2}$/.test(data)) return null;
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
  // v0.10: the latest compaction of Codex: how many items came before it, and the images of the history it kept.
  let compaction: { before: number; kept: Set<string>; notes: Map<string, Notes> } | null = null;
  const interrupted = new Set<number>();
  for (const record of history) {
    if (record.type === "compacted" && Array.isArray(record.payload.replacement_history)) {
      if (recentReply >= 0 && summaryReply(items[recentReply], record.payload.message)) summaries.add(recentReply);
      recentReply = -1;
      if (record === latest)
        compaction = { before: items.length, kept: new Set(findImages(record.payload.replacement_history).map((ref) => ref.key)), notes: copyNotes(notes) };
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
    // v0.8: only the model's own replies.
    const { type, role, content } = record.payload;
    if (type === "message" && role === "assistant" && Array.isArray(content)) {
      recentReply = items.length - 1;
      const turn = current ? turnNumbers.get(current) ?? null : null;
      for (const part of content) if (part?.type === "output_text" && typeof part.text === "string") addNotes(notes, part.text, turn, undefined, items.length - 1);
    }
  }
  const images: IndexedImage[] = [];
  const byKey = new Map<string, IndexedImage>();
  const copies = new Map<string, CodexCopy>();
  const aliases = new Map<string, IndexedImage>();
  const refs = findImages(items);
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
  const nextId = () => `IMG-${String(images.length + aliases.size + 1).padStart(3, "0")}`;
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
      const alias = ref.fetchedId ? null : nextId();
      if (alias) aliases.set(alias, original);
      copies.set(ref.key, { key: ref.key, of: original.id, turn,
        ...(alias ? { alias } : {}),
        ...(compaction && ref.item < compaction.before ? { compacted: !compaction.kept.has(ref.key), item: ref.item } : {}) });
      continue;
    }
    const entry: IndexedImage = { ...ref, id: nextId(), turn, bytes: Math.floor((ref.base64Chars * 3) / 4), pixelSha256 };
    images.push(entry);
    byKey.set(ref.key, entry);
  }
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
  if (compaction) for (const entry of images) if (entry.item < compaction.before && !compaction.kept.has(entry.key)) entry.compacted = true;
  return { threadId, images, byKey, turns: turnNumbers.size, turnNumbers, copies, notes, items, interrupted,
    ...(nativeVideoKeys?.size ? { nativeVideoKeys } : {}),
    ...(aliases.size ? { aliases } : {}), ...(compaction ? { compaction: { before: compaction.before, notes: compaction.notes, summaries } } : {}) };
}

// The first line alone (session_meta can be long), read in chunks without parsing the rest of the file.
function firstLine(file: string, strict = false): string {
  if (file.endsWith(".zst")) {
    const data = archiveData(file);
    const end = data.indexOf(10);
    if (end < 0 || !isUtf8(data.subarray(0, end))) throw new Error("incomplete rollout header");
    return data.toString("utf8", 0, end);
  }
  const fd = openSync(file, "r");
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
    closeSync(fd);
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

const origins = new LruCache<{ parent: string; at: string } | null>();

// A forked thread's session_meta names the thread it came from and when it was forked. Cached: it never changes.
export function forkOrigin(sessionsDir: string, threadId: string): { parent: string; at: string } | null {
  if (origins.has(threadId)) return origins.get(threadId)!;
  const meta = withSegments(sessionsDir, ({ segments }) => {
    const first = segments.get(threadId);
    return first ? { found: true, record: firstRecord(first) } : { found: false, record: null };
  });
  // No rollout yet: do not cache, it may appear once the thread starts. v0.7: nor while its first line is not written
  // yet: Codex creates the file a moment before, and a request can come in between.
  if (!meta.found || !meta.record) return null;
  const origin = meta.record.type === "session_meta" && meta.record.payload.forked_from_id ? { parent: meta.record.payload.forked_from_id, at: meta.record.payload.timestamp ?? "" } : null;
  origins.set(threadId, origin);
  return origin;
}

const spawners = new LruCache<string | null>();

// v0.7: the thread that started a subagent without history (session_meta source.subagent.thread_spawn); null for
// anything else: the user's tasks, forks (a subagent started with history is one), Codex's background tasks (review,
// compaction, memory). Cached once the rollout's first line is there (as forkOrigin): it never changes.
export function spawnParent(sessionsDir: string, threadId: string): string | null {
  const key = `${sessionsDir}\0${threadId}`;
  if (spawners.has(key)) return spawners.get(key)!;
  const meta = withSegments(sessionsDir, ({ segments }) => {
    const first = segments.get(threadId);
    return first ? { found: true, record: firstRecord(first) } : { found: false, record: null };
  });
  if (!meta.found || !meta.record) return null;
  const payload = meta.record.type === "session_meta" ? meta.record.payload : null;
  const spawn = payload?.source?.subagent?.thread_spawn;
  const parent = payload && !payload.forked_from_id && spawn ? spawn.parent_thread_id ?? payload.parent_thread_id : null;
  spawners.set(key, typeof parent === "string" ? parent : null);
  return spawners.get(key)!;
}

const starts = new LruCache<string | null>();

// v0.6: when a thread started, from its session_meta; a fork counts from the thread it came from (followed to the
// first one; the fork's own time when that one is gone). null while the thread has no rollout, or no first line yet.
// Cached once known.
export function threadStartedAt(sessionsDir: string, threadId: string, depth = 0): string | null {
  const origin = forkOrigin(sessionsDir, threadId);
  if (origin && depth < 16) return threadStartedAt(sessionsDir, origin.parent, depth + 1) ?? (origin.at || null);
  const key = `${sessionsDir}\0${threadId}`;
  if (starts.has(key)) return starts.get(key)!;
  const meta = withSegments(sessionsDir, ({ segments }) => {
    const first = segments.get(threadId);
    return first ? { found: true, record: firstRecord(first) } : { found: false, record: null };
  });
  if (!meta.found || !meta.record) return null;
  const at = (meta.record.type === "session_meta" ? meta.record.payload.timestamp : null) ?? meta.record.timestamp ?? null;
  starts.set(key, typeof at === "string" ? at : null);
  return starts.get(key)!;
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
function readHistory(sessionsDir: string, threadId: string, missing: string[] | null): Parsed[] {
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
    return effective(tree, head, missing === null, gaps);
  };
  try { return read(allSegments(sessionsDir), null); } catch (error) {
    if ((error as NodeJS.ErrnoException)?.code !== "ENOENT") throw error;
    return read(allSegments(sessionsDir, true), missing);
  }
}

export function readThreadHistory(sessionsDir: string, threadId: string, missing: string[] = []): Parsed[] {
  return readHistory(sessionsDir, threadId, missing);
}

export function readVerifiedThreadHistory(sessionsDir: string, threadId: string): Parsed[] {
  return readHistory(sessionsDir, threadId, null);
}

export function loadVerifiedThreadIndex(sessionsDir: string, threadId: string): ThreadIndex {
  return buildIndex(threadId, readVerifiedThreadHistory(sessionsDir, threadId), { strict: true });
}

export function loadThreadIndex(sessionsDir: string, threadId: string): ThreadIndex {
  return buildIndex(threadId, readThreadHistory(sessionsDir, threadId));
}

// Verified-on-read lazy readers for already-indexed inline images, without retaining the index itself.
export function lazyImageUrls(sessionsDir: string, threadId: string): Map<string, () => string> {
  const fields = new Map<string, () => string>();
  const index = loadThreadIndex(sessionsDir, threadId);
  for (const image of index.images) {
    if (image.part === null) continue;
    const item = index.items?.[image.item];
    const part = (item?.content ?? item?.output)?.[image.part];
    const reader = part ? deferredImageUrls.get(part) : undefined;
    if (reader) fields.set(image.contentId, reader);
  }
  return fields;
}
