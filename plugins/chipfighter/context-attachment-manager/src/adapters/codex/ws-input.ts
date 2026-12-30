// Managed Responses connection. The caller owns the socket and
// binds a prefix to the exact completed response_id. Never retain the wire
// input, tool text or inline image data between requests.
import { createHash } from "node:crypto";
import { hasUnsafeInteger } from "../../core/engine/transport.ts";
import { knownImageDigest } from "../../core/images.ts";
import type { CheckOmissions } from "./request-reader.ts";
import { inTurnOut, KEEP_IN_TURN } from "../../core/session.ts";
import type { Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { rewriteItems } from "../protocols/openai-responses/rewrite.ts";
import { isUserThread } from "./binding.ts";
import { currentAlias, rewriteIndexedInput } from "./engine.ts";
import { pureGeneration } from "./generated.ts";
import { changesReaderTools, liveReader } from "./history-readers.ts";
import { currentLang } from "./language.ts";
import { canonicalSelection } from "./recalled.ts";
import { requestIndex } from "./request-index.ts";
import { rolloverIndex } from "./screenshot-groups.ts";
import { effectiveSelection } from "./selection.ts";
import { buildIndex, readVerifiedThreadHistory, sessionMetaOf, type Parsed, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;
export type WsContext = {
  threadId: string; turnId: string; sessionsDir: string; dir: string;
  // A conflicting socket or frame identity disables native reader policies.
  native?: boolean;
  calls?: readonly string[];
  featureAfterTools?: boolean;
  // Supplied by the bridge, never by a client frame. Decoded bytes.
  replayLimit?: number;
  // Decoded full replay budget supplied by the host, independent of the raw decoder.
  fullLimit?: number;
  stageReplay?: (confirm: () => void) => void;
  confirmedOnly?: boolean;
  checkOmissions?: CheckOmissions;
  // In-memory transport experiment only. Never take policy from JSON.
  deferBatch?: (info:{replayBytes:number; active:number; retiring:number})=>boolean;
  // Only an isolated embedding can request a list of eligible wire parts.
  // Object identity survives insertion of labels. Never store it in WsPrefix.
  generated?: WeakSet<object>;
};
export type WsPrefix = {
  threadId: string; turnId: string; selection: string; features: boolean; sharedInstructions: boolean;
  through: number; attemptedImage: boolean; screenshots: string[][]; retired: number; imageChain: string;
  replayBytes: number; fixedBytes: number;
  // Current-turn screenshots already replaced in a confirmed full replay.
  // Independent of the normal 15/25/... schedule and its retry fingerprint.
  omitted?: ReadonlySet<string>;
  // Only when this prefix relies on a reader for archived images or drafts.
  readerTools?: string;
  generatedReader?: "explicit" | "deferred";
  // Only a completed, unmodified text response on this very socket can
  // fill in answer. No transcript or response ID is kept in this proof.
  text?: { settings:string; request:string; answer?:string };
  pages: { at: number; record: WeakRef<Parsed> }[];
};
export type WsResult = { ok: true; text: string; report: Json; prefix: WsPrefix } | { ok: false; reason: string };
type Payload = { ok: true; changed: boolean; json: Json; report: Json; prefix: WsPrefix } | { ok: false; reason: string; batch?: string };
const reject = (reason: string) => ({ ok: false as const, reason });
const pending = () => reject("rollout pending");
const fingerprint = (value: Selection | unknown[]) => createHash("sha256").update(JSON.stringify(value)).digest("hex");
// A full request may legitimately match an older rollout snapshot. For this
// retry, require the exact boundary and ordered groups of the rejected delta.
export function batchFingerprint({ threadId, turnId, selection, through, screenshots, retired, imageChain }:
    Pick<WsPrefix, "threadId" | "turnId" | "selection" | "through" | "screenshots" | "retired" | "imageChain">) {
  return fingerprint([threadId, turnId, selection, through, screenshots, retired, imageChain]);
}
function sameHistory(prefix: WsPrefix, history: Parsed[]) {
  return history.length >= prefix.through && prefix.pages.every(({ at, record }) => record.deref() === history[at]);
}
export function stillSelected(ctx: Pick<WsContext, "threadId" | "sessionsDir" | "dir">, prefix: WsPrefix) {
  return prefix.selection === fingerprint(effectiveSelection(ctx.threadId, ctx.sessionsDir, ctx.dir));
}
const call = (item: Json) => item.type === "function_call" || item.type === "custom_tool_call";
// Predict a convenient time to reconnect, never permission to omit data.
// If the tool fails or merely mentions display code, try at most once per
// visible turn. A surprise result can still fall back before submission.
export function mayDisplayImage(item: Json): boolean {
  return call(item) && (["view_image", "imagegen", "image_gen__imagegen"].includes(item.name) ||
    (item.name === "exec" && typeof item.input === "string" && /\b(?:image|generatedImage)\s*\(/.test(item.input)));
}
const output = (item: Json) => item.type === "function_call_output" || item.type === "custom_tool_call_output";
const action = (item: Json) => call(item) || item.role === "assistant";
const same = (a: ImageRef, b: ImageRef) => a.key === b.key && a.contentId === b.contentId && a.mime === b.mime && a.fetchedId === b.fetchedId;

// findImages intentionally ignores unrecognized URLs. A managed continuation
// must distinguish those from output with no images to label.
function imageCount(input: Json[]) {
  let count = 0;
  for (const item of input) {
    if (item.type === "image_generation_call" && item.result) count++;
    const parts = item.type === "message" ? item.content : item.output;
    if (Array.isArray(parts)) for (const p of parts) if (p?.type === "input_image" || p?.type === "output_image") count++;
  }
  return count;
}

// Lower bound for rebuilding the raw client history, before CAM can shrink
// anything. Count required fields only. No JSON copy or scan of Base64 data.
// Model actions missing from deltas and the request envelope are extra.
function replayFloor(input: Json[]) {
  let bytes=0;
  for (const item of input) {
    const parts = item.type === "message" ? item.content : item.output;
    if (typeof parts === "string") bytes += Buffer.byteLength(parts);
    if (!Array.isArray(parts)) continue;
    bytes += '{"type":"","output":[]}'.length + item.type.length;
    for (const p of parts) {
      if (typeof p?.text === "string") bytes += Buffer.byteLength(p.text);
      if (p?.type === "input_image" || p?.type === "output_image") {
        const digest = knownImageDigest(p);
        const chars = digest?.mime && digest.base64Chars ? 13 + digest.mime.length + digest.base64Chars :
          typeof p.image_url === "string" ? p.image_url.length : 0;
        if (chars) bytes += '{"type":"","image_url":""}'.length + p.type.length + chars;
      }
    }
  }
  return bytes;
}

// Textual results and non-retirable images can rule out a proactive full
// replay. Estimates only defer an optional reconnect. Never use these
// numbers to authorize sending, omitting or crediting an image.
function toolFloor(input: Json[]) {
  let size = 0;
  for (const item of input) {
    if (!output(item)) continue;
    if (typeof item.output === "string") size += Buffer.byteLength(JSON.stringify(item.output));
    if (Array.isArray(item.output)) for (const p of item.output)
      if (typeof p?.text === "string") size += Buffer.byteLength(JSON.stringify(p.text));
  }
  return size;
}

// Track the same groups as HTTP, including parallel results. A cached prefix
// cannot be edited when the next batch of screenshots is due for omission.
function screens(index: ThreadIndex, input: Json[], pinned: Record<string, unknown>, refs:ImageRef[], prior?: WsPrefix) {
  index = rolloverIndex(index, index.turns);
  const screenshots = prior?.screenshots.slice() ?? [];
  let imageChain = prior?.imageChain ?? "";
  const replayBytes = (prior?.replayBytes ?? 0) + replayFloor(input);
  let fixedBytes = (prior?.fixedBytes ?? 0) + toolFloor(input);
  let group: string[] = [], from = 0;
  for (const ref of refs) {
    // Hash each occurrence before filtering. Pinned and non-screenshot
    // companions must match too, regardless of how the client split frames.
    imageChain = fingerprint([imageChain, ref.key, ref.contentId, ref.mime, ref.fetchedId]);
    const image = index.byKey.get(ref.key);
    if (image?.kind !== "tool" || image.turn !== index.turns || !image.replaceable || pinned[ref.key]) {
      if (prior || pinned[ref.key] || image?.turn === index.turns || index.copies.get(ref.key)?.turn === index.turns)
        fixedBytes += ref.base64Chars;
      continue;
    }
    while (from <= ref.item) if (action(input[from++])) group = [];
    if (!group.length) screenshots.push(group);
    group.push(ref.key);
  }
  const retired = inTurnOut(index, index.turns, pinned, () => ({
    request: { actions: screenshots.map(() => true), images: screenshots.flatMap((keys, item) => keys.map(key => ({ key, item }))) },
    compacted: index.compaction && { actions: index.items!.slice(0, index.compaction.before)
      .map((item, i) => !index.compaction?.summaries?.has(i) && action(item)),
      images: index.images.filter(image => image.compacted) },
  }));
  // The schedule includes compacted groups, while screenshots contains
  // only live groups. Never use a schedule offset to slice that list.
  const covered=!!prior?.omitted?.size && retired.length>prior.retired &&
    retired.slice(prior.retired).every(key=>prior.omitted!.has(key));
  return { batch:{screenshots,retired:retired.length,imageChain,replayBytes,fixedBytes},covered };
}

// The request index ends at the last message or call. Codex may also send a
// reasoning change after the prompt, or announce newly available tools after
// a result. Count only records present in BOTH the wire input and the rollout.
function effortOf(item: Json): string | undefined {
  const value = item.reasoning?.effort;
  if (item.type === "configuration_update" && Object.keys(item).length === 2 &&
      typeof value === "string" && /^[a-z0-9_-]{1,32}$/.test(value) && Object.keys(item.reasoning).length === 1) return value;
}

function toolNotice(item: Json): string | undefined {
  if (item.type !== "message" || item.role !== "developer" || !Array.isArray(item.content) || item.content.length !== 1) return;
  const part = item.content[0];
  if (part?.type === "input_text" && typeof part.text === "string" && part.text.startsWith("<tools>")) return part.text;
}

function deferredNotice(item: Json, turnId: string): boolean {
  const meta = item.internal_chat_message_metadata_passthrough;
  const kinds = meta?.content_item_kinds;
  return meta?.turn_id === turnId && Array.isArray(kinds) && kinds.length === 1 && kinds[0] === "tools.deferred_namespaces";
}

// A frame can wait in the compression queue. Check both when extending a
// prefix and just before sending. Like requestIndex, honor a revocation
// beyond the matched output without advancing the verified prefix.
export function stillReadable(ctx: Pick<WsContext, "sessionsDir" | "dir" | "native">, prior: WsPrefix, history?: Parsed[]) {
  if (!prior.generatedReader) return true;
  if (ctx.native === false || (prior.generatedReader === "deferred" && !liveReader(ctx.dir, false))) return false;
  if (!history) {
    history = readVerifiedThreadHistory(ctx.sessionsDir, prior.threadId);
    if (!sameHistory(prior, history)) return false;
  }
  let turn = prior.turnId;
  for (let i = prior.through; i < history.length; i++) {
    const { type, payload } = history[i];
    if (type === "event_msg" && payload.type === "task_started") turn = payload.turn_id;
    if (turn === prior.turnId && type === "response_item" && changesReaderTools(payload)) return false;
    if (type !== "turn_context" || (payload.turn_id ?? turn) !== prior.turnId) continue;
    const ids = payload.disabled_plugin_ids;
    if (!Array.isArray(ids) || ids.some(id => typeof id !== "string" || id.split("@")[0] === "codex-attachment-manager")) return false;
  }
  return true;
}

// Missing tools inherit the verified declaration. A changed tool list or
// namespace notice needs a full request to establish reader access again.
function readerChanged(prior: WsPrefix, json: Json, end: number, extension: Parsed[]) {
  if (!prior.readerTools) return false;
  if (json.tool_choice != null && json.tool_choice !== "auto") return true;
  if ("tools" in json && (!Array.isArray(json.tools) || fingerprint([json.tools]) !== prior.readerTools)) return true;
  if (end !== json.input.length) return true;
  return extension.some(({ type, payload }) => type === "turn_context" &&
    (payload.turn_id ?? prior.turnId) === prior.turnId && Array.isArray(payload.disabled_plugin_ids) &&
    payload.disabled_plugin_ids.some((id: unknown) => typeof id === "string" && id.split("@")[0] === "codex-attachment-manager"));
}

function suffixEnd(history: Parsed[], through: number, input: Json[], start: number, turnId: string): number {
  if (through <= 0) return through;
  for (let i = start; i < input.length; i++) {
    const sent = input[i];
    while (history[through]?.type === "event_msg" && ["item_completed", "token_count"].includes(history[through].payload.type)) through++;
    const next = history[through];
    if (!next) return 0;
    if (next.type !== "response_item") return -1;
    const stored = next.payload;
    if (sent.type === "configuration_update") {
      const effort = effortOf(sent);
      if (!effort || effortOf(stored) !== effort) return -1;
    } else {
      const text = toolNotice(sent);
      // The wire may omit the id and internal metadata. The rollout must
      // identify this as a deferred tool notice in this exact turn.
      if (!text || toolNotice(stored) !== text || (sent.id != null && sent.id !== stored.id) ||
          !deferredNotice(stored, turnId) ||
          (sent.internal_chat_message_metadata_passthrough != null && !deferredNotice(sent, turnId))) return -1;
    }
    through++;
  }
  return through;
}

// Only one complete group can extend an upstream response. The call itself
// belongs to the server's previous output and is absent from the delta.
function deltaEnd(history: Parsed[], offset: number, input: Json[], calls?: readonly string[]): number {
  if (!input.every(item => output(item) && typeof item.call_id === "string" && item.call_id &&
    (typeof item.output === "string" || Array.isArray(item.output)))) return -1;
  const ids = new Set(input.map(item => item.call_id));
  if (ids.size !== input.length || (calls && (new Set(calls).size !== ids.size || calls.length !== ids.size ||
    calls.some(id => !ids.has(id))))) return -1;
  // A prewarm is handled outside this path. An empty continuation has no
  // evidence that the rollout did not advance to a compaction or new turn.
  if (!input.length) return -1;
  const open = new Map<string, string>();
  let seen = 0;
  for (let i = offset; i < history.length; i++) {
    const { type, payload: item } = history[i];
    if (type === "compacted" || (type === "event_msg" && item.type === "task_started")) return -1;
    if (type !== "response_item") continue;
    if (call(item)) {
      if (seen || open.has(item.call_id) || !ids.has(item.call_id)) return -1;
      open.set(item.call_id, item.type + "_output");
    } else if (output(item)) {
      const next = input[seen++];
      if (open.get(item.call_id) !== item.type || item.call_id !== next.call_id || item.type !== next.type) return -1;
      open.delete(item.call_id);
      if (seen === ids.size) return i + 1;
    } else if (item.type !== "reasoning" && item.role !== "assistant") return -1;
  }
  return 0;
}

export function managedThread(sessionsDir: string, threadId: string): boolean | undefined {
  const meta = sessionMetaOf(sessionsDir, threadId);
  if (!meta) return undefined;
  return meta.id === threadId && isUserThread(meta) &&
    (meta.thread_source === "user" || ["cli", "vscode"].includes(meta.source));
}

function previewEnabled(history: Parsed[], through: number, turnId: string) {
  for (let i = through - 1; i >= 0; i--) {
    const r = history[i];
    if (r.type === "event_msg" && r.payload.type === "task_started") break;
    if (r.type !== "turn_context") continue;
    const ids = r.payload.disabled_plugin_ids;
    return r.payload.turn_id === turnId && Array.isArray(ids) &&
      ids.every(id => typeof id === "string" && id.split("@")[0] !== "codex-attachment-manager");
  }
  return false;
}

// Only unpinned, direct generation results in the current turn qualify.
// Check provenance against the rollout even on a delta without the call.
function markGenerated(parts: WeakSet<object>, index: ThreadIndex, input: Json[], pinned: Record<string, unknown>, delta: boolean) {
  const items = index.items!;
  const calls = (rows: Json[]) => {
    const result = new Map<string, Json | null>();
    for (const row of rows) if (call(row) && row.call_id)
      result.set(row.call_id, result.has(row.call_id) ? null : row);
    return result;
  };
  const recorded = calls(items), wire = delta ? null : calls(input);
  for (const ref of findImages(input)) {
    const original = index.byKey.get(ref.key);
    if (!original || original.kind !== "generated" || !original.replaceable || original.turn !== index.turns ||
        original.compacted || pinned[ref.key] || ref.fetchedId || ref.mime !== "image/png" || !same(original,ref) ||
        ref.part === null || original.part !== ref.part || index.copies.has(ref.key)) continue;
    const out = input[ref.item], stored = items[original.item], generation = recorded.get(out.call_id);
    if (!generation || !pureGeneration(generation) || !stored || stored.call_id !== out.call_id ||
        stored.type !== out.type || out.type !== generation.type + "_output" ||
        [stored,out].some(v => v.isError || (v.status && v.status !== "completed"))) continue;
    if (wire) {
      const sent = wire.get(out.call_id);
      if (!sent || !pureGeneration(sent) || ["type","name","namespace","arguments","input"].some(k => sent[k] !== generation[k])) continue;
    }
    const part = out.output[ref.part];
    if (part.type === "input_image" && part.file_id == null) parts.add(part);
  }
}

// Each verified page starts at offset zero. An append keeps the existing
// records. A replacement, move or cache eviction requires a fresh full input.
function pagesThrough(history: Parsed[], through: number, prior?: WsPrefix) {
  const pages = prior?.pages.slice() ?? [];
  for (let at = prior?.through ?? 0; at < through; at++) {
    if (history[at].offset === 0) pages.push({ at, record: new WeakRef(history[at]) });
  }
  return pages;
}

// The CLI may supply tool declarations at the head of a full transcript.
// An invocation, attachment or non-message result ends the text-only path.
function plainMessage(item: Json) {
  const type = item.role === "assistant" ? "output_text" : "input_text";
  return item.type === "message" && ["user","developer","assistant"].includes(item.role) &&
    Array.isArray(item.content) && item.content.length > 0 &&
    item.content.every((p:Json) => p?.type === type && typeof p.text === "string");
}

export function textAnswer(item: Json | undefined) {
  if (!item || !plainMessage(item) || item.role !== "assistant" || item.content.length !== 1 ||
      (item.status != null && item.status !== "completed") || (item.phase != null && item.phase !== "final_answer") ||
      !item.content[0].text || item.content[0].text.length > 16384) return;
  return fingerprint([item.id,item.content[0].text]);
}

function textSettings(row:Json, turnId:string) {
  const {turn_id,root_turn_id,...settings}=row;
  if (turn_id !== turnId || (root_turn_id != null && root_turn_id !== turnId) ||
      !Array.isArray(settings.disabled_plugin_ids) || settings.disabled_plugin_ids.some((id:unknown) =>
        typeof id !== "string" || id.split("@")[0] === "codex-attachment-manager")) return;
  return fingerprint([settings]);
}

function textRequest(json:Json, turnId:string, user:Json) {
  const {client_metadata:meta,previous_response_id,input,...request}=json;
  const kinds=user.internal_chat_message_metadata_passthrough?.content_item_kinds;
  if (!meta || typeof request.model !== "string" || !request.model || !user || !plainMessage(user) ||
      user.role !== "user" || user.content.length !== 1 || !user.content[0].text.trim() ||
      (kinds!=null && (!Array.isArray(kinds) || kinds.length!==1 || kinds[0]!=="user.text")) ||
      user.content[0].text.length > 4096 || meta.turn_id !== turnId ||
      (meta.root_turn_id != null && meta.root_turn_id !== turnId)) return;
  const turn=JSON.parse(meta["x-codex-turn-metadata"] ?? "{}");
  if ([turn.turn_id,turn.root_turn_id,user.internal_chat_message_metadata_passthrough?.turn_id]
      .some(id=>id!=null && id!==turnId)) return;
  const stable=(obj:Json,ignore:string[])=>Object.keys(obj).sort().filter(k=>!ignore.includes(k)).map(k=>[k,obj[k]]);
  const ids=["turn_id","root_turn_id"];
  return fingerprint([stable(request,[]),stable(meta,[...ids,"x-codex-turn-metadata","x-codex-ws-stream-request-start-ms"]),
    stable(turn,[...ids,"turn_started_at_unix_ms"])]);
}

// Require the precise committed answer, end, next start, unchanged turn
// settings and the single user message, in that order. Never skip a result
// to find a later matching prompt, even if its contents are identical.
function nextText(history:Parsed[], prior:WsPrefix, turnId:string, json:Json) {
  const proof=prior.text!;
  if (json.input.length!==1 || textRequest(json,turnId,json.input[0])!==proof.request) return -1;
  for (let i=0;i<prior.through;i++) {
    const r=history[i];
    if (r.type==="event_msg" && r.payload.type==="task_started" && r.payload.turn_id===turnId) return -1;
  }
  let stage=0, through=0;
  for (let i=prior.through;i<history.length;i++) {
    const {type,payload:p}=history[i];
    if (type==="event_msg" && ["item_completed","token_count","thread_settings_applied"].includes(p.type)) continue;
    if ((stage===0 && type==="response_item" && textAnswer(p)===proof.answer &&
          (p.internal_chat_message_metadata_passthrough?.turn_id ?? prior.turnId)===prior.turnId) ||
        (stage===1 && type==="event_msg" && p.type==="task_complete" && p.turn_id===prior.turnId) ||
        (stage===2 && type==="event_msg" && p.type==="task_started" && p.turn_id===turnId) ||
        (stage===3 && type==="turn_context" && textSettings(p,turnId)===proof.settings)) { stage++; continue; }
    if (stage===4 && type==="response_item" && JSON.stringify(p)===JSON.stringify(json.input[0])) {
      stage++;
      through=i+1;
      continue;
    }
    return -1;
  }
  return through;
}

// A failure carries no payload. The caller can briefly retry "rollout pending"
// before closing the connection and requesting a complete HTTP replay.
export function rewriteWsInput(text: string, ctx: WsContext, previous?: WsPrefix): WsResult {
  let json: Json;
  try { json = JSON.parse(text); } catch { return reject("invalid JSON"); }
  if (hasUnsafeInteger(text)) return reject("unsupported request");
  const result = rewriteWsPayload(json, ctx, previous);
  if (!result.ok) return reject(result.reason);
  return { ok: true, text: result.changed ? JSON.stringify(result.json) : text, report: result.report, prefix: result.prefix };
}

// The bridge already validated the raw bytes and parsed the envelope. Share
// the input and image strings across retries, without serializing large frames.
export function rewriteWsPayload(json: Json, ctx: WsContext, previous?: WsPrefix): Payload {
  const { threadId, turnId, sessionsDir, dir } = ctx;
  if (json?.type !== "response.create" || !Array.isArray(json.input) ||
    json.input.some((v: Json) => !v || typeof v.type !== "string")) return reject("unsupported request");
  const input: Json[] = json.input;
  const delta = json.previous_response_id != null;
  if (!threadId || !turnId || (delta && (!previous || previous.threadId !== threadId ||
    (previous.turnId !== turnId && (!previous.text?.answer || ctx.calls?.length !== 0)) ||
    typeof json.previous_response_id !== "string" || !json.previous_response_id))) return reject("unverified prefix");
  try {
    const main = managedThread(sessionsDir, threadId);
    if (main === undefined) return pending();
    if (!main) return reject("unsupported thread");
    const saved = effectiveSelection(threadId, sessionsDir, dir);
    if (saved.threadId !== threadId || saved.auto !== true) return reject("automatic selection required");
    const selection = fingerprint(saved);
    if (delta && previous?.selection !== selection) return reject("selection changed");
    const history = readVerifiedThreadHistory(sessionsDir, threadId);
    const prefix = { threadId, turnId, selection };
    if (!delta) {
      const index = requestIndex(threadId, history, input, turnId);
      if (!index.requestTurn || index.requestAmbiguous) return pending();
      const last = index.items!.at(-1);
      // A full request may end at the compaction itself. Only advance past
      // the exact marker matched in this request, never a later compaction.
      const anchor = Math.max(history.findLastIndex(r => r.type === "response_item" && r.payload === last) + 1,
        index.requestTurn.compactionThrough ?? 0);
      let end = input.length;
      while (end && (input[end - 1].type === "configuration_update" || toolNotice(input[end - 1]))) end--;
      const through = suffixEnd(history, anchor, input, end, turnId);
      if (through < 0) return reject("unverified request suffix");
      if (!through || index.turnNumbers.get(turnId) !== index.turns) return pending();
      const next = { ...json };
      const { changed, report } = rewriteIndexedInput(next, index, saved, sessionsDir, turnId, null, {
        nativeDir: ctx.native === false ? undefined : dir, readerDir: dir,
        featureAfterTools: ctx.featureAfterTools, checkOmissions: ctx.checkOmissions, budget: ctx.fullLimit && ctx.stageReplay
          ? { dir, limit: ctx.fullLimit, group: "ws", stage: ctx.stageReplay, confirmedOnly: ctx.confirmedOnly } : undefined });
      if (report.skipped === "full replay exceeds limit") return reject(report.skipped);
      if (report.skipped || report.historyUnavailable || !report.auto) return reject("full rewrite failed");
      if (report.images !== imageCount(input)) return reject("unsupported image");
      if (report.unknown) return pending();
      const pinned = canonicalSelection(index, saved).pinned ?? {};
      const refs=findImages(input);
      const {batch} = screens(index, input, pinned, refs);
      let omitted: Set<string> | undefined;
      if (report.replayOmitted || report.compacted) {
        const ids = new Set(report.replaced.map((r: Json) => r.id));
        if (report.compacted) {
          // A manifest can cover a future batch even without replay
          // pressure. Resent originals still occupy the prefix.
          const present = new Set(refs.map(r => r.key));
          for (const im of index.images) if (im.compacted && !present.has(im.key)) ids.add(im.id);
          for (const id of report.compacted.resent) ids.delete(id);
        }
        omitted = new Set(index.images.filter(im => im.turn === index.turns && im.kind === "tool" && ids.has(im.id))
          .map(im => im.key));
      }
      if (ctx.generated && report.images && previewEnabled(history, through, turnId))
        markGenerated(ctx.generated, index, input, pinned, false);
      const attemptedImage = index.items!.slice(index.requestTurn.start).some(mayDisplayImage);
      let text:WsPrefix["text"];
      const initial=(v:Json,i:number)=>plainMessage(v) || (i===0 && v.type==="additional_tools" && v.role==="developer");
      if (!changed && !report.images && !index.compaction && !index.images.length && !index.copies.size &&
          !saved.inheritedFrom && index.turns===1 && through<=128 && end>0 &&
          input.slice(0,end).every(initial) && index.items!.every(initial)) {
        const context=history.slice(0,through).findLast(r=>r.type==="turn_context");
        const settings=context && textSettings(context.payload,turnId), request=textRequest(json,turnId,input[end-1]);
        if (settings && request && JSON.stringify(input[end-1])===JSON.stringify(last)) text={settings,request};
      }
      return { ok: true, changed, json: next, report,
        prefix: { ...prefix, through, attemptedImage, features: report.featureAt !== undefined, ...(text?{text}:{}),
          ...(report.archivedImages > 0 || report.generatedOmissions > 0 ? { readerTools: fingerprint([json.tools]) } : {}),
          ...(report.generatedOmissions > 0 ? { generatedReader: report.generatedDeferred ? "deferred" : "explicit" } : {}),
          sharedInstructions: !index.requestTurn.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager"),
          pages: pagesThrough(history, through), ...(omitted?.size ? { omitted } : {}), ...batch } };
    }
    const prior = previous!;
    if (!sameHistory(prior, history)) return reject("history changed");
    if (prior.turnId!==turnId) {
      const through=nextText(history,prior,turnId,json);
      if (!through) return pending();
      if (through<0) return reject("unverified text turn");
      return {ok:true,changed:false,json,report:{auto:true,images:0,replaced:[],locked:[],sentImageHashes:[]},
        prefix:{...prior,turnId,through,pages:pagesThrough(history,through,prior),text:{...prior.text!,answer:undefined},
          replayBytes:prior.replayBytes+replayFloor(input)}};
    }
    if (prior.text?.answer) return reject("completed text turn");
    let end = input.length;
    while (end && toolNotice(input[end - 1])) end--;
    const group = end === input.length ? input : input.slice(0, end);
    const through = suffixEnd(history, deltaEnd(history, prior.through, group, ctx.calls), input, end, turnId);
    if (!through) return pending();
    if (through < 0) return reject("unverified tool group");
    const extension = history.slice(prior.through, through);
    if (readerChanged(prior, json, end, extension) || !stillReadable(ctx, prior, history)) return reject("image reader changed");
    const pages = pagesThrough(history, through, prior);
    const refs = findImages(input);
    const results = extension.flatMap(r => r.type === "response_item" && output(r.payload) ? [r.payload] : []);
    const recorded = findImages(results);
    if (recorded.length !== refs.length || refs.length !== imageCount(input) ||
      refs.some((ref, i) => ref.item !== recorded[i].item || !same(ref, recorded[i]))) return reject("image mismatch");
    if (!refs.length) return { ok: true, changed: false, json, report: { auto: true, images: 0, replaced: [], locked: [], sentImageHashes: [] },
      prefix: { ...prior, through, pages, replayBytes: prior.replayBytes + replayFloor(input),
        fixedBytes: prior.fixedBytes + toolFloor(input) } };
    const index = buildIndex(threadId, history.slice(0, through), { strict: true, chronologicalNames: true });
    if (index.turnNumbers.get(turnId) !== index.turns) return reject("turn changed");
    const pinned = canonicalSelection(index, saved).pinned ?? {};
    if (refs.some(ref => (index.byKey.get(ref.key) ?? index.copies.get(ref.key))?.turn !== index.turns)) return reject("image mismatch");
    const {batch,covered:satisfied} = screens(index, input, pinned, refs, prior);
    // Never break a usable delta just to ask for a full frame that cannot
    // pass our own decoder. This does not authorize any new original. A
    // subsequent full request independently runs the usual selection.
    const due = batch.retired - prior.retired;
    const tooLarge = batch.replayBytes >= (ctx.replayLimit ?? Infinity);
    const cannotFit = batch.retired > prior.retired && ctx.fullLimit !== undefined &&
      batch.screenshots.slice(-KEEP_IN_TURN).flat().reduce((size,key) =>
        size + (prior.omitted?.has(key) ? 0 : index.byKey.get(key)?.base64Chars ?? 0), batch.fixedBytes) >= ctx.fullLimit;
    const defer = !satisfied && due > 0 && (tooLarge || cannotFit || !!ctx.deferBatch?.({
      replayBytes: batch.replayBytes,
      active: batch.screenshots.reduce((n, group)=>n+group.length,0)-prior.retired,
      retiring: batch.retired-prior.retired,
    }));
    if (defer) batch.retired = prior.retired;
    else if (!satisfied && batch.retired !== prior.retired) {
      return { ...reject("screenshot batch due"), batch: batchFingerprint({ ...prefix, through, ...batch }) };
    }
    if (ctx.generated && previewEnabled(history, through, turnId)) markGenerated(ctx.generated, index, input, pinned, true);
    const { items, report } = rewriteItems(input, ref => index.byKey.get(ref.key) ?? currentAlias(index, ref, index.turns),
      new Set(), () => null, { features: true, featureAfterTools: true, lang: currentLang(), auto: { currentTurn: index.turns, sharedInstructions: prior.sharedInstructions } },refs);
    const at = report.featureAt;
    if (at !== undefined && prior.features) items.splice(at, 1);
    const featureAt = prior.features ? undefined : at;
    const summary = { auto: true, images: report.images, replaced: [], locked: [], labeled: report.labeled ?? 0,
      ...(satisfied ? { rolloverCovered: due } : {}),
      ...(defer ? { rolloverDeferred: tooLarge ? "replay exceeds decoder" :
        cannotFit ? "required replay exceeds target" : "transport trial" } : {}),
      sentImageHashes: report.sentContentIds.map(id => id.slice(0, 16)), ...(featureAt !== undefined ? { featureAt } : {}) };
    return { ok: true, changed: at !== undefined, json: at === undefined ? json : { ...json, input: items }, report: summary,
      prefix: { ...prior, through, pages, features: prior.features || at !== undefined, ...batch } };
  } catch { return reject("history unavailable"); }
}
