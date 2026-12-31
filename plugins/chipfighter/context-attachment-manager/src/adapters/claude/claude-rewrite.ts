// Purpose: v0.4 — the engine's rewrite of a Claude Code request: which index entry each image of the request is, and
// what the session's index knows of it; the rewrite itself is the Anthropic Messages translator's
// (adapters/protocols/anthropic-messages) and the core's.
// Matching to the index (claude-index.ts): an image inside a tool result by its tool_use_id; pasted images by
// content, a request message to the transcript record(s) holding the same images in the same order.
// v0.8: placeholders carry what the model noted (as noted by the image's own turn). v0.10: images sent once more for
// their feature line are marked in their labels.
// v0.11: split from claude-rewrite.ts (docs/history/v0.11/plan.md).
// Input: the request's messages, the session's index, the keys to leave out. Output: new messages plus a report.

import { imageDigest } from "../../core/images.ts";
import { notesBy, withoutRecords } from "../../core/notes.ts";
import type { RewriteReport } from "../../core/plan.ts";
import { imageBlocks, rewriteBlocks, summaryAt, type MessagesOptions, type RequestImage } from "../protocols/anthropic-messages/rewrite.ts";
import { isPrompt, namedBefore, type ClaudeIndex, type ClaudeImage } from "./claude-index.ts";

type Json = Record<string, any>;

const sameList = (a: string[], b: string[]) => a.length === b.length && a.every((value, i) => value === b[i]);

// Every image of the request, with the index key it matches (null: not in the index, e.g. pasted in this turn).
export function findRequestImages(messages: Json[], index: HistoryIndex, history = requestHistory(messages, index),
  restored?: ReadonlyMap<Json, string>): RequestImage[] {
  const refs = imageBlocks(messages);
  // Cache placement runs again on the edited list. A block restored by CAM
  // has a known original occurrence and must not consume a later paste.
  if (restored?.size) for (const ref of refs) {
    if (ref.sub === null) ref.key = restored.get(ref.block) ?? null;
  }
  matchUploads(restored?.size ? refs.filter(ref => !restored.has(ref.block)) : refs,
    index, history.retryThrough, history.summary !== null);
  return refs;
}

// Statistics resolve keys when the response ends: a pasted image can reach the transcript after the request.
// Only the digest, size and position need to survive while the response streams.
type ImageSizeRef = Pick<RequestImage, "msg" | "sub" | "key" | "contentId" | "base64Chars">;
export const imageSizeRefs = (messages: Json[]): ImageSizeRef[] =>
  imageBlocks(messages).map(({ msg, sub, key, contentId, base64Chars }) => ({ msg, sub, key, contentId, base64Chars }));

export function matchUploads<T extends ImageSizeRef>(found: T[], index: Pick<ClaudeIndex, "uploads">, retryThrough?: number,
  afterSummary = false): T[] {
  const pastedBy = new Map<number, T[]>();
  for (const image of found) if (image.sub === null) pastedBy.set(image.msg, [...(pastedBy.get(image.msg) ?? []), image]);
  // Pasted images: each message, in order, to the next record(s) after the last match holding the same images in the
  // same order (Claude Code may join consecutive records into one message).
  // Once the current summary is matched, all pastes belong after its cut.
  // A new paste can reach the wire before its record exists. Matching it to
  // an older occurrence by bytes alone would silently hide the new original.
  // An older retry without this summary can still name the earlier upload.
  const uploads = retryThrough === undefined && !afterSummary ? index.uploads : index.uploads.filter(upload =>
    (!afterSummary || !upload.compacted) && (retryThrough === undefined || upload.item <= retryThrough));
  const used = new Set<number>();
  let next = uploads.findIndex((upload) => !upload.compacted);
  if (next < 0) next = uploads.length;
  const matchAt = (start: number, ids: string[]): number[] | null => {
    const taken: number[] = [];
    let at = 0;
    for (let i = start; i < uploads.length && at < ids.length; i++) {
      if (used.has(i)) return null;
      const part = uploads[i].contentIds;
      if (!sameList(part, ids.slice(at, at + part.length))) return null;
      taken.push(i);
      at += part.length;
    }
    return at === ids.length ? taken : null;
  };
  for (const [, images] of [...pastedBy].sort((a, b) => a[0] - b[0])) {
    const ids = images.map((image) => image.contentId);
    let taken: number[] | null = null;
    for (let start = next; start < uploads.length && !taken; start++) taken = matchAt(start, ids);
    for (let start = 0; start < next && !taken; start++) taken = matchAt(start, ids);
    if (!taken) continue;
    let position = 0;
    for (const i of taken) {
      uploads[i].contentIds.forEach((_, n) => { images[position++].key = `${uploads[i].uuid}#${n}`; });
      used.add(i);
    }
    next = Math.max(next, taken.at(-1)! + 1);
  }
  return found;
}

