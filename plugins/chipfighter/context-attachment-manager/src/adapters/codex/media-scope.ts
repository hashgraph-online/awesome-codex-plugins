// A user grant identifies a physical project and its local Codex owner. Each
// read separately requires an active main turn and an unambiguous host call.
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { unambiguousJson } from "../protocols/json-fields.ts";
import { isUtf8 } from "node:buffer";
import { createHash, type Hash } from "node:crypto";
import { closeSync, fstatSync, lstatSync, openSync, readSync, realpathSync, type BigIntStats } from "node:fs";
import { isAbsolute, relative } from "node:path";
import { isDeepStrictEqual } from "node:util";
import { locateNativeSession } from "../../core/handoff/location.ts";
import { READ_HISTORY } from "../../core/read-loop.ts";
import type { MediaProject, MediaScope } from "../../core/media/types.ts";
import { THREAD_ID } from "../../core/selection.ts";
import { isUserThread } from "./binding.ts";
import { PLUGIN, PLUGIN_ID, SERVER_NAME } from "./install.ts";
import { nativeOwner } from "./native-boundary.ts";

type Json = Record<string, any>;

// Engine evidence only. The caller verifies the first-party route and account,
// current automatic selection and complete request prefix.
// meta is the original MCP _meta. No field here comes from tool arguments.
export type CodexMediaEvidence = {
  official: true; automatic: true; account: string;
  thread: string; session: string; turn: string; meta: Json;
  itemId: string; callId: string; cutoff: number; action?: string;
};

const record = (v: unknown): v is Json => !!v && typeof v === "object" && !Array.isArray(v);
const token = (s: unknown): s is string => typeof s === "string" && /^[\w.:@-]{1,256}$/.test(s);
const hash = (...fields: string[]) => createHash("sha256").update(JSON.stringify(fields)).digest("hex");
function check(ok: unknown): asserts ok {
  if (!ok) throw new Error("unverified Codex media scope");
}

function physical(dir: string) {
  check(typeof dir === "string" && isAbsolute(dir) && !dir.split(/[\\/]/).includes("..") &&
    !/^[\\/]{2}/.test(dir) && (process.platform !== "win32" || /^[a-z]:[\\/]/i.test(dir)));
  const path = realpathSync.native(dir);
  check(!relative(dir, path) && lstatSync(dir).isDirectory());
  return path;
}

function main(source: Json, thread: string, projectCall = false) {
  if (projectCall) {
    check(nativeOwner(thread, source) && source.history_base == null);
    return;
  }
  check(["threadId", "thread_id", "sessionId", "session_id"].every(k => !(k in source) || source[k] === thread) &&
    ["forked_from_id", "forked_from_thread_id", "parent_thread_id", "parent_turn_id", "subagent_kind",
      "x-codex-parent-thread-id", "x-openai-subagent", "initiating_agent_path", "turn_trigger",
      "agent_id", "agent_path", "history_base"].every(k => source[k] == null));
}

function projectOf(home: string, thread: string, p: Json, projectCall = false): MediaProject {
  main(p, thread, projectCall);
  check(p.id === thread && isUserThread(p) && (["cli", "vscode", "appServer", "app_server", "desktop"].includes(p.source) ||
    (p.source?.custom === "desktop" && Object.keys(p.source).length === 1)));
  check(token(p.creator_user_id) && token(p.creator_account_id));
  const profile = lstatSync(home, { bigint: true });
  const actor = hash("cam/media/v1/codex/actor", home, String(profile.dev), String(profile.ino),
    String(profile.birthtimeNs), p.creator_user_id, p.creator_account_id);
  return { host: "codex", actor, project: physical(p.cwd) };
}

const identity = (s: BigIntStats) => [s.dev, s.ino, s.birthtimeNs].join(":");
function stamp(s: BigIntStats) {
  check(s.isFile() && s.nlink === 1n && s.ino && s.size > 0n);
  return [identity(s), s.size, s.ctimeNs, s.mtimeNs].join(":");
}

