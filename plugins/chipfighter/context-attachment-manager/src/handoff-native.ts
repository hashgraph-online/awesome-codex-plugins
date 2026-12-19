// Strict, read-only view of one native main session. Panel readers can skip a
// damaged row or follow a fork. A cross-host reference must do neither.
import { isUtf8 } from "node:buffer";
import { createHash } from "node:crypto";
import { closeSync, lstatSync, openSync, readdirSync, readSync, realpathSync } from "node:fs";
import { isAbsolute, join, relative, resolve } from "node:path";
import { nativeReadBudget, validPng, type NativeSession, type NativeTurn } from "./core/handoff/native.ts";
import type { Upload } from "./core/handoff/registry.ts";
import { buildClaudeIndex, compactRecord, isPrompt, type ClaudeRecord } from "./adapters/claude/claude-index.ts";
import { isUserThread } from "./adapters/codex/binding.ts";
import { buildIndex, compactRolloutRecord, type Parsed } from "./adapters/codex/thread-index.ts";
import { hostMarkup, imageTag } from "./adapters/protocols/handoff.ts";
import { fetchedIdIn } from "./core/images.ts";
import { readLines } from "./core/jsonl.ts";
import { LruCache } from "./core/memory.ts";
import { addNotes, type Notes } from "./core/notes.ts";
import { decodePng } from "./core/png.ts";

type Host = "codex" | "claude";
type Json = Record<string, any>;
export { nativeReadBudget, type NativeSession, type NativeTurn };
type Budget = ReturnType<typeof nativeReadBudget>;

const UUID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const token = (s: unknown): s is string => typeof s === "string" && /^[\w.:@-]{1,256}$/.test(s);
const sha = (s: string) => createHash("sha256").update(s).digest("hex");
function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("unverified native session");
}

// Cache directory entries under their directory identity and change time.
// Recheck each folder, including archives, so a second file disables the first.
type Listing = { key: string; folders: string[]; byId: Map<string, string[]>; weight: number };
const listings = new LruCache<Listing>(2048, listing => listing.weight);
function listing(dir: string) {
  const stat = lstatSync(dir, { bigint: true });
  check(stat.isDirectory());
  const key = [stat.dev, stat.ino, stat.mtimeNs, stat.ctimeNs].join(":");
  const cached = listings.get(dir);
  // Rapid Windows writes can share timestamps. Do not reuse a listing while
  // it is still within a filesystem timestamp tick of a possible change.
  if (cached?.key === key && Date.now() - Number(stat.mtimeMs) > 2_000) return cached;
  const result: Listing = { key, folders: [], byId: new Map(), weight: 512 };
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const name = entry.name;
    check(!entry.isSymbolicLink());
    if (entry.isDirectory()) result.folders.push(name);
    else if (/^rollout-.*\.jsonl(?:\.zst)?$/i.test(name)) {
      const ids = name.toLowerCase().match(/[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}/g);
      for (const id of ids ?? []) {
        const names = result.byId.get(id) ?? [];
        names.push(name);
        result.byId.set(id, names);
      }
    } else continue;
    result.weight += name.length * 2 + 512;
  }
  listings.set(dir, result);
  return result;
}

function locate(host: Host, session: string, home: string) {
  check(UUID.test(session) && isAbsolute(home) && relative(resolve(home), realpathSync.native(home)) === "");
  let file = "";
  let visited = 0;
  function scan(dir: string, depth: number, archived = false) {
    check(++visited <= 8192);
    const { folders, byId } = listing(dir);
    if (host === "codex") for (const name of byId.get(session) ?? []) {
      check(!archived && !file && name.endsWith("-" + session + ".jsonl") &&
        /^rollout-[\dT:-]+-[a-f\d-]{36}\.jsonl$/.test(name));
      file = join(dir, name);
    }
    if (!depth) return;
    for (const name of folders) {
      const path = join(dir, name);
      if (host === "claude") {
        const candidate = join(path, session + ".jsonl");
        if (lstatSync(candidate, { throwIfNoEntry: false })) {
          check(!file);
          file = candidate;
        }
      } else scan(path, depth - 1, archived);
    }
  }
  if (host === "codex") {
    const archive = join(home, "archived_sessions");
    if (lstatSync(archive, { throwIfNoEntry: false })) scan(archive, 3, true);
    scan(join(home, "sessions"), 3);
  } else {
    check(host === "claude");
    scan(join(home, "projects"), 1);
  }
  check(file && relative(file, realpathSync.native(file)) === "");
  return file;
}

