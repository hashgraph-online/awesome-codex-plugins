// Only the repeated fields of consecutive screenshots can be shared.
// IDs, original bytes, selections and ratings remain per occurrence.
import type { IndexedImage, ThreadIndex } from "./thread-index.ts";
import { lineParts } from "../../core/notes.ts";

type Item = Record<string, any>;

// Accept one complete capture expression. Substrings in comments, mixed scripts,
// frames from another tool and captures with unknown targets are not evidence.
const capture = /^\s*image\(\s*await[ \t]+(tools\.(?:screenshot|capture_screen)\(\s*\{\s*\}\s*\)|browser\.screenshot\(\s*\))\s*\)\s*;?\s*$/;
// Code mode also forwards each part of a single MCP response. Binding both
// variables excludes images from a different call or a cached result.
const forwarded = new RegExp([
  String.raw`^\s*const\s+([a-zA-Z_]\w*)\s*=\s*await\s+tools\.mcp__browser__screenshot\(\s*\{\s*\}\s*\)\s*;\s*`,
  String.raw`for\s*\(\s*const\s+([a-zA-Z_]\w*)\s+of\s+\1\.content\s*\)\s*`,
  String.raw`if\s*\(\s*\2\.type\s*===\s*(?:'image'|"image")\s*\)\s*`,
  String.raw`image\(\s*\2\s*\)\s*;\s*else\s+text\(\s*\2\.text\s*\)\s*;?\s*$`,
].join(""));
function source(call: Item | undefined, result: Item | undefined, counts: Map<string, number>): string | null {
  if (!call || !result || counts.get(call.call_id) !== 2 || result.call_id !== call.call_id ||
      (call.status != null && call.status !== "completed") || (result.status != null && result.status !== "completed") ||
      result.isError || result.error || !Array.isArray(result.output)) return null;
  const parts = result.output;
  if (call.type === "custom_tool_call" && result.type === "custom_tool_call_output" &&
      (call.namespace == null || call.namespace === "functions") && call.name === "exec" &&
      typeof call.input === "string" && call.input.length <= 1024 && forwarded.test(call.input) &&
      parts.filter(p => p?.type === "input_image").length === 1 &&
      parts.every(p => p?.type === "input_image" || (p?.type === "input_text" && typeof p.text === "string"))) {
    return "tools.mcp__browser__screenshot";
  }
  if (parts.at(-1)?.type !== "input_image") return null;
  if (call.type === "function_call" && result.type === "function_call_output" && parts.length === 1 &&
      !call.namespace && (call.name === "screenshot" || call.name === "capture_screen") &&
      typeof call.arguments === "string" && /^\s*\{\s*\}\s*$/.test(call.arguments)) return call.name;
  if (call.type !== "custom_tool_call" || result.type !== "custom_tool_call_output" ||
      call.namespace !== "functions" || call.name !== "exec" || typeof call.input !== "string" || call.input.length > 1024) return null;
  // Code mode can prepend its own timing line.
  if (parts.length !== 1 && !(parts.length === 2 && parts[0]?.type === "input_text" &&
      /^Script completed(?:\r?\nWall time [\d.]+ seconds?\r?\nOutput:)?\s*$/.test(parts[0].text))) return null;
  return capture.exec(call.input)?.[1].split("(")[0] ?? null;
}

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
    const tool = source(items[image.item - 1], items[image.item], calls);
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