// Read just the bounded session header for project setup. At call time the
// entire stream must be checked for conflicting IDs and later cancellations.
// Older turns are streamed, including on a cold, image-heavy rollout.
function* rows(fd: number, size: number, headerOnly: boolean, chain?: Hash) {
  const limit = headerOnly ? 4 * 1024 ** 2 : 256 * 1024 ** 2;
  check(headerOnly || size <= limit);
  const end = Math.min(size, limit);
  const block = Buffer.allocUnsafe(Math.min(end, headerOnly ? 16 * 1024 : 256 * 1024));
  let pieces: Buffer[] = [], start = 0, count = 0;
  for (let pos = 0; pos < end;) {
    const n = readSync(fd, block, 0, Math.min(block.length, end - pos), pos);
    check(n > 0);
    const chunk = block.subarray(0, n);
    let from = 0;
    for (let i = chunk.indexOf(10); i >= 0; i = chunk.indexOf(10, from)) {
      const tail = chunk.subarray(from, i);
      const line = pieces.length ? Buffer.concat([...pieces, tail]) : tail;
      check(++count <= 100_000 && line.length <= (count === 1 ? 4 : 32) * 1024 ** 2 && isUtf8(line));
      const row = JSON.parse(line.toString("utf8"));
      check(record(row) && token(row.type) && record(row.payload));
      if (chain && row.type === "response_item") chain.update(line).update("\n");
      yield row;
      pieces = [];
      from = i + 1;
      start = pos + from;
    }
    pos += n;
    check(pos - start <= 32 * 1024 ** 2);
    if (from < n) pieces.push(Buffer.from(chunk.subarray(from)));
  }
  check(start === size);
}

type Turn = Pick<CodexMediaEvidence, "thread" | "turn" | "account"> & { through?: number; projectTool?: string };
type HostCall = { item: Json; output?: Json; cutoff: number };

function claims(p: Json, e: Turn, cwd: string) {
  main(p, e.thread, !!e.projectTool);
  check(["turn_id", "turnId"].every(k => !(k in p) || p[k] === e.turn) &&
    ["plugin_id", "pluginId"].every(k => !(k in p) || p[k] === PLUGIN_ID) &&
    (p.root_turn_id == null || p.root_turn_id === e.turn) && (!("cwd" in p) || p.cwd === cwd));
}

function verifyMeta(m: Json, e: Turn, cwd: string) {
  const turn = m["x-codex-turn-metadata"];
  check(record(turn) && m.threadId === e.thread && m.plugin_id === PLUGIN_ID &&
    token(m.itemId) && token(m.callId) && turn.thread_id === e.thread &&
    turn.session_id === e.thread && turn.turn_id === e.turn);
  for (const p of [m, turn]) {
    claims(p, e, cwd);
    check(["itemId", "item_id"].every(k => !(k in p) || p[k] === m.itemId) &&
      ["callId", "call_id"].every(k => !(k in p) || p[k] === m.callId));
  }
}

// The host can send a full listing before turn_context, then only deltas on
// resume. Never treat a quoted list in another developer or user block as one.
function namespaceUpdate(previous: boolean, p: Json, e: Turn, cwd: string, turn?: string) {
  const info = p.internal_chat_message_metadata_passthrough;
  if (!turn || p.type !== "message" || p.role !== "developer" || info?.turn_id !== turn ||
      !Array.isArray(p.content) || !Array.isArray(info.content_item_kinds) ||
      !Array.isArray(info.content_item_metadata)) return previous;
  for (const [i, part] of p.content.entries()) {
    const origin = info.content_item_metadata[i]?.provenance;
    if (info.content_item_kinds[i] !== "tools.deferred_namespaces" || origin?.type !== "tool" ||
        origin.namespace !== "tool_search" || part?.type !== "input_text" || typeof part.text !== "string") continue;
    const source = { ...e, turn };
    claims(p, source, cwd);
    claims(info, source, cwd);
    const lines = part.text.trim().split(/\r?\n/);
    if (lines[0] !== "<tools>" || lines.at(-1) !== "</tools>" || lines.indexOf("</tools>") !== lines.length - 1) return false;
    const contains = lines.includes("- mcp__" + SERVER_NAME);
    if (lines[1] === "Deferred tool namespaces:") previous = contains;
    else if (lines[1] === "Added deferred tool namespaces:") previous ||= contains;
    else if (lines[1] === "Removed deferred tool namespaces:") previous &&= !contains;
    else return false;
  }
  return previous;
}

function supported(p: Json, name = "cam_listen") {
  if (p.type === "custom_tool_call") return p.name === "exec" && (p.namespace == null || p.namespace === "functions");
  return p.type === "function_call" &&
    ((p.name === name && (p.namespace == null || p.namespace === "mcp__" + SERVER_NAME)) ||
      (p.name === "mcp__" + SERVER_NAME + "__" + name && p.namespace == null));
}

function verifyItem(p: Json, e: Turn, cwd: string) {
  check(p.role == null && (p.status == null || p.status === "completed") && !p.error && !p.isError && !p.is_error);
  claims(p, e, cwd);
  const info = p.internal_chat_message_metadata_passthrough;
  if (info != null) {
    check(record(info));
    claims(info, e, cwd);
  }
}