function status(file: string) {
  const s = lstatSync(file, { bigint: true });
  check(s.isFile() && s.nlink === 1n && s.size > 0n && s.size <= 512n * 1024n * 1024n);
  return { size: Number(s.size), key: [s.dev, s.ino, s.birthtimeNs, s.size, s.mtimeNs, s.ctimeNs].join(":") };
}
function prefix(file: string, end: number) {
  const fd = openSync(file, "r");
  const hash = createHash("sha256");
  try {
    const buf = Buffer.allocUnsafe(Math.min(end, 256 * 1024));
    for (let at = 0; at < end;) {
      const n = readSync(fd, buf, 0, Math.min(buf.length, end - at), at);
      check(n > 0);
      hash.update(buf.subarray(0, n));
      at += n;
    }
    return hash;
  } finally { closeSync(fd); }
}
type Position = { offset: number; length: number; png?: Set<number>; hash?: string };
type Snapshot = {
  key: string; size: number; digest: string; weight: number;
  rows: (Parsed | ClaudeRecord)[];
};
const positions = new WeakMap<object, Position>();
const snapshots = new LruCache<Snapshot>(32, snapshot => snapshot.weight);

const pngPrefix = "data:image/png;base64,";
function pngData(host: Host, block: Json) {
  if (host === "codex") return block?.type === "input_image" && typeof block.image_url === "string" &&
    block.image_url.startsWith(pngPrefix) && block.image_url.slice(pngPrefix.length);
  return block?.type === "image" && block.source?.type === "base64" && block.source.media_type === "image/png" &&
    typeof block.source.data === "string" && block.source.data;
}

// Decode only appended records. Check the old byte prefix before reusing its
// offsets. A rewrite plus append must never splice two different histories.
function snapshot(host: Host, file: string, budget: Budget) {
  const { key, size } = status(file);
  if (budget.exceeded || budget.files >= 33 || size > budget.remaining) {
    budget.exceeded = true;
    throw new Error("handoff read budget exceeded");
  }
  budget.remaining -= size;
  budget.files++;
  const old = snapshots.get(file);
  if (old?.key === key) {
    // In particular, replacing the owner or the decision by equal-length
    // text can leave every stat field unchanged on Windows.
    check(prefix(file, size).digest("hex") === old.digest);
    return old;
  }
  let next: Snapshot = { key, size, digest: "", weight: 0, rows: [] };
  let start = 0;
  let running = createHash("sha256");
  if (old && size > old.size) {
    running = prefix(file, old.size);
    check(running.copy().digest("hex") === old.digest);
    next = { ...old, rows: old.rows.slice(), key, size };
    start = old.size;
  }
  const end = readLines(file, start, size, (line, offset) => {
    check(line.length <= 64 * 1024 ** 2 && next.rows.length < 100_000 && isUtf8(line));
    running.update(line).update("\n");
    const raw = JSON.parse(line.toString("utf8"));
    check(token(raw?.type));
    const message = host === "codex" ? raw.payload : raw.message;
    const position: Position = { offset, length: line.length };
    if (message?.role === "user" && Array.isArray(message.content)) {
      message.content.forEach((block: Json, part: number) => {
        const data = pngData(host, block);
        if (data && validPng(data)) (position.png ??= new Set()).add(part);
      });
      if (position.png) position.hash = createHash("sha256").update(line).update("\n").digest("hex");
    }
    let record: Parsed | ClaudeRecord;
    if (host === "codex") {
      const { row, weight } = compactRolloutRecord(line, offset, file, raw);
      record = row;
      // Events may duplicate uploads and tool results. Keep just user text.
      if (row.type === "event_msg" && row.payload.type === "item_completed") {
        const item = row.payload.item;
        check(token(item?.type));
        row.payload.item = item.type === "UserMessage"
          ? { type: item.type, content: item.content.map((part: Json) => ({ type: part.type, text: part.text })) }
          : { type: item.type };
        next.weight += JSON.stringify(row).length * 4;
      } else next.weight += weight;
    } else {
      // SDK request caches can contain additional base64 copies. The
      // conversation and its parent links live in separate records.
      if (raw.type === "api-request-blob" || raw.type === "api-request") return;
      record = compactRecord(raw, file, offset, line.length);
      next.weight += Math.max(128, JSON.stringify(record).length) * 4;
    }
    check(next.weight <= 128 * 1024 ** 2);
    positions.set(record, position);
    next.rows.push(record);
  });
  check(end === size && status(file).key === key);
  next.digest = running.digest("hex");
  snapshots.set(file, next);
  return next;
}

