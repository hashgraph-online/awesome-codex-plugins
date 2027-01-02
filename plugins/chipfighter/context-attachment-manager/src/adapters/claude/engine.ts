// Purpose: the engine's part for Claude Code (v0.11: split from proxy.ts, docs/history/v0.11/plan.md): which session a request
// belongs to (Claude Code's own headers), whether its requests are rewritten, and the rewrite of an Anthropic Messages
// body with the session's transcript and selection: what to send, and what next when Anthropic refuses the thinking
// after the changed history.
// v0.4: Claude Code. v0.5: images put back after a compaction. v0.8: feature lines. v0.10: cache marks, late images.
// Input: request headers and bodies, the session's transcript and selection. Output: attempts to send and a report.

import { createHash, createHmac, randomBytes } from "node:crypto";
import type { IncomingHttpHeaders } from "node:http";
import { observer, type CacheObserver, type Feedback, type FeedbackStage } from "../../core/cache-feedback.ts";
import { decodeBody, encodeBody, hasUnsafeInteger, type ParsedBody } from "../../core/engine/transport.ts";
import { claudeSelectionDirOf } from "../../core/paths.ts";
import type { Lang } from "../../core/lang.ts";
import { currentLang } from "../../core/language.ts";
import { claudeSelection } from "./selection.ts";
import { stableIdTimes } from "../../core/selection.ts";
import { acceptsImageIds, autoChoice, canArchiveCompacted, earlierCopies, inTurnTriggers } from "../../core/session.ts";
import { notesBy } from "../../core/notes.ts";
import { pixelHashOfData } from "../../core/pixels.ts";
import { keepCacheRead, marksOutside, sentPrefixOf, type SentPrefix } from "../protocols/anthropic-messages/cache.ts";
import { addCompacted, imageBlocks, type RequestImage, type Resend } from "../protocols/anthropic-messages/rewrite.ts";
import { fetchCalls, pdfBlocks, rewritePdfs, type PdfReport } from "../protocols/anthropic-messages/documents.ts";
import { chainOf, fitThinking, type ThinkingRecord } from "../protocols/anthropic-messages/thinking.ts";
import { claudeHome, claudeImageData, claudeStartedAt, compactedUse, loadClaudeIndex, namedBefore, type ClaudeIndex } from "./claude-index.ts";
import { claudePdfSource } from "./claude-pdfs.ts";
import { foldClaudeReads } from "./read-loop.ts";
import { findRequestImages, imageSizeRefs, matchUploads, requestHistory, rewriteMessages } from "./claude-rewrite.ts";
import { applyHandoff, type Offer } from "../protocols/handoff.ts";

type Json = Record<string, any>;
// v0.4: Claude Code's API host.
export const CLAUDE_HOST = "api.anthropic.com";

// Opaque, process-local partitions. The client path includes the signed
// registration id, so even an official registration and a legacy direct
// request cannot inherit one another's samples. Never store credentials.
const cacheSecret = randomBytes(32);
const partition = (fields: unknown[]) =>
  createHmac("sha256", cacheSecret).update(JSON.stringify(fields)).digest("hex");
const prefixKey = (feedback: string, body: Json) => partition([feedback, body.model, body.metadata?.user_id,
  body.system, body.tools, body.tool_choice, body.thinking, body.cache_control]);

export function claudeCacheKeys(session: string, path: string, headers: IncomingHttpHeaders, body: Json) {
  const feedback = partition([session, path, headers.authorization, headers["x-api-key"], headers.origin,
    headers["anthropic-version"], headers["anthropic-beta"], body.metadata?.user_id]);
  return { feedback, prefix: prefixKey(feedback, body) };
}

// Only this native name is bound to the originating session by PreToolUse
// (hooks/register.js). Check the current request again on every replay.
const readerName = "mcp__plugin_codex-attachment-manager_codex_attachment_manager__cam_view_image";
export function canReadImages({ tools, tool_choice: choice }: Json): boolean {
  if (!Array.isArray(tools) || (choice != null && choice.type !== "auto" && choice.type !== "any" &&
      !(choice.type === "tool" && choice.name === readerName))) return false;
  const direct = (name: string) => {
    const matches = tools.filter((tool: Json) => tool?.name === name);
    if (matches.length !== 1) return;
    const callers = matches[0].allowed_callers;
    if (callers === undefined || (Array.isArray(callers) && callers.includes("direct"))) return matches[0];
  };
  const reader = direct(readerName);
  if (!reader || !acceptsImageIds(reader.input_schema)) return false;
  if (!reader.defer_loading) return true;
  const search = direct("ToolSearch");
  return choice?.type !== "tool" && !!search && !search.defer_loading;
}

