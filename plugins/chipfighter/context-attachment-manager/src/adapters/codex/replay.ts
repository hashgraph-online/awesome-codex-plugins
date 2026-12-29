// Additional omissions for a verified full replay. Transport state (response
// ids, connections, tool text and image bytes) never enters these receipts.
import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { KEEP_IN_TURN, recentImageCuts } from "../../core/session.ts";
import type { Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { groupOriginals } from "./ws-images.ts";
import { compactedImages } from "./recalled.ts";
import { replayItemBytes } from "./request-reader.ts";
import { verifiedImages, type IndexedImage, type ThreadIndex } from "./thread-index.ts";
import { commitHistory } from "./tool-logs.ts";

type Json = Record<string, any>;
type Group = { images: IndexedImage[]; token: string; eligible: boolean };
// Only cache destinations and pre-serialized hashes/positions cross the worker
// boundary. The transport can discard the entire request before confirmation.
type Append = { file: string; line: string };
export type ReplayReceipt = { images?: Append; history?: Append };
export type ReplayBudget = {
  dir: string; limit: number; group?: "ws" | "replay";
  // Hard HTTP bound, independent of the preferred replay target.
  ingressLimit?: number;
  // Fixed additions inserted after position-sensitive edits.
  reservedBytes?: number;
  // The bridge has the final serialized frame and can request an exact
  // fit if the unmodified request fits but labels push it over.
  confirmedOnly?: boolean;
  pressure?: ReturnType<ReplayPressure["open"]>;
  // A caller confirms only after the upstream accepted this request.
  stage: (confirm: () => void, receipt: ReplayReceipt) => void;
};
const digest = (values: unknown[]) => createHash("sha256").update(JSON.stringify(values)).digest("hex");

// A genuine upstream 413 is a size hint, never an acknowledgment. Keep a
// short-lived upper bound for this exact selection and live turn. A weak
// position is lost on reindex, replacement or eviction. No request, image,
// response id or transcript is retained. The client alone decides to retry.
type Rejected = {
  through:number; marker:number; position:WeakRef<Json>; limit:number; expires:number; strikes:number;
};
export class ReplayPressure {
  private failures = new Map<string,Rejected>();

  open() {
    const failures = this.failures;
    let pending: { key:string; next:Rejected; prior?:Rejected } | undefined;
    return {
      bind(index:ThreadIndex, turn:string, selection:Selection) {
        pending = undefined;
        const items = index.items, last = items?.at(-1);
        if (!items || !last) return;
        const key = digest([index.threadId,turn,selection]);
        const marker = index.requestTurn?.compactionThrough ?? 0;
        const old = failures.get(key);
        const active = old && old.expires > Date.now();
        if (active && (old.through > items.length || old.marker > marker)) return;
        const same = active && old.marker === marker &&
          old.through <= items.length && items[old.through-1] === old.position.deref() ? old : undefined;
        const retry = same?.through === items.length;
        pending = {key,prior:old,next:{through:items.length,marker,position:new WeakRef(last),
          limit:same?.limit ?? Infinity,expires:0,strikes:retry ? same!.strikes+1 : 1}};
        return same && {limit:same.limit,strikes:retry ? same.strikes : 0};
      },
      reject(bytes:number) {
        if (!pending || !Number.isSafeInteger(bytes) || bytes<=1) return;
        const {key,next,prior} = pending;
        pending = undefined;
        // A late or duplicate response cannot roll back a newer boundary.
        if (failures.get(key)!==prior) return;
        next.limit = Math.min(next.limit,bytes-1);
        next.expires = Date.now()+60_000;
        failures.delete(key);
        failures.set(key,next);
        if (failures.size>128) failures.delete(failures.keys().next().value!);
      },
    };
  }
}

// A rejection at this position sets the preferred target. Client metadata
// can grow even when the history is identical. The smallest verified HTTP
// replay must shrink the current request and respect its hard ceiling.
export function retryReplayLimit(budget: ReplayBudget, pressure?: { strikes:number }) {
  const hard = budget.ingressLimit;
  if (!pressure?.strikes || budget.group === "ws" || !hard || !Number.isSafeInteger(hard) || hard < 1) return budget.limit;
  return hard;
}

// Target the size of a managed WS input on either transport. A lower known
// upstream budget can be supplied separately from the raw client limit.
export const WS_INPUT_LIMIT = 32 * 1024 ** 2;
export function replayTarget() {
  const raw = process.env.CAM_CODEX_REPLAY_MIB?.trim() ?? "";
  return /^\d+$/.test(raw) && +raw >= 1 && +raw <= 512 ? +raw * 1024 ** 2 : WS_INPUT_LIMIT;
}

const call = (item: Json) => item.type === "function_call" || item.type === "custom_tool_call";
const output = (item: Json) => item.type === "function_call_output" || item.type === "custom_tool_call_output";
const failed = (item: Json) => item.isError || item.is_error || item.error ||
  (item.status != null && item.status !== "completed");
const mixed = (item: Json) => Array.isArray(item.output) && item.output.some((p:Json) =>
  !["input_image","output_image","input_text","output_text"].includes(p?.type));

// Only a complete sequence of recorded calls with their real result groups
// can authorize an exception. A pin, copy or mixed media locks the group.
function actions(index: ThreadIndex, input: Json[], refs: ImageRef[], pinned: Selection["pinned"],
  start: number, through: number, groups: Group[], turn = index.turns, source = index.images) {
  const items = index.items!;
  const recorded = items.slice(start, through).filter(i => call(i) || output(i));
  if (!recorded.length) return true;
  const sent = input.filter(i => call(i) || output(i)).slice(-recorded.length);
  if (recorded.length !== sent.length) return;
  const positions = new Map<Json, number>(input.map((item,i) => [item,i]));
  const wire = new Map<number, ImageRef[]>();
  const unique = new Set<string>();
  for (const ref of refs) {
    if (unique.has(ref.key)) return;
    unique.add(ref.key);
    const list = wire.get(ref.item) ?? [];
    list.push(ref);
    wire.set(ref.item, list);
  }
  const known = new Map<number, IndexedImage[]>();
  for (const image of source) if (image.item >= start && image.item < through) {
    const list = known.get(image.item) ?? [];
    list.push(image);
    known.set(image.item, list);
  }
  const open = new Map<string,string>(), used = new Set<string>();
  let current: IndexedImage[] = [], eligible = true, receiving = false, at = 0;
  let chain = "";
  for (let i = start; i < through; i++) {
    const item = items[i];
    if (!call(item) && !output(item)) continue;
    const actual = sent[at++], id = item.call_id;
    if (!id || typeof id !== "string" || actual.call_id !== id || actual.type !== item.type) return;
    // A failure can be attached to the call itself. A file or unsupported
    // result part must lock its parallel screenshots even on HTTP fallback.
    if (failed(item) || failed(actual)) eligible = false;
    if (call(item)) {
      if (receiving || used.has(id) || item.name !== actual.name) return;
      open.set(id, item.type + "_output");
      used.add(id);
      continue;
    }
    if (open.get(id) !== item.type) return;
    open.delete(id);
    receiving = true;
    const images = known.get(i) ?? [];
    const parts = wire.get(positions.get(actual)!) ?? [];
    const count = Array.isArray(actual.output) ? actual.output.filter((p: Json) =>
      p?.type === "input_image" || p?.type === "output_image").length : 0;
    if (count !== parts.length) return;
    const originals = parts.filter(ref => !index.copies.has(ref.key));
    if (originals.length !== images.length) return;
    if (parts.length !== images.length || mixed(item) || mixed(actual)) eligible = false;
    for (const [n, image] of images.entries()) {
      const ref = originals[n];
      if (ref.key !== image.key || ref.mime !== image.mime || ref.contentId !== image.contentId ||
          ref.part !== image.part || ref.base64Chars !== image.base64Chars || ref.kind !== image.kind) return;
      if (index.nativeVideoKeys?.has(image.key) || image.kind !== "tool" || image.source !== "tool" || image.turn !== turn ||
          !image.replaceable || !image.base64Chars || image.fetchedId || ref.fetchedId || pinned?.[image.key]) eligible = false;
      current.push(image);
    }
    if (open.size) continue;
    // A protected frame locks its entire action. It cannot by itself
    // advance the screenshot window and displace the latest still.
    if (current.some(im => im.kind === "tool" && im.turn === turn && !index.nativeVideoKeys?.has(im.key))) {
      chain = digest([chain, current.map(im => [im.item, im.key, im.id, im.mime, im.contentId])]);
      groups.push({ images: current, token: chain, eligible });
    }
    current = [];
    receiving = false;
    eligible = true;
  }
  // A later unmatched call does not erase a previously proved prefix.
  // Only a complete match can authorize any *new* omissions.
  return !open.size;
}

function receiptFile(folder: string, index: ThreadIndex, turn: string, selection: Selection) {
  return join(folder, digest([index.threadId, turn, selection.autoAt, selection.autoSince]) + ".jsonl");
}

// Append only compact hashes and the first omission cutoff. Concurrent or
// late completions cannot overwrite a longer prefix. A stale receipt cannot
// authorize a new group, a different turn or a replay preceding its trigger.
function receipts(file: string, groups: Group[], through: number, marker = 0) {
  const cuts = new Map<string,number>();
  try {
    if (statSync(file).size > 1024 ** 2) return cuts;
    const tokens = new Map(groups.map((g,i) => [g.token, i]));
    for (const line of readFileSync(file, "utf8").split("\n")) {
      if (!line) continue;
      try {
        const [at, anchor, keys, since = 0] = JSON.parse(line);
        if (!Number.isSafeInteger(since) || since < 0 || since > marker) continue;
        const end = tokens.get(anchor);
        if (!Number.isSafeInteger(at) || at <= 0 || at > through || end === undefined ||
            groups[end].images.at(-1)!.item >= at || !Array.isArray(keys)) continue;
        for (const key of keys) if ((tokens.get(key) ?? Infinity) < end)
          cuts.set(key, Math.min(at, cuts.get(key) ?? at));
      } catch { /* Ignore a truncated append. */ }
    }
  } catch { /* No trusted receipts. */ }
  return cuts;
}

// A final reply can contain a feature for a screenshot already retired on
// reconnect. Keep the earlier wording when that reply survives on the wire.
// This map must never feed image selection, admission credit or the panel.
export function earlierReplayNotes(index: ThreadIndex, selection: Selection, normal: ReadonlySet<string>, dir: string) {
  if (!index.items || !index.earlierTurns || !normal.size || selection.threadId !== index.threadId) return;
  const folder = join(dir,"replay");
  if (!existsSync(folder)) return;
  const byTurn = new Map<number,IndexedImage[]>();
  for (const im of index.images) if (im.turn && index.earlierTurns.has(im.turn)) {
    const list = byTurn.get(im.turn) ?? [];
    list.push(im);
    byTurn.set(im.turn,list);
  }
  const display = new Map<string, number>();
  for (const [turn,images] of byTurn) {
    const {id,start,end} = index.earlierTurns.get(turn)!;
    if (!images.some(im => im.item >= start && im.kind === "tool" && normal.has(im.key) && index.notes.has(im.id))) continue;
    const file = receiptFile(folder,index,id,selection);
    if (!existsSync(file)) continue;
    const source = index.items.slice(start,end);
    const groups: Group[] = [];
    actions(index,source,findImages(source),selection.pinned,start,end,groups,turn,images);
    const cuts = receipts(file,groups,end,index.requestTurn?.compactionThrough);
    for (const group of groups) {
      const at = cuts.get(group.token);
      if (at && group.eligible) for (const im of group.images) if (normal.has(im.key)) display.set(im.key,at);
    }
  }
  return display;
}

export function commitReplay({ images, history }: ReplayReceipt): void {
  // The reply has already been accepted. Do not interrupt its delivery if
  // the local cache is read-only. The next full request will re-price it.
  if (images) {
    try {
      mkdirSync(dirname(images.file), { recursive: true });
      appendFileSync(images.file, images.line, { mode: 0o600 });
    } catch { /* Cache unavailable. */ }
  }
  if (history) commitHistory(history);
}

export function stageReplay(budget: ReplayBudget, receipt: ReplayReceipt) {
  budget.stage(() => commitReplay(receipt), receipt);
}

export function replayBytes(json: Json, input: Json[], budget: ReplayBudget, stopAfter = Infinity) {
  let bytes = replayItemBytes({ ...json, input: [] }) + (budget.reservedBytes ?? 0);
  for (const [i, item] of input.entries()) {
    bytes += Number(i > 0) + replayItemBytes(item);
    if (bytes > stopAfter) break;
  }
  return bytes;
}

type Render = (cuts: ReadonlyMap<string, number>, limit:number) => { json: Json; report: Json };
function price(budget: ReplayBudget, render: Render, cuts: ReadonlyMap<string, number>) {
  const { json, report } = render(cuts, budget.limit);
  if (report.trialOversize) return Infinity;
  if (report.unknown || report.locked?.length) return null;
  let valid = true;
  if (budget.group) {
    const plan = groupOriginals(json.input, findImages(json.input), budget.group);
    if ("input" in plan) json.input = plan.input;
    else valid = false;
  }
  const bytes = replayBytes(json, json.input, budget, budget.limit);
  // A grouping conflict alone never authorizes retirement. An independently
  // oversize snapshot may still have a smaller, collision-free solution.
  return bytes > budget.limit ? Infinity : valid ? bytes : null;
}

// Log/copy cuts and emergency replay must agree on
// which automatic turn can make decisions about this history.
export type ReplayIndex=ThreadIndex & Required<Pick<ThreadIndex,"items"|"requestTurn">>;
export function replayTurn(index:ThreadIndex,turn:string,selection:Selection):index is ReplayIndex {
  return !!index.items && !index.requestAmbiguous && !index.readerDisabled && !!selection.auto &&
    index.turnNumbers.get(turn)===index.turns && selection.threadId===index.threadId &&
    !!index.requestTurn?.disabled && !index.requestTurn.disabled.some(id=>id.split("@")[0]==="codex-attachment-manager");
}

export function fitReplay(index: ThreadIndex, turn: string, selection: Selection, input: Json[], refs: ImageRef[],
  normal: Set<string>, budget: ReplayBudget, render: Render, folded?:ReadonlySet<string>) {
  const confirmed = new Map<string,number>();
  if (index.images.length < 2 || !replayTurn(index,turn,selection)) return confirmed;
  const folder = join(budget.dir, "replay");
  const file = receiptFile(folder,index,turn,selection);
  const pressure = budget.pressure?.bind(index,turn,selection);
  let fallbackLimit = retryReplayLimit(budget,pressure);
  if (pressure) budget = {...budget,limit:Math.min(budget.limit,pressure.limit),confirmedOnly:false};
  if (budget.confirmedOnly) {
    try { if (!statSync(file,{throwIfNoEntry:false})) return confirmed; }
    catch { return confirmed; }
  }
  const originals = verifiedImages(index);
  const available = (group: Group) => group.images.every(image => originals.available(image));
  // Only a matched compaction closes a segment. The original complete
  // calls and results, not the summary text, prove each archived group.
  let start = index.requestTurn.start;
  const archived: Group[] = [];
  let intact = true;
  for (const end of index.requestTurn.compactions ?? []) {
    const source = index.items.slice(start, end);
    if (!actions(index,source,findImages(source),selection.pinned,start,end,archived)) intact = false;
    start = end;
  }
  const through = index.items.length;
  const live: Group[] = [];
  const complete = actions(index,input,refs,selection.pinned,start,through,live);
  if (!archived.length && live.length < 2) return confirmed;
  const marker = index.requestTurn.compactionThrough;
  const previous = receipts(file, archived.concat(live), through, marker);
  const visible = new Map(refs.map(r => [r.key,r]));
  function restore(group: Group) {
    const at = previous.get(group.token);
    if (!group.eligible || !at || at <= group.images.at(-1)!.item) return;
    if (group.images.some(im => {
      const r = visible.get(im.key);
      return r && (r.contentId !== im.contentId || r.mime !== im.mime);
    })) return;
    if (!group.images.every(im => normal.has(im.key)) && !available(group)) return;
    for (const im of group.images) confirmed.set(im.key,at);
  }
  for (const group of archived) restore(group);
  for (const group of live.slice(0,-1)) restore(group);
  if (!complete || budget.confirmedOnly || !Number.isSafeInteger(budget.limit) || budget.limit <= 0) return confirmed;

  // A later complete screenshot action proves the older result is no
  // longer the first delivery. Never touch the current action or a copy
  // requested by the agent. Confirmed IDs stay out even if capacity grew.
  const omitted = new Set([...normal,...confirmed.keys()]);
  const recalled = new Set([...index.copies.values()].filter(c => c.turn === index.turns && c.compacted&&!folded?.has(c.key)).map(c => c.of));
  const restored = index.compaction ? compactedImages(index,index.turns,true,refs,[],omitted,folded).resend : [];
  const movable = (g: Group) => g.eligible && g.images.every(im => !omitted.has(im.key) && !recalled.has(im.id));
  const verified = new Map<Group,boolean>();
  function recoverable(g: Group) {
    if (!verified.has(g)) verified.set(g,available(g));
    return verified.get(g)!;
  }
  const size = (groups: Group[]) => groups.reduce((n,g) => n + g.images.reduce((sum,im) => sum + im.base64Chars,0),0);
  let priced = false;
  let smallest: (() => Map<string,number> | undefined) | undefined;
  function solve(groups: Group[]) {
    if (groups.length < 2) return;
    const old = groups.slice(0,-KEEP_IN_TURN).filter(movable);
    const window = groups.slice(-KEEP_IN_TURN);
    const recent = window.slice(0,-1).filter(movable);
    if (!old.length && !recent.length) return;
    const variable = new Set([...old,...recent].flatMap(g => g.images.map(im => im.key)));
    const required = refs.reduce((n,r) => {
      const copy = index.copies.get(r.key);
      return n + (omitted.has(r.key) || variable.has(r.key) || folded?.has(r.key) || (copy && copy.turn !== index.turns) ? 0 : r.base64Chars);
    },budget.reservedBytes ?? 0) + restored.reduce((n,r) => n + (variable.has(r.key) ? 0 : r.base64Chars),0);
    if (required >= fallbackLimit) return;
    if (!priced) {
      const current = price({...budget,limit:fallbackLimit},render,confirmed);
      if (current === null || current <= budget.limit) return confirmed;
      // The fallback must still shrink a request the client already shortened.
      fallbackLimit = Math.min(fallbackLimit,current-1);
      priced = true;
    }
    const older: Group[] = [];
    const minRecent = required + size(recent);
    // An HTTP error advertises no reliable decoded limit. After a second
    // refusal halve the space above the mandatory inline bytes. A third
    // refusal at the same position uses the smallest recoverable set.
    const target = pressure?.strikes === 2 ?
      {...budget,limit:required+Math.floor((budget.limit-required)/2)} : budget;
    function attempt(drop: Group[], bound=target) {
      const trial = new Map(confirmed);
      for (const g of drop) for (const im of g.images) trial.set(im.key,through);
      const bytes = price(bound,render,trial);
      if (bytes === null || bytes > bound.limit) return;
      // A compaction can have the very same response-item count as the
      // preceding request. Never apply its decision to a pre-marker retry.
      const line = JSON.stringify([through,groups.at(-1)!.token,drop.map(g => g.token),...(marker ? [marker] : [])]) + "\n";
      stageReplay(budget, { images: { file, line } });
      return trial;
    }
    function minimum(bound:ReplayBudget) {
      const all = [...old,...recent].filter(recoverable);
      if (all.length) return attempt(all,bound);
    }
    if (pressure) {
      // The smallest body itself may already have been rejected. If
      // nothing fits the learned hint, try the smallest verified candidate
      // under the HTTP ceiling.
      smallest = () => minimum({...budget,limit:fallbackLimit});
      if (pressure.strikes >= 3 || required >= budget.limit) return;
    }
    // Retain the established five-group behaviour whenever that can work.
    // Skip infeasible renders by counting required inline bytes alone.
    let left = size(old);
    for (const group of old) {
      if (!recoverable(group)) continue;
      older.push(group);
      left -= size([group]);
      if (minRecent + left >= target.limit) continue;
      const accepted = attempt(older);
      if (accepted) return accepted;
    }
    for (const drop of recentImageCuts(window, recent, index.notes, omitted)) {
      if (minRecent + left - size(drop) >= target.limit) continue;
      if (!drop.every(recoverable)) continue;
      const accepted = attempt(older.concat(drop));
      if (accepted) return accepted;
    }
    if (target !== budget) return minimum(budget);
  }
  // Preserve the already accepted manifest whenever the live segment
  // alone can absorb the pressure. Only consider absent originals that
  // CAM itself would have restored from this turn after compaction.
  const ordinary = solve(live);
  if (ordinary) return ordinary;
  if (intact && archived.length && restored.length && marker) {
    const resend = new Set(restored.map(i=>i.key));
    const prior = archived.map(g => ({...g,eligible:g.eligible && g.images.every(im =>
      im.compacted && !visible.has(im.key) && resend.has(im.key))}));
    const combined = solve(prior.concat(live));
    if (combined) return combined;
  }
  return smallest?.() ?? confirmed;
}
