// Which screenshot occurrences can roll over or share repeated fields.
import type { IndexedImage, ThreadIndex } from "./thread-index.ts";
import { lineParts } from "../../core/notes.ts";
import { screenshotSource } from "../protocols/openai-responses/screenshot-runs.ts";
import { fitsImageLine } from "./image-batch.ts";

// Count only screenshots that an individual tool reply could restore.
// Keep protection local to this turn. The all-turn view is only for
// reconstructing the original cutoff when rendering an older placeholder.
export function rolloverIndex(index: ThreadIndex, turn: number | "all"): ThreadIndex {
  let view: ThreadIndex | undefined;
  for (const [i, image] of index.images.entries()) {
    if (image.kind !== "tool" || !image.replaceable || (turn !== "all" && image.turn !== turn) ||
        (!index.nativeVideoKeys?.has(image.key) && fitsImageLine(image))) continue;
    view ??= { ...index, images: index.images.slice(), byKey: new Map(index.byKey) };
    const kept = { ...image, replaceable: false };
    view.images[i] = kept;
    // Original verification requires the exact same occurrence in both
    // collections. Never repair or grant identity to an unmatched key.
    if (index.byKey.get(image.key) === image) view.byKey.set(image.key, kept);
  }
  if (view && index.aliases) {
    view.aliases = new Map(index.aliases);
    for (const [id, original] of index.aliases) {
      if (index.byKey.get(original.key) === original) view.aliases.set(id, view.byKey.get(original.key)!);
    }
  }
  return view ?? index;
}

// Only the repeated fields of consecutive screenshots can be shared.
// IDs, original bytes, selections and ratings remain per occurrence.
export function screenshotGroups(index: ThreadIndex, allowed: ReadonlySet<string>, pinned: ReadonlySet<string> = new Set()): IndexedImage[][] {
  if (!index.items || index.requestAmbiguous || allowed.size < 2) return [];
  const items = index.items;
  const pins = new Set([...pinned].map(id => index.aliases?.get(id)?.id ?? id));
  // A later capture must not change which fields were shared at compaction.
  const end = index.compaction?.before ?? items.length;
  const calls = new Map<string, number>(), pixels = new Map<string, number>();
  for (let i = 0; i < end; i++) {
    const id = items[i].call_id;
    if (typeof id === "string" && id) calls.set(id, (calls.get(id) ?? 0) + 1);
  }
  for (const image of index.images) {
    const hash = image.pixelSha256;
    if (image.item < end && hash) pixels.set(hash, (pixels.get(hash) ?? 0) + 1);
  }
  function signature(image: IndexedImage): string | null {
    if (image.item >= end || !allowed.has(image.id) || pins.has(image.id) || image.kind !== "tool" ||
        image.source !== "tool" || !image.replaceable || image.fetchedId || image.name || image.label ||
        image.turn === null || !image.width || !image.height || !image.base64Chars ||
        !image.pixelSha256 || pixels.get(image.pixelSha256) !== 1) return null;
    const tool = screenshotSource(items[image.item - 1], items[image.item], calls);
    if (!tool) return null;
    const note = (index.compaction?.notes ?? index.notes).get(image.id);
    if (note?.ratings.length || (note?.line && (!note.run || note.line.length > 320 ||
        lineParts(note.line)?.category !== "screen"))) return null;
    return JSON.stringify([tool, image.turn, image.width, image.height, note?.run, note?.line]);
  }

  const groups: IndexedImage[][] = [];
  let batch: IndexedImage[] = [], previous: string | null = null;
  for (const image of index.images) {
    const key = signature(image), last = batch.at(-1);
    // Even a labelled fetch with no id of its own interrupts the call pairs.
    if (!key || key !== previous || !last || image.item !== last.item + 2 ||
        Number(image.id.slice(4)) !== Number(last.id.slice(4)) + 1) batch = [];
    previous = key;
    if (!key) continue;
    batch.push(image);
    if (batch.length === 2) groups.push(batch);
  }
  return groups;
}