// v0.4: which Claude Code session a request belongs to, and whether a subagent's loop sent it (its own conversation).
export function claudeIdentity(headers: IncomingHttpHeaders): { sessionId: string | null; agentId: string | null } {
  const one = (value: string | string[] | undefined) => (Array.isArray(value) ? value[0] : value) || null;
  return { sessionId: one(headers["x-claude-code-session-id"]), agentId: one(headers["x-claude-code-agent-id"]) };
}

// v0.4: the requests the panel's "last request" line is about: the session's conversation as the model works on it,
// Claude Code's main loop, which always carries its tools. Claude Desktop also sends side requests in the session (a
// status summary while the user is away, auto mode's safety check): no tools and none of the conversation's images.
// They are rewritten like the rest; only the line leaves them out (2026-10-10: it said "nothing replaced" after a turn
// whose four images had all been left out).
export const claudeConversationRequest = (details: Json): boolean => details.kind === "messages" && details.tools > 0;

// v0.4: a Claude Code session's requests are rewritten once something is unchecked there, or automatic selection was
// used (copies the model fetched may be in its history from then on). v0.5: or once it was compacted with images
// before the compaction, which the user may keep sending. v0.8: or once it has any image, for the feature line note
// and the ids (Claude Code sends the whole history every time, so this costs no upload; docs/history/v0.8/plan.md). v0.13: or
// once it read a PDF (pages it fetches go in).
export function claudeNeedsRewrite(sessionId: string | null, dir = claudeSelectionDirOf(), home = claudeHome()): boolean {
  if (!sessionId) return false;
  let index: ClaudeIndex | null = null;
  try { index = loadClaudeIndex(sessionId, home, stableIdTimes(dir)); } catch { /* the selection still decides */ }
  try {
    const selection = claudeSelection(sessionId, dir, index ? claudeStartedAt(index) : null, index?.previous ?? []);
    if (Object.keys(selection.unchecked).length > 0 || selection.autoSince) return true;
  } catch { /* the transcript still decides */ }
  return !!index?.images.length || !!index?.pdfs?.length;
}

// v0.13: the request ends with a prompt (a user message without a tool result; Claude Code may put system messages
// after it) that the records do not have yet: they end with the model's reply.
export function promptPending(messages: Json[], index: Pick<ClaudeIndex, "chain">): boolean {
  const last = [...messages].reverse().find((message) => message?.role === "user" || message?.role === "assistant");
  const prompt = last?.role === "user" && !(Array.isArray(last.content) && last.content.some((block: Json) => block?.type === "tool_result"));
  return prompt && index.chain.at(-1)?.type === "assistant";
}

// v0.13: the PDF part of a request's report, without what is empty.
function pdfSummary(report: PdfReport): Json {
  return Object.fromEntries(Object.entries(report).filter(([, value]) => (Array.isArray(value) ? value.length > 0 : value !== 0)));
}

// Statistics are resolved when the response ends, possibly after a late
// paste was recorded. Mirror requestHistory's opening-summary test without
// retaining message text, an entire request or any original media.
const summaryDigest = (text: string) => createHash("sha256").update(text, "utf16le").digest("hex");
function openingDigests(messages: Json[]): Set<string> {
  const first = messages.find(message => message?.role !== "system");
  const digests = new Set<string>();
  if (first?.role !== "user") return digests;
  if (typeof first.content === "string") digests.add(summaryDigest(first.content));
  else if (Array.isArray(first.content)) for (const part of first.content) {
    if (part?.type === "text" && typeof part.text === "string") digests.add(summaryDigest(part.text));
  }
  return digests;
}

