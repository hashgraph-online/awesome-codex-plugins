// Purpose: P3-3 — what the panel shows for one thread: every image occurrence with its state, the ids the model asked
// for in its latest reply, and the engine's statistics of the latest request. Also applies check/uncheck actions.
// P4 — serves each image for the panel's thumbnails and previews, and the inputs of its "next message" estimate:
// the last full request as a size baseline, which images it carried, and whether the engine could not rewrite it.
// v0.1-9 — the task's name for the title (thread-names.ts). v0.1-13 — whether part of the history could not be found.
// v0.2 — each image's source, which the panel filters by.
// v0.3 — automatic selection: the switch, the checkboxes meaning "pinned" while it is on (kept apart from the manual
// checks), and the images the model fetched in the latest turn.
// v0.7 — a Codex task's subagents and side chats (children.ts), each with its last request. v0.8: always managed by
// automatic selection; the task's switch for them is gone.
// v0.8 — what the panel searches and groups by, and never shows (docs/history/v0.8/plan.md): each image's scene (its feature
// line's first part) and the feature line and ratings the model noted; and per turn, what was said in it. v0.12: the
// category, card and characters of each image's feature line instead of the scene (docs/history/v0.12/plan.md §3); the panel
// shows the card names.
// v0.11: platform-free (docs/history/v0.11/plan.md): what the panel shows is computed here from the core's index, selection
// and statistics; reading a platform's records is its adapter's (adapters/<platform>/panel.ts).
// Input: a session's index, selection and statistics. Output: PanelState as plain JSON, selection changes.

import { createHash } from "node:crypto";
import type { ImageSource } from "../core/images.ts";
import { lineParts, withoutRecords, type Category, type Notes } from "../core/notes.ts";
import type { RequestStats } from "../core/request-stats.ts";
import type { Mark, Selection } from "../core/selection.ts";
import type { IndexedImage, SessionIndex } from "../core/session.ts";
import { jpegThumbnail, pngThumbnail } from "../core/thumbnail.ts";

export type PanelImage = {
  id: string; kind: string; name: string | null; label: string | null; turn: number | null;
  revision?: string;
  // v0.2 — what the panel filters by; a PDF comment screenshot also says its page and the PDF's name when known.
  source: ImageSource; pdfPage: number | null; pdfName: string | null;
  width: number | null; height: number | null; bytes: number; base64Chars: number;
  // checked: the box is ticked: sent with automatic selection off, pinned with it on (v0.3). fetched: the model fetched
  // it in the latest turn.
  sameAs: string[]; checked: boolean; replaceable: boolean; requested: boolean; fetched: boolean;
  // Automatic selection leaves this occurrence with its original media group.
  grouped?: true;
  // Whether the last full request carried it (null: no such request recorded yet), and whether the next one will
  // (carried last time, or added since; images compacted out of the history will not come back).
  inLastRequest: boolean | null; inNextRequest: boolean;
  // v0.5: from before a Claude Code compaction: Claude Code no longer sends it, the engine sends it again if checked.
  compacted: boolean;
  // v0.8: the feature line and ratings the model noted, for the search only.
  // v0.12: what the panel browses by (docs/history/v0.12/plan.md §3), from the feature line (core/notes.ts lineParts): the
  // category and the card it goes under; part, a screen's page; page, a document's page; characters, those in the
  // picture; run, the run of screenshots one line stood for. null: no feature line yet.
  group: PanelGroup | null; search: string;
};
export type PanelGroup = { category: Category; card: string | null; part: string | null; page: number | null; characters: string[]; run: string | null };
export type SendInfo = {
  // The last full HTTP request as Codex built it, before any rewrite: the baseline of the estimate.
  baseline: { at: string; bytes: number } | null;
  // What the engine sent for that request; resent: images from before a compaction it sent again (v0.5).
  last: {
    at: string; bytesBefore: number; bytesAfter: number; replaced: number; resent: number; skipped: boolean;
    nativeAudio?: { omitted: number; listed: number; savedBytes: number };
  } | null;
  // v0.4: "fallback": Anthropic refused the rewritten history under its thinking, so the engine sent the original
  // (anthropic-messages/rewrite.ts): what the user unchecked went out that time. "thinking": the account checks thinking, and the
  // engine left out `count` thinking records that no longer fit the history as sent (anthropic-messages/thinking.ts); the model may
  // think again.
  notice: { kind: "skipped"; at: string; reason: SkipReason } | { kind: "websocket"; at: string } | { kind: "fallback"; at: string } | { kind: "thinking"; at: string; count: number } | null;
};
// started: the thread has a rollout. A panel opened on a new chat before its first message may be tied to a thread
// Codex prepared and then replaced (v0.1-8); that one never gets a rollout.
// historyMissing: an earlier part of the history is gone for good (e.g. the task a fork came from was deleted), so the
// images in it are not listed (v0.1-13).
// auto: automatic selection is on (v0.3); fetched: the ids the model fetched in the latest turn.
// children: the subagents and side chats the engine has seen (v0.7).
// turnTexts: v0.8, what each turn said, by turn number, for the search only (turnTexts below).
export type PanelState = {
  threadId: string; title: string | null; started: boolean; historyMissing: boolean; turns: number; images: PanelImage[]; requested: string[];
  auto: boolean; fetched: string[];
  totals: { images: number; unchecked: number; checkedBytes: number; allBytes: number };
  send: SendInfo;
  children: ChildInfo[];
  turnTexts: Record<string, string>;
};
// v0.7: a subagent (name: its nickname in Codex) or side chat, when it first sent a request, and its last full request
// (images: how many it carried, as Codex built it).
export type ChildInfo = { threadId: string; kind: "subagent" | "side"; name: string | null; startedAt: string; images: number | null; last: SendInfo["last"] };