// The MCP lookup keeps just its pending item. A send needs all eligible pairs
// in this turn. In either case, count ID collisions over the whole rollout.
function scan(history: Iterable<Json>, e: Turn, cwd: string, meta?: Json, chain?: Hash) {
  check(token(e.turn));
  // A linked WS response is only meaningful on the same host prefix.
  // rows hashes the original bytes without re-encoding large image fields.
  let prior: string | undefined;
  if (meta) verifyMeta(meta, e, cwd);
  const calls = new Map<string, HostCall>();
  const tail: string[] = [];
  let pending: string | undefined;
  const ids = new Map<string, number>(), seen = new Set<string>();
  let current: string | undefined, enabled = false, namespace = false, index = -1;
  for (const { type, payload: p } of history) {
    check(["response_item", "event_msg", "turn_context", "world_state", "token_usage_record", "compacted"].includes(type));
    if (type === "event_msg") {
      check(token(p.type) && !/rollback|rolled_back/.test(p.type));
      if (p.type === "task_started") {
        check(current !== e.turn && token(p.turn_id));
        current = p.turn_id;
        if (current === e.turn && p.turn_attribution != null) {
          check(record(p.turn_attribution));
          claims(p.turn_attribution, e, cwd);
        }
      }
      if (current === e.turn) {
        claims(p, e, cwd);
        check(!/aborted|compact|^error$|interrupted|cancelled|task_complete|entered_review_mode/.test(p.type));
      } else if (p.type === "task_complete" || p.type === "turn_aborted") current = undefined;
    }
    const active = current === e.turn;
    if (active && type === "token_usage_record") claims(p, e, cwd);
    if (type === "compacted" || (type === "response_item" && isCompactionItem(p))) {
      check(!active);
      namespace = false;
    }
    if (type === "turn_context") {
      const allowed = Array.isArray(p.disabled_plugin_ids) &&
        p.disabled_plugin_ids.every((id: unknown) => token(id) && id.split("@")[0] !== PLUGIN);
      if (!allowed) namespace = false;
      if (active || p.turn_id === e.turn) {
        claims(p, e, cwd);
        check(active && p.turn_id === e.turn && allowed);
        enabled = true;
      }
    }
    if (type !== "response_item") continue;
    index++;
    if (chain && index === e.through) prior = chain.copy().digest("hex");
    check(token(p.type));
    if (!meta) namespace = namespaceUpdate(namespace, p, e, cwd, current);
    // Only serial calls with a recorded result can form a continuous
    // comparison. Never count parallel calls or cross a user intervention.
    if (!meta && active && enabled && p.type !== "reasoning") {
      if (pending && p.call_id === pending && p.type === "custom_tool_call_output") {
        tail.push(pending);
        if (tail.length > READ_HISTORY) tail.shift();
        pending = undefined;
      } else {
        if (pending || !supported(p)) tail.length = 0;
        pending = p.type === "custom_tool_call" && supported(p) ? p.call_id : undefined;
      }
    }
    if (token(p.id)) ids.set(p.id, (ids.get(p.id) ?? 0) + 1);
    if (!token(p.call_id)) continue;
    const id = p.call_id;
    const repeated = seen.has(id);
    seen.add(id);
    if (!active || !enabled) continue;
    const call = calls.get(id);
    if (call) {
      check(!meta && !call.output && p.type === call.item.type + "_output" &&
        (p.id == null || token(p.id)) && (typeof p.output === "string" || Array.isArray(p.output)));
      verifyItem(p, e, cwd);
      call.output = p;
    } else if ((!meta || p.id === meta.itemId) && token(p.id) && supported(p, e.projectTool)) {
      check(!repeated);
      verifyItem(p, e, cwd);
      calls.set(id, { item: p, cutoff: index });
    }
  }
  check(enabled);
  for (const { item, output } of calls.values()) {
    check(ids.get(item.id) === 1 && (output?.id == null || ids.get(output.id) === 1));
    // Code Mode's nested callId is independent of the outer exec call_id.
    if (meta && meta.callId !== item.call_id) check(item.type === "custom_tool_call" && !seen.has(meta.callId));
  }
  if (meta) check(calls.size === 1);
  return { calls, tail: pending ? [] : tail, namespace, cutoff: Math.max(0, index), prior, digest: chain?.digest("hex") };
}

