// The caller supplies verified host records and the live restore capability.
// A receipt in Responses input is only a position check, never a lookup key.
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { isDeepStrictEqual } from "node:util";
import type { AudioCall, AudioGroup, AudioView } from "../../core/media/types.ts";
import { clipLimits, planWindow, type WindowGroup } from "../../core/media/window.ts";
import { videoMarker, videoReference, type VideoGroup } from "./video-group.ts";
import { nativeVideoPositions } from "./video-native.ts";
import { scriptHeader } from "./tool-result.ts";

type Json = Record<string, any>;
export type MediaGroup = (AudioGroup & {kind?: "audio"}) | VideoGroup;
export type Binding = { call: AudioCall; group: MediaGroup; item: Json; output?: Json; recoverable?:()=>boolean };
export type Restore = (call: AudioCall, receipt: string) => { view: AudioView; data: Buffer }[];

const prefix = "data:audio/wav;base64,";
export const AUDIO_DECODED_LIMIT = 64 * 1024 ** 2;
const limit = AUDIO_DECODED_LIMIT;
const size = (value: unknown) => Buffer.byteLength(JSON.stringify(value));
const textPart = (text: string) => ({ type: "input_text", text });
const audioPart = (url: string) => ({ type: "input_audio", audio_url: prefix + url });
const record = (v: unknown): v is Json => !!v && typeof v === "object" && !Array.isArray(v);
const parts = (value: unknown): Json[] => typeof value === "string" ? [textPart(value)] :
  Array.isArray(value) ? value : [];

// Even an unknown extension field on the edited row can hold a lazy URL.
function replace(row: Json, key: "output" | "text", value: string | Json[]): Json {
  const fields = Object.getOwnPropertyDescriptors(row);
  fields[key] = { value, enumerable: true, writable: true, configurable: true };
  return Object.defineProperties({}, fields);
}

// Number the requested entries, including repeated intervals of one file.
// Do not copy untrusted filenames or private path components into labels.
function label(view: AudioView, i: number) {
  const seconds = (frame: number) => Number((frame / view.rate).toFixed(6));
  return `#${i + 1} revision ${view.revision} [${seconds(view.first)},${seconds(view.last)})s`;
}

function reference(group: AudioGroup) {
  return group.views.map(label).join(", ") + ". Replay by file and revision. " + group.receipt;
}

export function audioMarker(group: MediaGroup): string {
  if (group.kind === "video") return videoMarker(group);
  return "Reference only. No sound unless audio is attached. In request order (revision per file, starting at 1) " +
    reference(group);
}

// Report only a verified prior attachment. This does not mean the model
// understood it. Keep this shorter than the original marker for budgeting.
function priorAttachment(value: string | Json[], group: MediaGroup, expired = false) {
  const text = group.kind==="video" ?
    "Video attached here in an earlier completed request. "+(expired?"Expired. ":"")+videoReference(group) :
    "Audio attached here in an earlier completed request. " +
    (expired ? "Replay ticket expired. " : "Omitted only from this replay. ") + reference(group);
  return typeof value === "string" ? text : value.with(-1, replace(value.at(-1)!, "text", text));
}

