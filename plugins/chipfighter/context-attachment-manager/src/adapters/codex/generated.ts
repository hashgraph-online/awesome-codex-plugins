// Match generated images against one verified request prefix. The host's
// checkpoint policy and the opt-in saved-image policy share this trace.
import type { ThreadIndex, IndexedImage } from "./thread-index.ts";
import { verifiedImages } from "./thread-index.ts";
import { isUserThread } from "./binding.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";

type Json = Record<string, any>;
export type Access = {
  threadId: string;
  turnId: string;
  available: boolean;
  checkingCompaction: boolean;
  interval: 32 | 64;
  anchor: "before" | "after";
};
export type Retirement = {
  // A feature/correction recorded after this index position must not move an old placeholder.
  cutoffs: Map<string, number>;
  // In retirement order. A duplicate with a pinned twin needs no instruction.
  anchors: Map<string, { at: number; previousEnd: number }>;
  restoredBatch?: boolean;
};
export type GenerationGroup = {
  step: number; end: number; outputs: number[]; visual: boolean;
  images: IndexedImage[]; uses: number[]; retired?: boolean; deferred?: boolean;
};

const call = (v: Json) => v?.type === "function_call" || v?.type === "custom_tool_call";
const result = (v: Json) => v?.type === "function_call_output" || v?.type === "custom_tool_call_output";
const imageCount = (v: Json) => Array.isArray(v?.output) ? v.output.reduce((n: number, part: Json) =>
  n + Number(part?.type === "input_image" || part?.type === "output_image"), 0) : 0;

// Recognise literal JS object arguments as well as JSON. Replace quoted values
// as atoms before testing the structure. Never run code, read a prompt as code,
// or allow interpolation, expressions, spreads or computed properties.
function literalArgs(source: string): boolean {
  let skeleton = "";
  for (let i = 0; i < source.length; i++) {
    const ch = source[i];
    if (ch !== '"' && ch !== "'") { skeleton += ch; continue; }
    while (++i < source.length && source[i] !== ch) {
      if (source[i] === "\\") i++;
      else if (source[i] === "\n" || source[i] === "\r") return false;
    }
    if (i >= source.length) return false;
    skeleton += '""';
  }
  const json = skeleton.replace(/([{,]\s*)([a-zA-Z_$][\w$]*)\s*:/g, '$1"$2":').replace(/,\s*([}\]])/g, "$1");
  try { JSON.parse(json); return true; } catch { return false; }
}

// A filename hint in output text does not establish provenance. Accept only a
// direct generation tool, or one direct code-mode display of a generator result.
// An arbitrary JS program can mix unrelated images even when its name looks right.
export function pureGeneration(call: Json): boolean {
  if (call.status && call.status !== "completed") return false;
  if (call.type === "function_call") {
    return ["image_gen__imagegen", "imagegen"].includes(call.name) && !call.namespace;
  }
  if (call.name !== "exec" || (call.namespace && call.namespace !== "functions") || typeof call.input !== "string") return false;
  if (call.input.length > 65536) return false;
  const direct = /^\s*generatedImage\s*\(\s*await\s+tools\.image_gen__imagegen\s*\((\s*\{[\s\S]*\}\s*)\)\s*\)\s*;?\s*$/.exec(call.input);
  if (direct) return literalArgs(direct[1]);
  const assigned = /^\s*const\s+([a-zA-Z_$][\w$]*)\s*=\s*await\s+tools\.image_gen__imagegen\s*\((\s*\{[\s\S]*\}\s*)\)\s*;\s*generatedImage\s*\(\s*\1\s*\)\s*;?\s*$/.exec(call.input);
  return !!assigned && !["tools", "generatedImage"].includes(assigned[1]) && literalArgs(assigned[2]);
}

const fetchNames = ["cam_view_image", "mcp__codex_attachment_manager__cam_view_image"];
export function canFetch(json: Json): boolean {
  const choice = json.tool_choice;
  if (choice != null && choice !== "auto") return false;
  const explicit = Array.isArray(json.tools) ? json.tools : [];
  if (explicit.some((t: Json) => t?.type === "function" && fetchNames.includes(t.name) && !t.namespace)) return true;
  // Each additional_tools item can replace the definitions in the preceding one.
  const added = json.input.findLast((v: Json) => v?.type === "additional_tools")?.tools;
  const exec = (t: Json) => t?.type === "custom" && t.name === "exec";
  return Array.isArray(added) && added.some((t: Json) => exec(t) ||
    (t?.type === "namespace" && t.name === "functions" && Array.isArray(t.tools) && t.tools.some(exec)));
}

