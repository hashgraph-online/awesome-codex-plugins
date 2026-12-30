// Full replays carry the original history, including drafts that earlier
// requests already omitted. Reconstruct each crossing in action order so
// that an ordinary append cannot move a previous omission boundary.
import { generationTrace, pureGeneration, type GenerationGroup } from "./generated.ts";
import { hasGeneratedReader } from "./history-readers.ts";
import { fitsImageLine } from "./image-batch.ts";
import { verifiedImages } from "./thread-index.ts";
import type { ReplayIndex } from "./replay.ts";
import type { Selection } from "../../core/selection.ts";

type Json = Record<string, any>;
export type GeneratedBatch = { cutoffs: Map<string, number>; notes: Map<string, number>; deferred: boolean };

function complete(item: Json) {
  return !item.isError && !item.is_error && !item.error &&
    (item.status == null || item.status === "completed");
}

// Treat save notices only as additional evidence. Do not open the path.
// A mixed action, multiple images in one output or a changed notice
// disqualifies the entire parallel group.
function notice(result: Json): string | undefined {
  if (!Array.isArray(result.output)) return;
  let images = 0, hint: string | undefined;
  for (const part of result.output) {
    if (!part || !complete(part)) return;
    if (part.type === "input_image") { images++; continue; }
    if (part.type !== "input_text" || typeof part.text !== "string") return;
    if (part.text.startsWith("Generated images are saved to ")) {
      const first = part.text.split(/\r?\n/, 1)[0];
      if (hint || first.length > 65536 || !first.includes(" as ") ||
          !/\.png(?: by default\.?)?$/.test(first) || !/[\\/]generated_images(?:[\\/]| as )/.test(first)) return;
      hint = part.text;
    }
  }
  return images === 1 ? hint : undefined;
}

function savedGeneration(saved: Json, wire: Json) {
  if (!complete(saved) || !complete(wire)) return false;
  if (saved.type === "custom_tool_call") {
    // The trace compares both complete programs. Ignore only the
    // optional first-line Code Mode scheduling directive for parsing.
    if (typeof saved.input !== "string" || saved.input.length > 65536) return false;
    let input = saved.input;
    if (input.startsWith("// @exec:")) {
      const end = input.indexOf("\n");
      if (end < 0 || end > 256) return false;
      let options;
      try { options = JSON.parse(input.slice("// @exec:".length, end)); } catch { return false; }
      if (!options || typeof options !== "object" || Array.isArray(options) ||
          !Object.keys(options).every(k => (k === "yield_time_ms" || k === "max_output_tokens") &&
            Number.isSafeInteger(options[k]) && options[k] >= 0)) return false;
      input = input.slice(end + 1);
    }
    return pureGeneration({ ...saved, input });
  }
  if (saved.type !== "custom_tool_call_output") return false;
  const hint = notice(saved);
  return !!hint && hint === notice(wire);
}

// Only called for verified native main turns with the ordinary replay
// budget. Failure of this optional policy cannot disable normal selection.
export function generatedBudget(json: Json, index: ReplayIndex, selection: Selection, turn: string, dir: string): GeneratedBatch | undefined {
  const value = process.env.CAM_GENERATED_BUDGET_MB?.trim();
  if (!value || !/^\d+(?:\.\d+)?$/.test(value) || index.compaction || index.readerToolsChanged ||
      json.previous_response_id != null || json.conversation != null) return;
  const limit = Math.round(Number(value) * 1_000_000);
  if (!Number.isSafeInteger(limit) || limit <= 0) return;
  const totals = new Map<number, number>(), noted = new Set<number>();
  for (const im of index.images) {
    if (im.turn == null || im.kind !== "generated") continue;
    totals.set(im.turn, (totals.get(im.turn) ?? 0) + im.base64Chars);
    if (index.notes.has(im.id) && index.earlierTurns?.has(im.turn)) noted.add(im.turn);
  }
  let start = index.requestTurn.start;
  for (const n of noted) if (totals.get(n)! > limit) start = Math.min(start, index.earlierTurns!.get(n)!.start);
  if (start === index.requestTurn.start && (totals.get(index.turns) ?? 0) <= limit) return;
  try {
    const deferred = !hasGeneratedReader(json);
    if (deferred && !hasGeneratedReader(json, index, turn, dir)) return;
    // Include earlier turns only to reconstruct where a late note first
    // became visible. A partial older history cannot veto this turn.
    const historical = start < index.requestTurn.start;
    const trace = (historical ? generationTrace(index, json.input, null, start, savedGeneration) : null)
      ?? generationTrace(index, json.input, index.turns, index.requestTurn.start, savedGeneration);
    if (!trace) return;
    const turns = new Map<number, GenerationGroup[]>();
    for (const g of trace.batches) {
      const n = g.images[0]?.turn;
      if (n == null || (n !== index.turns && !noted.has(n)) || g.images.length !== g.outputs.length ||
          !g.images.every(im => im.turn === n && !im.compacted && !index.copies.has(im.key) &&
            !index.nativeVideoKeys?.has(im.key) && fitsImageLine(im))) continue;
      if (!turns.has(n)) turns.set(n, []);
      turns.get(n)!.push(g);
    }
    const cutoffs = new Map<string, number>(), notes = new Map<string, number>();
    const originals = verifiedImages(index);
    for (const [n, groups] of turns) {
      if (n === index.turns) retire(groups, selection, limit, cutoffs, g => g.images.every(originals.available));
      else retire(groups, selection, limit, notes, () => true);
    }
    if (cutoffs.size || notes.size) return { cutoffs, notes, deferred };
  } catch { /* Unreadable or unfamiliar history keeps the drafts inline. */ }
}

function retire(eligible: GenerationGroup[], selection: Selection, limit: number, cutoffs: Map<string, number>,
  readable: (group: GenerationGroup) => boolean) {
  const target = Math.floor(limit * 2 / 3);
  let bytes = 0, first = 0, lastCut = -2;
  for (let at = 0; at < eligible.length; at++) {
    const batch = eligible[at];
    for (const im of batch.images) bytes += im.base64Chars;
    // Large pins or recent drafts can exceed the soft limit by
    // themselves. Even then, don't change the prefix on every append.
    if (bytes <= limit || at - lastCut < 2) continue;
    while (bytes > target && first < at - 1) {
      const group = eligible[first++];
      if (group.images.some(im => Object.hasOwn(selection.pinned ?? {}, im.key)) ||
          group.uses.some(use => use <= batch.step && use >= eligible[at - 1].step) ||
          !readable(group)) continue;
      for (const im of group.images) {
        cutoffs.set(im.key, batch.end);
        bytes -= im.base64Chars;
      }
      lastCut = at;
    }
  }
}