// Scan once per input, including quotes in logs and metadata. Streaming image
// fields may be deferred getters. Neither read them nor stringify the history.
function inspect(input: Json[], bindings: Binding[]) {
  const counts = new Map<string, number>();
  for (const { group } of bindings) counts.set(group.receipt, counts.has(group.receipt) ? 2 : 0);
  const ids = new Set<string>(), repeated = new Set<string>();
  const positions = new Map<string, number[]>();
  const videoRows = nativeVideoPositions(input);
  let unknownMedia = videoRows.size>0, boundary = -1;
  function visit(v: unknown) {
    if (counts.size && typeof v === "string" && v.includes("CAM-")) {
      for (const [token] of v.matchAll(/CAM-(?:AUDIO|VIDEO)-[a-f0-9]{32}/g)) {
        if (counts.has(token)) counts.set(token, counts.get(token)! + 1);
      }
    } else if (Array.isArray(v)) {
      for (const p of v) visit(p);
    } else if (record(v)) {
      if (typeof v.type === "string" && /(?:^|_)(?:audio|video|file)$/.test(v.type)) unknownMedia = true;
      for (const key of Object.keys(v)) {
        if (key === "image_url" || key === "audio_url" || key === "video_url" ||
            (key === "result" && v.type === "image_generation_call")) continue;
        visit(v[key]);
      }
    }
  }
  for (const [at, item] of input.entries()) {
    if (!record(item)) throw Error("Invalid input");
    if (item.role === "user" || isCompactionItem(item)) boundary = at;
    if (item.id != null) {
      if (ids.has(item.id)) repeated.add(item.id);
      ids.add(item.id);
    }
    if (item.call_id != null) {
      const list = positions.get(item.call_id) ?? [];
      list.push(at);
      positions.set(item.call_id, list);
    }
    visit(item);
  }
  return { input, counts, repeated, positions, unknownMedia, boundary, videoRows };
}
type Index = ReturnType<typeof inspect>;

function valid(item: Json, call: AudioCall) {
  const info = item.internal_chat_message_metadata_passthrough;
  return item.call_id === call.call && item.role == null && (item.status == null || item.status === "completed") &&
    !item.error && !item.isError && !item.is_error && (info == null || record(info)) &&
    [item, info].every(p => !p || (["turn_id","turnId"].every(k => !(k in p) || p[k] === call.turn) &&
      ["thread_id","threadId","session_id","sessionId"].every(k => !(k in p) || p[k] === call.thread)));
}

// The only accepted extra Code Mode output is a completed command with
// empty stdout (e.g. FFmpeg). An asynchronous wait needs a separate proof.
function matches(output: Json[], marker: string) {
  if (!output.length || output.length > 3 || output.at(-1)?.text !== marker ||
      !output.every(p => p?.type === "input_text" && typeof p.text === "string")) return false;
  if (output.length === 1) return true;
  if (!scriptHeader.test(output[0].text)) return false;
  if (output.length === 2) return true;
  if (output[1].text.length > 1024 || /CAM-(AUDIO|VIDEO)-/.test(output[1].text)) return false;
  try {
    const info = JSON.parse(output[1].text);
    return record(info) && typeof info.chunk_id === "string" && !!info.chunk_id.trim() &&
      info.exit_code === 0 && info.output === "" && info.session_id == null && info.error == null;
  } catch { return false; }
}

function pair(index: Index, b: Binding) {
  const { call, group, item, output } = b;
  const at = index.positions.get(call.call);
  if (at?.length !== 2 || !output || index.counts.get(group.receipt) !== 1 ||
      (call.nested && call.nested !== call.call && index.positions.has(call.nested))) return false;
  const [start, end] = at;
  const exec = index.input[start], result = index.input[end];
  for (const p of [item, exec]) {
    if (!valid(p, call) || p.id !== call.item || index.repeated.has(p.id) ||
        p.type !== "custom_tool_call" || p.name !== "exec" || (p.namespace != null && p.namespace !== "functions") ||
        typeof p.input !== "string" || !p.input || p.input !== item.input) return false;
  }
  const marker = audioMarker(group);
  for (const p of [output, result]) {
    if (!valid(p, call) || p.type !== "custom_tool_call_output" ||
        (p.id != null && (!p.id || index.repeated.has(p.id))) || !matches(parts(p.output), marker)) return false;
  }
  if (output.id !== result.id) return false;
  const expected = parts(output.output), actual = parts(result.output);
  if (expected.length !== actual.length || actual.some((p, i) => p.text !== expected[i].text)) return false;
  for (let i = start + 1; i < end; i++) {
    if (index.input[i].role === "user" || isCompactionItem(index.input[i])) return false;
  }
  return true;
}