// v0.10: keys of the images sent once more for their feature line; their labels say so.
export type ClaudeRewriteOptions = Omit<MessagesOptions, "fetched"> & { awaiting?: Set<string>; triggers?: Map<string, string>; history?: RequestHistory };

type HistoryIndex = Pick<ClaudeIndex, "uploads"> & Partial<Pick<ClaudeIndex, "chain" | "replyBlocks" | "lastBoundary" | "summary">>;
type RewriteIndex = HistoryIndex & Pick<ClaudeIndex, "byKey"> & Partial<Pick<ClaudeIndex, "notes" | "copies">>;
type RequestHistory = { summary: number | null; before: number; limits: number[]; retryTurn?: number; retryThrough?: number };

const blocksOf = (content: unknown): Json[] =>
  typeof content === "string" ? [{ type: "text", text: content }] : Array.isArray(content) ? content : [];

// Claude can append a host reminder to the summary message. Do not
// mistake a merged user prompt, paste or result for a summary-only retry.
function summaryOnly(content: unknown, summary: string): boolean {
  const parts = blocksOf(content);
  const open = "<system-reminder>", close = "</system-reminder>";
  return parts[0]?.type === "text" && parts[0].text === summary && parts.slice(1).every(block => {
    if (block?.type !== "text" || typeof block.text !== "string") return false;
    const text = block.text.trim();
    return text.startsWith(open) && text.endsWith(close) && !/<\/?system-reminder>/.test(text.slice(open.length, -close.length));
  });
}

// A partial or unrelated request can have the same assistant prefix. Require
// evidence for the last input too before overriding the live turn.
function sameInput(sent: Json[], saved: Json[]): boolean {
  const digest = (block: Json) => imageDigest(block, block.source.data, block.source.media_type ?? null).contentId;
  return saved.length > 0 && saved.every(block => sent.some(other => {
    if (!block || block.type !== other?.type) return false;
    if (block.type === "text") return !!block.text && block.text === other.text;
    if (block.type === "tool_result") return !!block.tool_use_id && block.tool_use_id === other.tool_use_id;
    return block.type === "image" && typeof block.source?.data === "string" && typeof other.source?.data === "string" && digest(block) === digest(other);
  }));
}

