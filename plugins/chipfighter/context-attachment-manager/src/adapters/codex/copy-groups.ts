// A comparison may span several small MCP replies. Never expire a prefix
// just because the model fetched the rest. Verify the whole run, then let
// the pressure solver measure it and commit a single receipt.
import { createHash } from "node:crypto";
import type { Selection } from "../../core/selection.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import type { CopyCandidate } from "./copy-policy.ts";
import { fitsImageLine, hasBatchNotice } from "./image-batch.ts";
import type { ReplayIndex } from "./replay.ts";
import { verifiedImages, type IndexedImage } from "./thread-index.ts";

type Json = Record<string, any>;
type Pair = { pos: number; at: number; call: Json; row: Json; sent: Json };
export type CopyGroup = CopyCandidate & { keys: string[]; token: string; eligible: boolean };
type Member = { key: string; original: IndexedImage; token: string };
const hash = (values: unknown[]) => createHash("sha256").update(JSON.stringify(values)).digest("hex");
const fetchNames = new Set(["cam_view_image", "mcp__codex_attachment_manager__cam_view_image"]);
const wait = 5, repeatedWait = 15;

function byItem(items: Json[]) {
  const groups = new Map<number, ImageRef[]>();
  const keys = new Set<string>();
  for (const ref of findImages(items)) {
    // A folded key applies everywhere in this input. It must be unique
    // even if an older output has exactly the same pixels as a fresh one.
    if (keys.has(ref.key)) return;
    keys.add(ref.key);
    const group = groups.get(ref.item) ?? [];
    group.push(ref);
    groups.set(ref.item, group);
  }
  return groups;
}

// Verify all parts, including any surrounding helper text. Never run or
// infer the meaning of user code. Unlabelled images require the complete
// forwarder proof supplied by recalled.ts when the index was built.
function exactOutput({row, sent}: Pair, local: ImageRef[], wire: ImageRef[]) {
  if (local.length !== wire.length || !Array.isArray(row.output) || !Array.isArray(sent.output) ||
      row.output.length !== sent.output.length) return false;
  let n = 0;
  for (const [part, r] of row.output.entries()) {
    const w = sent.output[part];
    if (!r || !w || r.type !== w.type) return false;
    if (r.type === "input_text") {
      if (typeof r.text !== "string" || r.text !== w.text) return false;
    } else {
      const a = local[n], b = wire[n++];
      if (r.type !== "input_image" || !a || !b || a.part !== part || b.part !== part ||
          a.key !== b.key || !a.base64Chars || a.base64Chars !== b.base64Chars ||
          a.contentId !== b.contentId || a.mime !== b.mime || a.fetchedId !== b.fetchedId) return false;
    }
  }
  return n === local.length;
}

function matchesCall(call: Json, members: Member[]) {
  if (call.type === "custom_tool_call")
    return call.name === "exec" && (!call.namespace || call.namespace === "functions") && typeof call.input === "string";
  if (call.type !== "function_call" || call.namespace || !fetchNames.has(call.name)) return false;
  try {
    const args = JSON.parse(call.arguments);
    return Object.keys(args).length === 1 && Array.isArray(args.ids) && args.ids.length === members.length &&
      members.every(({original}, i) => args.ids[i] === original.id);
  } catch { return false; }
}

function otherWork(call: Json) {
  return typeof call.name === "string" && !!call.name && !fetchNames.has(call.name) &&
    !(typeof call.input === "string" && call.input.includes("cam_view_image"));
}

function textWork(pair: Pair) {
  const {call, row, sent} = pair;
  if (!otherWork(call) || hasBatchNotice(row.output)) return false;
  if (typeof row.output === "string") return !!row.output.trim() && row.output === sent.output;
  return exactOutput(pair, [], []) && row.output.some((p: Json) => !!p.text.trim());
}

