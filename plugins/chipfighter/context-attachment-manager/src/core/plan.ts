// Purpose: v0.11 — what happens to each image of a request, whatever its format (docs/history/v0.11/plan.md 3.4). The rules
// were the same in the Codex and the Claude rewrite and are kept as they were (rewrite.ts, claude-rewrite.ts before
// v0.11): an unchecked image becomes a placeholder ("duplicate" when the same content is still sent), a copy the model
// fetched in an earlier turn becomes a short note, and once anything is left out (v0.8: once feature lines are on)
// every image still sent gets its id. Automatic selection (v0.3) leaves out earlier turns' images that are not pinned;
// its placeholders point to, and its labels mark, only images of earlier turns, so a copy fetched mid-turn changes
// nothing before it. Where the text goes in the request, and where the notes go, is the translator's business.
// Input: the request's images in order (slots), what the index knows of each, the keys to leave out. Output: a plan.

import type { ImageDigest, ImageKind } from "./images.ts";
import type { Lang } from "./lang.ts";
import { autoPlaceholder, copyNote, duplicatePlaceholder, includedLabel, newImageWord, plainPlaceholder, type Described } from "./words.ts";

export type Replacement = { id: string; key: string; kind: ImageKind; mode: "plain" | "duplicate"; sameAs: string | null; base64Chars: number };
// noteAt: where the note explaining omitted images was inserted, if one was. copies: the ids whose copies fetched in an
// earlier turn were left out. v0.8: featureAt, where the feature line note went; labeled, how many images sent got
// their id; unknown, how many images of the request the index did not know (e.g. not recorded yet). v0.10, Claude:
// late, how many of those came after the model's latest reply. v0.12: lateContent, their contents (the engine has the
// next turn send them once more for their feature lines: core/session.ts autoChoice).
export type RewriteReport = { images: number; replaced: Replacement[]; locked: string[]; sentContentIds: string[]; copies: string[]; noteAt?: number; featureAt?: number; labeled?: number; unknown?: number; late?: number; lateContent?: string[] };

// An image of the request. key: the index key it matches (null: none, e.g. pasted in this turn and not recorded yet).
// replaceable: false for one that cannot become text (Codex's hosted generation result). name and label: the request's
// own, used only when an omitted image points to a new one.
export type Slot = ImageDigest & { key: string | null; kind: ImageKind; name: string | null; label: string | null; replaceable: boolean };

export type PlanOptions<S extends Slot> = {
  lang?: Lang;
  // Copies the model fetched in an earlier turn (key → the id they copy): left out in either mode.
  copies?: Map<string, string>;
  // Automatic selection: the turn the request belongs to.
  auto?: { currentTurn: number; numberedScreens?: boolean; sharedInstructions?: boolean; temporary?: ReadonlySet<string> };
  // v0.8: feature lines: the note before the first image's turn, and ids on this turn's new images too.
  features?: boolean;
  // A copy the model fetched in this turn, known as one (not counted as unknown).
  fetched?: (slot: S) => boolean;
  // v0.10, Claude: an image after the model's latest reply; an unknown one there is counted as late (the records may
  // not have it yet).
  late?: (slot: S) => boolean;
};

// what: a placeholder in place of the image, a copy's note in its place, or a label right before it.
export type Action = { slot: number; what: "placeholder" | "copy" | "label"; text: string };
// changed: false when nothing is to be done (the request goes out as it is). plain: the plain placeholders, in order,
// for the notes that explain them. first: the first image the index knows, when feature lines are on (its turn gets the
// feature line note). unknown: the images the index does not know.
export type Plan = { report: RewriteReport; changed: boolean; actions: Action[]; plain: Array<{ slot: number; image: Described }>; first: number | null; unknown: number[] };

// Preserve the first matching *sent occurrence*, whether it matched by
// bytes or pixels. Scan each size bucket only as far as needed. A byte
// match at its head needs no pixel work, even on a long history of pins.
function sentCopies<S extends Slot>(slots: S[], lasting: number[], pixelHash: (slot: S) => string | null) {
  const bytes = new Map<string, number>();
  const sizes = new Map<string, { positions: number[]; cursor: number; pixels: Map<string, number> }>();
  const size = (slot: S) => slot.width + "x" + slot.height;
  for (const at of lasting) {
    const slot = slots[at];
    if (!bytes.has(slot.contentId)) bytes.set(slot.contentId, at);
    const key = size(slot);
    let group = sizes.get(key);
    if (!group) sizes.set(key, group = { positions: [], cursor: 0, pixels: new Map() });
    group.positions.push(at);
  }
  return (slot: S): number | undefined => {
    const exact = bytes.get(slot.contentId);
    const group = sizes.get(size(slot));
    if (!group || group.positions[0] >= (exact ?? Infinity)) return exact;
    const target = pixelHash(slot);
    if (target === null) return exact;
    while (!group.pixels.has(target) && group.cursor < group.positions.length && group.positions[group.cursor] < (exact ?? Infinity)) {
      const at = group.positions[group.cursor++];
      const key = pixelHash(slots[at]);
      if (key !== null && !group.pixels.has(key)) group.pixels.set(key, at);
    }
    const match = group.pixels.get(target);
    return match !== undefined && match < (exact ?? Infinity) ? match : exact;
  };
}

