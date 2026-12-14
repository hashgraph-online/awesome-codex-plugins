// Purpose: the engine's part for Codex (v0.11: split from proxy.ts, docs/v0.11/plan.md): where its requests go, which
// task and turn a request belongs to (Codex's own headers), whether the task needs rewriting, and the rewrite
// of a full Responses input on either transport using the task's index and selection.
// P2: requests of threads with unchecked images are rewritten. v0.3: automatic selection. v0.7: subagents and side
// chats. v0.8: feature lines. v0.10: images put back after a compaction. 2026-10-22: Codex logged in with an API key
// goes to api.openai.com/v1. 0.11.2: a placeholder keeps the notes it first went out with.
// Input: request headers and bodies, the thread's rollout and selection. Output: the body to send and a report.

import type { IncomingHttpHeaders } from "node:http";
import { join } from "node:path";
import { decodeBody, encodeBody, hasUnsafeInteger, type ParsedBody } from "../../core/engine/transport.ts";
import type { Described } from "../../core/words.ts";
import { groupOriginals } from "./ws-images.ts";
import { currentLang } from "./language.ts";
import { effectiveSelection, sideChatSelection } from "./selection.ts";
import { selectionDir, type Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { addCodexCompacted, rewriteItems } from "../protocols/openai-responses/rewrite.ts";
import { codexHome } from "./codexconfig.ts";
import { notesBy, type Notes } from "../../core/notes.ts";
import { autoChoice, earlierCopies, inTurnOut } from "../../core/session.ts";
import { loadVerifiedThreadIndex, pixelHashOf, sessionMetaOf, sideChatOrigin, verifiedImages, writesNotes, type IndexedImage, type ThreadIndex } from "./thread-index.ts";
import { canonicalSelection, compactedImages } from "./recalled.ts";
import { loadRequestIndex } from "./request-index.ts";
import { generatedOmissions, type Access } from "./generated.ts";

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
  } catch { return false; }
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

// P2: replace the thread's unchecked images with placeholders. Whenever the body cannot be handled safely it is
// forwarded unchanged and the reason is logged; the report never contains conversation content.
// v0.3: with automatic selection on, the images of earlier turns that are not pinned instead; in either mode, copies
// the model fetched in an earlier turn.
// v0.7: a side chat's request carries the history of the task it came from: that task's index, with every one of its
// turns counting as earlier (sideChatSelection).
// v0.12: `pre`, the body the engine already decoded and parsed (transport.ts, parseBody); it is not parsed again.
export function rewriteBody(original: Buffer, encoding: string | undefined, threadId: string, sessionsDir: string, dir = selectionDir, turnId: string | null = null, forkedFrom: string | null = null, pre?: ParsedBody, options: { deferEncode?: boolean; resumeGroups?: boolean } = {}): { body: Buffer; raw?: Buffer; report: Json } {
  const decoded = pre?.decoded ?? decodeBody(original, encoding);
  if (!decoded) return { body: original, report: { skipped: "undecodable body" } };
  const text = pre?.text ?? decoded.toString("utf8");
  let json: Json;
  try { json = pre?.json ?? JSON.parse(text); } catch { return { body: original, report: { skipped: "unparsable body" } }; }
  const { changed, report } = rewriteCodexInput({ json, text }, threadId, sessionsDir, dir, turnId, forkedFrom, undefined, options.resumeGroups);
  if (!changed) return { body: original, report };
  const next = Buffer.from(JSON.stringify(json), "utf8");
  const summary = { ...report, decodedBefore: decoded.length, decodedAfter: next.length, encodedBefore: original.length };
  if (options.deferEncode) return { body: next, raw: next, report: summary };
  const body = encodeBody(next, encoding);
  return { body, report: { ...summary, encodedAfter: body.length } };
}

