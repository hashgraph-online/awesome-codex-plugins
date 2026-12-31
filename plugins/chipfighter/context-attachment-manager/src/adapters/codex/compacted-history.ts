// Decide what a completed compaction can leave in the image list. This is
// independent of the transport budget and never edits a surviving wire item.
import type { Selection } from "../../core/selection.ts";
import { canArchiveCompacted } from "../../core/session.ts";
import type { ImageRef } from "../protocols/openai-responses/images.ts";
import { hasCompactionReader } from "./history-readers.ts";
import { fitsImageLine, hasBatchNotice } from "./image-batch.ts";
import { verifiedImages, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

export function compactedHistory(json: Json, index: ThreadIndex, selection: Selection,
  turn: string, dir: string, refs: ImageRef[], omitted: ReadonlySet<string>) {
  const { items, requestTurn, compaction } = index;
  if (!compaction?.marker || !items || !requestTurn?.compactions?.length || index.requestAmbiguous ||
      !selection.auto || selection.threadId !== index.threadId || index.turnNumbers.get(turn) !== index.turns ||
      !hasCompactionReader(json, index, turn, dir)) return;
  const last = compaction.lastAction;
  if (last == null || last <= requestTurn.start) return;

  const present = new Set(refs.map(ref => ref.key));
  const originals = verifiedImages(index);
  const pinned = selection.pinned ?? {};
  const archived = new Set<string>(), copies = new Set<string>(), ids = new Set<string>();
  for (const image of index.images) {
    // The normal screenshot window may have already retired thousands
    // of these. They require neither another disk read nor a reader lease.
    if (image.item >= requestTurn.start && !present.has(image.key) && !omitted.has(image.key) &&
        canArchiveCompacted(image, index.turns, pinned, last) && fitsImageLine(image) && originals.available(image)) {
      archived.add(image.key);
      ids.add(image.id);
    }
  }

  // A separate, more recent fetch can still require a delivery. Retire only
  // copies the host has dropped and the model has already had a step to use.
  // Leave surviving tool results to the normal copy and replay policies.
  if (index.copies.size) {
    const byId = new Map(index.images.map(image => [image.id, image]));
    // A later fetch may just be the next page of the same comparison.
    // Carry every pending page across the marker until there is another
    // action. Use the actual copy positions for opaque Code Mode helpers.
    const fetches = new Set<string>();
    for (const copy of index.copies.values()) if (copy.turn === index.turns && copy.item != null)
      fetches.add(items[copy.item].call_id);
    for (const ref of refs) if (index.copies.get(ref.key)?.turn === index.turns)
      fetches.add(json.input[ref.item].call_id);
    for (let pos = requestTurn.start; pos < items.length; pos++) {
      const result = items[pos];
      if ((result.type === "function_call_output" || result.type === "custom_tool_call_output") &&
          result.call_id && hasBatchNotice(result.output)) fetches.add(result.call_id);
    }
    let usedBefore = last;
    for (let pos = last; pos >= requestTurn.start; pos--) {
      const item = items[pos];
      if (pos === last && item.type === "message" && item.role === "assistant") break;
      if (item.type !== "function_call" && item.type !== "custom_tool_call") continue;
      if (!fetches.has(item.call_id) && !/(?:^|__)cam_view_image$/.test(item.name) &&
          !(typeof item.input === "string" && item.input.includes("cam_view_image"))) break;
      usedBefore = pos;
    }
    for (const copy of index.copies.values()) {
      if (!copy.compacted || copy.turn !== index.turns || copy.item == null ||
          copy.item < requestTurn.start || copy.item >= usedBefore || present.has(copy.key)) continue;
      const image = byId.get(copy.of);
      if (image?.replaceable && !pinned[image.key] && (ids.has(image.id) || (fitsImageLine(image) && originals.available(image)))) {
        copies.add(copy.key);
        ids.add(image.id);
      }
    }
  }
  return { archived, copies, ids };
}
