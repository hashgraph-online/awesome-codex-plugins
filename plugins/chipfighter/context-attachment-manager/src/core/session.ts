// Purpose: what the core knows of a session's images, whatever the platform reads them from (v0.11: the shape both the
// Codex and the Claude index had, moved here from thread-index.ts, docs/history/v0.11/plan.md). Ids follow the order the
// images first appeared in, and never change.
// Input: a platform's index. Output: types, and whether an image is waiting for its feature line.

import type { ImageDigest, ImageKind, ImageSource } from "./images.ts";
import type { Notes } from "./notes.ts";

type Json = Record<string, any>;

// An image occurrence of the session. key: names the same occurrence in a request and in the records. v0.10:
// compacted, before the platform last compacted the session and not in the history it kept: the engine puts it back
// after the compaction.
export type IndexedImage = ImageDigest & {
  key: string; kind: ImageKind; name: string | null; label: string | null; source: ImageSource; replaceable: boolean;
  id: string; turn: number | null; bytes: number; pixelSha256: string | null; compacted?: boolean;
  // v0.2: a PDF comment screenshot's page and file (Codex desktop), for the panel.
  pdfPage?: number | null; pdfName?: string | null;
};
// v0.3: an image the model fetched with our tool, a copy of `of` sent in its own turn only (spec: automatic selection).
export type FetchedCopy = { key: string; of: string; turn: number | null };
// v0.10: items, the items of the history (Codex), which image positions point into. interrupted: the turns the user
// stopped before the model wrote its last reply (its record lines); skipped: turns that are only Claude Code's mark of
// such a stop.
export type SessionIndex<I extends IndexedImage = IndexedImage> = { threadId: string; images: I[]; byKey: Map<string, I>; turns: number; turnNumbers: Map<string, number>; copies: Map<string, FetchedCopy>; notes: Map<string, Notes>; items?: Json[]; interrupted?: Set<number>; skipped?: Set<number> };

// v0.10 (docs/history/v0.10/plan.md): an image of an interrupted turn without a feature line yet, with no turn finished since:
// sent once more in the current turn, so the model can write its line (automatic selection would leave it out).
export function awaitingLine(index: SessionIndex<IndexedImage>, image: IndexedImage, current: number): boolean {
  if (image.turn === null || image.turn >= current || index.notes.get(image.id)?.line || !index.interrupted?.has(image.turn)) return false;
  for (let turn = image.turn + 1; turn < current; turn++) if (!index.interrupted.has(turn) && !index.skipped?.has(turn)) return false;
  return true;
}

// v0.3: the copies the model fetched before the request's turn (key → the id each copies), left out in either mode.
export function earlierCopies(index: SessionIndex<IndexedImage>, current: number): Map<string, string> {
  return new Map([...index.copies.values()].filter((copy) => copy.turn === null || copy.turn < current).map((copy) => [copy.key, copy.of]));
}

// v0.12: an image of the turn just before without a feature line, whose content went out in that turn before the
// platform recorded it (the engine's `late` images: Claude Code wrote a session's first message to its transcript only
// after the request, so the image had no id then and the model was not asked for its line; Haiku 5.5 and Sonnet 5.5,
// 2026-11-22): sent once more, like an interrupted turn's. missed: the contents the engine saw go out that way.
export function missedLine(index: SessionIndex<IndexedImage>, image: IndexedImage, current: number, missed: ReadonlySet<string>): boolean {
  return image.turn !== null && image.turn === current - 1 && !index.notes.get(image.id)?.line && missed.has(image.contentId);
}
// v0.12: at most this many images go out once more for their lines, the newest: a turn of screenshots may hold dozens.
export const AWAITING_MAX = 5;

// Retire eligible tool results in complete batches. KEEP_IN_TURN is the usual minimum
// to keep, not a cap. Whole tool groups can leave more originals in the request. A completed compaction
// can retire an entire group after use. Uploads, viewed files and generated images are outside this rule.
export const KEEP_IN_TURN = 5;
export const BATCH_IN_TURN = 10;

// A host compaction has already taken these originals out of the request.
// Their lifetime need not extend to the next user prompt or screenshot wave.
// Each adapter proves the reader, missing occurrence and last model action
// using only the history visible to this request, in its own item coordinates.
export function canArchiveCompacted(image: IndexedImage & { item: number }, current: number,
  pinned: Record<string, unknown>, lastAction: number): boolean {
  return image.compacted === true && image.turn === current && image.item < lastAction &&
    image.replaceable && image.base64Chars > 0 && !!image.mime?.startsWith("image/") && !pinned[image.key];
}