export function copyGroups(index: ReplayIndex, input: Json[], selection: Selection, scope: string,
    known: ReadonlySet<string>, matches: Pair[], compacted: ReadonlyMap<string, number>) {
  const local = byItem(index.items), wire = byItem(input);
  if (!local || !wire) return [];
  const current = (item: Json) => [item.turn_id, item.internal_chat_message_metadata_passthrough?.turn_id]
    .every(id => id == null || index.turnNumbers.get(id) === index.turns);
  const pairs = new Map<number, Pair>();
  for (const pair of matches) if (pair.pos > index.requestTurn.start &&
      [pair.call, pair.row, input[pair.at - 1], pair.sent].every(current)) pairs.set(pair.pos, pair);
  const original = new Map(index.images.map(im => [im.id, im]));
  const seen = new Map<string, number>();
  for (const c of index.copies.values()) if (c.turn === index.turns) seen.set(c.of, (seen.get(c.of) ?? 0) + 1);
  const verify = verifiedImages(index);
  const groups: CopyGroup[] = [];
  const before = index.compaction?.before ?? 0;
  // Reconstruct previously committed groups even after their wire items
  // were compacted. These positions can never earn a new receipt.
  for (const pos of compacted.values()) if (pos < before) {
    const row = index.items[pos];
    const call = index.items[pos - 1];
    if (current(call) && current(row)) pairs.set(pos, {pos, at: pos, call, row, sent: row});
  }
  let age = 0, nextFetch = 0;
  let group: {item: number; age: number; members: Member[]; valid: boolean} | undefined;
  function finish() {
    if (!group?.valid || !group.members.length) return;
    const {item, age, members} = group;
    const ids = members.map(m => m.original.id);
    const eligible = item >= before && !index.interrupted?.has(index.turns) &&
      age >= (ids.some(id => (seen.get(id) ?? 0) > 1) ? repeatedWait : wait);
    // Preserve legacy one-image receipts. Additional members are bound
    // together in occurrence order, including across separate tool calls.
    const token = members.length === 1 ? members[0].token : hash(members.map(m => m.token));
    if ((!eligible && !known.has(token)) ||
        !members.every(m => fitsImageLine(m.original) && verify.available(m.original))) return;
    groups.push({item, age, token, ids, eligible, keys: members.map(m => m.key),
      bytes: members.reduce((n, m) => n + m.original.base64Chars, 0)});
  }
  for (let pos = index.items.length - 1; pos >= index.requestTurn.start; pos--) {
    if (pos === before - 1) {
      finish();
      if (!known.size) return groups;
      group = undefined;
      age = 0;
    }
    const pair = pairs.get(pos), refs = local.get(pos);
    if (!refs) {
      if (pair && textWork(pair)) age++;
      continue;
    }
    const sent = pair && (pos < before ? refs : wire.get(pair.at));
    const valid = !!pair && !!sent && exactOutput(pair, refs, sent);
    if (!refs.some(r => index.copies.has(r.key))) {
      if (valid && otherWork(pair.call) &&
          refs.every(r => {
            const im = index.byKey.get(r.key);
            return im?.item === pos && im.turn === index.turns && im.kind === "tool" && im.source === "tool";
          })) age++;
      continue;
    }
    if (!group || age - nextFetch >= wait) {
      finish();
      group = {item: pos, age, members: [], valid: true};
    }
    nextFetch = age;
    if (!valid) { group.valid = false; continue; }
    const members: Member[] = [];
    for (const ref of refs) {
      const copy = index.copies.get(ref.key), im = copy && original.get(copy.of);
      if (!copy || copy.turn !== index.turns || (pos < before && !copy.compacted) ||
          !im || im.item >= pos || selection.pinned?.[im.key] ||
          ref.mime !== im.mime || ref.contentId !== im.contentId ||
          (!copy.alias && ref.fetchedId !== im.id)) break;
      members.push({key: ref.key, original: im, token: hash([scope, pos, pair.row.call_id, ref.key, im.id, im.contentId])});
    }
    if (members.length !== refs.length || !matchesCall(pair.call, members)) group.valid = false;
    else group.members.push(...members);
  }
  finish();
  return groups;
}
