// A retry may reach the proxy long after Codex has appended another tool result
// or compacted again. Pick this request's prefix before numbering or recovering
// images. The panel and fetch service independently read the complete timeline.
import { findImages } from "../protocols/openai-responses/images.ts";
import { buildIndex, readVerifiedThreadHistory, type Parsed, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

function lastCompaction(input: Json[]): number {
  for (let i = input.length - 1; i >= 0; i--) if (input[i]?.type === "compaction") return i;
  return -1;
}

// Some clients omit item ids. Require at least one shared identifier and never
// accept an id match when the opaque content says otherwise (or vice versa).
function matches(record: Parsed, marker: Json): boolean {
  const items = record.payload.replacement_history;
  if (record.type !== "compacted" || !Array.isArray(items)) return false;
  const candidate = items[lastCompaction(items)];
  if (!candidate) return false;
  let shared = false;
  for (const key of ["id", "encrypted_content"]) {
    if (!candidate[key] || !marker[key]) continue;
    if (typeof marker[key] !== "string" || marker[key] !== candidate[key]) return false;
    shared = true;
  }
  return shared;
}

// Only positions are correlated here. The body and rollout have independent
// fields (e.g. status and metadata). Never stringify a lazy image or tool result.
function anchor(item: Json): string | null {
  if (typeof item?.call_id === "string" && item.call_id) return `call:${item.type}:${item.call_id}`;
  if (item?.type === "image_generation_call") {
    const image = findImages([item])[0];
    return image ? "hosted:" + image.contentId : null;
  }
  if (item?.type !== "message" || !["assistant", "user"].includes(item.role)) return null;
  if (!Array.isArray(item.content)) return null;
  // Codex may strip a message's id. Compare its contents first, then disallow
  // conflicting ids when both sides carry one. Most messages are a single text.
  if (item.content.length === 1 && typeof item.content[0]?.text === "string") {
    return `text:${item.role}:${item.content[0].text}`;
  }
  const words = item.content.flatMap((part: Json) => typeof part?.text === "string" ? [part.text] : []);
  const images = findImages([item]).map(ref => ref.contentId);
  return words.length || images.length ? JSON.stringify([item.role, words, images]) : null;
}

export function requestIndex(threadId: string, history: Parsed[], input: Json[], turnId: string | null): ThreadIndex {
  const started = (r: Parsed) => r.type === "event_msg" && r.payload.type === "task_started";
  const start = turnId ? history.findIndex(r => started(r) && r.payload.turn_id === turnId) : -1;
  const next = start < 0 ? -1 : history.findIndex((r, i) => i > start && started(r) && r.payload.turn_id !== turnId);
  let limit = next < 0 ? history.length : next;
  const marker = lastCompaction(input);
  let boundary = -1;
  let ambiguous = start < 0;
  if (marker >= 0) {
    const candidates: number[] = [];
    for (let i = 0; i < limit; i++) if (matches(history[i], input[marker])) candidates.push(i);
    if (candidates.length === 1) boundary = candidates[0];
    else ambiguous = true;
  }
  // A pre-compaction request may include a client-only instruction. Do not
  // match it against an unrelated later message after the history was replaced.
  for (let i = (boundary >= 0 ? boundary : start) + 1; i < limit; i++) {
    if (history[i].type === "compacted") { limit = i; break; }
  }

  // Align the tail after the marker. Count repeated messages in order; an
  // identical reply written after this request must not move its endpoint.
  const pending = new Map<string, { positions: number[]; next: number }>();
  for (let i = marker + 1; i < input.length; i++) {
    const key = anchor(input[i]);
    if (!key) continue;
    const queue = pending.get(key);
    if (queue) queue.positions.push(i);
    else pending.set(key, { positions: [i], next: 0 });
  }
  let end = Math.min(limit, Math.max(boundary + 1, start + 1));
  let last = marker;
  let gap = false;
  for (let i = boundary + 1; i < limit && pending.size; i++) {
    const r = history[i];
    if (r.type !== "response_item") continue;
    const key = anchor(r.payload);
    if (!key) continue;
    const queue = pending.get(key);
    const position = queue ? queue.positions[queue.next] : -1;
    const candidate = input[position];
    if (!queue || (candidate.id && r.payload.id && candidate.id !== r.payload.id)) {
      if (i > start) gap = true;
      continue;
    }
    // A missing field or an out-of-order match can invalidate the alignment.
    // Text can repeat after unseen activity, so only an explicit id can bridge
    // such a gap. An ambiguous match must never advance the labels' cutoff.
    if (position <= last) { ambiguous = true; continue; }
    if (gap) {
      ambiguous = true;
      if (!candidate.call_id && !(candidate.id && candidate.id === r.payload.id)) continue;
      gap = false;
    }
    last = position;
    if (++queue.next === queue.positions.length) pending.delete(key);
    end = Math.max(end, i + 1);
  }
  if (pending.size || end <= start) ambiguous = true;
  // Retain every original response preceding the endpoint, including images
  // absent from the request. Only the matched compaction may supply a manifest.
  const prefix = history.slice(0, end).filter((r, i) => r.type !== "compacted" || i === boundary);
  const index = buildIndex(threadId, prefix, { chronologicalNames: true, strict: true });
  if (ambiguous) index.requestAmbiguous = true;
  if (start >= 0 && start < end) {
    let first = 0, count = 0;
    const compactions: number[] = [];
    let disabled: string[] | null = null;
    for (let i = 0; i < end; i++) {
      const r = history[i];
      if (i === start) first = count;
      if (r.type === "response_item") count++;
      // Only the last matched marker supplies a manifest. Prior completed
      // boundaries still matter when replaying when each group became eligible.
      if (i > start && i <= boundary && r.type === "compacted" && Array.isArray(r.payload.replacement_history)) {
        compactions.push(count);
      }
      if (i < start || r.type !== "turn_context" || r.payload.turn_id !== turnId) continue;
      const ids = r.payload.disabled_plugin_ids;
      disabled = Array.isArray(ids) && ids.every(id => typeof id === "string") ? ids : null;
    }
    index.requestTurn = { start: first, disabled, ...(compactions.length ? { compactions } : {}) };
  }
  return index;
}

export function loadRequestIndex(sessionsDir: string, threadId: string, input: Json[], turnId: string | null): ThreadIndex {
  return requestIndex(threadId, readVerifiedThreadHistory(sessionsDir, threadId), input, turnId);
}