// The engine's reasons for forwarding a request unchanged, as codes the panel says in its language (v0.1-14).
export type SkipReason = "undecodable" | "unparsable" | "format" | "integer" | "index" | "other";
const SKIP_REASONS: Array<[RegExp, SkipReason]> = [
  [/^undecodable body/, "undecodable"],
  [/^unparsable body/, "unparsable"],
  [/^no input array/, "format"],
  [/^integer beyond/, "integer"],
  [/^thread index/, "index"],
];

export function sendInfo(stats: RequestStats | null): SendInfo {
  // A local rejection is reported to the client. The previous HTTP request still supplies sizes, not a new notice.
  const latest = stats?.latest?.rewrite?.blocked === true ? null : stats?.latest;
  const http = stats?.lastHttp ?? null;
  const bytes = typeof http?.decodedBytes === "number" ? http.decodedBytes : null;
  const rewrite = http?.rewrite ?? null;
  // Keep only measured counts and the signed net cost, never the clips or their manifest.
  const audio = rewrite?.nativeAudio;
  const nativeAudio = audio && !rewrite.skipped && !rewrite.fallback && !rewrite.blocked &&
    Number.isSafeInteger(audio.omitted) && audio.omitted >= 0 && Number.isSafeInteger(audio.listed) && audio.listed >= 0 &&
    Number.isSafeInteger(audio.savedBytes) && (audio.omitted || audio.listed)
    ? { omitted: audio.omitted, listed: audio.listed, savedBytes: audio.savedBytes } : null;
  let notice: SendInfo["notice"] = null;
  if (latest?.transport === "websocket" && (latest.event === "active-while-unchecked" || latest.activeWhileUnchecked)) notice = { kind: "websocket", at: latest.at };
  else if (latest?.transport === "http" && rewrite?.skipped) {
    notice = { kind: "skipped", at: http!.at, reason: SKIP_REASONS.find(([pattern]) => pattern.test(rewrite.skipped))?.[1] ?? "other" };
  } else if (latest?.transport === "http" && rewrite?.fallback) notice = { kind: "fallback", at: http!.at };
  else if (latest?.transport === "http" && rewrite?.thinking?.left > 0) notice = { kind: "thinking", at: http!.at, count: rewrite.thinking.left };
  return {
    baseline: http && bytes !== null && http.imageSizes ? { at: http.at, bytes } : null,
    last: http && bytes !== null ? {
      at: http.at, bytesBefore: bytes, bytesAfter: rewrite?.fallback ? bytes : rewrite?.decodedAfter ?? bytes,
      replaced: rewrite?.fallback ? 0 : rewrite?.replaced?.length ?? 0, resent: rewrite?.fallback ? 0 : rewrite?.compacted?.resent?.length ?? 0,
      skipped: !!rewrite?.skipped || !!rewrite?.fallback,
      ...(nativeAudio ? { nativeAudio } : {}),
    } : null,
    notice,
  };
}

