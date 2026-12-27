// A code-mode call can forward just the image parts of cam_view_image, losing the
// labels that normally identify copies. Recognise a narrow, complete forwarding
// script and require the entire result to match the requested originals in order.
// Unsupported scripts keep their ordinary occurrence ids. Never evaluate source.
import { lastCompaction } from "../protocols/openai-responses/compaction.ts";
import type { Selection } from "../../core/selection.ts";
import type { ImageRef } from "../protocols/openai-responses/images.ts";
import type { IndexedImage, ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

// const r = await tools.<CAM>({ids:["IMG-002"]});
// for (const p of r.content) if (p.type === "image") image(p);
function forwardedIds(source: string): string[] | null {
  if (source.length > 8192 || !source.includes("cam_view_image")) return null;
  const tokens = source.match(/[a-zA-Z_$][\w$]*|===|"[^"\n]*"|'[^'\n]*'|\S/g) ?? [];
  let at = 0;
  const take = (...options: string[]) => {
    if (!options.includes(tokens[at])) return false;
    at++;
    return true;
  };
  const next = (...sequence: string[]) => sequence.every(token => take(token));
  const variable = () => {
    const name = tokens[at++];
    return name && /^[a-zA-Z_$][\w$]*$/.test(name) && name !== "tools" && name !== "image" ? name : null;
  };
  if (!take("const", "let")) return null;
  const result = variable();
  if (!result || !next("=", "await", "tools", ".") ||
      !take("mcp__codex_attachment_manager__cam_view_image", "cam_view_image") ||
      !next("(", "{") || !take("ids", '"ids"', "'ids'") || !next(":", "[")) return null;
  const ids: string[] = [];
  do {
    const id = /^(?:"(IMG-\d{3,})"|'(IMG-\d{3,})')$/.exec(tokens[at++]);
    if (!id) return null;
    ids.push(id[1] ?? id[2]);
  } while (take(",") && tokens[at] !== "]");
  if (!take("]")) return null;
  take(",");
  if (!next("}", ")")) return null;
  take(";");
  if (!next("for", "(") || !take("const", "let")) return null;
  const part = variable();
  if (!part || part === result || !next("of", result, ".", "content", ")")) return null;
  const loop = take("{");
  if (!next("if", "(", part, ".", "type", "===") || !take('"image"', "'image'") || !take(")")) return null;
  const branch = take("{");
  if (!next("image", "(", part, ")")) return null;
  take(";");
  if ((branch && !take("}")) || (loop && !take("}"))) return null;
  take(";");
  return at === tokens.length ? ids : null;
}

// Called in occurrence order as buildIndex fills images and aliases. At the first
// part of each result we can check its siblings against *only* earlier originals.
export function inferRecalled(items: Json[], refs: ImageRef[], images: IndexedImage[], aliases: Map<string, IndexedImage>,
  precedes = (original: IndexedImage, call: number) => original.item < call) {
  if (!items.some(i => i?.type === "custom_tool_call" && typeof i.input === "string" && i.input.includes("cam_view_image"))) {
    return () => undefined;
  }
  const calls = new Map<string, number | null>();
  const outputs = new Map<number, { call: number; ids: string[]; group: ImageRef[] }>();
  items.forEach((item, i) => {
    const id = item?.call_id;
    if (!id || typeof id !== "string") return;
    if (item.type === "custom_tool_call" || item.type === "function_call") {
      calls.set(id, calls.has(id) ? null : i);
      return;
    }
    if (item.type !== "custom_tool_call_output" && item.type !== "function_call_output") return;
    const call = calls.get(id);
    calls.set(id, null);
    if (call == null || item.type !== "custom_tool_call_output" || !Array.isArray(item.output)) return;
    const exec = items[call];
    if ((exec.status && exec.status !== "completed") || (item.status && item.status !== "completed") || item.isError ||
        exec.type !== "custom_tool_call" || exec.name !== "exec" || (exec.namespace && exec.namespace !== "functions") ||
        typeof exec.input !== "string") return;
    const ids = forwardedIds(exec.input);
    if (!ids) return;
    // Hosts may prepend their timing line. Mixed outputs and partially labelled
    // groups follow the existing explicit-label logic instead.
    const first = item.output[0];
    const offset = first?.type === "input_text" && typeof first.text === "string" &&
      /^Script completed(?:\r?\nWall time [\d.]+ seconds?\r?\nOutput:)?\s*$/.test(first.text) ? 1 : 0;
    if (item.output.length !== ids.length + offset ||
        !item.output.every((p: Json, n: number) => n < offset || p?.type === "input_image")) return;
    outputs.set(i, { call, ids, group: [] });
  });
  const seen = new Set<string>();
  for (const ref of refs) {
    if (seen.has(ref.key)) outputs.delete(ref.item);
    seen.add(ref.key);
    outputs.get(ref.item)?.group.push(ref);
  }
  let indexed = 0, latestAlias = -1;
  const originals = new Map<string, IndexedImage>();
  const matches = new Map<ImageRef, string>();
  return (ref: ImageRef): string | undefined => {
    const result = outputs.get(ref.item);
    if (result && result.group[0] === ref) {
      const { call, ids, group } = result;
      while (indexed < images.length) {
        const image = images[indexed++];
        originals.set(image.id, image);
      }
      if (ids.length !== group.length || new Set(group.map(r => r.contentId)).size !== group.length) return;
      for (const [i, part] of group.entries()) {
        // An overlapping call cannot depend on the id just allocated to a
        // sibling result. Defer ambiguous alias use to the normal indexer.
        const original = originals.get(ids[i]) ?? (latestAlias < call ? aliases.get(ids[i]) : undefined);
        if (!original || !precedes(original, call) || part.fetchedId || !part.base64Chars || !part.mime ||
            part.mime !== original.mime || part.contentId !== original.contentId) return;
      }
      group.forEach((part, i) => matches.set(part, ids[i]));
      latestAlias = ref.item;
    }
    return matches.get(ref);
  };
}

// Source item numbers and side-chat wire positions differ after compaction.
// The inherited marker proves earlier originals preceded later calls. For
// everything else compare the actual matching occurrence on the wire.
export function inferSideRecalled(items: Json[], refs: ImageRef[], index: ThreadIndex) {
  let marker = -1;
  if (index.compaction) {
    marker = index.compaction.marker ? items.indexOf(index.compaction.marker) : -1;
    if (marker < 0) marker = lastCompaction(items);
  }
  const positions = new Map<string, number>();
  for (const ref of refs) {
    const original = index.byKey.get(ref.key);
    if (original && ref.mime === original.mime && ref.contentId === original.contentId && !positions.has(ref.key)) {
      positions.set(ref.key, ref.item);
    }
  }
  return inferRecalled(items, refs, index.images, index.aliases ?? new Map(), (original, call) =>
    (marker >= 0 && marker < call && original.item < index.compaction!.before) ||
    (positions.get(original.key) ?? Infinity) < call);
}

// Before unlabelled copies were recognised, a user could pin one by its own
// occurrence key. Move only proven pins to the original row, in memory. Manual
// exclusions stay on their specific occurrence. Never mutate cached selection.
export function canonicalSelection(index: ThreadIndex, selection: Selection): Selection {
  if (!index.aliases?.size || !selection.pinned) return selection;
  const pinned = { ...selection.pinned };
  for (const [key, mark] of Object.entries(selection.pinned)) {
    const copy = index.copies.get(key);
    const original = index.aliases.get(mark.id);
    if (!original || copy?.alias !== mark.id || copy.of !== original.id) continue;
    delete pinned[key];
    if (!pinned[original.key] || pinned[original.key].at > mark.at) pinned[original.key] = { id: original.id, at: mark.at };
  }
  return { ...selection, pinned };
}

// A just-fetched image must survive a compaction within the *same* turn. Its
// source may be a retained user upload already replaced by a placeholder. Put
// it back after the marker, leaving that older prefix alone. A later fetch may
// not retroactively remove the image from this marker's manifest.
export function compactedImages(index: ThreadIndex, current: number, auto: boolean, requestImages: ImageRef[],
  replaced: { key: string }[], leaveOut: Set<string>,folded?:ReadonlySet<string>): { listed: IndexedImage[]; resend: IndexedImage[] } {
  const listed: IndexedImage[] = [], resend: IndexedImage[] = [];
  if (!index.compaction) return { listed, resend };
  const present = new Set(requestImages.map(r => r.key));
  const omitted = new Set(replaced.map(r => r.key));
  const recalled = new Set<string>(), kept = new Set<string>();
  if (auto && !index.requestAmbiguous) {
    for (const copy of index.copies.values()) {
      if (index.nativeVideoKeys?.has(copy.key) || copy.turn !== current || copy.compacted === undefined || folded?.has(copy.key)) continue;
      if (present.has(copy.key)) kept.add(copy.of);
      else if (copy.compacted) recalled.add(copy.of);
    }
  }
  for (const image of index.images) {
    if (index.nativeVideoKeys?.has(image.key)) continue;
    const dropped = image.compacted && !present.has(image.key);
    const restore = recalled.has(image.id) && !kept.has(image.id) && (dropped || omitted.has(image.key));
    if (dropped || restore) listed.push(image);
    if (restore || (dropped && !leaveOut.has(image.key))) resend.push(image);
  }
  return { listed, resend };
}