// Sort by the verified rollout, never by the order of nested MCP calls.
// Overlapping tool pairs cannot establish a complete ordered comparison.
function conflicts(index: Index, ordered: Binding[]) {
  const rejected = new Set<Binding>();
  let previous: Binding | undefined, end = -1;
  for (const b of ordered) {
    const at = index.positions.get(b.call.call);
    if (!at?.length) continue;
    if (previous && (at[0] <= end || b.call.cutoff === previous.call.cutoff)) {
      rejected.add(previous);
      rejected.add(b);
    }
    if (at.at(-1)! > end) {
      previous = b;
      end = at.at(-1)!;
    }
  }
  return rejected;
}

// Compute the JSON delta using only the changed text and new parts. Base64
// requires no JSON escapes. Do not allocate it before the entire group fits.
function price(value: string | Json[], group: AudioGroup) {
  const output = parts(value);
  const last = output.at(-1)!;
  const labels = group.views.map((v, i) => "Attached " + label(v, i) + (v.exact ? " WAV" : " WAV (repacked)"));
  let overhead = typeof value === "string" ? size([textPart("")]) - size("") : 0;
  overhead += size(labels[0]) - size(last.text) + labels.slice(1).reduce((n, s) => n + 1 + size(textPart(s)), 0);
  overhead += labels.length * (1 + size(audioPart("")));
  let minimum = overhead, decoded = 0;
  for (const v of group.views) {
    const frames = v.last - v.first;
    const bytes = v.renderedBytes ?? (v.exact ? v.bytes : 44 + frames * 2 * v.channels);
    minimum += 4 * Math.ceil(bytes / 3);
    // Local guard for both source PCM and a 24 kHz mono PCM16 rendition.
    decoded += Math.max(bytes, Math.ceil(frames * 24000 / v.rate) * 2);
  }
  return { output, last, labels, overhead, cost: Math.max(0, minimum), decoded };
}

function videoPrice(value: string | Json[], group: VideoGroup) {
  const last=parts(value).at(-1)!;
  const replaced=typeof value==="string"?size(value):size(textPart(last.text))+2;
  return {cost:Math.max(0,group.bytes-replaced),decoded:group.decoded};
}

function checked(b: Binding, restore: Restore) {
  const { call, group } = b;
  if (group.kind==="video") {
    if (!b.recoverable?.()) throw Error("Video snapshot unavailable");
    return [];
  }
  const restored = restore(call, group.receipt);
  if (restored.length !== group.views.length || restored.some(({ view, data }, i) =>
      view.part !== i || !isDeepStrictEqual(view, group.views[i]) || !Buffer.isBuffer(data) || !data.length ||
      (view.renderedBytes !== undefined && data.length !== view.renderedBytes))) throw Error("Invalid audio group");
  return restored;
}

function render(value: string | Json[], b: Binding, restore: Restore, available: number, remaining: number) {
  if(b.group.kind==="video"){
    const {cost,decoded}=videoPrice(value,b.group);
    if(cost>available||decoded>remaining)return "limit";
    const result=parts(value);
    const [first,...rest]=b.group.parts;
    if(!first)return "access";
    return {output:[...result.slice(0,-1),replace(result.at(-1)!,"text",first.text),...rest],bytes:cost,decoded};
  }
  const { output, last, labels, overhead, cost, decoded: expected } = price(value, b.group);
  if (!available || cost > available || expected > remaining) return "limit";
  const restored = checked(b, restore);
  let bytes = overhead;
  let decoded = 0;
  for (const {view, data} of restored) {
    bytes += 4 * Math.ceil(data.length / 3);
    decoded += Math.max(data.length, Math.ceil((view.last - view.first) * 24000 / view.rate) * 2);
  }
  if (bytes > available || decoded > remaining) return "limit";
  const next = output.slice(0, -1);
  for (const [i, { data }] of restored.entries()) {
    next.push(i ? textPart(labels[i]) : replace(last, "text", labels[i]), audioPart(data.toString("base64")));
  }
  return { output: next, bytes: Math.max(0, bytes), decoded };
}

const failures = {
  position: "Could not verify the original tool call and result.",
  access: "Could not verify project access or the saved snapshot.",
  expired: "Replay ticket expired.",
  limit: "Request limit reached. Try a shorter range.",
  media: "Existing media or files prevent attaching project clips in this request.",
};