type Origin = { host: Host; session: string; home: string; file: string; key: string; size: number; digest: string; fresh: boolean };
type Location = { origin: Origin; position: Position; part: number; ordinal: number };
const locations = new WeakMap<Upload, Location>();

// A match names a single user upload group. Its immutable native occurrences
// are the only accepted input. Read the complete line once, in original order,
// then return just the requested blocks, in the caller's order.
function originals(uploads: Upload[], standalone: boolean): string[] | null {
  try {
    check(uploads.length > 0 && uploads.length <= 20 && new Set(uploads).size === uploads.length);
    const first = locations.get(uploads[0]);
    check(first);
    const { origin, position } = first;
    const { host, session, home, file, key, size } = origin;
    const picks = uploads.map(upload => {
      const where = locations.get(upload);
      check(upload.note && upload.supported && where?.origin === origin && where.position === position);
      return where;
    });
    check((standalone || origin.fresh) && locate(host, session, home) === file && status(file).key === key);
    // The standalone accessor can outlive the synchronous request. Recheck
    // the rest of its history too, including any intervening decision.
    if (standalone) check(prefix(file, size).digest("hex") === origin.digest);
    const bytes = Buffer.allocUnsafe(position.length + 1);
    const fd = openSync(file, "r");
    try {
      for (let at = 0; at < bytes.length;) {
        const n = readSync(fd, bytes, at, bytes.length - at, position.offset + at);
        check(n > 0);
        at += n;
      }
    } finally { closeSync(fd); }
    check(createHash("sha256").update(bytes).digest("hex") === position.hash);
    const row = JSON.parse(bytes.toString("utf8"));
    const message = host === "codex" ? row.payload : row.message;
    check(message.role === "user");
    const indices = blocks(message.content).flatMap((block, part) =>
      block.type === (host === "codex" ? "input_image" : "image") ? [part] : []);
    let total = 0;
    const result = picks.map(({ ordinal, part }, i) => {
      check(indices[ordinal] === part);
      const data = pngData(host, message.content[part]);
      check(typeof data === "string" && sha(data) === uploads[i].digest);
      total += data.length;
      check(standalone || total <= 24 * 1024 ** 2);
      const png = Buffer.from(data, "base64");
      check(validPng(data, png));
      decodePng(png);
      return data;
    });
    return status(file).key === key ? result : null;
  } catch { return null; }
}

// Only for an immediate, synchronous fetch after the request's final resolve.
// No transcript, line or decoded image is cached across calls here.
export function readNativeBatch(uploads: NativeTurn["uploads"]): string[] | null {
  return originals(uploads, false);
}

function owner(user: unknown, account: unknown) {
  if (user == null && account == null) return undefined;
  check(token(user) && token(account));
  return { user, account };
}
function projectOf(cwd: unknown): string {
  check(typeof cwd === "string" && isAbsolute(cwd) && lstatSync(cwd).isDirectory());
  return cwd;
}
function blocks(content: unknown): Json[] {
  check(Array.isArray(content) && content.every(p => token(p?.type)));
  return content;
}
function texts(content: Json[], type: string) {
  return content.filter(part => part.type === type).map(part => {
    check(typeof part.text === "string");
    return part.text as string;
  });
}

type Indexed = { id: string; part: number | null; item: number; contentId: string; mime: string | null; pixelSha256: string | null };
function addUpload(turn: NativeTurn, image: Indexed, row: object, origin: Origin) {
  check(image.part !== null && /^[0-9a-f]{64}$/.test(image.contentId));
  const position = positions.get(row)!;
  const supported = image.mime === "image/png" && !!image.pixelSha256 && !!position.png?.has(image.part);
  const upload: Upload = { id: image.id, digest: image.contentId, note: null, supported,
    data: () => originals([upload], true)?.[0] ?? null };
  if (supported) locations.set(upload, { origin, position, part: image.part, ordinal: turn.uploads.length });
  turn.uploads.push(upload);
}