// "需要 IMG-004" or a list right after it ("需要 IMG-004、IMG-002 和 IMG-007"); a full stop ends the list. The English
// wording (v0.1-14) asks for "need IMG-004", which the model may quote.
// v0.1-17 (self-test 2026-09-26): the model may also put the ids, or the whole list, in bold ("需要 **IMG-003**"), or ask
// the user to check them again in the note's own words ("请重新勾选 IMG-003 和 IMG-004", "please check IMG-004 back in",
// "please restore IMG-004"); "取消勾选" and a state ("已勾选", "没勾选", "was restored") are not asking.
const MARKS = "[“”\"'‘’「」*_`]*";
// v0.1-24: an id may carry a short note in brackets ("IMG-002 (v1 desktop)"), and several may be joined by "or".
const NOTE = "(?:\\s*[（(][^()（）]{0,40}[)）])?";
const item = (separators: string) => `(?:\\s*${MARKS}\\s*IMG-\\d{3,}\\s*${MARKS}${NOTE}\\s*(?:${separators})?)`;
const ZH_LIST = `(${item("[、，,/]|以及|和|与|及|或者|或")}+)`;
const EN_LIST = `(${item(",|and|or")}+)`;
// v0.1-24: models also ask the user to attach, send or share an image again (GPT-6 Luna: "Please reattach IMG-002").
const ZH_ASK = "(?:重新)?(?:勾选|附上|附加|上传|发送|提供)";
const EN_ASK = "needs?|restore|re-?enable|re-?check|re-?select|re-?attach|attach|re-?add|add back|re-?send|send|re-?share|share|re-?upload|upload|provide|re-?include|include";
const ASKED = [
  new RegExp(`(?:需要|(?<!取消|已|已经|没|没有|未)${ZH_ASK})${ZH_LIST}`, "g"),
  new RegExp(`\\b(?:${EN_ASK})(?:\\s+(?:me|us))?${EN_LIST}`, "gi"),
  new RegExp(`\\bcheck${EN_LIST}\\s*(?:back|again)\\b`, "gi"),
];

// The ids one reply asks for.
export function askedIn(text: string): string[] {
  const ids = new Set<string>();
  for (const pattern of ASKED) for (const match of text.matchAll(pattern)) for (const id of match[1].matchAll(/IMG-\d{3,}/gi)) ids.add(id[0].toUpperCase());
  return [...ids];
}

// v0.12: where an image goes in the panel, by its feature line; the features themselves are left to the search.
export function groupOf(notes: Notes | undefined): PanelGroup | null {
  const parts = lineParts(notes?.line ?? null);
  if (!parts) return null;
  const { category, card, part, page, characters } = parts;
  return { category, card, part, page, characters, run: notes?.run ?? null };
}

export function sameContent(index: SessionIndex, image: IndexedImage): string[] {
  return index.images
    .filter((other) => other !== image && (other.contentId === image.contentId || (image.pixelSha256 !== null && other.pixelSha256 === image.pixelSha256)))
    .map((other) => other.id);
}

// v0.8: what each turn said, for the search only: the user's own words, the model's replies without their record
// lines, and what the tools were called with (a generation's prompt, a viewed path); each piece and each turn cut short,
// so a long task does not make every read of the panel large. The turns are numbered as in the index.
const PIECE = 200;
const TURN_TEXT = 600;
export const joinTurns = (texts: Map<number, string[]>): Record<string, string> =>
  Object.fromEntries([...texts].map(([turn, pieces]) => [String(turn), pieces.join(" ").slice(0, TURN_TEXT)]));