// Only replace this action's own marker. Preserve logs, native media,
// unrelated history and any unknown fields even on an ambiguous result.
function unavailable(value: string | Json[], group: MediaGroup, reason: keyof typeof failures) {
  const text = (group.kind === "video" ? "Video" : "Audio") + " unavailable. " + failures[reason];
  const marker = audioMarker(group);
  const output = parts(value);
  const i = output.findIndex(p => p?.type === "input_text" && p.text === marker);
  if (i >= 0) {
    const next = typeof value === "string" ? text : output.with(i, replace(output[i], "text", text));
    return { output: next, bytes: Math.max(0, size(text) - size(marker)) };
  }
  if (typeof value === "string") return { output: value + "\n" + text, bytes: size("\n" + text) - size("") };
  if (Array.isArray(value)) return { output: [...output, textPart(text)], bytes: size(textPart(text)) + Number(output.length > 0) };
}

function misplaced(b: Binding, before: Index, after: Index, rejected: Set<Binding>) {
  const at = before.positions.get(b.call.call);
  return !at || at[0] <= before.boundary || rejected.has(b) || !pair(before, b) ||
    (before !== after && !pair(after, b));
}

type Price = Pick<WindowGroup, "cost" | "decoded" | "frames" | "pixels">;
export type AudioWindow = {
  policy: "batch" | "wide" | "keep"; since: number; recent: Price[];
  confirmed: Set<string>; exited: Set<string>;
};
export function emptyWindow(policy: AudioWindow["policy"] = "wide"): AudioWindow {
  return { policy, since: 0, recent: [], confirmed: new Set(), exited: new Set() };
}

function schedule(state: AudioWindow, groups: WindowGroup[], available: number, target: number) {
  const reserve = {
    cost: Math.max(0, ...state.recent.map(p => p.cost)),
    decoded: Math.max(0, ...state.recent.map(p => p.decoded)),
    frames: Math.max(0, ...state.recent.map(p => p.frames??0)),
    pixels: Math.max(0, ...state.recent.map(p => p.pixels??0)),
  };
  const choice = planWindow(groups, { policy: state.policy, since: state.since, available, target, decoded: limit, reserve });
  const arrivals = groups.filter(g => !g.confirmed);
  const next: AudioWindow = {
    policy: state.policy, since: choice.since,
    recent: state.recent.concat(arrivals.map(({ cost, decoded, frames, pixels }) => ({ cost, decoded, frames, pixels }))).slice(-3),
    confirmed: new Set([...state.confirmed, ...arrivals.map(g => g.id)]),
    exited: new Set([...state.exited, ...choice.exit]),
  };
  return { next, choice };
}