function read(home: string, thread: string, e?: Turn, meta?: Json, panel = false) {
  try {
    check(typeof thread === "string" && THREAD_ID.test(thread));
    const profile = physical(home);
    const file = locateNativeSession("codex", thread, profile);
    const before = stamp(lstatSync(file, { bigint: true }));
    const fd = openSync(file, "r");
    try {
      const s = fstatSync(fd, { bigint: true });
      check(stamp(s) === before);
      const chain = e?.through === undefined ? undefined : createHash("sha256");
      const history = rows(fd, Number(s.size), !e && !panel, chain);
      const first = history.next();
      check(!first.done && first.value.type === "session_meta");
      const header = first.value;
      const project = projectOf(profile, thread, header.payload, !!e?.projectTool);
      if (e) check(e.account === header.payload.creator_account_id);
      const state = e && scan(history, e, header.payload.cwd, meta, chain);
      let panelCutoff = -1;
      if (panel) for (const row of history) {
        check(row.type !== "session_meta" && !(row.type === "event_msg" && /rollback|rolled_back/.test(row.payload.type)));
        if (row.type === "response_item") panelCutoff++;
      }
      check(stamp(fstatSync(fd, { bigint: true })) === before && stamp(lstatSync(file, { bigint: true })) === before);
      const window = hash("cam/media/v1/codex/window", project.actor, thread, file, identity(s), JSON.stringify(header));
      return { project, window, state, panelCutoff };
    } finally { closeSync(fd); }
  } catch {
    // Never forward filesystem paths, raw identifiers or malformed JSON.
    throw new Error("unverified Codex media scope");
  }
}

export function codexProject(home: string, thread: string): MediaProject {
  return read(home, thread).project;
}

// A direct invocation has its own arguments in the rollout. In Code Mode
// the host binds the nested call to the pending exec via itemId instead.
export function codexProjectCall(home: string, projectTool: string, args: Json, meta: Json, account: string) {
  check(/^cam_project_(?:list|read|publish|decide)$/.test(projectTool));
  const thread = meta.threadId, turn = meta["x-codex-turn-metadata"]?.turn_id;
  const { project, item } = pending(home, { thread, turn, account, projectTool }, meta);
  if (item.type === "function_call") {
    check(typeof item.arguments === "string" && isDeepStrictEqual(JSON.parse(item.arguments), args) &&
      unambiguousJson(item.arguments, args));
  }
  return { ...project, session: thread, turn, call: meta.callId };
}

// The local panel may open after a turn has ended. Its history bound is
// read from its own main thread. It can never authorize a model request.
export function videoPanelScope(home: string, thread: string): MediaScope {
  const { project, window, panelCutoff } = read(home, thread, undefined, undefined, true);
  return { ...project, thread, window, turn: "panel", cutoff: Math.max(0, panelCutoff) };
}

export function audioHistory(home: string, thread: string, turn: string, account: string, through?: number) {
  const { project, window, state } = read(home, thread, { thread, turn, account, through });
  check(state);
  const { calls, tail, namespace, cutoff } = state;
  const scope: MediaScope = { ...project, thread, turn, window, cutoff };
  return { scope, calls, tail, namespace, ...(through !== undefined ? { prior: state.prior, digest: state.digest } : {}) };
}

// Bind an issued group to the exact original host action across reconnects,
// even if identical identifiers reappear at the same position.
export const actionDigest = (item: Json) => hash("cam/audio/action", JSON.stringify(item));

function pending(home: string, e: Turn, meta: Json) {
  check(record(meta));
  const { project, window, state } = read(home, e.thread, e, meta);
  const pair = state?.calls.entries().next().value;
  check(pair);
  const [callId, { cutoff, item }] = pair;
  return { project, window, cutoff, callId, item };
}

// Called only after the engine has verified the route and automatic selection.
export function audioEvidence(home: string, thread: string, turn: string, account: string, meta: Json,
    bind = false): CodexMediaEvidence {
  const { cutoff, callId, item } = pending(home, { thread, turn, account }, meta);
  return { official: true, automatic: true, thread, session: thread, turn, account, meta,
    itemId: meta.itemId, callId, cutoff, ...(bind ? { action: actionDigest(item) } : {}) };
}

// Preparation only. The caller still checks the live engine capability and
// grant generation before reading, then the result position before sending.
export function codexMediaScope(home: string, e: CodexMediaEvidence): MediaScope {
  check(record(e) && e.official === true && e.automatic === true && e.session === e.thread && e.itemId === e.meta?.itemId);
  const { thread, turn, account } = e;
  const { project, window, cutoff, callId, item } = pending(home, { thread, turn, account }, e.meta);
  check(callId === e.callId && cutoff === e.cutoff);
  if (e.action !== undefined) check(e.action === actionDigest(item));
  return { ...project, thread: e.thread, turn: e.turn, window, cutoff };
}