// Both the buffered and streaming readers hand over the whole input sequence, including tool call pairs.
// Only the buffered path can fall back to the original bytes when rewriting is unsafe.
export function rewriteCodexInput({ json, text }: Pick<ParsedBody, "json" | "text">, threadId: string, sessionsDir: string, dir: string,
  turnId: string | null, forkedFrom: string | null, access?: Access, resumeGroups = false): { changed: boolean; report: Json } {
  if (!Array.isArray(json.input)) return { changed: false, report: { skipped: "no input array" } };
  if (hasUnsafeInteger(text)) return { changed: false, report: { skipped: "integer beyond 2^53 would change when re-serialized" } };
  const origin = sideChatOrigin(threadId, forkedFrom, sessionsDir);
  const side = origin ? sideChatSelection(origin, sessionsDir, dir) : null;
  const saved = side ?? effectiveSelection(threadId, sessionsDir, dir);
  let index: ThreadIndex;
  try {
    index = origin ? loadVerifiedThreadIndex(sessionsDir, origin) : loadRequestIndex(sessionsDir, threadId, json.input, turnId);
  } catch {
    // No trustworthy numbering. Keep incoming originals (including for the streaming reader).
    // A manual exclusion still applies to its exact occurrence key, without inferring any new ids.
    if (!saved.auto && Object.keys(saved.unchecked).length) {
      const rewritten = rewriteItems(json.input, ref => {
        const mark = saved.unchecked[ref.key];
        return mark ? { ...ref, id: mark.id, turn: null } : undefined;
      }, new Set(Object.keys(saved.unchecked)), () => null, currentLang());
      json.input = rewritten.items;
      return { changed: !!rewritten.report.replaced.length, report: { historyUnavailable: true,
        replaced: rewritten.report.replaced.map(({ key: _key, ...rest }) => rest) } };
    }
    return { changed: false, report: { historyUnavailable: true } };
  }
  const replay = resumeGroups && saved.auto && !origin && !index.requestAmbiguous;
  const result = rewriteIndexedInput(json, index, saved, sessionsDir, turnId, origin, { access, featureAfterTools: replay });
  if (replay && result.changed) {
    const plan = groupOriginals(json.input, findImages(json.input), "replay");
    if ("input" in plan) json.input = plan.input;
  }
  return result;
}