// Only completed replies can describe uploads that already existed in that
// turn. In particular, ignore premature notes naming a future local IMG id.
function finish(session: NativeSession, replies: Map<NativeTurn, string[]>) {
  check(session.turns.length > 0);
  const notes = new Map<string, Notes>();
  const known = new Set<string>();
  session.turns.forEach((turn, i) => {
    check(turn.complete || i === session.turns.length - 1);
    if (!turn.complete) return;
    for (const image of turn.uploads) known.add(image.id);
    for (const text of replies.get(turn) ?? []) addNotes(notes, text, i + 1, id => known.has(id) ? id : null);
  });
  for (const turn of session.turns) for (const image of turn.uploads) {
    image.note = notes.get(image.id)?.line ?? null;
    Object.freeze(image);
  }
  return session;
}

// In Code Mode the tools list only exposes exec. Follow the host's own
// namespace changes, including a removal on resume with the plugin disabled.
function codexNamespace(previous: boolean, message: string) {
  for (const [, body] of message.matchAll(/<tools>\r?\n([\s\S]*?)\r?\n<\/tools>/g)) {
    const lines = body.split(/\r?\n/);
    const action = lines[0];
    const contains = lines.includes("- mcp__codex_attachment_manager");
    if (action === "Deferred tool namespaces:") previous = contains;
    if (contains && action === "Added deferred tool namespaces:") previous = true;
    if (contains && action === "Removed deferred tool namespaces:") previous = false;
  }
  return previous;
}