// The image list must be actionable with just one ID. Optional arguments
// such as Claude's PDF page selector are fine. Unknown schema constraints
// could forbid the requested ID or require a different invocation.
export function acceptsImageIds(schema: Json): boolean {
  const ids = schema?.properties?.ids;
  return schema?.type === "object" && Array.isArray(schema.required) &&
    schema.required.length === 1 && schema.required[0] === "ids" &&
    Object.keys(schema).every(k => ["type", "properties", "required", "additionalProperties", "description", "title"].includes(k)) &&
    ids?.type === "array" && (ids.minItems == null || ids.minItems === 1) && ids.items?.type === "string" &&
    Object.keys(ids).every(k => ["type", "minItems", "items", "description", "title"].includes(k)) &&
    Object.keys(ids.items).every(k => ["type", "description", "title"].includes(k));
}

// When the ordinary window does not fit, rank whole actions by what would
// remain visible. The adapter verifies availability and measures each actual
// request. A note only affects priority and cannot authorize a removal.
const warning = /警告|报错|错误|异常|失败|冲突|超时|拒绝|\b(?:warn(?:ing)?|error|exception|fail(?:ure|ed)?|conflict|timeout|denied)\b/i;
export function recentImageCuts<T extends { images: readonly IndexedImage[] }>(
  window: readonly T[], eligible: readonly T[], notes: ReadonlyMap<string, Notes>, omitted: ReadonlySet<string>,
): T[][] {
  const recent = window.slice(-KEEP_IN_TURN);
  const candidates = recent.slice(0, -1).filter(g => eligible.includes(g));
  const important = new Set<T>(), preceding = new Set<T>();
  for (const [i, group] of recent.entries()) {
    if (group.images.some(image => {
      const note = notes.get(image.id);
      return note?.ratings.length || (note?.line && !note.run && warning.test(note.line));
    })) {
      important.add(group);
      if (i) preceding.add(recent[i - 1]);
    }
  }
  // At most four candidates. Equal scores favor keeping newer actions.
  const plans = [];
  for (let mask = 1; mask < 2 ** candidates.length; mask++) {
    const drop = candidates.filter((_, i) => mask & (1 << i));
    const kept = recent.filter(g => !drop.includes(g));
    const distinct = new Set(kept.flatMap(g => g.images.filter(im => !omitted.has(im.key))
      .map(im => im.mime + ":" + im.contentId)));
    plans.push({ drop, mask, important: drop.filter(g => important.has(g)).length,
      preceding: drop.filter(g => preceding.has(g)).length, visible: distinct.size });
  }
  return plans.sort((a, b) => a.important - b.important || a.preceding - b.preceding ||
    b.visible - a.visible || a.drop.length - b.drop.length || a.mask - b.mask).map(plan => plan.drop);
}

// Each true marks a model action. Positions are local to the request or the pre-compaction
// record, never compared between them. Only build the groups in long turns.
type ToolHistory = { actions: boolean[]; images: { key: string | null; item: number }[] };
type ToolBatches = () => { request: ToolHistory; compacted?: ToolHistory };
type Batch = { compactedAfterUse: boolean };

function groupResults({ request, compacted }: ReturnType<ToolBatches>): Map<string, Batch> {
  const groups = new Map<string, Batch>();
  function add(history: ToolHistory, archived: boolean) {
    let group: Batch = { compactedAfterUse: false };
    const at = history.actions.map(action => {
      if (action) {
        group.compactedAfterUse = archived;
        group = { compactedAfterUse: false };
      }
      return group;
    });
    for (const { key, item } of history.images) {
      if (!key || !at[item]) continue;
      groups.delete(key);
      groups.set(key, at[item]);
    }
  }
  // Include compacted images or the engine puts them all back. The actual request wins
  // on retry, even if the local record has already advanced.
  if (compacted) add(compacted, true);
  add(request, false);
  return groups;
}

function eligibleTool(image: IndexedImage, pinned: Record<string, unknown>) {
  return image.kind === "tool" && image.replaceable && !pinned[image.key];
}