export function projectAudio(original: Json[], sent: Json[], bindings: Binding[], restore: Restore, available: number,
    state?: AudioWindow, target = available) {
  const result = { input: sent, groups: 0, clips: 0, bytes: 0, decoded: 0, frames: 0, pixels: 0, missing: bindings.length,
    omitted: 0, reason: "keep", unknownMedia: true, expires: Infinity, next: undefined as AudioWindow | undefined };
  // Discovery and delivery must agree even on the first request, before
  // there is a receipt. A failed inspection cannot enable a new lease.
  let before: Index, after: Index;
  try {
    before = inspect(original, bindings);
    after = original === sent ? before : inspect(sent, bindings);
  } catch { return result; }
  result.unknownMedia = before.unknownMedia || after.unknownMedia;
  if (!bindings.length) return result;
  const ordered = bindings.toSorted((a, b) => a.call.cutoff - b.call.cutoff);
  const rejected = conflicts(before, ordered).union(conflicts(after, ordered));
  let remaining = limit;
  available = Number.isSafeInteger(available) ? Math.max(0, available) : 0;
  const groups: WindowGroup[] = [];
  const rows: { b: Binding; pos: number; issue?: keyof typeof failures }[] = [];
  function omit(pos: number, group: MediaGroup) {
    if (result.input === sent) result.input = sent.slice();
    const row = sent[pos];
    result.input[pos] = replace(row, "output", priorAttachment(row.output, group));
    result.omitted++;
    result.missing--;
  }
  for (const b of ordered) {
    const at = after.positions.get(b.call.call);
    if (!at) continue;
    const slots = at.filter(i => sent[i].type === "custom_tool_call_output" && sent[i].role == null);
    if (slots.length !== 1) continue;
    const pos = slots[0], id = b.group.receipt;
    if (after.videoRows.has(pos) || before.positions.get(b.call.call)?.some(i=>before.videoRows.has(i))) continue;
    const issue = misplaced(b, before, after, rejected) ? "position" : result.unknownMedia ? "media" : undefined;
    if (!issue && state?.exited.has(id) && state.confirmed.has(id)) {
      // The original position stays stable even after ticket expiry.
      omit(pos, b.group);
      continue;
    }
    const error = issue ?? (b.group.expires > Date.now() ? undefined : "expired");
    rows.push({ b, pos, issue: error });
    if (state && !error) {
      const { cost, decoded } = b.group.kind==="video"?videoPrice(sent[pos].output,b.group):price(sent[pos].output,b.group);
      // A later action alone cannot prove an ordered comparison is over.
      const picture=b.group.kind==="video"?{frames:b.group.frames,pixels:b.group.pixels}:{};
      groups.push({ id, cost, decoded, ...picture, confirmed: state.confirmed.has(id), protected: b.group.views.length > 1 });
    }
  }
  const previousOmissions = result.omitted;
  const trial = state && schedule(state, groups, available, target);
  if (trial) {
    result.reason = trial.choice.reason;
    // If mandatory groups alone overflow, prioritize new listens over
    // repeats. Projection always writes into the original positions.
    if (!trial.choice.fits) rows.sort((a, b) =>
      Number(state!.confirmed.has(a.b.group.receipt)) - Number(state!.confirmed.has(b.b.group.receipt)) ||
      b.b.call.cutoff - a.b.call.cutoff);
  }
  for (const { b, pos, issue } of rows) {
    const row = sent[pos], group = b.group;
    if (result.input[pos] !== row) continue;
    const room = available - result.bytes;
    let outcome: keyof typeof failures | Exclude<ReturnType<typeof render>, string> = issue ?? "access";
    if (!issue) {
      try {
        if (trial?.choice.exit.includes(group.receipt)) {
          // A first omission requires a recoverable, verified snapshot.
          checked(b, restore);
          if (group.expires > Date.now()) {
            result.expires = Math.min(result.expires, group.expires);
            omit(pos, group);
            continue;
          }
          outcome = "expired";
        } else {
          outcome = group.kind==="video" && (group.frames+result.frames>clipLimits.frames ||
            group.pixels+result.pixels>clipLimits.pixels) ? "limit" : render(row.output, b, restore, room, remaining);
          if (!(group.expires > Date.now())) outcome = "expired";
        }
      } catch { outcome = "access"; }
    }
    const next = outcome === "expired" && state?.confirmed.has(group.receipt)
      ? { output: priorAttachment(row.output, group, true), bytes: 0 }
      : typeof outcome === "string" ? unavailable(row.output, group, outcome) : outcome;
    if (!next || next.bytes > room) continue;
    if (result.input === sent) result.input = sent.slice();
    result.input[pos] = replace(row, "output", next.output);
    result.bytes += next.bytes;
    if (typeof outcome !== "string") {
      result.expires = Math.min(result.expires, group.expires);
      result.groups++;
      if(group.kind==="video"){result.frames+=group.frames;result.pixels+=group.pixels;}
      result.clips += group.views.length;
      result.missing--;
      remaining -= outcome.decoded;
      result.decoded += outcome.decoded;
    }
  }
  // An expired ticket or unmatched old call is outside this plan. It
  // remains unavailable without vetoing unrelated successful deliveries.
  if (trial?.choice.fits && result.groups && result.groups + result.omitted - previousOmissions === groups.length)
    result.next = trial.next;
  return result;
}