// Parallel calls share a step and are accepted only as a complete, contiguous set.
// The rollout and the request must agree on the call, the output and all its images.
export function generationTrace(index: ThreadIndex, input: Json[], current: number | null, start: number,
  accepts?: (saved: Json, wire: Json) => boolean): { batches: GenerationGroup[]; outside: number[] } | null {
  const items = index.items!;
  const boundary = index.compaction?.before ?? 0;
  const positions = new Map<string, number>();
  for (const [p, item] of input.entries()) {
    if (!call(item) && !result(item)) continue;
    const key = item.type + ":" + item.call_id;
    if (positions.has(key)) return null;
    positions.set(key, p);
  }
  const seen = new Set<string>();
  const refs = new Map<number, ImageRef[]>();
  for (const ref of findImages(input)) {
    if (seen.has(ref.key)) return null;
    seen.add(ref.key);
    const list = refs.get(ref.item) ?? [];
    list.push(ref);
    refs.set(ref.item, list);
  }
  const byItem = new Map<number, ImageRef[]>();
  for (const ref of findImages(items)) {
    if (ref.item < start) continue;
    const list = byItem.get(ref.item) ?? [];
    list.push(ref);
    byItem.set(ref.item, list);
  }
  const batches: GenerationGroup[] = [];
  const outside: number[] = [];
  const sources = new Map<string, GenerationGroup>();
  const versions = new Map<string, Set<GenerationGroup>>();
  const used = new Set<string>();
  let through = -1;
  for (let i = start; i < items.length;) {
    if (!call(items[i])) {
      if (result(items[i])) return null;
      // An upload after a checkpoint cannot change that checkpoint retroactively.
      if (byItem.has(i)) outside.push(i);
      i++;
      continue;
    }
    const first = i;
    const calls = new Map<string, Json>();
    let eligible = true;
    let lastPos = -1;
    const locate = (p: number) => {
      if (p < boundary) return true;
      const item = items[p];
      const at = positions.get(item.type + ":" + item.call_id);
      if (at === undefined || (lastPos >= 0 && at !== lastPos + 1)) return false;
      if (accepts) {
        if (at <= through) return false;
        through = at;
        if (!accepts(item, input[at])) eligible = false;
      }
      if (input[at].isError || (input[at].status && input[at].status !== "completed")) eligible = false;
      if (call(item) && (input[at].name !== item.name || input[at].namespace !== item.namespace ||
        input[at].input !== item.input || input[at].arguments !== item.arguments)) return false;
      lastPos = at;
      return true;
    };
    while (call(items[i])) {
      const c = items[i];
      if (!c.call_id || used.has(c.call_id) || !locate(i++)) return null;
      used.add(c.call_id);
      calls.set(c.call_id, c);
    }
    const g: GenerationGroup = { end: i, step: batches.length + 1, outputs: [], visual: false, images: [], uses: [] };
    while (result(items[i])) {
      const out = items[i], c = calls.get(out.call_id);
      if (!c || out.type !== c.type + "_output" || !locate(i)) return null;
      calls.delete(out.call_id);
      if (i >= boundary) g.outputs.push(lastPos);
      const got = byItem.get(i) ?? [];
      const sent = i >= boundary ? refs.get(lastPos) ?? [] : [];
      if (i >= boundary && (sent.length !== got.length || sent.some((r, j) =>
        r.key !== got[j].key || r.mime !== got[j].mime || r.contentId !== got[j].contentId))) return null;
      const count = imageCount(out);
      if (i >= boundary && imageCount(input[lastPos]) !== count) eligible = false;
      if (count || got.length || /view_image|imagegen|image_gen/.test(String(c.input ?? c.name))) g.visual = true;
      // An alternate policy has already validated both the call and its
      // result in locate(), including the original, unmodified source.
      if (out.isError || (out.status && out.status !== "completed") || count !== got.length ||
          (count && !accepts && !pureGeneration(c))) eligible = false;
      const located = new Set<string>();
      for (const r of got) {
        const copy = index.copies.get(r.key);
        const image = index.byKey.get(r.key);
        const src = copy && sources.get(copy.of);
        if (src) {
          src.uses.push(g.step);
          located.add(copy!.of);
        } else if (r.kind === "view" || copy) {
          for (const source of versions.get(image?.pixelSha256 ?? r.contentId) ?? []) {
            source.uses.push(g.step);
            for (const candidate of source.images) located.add(candidate.id);
          }
        }
        if (!image || image.item !== i || image.turn == null || (current != null && image.turn !== current) || image.kind !== "generated" ||
            image.contentId !== r.contentId || !image.replaceable || !image.base64Chars || !image.width || !image.height ||
            (i < boundary && (!image.compacted || seen.has(image.key)))) eligible = false;
        else g.images.push(image);
      }
      // A partial result does not prove that all requested images were found.
      // Computed id lists and aliases cannot safely rule out any earlier group.
      if (/cam_view_image/.test(String(c.input ?? c.name))) {
        const ids = String(c.input ?? c.arguments ?? "").match(/IMG-\d{3,}/g);
        if (!ids || ids.some(id => !located.has(id))) {
          for (const source of new Set(sources.values())) source.uses.push(g.step);
        }
      }
      i++;
    }
    if (calls.size || (first < boundary && i > boundary)) return null;
    g.end = i;
    if (!eligible) g.images = [];
    for (const image of g.images) {
      sources.set(image.id, g);
      const version = image.pixelSha256 ?? image.contentId;
      if (!versions.has(version)) versions.set(version, new Set());
      versions.get(version)!.add(g);
    }
    batches.push(g);
  }
  return { batches, outside };
}

