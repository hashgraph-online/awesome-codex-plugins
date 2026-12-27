// Native Responses audio is already in the local transcript. Reopen only
// that exact occurrence, never a project file or a path from tool arguments.
import type { Lang } from "../../core/lang.ts";
import type { Selection } from "../../core/selection.ts";
import { nativeClip, nativeManifest, nativePosition, planNativeGroup } from "../../core/media/native-replay.ts";
import { nativePlayback } from "../../core/media/native-source.ts";
import { isUserThread } from "./binding.ts";
import { audioSnapshot } from "./native-boundary.ts";
import { hasNativeReader } from "./native-reader.ts";
import { loadFetchIndex } from "./request-index.ts";
import { sessionMetaOf, verifiedAudioParts, type ThreadIndex } from "./thread-index.ts";
import { historyScope } from "./history-readers.ts";
import { nativeVideoPositions } from "./video-native.ts";

type Json = Record<string, any>;
const upload = (item: Json) => item?.type === "message" && item.role === "user";
const call = (item: Json) => item?.type === "function_call" || item?.type === "custom_tool_call";
const output = (item: Json) => item?.type === "function_call_output" || item?.type === "custom_tool_call_output";
const parts = (item: Json): Json[] | undefined => {
  const data = upload(item) ? item.content : output(item) ? item.output : null;
  return Array.isArray(data) ? data : undefined;
};
const audio = (part: Json) => part?.type === "input_audio";
const complete = (item: Json) => item && (item.status == null || item.status === "completed") && !item.is_error && !item.error;
const turnOf = (item: Json) => item.internal_chat_message_metadata_passthrough?.turn_id;
const owner = (item: Json) => JSON.stringify([item.type, item.id, item.call_id, turnOf(item)]);

export function nativeOwner(thread: string, source: Json, turn?: string) {
  // Resuming an interrupted main task is interactive too. The same guard
  // applies to the outbound rewrite and to subsequent MCP playback.
  const trigger = source.turn_trigger;
  return (!turn || ["turnId", "turn_id", "root_turn_id"].every(k => source[k] == null || source[k] === turn)) &&
    ["threadId", "thread_id", "sessionId", "session_id"].every(k => source[k] == null || source[k] === thread) &&
    ["forked_from_thread_id", "parent_thread_id", "subagent_kind", "x-codex-parent-thread-id", "x-openai-subagent",
      "forked_from_id", "parent_turn_id", "agent_id"].every(k => source[k] == null) &&
    ["agent_path", "initiating_agent_path"].every(k => source[k] == null || source[k] === "/root") &&
    (source.history_base == null || source.history_base.thread_id === thread) &&
    (trigger == null || trigger === "composer" || trigger === "resume_interrupted_task");
}

function sourceOf(scope: string, item: Json, row: number, pos: number, url: string) {
  const prefix = /^data:(audio\/[\w.+-]+);base64,/i.exec(url);
  if (!prefix) return;
  const data = url.slice(prefix[0].length);
  const clip = nativeClip(scope, owner(item), row, pos, prefix[1], data);
  if (clip) return { clip, data };
}

function plain(item: Json) {
  const list = parts(item);
  return complete(item) && list && list.every(p => p?.type === "input_text" && typeof p.text === "string" ||
    audio(p) && Object.keys(p).every(k => k === "type" || k === "audio_url")) &&
    Object.keys(item).every(k => ["type", "id", "call_id", "status", "role", "content", "output",
      "internal_chat_message_metadata_passthrough"].includes(k));
}

const uploadTurn = (item: Json) => upload(item) && turnOf(item) ? "upload-turn:" + turnOf(item) : undefined;
// Each call and its result are distinct positions. Never match a repeated
// call ID by content, or use a tool result as proof of a later model step.
function key(item: Json) {
  if (call(item) || output(item)) return item.call_id && (call(item) ? "call:" : "out:") + item.call_id;
  if (item?.type === "message" && (upload(item) || item.role === "assistant")) {
    return item.id ? item.role + ":" + item.id : uploadTurn(item);
  }
}
function locations(items: Json[]) {
  const map = new Map<string, number>();
  for (const [i, item] of items.entries()) {
    const id = key(item);
    if (typeof id === "string" && id) map.set(id, map.has(id) ? -1 : i);
    const turn = uploadTurn(item);
    if (turn && item.id) map.set(turn, map.has(turn) ? -1 : i);
    if (!id && upload(item) && parts(item)?.some(audio)) map.set("anonymous-upload", -1);
  }
  return map;
}

// Codex may strip a user message ID. A turn is a fallback only when
// unique on both sides. A conflict is not evidence of a missing upload.
function position(item: Json, id: string, local: Map<string, number>, remote: Map<string, number>, wire: Json[]) {
  const direct = remote.get(id);
  if (!upload(item) || (item.id && direct !== undefined)) return direct;
  const turn = uploadTurn(item);
  const at = turn ? remote.get(turn) : undefined;
  if (!turn || at === undefined) return remote.get("anonymous-upload");
  if (at < 0 || local.get(turn) === -1) return -1;
  const other = wire[at];
  if (other.id) {
    const otherId = key(other);
    if (item.id || remote.get(otherId) !== at || local.has(otherId)) return -1;
  }
  return at;
}
function same(a: Json, b: Json) {
  return complete(a) && complete(b) && a.type === b.type && a.role === b.role &&
    (!a.id || !b.id || a.id === b.id) && a.call_id === b.call_id &&
    (!turnOf(a) || !turnOf(b) || turnOf(a) === turnOf(b));
}
function sameCall(a: Json, b: Json) {
  return same(a,b) && call(a) && a.name === b.name && a.namespace === b.namespace &&
    a.input === b.input && a.arguments === b.arguments;
}