// The images a Claude Code request carried, by index key, with the base64 characters each took (the panel's
// baseline); images not in the transcript yet are left out.
export function prepareClaudeImageSizes(messages: Json[]): (index: ClaudeIndex, retryThrough?: number) => Record<string, number> {
  const refs = imageSizeRefs(messages);
  const opening = refs.some(ref => ref.sub === null) ? openingDigests(messages) : undefined;
  return (index, retryThrough) => {
    const afterSummary = !!(opening && index.summary && opening.has(summaryDigest(index.summary)));
    // Keep the prepared references pristine when the resolver is retried.
    const matched = matchUploads(refs.map(ref => ({ ...ref })), index, retryThrough, afterSummary);
    return Object.fromEntries(matched.filter(ref => ref.key).map(ref => [ref.key!, ref.base64Chars]));
  };
}

export function claudeImageSizes(messages: Json[], index: ClaudeIndex): Record<string, number> {
  return prepareClaudeImageSizes(messages)(index, requestHistory(messages, index).retryThrough);
}

// Anthropic refuses a request whose earlier content changed under the thinking that followed it (accounts created from
// 2026-08-31, or a request that asks for it): docs/history/v0.4/plan.md §2.2. The engine then sends the original instead.
export function thinkingRejected(status: number, body: string): boolean {
  return status === 400 && /thinking/i.test(body) && /signature|bound to a different conversation|prefix/i.test(body);
}

// v0.4: what to send for a Claude Code request, each next one when Anthropic refuses the thinking after the changed
// history (thinkingRejected): the rewrite with all its thinking (an account that lets it through); the rewrite without
// the thinking that no longer fits (anthropic-messages/thinking.ts), first once the account is known to refuse it; the rewrite
// without any thinking, always accepted; the original as Claude Code built it. history/sent: the chains to remember
// once the attempt goes through (null: not the session's conversation); made: the histories its thinking was made
// after; sure: the record says all its thinking fits, so a refusal means the record misses what went out.
// prefix: where its cache marks are, to remember once it is sent (anthropic-messages/cache.ts).
export type BuiltClaudeAttempt = { body: Buffer; raw?: Buffer; report: Json; prefix?: SentPrefix; edited: boolean };
export type ClaudeAttempt = {
  body: Buffer;
  report: Json;
  history: string | null;
  sent: string | null;
  made: string[];
  sure: boolean;
  prefix?: SentPrefix;
  edited: boolean;
  materialized: () => boolean;
  materialize: (deferEncode?: boolean) => BuiltClaudeAttempt;
};
// v0.10: how long a request waits for its newest images to reach the transcript (a long-task eval caught 3 of a turn's
// images going out without ids, the transcript written a moment after the request; the user's logs had 119 such of
// 8904 requests). A request whose images never reach it waits the whole time once.
export const LATE_WAIT_MS = 1500;
export const LATE_STEP_MS = 100;

// A mark inside the last message does not necessarily cover the whole input.
// Require its last block, with the same TTL when that prefix is replayed.
function endControl(messages: Json[], count: number) {
  const blocks = messages[count - 1]?.content;
  const block = Array.isArray(blocks) && blocks.at(-1);
  const control = block?.cache_control;
  if (control?.type !== "ephemeral" || ["thinking", "redacted_thinking"].includes(block.type) ||
      Object.keys(control).some(k => k !== "type" && k !== "ttl")) return;
  if (control.ttl === undefined || control.ttl === "5m" || control.ttl === "1h") return control.ttl ?? "5m";
}

// Keep only the commit callback and the session's signing state, never the request.
// An absent creation counter or a read-only hit cannot prove a new write.
function confirmedWrite(commit: Feedback, thinking: ThinkingRecord | null): Feedback {
  return usage => {
    if (thinking?.strict) return;
    const written = usage?.cacheWriteTokens;
    commit(usage && written !== undefined && Number.isSafeInteger(written) && written > 0 &&
      written + (usage.cachedTokens ?? 0) <= usage.inputTokens ? usage : undefined);
  };
}

function stagePrefix(feedback: CacheObserver, stage: FeedbackStage, list: Json[], prefix: SentPrefix, bytes: number, thinking: ThinkingRecord | null) {
  // The existing canonical message chain includes images and signatures
  // but ignores the location of cache controls. Check the write separately.
  const digest = (count: number) => {
    const ttl = endControl(list, count);
    return ttl ? prefix.hashes[count - 1] + ":" + ttl : "";
  };
  const count = list.length;
  const commit = feedback.submit({ count, digest: digest(count), bytes }, prior => digest(prior.count) === prior.digest);
  stage(confirmedWrite(commit, thinking));
}