function codex(origin: Origin, rows: Parsed[], stamp: string): NativeSession {
  const meta = rows[0].payload;
  check(rows[0].type === "session_meta" && meta.id === origin.session &&
    (meta.session_id == null || meta.session_id === origin.session) && isUserThread(meta) &&
    meta.history_base == null && meta.forked_from_thread_id == null && meta.agent_path == null && meta.agent_id == null &&
    (["cli", "vscode", "appServer", "app_server", "desktop"].includes(meta.source) || meta.source?.custom === "desktop"));
  const session: NativeSession = { project: projectOf(meta.cwd), stamp, turns: [],
    owner: owner(meta.creator_user_id, meta.creator_account_id) };
  const started = meta.timestamp ?? rows[0].timestamp;
  if (typeof started === "string" && Number.isFinite(Date.parse(started))) session.startedAt = started;
  const replies = new Map<NativeTurn, string[]>();
  const direct = new Map<number, { row: Parsed; turn: NativeTurn }>();
  const seen = new Set<string>();
  const calls = new Set<string>();
  let turn: NativeTurn | undefined;
  let item = -1;
  let prompt: string | undefined;
  let enabled = false, allowed = false, disabled = false;
  let images: number | undefined;
  let candidates: { row: Parsed; item: number; text: string; images: number }[] = [];
  function commit() {
    if (!turn) return;
    check(prompt !== undefined && !hostMarkup.test(prompt));
    const matches = candidates.filter(c => c.text === prompt && (images === undefined || c.images === images));
    check(matches.length === 1 && (prompt.trim() || matches[0].images));
    turn.prompt = prompt;
    turn.cam = enabled && allowed && !disabled;
    direct.set(matches[0].item, { row: matches[0].row, turn });
  }
  for (const row of rows.slice(1)) {
    const { type, payload: p } = row;
    if (type === "token_usage_record") {
      check(turn && p.thread_id === origin.session && p.turn_id === turn.id &&
        (p.session_id == null || p.session_id === origin.session));
      continue;
    }
    check(!Array.isArray(p) && ["response_item", "event_msg", "turn_context", "world_state"].includes(type));
    if (type === "turn_context") {
      check(turn && (p.turn_id == null || p.turn_id === turn.id) && (p.cwd == null || p.cwd === session.project));
      check(p.disabled_plugin_ids == null || Array.isArray(p.disabled_plugin_ids));
      disabled ||= !!p.disabled_plugin_ids?.some((name: string) => name.split("@")[0] === "codex-attachment-manager");
      allowed = p.turn_id === turn.id && Array.isArray(p.disabled_plugin_ids);
      continue;
    }
    if (type === "event_msg") {
      check(token(p.type) && !/aborted|rollback|rolled_back|compact|^error$|interrupted|cancelled/.test(p.type));
      check(p.thread_id == null || p.thread_id === origin.session);
      if (p.type === "task_started") {
        commit();
        const id = p.turn_id;
        const a = p.turn_attribution;
        check(token(id) && !seen.has(id) && !a?.parent_turn_id && !a?.initiating_agent_path && !a?.turn_trigger &&
          (a?.turn_id == null || a.turn_id === id) && (a?.root_turn_id == null || a.root_turn_id === id));
        seen.add(id);
        turn = { id, prompt: "", uploads: [], complete: false, calls: [] };
        allowed = disabled = false;
        session.turns.push(turn);
        replies.set(turn, []);
        prompt = undefined;
        images = undefined;
        candidates = [];
      }
      check((p.turn_id == null || p.turn_id === turn?.id) && (p.root_turn_id == null || p.root_turn_id === turn?.id));
      if (p.type === "user_message" || (p.type === "item_completed" && p.item.type === "UserMessage")) {
        check(turn && !turn.complete && prompt === undefined);
        if (p.type === "user_message") {
          check(typeof p.message === "string");
          prompt = p.message;
        } else {
          const parts = blocks(p.item.content);
          check(parts.every(part => ["text", "image", "local_image"].includes(part.type)));
          prompt = texts(parts, "text").join("\n");
          images = parts.filter(part => part.type !== "text").length;
        }
      } else if (p.type === "task_complete") {
        check(turn && !turn.complete && p.turn_id === turn.id && !p.error && !p.aborted &&
          replies.get(turn)!.some(text => text.trim()));
        turn.complete = true;
      }
      continue;
    }
    if (type !== "response_item") continue;
    item++;
    const info = p.internal_chat_message_metadata_passthrough;
    check(token(p.type) && p.type !== "compaction" && (info?.turn_id == null || info.turn_id === turn?.id));
    if (p.type === "custom_tool_call" || p.type === "function_call") {
      check(turn && !turn.complete && token(p.call_id) && token(p.name) && !calls.has(p.call_id) &&
        (p.id == null || token(p.id)));
      calls.add(p.call_id);
      turn.calls!.push({ id: p.id ?? "", callId: p.call_id, name: p.name });
    }
    if (p.type !== "message") continue;
    const content = blocks(p.content);
    if (p.role === "developer" && turn && info?.turn_id === turn.id) {
      for (const [i, part] of content.entries()) {
        const origin = info.content_item_metadata?.[i]?.provenance;
        if (info.content_item_kinds?.[i] === "tools.deferred_namespaces" && origin?.type === "tool" &&
            origin.namespace === "tool_search" && part.type === "input_text") enabled = codexNamespace(enabled, part.text);
      }
    }
    if (p.role === "assistant") {
      check(turn && !turn.complete && prompt !== undefined && (p.status == null || p.status === "completed"));
      replies.get(turn)!.push(...texts(content, "output_text"));
    }
    if (p.role !== "user") continue;
    const kinds = info?.content_item_kinds;
    const provenance = info?.content_item_metadata;
    if (kinds && !kinds.every((kind: string) => kind === "user.text" || kind === "user.image")) continue;
    if (provenance && !provenance.every((entry: Json) => entry.provenance?.type === "user")) continue;
    const text = texts(content, "input_text").filter(t => !imageTag.test(t)).join("\n");
    if (hostMarkup.test(text)) continue;
    check(turn && !turn.complete && !replies.get(turn)!.length &&
      (!kinds || kinds.length === content.length) && (!provenance || provenance.length === content.length));
    candidates.push({ row, item, text, images: content.filter(part => part.type === "input_image").length });
  }
  commit();
  check(!disabled);
  const index = buildIndex(origin.session, rows, { strict: true });
  for (const image of index.images) {
    const hit = direct.get(image.item);
    if (!hit || image.source !== "upload" || image.part === null) continue;
    const content = hit.row.payload.content;
    check(content[image.part].type === "input_image");
    if (!fetchedIdIn(content[(image.openTag ?? image.part) - 1]?.text ?? "", true))
      addUpload(hit.turn, image, hit.row, origin);
  }
  for (const { row, turn } of direct.values()) {
    check(turn.uploads.length === row.payload.content.filter((p: Json) => p.type === "input_image").length);
  }
  return finish(session, replies);
}

