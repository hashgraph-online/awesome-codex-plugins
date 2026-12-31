// Purpose: the engine's part for Codex (v0.11: split from proxy.ts, docs/history/v0.11/plan.md): where its requests go, which
// task and turn a request belongs to (Codex's own headers), whether the task needs rewriting, and the rewrite
// of a full Responses input on either transport using the task's index and selection.
// P2: requests of threads with unchecked images are rewritten. v0.3: automatic selection. v0.7: subagents and side
// chats. v0.8: feature lines. v0.10: images put back after a compaction. 2026-10-22: Codex logged in with an API key
// goes to api.openai.com/v1. 0.11.2: a placeholder keeps the notes it first went out with.
// Input: request headers and bodies, the thread's rollout and selection. Output: the body to send and a report.

import { isCompactionItem, lastCompaction } from "../protocols/openai-responses/compaction.ts";
import type { IncomingHttpHeaders } from "node:http";
import { join } from "node:path";
import { decodeBody, encodeBody, hasUnsafeInteger, type ParsedBody } from "../../core/engine/transport.ts";
import { BodyTooLarge } from "../../core/engine/request-body.ts";
import { revisionQuestion, type Described } from "../../core/words.ts";
import { ambiguousRevisions } from "../../core/revision-match.ts";
import { groupOriginals } from "./ws-images.ts";
import { nativeVideoImageKeys } from "./video-native.ts";
import { hasNativeAudio, nativeOwner, nativeReplay } from "./native-audio.ts";
import { currentLang } from "./language.ts";
import { effectiveSelection, SelectionUnavailable, sideChatSelection } from "./selection.ts";
import { SESSION_KEY, selectionDir, type Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { addCodexCompacted, rewriteItems } from "../protocols/openai-responses/rewrite.ts";
import { codexHome } from "./codexconfig.ts";
import { notesBy, type Notes } from "../../core/notes.ts";
import { autoChoice, earlierCopies, inTurnOut, inTurnTriggers } from "../../core/session.ts";
import { pixelHashOf, sessionMetaOf, sideChatOrigin, verifiedImages, writesNotes, type IndexedImage, type ThreadIndex } from "./thread-index.ts";
import { sideChatIndex } from "./side-chat.ts";
import { canonicalSelection, compactedImages, inferSideRecalled } from "./recalled.ts";
import { compactedHistory } from "./compacted-history.ts";
import { rolloverIndex, screenshotGroups } from "./screenshot-groups.ts";
import { loadRequestIndex } from "./request-index.ts";
import { exactInteger, InsufficientOmissions, type CheckOmissions } from "./request-reader.ts";
import { applyHandoff, type Offer } from "../protocols/handoff.ts";
import { generatedOmissions, type Access } from "./generated.ts";
import { generatedBudget, type GeneratedBatch } from "./generated-budget.ts";
import { earlierReplayNotes, fitReplay, replayBytes, replayTurn, type ReplayBudget } from "./replay.ts";
import { fitHistory, historyBytes } from "./history-budget.ts";
import { hasLogReader } from "./tool-logs.ts";
import { isUserThread } from "./binding.ts";

type Json = Record<string, any>;
export const UPSTREAM_HOST = "chatgpt.com";
// Where Codex logged in with an API key sends its requests without the plugin (its base URL https://api.openai.com/v1).
export const OPENAI_API_HOST = "api.openai.com";
export const CODEX_BASE = "/backend-api/codex/";

// Which task a request belongs to, from Codex's own turn metadata header.
// v0.7: and where that task came from: a side chat (a fork Codex keeps in memory only) names the task it was forked
// from, a subagent its parent (also in Codex's own header).
export type RequestIdentity = { threadId: string | null; turnId: string | null; windowId: string | null; forkedFrom: string | null; parentThreadId: string | null; subagentKind: string | null; turnTrigger: string | null };
export function requestIdentity(headers: IncomingHttpHeaders): RequestIdentity {
  let meta: Json = {};
  try { meta = JSON.parse(String(headers["x-codex-turn-metadata"] ?? "{}")); } catch { /* not JSON */ }
  const header = (name: string) => { const value = headers[name]; return (Array.isArray(value) ? value[0] : value) || null; };
  return {
    threadId: meta.thread_id ?? meta.session_id ?? null, turnId: meta.turn_id ?? null, windowId: header("x-codex-window-id"),
    forkedFrom: meta.forked_from_thread_id ?? null, parentThreadId: meta.parent_thread_id ?? header("x-codex-parent-thread-id"), subagentKind: meta.subagent_kind ?? null,
    turnTrigger: meta.turn_trigger ?? null,
  };
}

// A parent thread, side chat or conflicting session cannot use a main
// thread's reader even if it happens to carry the same tool declaration.
export function nativeRequest(headers: IncomingHttpHeaders, identity: RequestIdentity) {
  const { threadId, turnId, forkedFrom, parentThreadId, subagentKind } = identity;
  if (!threadId || !turnId || forkedFrom || parentThreadId || subagentKind) return false;
  try {
    const meta = JSON.parse(String(headers["x-codex-turn-metadata"]));
    return meta.thread_id === threadId && nativeOwner(threadId, meta, turnId) &&
      headers["x-openai-subagent"] == null && (!headers["thread-id"] || headers["thread-id"] === threadId);
  } catch { return false; }
}

// The images a request carried and the base64 characters each took, under the same keys as the thread index.
export function imageSizesOf(input: Json[]): Record<string, number> {
  return Object.fromEntries(findImages(input).map((ref) => [ref.key, ref.base64Chars]));
}

// Whether a thread's requests need a rewrite: something unchecked, or automatic selection
// used at some point (v0.3), since from then on the history may hold copies the model fetched, left out of later turns.
// v0.7: a side chat's, always (v0.8: the switch for subagents and side chats is gone).
export function needsRewrite(threadId: string | null, dir = selectionDir, sessionsDir = join(codexHome(), "sessions"), forkedFrom: string | null = null): boolean {
  if (!threadId) return false;
  try {
    if (sideChatOrigin(threadId, forkedFrom, sessionsDir)) return true;
    const selection = effectiveSelection(threadId, sessionsDir, dir);
    return Object.keys(selection.unchecked).length > 0 || !!selection.autoSince;
  } catch {
    // A locked selection file cannot authorize a long-lived transparent
    // tunnel. Recheck on the full request, with its latest selection.
    return SESSION_KEY.test(threadId);
  }
}

function requestSelection(threadId: string, sessionsDir: string, dir: string, forkedFrom: string | null) {
  try {
    const origin = sideChatOrigin(threadId, forkedFrom, sessionsDir);
    const saved = origin ? sideChatSelection(origin, sessionsDir, dir) : effectiveSelection(threadId, sessionsDir, dir);
    return { origin, saved };
  } catch { throw new SelectionUnavailable(); }
}

// A failed edit is never permission to send manually excluded originals.
export function assertOriginalAllowed(threadId: string, sessionsDir: string, dir: string, forkedFrom: string | null) {
  const { saved } = requestSelection(threadId, sessionsDir, dir, forkedFrom);
  if (Object.keys(saved.unchecked).length) throw new SelectionUnavailable();
}

// The turn a request belongs to, as numbered in the index; a turn not written to the rollout yet comes after the last.
// Without a turn id the last one counts as current, so its images are sent rather than left out.
export function currentTurnOf(index: ThreadIndex, turnId: string | null): number {
  if (!turnId) return index.turns;
  return index.turnNumbers.get(turnId) ?? index.turns + 1;
}

// 0.11.2: what a placeholder shows of an image's notes: the ratings noted by its own turn, or, for an image from
// before Codex's latest compaction, everything noted by then (the replies that held it are gone from the request). A
// rating noted later is in the model's own reply; added to a placeholder that went out before, it changed the request
// from that image on, and Codex's backend reads its prompt cache only up to the first difference (measured
// 2026-11-14). The index and the panel keep every rating.
export function shownNotes(index: ThreadIndex, image: IndexedImage, beforeItem?: number): Notes | undefined {
  if (index.compaction && image.item < index.compaction.before) return index.compaction.notes.get(image.id);
  return notesBy(index.notes.get(image.id), image.turn, beforeItem);
}

// A client may omit older replies even when its current turn aligns. Only
// freeze a placeholder when subsequent records survive in assistant output.
// Match in order, preserving repetitions, without reading tool or image data.
function lastMissingReply(index: ThreadIndex, input: Json[]): number {
  const records = (item: Json): string[] => item?.type === "message" && item.role === "assistant" && Array.isArray(item.content)
    ? item.content.flatMap((part: Json) => part?.type === "output_text" && typeof part.text === "string" &&
      part.text.includes("(cam") ? [part.text] : []) : [];
  const marker = lastCompaction(input, index.compaction?.marker);
  const wire = input.slice(marker + 1).flatMap(records);
  const items = index.items ?? [];
  const start = index.compaction?.before ?? 0;
  let seen = 0, missing = -1;
  for (let i = start; i < items.length; i++) {
    for (const text of records(items[i])) {
      if (wire[seen] === text) seen++;
      else missing = i;
    }
  }
  return missing;
}

// Code mode can forward just the image from a verified CAM fetch. Label that
// occurrence identically on deltas and full replays. Use the fetch's turn:
// treating it as an earlier, permanently included image would retroactively
// change the original placeholder into a duplicate and break the prefix.
export function currentAlias(index: ThreadIndex, ref: ImageRef, current: number): Described | undefined {
  const copy = index.copies.get(ref.key);
  if (!copy?.alias || copy.turn !== current || ref.fetchedId || !ref.base64Chars || !ref.mime) return;
  const original = index.aliases?.get(copy.alias);
  if (!original || original.id !== copy.of || original.contentId !== ref.contentId || original.mime !== ref.mime) return;
  return { ...original, turn: copy.turn };
}

// P2: replace the thread's unchecked images with placeholders.
// The report never contains conversation content.
// v0.3: with automatic selection on, the images of earlier turns that are not pinned instead; in either mode, copies
// the model fetched in an earlier turn.
// v0.7: a side chat's request carries the history of the task it came from: that task's index, with every one of its
// turns counting as earlier (sideChatSelection).
// v0.12: `pre`, the body the engine already decoded and parsed (transport.ts, parseBody); it is not parsed again.
export function rewriteBody(original: Buffer, encoding: string | undefined, threadId: string, sessionsDir: string, dir = selectionDir, turnId: string | null = null, forkedFrom: string | null = null, pre?: ParsedBody, options: { deferEncode?: boolean; resumeGroups?: boolean; handoff?: Offer | null; replayBudget?: ReplayBudget; native?: boolean } = {}): { body: Buffer; raw?: Buffer; report: Json } {
  const decoded = pre?.decoded ?? decodeBody(original, encoding);
  if (!decoded) return { body: original, report: { skipped: "undecodable body" } };
  const text = pre?.text ?? decoded.toString("utf8");
  let json: Json;
  try { json = pre?.json ?? JSON.parse(text); } catch { return { body: original, report: { skipped: "unparsable body" } }; }
  if (hasUnsafeInteger(text)) {
    // Only buffered inputs retain the entire source for a second parse.
    json = JSON.parse(text, exactInteger);
    if (pre) pre.json = json;
  }
  const budget = options.replayBudget;
  const input = json.input;
  // Ordinary buffered requests already have a final serialization below.
  // Reuse it as the capacity check. Restorations or handoffs can expand
  // the request substantially and must be priced on the first pass.
  const quick = budget && !budget.confirmedOnly && decoded.length <= budget.limit &&
    !options.handoff && Array.isArray(input) && !input.some(isCompactionItem)
    ? {...budget,confirmedOnly:true} : undefined;
  const rewrite = (amount?: ReplayBudget) => rewriteCodexInput({ json, text, exactIntegers: true }, threadId, sessionsDir, dir,
    turnId, forkedFrom, undefined, options.resumeGroups, options.handoff, undefined, amount, options.native);
  let { changed, report } = rewrite(quick ?? budget);
  if (!changed) return { body: original, report };
  let next = Buffer.from(JSON.stringify(json), "utf8");
  if (quick && next.length > quick.limit) {
    json.input = input;
    ({ changed,report } = rewrite(budget));
    if (!changed) return { body:original,report };
    next = Buffer.from(JSON.stringify(json), "utf8");
  }
  const summary = { ...report, decodedBefore: decoded.length, decodedAfter: next.length, encodedBefore: original.length };
  if (options.deferEncode) return { body: next, raw: next, report: summary };
  const body = encodeBody(next, encoding);
  return { body, report: { ...summary, encodedAfter: body.length } };
}

// Both the buffered and streaming readers hand over the whole input sequence, including tool call pairs.
// Only the buffered path can fall back to the original bytes when rewriting is unsafe.
export function rewriteCodexInput({ json, text, exactIntegers }: Pick<ParsedBody, "json" | "text"> & { exactIntegers?: true },
  threadId: string, sessionsDir: string, dir: string,
  turnId: string | null, forkedFrom: string | null, access?: Access, resumeGroups = false, handoff?: Offer | null,
  checkOmissions?: CheckOmissions, replayBudget?: ReplayBudget, native = true): { changed: boolean; report: Json } {
  if (!exactIntegers && hasUnsafeInteger(text)) return { changed: false, report: { skipped: "integer beyond 2^53 would change when re-serialized" } };
  if (!Array.isArray(json?.input)) return { changed: false, report: { skipped: "no input array" } };
  const { origin, saved } = requestSelection(threadId, sessionsDir, dir, forkedFrom);
  let index: ThreadIndex;
  try {
    index = origin ? sideChatIndex(sessionsDir, dir, threadId, origin, json.input) : loadRequestIndex(sessionsDir, threadId, json.input, turnId);
  } catch {
    // No trustworthy numbering. Keep incoming originals (including for the streaming reader).
    // A manual exclusion still applies to its exact occurrence key, without inferring any new ids.
    if (!saved.auto && Object.keys(saved.unchecked).length) {
      const rewritten = rewriteItems(json.input, ref => {
        const mark = saved.unchecked[ref.key];
        return mark ? { ...ref, id: mark.id, turn: null } : undefined;
      }, new Set(Object.keys(saved.unchecked)), () => null, currentLang());
      json.input = rewritten.items;
      return { changed: !!rewritten.report.replaced.length, report: { historyUnavailable: true, images: rewritten.report.images,
        replaced: rewritten.report.replaced.map(({ key: _key, ...rest }) => rest) } };
    }
    return { changed: false, report: { historyUnavailable: true } };
  }
  // Only official full HTTP requests have a replay budget. Reconstruct the
  // same verified tool boundaries even when the WS process is already gone.
  // Keep the earlier explicit collision hint for legacy rollout formats.
  const replay = resumeGroups && saved.auto && !origin && !index.requestAmbiguous;
  const httpGroups = !handoff && !!replayBudget && (replay ||
    (native && !!turnId && !origin && !forkedFrom && !access && json.previous_response_id == null &&
      (index.images.length > 0 || index.copies.size > 0) && replayTurn(index, turnId, saved) &&
      isUserThread(sessionMetaOf(sessionsDir, threadId))));
  // Only the winning local render may publish a receipt. Reuse the same
  // verified timeline and selection, never an already edited candidate.
  let proofFailed = false;
  const verify: CheckOmissions | undefined = checkOmissions && ((...args) => {
    try { checkOmissions(...args); }
    catch (error) {
      // The planner can skip an oversized trial. Never retry a broken verifier.
      if (args[4] !== "trial" || !(error instanceof BodyTooLarge)) proofFailed = true;
      throw error;
    }
  });
  const render = (amount?: ReplayBudget) => {
    let receipt: Parameters<ReplayBudget["stage"]> | undefined;
    const candidate = { ...json };
    const selected = rewriteIndexedInput(candidate, index, saved, sessionsDir, turnId, origin, { access, readerDir: dir,
      nativeDir: native && !forkedFrom ? dir : undefined, featureAfterTools: replay || undefined, checkOmissions: verify,
      httpGroups, budget: amount && { ...amount, group: replay && !httpGroups ? "replay" : undefined,
        stage: (...args) => { receipt = args; } } });
    if (receipt) amount!.stage(...receipt);
    json.input = candidate.input;
    return selected;
  };
  let result: ReturnType<typeof render>;
  try { result = render(replayBudget); }
  catch (error) {
    if (!replayBudget || !turnId || origin || access || forkedFrom || json.previous_response_id ||
        !replayTurn(index, turnId, saved)) throw error;
    if (error instanceof InsufficientOmissions && checkOmissions && replayBudget.ingressLimit &&
        replayBudget.ingressLimit > replayBudget.limit) {
      // Mandatory content alone may exceed the preferred replay size.
      // Re-plan once under the actual HTTP ceiling with the same proof.
      result = render({ ...replayBudget, limit: replayBudget.ingressLimit });
      result.report.replayAtIngressLimit = true;
    } else if (!proofFailed && !(error instanceof BodyTooLarge)) {
      // A failed optimization must not remove normal selection, pins or
      // exclusions. Never bypass a failed ingress proof or replay raw bytes.
      result = render();
      result.report.replayUnavailable = true;
    } else throw error;
  }
  // External images live only in this outbound result, never in local numbering.
  if (handoff && !origin && saved.auto && !index.requestAmbiguous && !index.compaction && !result.report.unknown && !disabledTurn(index)) {
    let applied;
    try { applied = applyHandoff("codex", json.input, handoff); }
    catch { result.report.handoffUnavailable = true; }
    if (applied) {
      json.input = applied.list;
      result.changed = true;
      result.report.handoff = { images: applied.images };
    }
  }
  // A planner failure drops its budget and receipts, not the already
  // verified group boundaries. Price those against the final HTTP input.
  const regroup = httpGroups && result.report.replayUnavailable && replayBudget?.ingressLimit;
  if (result.changed && (regroup || (replay && !httpGroups))) {
    try { json.input = groupedHttpInput(json, json.input, replayBudget); }
    catch { result.report.groupingUnavailable = true; }
  }
  return result;
}

function groupedHttpInput(json: Json, input: Json[], budget?: ReplayBudget) {
  const hard = budget?.ingressLimit;
  const plan = groupOriginals(input, findImages(input), "replay", budget && hard
    ? () => hard - replayBytes(json, input, budget, hard) : undefined);
  return "input" in plan ? plan.input : input;
}

// A managed full frame has already verified the request prefix. Use that
// exact snapshot for both the rewrite and the next continuation's cursor.
type RewriteOptions = {
  readerDir?: string;
  nativeDir?: string;
  access?: Access; featureAfterTools?: boolean; checkOmissions?: CheckOmissions;
  budget?: ReplayBudget;
  httpGroups?: boolean;
  folded?: ReadonlySet<string>;
  // Isolated replays only. Never set from a request, preference or proxy.
  // Previously included upload occurrences, bound to their original bytes.
  replayUploads?: ReadonlyMap<string,string>;
};
type RenderContext={
  index:ThreadIndex; selection:Selection; sessionsDir:string; turnId:string|null; origin:string|null;
  replayIndex:ThreadIndex;
  ingressImages:ImageRef[];
  requestImages:ImageRef[];
  httpGroups?: ReplayBudget;
  drafts?: GeneratedBatch;
  history?: (omitted: ReadonlySet<string>) => ReturnType<typeof compactedHistory>;
};
const audioNote = (text: string) => ({ type: "message", role: "developer", content: [{ type: "input_text", text }] });
export function disabledTurn(index:ThreadIndex) {
  return index.readerDisabled === true ||
    index.requestTurn?.disabled?.some(id=>id.split("@")[0] === "codex-attachment-manager") === true;
}

export function rewriteIndexedInput(json: Json, index: ThreadIndex, saved: Selection, sessionsDir: string,
  turnId: string | null, origin: string | null, options: RewriteOptions = {}) {
  // Revocations on either side of a compaction belong to this same turn.
  // Never reconstruct an original, label, audio manifest or project handoff.
  // Explicit manual exclusions still go through the visual filter below.
  if (disabledTurn(index)) {
    if (!saved.auto) return rewriteVisualInput(json, index, saved, sessionsDir, turnId, origin, options);
    const images = findImages(json.input);
    options.checkOmissions?.(index, images, [], []);
    return { changed:false, report: { images:images.length, replaced:[], disabled:true } as Json };
  }
  // Price the smaller input before deciding whether images and logs fit.
  // Insert any missing-audio list only after position-sensitive operations.
  let audio: ReturnType<typeof nativeReplay>;
  // Oversized requests may shrink existing audio in place. Do not expand
  // a manifest-only input or change the image slots used by ingress proof.
  if (options.nativeDir && !origin && turnId && !options.access && !json.previous_response_id &&
      (!options.checkOmissions || hasNativeAudio(json.input))) {
    try { audio = nativeReplay(json, index, sessionsDir, options.nativeDir, saved, turnId, currentLang(), !!options.budget); }
    catch { /* Unverifiable inputs keep the original sound. */ }
  }
  if (!audio) return rewriteVisualInput(json, index, saved, sessionsDir, turnId, origin, options);
  const body = { ...json, input: audio.input };
  // Reserve the base manifest without shifting original request positions.
  const budget = options.budget;
  let note = audio.manifest ? audioNote(audio.manifest) : undefined;
  const reservedBytes = note ? Buffer.byteLength(JSON.stringify(note)) + Number(body.input.length > 0) : 0;
  if (options.checkOmissions && audio.report.savedBytes <= reservedBytes)
    return rewriteVisualInput(json, index, saved, sessionsDir, turnId, origin, options);
  if (note && budget) {
    options = { ...options, budget: { ...budget, reservedBytes } };
  }
  const result = rewriteVisualInput(body, index, saved, sessionsDir, turnId, origin, options);
  if (result.report.skipped) return result;
  let report = audio.report;
  if (audio.comparisons && budget && turnId) {
    try {
      const pressure = budget.pressure?.bind(index, turnId, canonicalSelection(index, saved));
      const limit = Math.min(budget.limit, pressure?.limit ?? Infinity);
      for (const trial of audio.comparisons(body.input)) {
        const notice = trial.manifest ? audioNote(trial.manifest) : undefined;
        const input = notice ? [...trial.input, notice] : trial.input;
        if (historyBytes({ ...json, input }, budget, limit) > limit) continue;
        body.input = trial.input;
        report = trial.report;
        note = notice;
        break;
      }
    } catch { /* An unpriceable comparison leaves the verified base intact. */ }
  }
  if (note) {
    report.savedBytes -= Buffer.byteLength(JSON.stringify(note)) + Number(body.input.length > 0);
    let at = lastCompaction(body.input, index.compaction?.marker) + 1;
    while (body.input[at]?.type === "additional_tools") at++;
    body.input = [...body.input.slice(0, at), note, ...body.input.slice(at)];
  }
  json.input = body.input;
  return { changed: true, report: { ...result.report, nativeAudio: report } };
}

function rewriteVisualInput(json: Json, index: ThreadIndex, saved: Selection, sessionsDir: string,
  turnId: string | null, origin: string | null, options: RewriteOptions) {
  // All trial renders start with the same occurrences. A log candidate
  // only substitutes text in place, never changing an image or its slot.
  const selection = canonicalSelection(index, saved);
  // Ingress must reconcile every deferred image, including frames that
  // stay in a protected result and never participate in image selection.
  const ingressImages = findImages(json.input);
  let refs = ingressImages;
  if (selection.auto && !origin && !options.access) index = rolloverIndex(index, currentTurnOf(index, turnId));
  const nativeVideoKeys = nativeVideoImageKeys(json.input, refs, index.nativeVideoKeys);
  if (nativeVideoKeys) index = { ...index, nativeVideoKeys };
  // Replay checks entire actions against the rollout, even when only
  // independent stills can be selected or replaced.
  const replayIndex = index;
  if (nativeVideoKeys && selection.auto) {
    index = { ...index, images: index.images.filter(im => !nativeVideoKeys.has(im.key)) };
    refs = refs.filter(ref => !nativeVideoKeys.has(ref.key));
  }
  // Price exactly the same manifest in every trial, including HTTP requests
  // to registered providers which have no official replay budget.
  const dir = options.readerDir;
  let plan: ReturnType<typeof compactedHistory> | null;
  const history = index.compaction && turnId && !origin && !options.access && dir
    ? (omitted: ReadonlySet<string>) => {
        if (plan === undefined) plan = compactedHistory(json, index, selection, turnId, dir, refs, omitted) ?? null;
        return plan ?? undefined;
      } : undefined;
  const context: RenderContext={index,selection,sessionsDir,turnId,origin,replayIndex,ingressImages,requestImages:refs,history,
    httpGroups: options.httpGroups ? options.budget : undefined};
  const budget=options.budget;
  const meta = budget && turnId && !origin && !options.access && !options.replayUploads
    ? sessionMetaOf(sessionsDir, saved.threadId) : null;
  if (budget && turnId && meta && replayTurn(index,turnId,selection) && isUserThread(meta)) {
    // All history and size trials must see the same generation boundaries.
    if (options.nativeDir && meta.id === saved.threadId && (meta.source === "cli" || meta.source === "vscode"))
      context.drafts = generatedBudget(json, index, selection, turnId, options.nativeDir);
    const render = (body: Json, amount: ReplayBudget, folded?: ReadonlySet<string>) =>
      renderIndexed(body, context, { ...options, budget: amount, folded });
    const canReadLogs = () => hasLogReader(json, index, turnId, budget.dir);
    return fitHistory(json, index, turnId, selection, budget, render, canReadLogs) ?? render(json, budget);
  }
  return renderIndexed(json, context, options);
}

function renderIndexed(json: Json, context:RenderContext, options: RewriteOptions,
  trial?: {cuts: ReadonlyMap<string,number>; limit:number; verify?: CheckOmissions;
    earlier?: ReadonlyMap<string,number>}): { changed: boolean; report: Json } {
  const { access } = options;
  const {index,selection,sessionsDir,turnId,origin,requestImages}=context;
  const threadId = selection.threadId;
  // Keep log replay and usage accounting in the caller. Only skip the
  // image renderer when neither the wire nor the index has any media.
  if(selection.auto&&!origin&&!access&&!options.checkOmissions&&!index.compaction&&
      !index.images.length&&!index.copies.size&&!requestImages.length)
    return {changed:false,report:{auto:true,images:0,replaced:[],locked:[],sentImageHashes:[]}};
  // v0.8: feature lines in a task's own requests, not a side chat's or a subagent's.
  const features = !origin && !disabledTurn(index) && writesNotes(sessionsDir, threadId);
  const current = origin ? index.turns + 1 : currentTurnOf(index, turnId);
  const copies = earlierCopies(index, current);
  for (const key of options.folded ?? []) {
    const copy=index.copies.get(key);
    if(copy)copies.set(key,copy.of);
  }
  // A switch to manual must hide exact CAM copies of excluded originals,
  // while independent appearances of the same bytes stay selectable.
  // Side chats have no rollout for their own calls, only the wire output.
  if (!selection.auto && (origin || index.copies.size) && Object.keys(selection.unchecked).length) {
    const inferred = origin && inferSideRecalled(json.input, requestImages, index);
    const excluded = new Map(index.images.filter(im => selection.unchecked[im.key]?.id === im.id).map(im => [im.id, im]));
    for (const ref of requestImages) {
      const copy = index.copies.get(ref.key);
      const id = inferred ? ref.fetchedId ?? inferred(ref) : copy?.turn === current ? copy.of : null;
      if (!id) continue;
      const original = excluded.get(index.aliases?.get(id)?.id ?? id);
      if (original?.base64Chars && original.mime === ref.mime && original.contentId === ref.contentId) copies.set(ref.key, original.id);
    }
  }
  if (copies.size && index.items) {
    const recorded = new Map(findImages(index.items).map(ref => [ref.key, ref]));
    for (const ref of requestImages) {
      if (origin && !index.copies.has(ref.key)) continue;
      const stored = recorded.get(ref.key);
      if (!stored || stored.contentId !== ref.contentId || stored.mime !== ref.mime) copies.delete(ref.key);
    }
  }
  // v0.3: automatic selection (core/session.ts); v0.10: images sent once more for their feature line, marked in their
  // labels.
  // Parallel calls can return several consecutive output items in one request.
  const action = (item: Json) => item?.role === "assistant" || item?.type === "function_call" || item?.type === "custom_tool_call";
  const batches = (end?: number) => ({
    request: { actions: (end === undefined ? json.input : json.input.slice(0, end)).map(action),
      images: end === undefined ? requestImages : requestImages.filter(ref => ref.item < end) },
    compacted: index.compaction && index.items ? {
      actions: index.items.slice(0, index.compaction.before).map((item, i) => !index.compaction?.summaries?.has(i) && action(item)),
      images: index.images.filter(image => image.compacted),
    } : undefined,
  });
  const chosen = selection.auto ? autoChoice(index, current, selection.pinned ?? {}, features, undefined, batches) : null;
  const leaveOut = chosen?.leaveOut ?? new Set(Object.keys(selection.unchecked));
  const history = chosen && features ? context.history?.(leaveOut) : undefined;
  for (const key of history?.archived ?? []) leaveOut.add(key);
  const folded = history?.copies.size
    ? new Set([...history.copies, ...(options.folded ?? [])]) : options.folded;
  if (chosen && origin) {
    const originals = verifiedImages(index);
    for (const ref of requestImages) {
      const image = index.byKey.get(ref.key);
      if (image && leaveOut.has(ref.key) && (image.mime !== ref.mime || !originals.available(image))) leaveOut.delete(ref.key);
    }
  }
  // A provider file id carries no local bytes for CAM to fetch later.
  // Preserve the incoming reference unless the user explicitly excluded it.
  if (chosen) for (const ref of requestImages) if (!ref.base64Chars) {
    leaveOut.delete(ref.key);
    copies.delete(ref.key);
  }
  const awaiting = chosen?.awaiting ?? new Set<string>();
  // Only an embedding host can supply live capability evidence. Never read this from request JSON.
  const generated = access && access.turnId === turnId && chosen && features && !origin
    ? generatedOmissions(index, sessionMetaOf(sessionsDir, threadId), json, current, selection.pinned ?? {}, access) : undefined;
  if (generated) for (const key of generated.cutoffs.keys()) leaveOut.add(key);
  const primary = selection.auto && features && !!turnId && !!index.requestTurn && !index.requestAmbiguous &&
    !index.requestTurn.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager");
  const drafts = primary ? context.drafts : undefined;
  if (drafts) for (const key of drafts.cutoffs.keys()) leaveOut.add(key);
  // Trials run the real renderer from the same immutable source. Only the
  // final pass can approve HTTP ingress credit or change the outgoing input.
  let cuts = trial?.cuts;
  let earlier = trial?.earlier;
  if (primary && turnId && options.budget && !origin && !access && !options.replayUploads &&
      (requestImages.length >= 2 || index.requestTurn?.compactions?.length || index.earlierTurns) &&
      isUserThread(sessionMetaOf(sessionsDir,threadId))) {
    let last: { input: Json[]; proposed: ReadonlyMap<string,number>; changed: boolean; report: Json } | undefined;
    const budget = options.budget;
    earlier = earlierReplayNotes(context.replayIndex,selection,leaveOut,budget.dir);
    cuts = fitReplay(context.replayIndex, turnId, selection, json.input, context.ingressImages, leaveOut, budget, (proposed, trialLimit) => {
      const candidate = { ...json };
      const result = renderIndexed(candidate, context,
        { featureAfterTools: options.featureAfterTools, folded:options.folded }, { cuts:proposed,limit:trialLimit,verify:options.checkOmissions,earlier });
      // Equal-sized alternatives can refer to entirely different actions.
      // Only the exact immutable trial can be reused for the final output.
      last = result.report.trialOversize ? undefined : { input: candidate.input, proposed, ...result };
      return { json: candidate, report: result.report };
    },folded);
    if (last && last.proposed === cuts && !options.checkOmissions) {
      json.input = last.input;
      return { changed: last.changed, report: last.report };
    }
  }
  if (cuts) for (const key of cuts.keys()) leaveOut.add(key);
  const temporary = new Set<string>();
  if (options.replayUploads?.size && primary && !access && !index.compaction && threadId === index.threadId) {
    const uploads = new Map<number, ImageRef[]>();
    for (const ref of requestImages) if (json.input[ref.item]?.role === "user") {
      if (!uploads.has(ref.item)) uploads.set(ref.item, []);
      uploads.get(ref.item)!.push(ref);
    }
    for (const [item, group] of uploads) {
      // No restoration, no splitting a message, no changing pins or copies.
      if (group.some(ref => {
        const im = index.byKey.get(ref.key);
        return !im || im.source !== "upload" || im.turn == null || im.turn >= current ||
          !ref.base64Chars || ref.source !== "upload" || im.mime !== ref.mime || im.contentId !== ref.contentId ||
          !leaveOut.has(ref.key) || copies.has(ref.key) || options.replayUploads!.get(ref.key) !== im.contentId;
      })) continue;
      if (group.length !== json.input[item].content.filter((p: Json) => p.type === "input_image").length) continue;
      for (const ref of group) {
        leaveOut.delete(ref.key);
        temporary.add(ref.key);
      }
    }
  }
  const triggers = primary && leaveOut.size && index.notes.size
    ? inTurnTriggers(rolloverIndex(index, "all"), selection.pinned ?? {}, batches) : undefined;
  const missing = triggers?.size || cuts?.size || earlier?.size || drafts ? lastMissingReply(index, json.input) : -1;
  const describe = (ref: ImageRef): Described | undefined => {
    const known = index.byKey.get(ref.key);
    if (known && known.contentId !== ref.contentId) return undefined;
    // v0.8: with what the model noted about it, for its placeholder.
    const trigger = triggers?.get(ref.key);
    const regular = trigger ? index.byKey.get(trigger)?.item : undefined;
    const pressure = cuts?.get(ref.key) ?? earlier?.get(ref.key);
    const draft = drafts?.cutoffs.get(ref.key) ?? drafts?.notes.get(ref.key);
    const at = Math.min(regular ?? Infinity, pressure ?? Infinity, draft ?? Infinity);
    const cutoff = Number.isFinite(at) && at > missing ? at : generated?.cutoffs.get(ref.key);
    const notes = known ? shownNotes(index, known, cutoff) : undefined;
    if (known) return { ...known, ...(notes ? { notes } : {}), ...(awaiting.has(known.key) ? { awaiting: true } : {}) };
    if (chosen && index.copies.get(ref.key)?.alias) return currentAlias(index, ref, current);
    const stored = selection.unchecked[ref.key];
    return stored ? { id: stored.id, name: ref.name, label: ref.label, kind: ref.kind, turn: null, width: ref.width, height: ref.height } : undefined;
  };
  const pixels = (ref: ImageRef) => {
    const known = index.byKey.get(ref.key);
    // A cached null also counts. Rereading a deferred JPEG for every comparison cannot produce a PNG hash.
    return known?.contentId === ref.contentId ? known.pixelSha256 : pixelHashOf(json.input, ref);
  };
  // A WS delta cannot insert instructions before an already sent tool call.
  // Use its append position even on HTTP, reconnects and later turns. The
  // separate generation experiment controls its own instruction anchors.
  const sharedInstructions = !!primary && !access;
  const featureAfterTools = options.featureAfterTools ?? sharedInstructions;
  // Decide from the first upload alone. Later batches, edits and changing
  // tool output must not move or replace the opening instructions.
  const opening = requestImages[0];
  const uploadBatch = !!primary && !index.compaction && opening?.source === "upload" &&
    json.input[opening.item]?.role === "user" && requestImages.length >= 4 &&
    requestImages.slice(0,4).every(r => r.item === opening.item && r.source === "upload" &&
      r.replaceable && r.base64Chars > 0 && index.byKey.get(r.key)?.contentId === r.contentId);
  // Keep legacy manual exclusions and their proven copies effective even
  // inside a mixed result. Never label the remaining frames individually.
  const protectedKeys = index.nativeVideoKeys;
  const editable = !selection.auto && protectedKeys
    ? requestImages.filter(r => !protectedKeys.has(r.key) || leaveOut.has(r.key) || copies.has(r.key))
    : requestImages;
  const rewritten = rewriteItems(json.input, describe, leaveOut, pixels, { lang: currentLang(), copies, features, featureAfterTools, uploadBatch,
    generated: generated && { anchors: generated.anchors,
      earlierTools: end => new Set(inTurnOut(index, current, selection.pinned ?? {}, () => batches(end))) },
    restoredBatch: generated?.restoredBatch,
    compactionMarker: index.compaction?.marker,
    ...(selection.auto ? { auto: { currentTurn: current, numberedScreens: primary, sharedInstructions, temporary } } : {}) },editable);
  const { report } = rewritten;
  const needed = features && index.compaction ?
    compactedImages(index, current, !!selection.auto, requestImages, report.replaced, leaveOut, folded) : null;
  if (needed?.resend.length || trial?.verify) {
    // Never materialize a pile of pinned pre-compaction images to learn
    // that their base64 alone is already over budget. Provisional HTTP/WS
    // history must also earn enough credit before any original is read.
    const resend = needed?.resend ?? [];
    const minimum = resend.reduce((n,r) => n + r.base64Chars, 0);
    if (trial) {
      if (minimum >= trial.limit) return { changed:false,report:{trialOversize:true} };
      // Audio savings can meet the replay target without earning enough
      // image credit. Keep looking even when no pins need to be restored.
      try { trial.verify?.(index, context.ingressImages, report.replaced, resend, "trial"); }
      catch (e) {
        if (e instanceof BodyTooLarge) return { changed:false,report:{trialOversize:true} };
        throw e;
      }
    } else if (options.budget?.group === "ws" && minimum >= options.budget.limit)
      return { changed:false,report:{skipped:"full replay exceeds limit"} };
  }
  if (options.checkOmissions) options.checkOmissions(index,context.ingressImages,
    primary && !origin && !access ? report.replaced : [],needed?.resend ?? []);
  let items = rewritten.items;
  // v0.10: after Codex compacted the task, the images its compaction did not keep (thread-index.ts), right after its
  // compaction item: pinned ones (in manual mode, checked ones) as originals, the others by ID.
  let compacted: Json | null = null;
  let manifest: Set<string> | undefined;
  if (needed) {
    const listed = needed.listed.map(image => describe(image)!).filter(Boolean);
    const originals = verifiedImages(index);
    const resend = needed.resend.flatMap((image) => {
      const data = originals.data(image);
      return data ? [{ image: describe(image)!, url: `data:${image.mime ?? "image/png"};base64,${data}` }] : [];
    });
    // Exclude every intended resend, even if its original is currently unavailable.
    const allowed = new Set(listed.map(image => image.id));
    for (const image of needed.resend) allowed.delete(image.id);
    const groups = selection.auto && !origin ? screenshotGroups(index, allowed,
      new Set(Object.values(selection.pinned ?? {}).map(pin => pin.id))).map(group => group.map(image => image.id)) : [];
    const added = addCodexCompacted(items, listed, resend, { lang: currentLang(), auto: !!selection.auto, groups, after: index.compaction?.marker });
    if (added.at !== null) {
      manifest = allowed;
      items = added.items;
      compacted = { at: added.at, listed: listed.length, resent: resend.map(({ image }) => image.id) };
    }
  }
  // Only a verified current user question may cause a clarification. Match
  // visible, already omitted uploads and never echo their notes into policy.
  let conflict: string[] = [];
  if (primary && !report.unknown && index.items && index.requestTurn && report.replaced.length + temporary.size + (manifest?.size ?? 0) >= 2) {
    const question = (item: Json) => item?.type === "message" && item.role === "user" &&
      Array.isArray(item.content) && item.content.length === 1 && item.content[0]?.type === "input_text" &&
      typeof item.content[0].text === "string" ? item.content[0].text as string : null;
    function lastUser(list: Json[]) {
      for (let i = list.length - 1; i >= 0; i--) if (list[i]?.role === "user") return i;
      return -1;
    }
    const at = lastUser(items);
    const prompt = question(items[at]);
    const last = lastUser(index.items);
    if (prompt && prompt.length <= 2048 && last >= index.requestTurn.start && question(index.items[last]) === prompt) {
      const visible = new Set(report.replaced.filter(r => r.mode === "plain").map(r => r.id));
      // Freeze evidence at the question. A correction or new tool result
      // later in its turn cannot insert a new instruction before the question.
      const candidates = index.images.flatMap(im => {
        if ((!visible.has(im.id) && !manifest?.has(im.id) && !temporary.has(im.key)) || im.source !== "upload" ||
            im.item >= last || im.turn == null || im.turn >= current) return [];
        const note = index.compaction && im.item < index.compaction.before
          ? index.compaction.notes.get(im.id)?.line : notesBy(index.notes.get(im.id), null, last)?.line;
        const digest = im.pixelSha256 ? im.width + "x" + im.height + ":" + im.pixelSha256 : im.contentId;
        return note ? [{id: im.id, digest, note}] : [];
      });
      conflict = ambiguousRevisions(prompt, candidates);
      if (conflict.length) {
        items.splice(at, 0, { type: "message", role: "developer", content: [
          {type: "input_text", text: revisionQuestion(conflict, currentLang())},
        ] });
      }
    }
  }
  // Count only decisions that actually reached the wire. An unused copy
  // may have forced the corresponding original back into this request.
  let archivedImages = 0;
  if (history?.ids.size) {
    const replaced = new Set(report.replaced.map(entry => entry.id));
    const restored = new Set(compacted?.resent);
    for (const id of history.ids)
      if (manifest?.has(id) || (replaced.has(id) && !restored.has(id))) archivedImages++;
  }
  const summary: Json = {
    images: report.images,
    replaced: report.replaced.map(({ key: _key, ...rest }) => rest),
    locked: report.locked,
    sentImageHashes: report.sentContentIds.map((id) => id.slice(0, 16)),
    ...(selection.auto ? { auto: true } : {}),
    ...(cuts?.size ? { replayOmitted: cuts.size } : {}),
    ...(drafts?.cutoffs.size ? { generatedOmissions: report.replaced.filter(r => drafts.cutoffs.has(r.key)).length,
      ...(drafts.deferred ? { generatedDeferred: true } : {}) } : {}),
    ...(archivedImages ? { archivedImages } : {}),
    ...(uploadBatch ? { uploadBatch: true } : {}),
    ...(conflict.length ? { revisionConflict: conflict } : {}),
    ...(report.copies.length ? { copies: report.copies } : {}),
    ...(origin ? { sideChatOf: origin } : {}),
    ...(report.featureAt !== undefined ? { featureAt: report.featureAt, labeled: report.labeled ?? 0 } : {}),
    ...(report.unknown ? { unknown: report.unknown } : {}),
    ...(compacted ? { compacted } : {}),
  };
  const changed = !!(report.replaced.length || report.copies.length || report.featureAt !== undefined || compacted);
  // Include optional HTTP separators in each candidate before pricing it.
  // They must never force another omission solely to fit the hard ceiling.
  if (changed) json.input = context.httpGroups ? groupedHttpInput(json, items, context.httpGroups) : items;
  return { changed, report: summary };
}