export function generatedOmissions(index: ThreadIndex, meta: Json | null, json: Json, current: number,
  pinned: Record<string, unknown>, access: Access): Retirement {
  const plan: Retirement = { cutoffs: new Map(), anchors: new Map() };
  const { requestTurn: turn, items } = index;
  if (!access.available || index.requestAmbiguous || !items || !turn?.disabled ||
      turn.disabled.some(id => id.split("@")[0] === "codex-attachment-manager") ||
      access.threadId !== index.threadId || index.turnNumbers.get(access.turnId) !== current ||
      meta?.id !== index.threadId || !["cli", "vscode"].includes(meta.source) || !isUserThread(meta) ||
      !canFetch(json)) return plan;
  plan.restoredBatch = index.images.some(im => im.compacted && im.turn === current && im.kind === "generated");
  const trace = generationTrace(index, json.input, current, turn.start);
  if (!trace) return plan;
  const { batches, outside } = trace;
  const boundaries = turn.compactions ?? (index.compaction ? [index.compaction.before] : []);
  const w = access.interval, limit = w * 2 * 1024 ** 2;
  // No new wave on the compaction request itself. The most recent completed
  // compaction freezes all pre-boundary choices before any later tool activity.
  const unlocked = batches.length - Number(access.checkingCompaction);
  const checked = new Map<GenerationGroup, boolean>();
  const originals = verifiedImages(index);
  const readable = (g: GenerationGroup) => {
    if (!checked.has(g)) checked.set(g, g.images.every(originals.available));
    return checked.get(g)!;
  };
  const retire = (g: GenerationGroup, cutoff: number, t: number) => {
    for (const im of g.images) if (!Object.hasOwn(pinned, im.key)) plan.cutoffs.set(im.key, cutoff);
    g.retired = true;
    if (g.outputs.length) {
      let at = g.outputs.at(-1)! + 1;
      if (access.anchor === "before") {
        at = g.outputs[0] - g.outputs.length;
        while (at > 0 && json.input[at - 1]?.type === "reasoning") at--;
      }
      const previousEnd = (batches[t - 2]?.outputs.at(-1) ?? -1) + 1;
      for (const im of g.images) if (plan.cutoffs.has(im.key)) plan.anchors.set(im.key, { at, previousEnd });
    }
  };
  let frozen = 0;
  function check(t: number, boundary?: number) {
    const compact = boundary !== undefined;
    const end = boundary ?? batches[t - 1].end;
    const active = batches.slice(t - 8, t).some(g => g.visual) ||
      outside.some(item => item >= batches[t - 9].end && item < end);
    if (compact && active) return;
    const lastUse = (g: GenerationGroup) => g.uses.findLast(step => step <= t) ?? g.step;
    let eligible = batches.filter(g => !g.retired && lastUse(g) <= t - 16 && g.images.some(im => !Object.hasOwn(pinned, im.key)) &&
      g.step > frozen);
    const score = () => eligible.reduce((sum, g) => sum + g.images.reduce((n, im) =>
      n + (Object.hasOwn(pinned, im.key) ? 0 : im.base64Chars * (t - lastUse(g))), 0), 0);
    if (!compact && score() < limit) return;
    eligible = eligible.filter(readable);
    if (!compact && score() < limit) return;
    for (const g of eligible) {
      if (!active || (g.deferred && lastUse(g) <= t - w)) retire(g, end, t);
      else g.deferred = true;
    }
  }
  // Replay compactions in order. An image protected at C1 can become eligible at
  // C2. A new visual action before C2 cannot resurrect an image retired at C1.
  let next = w + 16, at = 0;
  for (const boundary of boundaries) {
    while (at < batches.length && batches[at].end <= boundary) at++;
    for (; next <= Math.min(at, unlocked); next += w) check(next);
    if (at >= 16) {
      frozen = 0;
      check(at, boundary);
    }
    frozen = at;
  }
  for (; next <= unlocked; next += w) check(next);
  return plan;
}
