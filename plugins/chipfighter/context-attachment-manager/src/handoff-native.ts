// Strict, read-only view of one native main session. Panel readers can skip a
// damaged row or follow a fork. A cross-host reference must do neither.
import { isUtf8 } from "node:buffer";
import { createHash } from "node:crypto";
import { closeSync, lstatSync, openSync, readSync } from "node:fs";
import { isAbsolute } from "node:path";
import { locateNativeSession as locate } from "./core/handoff/location.ts";
import { nativeReadBudget, validPng, type NativeSession, type NativeTurn } from "./core/handoff/native.ts";
import type { Upload } from "./core/handoff/registry.ts";
import { buildClaudeIndex, compactRecord, isPrompt, type ClaudeImage, type ClaudeRecord } from "./adapters/claude/claude-index.ts";
import { directOwner } from "./adapters/codex/native-boundary.ts";
import { codexSession, isAgentMetadata, type SessionPage } from "./adapters/codex/session-chain.ts";
import { buildIndex, compactRolloutRecord, type Parsed } from "./adapters/codex/thread-index.ts";
import { hostMarkup, imageTag } from "./adapters/protocols/handoff.ts";
import { record, unambiguousJson } from "./adapters/protocols/json-fields.ts";
import { fetchedIdIn } from "./core/images.ts";
import { readLines } from "./core/jsonl.ts";
import { LruCache } from "./core/memory.ts";
import { addNotes, type Notes } from "./core/notes.ts";
import { decodePng } from "./core/png.ts";

type Host = "codex" | "claude";
type Json = Record<string, any>;
export { nativeReadBudget, type NativeSession, type NativeTurn };
type Budget = ReturnType<typeof nativeReadBudget>;