export const piece = (texts: Map<number, string[]>, turn: number, text: unknown) => {
  // Text the client adds (instructions, the environment, an image's tag) starts with a tag or the AGENTS.md heading.
  if (typeof text !== "string" || /^\s*(?:<|# AGENTS\.md)/.test(text)) return;
  const said = withoutRecords(text).replace(/\s+/g, " ").trim().slice(0, PIECE);
  if (said) texts.set(turn, [...(texts.get(turn) ?? []), said]);
};

// v0.4: the same for any index: Codex's (from a rollout) or Claude Code's (claude-index.ts), with the ids the model's
// latest reply asked for and whether the conversation has started.
export function panelStateOf(threadId: string, index: SessionIndex, unchecked: Set<string>, stats: RequestStats | null, title: string | null, auto: boolean, requested: string[], started: boolean, turnTexts: Record<string, string> = {}, groupedKeys?: ReadonlySet<string>): PanelState {
  const fetched = [...new Set([...index.copies.values()].filter((copy) => copy.turn !== null && copy.turn === index.turns).map((copy) => copy.of))];
  const carried: Record<string, number> | null = stats?.lastHttp?.imageSizes ?? null;
  // Images after the last one that request carried, or from a later turn, were added since and go out next time.
  const lastCarried = carried ? index.images.reduce((last, image, position) => (image.key in carried ? position : last), -1) : -1;
  const lastTurn = stats?.lastHttp?.turnId ? index.turnNumbers.get(stats.lastHttp.turnId) ?? null : null;
  const images = index.images.map((image, position): PanelImage => {
    const inLast = carried ? image.key in carried : null;
    // A frame can never be restored separately after its group leaves context.
    // While present it can still be explicitly excluded in manual mode.
    const grouped = groupedKeys?.has(image.key) === true;
    const inNext = image.compacted ? !grouped
      : inLast !== false || position > lastCarried || (lastTurn !== null && image.turn !== null && image.turn > lastTurn);
    const together = auto && grouped && inNext;
    const notes = index.notes?.get(image.id);
    return {
      id: image.id, revision: imageRevision(threadId, image), kind: image.kind, name: image.name, label: image.label, turn: image.turn,
      source: image.source, pdfPage: image.pdfPage ?? null, pdfName: image.pdfName ?? null,
      width: image.width, height: image.height, bytes: image.bytes, base64Chars: image.base64Chars,
      sameAs: sameContent(index, image),
      checked: together || !unchecked.has(image.key),
      replaceable: !together && image.replaceable,
      ...(together ? { grouped: true } : {}),
      requested: requested.includes(image.id),
      fetched: fetched.includes(image.id),
      inLastRequest: inLast,
      inNextRequest: inNext,
      compacted: image.compacted === true && !grouped,
      group: groupOf(notes),
      search: [notes?.line, ...(notes?.ratings ?? []).map((rating) => rating.text)].filter(Boolean).join(" "),
    };
  });
  return {
    threadId, title, started, historyMissing: false, turns: index.turns, images, requested, auto, fetched,
    totals: {
      images: images.length,
      unchecked: images.filter((image) => !image.checked).length,
      checkedBytes: images.filter((image) => image.checked).reduce((sum, image) => sum + image.bytes, 0),
      allBytes: images.reduce((sum, image) => sum + image.bytes, 0),
    },
    send: sendInfo(stats),
    children: [],
    turnTexts,
  };
}

// The keys whose box is not ticked: the unchecked ones; v0.3: with automatic selection on, every image that can be left
// out and is not pinned.
export function offKeys(index: SessionIndex, selection: Selection): Set<string> {
  if (!selection.auto) return new Set(Object.keys(selection.unchecked));
  const pinned = selection.pinned ?? {};
  return new Set(index.images.filter((image) => image.replaceable && !pinned[image.key]).map((image) => image.key));
}

// v0.3: `auto` switches automatic selection; with `mode: "auto"` a tick pins an image instead of sending it, each kept
// in its own record, so switching back finds the manual checks as they were.
export type SelectionChange = { uncheck?: string[]; check?: string[]; checkAll?: boolean; auto?: boolean; mode?: "manual" | "auto" };

// The selection after a change; nothing is written.
export function changedSelection(threadId: string, index: SessionIndex, selection: Selection, change: SelectionChange): Selection {
  const now = new Date().toISOString();
  let next: Selection = { ...selection, threadId };
  // Switched on for the first time, the thread is marked: from then on its history may hold copies the model fetched.
  if (typeof change.auto === "boolean" && change.auto !== !!selection.auto) next = { ...next, auto: change.auto, autoAt: now, autoSince: selection.autoSince ?? now };
  const pins = change.mode === "auto";
  const marks: Record<string, Mark> = pins ? { ...(next.pinned ?? {}) } : change.checkAll ? {} : { ...next.unchecked };
  const byId = new Map(index.images.map((image) => [image.id, image]));
  const imageOf = (id: string) => {
    const image = byId.get(id);
    if (!image) throw new Error(`${id} is not an image of this thread`);
    return image;
  };
  for (const id of change.uncheck ?? []) {
    const image = imageOf(id);
    if (!image.replaceable) throw new Error(`${id} cannot be unchecked (hosted image generation result)`);
    if (pins) delete marks[image.key]; else marks[image.key] = { id, at: now };
  }
  for (const id of change.check ?? []) {
    const image = imageOf(id);
    if (pins) marks[image.key] = { id, at: now }; else delete marks[image.key];
  }
  return pins ? { ...next, pinned: marks } : { ...next, unchecked: marks };
}

// A panel can outlive a change to the underlying history. Scope the cache
// validator to this thread without exposing the raw image digest.
export function imageRevision(threadId: string, image: Pick<IndexedImage, "mime" | "contentId">): string {
  return createHash("sha256").update(JSON.stringify([threadId, image.mime, image.contentId])).digest("base64url").slice(0, 22);
}

// Leave full-size JPEG previews and formats we cannot shrink to the browser.
export function imageUrl(image: Pick<IndexedImage, "mime" | "width" | "height">, data: string | null, maxSide: number): string | null {
  if (!data || !image.mime?.startsWith("image/")) return null;
  const original = `data:${image.mime};base64,${data}`;
  if (!Number.isFinite(maxSide) || maxSide <= 0 || Math.max(image.width ?? 0, image.height ?? 0) <= maxSide) return original;
  if (image.mime === "image/png") return pngThumbnail(data, maxSide) ?? original;
  if (image.mime === "image/jpeg" || image.mime === "image/jpg") return jpegThumbnail(data, maxSide) ?? original;
  return original;
}