function claude(origin: Origin, rows: ClaudeRecord[], stamp: string): NativeSession {
  const session: NativeSession = { project: "", stamp, turns: [] };
  const seen = new Set<string>();
  for (const row of rows) {
    check(!row.isSidechain && !row.agentId && !row.forkedFrom && !row.parentSessionId && !row.isCompactSummary &&
      !row.compactMetadata && !row.logicalParentUuid && row.subtype !== "compact_boundary" &&
      (row.sessionId == null || row.sessionId === origin.session));
    if (row.type === "session-owner") {
      const account = owner(row.accountUuid, row.organizationUuid);
      check(account && row.sessionId === origin.session && (!session.owner ||
        (account.user === session.owner.user && account.account === session.owner.account)));
      session.owner = account;
    }
    if (row.type === "user" || row.type === "assistant") {
      session.project ||= projectOf(row.cwd);
      check(row.sessionId === origin.session && row.cwd === session.project && token(row.uuid) &&
        row.message?.role === row.type && (row.parentUuid === null || seen.has(row.parentUuid!)));
    }
    if (row.uuid != null) {
      check(token(row.uuid) && !seen.has(row.uuid));
      seen.add(row.uuid);
    }
  }
  const index = buildClaudeIndex(origin.session, rows);
  const started = index.chain[0]?.timestamp;
  if (typeof started === "string" && Number.isFinite(Date.parse(started))) session.startedAt = started;
  const chain = new Set(index.chain);
  check(rows.every(r => (r.type !== "user" && r.type !== "assistant") || chain.has(r)));
  check(!index.interrupted?.size && !index.skipped?.size);
  const replies = new Map<NativeTurn, string[]>();
  const direct = new Map<ClaudeRecord, NativeTurn>();
  const promptIds = new Set<string>();
  let turn: NativeTurn | undefined;
  for (const row of index.chain) {
    const content = row.message?.content;
    if (row.type === "assistant") {
      check(turn && !row.isMeta && !row.isApiErrorMessage && !row.error && (!row.madeBy || row.madeBy === "model"));
      const parts = blocks(content);
      const text = texts(parts, "text");
      replies.get(turn)!.push(...text);
      const reason = row.message.stop_reason;
      check(reason == null || reason === "tool_use" || reason === "end_turn");
      turn.complete = reason === "end_turn" && text.some(t => t.trim()) && !parts.some(p => p.type === "tool_use");
      continue;
    }
    if (row.type !== "user") continue;
    check(row.origin?.kind !== "peer" && !row.sender && (!row.rowSource || row.rowSource === "local"));
    if (!isPrompt(row) || row.isMeta) {
      if (row.toolUseResult !== undefined || Array.isArray(content) && content.some(p => p.type === "tool_result")) {
        check(turn);
        turn.complete = false;
      }
      continue;
    }
    const parts = typeof content === "string" ? [{ type: "text", text: content }] : blocks(content);
    check(parts.every(p => p.type === "text" || p.type === "image"));
    const prompt = texts(parts, "text").filter(t => !hostMarkup.test(t)).join("\n");
    const count = parts.filter(p => p.type === "image").length;
    check(prompt.trim() || count);
    turn = { id: row.uuid!, prompt, uploads: [], complete: false };
    if (row.promptId != null) {
      check(token(row.promptId) && !promptIds.has(row.promptId));
      promptIds.add(row.promptId);
      turn.promptId = row.promptId;
    }
    session.turns.push(turn);
    direct.set(row, turn);
    replies.set(turn, []);
  }
  for (const image of index.images) {
    const row = index.chain[image.item];
    const hit = direct.get(row);
    if (!hit || image.source !== "upload" || image.part === null) continue;
    check(row.uuid === image.recordUuid && row.message.content[image.part].source?.type === "base64" &&
      !fetchedIdIn(row.message.content[image.part - 1]?.text ?? "", true));
    addUpload(hit, image, row, origin);
  }
  for (const [row, turn] of direct) if (Array.isArray(row.message.content)) {
    check(turn.uploads.length === row.message.content.filter((p: Json) => p.type === "image").length);
  }
  return finish(session, replies);
}

export function nativeSession(host: Host, session: string, home: string, budget = nativeReadBudget()): NativeSession | null {
  try {
    const file = locate(host, session, home);
    const { key, size, digest, rows } = snapshot(host, file, budget);
    const origin = { host, session, home, file, key, size, digest, fresh: true };
    queueMicrotask(() => { origin.fresh = false; });
    const stamp = sha(JSON.stringify([host, session, file, key, digest]));
    const result = host === "codex" ? codex(origin, rows as Parsed[], stamp) : claude(origin, rows as ClaudeRecord[], stamp);
    return status(file).key === key ? result : null;
  } catch { return null; }
}
