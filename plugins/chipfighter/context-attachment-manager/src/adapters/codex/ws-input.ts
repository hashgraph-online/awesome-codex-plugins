// Managed Responses connection. The caller owns the socket and
// binds a prefix to the exact completed response_id. Never retain the wire
// input, tool text or inline image data between requests.
import { createHash } from "node:crypto";
import { setTimeout as sleep } from "node:timers/promises";
import type { IncomingMessage } from "node:http";
import { hasUnsafeInteger } from "../../core/engine/transport.ts";
import { parseResponseObject } from "../../core/engine/response-usage.ts";
import { fetchedIdIn, knownImageDigest } from "../../core/images.ts";
import { addNotes } from "../../core/notes.ts";
import { streamedImage, type CheckOmissions } from "./request-reader.ts";
import { autoChoice, inTurnOut, KEEP_IN_TURN } from "../../core/session.ts";
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { directOwner } from "./native-boundary.ts";
import type { Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { rewriteItems } from "../protocols/openai-responses/rewrite.ts";
import { isUserThread } from "./binding.ts";
import { currentAlias, disabledTurn, rewriteIndexedInput, type RequestIdentity } from "./engine.ts";
import type { WsAttempt } from "./ws-recovery.ts";
import { forkAnswer, forkBase, forkCommandNotice, forkInput, forkItem, forkMatches, forkResults, forkSelection, verifyFork, type ForkDigest, type VerifiedFork } from "./ws-fork.ts";
import { pureGeneration } from "./generated.ts";
import { changesReaderTools, liveReader } from "./history-readers.ts";
import { currentLang } from "./language.ts";
import { canonicalSelection } from "./recalled.ts";
import { requestIndex } from "./request-index.ts";
import { rolloverIndex } from "./screenshot-groups.ts";
import { effectiveSelection } from "./selection.ts";
import { buildIndex, ForkNeedsWorker, ForkPagePending, readVerifiedThreadHistory, sessionMetaOf, verifiedTurnContext, withHistoryCache, type Parsed, type ThreadIndex } from "./thread-index.ts";
import { ActiveRollout } from "./active-rollout.ts";
import { ForkChannel } from "./fork-channel.ts";
import { sameTurnRebuild } from "./ws-fork-rebuild.ts";

type Json = Record<string, any>;
export type WsContext = {
  threadId: string; turnId: string; sessionsDir: string; dir: string;
  verifiedFork?: VerifiedFork;
  // Internal frame checks only, never fields from the client JSON object.
  openingBase?: boolean;
  matchedBase?: boolean;
  directControl?: boolean;
  forkOutput?: ForkDigest;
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
  controlEnd?: number;
  // A disabled turn may carry the host's original content only.
  disabled?: true;
  // A complete worker replay may authorize only text tool receipts in
  // this turn. Never promote it to cross-turn or compaction permission.
  forkTextOnly?: true;
  forkRange?: { start: number; proof: ForkDigest };
  crossTurn?: boolean;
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
  text?: { settings:string; request:string; answer?:string; omittedLanguage?:string };
  // Reinstall only after the entire call/receipt group was verified.
  toolContinuation?: { settings:string; request:string; omittedLanguage:string };
  pages: { at: number; record: WeakRef<Parsed> }[];
};
export type WsResult = { ok: true; text: string; report: Json; prefix: WsPrefix } | { ok: false; reason: string };
type Payload = { ok: true; changed: boolean; json: Json; report: Json; prefix: WsPrefix } |
  { ok: false; reason: string; batch?: string; wsReason?: string };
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
export function stillSelected(ctx: Pick<WsContext, "threadId" | "sessionsDir" | "dir" | "verifiedFork">, prefix: WsPrefix) {
  if (prefix.controlEnd) {
    const fork=ctx.verifiedFork;
    const rows=fork ? fork.read() : readVerifiedThreadHistory(ctx.sessionsDir,ctx.threadId);
    if (rows.length<prefix.controlEnd || !sameHistory(prefix,rows) ||
        rows.slice(prefix.controlEnd).some(row=>!incidental(row))) return false;
    const prior=rows.slice(0,prefix.through);
    return !!(fork ? fork.history(prior,prefix.turnId,prefix.through) :
      verifiedTurnContext(prior,prefix.turnId,prefix.through)) && sameSelection(ctx,prefix);
  }
  if (ctx.verifiedFork) {
    const history = ctx.verifiedFork.read();
    if (!sameHistory(prefix, history) || !ctx.verifiedFork.history(history, prefix.turnId, prefix.through)) return false;
    const range = prefix.forkRange;
    if (range && !forkMatches(history.slice(range.start, prefix.through), range.proof, prefix.turnId,prefix.forkTextOnly)) return false;
  } else if (prefix.crossTurn) {
    // Compression and an opt-out can race an asynchronous frame encode.
    const rows = readVerifiedThreadHistory(ctx.sessionsDir, ctx.threadId);
    if (!sameHistory(prefix, rows) || rows.slice(prefix.through).some(r => !incidental(r)) ||
        !verifiedTurnContext(rows,prefix.turnId,prefix.through)) return false;
  }
  return sameSelection(ctx,prefix);
}

export function sameSelection(ctx:Pick<WsContext,"threadId"|"sessionsDir"|"dir">, prefix:WsPrefix) {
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

function suffixEnd(history: Parsed[], through: number, input: Json[], start: number, turnId: string, sameTurnOnly=false): number {
  if (through <= 0) return through;
  for (let i = start; i < input.length; i++) {
    const sent = input[i];
    while (history[through]?.type === "event_msg" && ["item_completed", "token_count"].includes(history[through].payload.type)) through++;
    const next = history[through];
    if (!next) return 0;
    if (next.type !== "response_item") return -1;
    const stored = next.payload;
    if (sameTurnOnly && forkCommandNotice(sent,turnId)) {
      if (i !== input.length-1 || !forkInput([sent],[stored])) return -1;
    } else if (sent.type === "configuration_update") {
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

function threadStatus(sessionsDir: string, threadId: string) {
  const meta = sessionMetaOf(sessionsDir, threadId);
  if (!meta) return undefined;
  if (meta.id !== threadId) return "rollout-identity";
  if (meta.forked_from_id) return "rollout-fork";
  if (!isUserThread(meta) || (meta.thread_source !== "user" && !["cli", "vscode"].includes(meta.source)))
    return "unsupported-thread";
  return "main";
}

export function managedThread(sessionsDir: string, threadId: string): boolean | undefined {
  const status = threadStatus(sessionsDir, threadId);
  return status === undefined ? undefined : status === "main";
}

// Classify the first failed gate only. Never look up additional identity
// or selection data for diagnostics. A missing rollout is allowed at prewarm
// and must still be verified before forwarding the first non-empty input.
export function wsUpgrade(req: Pick<IncomingMessage, "method" | "headers">, identity: RequestIdentity, gate: {
  official: boolean; sessionsDir: string; dir: string;
  allowFork?: boolean;
  allowForkPrewarm?: boolean;
  allowLargeFork?: boolean;
  allowForkResume?: boolean;
  recovering: () => boolean; open: (thread: string) => WsAttempt | undefined;
}): { attempt?: WsAttempt & { verifiedFork?: VerifiedFork; workerFork?: ForkChannel }; wsReason?: string } {
  if (gate.recovering()) return { wsReason: "recovery" };
  const { threadId: thread, parentThreadId, forkedFrom, subagentKind } = identity;
  if (!thread) return { wsReason: "missing-identity" };
  if (!gate.official) return { wsReason: "unsupported-route" };
  const { headers } = req;
  if (req.method !== "GET" || headers["sec-websocket-version"] !== "13" ||
      headers.upgrade?.toLowerCase() !== "websocket" || typeof headers["sec-websocket-key"] !== "string")
    return { wsReason: "unsupported-upgrade" };
  if (parentThreadId) return { wsReason: "parent-thread" };
  if (forkedFrom && gate.allowFork !== true && gate.allowForkPrewarm !== true) return { wsReason: "metadata-fork" };
  if (subagentKind) return { wsReason: "subagent" };
  try {
    const raw = String(headers["x-codex-turn-metadata"]);
    const meta = forkedFrom ? parseResponseObject(raw) : JSON.parse(raw);
    if (![meta.session_id, headers["thread-id"]].every(v => v == null || v === thread))
      return { wsReason: "conflicting-identity" };
    let verifiedFork: VerifiedFork | undefined;
    let workerFork: ForkChannel | undefined;
    if (forkedFrom) {
      const recognized=meta.history_initialization==="warm_fork" || meta.history_initialization==="cold_fork";
      const prewarm=recognized && meta.request_kind==="prewarm" && meta.turn_id==="";
      const resume=gate.allowForkResume===true && recognized && meta.request_kind==="turn" &&
        typeof meta.turn_id==="string" && !!meta.turn_id && Number.isSafeInteger(meta.forked_from_ordinal_exclusive);
      if (gate.allowFork !== true && !prewarm && !resume) return { wsReason: "metadata-fork" };
      if (headers["x-openai-subagent"] != null || headers["x-codex-parent-thread-id"] != null)
        return { wsReason: "metadata-fork" };
      try {
        verifiedFork = verifyFork(gate.sessionsDir, thread, forkedFrom, meta,undefined,resume);
        if (resume && !verifiedFork && gate.allowFork===true)
          verifiedFork = verifyFork(gate.sessionsDir, thread, forkedFrom, meta);
      }
      catch (error) {
        if (error instanceof ForkPagePending && gate.allowForkPrewarm && prewarm &&
            Number.isSafeInteger(meta.forked_from_ordinal_exclusive) && meta.forked_from_ordinal_exclusive>0)
          return {wsReason:"fork-pending"};
        // A size refusal is an invitation to check the same complete chain
        // off-thread, never permission to forward the opening input.
        if (!(error instanceof ForkNeedsWorker) || gate.allowLargeFork !== true ||
            gate.allowForkPrewarm !== true || (!prewarm && !resume) || process.env.CAM_MAX_BODY_MIB?.trim()) throw error;
        workerFork=new ForkChannel({threadId:thread,parent:forkedFrom,sessionsDir:gate.sessionsDir,dir:gate.dir,
          header:meta,multiTurn:true,baseInstructionDigest:resume ? forkBase(gate.sessionsDir,gate.dir,thread,forkedFrom) : undefined});
      }
      if (!verifiedFork && !workerFork) return { wsReason: "rollout-fork" };
      if (verifiedFork?.firstTurn)
        verifiedFork={...verifiedFork,baseInstructionDigest:forkBase(gate.sessionsDir,gate.dir,thread,forkedFrom)};
    } else {
      const page = ActiveRollout.forSession(gate.sessionsDir,thread);
      try {
        const status = withHistoryCache(()=>threadStatus(gate.sessionsDir, thread),page);
        if (status && status !== "main") return { wsReason: status };
      } finally { page.close(); }
    }
    const saved = effectiveSelection(thread, gate.sessionsDir, gate.dir);
    if (saved.auto !== true || (forkedFrom && !forkSelection(saved, thread))) return { wsReason: "auto-off" };
    const attempt = gate.open(thread);
    if (attempt && verifiedFork) return { attempt: { ...attempt, verifiedFork } };
    if (attempt && workerFork) return { attempt: { ...attempt, workerFork } };
    return attempt ? { attempt } : { wsReason: "retry-blocked" };
  } catch { return { wsReason: "unverified" }; }
}

// A disk fork can prewarm just before its child page is created. No
// connection slot or upstream socket has been claimed at this point.
export async function retryForkOpening(probe:()=>ReturnType<typeof wsUpgrade>, cancelled:()=>boolean) {
  const started=performance.now();
  for (const delay of [15,30,60,100,150]) {
    await sleep(delay);
    if (cancelled() || performance.now()-started>400) break;
    const next=probe();
    if (next.wsReason!=="fork-pending") return next;
  }
  return {wsReason:"fork-pending",attempt:undefined};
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
  // The last message as well as every page head must survive a resume.
  // A new head can otherwise replace the last row without changing length.
  const pages = prior?.pages.filter(p => p.at !== prior.through-1 || history[p.at].offset === 0) ?? [];
  for (let at = prior?.through ?? 0; at < through; at++) {
    if (history[at].offset === 0 || at === through-1) pages.push({ at, record: new WeakRef(history[at]) });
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

function textRequest(json:Json, turnId:string, user:Json, upload=false) {
  const kinds=user?.internal_chat_message_metadata_passthrough?.content_item_kinds;
  if (upload) {
    const part=user?.content?.[1];
    if (user?.content?.length!==2 || part?.type!=="input_image" || typeof part.image_url!=="string" ||
        !part.image_url.startsWith("data:image/") || part.file_id!=null || !Array.isArray(kinds) ||
        kinds.length!==2 || kinds[1]!=="user.image") return;
    user={...user,content:[user.content[0]]};
  }
  if (!user || !plainMessage(user) ||
      user.role !== "user" || user.content.length !== 1 || !user.content[0].text.trim() ||
      (kinds!=null && (!Array.isArray(kinds) || kinds.length!==(upload?2:1) || kinds[0]!=="user.text")) ||
      user.content[0].text.length > 4096 ||
      (user.internal_chat_message_metadata_passthrough?.turn_id ?? turnId) !== turnId) return;
  return requestSettings(json, turnId);
}

function requestSettings(json: Json, turnId: string) {
  const {client_metadata:meta,previous_response_id,input,...request}=json;
  if (!meta || typeof request.model !== "string" || !request.model || meta.turn_id !== turnId ||
      (meta.root_turn_id != null && meta.root_turn_id !== turnId)) return;
  const turn=JSON.parse(meta["x-codex-turn-metadata"] ?? "{}");
  if (turn.sampling_request_id !== undefined && (typeof turn.sampling_request_id !== "string" ||
      !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(turn.sampling_request_id))) return;
  if ([turn.turn_id,turn.root_turn_id].some(id=>id!=null && id!==turnId)) return;
  // Empty on a user request, absent on a receipt. Never ignore real IDs.
  if (Array.isArray(turn.predecessor_response_ids) && !turn.predecessor_response_ids.length)
    delete turn.predecessor_response_ids;
  const stable=(obj:Json,ignore:string[])=>Object.keys(obj).sort().filter(k=>!ignore.includes(k)).map(k=>[k,obj[k]]);
  const ids=["turn_id","root_turn_id"];
  return fingerprint([stable(request,[]),stable(meta,[...ids,"x-codex-turn-metadata","x-codex-ws-stream-request-start-ms"]),
    stable(turn,[...ids,"turn_started_at_unix_ms","sampling_request_id"])]);
}

// The rollout carries provenance for an ordinary user text part that
// Codex omits on the wire. Preserve all other metadata and exact text.
function sameTextMessage(recorded:Json, sent:Json) { return forkInput([sent],[recorded]); }

// A completed, compacted CAM read cannot affect a new text turn if the
// upload and every copy have disappeared together. The panel also groups
// pixel-equivalent and inferred copies. Neither is sufficient for a socket.
function retiredForkCopies(index:ThreadIndex, history:Parsed[]) {
  const { items, compaction, copies } = index;
  if (!items || !compaction || index.aliases?.size || index.interrupted?.size) return false;
  const turns:number[] = [], seen=new Set<string>(), uses=new Map<string,number>();
  let owner="", active="", settings:string|undefined, enabled=false;
  for (const {type,payload:p} of history) {
    if (type==="session_meta") {
      if (active && owner!==p.id) return false;
      owner=p.id;
    } else if (type==="event_msg" && p.type==="task_started") {
      if (active || !p.turn_id || typeof p.turn_id!=="string" || seen.has(p.turn_id) ||
          !directOwner(owner,p,p.turn_id) || (p.turn_attribution!=null && !directOwner(owner,p.turn_attribution,p.turn_id))) return false;
      active=p.turn_id;
      seen.add(active);
      enabled=false;
    } else if (type==="event_msg" && p.type==="task_complete") {
      if (!active || p.turn_id!==active || p.error) return false;
      active="";
    } else if (type==="turn_context") {
      const next=textSettings(p,active);
      if (!active || !next || !directOwner(owner,p,active) || (settings && next!==settings)) return false;
      settings=next;
      enabled=true;
    } else if (type==="compacted") {
      if (active || p.replacement_history.some(changesReaderTools)) return false;
    } else if (type==="response_item") {
      if (changesReaderTools(p) || (p.internal_chat_message_metadata_passthrough?.turn_id ?? active)!==active) return false;
      if (p.call_id) uses.set(p.call_id,(uses.get(p.call_id)??0)+1);
      turns.push(active && enabled ? index.turnNumbers.get(active) ?? 0 : 0);
    }
  }
  const originals=new Map(index.images.map(im=>[im.id,im]));
  const remaining=new Set(copies.keys());
  const checked=new Set<number>();
  const keys=new Set<string>();
  for (const ref of findImages(items)) {
    if (keys.has(ref.key)) return false;
    keys.add(ref.key);
    const copy=copies.get(ref.key);
    if (!copy) continue;
    const original=originals.get(copy.of);
    if (!copy.compacted || copy.alias || copy.item!==ref.item || ref.item>=compaction.before ||
        !copy.turn || copy.turn>=index.turns || turns[ref.item]!==copy.turn || turns[ref.item-1]!==copy.turn ||
        !original?.compacted || !original.turn || turns[original.item]!==original.turn || original.turn>=copy.turn ||
        ref.fetchedId!==original.id || !ref.base64Chars || ref.base64Chars!==original.base64Chars ||
        !ref.mime?.startsWith("image/") || ref.mime!==original.mime || ref.contentId!==original.contentId) return false;
    const call=items[ref.item-1], result=items[ref.item];
    if (!checked.has(ref.item)) {
      if (call?.type!=="function_call" || call.name!=="mcp__codex_attachment_manager__cam_view_image" ||
          call.namespace!=null || typeof call.call_id!=="string" || uses.get(call.call_id)!==2 ||
          result.type!=="function_call_output" || result.call_id!==call.call_id || result.isError ||
          [call,result].some(item=>item.status!=null && item.status!=="completed") ||
          typeof call.arguments!=="string" || call.arguments.length>8192) return false;
      const args=parseResponseObject(call.arguments);
      if (Object.keys(args).length!==1 || !Array.isArray(args.ids) || result.output.length!==2*args.ids.length ||
          findImages([result]).length!==args.ids.length ||
          !args.ids.every((id:unknown,i:number)=>typeof id==="string" && result.output[2*i]?.type==="input_text" &&
            typeof result.output[2*i].text==="string" && result.output[2*i+1]?.type==="input_image" &&
            fetchedIdIn(result.output[2*i].text)===id))
        return false;
      checked.add(ref.item);
    }
    remaining.delete(ref.key);
  }
  return !remaining.size;
}

// Once the host has replayed a turn and CAM has already omitted every
// historical upload, a subsequent text result need not resend those bytes.
// No response that actually carried a picture can enter this path.
function omittedUploads(index:ThreadIndex, input:Json[], report:Json, saved:Selection, rebuilt=false, warmHistory?:Parsed[]) {
  if (!report.auto || (!rebuilt && !report.images) || report.replaced?.length!==report.images ||
      report.sentImageHashes?.length!==0 || report.locked?.length || report.revisionConflict ||
      report.archivedImages || report.nativeAudio || report.generatedOmissions || report.handoff ||
      index.notes.size || !index.items ||
      (index.copies.size && (!rebuilt || !warmHistory || report.images || report.copies?.length || !retiredForkCopies(index,warmHistory))) ||
      Object.keys(saved.pinned??{}).length || Object.keys(saved.unchecked).length ||
      !index.images.every(im=>im.kind==="upload" && im.source==="upload" && im.turn && im.turn<index.turns)) return false;
  if (rebuilt) {
    // An unavailable required resend also produces an empty "resent" array.
    // Prove that no original was required, including interrupted uploads.
    const dropped = index.images.filter(im=>im.compacted).length;
    if (report.compacted?.resent?.length || (report.compacted?.listed ?? 0) !== dropped ||
        dropped + report.images !== index.images.length || index.nativeVideoKeys?.size ||
        report.replayOmitted || report.omittedLogs || report.foldedCopies ||
        index.requestTurn?.disabled == null || disabledTurn(index) || index.readerToolsChanged) return false;
    const { leaveOut } = autoChoice(index, index.turns, {}, true);
    return index.images.every(im => im.replaceable && leaveOut.has(im.key));
  }
  if (report.compacted || index.images.length !== report.images) return false;
  const opening = input[0];
  const extra = input.length===index.items.length+1 && opening?.role==="developer" && plainMessage(opening) &&
    opening.internal_chat_message_metadata_passthrough?.content_item_kinds?.[0]==="model.base_instructions";
  const sent = extra ? input.slice(1) : input;
  return sent.every(item=>plainMessage(item) || (item.type==="message" && item.role==="user" &&
    Array.isArray(item.content) && item.content.every((p:Json)=>p?.type==="input_text" || p?.type==="input_image"))) &&
    forkInput(sent,index.items);
}

// A reconnect can repeat the prewarm instruction before the replacement.
// A tag alone cannot authorize an extra developer message. Match the entire
// instruction previously sent on this fork, including its ID and content.
function replayedInstruction(item:Json, fork:VerifiedFork) {
  const tag=item.internal_chat_message_metadata_passthrough, part=item.content?.[0];
  return !!fork.baseInstructionDigest && item.type==="message" && item.role==="developer" &&
    typeof item.id==="string" && !!item.id && item.id.length<512 && Object.keys(item).length===5 &&
    Array.isArray(item.content) && item.content.length===1 && part?.type==="input_text" &&
    typeof part.text==="string" && part.text.length<=128*1024 && Object.keys(part).length===2 &&
    tag && Object.keys(tag).length===1 && Array.isArray(tag.content_item_kinds) &&
    tag.content_item_kinds.length===1 && tag.content_item_kinds[0]==="model.base_instructions" &&
    forkItem(undefined,item).digest===fork.baseInstructionDigest;
}

// Only closed exchanges before the current task. Tool results must be
// text. Prior user uploads still require exact occurrence, full input
// equality and confirmed omission in the normal selection pass below.
function closedToolHistory(history:Parsed[], cut:number, start:number, through:number, thread:string) {
  const calls=new Set<string>(), turns=new Set<string>();
  let turn="", pending:Json|undefined, settings:string|undefined, enabled=false, answered=false;
  for (let i=cut;i<through;i++) {
    const {type,payload:p}=history[i];
    if (type==="event_msg" && p.type==="task_started") {
      if (turn || !p.turn_id || typeof p.turn_id!=="string" || turns.has(p.turn_id) ||
          !directOwner(thread,p,p.turn_id) || (p.turn_attribution!=null && !directOwner(thread,p.turn_attribution,p.turn_id))) return false;
      turn=p.turn_id;
      turns.add(turn);
      enabled=answered=false;
    } else if (type==="event_msg" && p.type==="task_complete" && turn) {
      if (p.turn_id!==turn || p.error || !answered || pending) return false;
      turn="";
    } else if (type==="turn_context" && !turn && turns.size) {
      return false;
    } else if (type==="turn_context" && turn) {
      const next=textSettings(p,turn);
      if (!next || (settings && settings!==next) || !directOwner(thread,p,turn)) return false;
      settings=next;
      enabled=true;
    } else if (type==="response_item") {
      const stamp=p.internal_chat_message_metadata_passthrough;
      if (!turn || !enabled || answered || (stamp?.turn_id??turn)!==turn || changesReaderTools(p)) return false;
      if (pending) {
        if (p.type!=="function_call_output" || p.call_id!==pending.call_id || typeof p.output!=="string" ||
            (p.status!=null && p.status!=="completed") || stamp?.turn_id!==turn ||
            !forkResults([p],forkItem(undefined,pending),turn)) return false;
        pending=undefined;
      } else if (p.type==="function_call") {
        if (i>=start || typeof p.call_id!=="string" || !p.call_id || calls.has(p.call_id) ||
            typeof p.name!=="string" || !p.name || typeof p.arguments!=="string" || p.status!=="completed" ||
            stamp?.turn_id!==turn || Object.keys(stamp).length!==1 ||
            Object.keys(p).some(k=>!["type","status","id","name","arguments","call_id","internal_chat_message_metadata_passthrough"].includes(k))) return false;
        calls.add(p.call_id);
        pending=p;
      } else if (i<start && p.type==="message" && p.role==="user" && p.id &&
          Array.isArray(p.content) && p.content.some((v:Json)=>v?.type==="input_image") &&
          p.content.every((v:Json)=>v?.type==="input_image" || (v?.type==="input_text" && typeof v.text==="string"))) {
        if (!stamp || stamp.turn_id!==turn) return false;
      } else if (plainMessage(p)) {
        if (p.role==="assistant") {
          if (!textAnswer(p)) return false;
          answered=true;
        }
      } else return false;
    } else if (type==="event_msg" && p.type==="turn_aborted") return false;
  }
  return enabled && turn===history[start].payload.turn_id && !pending && !answered;
}

// A compaction always requires a full input. Only that new input can grant
// a fresh continuation. The request index also contains pre-cut items, so
// compare the replacement plus the exact suffix rather than the whole log.
function matchesRebuild(history: Parsed[], through: number, index: ThreadIndex, input: Json[], turn: string, fork?: VerifiedFork, openingBase=false) {
  const cut = index.requestTurn?.compactionThrough;
  if (!cut || !index.compaction || !index.items || history.length > 16_384 ||
      (fork && fork.compactedThrough !== cut) || history.findLastIndex(r => r.type === "compacted") !== cut-1 ||
      history.slice(through).some(r => !incidental(r))) return false;
  const replacement = history[cut-1].payload.replacement_history;
  const marker = index.compaction.marker;
  if (!Array.isArray(replacement) || !marker || !isCompactionItem(marker) ||
      typeof marker.encrypted_content !== "string" || !marker.encrypted_content ||
      replacement.filter(isCompactionItem).length !== 1 || input.filter(isCompactionItem).length !== 1) return false;
  const start = history.findIndex(r => r.type === "event_msg" && r.payload.type === "task_started" && r.payload.turn_id === turn);
  if (start < cut || start >= through) return false;
  const task = history[start].payload;
  if (!fork && (!directOwner(index.threadId, task, turn) ||
      (task.turn_attribution != null && !directOwner(index.threadId, task.turn_attribution, turn)))) return false;
  const suffix=index.items.slice(index.compaction.before);
  const visible = [...replacement, ...suffix];
  const replay = fork?.firstTurn===turn && input.length===visible.length+1 && replayedInstruction(input[0],fork);
  // An empty-turn upgrade can race the first user submission. The host
  // sends its single prewarm instruction inline instead of warming twice.
  const combined = openingBase && fork?.multiTurn && !fork.firstTurn && input.length===visible.length+1;
  const tools = replay && suffix.some(v=>call(v) || output(v));
  if (tools && !closedToolHistory(history,cut,start,through,index.threadId)) return false;
  if (!visible.every((v,i) => isCompactionItem(v) || plainMessage(v) ||
      (tools && i>=replacement.length && (call(v) || output(v))) ||
      (v.type === "message" && v.role === "user" && Array.isArray(v.content) &&
       v.content.every((p:Json) => p?.type === "input_text" || p?.type === "input_image")))) return false;
  if (!forkInput(replay || combined ? input.slice(1) : input, visible,streamedImage)) return false;
  // Every surviving position must be the same occurrence as the original.
  const refs = findImages(input);
  return new Set(refs.map(r => r.key)).size === refs.length && refs.every(r => {
    const original = index.byKey.get(r.key);
    // Re-numbering identical unowned uploads after a partial compaction
    // can map the retained occurrence to a different source message.
    const item = input[r.item];
    return original && !original.compacted && same(original, r) && typeof item.id === "string" &&
      !!item.id && forkInput([item], [index.items![original.item]],streamedImage);
  });
}

function incidental(row: Parsed) {
  return row.type === "event_msg" && ["item_completed","token_count","thread_settings_applied"].includes(row.payload.type);
}

// Require the precise committed answer, end, next start, unchanged turn
// settings and the single user message, in that order. Never skip a result
// to find a later matching prompt, even if its contents are identical.
function nextText(history:Parsed[], prior:WsPrefix, turnId:string, json:Json, upload:boolean, forkOutput?:ForkDigest, control=false) {
  const proof=prior.text!;
  if (!control && (json.input.length!==1 || textRequest(json,turnId,json.input[0],upload)!==proof.request)) return -1;
  for (let i=0;i<prior.through;i++) {
    const r=history[i];
    if (r.type==="event_msg" && r.payload.type==="task_started" && r.payload.turn_id===turnId) return -1;
  }
  let stage=0, through=0;
  for (let i=prior.through;i<history.length;i++) {
    const {type,payload:p}=history[i];
    if (incidental(history[i])) continue;
    if (stage===0 && type==="response_item" && textAnswer(p)===proof.answer &&
        (p.internal_chat_message_metadata_passthrough?.turn_id ?? prior.turnId)===prior.turnId) {
      if (forkOutput && !forkAnswer(p, forkOutput, prior.turnId)) return -1;
      // The verified upload prefix had no notes. This single assistant
      // part is the only possible new source. Never re-index all images.
      if (proof.omittedLanguage) {
        const notes = new Map();
        addNotes(notes, p.content[0].text, null);
        if (notes.size) return -1;
      }
      stage++;
      continue;
    }
    if ((!forkOutput || control) && (stage === 2 || stage === 3) && (!directOwner(prior.threadId,p,turnId) ||
        (p.turn_attribution != null && !directOwner(prior.threadId,p.turn_attribution,turnId)))) return -1;
    if ((stage===1 && type==="event_msg" && p.type==="task_complete" && !p.error && p.turn_id===prior.turnId) ||
        (stage===2 && type==="event_msg" && p.type==="task_started" && p.turn_id===turnId) ||
        (stage===3 && type==="turn_context" && textSettings(p,turnId)===proof.settings)) { stage++; continue; }
    if (!control && stage===4 && type==="response_item" && sameTextMessage(p,json.input[0])) {
      stage++;
      through=i+1;
      continue;
    }
    return -1;
  }
  // Only wait for the new fork turn after the exact previous answer and
  // its task_complete are both durable. A missing end cannot prove a handoff.
  if (control) return stage===3 || stage===4 ? history.length : stage<3 ? 0 : -1;
  return forkOutput && stage < 2 ? -1 : through;
}

// Codex can submit a standalone control frame after an answer. It carries
// no materials and must never authorize a continuation of the old prefix.
function compactControl(json:Json, prior:WsPrefix, turnId:string) {
  if (json.input.length!==1 || Object.keys(json.input[0]).length!==1 || !prior.text?.answer ||
      prior.controlEnd || prior.readerTools || prior.generatedReader || !prior.sharedInstructions) return false;
  const meta=json.client_metadata;
  const turn=parseResponseObject(meta["x-codex-turn-metadata"]);
  if (turn.request_kind!=="compaction" || turn.turn_id!==turnId || turn.compaction?.phase!=="standalone_turn" ||
      turn.compaction.trigger!=="manual" || turn.compaction.reason!=="user_requested" ||
      (turn.model!=null && turn.model!==json.model)) return false;
  delete turn.compaction;
  turn.request_kind="turn";
  turn.model=json.model;
  const normalized={...json,client_metadata:{...meta,"x-codex-turn-metadata":JSON.stringify(turn)}};
  return requestSettings(normalized,turnId)===prior.text.request;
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
    const fork = ctx.verifiedFork;
    if (previous?.forkTextOnly && (!fork || !delta || previous.turnId!==turnId || !ctx.forkOutput || !ctx.calls?.length))
      return reject("fork requires fresh replay");
    if (fork?.firstTurn && !previous && fork.firstTurn!==turnId) return reject("fork turn changed");
    if (!fork) {
      const main = threadStatus(sessionsDir, threadId);
      if (main === undefined) return pending();
      if (main !== "main") return { ...reject("unsupported thread"), wsReason: main };
    }
    const saved = effectiveSelection(threadId, sessionsDir, dir);
    if (saved.threadId !== threadId || saved.auto !== true || (fork && !forkSelection(saved, threadId)))
      return reject("automatic selection required");
    const selection = fingerprint(saved);
    if (delta && previous?.selection !== selection) return reject("selection changed");
    const history = fork ? fork.read() : readVerifiedThreadHistory(sessionsDir, threadId);
    if (input[0]?.type==="compaction_trigger") {
      if (!delta || !previous || previous.turnId===turnId || !sameHistory(previous,history) ||
          (fork ? !fork.multiTurn || !ctx.forkOutput : !ctx.directControl) || !compactControl(json,previous,turnId))
        return reject("unverified compression");
      const end=nextText(history,previous,turnId,json,false,fork ? ctx.forkOutput : undefined,true);
      if (!end) return pending();
      if (end<0) return reject("unverified compression");
      return {ok:true,changed:false,json,report:{auto:true,images:0,replaced:[],locked:[],sentImageHashes:[]},
        prefix:{...previous,pages:pagesThrough(history,end),controlEnd:end,text:undefined,toolContinuation:undefined}};
    }
    const forkReady = fork ? fork.history(history, turnId) : true;
    // Only a cross-turn text delta can prove an incomplete suffix below.
    // A conflict (including a changed page, cut or explicit opt-out) is final.
    if (forkReady === false || (forkReady === undefined && (!delta || previous?.turnId === turnId)))
      return reject("unverified fork history");
    const prefix = { threadId, turnId, selection };
    if (!delta) {
      const agentTail = !!(fork?.multiTurn && ctx.checkOmissions && input.at(-1)?.type==="agent_message");
      const index = requestIndex(threadId, history, input, turnId,agentTail);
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
      const replayText = !fork && ctx.matchedBase && !index.images.length && !index.copies.size && !imageCount(input);
      const rebuilt = !agentTail && !!index.compaction && end === input.length && (fork || ctx.native !== false) &&
        matchesRebuild(history, through, index, replayText ? input.slice(1) : input, turnId, fork,ctx.openingBase);
      const selectionBound = saved.inheritedFrom == null || (fork && saved.inheritedFrom === fork.parent);
      if (fork && (index.conflictingImageTurn || !fork.history(history, turnId, through) ||
          index.requestTurn.disabled == null || disabledTurn(index))) return reject("unverified fork input");
      let textOnly:ReturnType<typeof sameTurnRebuild>;
      if (!rebuilt && fork?.multiTurn && ctx.checkOmissions && selectionBound && fork.compactedThrough &&
          index.requestTurn.compactionThrough === fork.compactedThrough && end === input.length &&
          !history.slice(through).some(row=>!incidental(row))) {
        const opening = fork.firstTurn===turnId ? replayedInstruction(input[0],fork) : ctx.openingBase;
        textOnly = sameTurnRebuild(history,through,index,opening ? input.slice(1) : input,turnId);
      }
      if (fork && (fork.compactedThrough ? !rebuilt && !textOnly : !forkInput(input,index.items!,streamedImage)))
        return reject("unverified fork input");
      const next = { ...json };
      const { changed, report } = rewriteIndexedInput(next, index, saved, sessionsDir, turnId, null, {
        nativeDir: fork || ctx.native === false ? undefined : dir, readerDir: fork ? undefined : dir,
        featureAfterTools: fork ? undefined : ctx.featureAfterTools, checkOmissions: ctx.checkOmissions, budget: !fork && ctx.fullLimit && ctx.stageReplay
          ? { dir, limit: ctx.fullLimit, group: "ws", stage: ctx.stageReplay, confirmedOnly: ctx.confirmedOnly } : undefined });
      if (report.skipped === "full replay exceeds limit") return reject(report.skipped);
      if (report.disabled && index.compaction) return reject("disabled compacted turn");
      if (report.skipped || report.historyUnavailable || !(report.auto || report.disabled)) return reject("full rewrite failed");
      if (report.images !== imageCount(input)) return reject("unsupported image");
      if (report.unknown) return pending();
      const stableUploads = !textOnly && selectionBound && (rebuilt || (changed && !index.compaction && through<=2048)) && end===input.length &&
        omittedUploads(index,input,report,saved,rebuilt,fork?.multiTurn ? history : undefined);
      if (fork && (imageCount(next.input) || ((fork.compactedThrough || report.compacted) && !stableUploads && !textOnly?.(report))))
        return reject("fork media requires HTTP");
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
      if (!report.disabled && ctx.generated && report.images && previewEnabled(history, through, turnId))
        markGenerated(ctx.generated, index, input, pinned, false);
      const attemptedImage = index.items!.slice(index.requestTurn.start).some(mayDisplayImage);
      let text:WsPrefix["text"];
      const initial=(v:Json,i:number)=>plainMessage(v) || (i===0 && v.type==="additional_tools" && v.role==="developer");
      const firstText = !changed && !report.images && !index.images.length && index.turns===1 && through<=128 &&
        input.slice(0,end).every(initial) && index.items!.every(initial);
      if ((!fork || fork.multiTurn) && (!index.copies.size || stableUploads) && selectionBound && end>0 &&
          (rebuilt || !history.some(r=>r.type==="compacted")) &&
          !disabledTurn(index) &&
          ((!fork && !index.compaction && firstText) || (rebuilt && replayText && !changed) || stableUploads)) {
        const context=history.slice(0,through).findLast(r=>r.type==="turn_context");
        const settings=context && textSettings(context.payload,turnId), request=textRequest(json,turnId,input[end-1]);
        if (last && settings && request && (!rebuilt || fork || directOwner(threadId, context!.payload, turnId)) &&
            sameTextMessage(last,input[end-1]))
          text={settings,request,...(stableUploads ? {omittedLanguage:currentLang()} : {})};
      }
      return { ok: true, changed, json: next, report,
        prefix: { ...prefix, through, attemptedImage, features: report.featureAt !== undefined, ...(text?{text}:{}),
          ...(report.disabled ? { disabled: true as const } : {}),
          ...(textOnly ? { forkTextOnly:true } : index.compaction ? { crossTurn:true } : {}),
          ...((fork || ctx.native) && text?.omittedLanguage ?
            { toolContinuation: { ...text, omittedLanguage:text.omittedLanguage } } : {}),
          ...(report.archivedImages > 0 || report.generatedOmissions > 0 ? { readerTools: fingerprint([json.tools]) } : {}),
          ...(report.generatedOmissions > 0 ? { generatedReader: report.generatedDeferred ? "deferred" : "explicit" } : {}),
          sharedInstructions: !index.requestTurn.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager"),
          pages: pagesThrough(history, through), ...(omitted?.size ? { omitted } : {}), ...batch } };
    }
    const prior = previous!;
    if (!sameHistory(prior, history)) return reject("history changed");
    if (prior.turnId!==turnId) {
      const upload=input.length===1 && input[0]?.content?.[1]?.type==="input_image";
      if (fork && (!fork.multiTurn || upload || !prior.toolContinuation || !ctx.forkOutput)) return reject("unverified fork turn");
      const through=nextText(history,prior,turnId,json,upload,fork ? ctx.forkOutput : undefined);
      if (through<0) return reject("unverified text turn");
      if (prior.text?.omittedLanguage && (upload || prior.text.omittedLanguage!==currentLang()))
        return reject("upload history changed");
      if (!through) return pending();
      if (!forkReady) return reject("unverified fork history");
      if (upload) {
        // A first upload can be appended after verified text. Re-run normal
        // selection and require that the exact original is still included.
        const index=requestIndex(threadId,history,input,turnId);
        const refs=findImages(input);
        if (index.requestAmbiguous || !index.requestTurn || index.compaction || index.readerDisabled ||
            index.images.length!==1 || index.copies.size || refs.length!==1 || !refs[0].base64Chars ||
            index.images[0].turn!==index.turns || index.images[0].kind!=="upload" ||
            index.images[0].contentId!==refs[0].contentId || !index.byKey.has(refs[0].key) ||
            Object.keys(saved.unchecked).length || Object.keys(saved.pinned??{}).length)
          return reject("unverified initial upload");
        const next={...json};
        const {changed,report}=rewriteIndexedInput(next,index,saved,sessionsDir,turnId,null,
          {readerDir:dir,featureAfterTools:ctx.featureAfterTools});
        const sent=findImages(next.input);
        if (!report.auto || report.skipped || report.unknown || report.replaced.length || sent.length!==1 ||
            sent[0].contentId!==refs[0].contentId) return reject("upload requires full replay");
        return {ok:true,changed,json:next,report,prefix:{...prior,turnId,through,pages:pagesThrough(history,through,prior),
          crossTurn:true,text:undefined,attemptedImage:true,features:report.featureAt!==undefined,...screens(index,input,{},refs,prior).batch}};
      }
      return {ok:true,changed:false,json,report:{auto:true,images:0,replaced:[],locked:[],sentImageHashes:[]},
        prefix:{...prior,turnId,through,crossTurn:true,forkRange:undefined,pages:pagesThrough(history,through,prior),text:{...prior.text!,answer:undefined},
          replayBytes:prior.replayBytes+replayFloor(input)}};
    }
    if (prior.text?.answer) return reject("completed text turn");
    let end = input.length;
    if (prior.forkTextOnly && end && forkCommandNotice(input[end-1],turnId)) end--;
    while (end && toolNotice(input[end - 1])) end--;
    const group = end === input.length ? input : input.slice(0, end);
    const through = suffixEnd(history, deltaEnd(history, prior.through, group, ctx.calls), input, end, turnId,prior.forkTextOnly);
    if (!through) return pending();
    if (through < 0) return reject("unverified tool group");
    const extension = history.slice(prior.through, through);
    if (readerChanged(prior, json, end, extension) || !stillReadable(ctx, prior, history)) return reject("image reader changed");
    if (extension.some(r=>r.type==="turn_context" && (!Array.isArray(r.payload.disabled_plugin_ids) ||
        r.payload.disabled_plugin_ids.some((v:unknown)=>typeof v !== "string" ||
          (!prior.disabled && v.split("@")[0]==="codex-attachment-manager"))))) return reject("disabled tool group");
    const pages = pagesThrough(history, through, prior);
    const refs = findImages(input);
    const results = extension.flatMap(r => r.type === "response_item" && output(r.payload) ? [r.payload] : []);
    // Ordinary same-turn delivery already passed deltaEnd. Stronger proof
    // is optional for retaining a main thread across the next user turn.
    // On a fork, failure still rejects the receipt itself.
    let proof: ForkDigest | undefined;
    if (fork || (prior.toolContinuation && ctx.native && ctx.forkOutput && !refs.length)) {
      try {
        const candidate = forkResults(input, ctx.forkOutput, turnId,prior.forkTextOnly);
        if (candidate && forkMatches(extension,candidate,turnId,prior.forkTextOnly)) proof = candidate;
      } catch { /* Unknown fields cannot grant cross-turn reuse. */ }
    }
    if (fork && (!proof || !fork.history(history, turnId, through)))
      return reject("unverified fork results");
    const recorded = findImages(results);
    if (recorded.length !== refs.length || refs.length !== imageCount(input) ||
      refs.some((ref, i) => ref.item !== recorded[i].item || !same(ref, recorded[i]))) return reject("image mismatch");
    if (prior.disabled) return { ok: true, changed: false, json,
      report: { disabled: true, images: refs.length, replaced: [], locked: [],
        sentImageHashes: refs.map(ref => ref.contentId.slice(0, 16)) },
      prefix: { ...prior, through, pages, replayBytes: prior.replayBytes + replayFloor(input),
        fixedBytes: prior.fixedBytes + toolFloor(input) } };
    const toolContinuation = prior.toolContinuation && proof && prior.toolContinuation.request === requestSettings(json,turnId) &&
      !extension.some(r=>r.type==="turn_context" && textSettings(r.payload,turnId)!==prior.toolContinuation!.settings)
      ? prior.toolContinuation : undefined;
    if (!refs.length) return { ok: true, changed: false, json, report: { auto: true, images: 0, replaced: [], locked: [], sentImageHashes: [] },
      prefix: { ...prior, through, pages, ...(fork && proof ? { forkRange: { start: prior.through, proof } } : {}),
        toolContinuation, text:toolContinuation ? { ...toolContinuation } : undefined,
        crossTurn:prior.crossTurn || !!toolContinuation,
        replayBytes: prior.replayBytes + replayFloor(input),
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