function retiredCount(keys: string[], groups?: Map<string, Batch>, triggers?: Map<string, string>): number {
  // Advance by at least ten each time. Never cut through the results of one model action,
  // even if that means keeping more than five images or retiring more than ten at once.
  let out = 0;
  while (out + BATCH_IN_TURN <= keys.length - KEEP_IN_TURN) {
    let end = out + BATCH_IN_TURN;
    // end is exclusive. Extend only the group containing the last image to omit.
    const group = groups?.get(keys[end - 1]);
    while (group && end < keys.length && groups?.get(keys[end]) === group) end++;
    // Only a completed compaction after a further model action can retire the active batch.
    if (end > keys.length - KEEP_IN_TURN && !group?.compactedAfterUse) break;
    // The result containing the fifth retained image first made this whole batch
    // eligible. Nothing written *after* that result belongs in its placeholders.
    if (triggers && end <= keys.length - KEEP_IN_TURN) {
      const trigger = keys[end + KEEP_IN_TURN - 1];
      for (let i = out; i < end; i++) triggers.set(keys[i], trigger);
    }
    out = end;
  }
  return out;
}

// Complete requests without a native rollout supply their own verified
// action groups. Keep the cutoff identical to the native adapters.
export function retireScreenshots(actions: readonly string[][]): string[] {
  const groups = new Map<string, Batch>();
  for (const keys of actions) {
    const batch = { compactedAfterUse: false };
    for (const key of keys) {
      if (groups.has(key)) return [];
      groups.set(key, batch);
    }
  }
  const keys = [...groups.keys()];
  return keys.slice(0, retiredCount(keys, groups));
}

export function inTurnOut(index: SessionIndex<IndexedImage>, current: number, pinned: Record<string, unknown>, batches?: ToolBatches): string[] {
  const returned = index.images.filter((image) => image.turn === current && eligibleTool(image, pinned));
  if (returned.length < KEEP_IN_TURN + BATCH_IN_TURN) return [];
  const groups = batches && groupResults(batches());
  const eligible = new Set(returned.map(image => image.key));
  const keys = groups ? [...groups.keys()].filter(key => eligible.has(key)) : [...eligible];
  return keys.slice(0, retiredCount(keys, groups));
}

// Recover the first omission boundary for current and past turns in a single
// traversal. The adapter resolves the triggering key to its own record position.
// Only for rendering notes. Never use a reconstructed cutoff to omit an image.
export function inTurnTriggers(index: SessionIndex, pinned: Record<string, unknown>, batches: ToolBatches): Map<string, string> {
  const triggers = new Map<string, string>();
  if (index.images.length < KEEP_IN_TURN + BATCH_IN_TURN) return triggers;
  const groups = groupResults(batches());
  const turns = new Map<number, string[]>();
  for (const key of groups.keys()) {
    const image = index.byKey.get(key);
    if (!image || image.turn === null || !eligibleTool(image, pinned)) continue;
    const keys = turns.get(image.turn) ?? [];
    keys.push(key);
    turns.set(image.turn, keys);
  }
  for (const keys of turns.values()) retiredCount(keys, groups, triggers);
  return triggers;
}

// v0.3: what automatic selection leaves out of a request of turn `current`: the images of earlier turns that can become
// text and are not pinned. v0.10: where feature lines are written, an image waiting for its line (awaitingLine) is sent
// once more instead. v0.11: decided here for every platform (it was written out in the Codex and the Claude engine).
// v0.12: also one whose line was missed (missedLine); the newest AWAITING_MAX of them. And the current turn's older
// tool images (inTurnOut).
export function autoChoice(index: SessionIndex<IndexedImage>, current: number, pinned: Record<string, unknown>, features: boolean, missed: ReadonlySet<string> = new Set(), batches?: ToolBatches): { leaveOut: Set<string>; awaiting: Set<string> } {
  const waiting = features ? index.images.filter((image) => awaitingLine(index, image, current) || missedLine(index, image, current, missed)) : [];
  const awaiting = new Set(waiting.slice(-AWAITING_MAX).map((image) => image.key));
  const leaveOut = new Set(index.images.filter((image) => image.replaceable && image.turn !== null && image.turn < current && !pinned[image.key] && !awaiting.has(image.key)).map((image) => image.key));
  for (const key of inTurnOut(index, current, pinned, batches)) leaveOut.add(key);
  return { leaveOut, awaiting };
}