export function planRewrite<S extends Slot>(
  slots: S[],
  describe: (slot: S) => Described | undefined,
  leaveOut: Set<string>,
  pixelHash: (slot: S) => string | null,
  options: PlanOptions<S> = {},
): Plan {
  const { lang = "zh", copies = new Map<string, string>(), auto, features = false, fetched = () => false, late = () => false } = options;
  const report: RewriteReport = { images: slots.length, replaced: [], locked: [], sentContentIds: [], copies: [] };
  // One snapshot per occurrence for all protocols. Using positions avoids
  // repeated includes/indexOf and preserves separately selected duplicates.
  const copied: number[] = [], drop: number[] = [], sent: number[] = [], unknown: number[] = [];
  const descriptions = slots.map(slot => describe(slot));
  let first: number | null = null;
  for (const [at, slot] of slots.entries()) {
    const image = descriptions[at];
    if (features && first === null && image) first = at;
    const excluded = slot.key !== null && leaveOut.has(slot.key);
    if (excluded && !slot.replaceable) report.locked.push(image?.id ?? slot.key!);
    if (slot.replaceable && slot.key !== null && copies.has(slot.key)) { copied.push(at); continue; }
    if (!image && !fetched(slot)) unknown.push(at);
    if (excluded && slot.replaceable && image) drop.push(at);
    else { sent.push(at); report.sentContentIds.push(slot.contentId); }
  }
  if (unknown.length) report.unknown = unknown.length;
  const lateSlots = unknown.filter((at) => late(slots[at]));
  if (lateSlots.length) { report.late = lateSlots.length; report.lateContent = lateSlots.map((at) => slots[at].contentId); }
  const plan: Plan = { report, changed: false, actions: [], plain: [], first, unknown };
  if (!drop.length && !copied.length && first === null) return plan;
  plan.changed = true;
  // A temporary original cannot become a duplicate target for an older
  // placeholder. It may itself disappear on the next request.
  const lasting = auto ? sent.filter(at => (descriptions[at]?.turn ?? Infinity) < auto.currentTurn &&
    !auto.temporary?.has(slots[at].key!)) : sent;
  const match = drop.length && lasting.length ? sentCopies(slots, lasting, pixelHash) : undefined;
  for (const at of drop) {
    const slot = slots[at];
    // Use a stable turn number for early screenshot and generated-image
    // omissions so a follow-up prompt need not relabel earlier results.
    const own = descriptions[at]!;
    const numbered = auto?.numberedScreens && (own.kind === "tool" || (own.kind === "generated" && auto.sharedInstructions));
    const image = auto && own.turn === auto.currentTurn && !numbered
      ? { ...own, now: true } : own;
    const other = match?.(slot);
    const copy = other === undefined ? undefined : slots[other];
    const copyImage: Described | null = copy ? descriptions[other!] ?? { id: newImageWord(lang), name: copy.name, label: copy.label, kind: copy.kind, turn: null, width: copy.width, height: copy.height } : null;
    const text = copyImage ? duplicatePlaceholder(image, copyImage, lang) : auto ? autoPlaceholder(image, lang, auto.sharedInstructions) : plainPlaceholder(image, lang);
    if (!copyImage) plan.plain.push({ slot: at, image });
    report.replaced.push({ id: image.id, key: slot.key!, kind: image.kind, mode: copyImage ? "duplicate" : "plain", sameAs: copyImage?.id ?? null, base64Chars: slot.base64Chars });
    plan.actions.push({ slot: at, what: "placeholder", text });
  }
  for (const at of copied) {
    const id = copies.get(slots[at].key!)!;
    plan.actions.push({ slot: at, what: "copy", text: copyNote(id, lang) });
    report.copies.push(id);
  }
  // v0.1-25: a checked image sits in its old place among placeholders, so every image still sent is marked with its id.
  // v0.8: with feature lines, this turn's new images too.
  for (const at of features ? sent : lasting) {
    const image = slots[at].replaceable ? descriptions[at] : undefined;
    if (!image) continue;
    plan.actions.push({ slot: at, what: "label", text: includedLabel(image, lang) });
    report.labeled = (report.labeled ?? 0) + 1;
  }
  return plan;
}