// Claude can join transcript records into a single assistant message. Match text
// and calls in order, ignoring thinking, cache marks and tool results. Stop at the
// first difference: a later identical reply is no evidence for a missing block.
export function requestHistory(messages: Json[], index: HistoryIndex): RequestHistory {
  const { chain, replyBlocks, summary, lastBoundary } = index;
  const found = summary ? summaryAt(messages, summary) : null;
  // The summary opens the history. Quoting its text later cannot move the cutoff.
  const at = found !== null && found === messages.findIndex(message => message?.role !== "system") ? found : null;
  const limits: number[] = [];
  if (!chain || !replyBlocks) return { summary: at, before: 0, limits };
  let before = 0;
  if (at !== null && lastBoundary !== undefined) {
    while (before < replyBlocks.length && replyBlocks[before].item < lastBoundary) before++;
    // A retry of just the summary has no following input to match below.
    // A reply or a new prompt already on disk must not advance its turn.
    if (summaryOnly(messages[at].content, summary!) && messages.slice(at + 1).every(message => message?.role === "system")) {
      const prior = replyBlocks[before - 1];
      let retryTurn = prior?.turn ?? 0;
      for (let i = (prior?.item ?? -1) + 1; i < chain.length; i++) {
        const row = chain[i];
        if (i > lastBoundary && row.type === "user" && row.isCompactSummary)
          return { summary: at, before, limits, retryTurn, retryThrough: i };
        if (isPrompt(row)) retryTurn++;
      }
    }
  }
  const prior = at === null ? undefined : replyBlocks[before - 1];
  // Older transcripts can repeat the final pre-compaction reply immediately
  // after the summary without a preservedSegment link.
  const repeated = prior && chain[prior.item].message.content[prior.part];
  let lastInput: Json[] = [];
  for (let msg = at === null ? 0 : at + 1; msg < messages.length; msg++) {
    limits[msg] = before;
    const message = messages[msg];
    if (message?.role === "user") lastInput = blocksOf(message.content);
    if (message?.role !== "assistant") continue;
    lastInput = [];
    for (const block of blocksOf(message.content)) {
      if (block?.type !== "tool_use" && (block?.type !== "text" || !block.text)) continue;
      if (at !== null && msg === at + 1 && block.type === "text" && repeated?.text === block.text) continue;
      const pos = replyBlocks[before];
      const saved = pos && chain[pos.item].message.content[pos.part];
      const matches = saved?.type === block.type && (block.type === "tool_use"
        ? saved.id === block.id && (at === null || saved.name === block.name)
        : saved.text === block.text || withoutRecords(saved.text) === block.text);
      if (!matches) return { summary: at, before, limits };
      before++;
    }
  }
  // If the transcript has already recorded the answer to this request, its
  // prompt isn't pending. The next assistant block still belongs to that turn.
  const next = replyBlocks[before];
  if (next?.turn && lastInput.length) {
    const previous = before ? replyBlocks[before - 1].item : -1;
    for (let i = next.item - 1; i > previous; i--) {
      const saved = chain[i];
      if (saved.type === "user" && sameInput(lastInput, blocksOf(saved.message?.content))) {
        return { summary: at, before, limits, retryTurn: next.turn, retryThrough: i };
      }
    }
  }
  return { summary: at, before, limits };
}

export function rewriteMessages(
  messages: Json[],
  index: RewriteIndex,
  leaveOut: Set<string>,
  pixelHash: (image: RequestImage) => string | null,
  options: ClaudeRewriteOptions = {},
): { messages: Json[]; report: RewriteReport } {
  const { awaiting = new Set<string>(), triggers, history = requestHistory(messages, index), ...rest } = options;
  const refs = findRequestImages(messages, index, history);
  // Screenshots can become placeholders before their turn ends. Freeze those
  // notes at the result that first made the batch eligible for omission.
  const byKey = new Map<string, number>();
  if (triggers?.size) for (const ref of refs) if (ref.key) byKey.set(ref.key, history.limits[ref.msg] ?? history.before);
  const describe = (ref: RequestImage): ClaudeImage | undefined => {
    const indexed = ref.key ? index.byKey.get(ref.key) : undefined;
    // v0.10: as noted by the image's own turn, so a placeholder stays as it first went out (notes.ts).
    if (!indexed) return undefined;
    const image = namedBefore(indexed);
    const trigger = triggers?.get(image.key);
    const notes = notesBy(index.notes?.get(image.id), image.turn, trigger ? byKey.get(trigger) ?? history.before : history.before);
    return notes || awaiting.has(image.key) ? { ...image, ...(notes ? { notes } : {}), ...(awaiting.has(image.key) ? { awaiting: true } : {}) } : image;
  };
  // A copy the model fetched this turn is known as one, not as an image.
  return rewriteBlocks(messages, refs, describe, leaveOut, pixelHash, { ...rest, fetched: (ref) => !!(ref.key && index.copies?.has(ref.key)) });
}
