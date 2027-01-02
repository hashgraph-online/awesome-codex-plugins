// A retry may reach the proxy long after Codex has appended another tool result
// or compacted again. Pick this request's prefix before numbering or recovering
// images. The panel independently reads the complete timeline.
import { lastCompaction } from "../protocols/openai-responses/compaction.ts";
import { findImages } from "../protocols/openai-responses/images.ts";
import { changesReaderTools } from "./history-readers.ts";
import { buildIndex, readVerifiedThreadHistory, type Parsed, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

// Some clients omit item ids. Require at least one shared identifier and never
// accept an id match when the opaque content says otherwise (or vice versa).
function matchesOpaque(record: Parsed, marker: Json): boolean {
  const items = record.payload.replacement_history;
  if (record.type !== "compacted" || !Array.isArray(items)) return false;
  const candidate = items[lastCompaction(items)];
  if (!candidate || candidate.type !== marker.type) return false;
  let shared = false;
  for (const key of ["id", "encrypted_content"]) {
    if (!candidate[key] || !marker[key]) continue;
    if (typeof marker[key] !== "string" || marker[key] !== candidate[key]) return false;
    shared = true;
  }
  return shared;
}

function summaryTextOf(item: Json): string | null {
  if (item?.type !== "message" || item.role !== "user" || !Array.isArray(item.content)) return null;
  const parts: string[] = [];
  for (const part of item.content) {
    if (part?.type !== "input_text" || typeof part.text !== "string") return null;
    if (part.text) parts.push(part.text);
  }
  return parts.length ? parts.join("\n") : null;
}

const imageSignature = (item: Json) => JSON.stringify(findImages([item]).map(r => [r.key, r.mime, r.contentId, r.fetchedId]));

// Custom Responses endpoints use Codex's local compaction: replacement_history
// ends with a user summary message matching payload.message and carries no
// opaque compaction item. Match the complete anchored replacement prefix and
// require the summary anchor to be distinct from pre-compaction messages.
function matchLocalCompaction(
  record: Parsed,
  actual: Array<{ pos: number; item: Json; key: string }>,
  priorAnchors: ReadonlySet<string>,
  strictImages: boolean,
): { marker: number; anchorPos: number } | null {
  const items = record.payload.replacement_history;
  if (record.type !== "compacted" || !Array.isArray(items) || lastCompaction(items) >= 0) return null;
  const message = typeof record.payload.message === "string" ? record.payload.message : "";
  if (!message.trim()) return null;
  let summaryAt = -1;
  for (let i = items.length - 1; i >= 0; i--) {
    if (summaryTextOf(items[i]) === message) { summaryAt = i; break; }
  }
  if (summaryAt < 0) return null;
  const summaryKey = anchor(items[summaryAt]);
  if (!summaryKey || priorAnchors.has(summaryKey)) return null;
  const expected: Array<{ item: Json; key: string; isSummary: boolean }> = [];
  for (let i = 0; i < items.length; i++) {
    const key = anchor(items[i]);
    if (key) expected.push({ item: items[i], key, isSummary: i === summaryAt });
  }
  if (!expected.length || actual.length < expected.length) return null;
  let anchorPos = -1;
  for (let i = 0; i < expected.length; i++) {
    const want = expected[i], got = actual[i];
    if (got.key !== want.key || (got.item.id && want.item.id && got.item.id !== want.item.id)) return null;
    const sourceTurn = want.item.internal_chat_message_metadata_passthrough?.turn_id;
    const requestTurn = got.item.internal_chat_message_metadata_passthrough?.turn_id;
    if (sourceTurn && requestTurn && sourceTurn !== requestTurn) return null;
    if (strictImages && imageSignature(got.item) !== imageSignature(want.item)) return null;
    if (want.isSummary) anchorPos = got.pos;
  }
  return anchorPos >= 0 ? { marker: actual[expected.length - 1].pos, anchorPos } : null;
}

type CompactionMatch = { boundary: number; marker: number; anchorPos: number; ambiguous: boolean };

function resolveCompaction(history: Parsed[], input: Json[], limit: number, strictImages = false): CompactionMatch {
  const opaque = lastCompaction(input);
  if (opaque >= 0) {
    const candidates: number[] = [];
    for (let i = 0; i < limit; i++) if (matchesOpaque(history[i], input[opaque])) candidates.push(i);
    return candidates.length === 1
      ? { boundary: candidates[0], marker: opaque, anchorPos: opaque, ambiguous: false }
      : { boundary: -1, marker: opaque, anchorPos: -1, ambiguous: true };
  }
  let hasLocal = false;
  for (let i = 0; i < limit; i++) {
    const r = history[i];
    if (r.type === "compacted" && Array.isArray(r.payload.replacement_history) &&
        lastCompaction(r.payload.replacement_history) < 0 &&
        typeof r.payload.message === "string" && r.payload.message.trim()) {
      hasLocal = true;
      break;
    }
  }
  if (!hasLocal) return { boundary: -1, marker: -1, anchorPos: -1, ambiguous: false };
  const actual: Array<{ pos: number; item: Json; key: string }> = [];
  for (let i = 0; i < input.length; i++) {
    const key = anchor(input[i]);
    if (key) actual.push({ pos: i, item: input[i], key });
  }
  const priorAnchors = new Set<string>();
  const hits: Array<{ boundary: number; marker: number; anchorPos: number }> = [];
  for (let i = 0; i < limit; i++) {
    const r = history[i];
    if (r.type === "response_item") {
      const key = anchor(r.payload);
      if (key) priorAnchors.add(key);
      continue;
    }
    const matched = matchLocalCompaction(r, actual, priorAnchors, strictImages);
    if (matched) hits.push({ boundary: i, ...matched });
  }
  if (!hits.length) return { boundary: -1, marker: -1, anchorPos: -1, ambiguous: false };
  const deepest = Math.max(...hits.map(h => h.marker));
  const best = hits.filter(h => h.marker === deepest);
  return best.length === 1
    ? { ...best[0], ambiguous: false }
    : { boundary: -1, marker: -1, anchorPos: -1, ambiguous: true };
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

// A tool result, a reasoning item or the summary itself is not evidence that
// the model got another step. The request index ends at the matched prefix,
// so retrying a marker cannot use a later step from the same rollout.
function modelAction(item: Json, turn: string) {
  const owner = item.internal_chat_message_metadata_passthrough?.turn_id;
  if ((owner != null && owner !== turn) || (item.turn_id != null && item.turn_id !== turn) ||
      (item.status != null && item.status !== "completed") || item.error || item.isError || item.is_error) return false;
  if (item.type === "function_call" || item.type === "custom_tool_call")
    return typeof item.call_id === "string" && !!item.call_id && typeof item.name === "string" && !!item.name;
  return item.type === "message" && item.role === "assistant" && Array.isArray(item.content) &&
    item.content.some((part: Json) => part?.type === "output_text" && typeof part.text === "string" && !!part.text.trim());
}

export function requestIndex(threadId: string, history: Parsed[], input: Json[], turnId: string | null,
    exactAgentTail = false): ThreadIndex {
  const started = (r: Parsed) => r.type === "event_msg" && r.payload.type === "task_started";
  const start = turnId ? history.findIndex(r => started(r) && r.payload.turn_id === turnId) : -1;
  const next = start < 0 ? -1 : history.findIndex((r, i) => i > start && started(r) && r.payload.turn_id !== turnId);
  let limit = next < 0 ? history.length : next;
  const resolved = resolveCompaction(history, input, limit);
  const { marker, boundary } = resolved;
  let ambiguous = start < 0 || resolved.ambiguous;
  // A pre-compaction request may include a client-only instruction. Do not
  // match it against an unrelated later message after the history was replaced.
  for (let i = (boundary >= 0 ? boundary : start) + 1; i < limit; i++) {
    if (history[i].type === "compacted") { limit = i; break; }
  }

  // Align the tail after the marker. Count repeated messages in order; an
  // identical reply written after this request must not move its endpoint.
  // Only the full-fork verifier compares an agent notification field for
  // field before use. Treat its final ID as a position, never as an action.
  const tail = exactAgentTail && boundary >= 0 ? input.at(-1) : undefined;
  const positionKey = (item: Json) => tail?.type === "agent_message" && typeof tail.id === "string" &&
    !!tail.id && item.type === tail.type && item.id === tail.id &&
    item.internal_chat_message_metadata_passthrough?.turn_id === turnId ? "agent:" + tail.id : anchor(item);
  const pending = new Map<string, { positions: number[]; next: number }>();
  for (let i = marker + 1; i < input.length; i++) {
    const key = positionKey(input[i]);
    if (!key) continue;
    const queue = pending.get(key);
    if (queue) queue.positions.push(i);
    else pending.set(key, { positions: [i], next: 0 });
  }
  let end = Math.min(limit, Math.max(boundary + 1, start + 1));
  let last = marker;
  let gap = false;
  const matchedActions = new WeakSet<Json>();
  for (let i = boundary + 1; i < limit && pending.size; i++) {
    const r = history[i];
    if (r.type !== "response_item") continue;
    const key = positionKey(r.payload);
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
    // Matching a call ID places the request in history. Treating this as
    // evidence of a later step also requires both versions to agree.
    if (boundary >= 0 && turnId && modelAction(candidate, turnId) &&
        candidate.name === r.payload.name && candidate.namespace === r.payload.namespace &&
        candidate.input === r.payload.input && candidate.arguments === r.payload.arguments)
      matchedActions.add(r.payload);
    if (++queue.next === queue.positions.length) pending.delete(key);
    end = Math.max(end, i + 1);
  }
  if (pending.size || end <= start) ambiguous = true;
  // Retain every original response preceding the endpoint, including images
  // absent from the request. Only the matched compaction may supply a manifest.
  // Keep earlier boundaries only to identify prior summary-generation
  // messages. buildIndex uses only the last one for the kept image set.
  const prefix = history.slice(0, end).filter((r, i) => r.type !== "compacted" || i <= boundary);
  const index = buildIndex(threadId, prefix, { chronologicalNames: true, strict: true });
  if (index.compaction && resolved.anchorPos >= 0) {
    index.compaction.marker = input[resolved.anchorPos];
    // A compacted history can regenerate developer tool notices. Compare
    // against this exact boundary, never the newest declarations on disk.
    index.compaction.replacement = history[boundary].payload.replacement_history.filter((item: Json) => item?.role === "developer");
  }
  // Match loadFetchIndex even if the retry ends before a turn_context
  // update. Only a revocation can cross this boundary, never a new grant,
  // response item or attachment from the suffix.
  for (let i = end; turnId && i < history.length; i++) {
    const r = history[i];
    if ((next < 0 || i < next) && r.type === "response_item" && changesReaderTools(r.payload))
      index.readerToolsChanged = true;
    if (r.type !== "turn_context") continue;
    const owner = r.payload.turn_id ?? (next < 0 || i < next ? turnId : null);
    if (owner === turnId && Array.isArray(r.payload.disabled_plugin_ids) &&
        r.payload.disabled_plugin_ids.some((id: unknown) => typeof id === "string" && id.split("@")[0] === "codex-attachment-manager")) {
      index.readerDisabled = true;
      break;
    }
  }
  if (ambiguous) index.requestAmbiguous = true;
  if (start >= 0 && start < end) {
    let first = 0, count = 0;
    const compactions: number[] = [];
    const calls = new Set<string>();
    let disabled: string[] | null = null;
    const earlier: ThreadIndex["earlierTurns"] = !ambiguous && index.turns > 1 && index.notes.size ? new Map() : undefined;
    let prior: string | undefined, from = 0;
    for (let i = 0; i < end; i++) {
      const r = history[i];
      if (earlier && i <= start && started(r) && r.payload.turn_id && prior !== r.payload.turn_id) {
        if (prior && count > from) earlier.set(index.turnNumbers.get(prior)!, { id:prior, start:from, end:count });
        from = count;
        prior = r.payload.turn_id;
      }
      if (earlier && i === boundary) {
        earlier.clear();
        from = count;
      }
      if (i === start) first = count;
      if (r.type === "response_item") {
        if (index.compaction && turnId && i > start && modelAction(r.payload, turnId)) {
          const id = r.payload.call_id;
          if ((!id || !calls.has(id)) && !index.compaction.summaries?.has(count) &&
              (i < boundary || matchedActions.has(r.payload))) index.compaction.lastAction = count;
          if (id) calls.add(id);
        }
        count++;
      }
      // Only the last matched marker supplies a manifest. Prior completed
      // boundaries still matter when replaying when each group became eligible.
      if (i > start && i <= boundary && r.type === "compacted" && Array.isArray(r.payload.replacement_history)) {
        compactions.push(count);
      }
      if (i < start || r.type !== "turn_context" || (r.payload.turn_id??turnId) !== turnId) continue;
      const ids = r.payload.disabled_plugin_ids;
      // Fetching in this turn is forbidden if any matching context
      // disabled CAM. A later empty list cannot make an excerpt readable.
      if (disabled?.some((v:string)=>v.split("@")[0]==="codex-attachment-manager")) continue;
      if (Array.isArray(ids)&&ids.some(id=>typeof id==="string"&&id.split("@")[0]==="codex-attachment-manager"))
        disabled=["codex-attachment-manager"];
      else if(r.payload.turn_id===turnId)
        disabled = Array.isArray(ids) && ids.every(id => typeof id === "string") ? ids : null;
    }
    index.requestTurn = { start: first, disabled, ...(compactions.length ? { compactions } : {}),
      ...(boundary >= 0 ? { compactionThrough: boundary + 1 } : {}) };
    if (earlier?.size) index.earlierTurns = earlier;
  }
  return index;
}

export function loadRequestIndex(sessionsDir: string, threadId: string, input: Json[], turnId: string | null): ThreadIndex {
  return requestIndex(threadId, readVerifiedThreadHistory(sessionsDir, threadId), input, turnId);
}

// An ephemeral side chat has no task_started in the source. Match only a
// consecutive inherited prefix. Never jump over a differing reply or reuse
// a call id to justify an output whose images the request did not contain.
export function inheritedCompaction(history: Parsed[], input: Json[]): { end: number; marker?: Json } {
  const resolved = resolveCompaction(history, input, history.length, true);
  if (resolved.ambiguous) return { end: 0 };
  let end = resolved.boundary >= 0 ? resolved.boundary + 1 : 0;
  let at = resolved.marker + 1;
  for (let i = end; i < history.length; i++) {
    const { type, payload } = history[i];
    if (type === "compacted") break;
    if (type !== "response_item") continue;
    const key = anchor(payload);
    if (!key) {
      if (findImages([payload]).length) break;
      continue;
    }
    while (at < input.length && !anchor(input[at])) at++;
    const item = input[at++];
    const sourceTurn = payload.internal_chat_message_metadata_passthrough?.turn_id;
    const requestTurn = item?.internal_chat_message_metadata_passthrough?.turn_id;
    if (!item || key !== anchor(item) || (item.id && payload.id && item.id !== payload.id) ||
        (sourceTurn && requestTurn && sourceTurn !== requestTurn) || imageSignature(item) !== imageSignature(payload)) break;
    end = i + 1;
  }
  return { end, ...(resolved.anchorPos >= 0 ? { marker: input[resolved.anchorPos] } : {}) };
}

export function inheritedEnd(history: Parsed[], input: Json[]): number {
  return inheritedCompaction(history, input).end;
}

// A recorded invocation gives a tighter cutoff than its turn. Code Mode can
// also supply a nested call id absent from the rollout, and live tool calls
// can precede the disk write. Retain normal access to the current timeline
// when the host supplied no matching position.
export function loadFetchIndex(sessionsDir: string, threadId: string, turnId?: string, itemId?: string, callId?: string,
  requireEnabled = false, requireInvocation = false): ThreadIndex {
  const history = readVerifiedThreadHistory(sessionsDir, threadId);
  let end = history.length, active: string | undefined, matched = false, found = false;
  let count = 0, start = 0;
  let fetch: ThreadIndex["fetch"];
  const disabled = new Set<string>();
  let enabled = false;
  for (const [i, { type, payload }] of history.entries()) {
    if (type === "event_msg" && payload.type === "task_started") {
      if (turnId && active === turnId && payload.turn_id !== turnId) end = Math.min(end,i);
      active = payload.turn_id;
      if (turnId && active === turnId) { found = true; start = count; }
    }
    if (type === "response_item") count++;
    if (type === "compacted" || (type === "response_item" &&
        (payload.role === "user" || payload.role === "assistant"))) start = count;
    if (type === "turn_context" && active === turnId && payload.turn_id === turnId)
      enabled = Array.isArray(payload.disabled_plugin_ids) && payload.disabled_plugin_ids.every((v:unknown) => typeof v === "string");
    if (type === "turn_context" && Array.isArray(payload.disabled_plugin_ids) &&
        payload.disabled_plugin_ids.some((id: unknown) => typeof id === "string" && id.split("@")[0] === "codex-attachment-manager")) {
      disabled.add(payload.turn_id ?? active);
    }
    if (type !== "response_item" || !["function_call", "custom_tool_call"].includes(payload.type)) continue;
    if ((itemId && itemId === payload.id) || (callId && callId === payload.call_id)) {
      if (requireInvocation && itemId && payload.id && itemId !== payload.id) throw new Error("conflicting invocation");
      // A position only narrows the visible history. It must never skip
      // checking the host's requested turn or select a different turn.
      if (matched || (turnId && active !== turnId)) throw new Error("unverified invocation");
      matched = true;
      end = Math.min(end,i);
      if (active && disabled.has(active)) throw new Error("CAM disabled at invocation");
      if (turnId && enabled && end === i && itemId && itemId === payload.id && callId && payload.call_id)
        fetch = { turn: turnId, start, item: payload };
    }
  }
  if ((requireInvocation && !matched) || (requireEnabled && (!found || !enabled || active !== turnId)) ||
      (turnId && disabled.has(turnId)) || (!found && active && disabled.has(active)))
    throw new Error("CAM disabled in requesting turn");
  const index = buildIndex(threadId, history.slice(0, end), { chronologicalNames: true, strict: true });
  if (fetch && active === turnId && !disabled.has(fetch.turn)) index.fetch = fetch;
  return index;
}
