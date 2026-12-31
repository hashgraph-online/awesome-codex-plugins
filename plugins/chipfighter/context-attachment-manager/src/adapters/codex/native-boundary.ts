// A media trim can retain an older summary marker or have none. Only the
// audio view uses this boundary. Original response items keep their indices.
import { isDeepStrictEqual } from "node:util";
import { isCompactionItem as marker } from "../protocols/openai-responses/compaction.ts";
import { requestIndex } from "./request-index.ts";
import { readVerifiedThreadHistory, type Parsed, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;

// Apply the same main-task checks to the request, rollout and MCP playback.
export function nativeOwner(thread: string, source: Json, turn?: string) {
  const trigger = source.turn_trigger;
  return (!turn || ["turnId", "turn_id", "root_turn_id"].every(k => source[k] == null || source[k] === turn)) &&
    ["threadId", "thread_id", "sessionId", "session_id"].every(k => source[k] == null || source[k] === thread) &&
    ["forked_from_thread_id", "parent_thread_id", "subagent_kind", "x-codex-parent-thread-id", "x-openai-subagent",
      "forked_from_id", "parent_turn_id", "agent_id"].every(k => source[k] == null) &&
    ["agent_path", "initiating_agent_path"].every(k => source[k] == null || source[k] === "/root") &&
    (source.history_base == null || source.history_base.thread_id === thread) &&
    (trigger == null || trigger === "composer" || trigger === "edit_user_message" || trigger === "resume_interrupted_task");
}

// Visual handoff and local media require an ordinary user turn. Resumed
// project tools have their own checks, as do history links on page headers.
export function directOwner(thread: string, source: Json, turn?: string) {
  return nativeOwner(thread, source, turn) && source.history_base == null &&
    (source.turn_trigger == null || source.turn_trigger === "composer") &&
    ["threadId", "thread_id", "sessionId", "session_id"].every(k => !(k in source) || source[k] === thread);
}

function sameMarker(a: Json, b: Json) {
  const fields = ["id", "encrypted_content"];
  return a?.type === b?.type && fields.some(k => typeof a[k] === "string" && a[k] && a[k] === b[k]) &&
    !fields.some(k => a[k] && b[k] && a[k] !== b[k]);
}

const count = (r: Json) => {
  const parts = r.content ?? r.output;
  return Array.isArray(parts) ? parts.filter(p => p?.type === "input_audio").length : 0;
};

// A trim must end at the actual tail, not a prefix of a later conversation.
// Match host-only declarations separately and never trust text as a marker.
function trimEnd(prior: Json[], input: Json[], tail?: Json) {
  const last = prior.at(-1);
  if (!last?.id || !tail?.call_id || tail.id !== last.id || last.call_id !== tail.call_id) return -1;
  const shift = Number(input[0]?.type === "additional_tools") - Number(prior[0]?.type === "additional_tools");
  if (prior.length + shift > input.length || input[prior.length - 1 + shift]?.id !== last.id) return -1;
  for (let i = Number(prior[0]?.type === "additional_tools"); i < prior.length; i++) {
    const a = prior[i], b = input[i + shift];
    if (!a || !b || a.type !== b.type || a.role !== b.role || a.call_id !== b.call_id ||
        (a.id && b.id && a.id !== b.id) || count(a) !== count(b)) return -1;
  }
  return prior.length - 1 + shift;
}

function audioIndex(history: Parsed[], index: ThreadIndex, input: Json[], turn: string) {
  const start = history.findIndex(r => r.type === "event_msg" && r.payload.type === "task_started" && r.payload.turn_id === turn);
  if (start < 0) return;
  const at = input.findLastIndex(marker);
  let match = -1, end = -1, tail: Json | undefined;
  for (const [i, r] of history.entries()) {
    if (i > start && r.type === "event_msg" && r.payload.type === "task_started" && r.payload.turn_id !== turn) break;
    if (r.type === "response_item") tail = r.payload;
    const prior = r.payload.replacement_history;
    if (r.type !== "compacted" || !Array.isArray(prior)) continue;
    const anchor = prior.findLastIndex(marker);
    if (at >= 0 ? anchor < 0 || !sameMarker(prior[anchor], input[at]) : anchor >= 0) continue;
    const last = anchor >= 0 && anchor === prior.length - 1 ? at : trimEnd(prior, input, tail);
    if (last < 0 || last < end) continue;
    match = last === end ? -2 : i;
    end = last;
  }
  if (match < 0) return match === -1 && at < 0 ? index : undefined;
  if (index.requestTurn?.compactionThrough === match + 1 && !index.requestAmbiguous) return index;
  // Reuse the normal chronology and disabled-plugin checks on the tail.
  // This marker is transient and never enters the outgoing request.
  const boundary = { type: "compaction", id: "cam-local-audio-" + match };
  const copy = history.slice();
  copy[match] = { ...history[match], payload: { replacement_history: [boundary] } };
  return requestIndex(index.threadId, copy, [boundary, ...input.slice(end + 1)], turn);
}

// A standalone compaction starts a fresh task but has no turn_context
// until the summary arrives. It may shrink only the completed previous
// exchange, never an unfinished or explicitly disabled task.
function completedTurn(history: Parsed[], turn: string) {
  const start = history.findIndex(r => r.type === "event_msg" && r.payload.type === "task_started" && r.payload.turn_id === turn);
  for (let i = start + 1; i < history.length; i++) {
    const row = history[i];
    if (row.type === "compacted" || (row.type === "event_msg" && row.payload.type === "task_started")) break;
    if (row.type === "turn_context" || row.type === "response_item") return false;
  }
  const before = history.slice(0, start);
  const prev = before.findLast(r => r.type === "event_msg" && r.payload.type === "task_started")?.payload.turn_id;
  const completed = before.findLast(r => r.type === "event_msg" && r.payload.type === "task_complete")?.payload;
  if (!prev || completed?.turn_id !== prev || completed?.error) return false;
  const contexts = before.filter(r => r.type === "turn_context" && r.payload.turn_id === prev);
  return contexts.length > 0 && contexts.every(r => enabled(r.payload.disabled_plugin_ids));
}

const enabled = (ids: unknown) => Array.isArray(ids) &&
  ids.every(id => typeof id === "string" && id.split("@")[0] !== "codex-attachment-manager");

// A resumed task can start without a user message. The normal index then
// stops at task_started. Verify only its startup records against the wire,
// without advancing the audio timeline to a later call or a later context.
function resumedNotices(history: Parsed[], thread: string, input: Json[], turn: string) {
  let i = history.findIndex(r => r.type === "event_msg" && r.payload.type === "task_started" && r.payload.turn_id === turn);
  const task = history[i++]?.payload, origin = task?.turn_attribution;
  if (origin?.turn_trigger !== "resume_interrupted_task" || origin.turn_id !== turn ||
      !nativeOwner(thread, task, turn) || !nativeOwner(thread, origin, turn)) return;
  const notices: Json[] = [];
  while (history[i]?.type === "response_item") {
    const item = history[i++].payload;
    if (item.type !== "message" || item.role !== "developer" ||
        item.internal_chat_message_metadata_passthrough?.turn_id !== turn ||
        !Array.isArray(item.content) || !item.content.every((p: Json) => p?.type === "input_text" && typeof p.text === "string")) return;
    notices.push(item);
  }
  if (history[i]?.type === "world_state") i++;
  const context = history[i++];
  if (context?.type !== "turn_context" || context.payload.turn_id !== turn ||
      !nativeOwner(thread, context.payload, turn) || !enabled(context.payload.disabled_plugin_ids)) return;
  while (history[i]?.type === "event_msg" && ["item_completed", "token_count"].includes(history[i].payload.type)) i++;
  const next = history[i];
  if (next?.type === "turn_context") return;
  const update = next?.type === "response_item" && next.payload.type === "configuration_update";
  if (update && !isDeepStrictEqual(input.at(-1), next.payload)) return;
  if (!notices.length && !update) return;
  const first = input.length - notices.length - Number(update);
  for (const [j, local] of notices.entries()) {
    const sent = input[first + j];
    const meta = sent?.internal_chat_message_metadata_passthrough;
    if (sent?.type !== "message" || sent.role !== "developer" || (sent.id != null && sent.id !== local.id) ||
        (meta != null && meta.turn_id !== turn) || !isDeepStrictEqual(sent.content, local.content)) return;
  }
  return notices;
}

export function audioSnapshot(dir: string, original: ThreadIndex, input: Json[], turn: string) {
  const history = readVerifiedThreadHistory(dir, original.threadId);
  const index = audioIndex(history, original, input, turn);
  if (!index?.items || !index.requestTurn || index.requestAmbiguous || index.turnNumbers.get(turn) !== index.turns) return;
  const { disabled, start } = index.requestTurn;
  let startup: Json[] = [];
  if (!enabled(disabled)) {
    if (disabled !== null || start !== index.items.length) return;
    if (input.at(-1)?.type === "compaction_trigger") {
      if (!completedTurn(history, turn)) return;
    } else {
      const notices = resumedNotices(history, index.threadId, input, turn);
      if (!notices) return;
      startup = notices;
    }
  }
  // A remote summary can regenerate the developer messages with new IDs.
  // Validate its own declarations exactly, keeping the original audio sources.
  const through = index.requestTurn?.compactionThrough;
  if (!through || !index.compaction) return { index, reader: startup.length ? { ...index, items: [...index.items, ...startup] } : index };
  const record = history[through - 1];
  if (record.type !== "compacted") throw Error("compaction changed");
  const notices = record.payload.replacement_history.filter((r: Json) => r?.role === "developer");
  return { index, reader: { ...index, items: [...notices, ...index.items.slice(index.compaction.before), ...startup] } };
}