// A managed full frame has already verified the request prefix. Use that
// exact snapshot for both the rewrite and the next continuation's cursor.
export function rewriteIndexedInput(json: Json, index: ThreadIndex, saved: Selection, sessionsDir: string,
  turnId: string | null, origin: string | null, options: { access?: Access; featureAfterTools?: boolean } = {}
): { changed: boolean; report: Json } {
  const { access, featureAfterTools } = options;
  const threadId = saved.threadId;
  const selection = canonicalSelection(index, saved);
  // v0.8: feature lines in a task's own requests, not a side chat's or a subagent's.
  const features = !origin && writesNotes(sessionsDir, threadId);
  const current = origin ? index.turns + 1 : currentTurnOf(index, turnId);
  const copies = earlierCopies(index, current);
  const requestImages = findImages(json.input);
  // A user can turn automatic selection off mid-turn and uncheck an original
  // already fetched by the model. Hide only its exact, recorded fetches too.
  // An independent view, a namesake or a re-encoded version stays selectable.
  if (!selection.auto && index.copies.size && Object.keys(selection.unchecked).length) {
    const excluded = new Map(index.images.filter(im => selection.unchecked[im.key]?.id === im.id).map(im => [im.id, im]));
    for (const ref of requestImages) {
      const copy = index.copies.get(ref.key);
      if (copy?.turn !== current) continue;
      const original = excluded.get(copy.of);
      if (original?.base64Chars && original.mime === ref.mime && original.contentId === ref.contentId) copies.set(ref.key, copy.of);
    }
  }
  if (copies.size && index.items) {
    const recorded = new Map(findImages(index.items).map(ref => [ref.key, ref]));
    for (const ref of requestImages) {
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
      actions: index.items.slice(0, index.compaction.before).map(action),
      images: index.images.filter(image => image.compacted),
    } : undefined,
  });
  const chosen = selection.auto ? autoChoice(index, current, selection.pinned ?? {}, features, undefined, batches) : null;
  const leaveOut = chosen?.leaveOut ?? new Set(Object.keys(selection.unchecked));
  // A provider file id carries no local bytes for CAM to fetch later.
  // Preserve the incoming reference unless the user explicitly excluded it.
  if (chosen) for (const ref of requestImages) if (!ref.base64Chars) {
    leaveOut.delete(ref.key);
    copies.delete(ref.key);
  }
  // A positive per-turn disable takes precedence over automatic omission.
  // Keep incoming originals. Do not resurrect older compacted files or
  // override an explicit manual exclusion.
  if (chosen && index.requestTurn?.disabled?.some(id => id.split("@")[0] === "codex-attachment-manager")) {
    for (const ref of requestImages) leaveOut.delete(ref.key);
  }
  const awaiting = chosen?.awaiting ?? new Set<string>();
  // Only an embedding host can supply live capability evidence. Never read this from request JSON.
  const generated = access && access.turnId === turnId && chosen && features && !origin
    ? generatedOmissions(index, sessionMetaOf(sessionsDir, threadId), json, current, selection.pinned ?? {}, access) : undefined;
  if (generated) for (const key of generated.cutoffs.keys()) leaveOut.add(key);
  const describe = (ref: ImageRef): Described | undefined => {
    const known = index.byKey.get(ref.key);
    if (known && known.contentId !== ref.contentId) return undefined;
    // v0.8: with what the model noted about it, for its placeholder.
    const notes = known ? shownNotes(index, known, generated?.cutoffs.get(ref.key)) : undefined;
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
  const rewritten = rewriteItems(json.input, describe, leaveOut, pixels, { lang: currentLang(), copies, features, featureAfterTools,
    generated: generated && { anchors: generated.anchors,
      earlierTools: end => new Set(inTurnOut(index, current, selection.pinned ?? {}, () => batches(end))) },
    restoredBatch: generated?.restoredBatch,
    ...(selection.auto ? { auto: { currentTurn: current } } : {}) });
  const { report } = rewritten;
  let items = rewritten.items;
  // v0.10: after Codex compacted the task, the images its compaction did not keep (thread-index.ts), right after its
  // compaction item: pinned ones (in manual mode, checked ones) as originals, the others one line each.
  let compacted: Json | null = null;
  if (features && index.compaction) {
    const needed = compactedImages(index, current, !!selection.auto, requestImages, report.replaced, leaveOut);
    const listed = needed.listed.map(image => describe(image)!).filter(Boolean);
    const originals = verifiedImages(index);
    const resend = needed.resend.flatMap((image) => {
      const data = originals.data(image);
      return data ? [{ image: describe(image)!, url: `data:${image.mime ?? "image/png"};base64,${data}` }] : [];
    });
    const added = addCodexCompacted(items, listed, resend, { lang: currentLang(), auto: !!selection.auto });
    if (added.at !== null) {
      items = added.items;
      compacted = { at: added.at, listed: listed.length, resent: resend.map(({ image }) => image.id) };
    }
  }
  const summary: Json = {
    images: report.images,
    replaced: report.replaced.map(({ key: _key, ...rest }) => rest),
    locked: report.locked,
    sentImageHashes: report.sentContentIds.map((id) => id.slice(0, 16)),
    ...(selection.auto ? { auto: true } : {}),
    ...(report.copies.length ? { copies: report.copies } : {}),
    ...(origin ? { sideChatOf: origin } : {}),
    ...(report.featureAt !== undefined ? { featureAt: report.featureAt, labeled: report.labeled ?? 0 } : {}),
    ...(report.unknown ? { unknown: report.unknown } : {}),
    ...(compacted ? { compacted } : {}),
  };
  const changed = !!(report.replaced.length || report.copies.length || report.featureAt !== undefined || compacted);
  if (changed) json.input = items;
  return { changed, report: summary };
}
