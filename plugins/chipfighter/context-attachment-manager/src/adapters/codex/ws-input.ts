// Managed Responses connection. The caller owns the socket and
// binds a prefix to the exact completed response_id. Never retain the wire
// input, tool text or inline image data between requests.
import { createHash } from "node:crypto";
import { hasUnsafeInteger } from "../../core/engine/transport.ts";
import { inTurnOut } from "../../core/session.ts";
import type { Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { rewriteItems } from "../protocols/openai-responses/rewrite.ts";
import { isUserThread } from "./binding.ts";
import { currentAlias, rewriteIndexedInput } from "./engine.ts";
import { pureGeneration } from "./generated.ts";
import { currentLang } from "./language.ts";
import { canonicalSelection } from "./recalled.ts";
import { requestIndex } from "./request-index.ts";
import { effectiveSelection } from "./selection.ts";
import { buildIndex, readVerifiedThreadHistory, sessionMetaOf, type Parsed, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;
export type WsContext = {
  threadId: string; turnId: string; sessionsDir: string; dir: string;
  calls?: readonly string[];
  featureAfterTools?: boolean;
  // Only an isolated embedding can request a list of eligible wire parts.
  // Object identity survives insertion of labels. Never store it in WsPrefix.
  generated?: WeakSet<object>;
};
export type WsPrefix = {
  threadId: string; turnId: string; selection: string; features: boolean;
  through: number; attemptedImage: boolean; screenshots: string[][]; retired: number; imageChain: string;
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

// Track the same groups as HTTP, including parallel results. A cached prefix
// cannot be edited when the next batch of screenshots is due for omission.
function screens(index: ThreadIndex, input: Json[], pinned: Record<string, unknown>, prior?: WsPrefix) {
  const screenshots = prior?.screenshots.slice() ?? [];
  let imageChain = prior?.imageChain ?? "";
  let group: string[] = [], from = 0;
  for (const ref of findImages(input)) {
    // Hash each occurrence before filtering. Pinned and non-screenshot
    // companions must match too, regardless of how the client split frames.
    imageChain = fingerprint([imageChain, ref.key, ref.contentId, ref.mime, ref.fetchedId]);
    const image = index.byKey.get(ref.key);
    if (image?.kind !== "tool" || image.turn !== index.turns || !image.replaceable || pinned[ref.key]) continue;
    while (from <= ref.item) if (action(input[from++])) group = [];
    if (!group.length) screenshots.push(group);
    group.push(ref.key);
  }
  const retired = inTurnOut(index, index.turns, pinned, () => ({
    request: { actions: screenshots.map(() => true), images: screenshots.flatMap((keys, item) => keys.map(key => ({ key, item }))) },
    compacted: index.compaction && { actions: index.items!.slice(0, index.compaction.before).map(action),
      images: index.images.filter(image => image.compacted) },
  })).length;
  return { screenshots, retired, imageChain };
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
  if (!threadId || !turnId || (delta && (!previous || previous.threadId !== threadId || previous.turnId !== turnId ||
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
      const anchor = history.findLastIndex(r => r.type === "response_item" && r.payload === last) + 1;
      let end = input.length;
      while (end && (input[end - 1].type === "configuration_update" || toolNotice(input[end - 1]))) end--;
      const through = suffixEnd(history, anchor, input, end, turnId);
      if (through < 0) return reject("unverified request suffix");
      if (!through || index.turnNumbers.get(turnId) !== index.turns) return pending();
      const next = { ...json };
      const { changed, report } = rewriteIndexedInput(next, index, saved, sessionsDir, turnId, null, { featureAfterTools: ctx.featureAfterTools });
      if (report.skipped || report.historyUnavailable || !report.auto) return reject("full rewrite failed");
      if (report.images !== imageCount(input)) return reject("unsupported image");
      if (report.unknown) return pending();
      const pinned = canonicalSelection(index, saved).pinned ?? {};
      const batch = screens(index, input, pinned);
      if (ctx.generated && report.images && previewEnabled(history, through, turnId))
        markGenerated(ctx.generated, index, input, pinned, false);
      const attemptedImage = index.items!.slice(index.requestTurn.start).some(mayDisplayImage);
      return { ok: true, changed, json: next, report,
        prefix: { ...prefix, through, attemptedImage, features: report.featureAt !== undefined, pages: pagesThrough(history, through), ...batch } };
    }
    const prior = previous!;
    if (history.length < prior.through || prior.pages.some(({ at, record }) => record.deref() !== history[at])) {
      return reject("history changed");
    }
    let end = input.length;
    while (end && toolNotice(input[end - 1])) end--;
    const group = end === input.length ? input : input.slice(0, end);
    const through = suffixEnd(history, deltaEnd(history, prior.through, group, ctx.calls), input, end, turnId);
    if (!through) return pending();
    if (through < 0) return reject("unverified tool group");
    const pages = pagesThrough(history, through, prior);
    const refs = findImages(input);
    const results = history.slice(prior.through, through).flatMap(r => r.type === "response_item" && output(r.payload) ? [r.payload] : []);
    const recorded = findImages(results);
    if (recorded.length !== refs.length || refs.length !== imageCount(input) ||
      refs.some((ref, i) => ref.item !== recorded[i].item || !same(ref, recorded[i]))) return reject("image mismatch");
    if (!refs.length) return { ok: true, changed: false, json, report: { auto: true, images: 0, replaced: [], locked: [], sentImageHashes: [] },
      prefix: { ...prior, through, pages } };
    const index = buildIndex(threadId, history.slice(0, through), { strict: true, chronologicalNames: true });
    if (index.turnNumbers.get(turnId) !== index.turns) return reject("turn changed");
    const pinned = canonicalSelection(index, saved).pinned ?? {};
    if (refs.some(ref => (index.byKey.get(ref.key) ?? index.copies.get(ref.key))?.turn !== index.turns)) return reject("image mismatch");
    const batch = screens(index, input, pinned, prior);
    if (batch.retired !== prior.retired) {
      return { ...reject("screenshot batch due"), batch: batchFingerprint({ ...prefix, through, ...batch }) };
    }
    if (ctx.generated && previewEnabled(history, through, turnId)) markGenerated(ctx.generated, index, input, pinned, true);
    const { items, report } = rewriteItems(input, ref => index.byKey.get(ref.key) ?? currentAlias(index, ref, index.turns),
      new Set(), () => null, { features: true, featureAfterTools: true, lang: currentLang(), auto: { currentTurn: index.turns } });
    const at = report.featureAt;
    if (at !== undefined && prior.features) items.splice(at, 1);
    const featureAt = prior.features ? undefined : at;
    const summary = { auto: true, images: report.images, replaced: [], locked: [], labeled: report.labeled ?? 0,
      sentImageHashes: report.sentContentIds.map(id => id.slice(0, 16)), ...(featureAt !== undefined ? { featureAt } : {}) };
    return { ok: true, changed: at !== undefined, json: at === undefined ? json : { ...json, input: items }, report: summary,
      prefix: { ...prefix, through, pages, attemptedImage: prior.attemptedImage, features: prior.features || at !== undefined, ...batch } };
  } catch { return reject("history unavailable"); }
}