const token = (s: unknown): s is string => typeof s === "string" && /^[\w.:@-]{1,256}$/.test(s);
const sha = (s: string) => createHash("sha256").update(s).digest("hex");
function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("unverified native session");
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
type Position = { file: string; offset: number; length: number; png?: Set<number>; results?: Set<string>; hash?: string };
type Snapshot = {
  key: string; size: number; digest: string; weight: number;
  rows: (Parsed | ClaudeRecord)[];
  header?: string;
  firstOrdinal?: number;
  ambiguous?: boolean;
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
function checkBudget(budget: Budget, files: number, bytes: number) {
  if (budget.exceeded || budget.files + files > 33 || bytes > budget.remaining) {
    budget.exceeded = true;
    throw new Error("handoff read budget exceeded");
  }
}
function snapshot(file: string, budget: Budget, page?: SessionPage) {
  const host = page ? "codex" : "claude";
  const physical = status(file);
  const key = physical.key, size = page?.end ?? physical.size;
  check(!page || page.key === key && size > 0 && size <= physical.size);
  checkBudget(budget, 1, size);
  budget.remaining -= size;
  budget.files++;
  const old = snapshots.get(file);
  if (old?.key === key && old.size === size) {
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
    const text = line.toString("utf8");
    const raw = JSON.parse(text);
    check(token(raw?.type));
    const message = host === "codex" ? raw.payload : raw.message;
    const position: Position = { file, offset, length: line.length };
    if (message?.role === "user" && Array.isArray(message.content)) {
      message.content.forEach((block: Json, part: number) => {
        const data = pngData(host, block);
        if (data && validPng(data)) (position.png ??= new Set()).add(part);
        if (host === "claude" && block?.type === "tool_result" && Array.isArray(block.content)) {
          block.content.forEach((inner: Json, sub: number) => {
            const data = pngData(host, inner);
            if (data && validPng(data)) (position.results ??= new Set()).add(part + ":" + sub);
          });
        }
      });
      if (position.png) position.hash = createHash("sha256").update(line).update("\n").digest("hex");
    }
    let record: Parsed | ClaudeRecord;
    if (page) {
      check(unambiguousJson(text, raw));
      if ("ordinal" in raw) {
        check(Number.isSafeInteger(raw.ordinal));
        next.firstOrdinal ??= raw.ordinal - next.rows.length;
        check(raw.ordinal === next.firstOrdinal + next.rows.length);
      }
      // compactRolloutRecord drops envelope fields, including the owner.
      if (raw.type === "inter_agent_communication_metadata") check(isAgentMetadata(raw, page.header.payload.id));
      if (offset === 0) next.header = sha(JSON.stringify(raw));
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
      if (!unambiguousJson(text, raw)) next.ambiguous = true;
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

type Origin = {
  host: Host; session: string; fresh: boolean;
  current: () => boolean; verify: () => boolean; unchanged: () => boolean;
};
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
    const { host } = origin;
    const picks = uploads.map(upload => {
      const where = locations.get(upload);
      check(upload.note && upload.supported && where?.origin === origin && where.position === position);
      return where;
    });
    check((standalone || origin.fresh) && origin.current());
    // The standalone accessor can outlive the synchronous request. Recheck
    // the rest of its history too, including any intervening decision.
    if (standalone) check(origin.verify());
    const bytes = Buffer.allocUnsafe(position.length + 1);
    const fd = openSync(position.file, "r");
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
    return origin.unchanged() ? result : null;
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

function mainTask(thread: string, payload: unknown, turn?: string) {
  return record(payload) && directOwner(thread, payload, turn);
}

function codex(origin: Origin, rows: Parsed[], stamp: string): NativeSession {
  const meta = rows[0].payload;
  check(rows[0].type === "session_meta" && meta.id === origin.session && mainTask(origin.session, meta));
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
    if (type === "inter_agent_communication_metadata") continue; // Checked before compaction.
    const active = type === "event_msg" && p.type === "task_started" ? p.turn_id : turn?.id;
    check(mainTask(origin.session, p, active) &&
      (p.turn_attribution == null || mainTask(origin.session, p.turn_attribution, active)));
    if (type === "token_usage_record") {
      check(turn && p.thread_id === origin.session && p.turn_id === turn.id &&
        (p.session_id == null || p.session_id === origin.session));
      continue;
    }
    check(["response_item", "event_msg", "turn_context", "world_state"].includes(type));
    if (type === "turn_context") {
      check(turn && (p.turn_id == null || p.turn_id === turn.id) && (p.cwd == null || p.cwd === session.project));
      check(p.disabled_plugin_ids == null || Array.isArray(p.disabled_plugin_ids));
      disabled ||= !!p.disabled_plugin_ids?.some((name: string) => name.split("@")[0] === "codex-attachment-manager");
      allowed = p.turn_id === turn.id && Array.isArray(p.disabled_plugin_ids);
      continue;
    }
    if (type === "event_msg") {
      check(token(p.type) && !/aborted|rollback|rolled_back|compact|^error$|interrupted|cancelled/.test(p.type));
      if (p.type === "task_started") {
        commit();
        const id = p.turn_id;
        check(token(id) && !seen.has(id));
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
    check(token(p.type) && p.type !== "compaction" && (info == null ||
      mainTask(origin.session, info, turn?.id) && (info.turn_id == null || info.turn_id === turn?.id)));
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
    // A flat desktop video result can resemble an ordinary PNG upload.
    // Never authorize individual frames via the visual handoff grant.
    check(!index.nativeVideoKeys?.has(image.key));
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

function claude(origin: Origin, rows: ClaudeRecord[], stamp: string) {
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
  return { view: finish(session, replies), index };
}

function grant(host: Host, session: string, current: () => boolean, verify: () => boolean, unchanged = current): Origin {
  const origin = { host, session, current, verify, unchanged, fresh: true };
  queueMicrotask(() => { origin.fresh = false; });
  return origin;
}

function codexSource(session: string, home: string, budget: Budget) {
  checkBudget(budget, 1, 1);
  const { pages, current } = codexSession(home, session);
  checkBudget(budget, pages.length, pages.reduce((sum, page) => sum + page.end, 0));
  const rows: Parsed[] = [];
  let ordinal = 0, weight = 0;
  const ranges = pages.map((page, index) => {
    const trigger = page.header.payload.turn_trigger;
    check(trigger == null || trigger === "composer");
    const part = snapshot(page.file, budget, page);
    check(part.header === sha(JSON.stringify(page.header)) && part.rows[0]?.type === "session_meta");
    check(part.firstOrdinal === undefined || part.firstOrdinal === ordinal);
    // The native ordinal counts every header. Only the first establishes
    // the session here. Later headers must not restart an in-progress turn.
    ordinal += part.rows.length;
    weight += part.weight;
    check(ordinal <= 100_000 && weight <= 128 * 1024 ** 2 &&
      (page.ordinal === undefined || page.ordinal === ordinal));
    for (let i = index ? 1 : 0; i < part.rows.length; i++) rows.push(part.rows[i] as Parsed);
    return { file: page.file, key: page.key, end: page.end, digest: part.digest };
  });
  const origin = grant("codex", session, current,
    () => ranges.every(r => prefix(r.file, r.end).digest("hex") === r.digest));
  return { origin, rows, stamp: sha(JSON.stringify(["codex", session, ranges])) };
}

function claudeSource(session: string, home: string, budget: Budget) {
  const file = locate("claude", session, home);
  const { key, size, digest, rows, ambiguous } = snapshot(file, budget);
  const unchanged = () => status(file).key === key;
  const origin = grant("claude", session, () => locate("claude", session, home) === file && unchanged(),
    () => prefix(file, size).digest("hex") === digest, unchanged);
  const stamp = sha(JSON.stringify(["claude", session, file, key, digest]));
  return { origin, rows, stamp, ambiguous };
}

// Review can re-open a specific indexed PNG even without a feature note.
// Keep its access separate from the original handoff's labelled batch grant.
export function claudeEvidence(home: string, session: string, budget: Budget) {
  const { origin, rows, stamp, ambiguous } = claudeSource(session, home, budget);
  check(!ambiguous);
  const evidence = claude(origin, rows as ClaudeRecord[], stamp);
  check(origin.unchanged());
  const current = () => origin.current() && origin.verify() && origin.unchanged();
  const resultPng = (image: ClaudeImage) =>
    !!positions.get(evidence.index.chain[image.item])?.results?.has(image.part + ":" + image.sub);
  return { ...evidence, current, resultPng };
}

export function nativeSession(host: Host, session: string, home: string, budget = nativeReadBudget()): NativeSession | null {
  try {
    check(host === "codex" || host === "claude");
    const { origin, rows, stamp } = host === "codex" ? codexSource(session, home, budget) : claudeSource(session, home, budget);
    const result = host === "codex" ? codex(origin, rows as Parsed[], stamp) : claude(origin, rows as ClaudeRecord[], stamp).view;
    return origin.unchanged() ? result : null;
  } catch { return null; }
}