// v0.4: the same rules as rewriteBody, for a Claude Code request (Anthropic Messages, anthropic-messages/rewrite.ts). The current
// turn is the transcript's latest prompt: Claude Code writes it before it sends the request.
// CAM_EXPERIMENT_BLOCK_BINDING (experiments only, docs/history/v0.4/tasks.md T04-01): asks Anthropic to check thinking with
// that prefix_mismatch_behavior, as for an account created from 2026-08-31; the report names the beta header to add.
// v0.11: lang, the language of the text for the model; the engine passes the one the core and Codex's setting choose.
// v0.12: missed, the contents of images the engine sent before the transcript had them (report.lateContent): in the
// next turn they go out once more for their feature lines (core/session.ts missedLine).
// v0.12: `pre`, the body the engine already decoded and parsed (transport.ts, parseBody); it is not parsed again.
export function rewriteClaudeBody(original: Buffer, encoding: string | undefined, sessionId: string, dir = claudeSelectionDirOf(), home = claudeHome(), env = process.env, thinking: ThinkingRecord | null = null, previous: SentPrefix[] = [], lang: Lang = currentLang(), missed: ReadonlySet<string> = new Set(), pre?: ParsedBody, deferEncode = false, handoff?: Offer | null, stageFeedback?: FeedbackStage, cacheKeys?: ReturnType<typeof claudeCacheKeys>): { body: Buffer; report: Json; attempts: ClaudeAttempt[]; prefix?: SentPrefix; retryThrough?: number } {
  const asIs = (report: Json) => ({ body: original, report, attempts: [] });
  const decoded = pre?.decoded ?? decodeBody(original, encoding);
  if (!decoded) return asIs({ skipped: "undecodable body" });
  const text = pre?.text ?? decoded.toString("utf8");
  let json: Json;
  try { json = pre?.json ?? JSON.parse(text); } catch { return asIs({ skipped: "unparsable body" }); }
  if (!Array.isArray(json.messages)) return asIs({ skipped: "no messages array" });
  if (hasUnsafeInteger(text)) return asIs({ skipped: "integer beyond 2^53 would change when re-serialized" });
  let index: ClaudeIndex;
  try { index = loadClaudeIndex(sessionId, home, stableIdTimes(dir)); } catch (error) { return asIs({ skipped: `thread index: ${String(error)}` }); }
  const selection = claudeSelection(sessionId, dir, claudeStartedAt(index), index.previous);
  // v0.13: Claude Code may send a turn's first request a moment before its prompt reaches the transcript (16–21 ms in a
  // headless run, 2026-11-23), whose records then end with the model's reply: the request's own prompt is the next
  // turn, and the turn before's images are left out from this request on (they went out once more before).
  const scope = requestHistory(json.messages, index);
  const current = scope.retryTurn ?? (index.turns + (promptPending(json.messages, index) ? 1 : 0));
  const copies = earlierCopies(index, current);
  // v0.3: automatic selection (core/session.ts); v0.10: images of an interrupted turn without a feature line yet are
  // sent once more.
  // Claude can send parallel results in separate user messages or join them into one.
  const batches = () => ({
    request: {
      actions: json.messages.map((message: Json) => message?.role === "assistant"),
      images: imageBlocks(json.messages).map(ref => ({ key: ref.key, item: ref.msg })),
    },
    compacted: scope.summary !== null && index.lastBoundary >= 0 ? {
      actions: index.chain.slice(0, index.lastBoundary).map(record => record.type === "assistant"),
      images: index.images.filter(image => image.compacted),
    } : undefined,
  });
  // A line added after an interruption or late upload cannot cancel the extra
  // original on a retry that has not seen the line yet.
  let visible = index;
  if (selection.auto && scope.before < index.replyBlocks.length && (missed.size || index.interrupted?.size)) {
    const notes: ClaudeIndex["notes"] = new Map();
    for (const [id, entry] of index.notes) {
      const saved = notesBy(entry, null, scope.before);
      if (saved) notes.set(id, saved);
    }
    visible = { ...index, notes };
  }
  const chosen = selection.auto ? autoChoice(visible, current, selection.pinned ?? {}, true, missed, batches) : null;
  const triggers = chosen && index.notes.size ? inTurnTriggers(index, selection.pinned ?? {}, batches) : undefined;
  const leaveOut = chosen?.leaveOut ?? new Set(Object.keys(selection.unchecked));
  const awaiting = chosen?.awaiting ?? new Set<string>();
  const pixels = (ref: RequestImage) => (ref.key ? index.byKey.get(ref.key)?.pixelSha256 : undefined) ?? pixelHashOfData(ref, ref.block.source.data);
  // v0.5: after a compaction, the images from before it go back right after the summary (anthropic-messages/rewrite.ts): the ones
  // the user keeps sending (checked, or pinned with automatic selection) read from the transcript, the others as
  // placeholders. With any of those, the full note follows the summary, and later messages get only their short notes.
  // v0.8: each with what the model noted about it, for its placeholder.
  const compactedImages = index.images.filter((image) => image.compacted).map((entry) => {
    const image = namedBefore(entry, index.lastBoundary);
    // v0.10: as they stood at the compaction, so the list stays the same until the next one (claude-index.ts).
    const notes = index.compactedNotes.get(image.id);
    return notes ? { ...image, notes } : image;
  });
  const summaryIn = compactedImages.length ? scope.summary : null;
  const used = summaryIn !== null && selection.auto && selection.threadId === sessionId && canReadImages(json)
    ? compactedUse(index, current, scope.before, readerName) : null;
  const restored = new Map<Json, string>();
  const resend: Resend[] = summaryIn === null ? [] : compactedImages.flatMap((image) => {
    // Only decide whether to add a block. Do not change any surviving input
    // or fetch result. The index holds verified digests and locations, so a
    // list-only replay doesn't have to reopen an image's entire JSONL record.
    const pending = used?.pending.get(image.id);
    if (!pending || pending.contentId !== image.contentId || pending.mime !== image.mime) {
      if (leaveOut.has(image.key) || (used && canArchiveCompacted(image, current, selection.pinned ?? {}, used.lastAction))) return [];
    }
    const data = claudeImageData(index, image);
    if (!data || !image.mime) return [];
    const block = { type: "image", source: { type: "base64", media_type: image.mime, data } };
    restored.set(block, image.key);
    return [{ image, block }];
  });
  const compactedOut = summaryIn !== null && resend.length < compactedImages.length;
  // v0.8: feature lines in every main conversation (a subagent's requests do not come here).
  // A tool result can be retired before its turn ends. Keep the same turn
  // number and note position as later batches and user prompts arrive.
  const rewrote = rewriteMessages(json.messages, index, leaveOut, pixels, {
    lang, copies, noted: compactedOut, features: true, awaiting, history: scope, triggers,
    ...(selection.auto ? { auto: { currentTurn: current, numberedScreens: true } } : {}),
  });
  const report = rewrote.report;
  let messages = rewrote.messages;
  let compacted: Json | null = null;
  if (summaryIn !== null) {
    const added = addCompacted(messages, index.summary!, compactedImages, resend, { lang, auto: !!selection.auto });
    if (added.at !== null) {
      messages = added.messages;
      // The note's place: after the summary when it holds placeholders; a later one moves down with a message added.
      if (compactedOut) report.noteAt = added.at + 1;
      else if (added.inserted && report.noteAt !== undefined && report.noteAt > added.at) report.noteAt += 1;
      if (added.inserted && report.featureAt !== undefined && report.featureAt > added.at) report.featureAt += 1;
      compacted = { at: added.at, listed: compactedImages.length, resent: resend.map(({ image }) => image.id) };
    }
  }
  // With automatic selection an earlier PDF read becomes a placeholder. In both modes, requested pages
  // stay at the fetch result on every replay of that call and marker (docs/design.md#pdf).
  const pdfs = rewritePdfs(messages, claudePdfSource(index, messages, current, !!selection.auto), lang);
  const reads = foldClaudeReads(json.messages, pdfs.messages, index, current, pdfs.report, lang);
  messages = reads.messages;
  if (reads.removed.size) {
    report.copies.push(...reads.removed.values());
    report.sentContentIds = imageBlocks(rewrote.messages).filter(ref => !reads.removed.has(ref.block)).map(ref => ref.contentId);
  }
  const transfer = handoff && selection.auto && index.lastBoundary < 0 && !report.unknown
    ? applyHandoff("claude", messages, handoff) : null;
  if (transfer) messages = transfer.list;
  const summary: Json = {
    ...(transfer ? { handoff: { images: transfer.images } } : {}),
    images: report.images,
    replaced: report.replaced.map(({ key: _key, ...rest }) => rest),
    locked: report.locked,
    sentImageHashes: report.sentContentIds.map((id) => id.slice(0, 16)),
    thinkingBlocks: json.messages.reduce((sum: number, message: Json) => sum + (Array.isArray(message?.content) ? message.content.filter((block: Json) => block?.type === "thinking" || block?.type === "redacted_thinking").length : 0), 0),
    ...(report.noteAt !== undefined ? { noteAt: report.noteAt } : {}),
    ...(selection.auto ? { auto: true } : {}),
    ...(report.copies.length ? { copies: report.copies } : {}),
    ...(compacted ? { compacted } : {}),
    ...(report.featureAt !== undefined ? { featureAt: report.featureAt, labeled: report.labeled ?? 0 } : {}),
    ...(report.unknown ? { unknown: report.unknown } : {}),
    ...(report.late ? { late: report.late } : {}),
    ...(report.lateContent ? { lateContent: report.lateContent } : {}),
    ...(pdfs.changed ? { pdfs: pdfSummary(pdfs.report) } : {}),
  };
  const changed = report.replaced.length > 0 || report.copies.length > 0 || compacted !== null || report.featureAt !== undefined || pdfs.changed || !!transfer;
  // Once the engine has sent the session a changed history, thinking made after it may be in every later request, even
  // with nothing left out now (an image checked again).
  // Side requests (no tools: the desktop's status summary, auto mode's check) are not the conversation.
  const conversation = Array.isArray(json.tools) && json.tools.length > 0;
  // A strict attempt may already have removed signed thinking even without
  // a retry flag. Another request can also switch the session to strict
  // while this one waits for lazy encoding or a response.
  const feedback = stageFeedback && !thinking?.strict && conversation && selection.auto && !handoff && !report.unknown &&
    !report.locked.length && scope.retryTurn === undefined && scope.summary === null && !json.cache_control &&
    !env.CAM_EXPERIMENT_BLOCK_BINDING?.trim()
    ? observer("claude", "http", dir, cacheKeys?.feedback ?? sessionId, json.model,
      [cacheKeys?.prefix ?? prefixKey(sessionId, json), selection.autoSince, selection.autoAt]) : undefined;
  const prefixOf = (list: Json[], bytes: number, initial: boolean) => {
    if (!conversation) return {};
    const prefix = sentPrefixOf(list);
    if (initial && feedback && stageFeedback && !thinking?.strict) stagePrefix(feedback, stageFeedback, list, prefix, bytes, thinking);
    return { prefix };
  };
  if (!changed && !thinking?.edited) return { body: original, report: summary, attempts: [], retryThrough: scope.retryThrough,
    ...prefixOf(json.messages, decoded.length, true) };
  const rewritten = changed ? messages : json.messages;
  const fit = thinking ? fitThinking(json.messages, rewritten, thinking) : null;
  const history = fit && conversation ? fit.history : null;
  const experiment = env.CAM_EXPERIMENT_BLOCK_BINDING?.trim();
  // v0.10: the cache marks placed so this request reads what the ones before wrote, and the next one can read this
  // one after the images still sent as originals are left out (anthropic-messages/cache.ts): with automatic selection, the first
  // such image that is not pinned.
  const pinnedNow = selection.pinned ?? {};
  // v0.13: or the first PDF still sent whole, read in this turn (pages the model fetched stay), whichever comes first.
  const volatileIn = (list: Json[]) => {
    if (!selection.auto) return null;
    const ref = findRequestImages(list, index, scope, restored).find((found) => !(found.key && pinnedNow[found.key]));
    const fetches = fetchCalls(list);
    const pdf = pdfBlocks(list).find((found) => !(found.key && fetches.has(found.key.slice("tool:".length, found.key.lastIndexOf("#")))));
    const first = [transfer?.volatile ?? null, ref ? { message: ref.msg, block: ref.part } : null, pdf ? { message: pdf.msg, block: pdf.part } : null]
      .filter((mark): mark is { message: number; block: number } => mark !== null)
      .sort((a, b) => a.message - b.message || a.block - b.block)[0];
    return first ?? null;
  };
  const encode = (list: Json[], extra: Json, skipCompress: boolean): BuiltClaudeAttempt => {
    const preferWrite = !thinking?.strict && !extra.retry && feedback?.advise() === "cold" && !!endControl(list, list.length);
    const placed = conversation ? keepCacheRead(list, previous, marksOutside(json), volatileIn(list), preferWrite) : { messages: list, marks: null };
    const out: Json = { ...json, messages: placed.messages };
    const asked = experiment && json.thinking && typeof json.thinking === "object";
    if (asked) out.thinking = { ...json.thinking, block_binding: { prefix_mismatch_behavior: experiment } };
    const next = Buffer.from(JSON.stringify(out), "utf8");
    const body = skipCompress ? next : encodeBody(next, encoding);
    const report: Json = {
      ...summary,
      ...extra,
      ...(placed.marks ? { cacheMarks: placed.marks } : {}),
      ...(asked ? { experiment: { blockBinding: experiment, beta: "thinking-binding-controls-2026-08-01" } } : {}),
      decodedBefore: decoded.length,
      decodedAfter: next.length,
      encodedBefore: original.length,
      ...(skipCompress ? {} : { encodedAfter: body.length }),
    };
    return { body, ...(skipCompress ? { raw: next } : {}), report, ...prefixOf(placed.messages, next.length, !extra.retry), edited: true };
  };
  const makeLazy = (build: (skipCompress: boolean) => BuiltClaudeAttempt, edited: boolean, sent: string | null, sure: boolean): ClaudeAttempt => {
    let built: BuiltClaudeAttempt | null = null;
    let builtDeferred = false;
    const materialize = (skipCompress = false): BuiltClaudeAttempt => {
      if (!built || (builtDeferred && !skipCompress)) {
        built = build(skipCompress);
        builtDeferred = skipCompress;
      }
      return built;
    };
    return {
      history,
      sent: history ? sent : null,
      made,
      sure,
      edited,
      materialized: () => built !== null,
      materialize,
      get body() { return materialize(false).body; },
      get report() { return materialize(false).report; },
      get prefix() { return materialize(false).prefix; },
    };
  };
  const attempts: ClaudeAttempt[] = [];
  const made = fit?.made ?? [];
  const add = (list: () => Json[], extra: Json, sent: string, sure: boolean) => attempts.push(makeLazy((skipCompress) => encode(list(), extra, skipCompress), true, sent, sure));
  const asBuilt = (extra: Json, sure: boolean) => {
    const initial = !attempts.length;
    // The unchanged host body has no CAM handoff. Its retry must not request
    // the grant belonging to a rejected rewrite or count it as delivered.
    const { handoff: _handoff, ...nativeSummary } = summary;
    attempts.push(makeLazy(() => ({ body: original, report: { ...nativeSummary, ...extra },
      ...prefixOf(json.messages, decoded.length, initial), edited: false }), false, history, sure));
  };
  if (!thinking?.strict) {
    if (changed) add(() => rewritten, {}, chainOf(rewritten), fit?.left === 0);
    else asBuilt({}, fit!.left === 0);
  }
  if (fit && (thinking!.strict || fit.left)) add(() => fit.messages, { thinking: { kept: fit.kept, left: fit.left }, ...(thinking!.strict ? {} : { retry: "thinking-signature" }) }, fit.sent, true);
  if (fit?.kept) {
    const bare = fitThinking(json.messages, rewritten, thinking!, false);
    add(() => bare.messages, { thinking: { kept: 0, left: bare.left }, retry: "thinking-signature" }, bare.sent, false);
  }
  if (changed || thinking?.strict) asBuilt(changed ? { fallback: "thinking-signature" } : {}, false);
  if (deferEncode) return { body: original, report: summary, attempts, retryThrough: scope.retryThrough };
  const first = attempts[0].materialize(false);
  return { body: first.body, report: first.report, attempts, retryThrough: scope.retryThrough };
}
