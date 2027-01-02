// Recognize the same capture operations in a compacted manifest and a live
// Responses request. Neither geometry nor pixel similarity proves a shared state.
import type { Plan } from "../../../core/plan.ts";
import type { Lang } from "../../../core/lang.ts";
import { lineParts } from "../../../core/notes.ts";
import { screenshotPlaceholder, type Described } from "../../../core/words.ts";
import type { ImageRef } from "./images.ts";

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
export function screenshotSource(call: Item | undefined, result: Item | undefined, counts: Map<string, number>): string | null {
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
      !call.namespace && (call.name === "screenshot" || call.name === "capture_screen" ||
        call.name === "mcp__computer-use__screenshot" || call.name === "mcp__computer_use__screenshot") &&
      typeof call.arguments === "string" && /^\s*\{\s*\}\s*$/.test(call.arguments)) return call.name;
  if (call.type !== "custom_tool_call" || result.type !== "custom_tool_call_output" ||
      call.namespace !== "functions" || call.name !== "exec" || typeof call.input !== "string" || call.input.length > 1024) return null;
  // Code mode can prepend its own timing line.
  if (parts.length !== 1 && !(parts.length === 2 && parts[0]?.type === "input_text" &&
      /^Script completed(?:\r?\nWall time [\d.]+ seconds?\r?\nOutput:)?\s*$/.test(parts[0].text))) return null;
  return capture.exec(call.input)?.[1].split("(")[0] ?? null;
}

// Only touch plain placeholders. Duplicates, labels, copies, pinned images
// and tool text remain where the planner put them. Read only up to this
// result so that appending a call cannot change an earlier omission.
export function compactScreenshotRuns(items: Item[], refs: ImageRef[], plan: Plan, lang: Lang): void {
  if (plan.plain.length < 2 || !plan.plain.some(({ image }) => image.kind === "tool")) return;
  const calls = new Map<string, number>();
  const actions = new Map(plan.actions.map(a => [a.slot, a]));
  let through = 0;
  let previous: { item: number; image: Described; tool: string; anchor: string } | undefined;
  for (const { slot, image } of plan.plain) {
    const ref = refs[slot];
    if (image.kind !== "tool" || image.name || image.label || image.turn === null || image.now ||
        !image.width || !image.height || ref.source !== "tool" || ref.fetchedId || !ref.base64Chars) continue;
    for (; through <= ref.item; through++) {
      const id = items[through]?.call_id;
      if (typeof id === "string" && id) calls.set(id, (calls.get(id) ?? 0) + 1);
    }
    const tool = screenshotSource(items[ref.item - 1], items[ref.item], calls);
    if (!tool) continue;
    const last = previous?.image;
    let anchor = image.id;
    if (previous && last && ref.item === previous.item + 2 && tool === previous.tool &&
        last.turn === image.turn && last.width === image.width && last.height === image.height &&
        Number(image.id.slice(4)) === Number(last.id.slice(4)) + 1) {
      // The title alone is repetitive even before a reply. Share a feature
      // only with an earlier full entry of that very same explicit range.
      const notes = image.notes, prior = last.notes;
      if (notes?.run && notes.run === prior?.run && !notes.ratings.length && !prior.ratings.length &&
          notes.line && notes.line === prior.line && notes.line.length <= 160 &&
          lineParts(notes.line)?.category === "screen") {
        anchor = previous.anchor;
      }
      actions.get(slot)!.text = screenshotPlaceholder(image, lang, anchor === image.id ? undefined : anchor);
    }
    previous = { item: ref.item, image, tool, anchor };
  }
}
