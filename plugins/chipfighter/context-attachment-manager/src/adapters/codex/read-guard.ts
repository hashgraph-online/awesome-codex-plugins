// Only model reads with a verified outer invocation participate. A Code
// Mode call can return several clips, omit the labels, or discard the
// result entirely. Match the recorded output before counting a delivery.
import { createHash } from "node:crypto";
import { knownImageDigest } from "../../core/images.ts";
import type { Selection } from "../../core/selection.ts";
import { READ_HISTORY, readLoop } from "../../core/read-loop.ts";
import { historyScope } from "./history-readers.ts";
import { scriptHeader } from "./tool-result.ts";
import { verifiedAudioParts, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string, any>;
type Step = { request: string; key: string; parts: string[]; stopped: boolean };
type Batch = { program: string; keys: string[]; signature: string };
type Action = { program: string; steps: Step[]; blocked?: Batch[]; truncated?: boolean };
const digest = (value: string) => createHash("sha256").update(value).digest("hex");
const hash = (...values: unknown[]) => digest(JSON.stringify(values));
const media = (type: string, mime: string, data: string) => hash(type, mime, digest(data));
const complete = (v: Json) => (v.status == null || v.status === "completed") && !v.error && !v.is_error && !v.isError;
const text = (value: string) => "t" + digest(value);
const received = new WeakMap<Json, string[]>();

// No paths, media, source code or arbitrary tool text in the ledger.
// Eviction/restart loses only the optimization, never permission to read.
const scopes = new Map<string, Map<string, Action>>();
const actionKey = (item: Json, position: number) =>
  hash(position, item.type, item.id, item.call_id, item.name, item.namespace, item.input, item.arguments);

function outputProof(item: Json) {
  const cached = received.get(item);
  if (cached) return cached;
  const parts = typeof item.output === "string" ? [{ type: "input_text", text: item.output }] : item.output;
  if (!Array.isArray(parts) || parts.length > 128) return;
  // The transcript exposes large URLs through per-field getters. Resolve
  // a whole audio row once and use the image digests from indexing.
  const clips = parts.some(p => p?.type === "input_audio") ? verifiedAudioParts(item) : undefined;
  const got: string[] = [];
  for (const [i, p] of parts.entries()) {
    if (p?.type === "input_text" && typeof p.text === "string") {
      if (!i && scriptHeader.test(p.text)) continue;
      got.push(text(p.text));
    } else if (p?.type === "input_image") {
      const image = knownImageDigest(p);
      if (!image?.mime) return;
      got.push(hash("image", image.mime, image.contentId));
    } else if (p?.type === "input_audio") {
      const url = clips?.get(i);
      const prefix = url && /^data:(audio\/[\w.+-]+);base64,/i.exec(url);
      if (!prefix) return;
      got.push(media("audio", prefix[1], url.slice(prefix[0].length)));
    } else return;
  }
  received.set(item, got);
  return got;
}

function matches(action: Action, output: Json) {
  if (!action.steps.length || action.truncated) return false;
  const got = outputProof(output);
  if (!got?.length) return false;
  const sent = action.steps.flatMap(step => step.parts);
  const same = (list: string[]) => list.length === got.length && list.every((part, i) => part === got[i]);
  // A wrapper may forward only the ordered media. A partial result or an
  // unrelated extra observation must not count as a completed batch.
  return same(sent) || same(action.steps.flatMap(step => step.parts.some(part => !part.startsWith("t"))
    ? step.parts.filter(part => !part.startsWith("t")) : step.parts));
}

// A full replay of a verified earlier CAM result can acquire a new AUD
// occurrence ID. Follow its original request only if there is exactly one
// possible source. Equal samples alone cannot identify a range of silence.
function originalKey(actions: Map<string, Action>, items: Json[], row: number, part: string) {
  const out = items[row], call = items[row - 1];
  if (!call?.call_id || out?.call_id !== call.call_id || call.type + "_output" !== out.type ||
      !complete(call) || !complete(out)) return;
  const action = actions.get(actionKey(call, row - 1));
  if (!action || !matches(action, out)) return;
  const keys = new Set(action.steps.filter(s => !s.stopped && s.parts.length === 1 && s.parts[0] === part).map(s => s.key));
  if (keys.size === 1) return keys.values().next().value;
}

function recent(actions: Map<string, Action>, items: Json[], start: number) {
  const batches: Batch[] = [];
  for (let i = items.length - 1; i > start && batches.length < READ_HISTORY; i--) {
    const out = items[i];
    if (out.type === "reasoning") continue;
    const call = items[--i];
    if (!call?.call_id || call.call_id !== out.call_id || call.type + "_output" !== out.type ||
        !complete(call) || !complete(out)) break;
    const action = actions.get(actionKey(call, i));
    if (!action || !matches(action, out)) break;
    if (!batches.length && action.blocked && action.steps.every(step => step.stopped))
      return { blocked: action.blocked, batches };
    if (action.steps.some(step => step.stopped)) break;
    const keys = action.steps.map(step => step.key);
    batches.unshift({ keys, signature: hash(keys), program: action.program });
  }
  return { batches };
}

// The first inner call alone cannot tell us whether another clip will
// follow. For a prior comparison require the same wrapper, then match each
// requested member in order. A changed query or a new member stays usable.
function blockedGroup(actions: Map<string, Action>, items: Json[], start: number, program: string, first: string) {
  const { batches, blocked } = recent(actions, items, start);
  const prior = (blocked ?? batches).findLast(b => b.program === program && b.keys[0] === first);
  if (!prior) return;
  if (blocked) return blocked;
  const count = readLoop(batches.map(b => b.signature), prior.signature);
  return count ? batches.slice(-count) : undefined;
}

export function repeatedRead(index: Pick<ThreadIndex, "fetch" | "items">, selection: Selection, sessions: string, nested: string,
    query: unknown, content: Json[], status: string, source?: number) {
  const { fetch, items } = index;
  if (!fetch || !items || !selection.auto || !nested || !content.length ||
      content.length > 128 || !complete(fetch.item)) return false;
  const { item, start, turn } = fetch;
  const scope = hash(sessions, historyScope(selection), turn, start);
  const actions = scopes.get(scope) ?? new Map<string, Action>();
  scopes.delete(scope);
  if (scopes.size >= 64) scopes.delete(scopes.keys().next().value!);
  scopes.set(scope, actions);
  const id = actionKey(item, items.length);
  const parts = content.map(p => p.type === "text" ? text(p.text) : media(p.type, p.mimeType, p.data));
  const alias = source !== undefined && source > start && parts.length === 1
    ? originalKey(actions, items, source, parts[0]) : undefined;
  const key = alias ?? hash(query, parts), request = hash(nested, key);
  let action = actions.get(id);
  if (!action) {
    // A wrapper that reads just one explicit audio ID can spell a new
    // alias. Preserve every other part of its source, including other IDs.
    const code = item.input;
    const single = source !== undefined && typeof code === "string" &&
      code.match(/AUD-\d+-\d+-[a-f0-9]{24}/g)?.length === 1;
    const program = item.type === "custom_tool_call"
      ? hash(item.name, single ? code.replace(/AUD-\d+-\d+-[a-f0-9]{24}/, "AUD") : code) : hash(item.name);
    const blocked = blockedGroup(actions, items, start, program, key);
    action = { program, steps: [], blocked };
    if (actions.size >= 16) actions.delete(actions.keys().next().value!);
    actions.set(id, action);
  }
  const retry = action.steps.find(s => s.request === request);
  if (retry) return retry.stopped;
  const previous = action.steps.map(s => s.key);
  // One exec can deliberately inspect the same clip several times. Only
  // apply a separate, higher limit to a loop inside that single script.
  const stopped = !action.truncated && !!action.blocked?.some(batch => batch.program === action.program &&
    batch.keys[previous.length] === key && previous.every((prior, i) => prior === batch.keys[i])) ||
    (previous.length >= READ_HISTORY && !!readLoop(previous, key));
  action.steps.push({ request, key, parts: stopped ? [text(status)] : parts, stopped });
  let weight = action.steps.reduce((n, s) => n + s.parts.length, 0);
  while (weight > 128 || action.steps.length > 64) {
    weight -= action.steps.shift()!.parts.length;
    action.truncated = true;
  }
  return stopped;
}