// Only the audio parts may have been removed by the host. Match every
// remaining part in order, including text between clips.
function surviving(stored: Json[], urls: Map<number, string>, incoming: Json[]) {
  const live = new Map<number, number>();
  let j = 0;
  for (const [pos, original] of stored.entries()) {
    const next = incoming[j];
    if (audio(original)) {
      if (!audio(next) || next.audio_url !== urls.get(pos)) continue;
      live.set(pos, j++);
    } else {
      if (next?.type !== original.type || next.text !== original.text) return;
      j++;
    }
  }
  return j === incoming.length ? live : undefined;
}

export function nativeReplay(json: Json, original: ThreadIndex, sessions: string, dir: string,
    selection: Selection, turn: string, lang: Lang) {
  if (!selection.auto || selection.inheritedFrom || selection.threadId !== original.threadId) return;
  const wire: Json[] = json.input;
  if (!wire.some(item => item.type === "context_compaction" || parts(item)?.some(audio)) && !original.compaction && !original.requestAmbiguous &&
      !original.items?.some(item => parts(item)?.some(audio))) return;
  const meta = sessionMetaOf(sessions, original.threadId);
  if (!isUserThread(meta) || meta?.id !== original.threadId || !nativeOwner(original.threadId, meta)) return;
  const snapshot = audioSnapshot(sessions, original, wire, turn);
  if (!snapshot?.index.items || !hasNativeReader(json, snapshot.reader, turn, dir)) return;
  const index = snapshot.index;
  const items = snapshot.index.items, local = locations(items), remote = locations(wire);
  const video = nativeVideoPositions(items), protectedWire = nativeVideoPositions(wire);
  const scope = historyScope(selection);
  const batch = {};
  let next = wire, omitted = 0, savedBytes = 0;
  const absent: string[] = [];
  // Compare the original and request timelines. A retry ending at the same
  // output cannot use actions appended later on disk to retire that output.
  let later = -1;
  for (let i = items.length - 1; i >= 0; i--) {
    const item = items[i], id = key(item);
    if (!id || local.get(id) !== i) continue;
    const at = position(item, id, local, remote, wire);
    const incoming = at === undefined ? undefined : wire[at];
    if (call(item) || item.role === "assistant") {
      if (incoming && (call(item) ? sameCall(item, incoming) :
          same(item, incoming) && Array.isArray(item.content) && item.content.some((p:Json) => p?.type === "output_text" && p.text) &&
          JSON.stringify(item.content) === JSON.stringify(incoming.content))) later = Math.max(later, at!);
      continue;
    }
    const source = parts(item);
    if (!source?.some(audio) || !plain(item) || video.has(i)) continue;
    const archived = i < (index.compaction?.before ?? 0);
    if (at === undefined ? !archived : at < 0 || protectedWire.has(at) ||
        !same(item, wire[at]) || !plain(wire[at])) continue;
    if (output(item)) {
      const name = "call:" + item.call_id;
      const a = local.get(name), b = remote.get(name);
      if (a == null || a < 0 || a >= i || !complete(items[a]) || items[a].type + "_output" !== item.type ||
          (incoming && (b == null || b < 0 || b >= at! || !sameCall(items[a], wire[b])))) continue;
    }
    const progressed = at !== undefined && later > at;
    if (!archived && !progressed) continue;
    const urls = verifiedAudioParts(item, batch);
    if (!urls) continue;
    const live = incoming ? surviving(source, urls, parts(incoming)!) : new Map<number, number>();
    if (!live || (!archived && live.size !== urls.size)) continue;
    const clips = [];
    for (const [pos, url] of urls) {
      const value = sourceOf(scope, item, i, pos, url);
      if (!value) break;
      clips.push({ clip: value.clip, present: live.has(pos), part: live.get(pos) });
    }
    if (clips.length !== urls.size) continue;
    const plan = planNativeGroup(clips, progressed, lang);
    absent.unshift(...plan.absent);
    if (!incoming || !plan.omitted.size) continue;
    const replacement = parts(incoming)!.slice();
    for (const { clip, part } of clips) if (part !== undefined) {
      savedBytes += Buffer.byteLength(JSON.stringify(replacement[part]));
      replacement[part] = { type: "input_text", text: plan.omitted.get(clip.id) };
      savedBytes -= Buffer.byteLength(JSON.stringify(replacement[part]));
    }
    if (next === wire) next = wire.slice();
    next[at!] = { ...incoming, [upload(item) ? "content" : "output"]: replacement };
    omitted += plan.omitted.size;
  }
  if (!omitted && !absent.length) return;
  return { input: next, report: { omitted, listed: absent.length, savedBytes }, manifest: absent.length ? nativeManifest(absent, lang) : undefined };
}

export function readNativeAudio(sessions: string, _dir: string, selection: Selection, turn: string,
    args: Json, itemId?: string, callId?: string) {
  const position = nativePosition(args.id);
  if (!position || !selection.auto || selection.inheritedFrom || !turn ||
      Object.keys(args).some(k => !["id", "startMs", "endMs"].includes(k))) return;
  const { row, part } = position;
  const index = loadFetchIndex(sessions, selection.threadId, turn, itemId, callId, true, true);
  const item = index.items?.[row];
  if (!item || !plain(item) || nativeVideoPositions(index.items!).has(row)) return;
  const url = verifiedAudioParts(item)?.get(part);
  const saved = url && sourceOf(historyScope(selection), item, row, part, url);
  if (saved && saved.clip.id === args.id) return nativePlayback(saved.clip.mime, saved.data, args.startMs, args.endMs);
}
