// A prefix is scoped to exactly one WsTurn. Its counters describe bytes
// still present upstream, independent of the HTTP replay window. No media,
// request bodies, transcripts or model outputs are kept here.
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { createHash } from "node:crypto";
import { clipLimits } from "../../core/media/window.ts";
import { AUDIO_DECODED_LIMIT, projectAudio, type AudioWindow, type Binding, type Restore } from "./media-wire.ts";

type Json = Record<string, any>;
export type AudioPrefix = {
  attempt: symbol; settings: string; digest: string; cutoff: number; issued: number; namespace: boolean;
  groups: number; clips: number; decoded: number; actions: number;
  frames?: number; pixels?: number; videoBytes?: number;
  call?: string;
};
export type WsAudioEdit = {
  raw: Buffer; counts: Record<string, number>; next: AudioPrefix;
  commit(): boolean; complete(): boolean;
};
export type WsAudio = (turn: string, original: Json, sent: Json, budget: number,
  delta: boolean, previous?: AudioPrefix) => Promise<WsAudioEdit | false | undefined>;

const hash = (value: unknown) => createHash("sha256").update(JSON.stringify(value)).digest("hex");
export function callProof(item: Json) {
  if (item?.type !== "custom_tool_call" || item.name !== "exec" || typeof item.call_id !== "string" ||
      !item.call_id || typeof item.id !== "string" || !item.id ||
      (item.namespace != null && item.namespace !== "functions") || typeof item.input !== "string" ||
      (item.status != null && item.status !== "completed") || item.error || item.is_error || item.isError) return;
  return hash([item.type, item.name, item.call_id, item.id, item.input]);
}

export function wsProjection(original: Json, sent: Json, budget: number, prior: AudioPrefix | undefined,
    bindings: Binding[], window: AudioWindow, restore: Restore, hint: Json) {
  const settings = hash([original.model, original.instructions, original.tools, original.tool_choice,
    original.parallel_tool_calls, original.reasoning, original.prompt_cache_key, original.store]);
  if (prior && (settings !== prior.settings || prior.actions >= 512)) return;
  if (!prior) {
    if (original.input.some(isCompactionItem)) return;
    const at = sent.input.findLastIndex((p: Json) => p.role === "user");
    if (at < 0) return;
    sent = { ...sent, input: sent.input.toSpliced(at, 0, hint) };
  }

  // An incremental frame omits the exec. Recreate only its verified slot
  // for pair validation; it must match the previous *server* output too.
  let before = original.input, after = sent.input;
  const fresh = prior ? bindings.slice(prior.issued) : bindings;
  if (prior) {
    if (prior.issued > bindings.length || fresh.length > 1 || bindings.some((b, i) =>
        (i < prior.issued) !== (b.call.cutoff <= prior.cutoff))) return;
    if (!fresh.length && /CAM-(AUDIO|VIDEO)-/.test(JSON.stringify(before))) return;
    if (fresh.length) {
      const b = fresh[0];
      if (!prior.call || prior.call !== callProof(b.item) ||
          before.filter((p: Json) => p.type?.endsWith("_output")).length !== 1) return;
      before = [b.item, ...before];
      after = [b.item, ...after];
    }
  }
  const available = budget - Buffer.byteLength(JSON.stringify(sent));
  if (available < 0) return;
  const out = projectAudio(before, after, fresh, restore, available, window);
  if (out.unknownMedia || out.missing || (prior && out.omitted) || (out.groups && !out.next)) return;
  const decoded = (prior?.decoded ?? 0) + out.decoded;
  const frames=(prior?.frames??0)+out.frames, pixels=(prior?.pixels??0)+out.pixels;
  const videoBytes=(prior?.videoBytes??0)+fresh.reduce((n,b)=>n+
    (b.group.kind==="video"&&!out.next?.exited.has(b.group.receipt)?b.group.bytes:0),0);
  // Leave room for one more complete group before the local lease cache
  // fills. A full client retry can then retire eligible older positions.
  if (decoded > AUDIO_DECODED_LIMIT || frames>clipLimits.frames || pixels>clipLimits.pixels ||
      videoBytes>64*1024**2) return;
  const input = prior && fresh.length ? out.input.slice(1) : out.input;
  const raw = Buffer.from(JSON.stringify({ ...sent, input }));
  if (raw.length > budget) return;
  const groups = (prior?.groups ?? 0) + out.groups;
  const clips = (prior?.clips ?? 0) + out.clips;
  return { raw, settings, groups, clips, decoded, frames, pixels, videoBytes, expires: out.expires, window: out.next,
    counts: { groups: out.groups, clips: out.clips, bytes: out.bytes, omitted: out.omitted,
      inherited: prior?.clips ?? 0, resident: clips, decoded, frames: out.frames, residentFrames: frames, pixels } };
}
