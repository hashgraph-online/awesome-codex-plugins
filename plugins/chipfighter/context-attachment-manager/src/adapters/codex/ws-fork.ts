// A narrowly scoped transport proof. It grants no reader, project, audio
// or handoff access. Never persist it or take it from client JSON.
import { createHash } from "node:crypto";
import { LruCache } from "../../core/memory.ts";
import { THREAD_ID, type Selection } from "../../core/selection.ts";
import { imageDigest, knownImageDigest } from "../../core/images.ts";
import { nativeOwner } from "./native-boundary.ts";
import { readSocketFork, type Parsed } from "./thread-index.ts";

type Json = Record<string, any>;
export type VerifiedFork = {
  readonly parent: string;
  readonly compactedThrough?: number;
  readonly multiTurn?: boolean;
  readonly firstTurn?: string;
  readonly baseInstructionDigest?: string;
  read: () => Parsed[];
  frame: (meta: Json, turn: Json, control?: boolean) => boolean;
  // Only true authorizes use. Undefined is a missing start/context on a
  // multi-turn prewarm, never a permission, and never returned for a commit.
  history: (records: Parsed[], turnId: string, through?: number) => boolean | undefined;
};

// Reconnect can repeat the exact host instruction from the completed
// prewarm, including its original message ID. This only checks equality.
const bases = new LruCache<string>(128);
const baseKey=(sessions:string,dir:string,thread:string,parent:string)=>JSON.stringify([sessions,dir,thread,parent]);
export function rememberForkBase(sessions:string,dir:string,thread:string,parent:string,digest:string) {
  bases.set(baseKey(sessions,dir,thread,parent),digest);
}
export function forkBase(sessions:string,dir:string,thread:string,parent:string) {
  return bases.get(baseKey(sessions,dir,thread,parent));
}

export function forkSelection(saved: Selection, thread: string) {
  return saved.auto === true && saved.threadId === thread &&
    !Object.keys(saved.unchecked).length && !Object.keys(saved.pinned ?? {}).length;
}

// The bounded reader checks page order, absolute cuts and owner IDs. Bind
// every page and compaction by identity for the lifetime of this socket.
export function verifyFork(dir: string, thread: string, parent: string, header: Json, mode?: "worker", reconnect=false): VerifiedFork | undefined {
  if (typeof thread !== "string" || typeof parent !== "string" || !THREAD_ID.test(thread) ||
      !THREAD_ID.test(parent) || parent === thread) return;
  const identity = (row: Json, turn?: string) => {
    if (!row || typeof row !== "object" || Array.isArray(row)) return false;
    if (turn === "" && [row.turnId, row.root_turn_id].some(value => value != null && value !== "")) return false;
    const { forked_from_thread_id, ...rest } = row;
    return (forked_from_thread_id == null || forked_from_thread_id === parent) &&
      (row.agent_name == null || row.agent_name === "/root") && row.history_base == null && nativeOwner(thread, rest, turn);
  };
  const family=header.history_initialization;
  const recognized=family==="warm_fork" || family==="cold_fork";
  const warm = header.request_kind === "prewarm" && recognized;
  if (reconnect && (!recognized || header.request_kind!=="turn" || typeof header.turn_id!=="string" ||
      !header.turn_id || !Number.isSafeInteger(header.forked_from_ordinal_exclusive))) return;
  if (header.turn_id === "" && !warm) return;
  if (header.thread_id !== thread || header.forked_from_thread_id !== parent ||
      !identity(header, header.turn_id)) return;
  const read = () => readSocketFork(dir,thread,parent,mode);
  const history = read();
  const boundary = history.findIndex(r => r.type === "session_meta" && r.payload.id === thread);
  if (boundary <= 0) return;
  for (const key of ["creator_account_id","creator_user_id"]) {
    const a = history[0].payload[key], b = history[boundary].payload[key];
    if (a != null && b != null && a !== b) return;
  }
  const ordinal = (row: Json) => row.forked_from_ordinal_exclusive == null || row.forked_from_ordinal_exclusive === boundary;
  if (!ordinal(header)) return;
  const expectedTurn = warm && header.turn_id === "" ? undefined : header.turn_id;
  const anchors = new Map<number, WeakRef<Parsed>>();
  let compactedThrough: number | undefined;
  for (const [i, row] of history.entries()) {
    if (row.type === "session_meta") {
      const id = i < boundary ? parent : thread;
      const first = history[i < boundary ? 0 : boundary].payload;
      const { history_base, forked_from_id, ...owner } = row.payload;
      if (row.offset !== 0 || owner.id !== id || (history_base && !THREAD_ID.test(history_base.thread_id)) ||
          !["cli", "vscode"].includes(owner.source) ||
          (owner.thread_source != null && owner.thread_source !== "user") ||
          (owner.agent_name != null && owner.agent_name !== "/root") || !nativeOwner(id, owner) ||
          (id === parent ? owner.forked_from_ordinal_exclusive != null : !ordinal(owner)) ||
          ["source", "creator_user_id", "creator_account_id", "cwd"].some(k => owner[k] !== first[k])) return;
    } else if (row.type === "compacted") {
      if (!Array.isArray(row.payload.replacement_history)) return;
      compactedThrough = i + 1;
    } else continue;
    anchors.set(i, new WeakRef(row));
  }
  if (reconnect && !compactedThrough) return;
  if (!reconnect && compactedThrough && expectedTurn && history.findIndex(r => r.type === "event_msg" &&
      r.payload.type === "task_started" && r.payload.turn_id === expectedTurn) < compactedThrough) return;
  return {
    read, parent, compactedThrough, multiTurn: reconnect || (warm && header.turn_id === ""),
    ...(reconnect ? {firstTurn:header.turn_id} : {}),
    frame(meta, turn, control=false) {
      if (!ordinal(turn) || !ordinal(meta)) return false;
      if ((warm || reconnect) && (typeof meta.turn_id !== "string" || (reconnect && !meta.turn_id) ||
          turn.history_initialization !== family || turn.turn_id !== meta.turn_id ||
          turn.request_kind !== (meta.turn_id === "" ? "prewarm" : control ? "compaction" : "turn"))) return false;
      return turn.forked_from_thread_id === parent && identity(turn, meta.turn_id) &&
        identity(meta, meta.turn_id) && (reconnect || expectedTurn == null || meta.turn_id === expectedTurn);
    },
    history(rows, turnId, through) {
      let start = -1, enabled = false, matched = 0;
      for (const [i, { type, payload }] of rows.entries()) {
        if (type === "compacted" || type === "session_meta") {
          if (anchors.get(i)?.deref() !== rows[i] || (type === "compacted" && start >= 0)) return false;
          matched++;
        }
        if (type === "event_msg" && payload.type === "task_started" && payload.turn_id === turnId) {
          if (start >= 0 || i <= boundary || !identity(payload, turnId) ||
              (payload.turn_attribution != null && !identity(payload.turn_attribution, turnId))) return false;
          start = i;
        } else if (start >= 0) {
          if (type === "event_msg" && ["task_started", "task_complete", "turn_aborted"].includes(payload.type)) return false;
          if (type === "turn_context") {
            const ids = payload.disabled_plugin_ids;
            if (payload.turn_id !== turnId || !identity(payload, turnId) || !Array.isArray(ids) ||
                ids.some(id => typeof id !== "string" || id.split("@")[0] === "codex-attachment-manager")) return false;
            enabled = true;
          }
          if (through != null && i >= through && type === "response_item") return false;
        }
      }
      if (matched !== anchors.size) return false;
      if (!enabled && (reconnect || (warm && header.turn_id === "")) && through == null) return undefined;
      return enabled && (through == null || through > start + 1);
    },
  };
}

const metadata = "internal_chat_message_metadata_passthrough";

// The rollout annotates individual parts with their local provenance.
// Check the entire shape against the role, kind and part before tolerating
// its absence on the wire. Never discard an unknown provenance field.
function localProvenance(item: Json, entries: unknown) {
  const kinds = item[metadata]?.content_item_kinds;
  if (item.type !== "message" || !Array.isArray(entries) || !entries.length || !Array.isArray(kinds) ||
      !Array.isArray(item.content) || entries.length !== kinds.length || entries.length !== item.content.length) return false;
  return entries.every((entry, i) => {
    const p = entry?.provenance;
    if (!p || Object.keys(entry).length !== 1) return false;
    const part = item.content[i]?.type;
    if (!["user", "developer"].includes(item.role) || !["input_image", "input_text"].includes(part) ||
        typeof kinds[i] !== "string") return false;
    const key = [item.role, kinds[i], part].join("/");
    if (p.type === "harness") return Object.keys(p).length === 2 && p.hook === false &&
      (key === "developer/permissions.instructions/input_text" || key === "user/environments.environment_context/input_text");
    return Object.keys(p).length === 1 && (
      (p.type === "skills" && key === "developer/host_skills.instructions/input_text") ||
      (p.type === "agents_md" && key === "user/agents_md.instructions/input_text") ||
      (p.type === "user" && (key === "user/user.text/input_text" || key === "user/user.image/input_image")));
  });
}

// requestIndex deliberately supports partial HTTP retries. A fork's WS
// prefix must instead cover the entire ordered transcript. Check only
// once, before committing the first input. Never store the input or URLs.
export function forkInput(input: Json[], items: Json[], deferred?: (owner: object) => boolean, sameTurnRebuild=false) {
  // Indexed image fields can be lazy. Invoking every getter would read a
  // multi-image row once per image. Compare the exact base64 fingerprint
  // and MIME type. A bounded worker can also read an opaque reasoning
  // field once, with the rollout reader's original line verification.
  function matches(recorded: any, sent: any): boolean {
    if (recorded === null || typeof recorded !== "object") return Object.is(recorded,sent);
    if (!sent || typeof sent !== "object" || Array.isArray(recorded) !== Array.isArray(sent)) return false;
    const keys = Object.keys(recorded);
    if (keys.length !== Object.keys(sent).length) return false;
    for (const key of keys) {
      const a = Object.getOwnPropertyDescriptor(recorded,key)!;
      const b = Object.getOwnPropertyDescriptor(sent,key);
      if (!b) return false;
      if (!("value" in b)) {
        // Only a field isolated and hashed by the streaming HTTP reader.
        // The usual occurrence and fresh-original checks still apply.
        if (key !== "image_url" || "value" in a || !deferred?.(sent)) return false;
        const left=knownImageDigest(recorded), right=knownImageDigest(sent);
        if (!left?.mime?.startsWith("image/") || !right || left.mime!==right.mime ||
            left.contentId!==right.contentId || left.base64Chars!==right.base64Chars) return false;
        continue;
      }
      if ("value" in a) {
        if (!matches(a.value,b.value)) return false;
      } else if (sameTurnRebuild && key === "encrypted_content" && recorded.type === "reasoning") {
        if (typeof b.value !== "string" || !b.value || recorded[key] !== b.value) return false;
      } else {
        const prior = knownImageDigest(recorded);
        if (key !== "image_url" || !prior?.mime?.startsWith("image/") || typeof b.value !== "string") return false;
        const head = "data:"+prior.mime+";base64,";
        if (!b.value.startsWith(head) || b.value.length !== head.length+prior.base64Chars) return false;
        const current = imageDigest(sent,b.value.slice(head.length),prior.mime);
        if (current.contentId !== prior.contentId || current.mime !== prior.mime) return false;
      }
    }
    return true;
  }
  return input.length === items.length && items.every((item, i) => {
    const sent = input[i];
    if (!sent || (sent.type === "additional_tools" && !sameTurnRebuild)) return false;
    const local = item[metadata], wire = sent[metadata];
    if (local && Object.hasOwn(local, "content_item_metadata") && wire && !Object.hasOwn(wire, "content_item_metadata")) {
      const { content_item_metadata, ...rest } = local;
      return localProvenance(item, content_item_metadata) && matches({ ...item, [metadata]: rest }, sent);
    }
    return matches(item, sent);
  });
}

// Keep one ordered digest, never the tool arguments, reasoning or answer.
// Only object key order is irrelevant. Even the spelling of arguments in
// a JSON string, optional fields and output order must match on both sides.
export type ForkDigest = { count: number; digest: string };
function receiptStamp(meta: Json, turnId: string) {
  return typeof turnId === "string" && !!turnId && meta?.turn_id === turnId && Object.keys(meta).length === 2 &&
    Number.isFinite(meta.create_time) && meta.create_time >= 0 && meta.create_time <= Number.MAX_SAFE_INTEGER;
}

function commentaryStamp(item:Json, turnId:string) {
  const stamp=item[metadata], kinds=stamp?.content_item_kinds;
  return item.type==="message" && item.role==="assistant" && item.phase==="commentary" &&
    Array.isArray(item.content) && item.content.length===1 && item.content[0]?.type==="output_text" &&
    typeof item.content[0].text==="string" && Array.isArray(kinds) && kinds.length===1 && kinds[0]==="unknown" &&
    Object.keys(stamp).length===3 && receiptStamp({turn_id:stamp.turn_id,create_time:stamp.create_time},turnId);
}

// A completed execution can announce a changed list of command sessions
// immediately after its receipt. Only its exact recorded text is replayable.
export function forkCommandNotice(item:Json, turnId:string) {
  const stamp=item?.[metadata], kinds=stamp?.content_item_kinds;
  const local=stamp?.content_item_metadata, origin=local?.[0]?.provenance;
  return item?.type==="message" && item.role==="developer" && typeof item.id==="string" && !!item.id &&
    Object.keys(item).length===5 && Array.isArray(item.content) && item.content.length===1 &&
    item.content[0]?.type==="input_text" && typeof item.content[0].text==="string" &&
    Object.keys(item.content[0]).length===2 && stamp?.turn_id===turnId &&
    Array.isArray(kinds) && kinds.length===1 && kinds[0]==="exec.command_sessions" &&
    receiptStamp({turn_id:stamp.turn_id,create_time:stamp.create_time},turnId) &&
    (Object.keys(stamp).length===3 || (Object.keys(stamp).length===4 && Array.isArray(local) &&
      local.length===1 && Object.keys(local[0]??{}).length===1 && origin?.type==="harness" &&
      origin.hook===false && Object.keys(origin).length===2));
}

export function forkItem(prior: ForkDigest | undefined, item: Json): ForkDigest {
  if (!item || typeof item.type !== "string") throw Error("unverified fork item");
  // Codex timestamps calls, commentary and receipts in fractional seconds. Keep the
  // exact parsed value in the digest. No other fractional field is allowed.
  if ((["function_call_output","custom_tool_call_output","custom_tool_call"].includes(item.type) ||
      (item.type==="function_call" && item[metadata]?.create_time!=null)) &&
      Object.hasOwn(item, metadata)) {
    const stamp = item[metadata];
    if (!receiptStamp(stamp, stamp?.turn_id)) throw Error("unverified fork receipt");
    item = { ...item, [metadata]: { turn_id: stamp.turn_id, create_time: String(stamp.create_time) } };
  } else if (item.type==="message" && item[metadata]?.create_time!=null &&
      (item.phase==="commentary" || forkCommandNotice(item,item[metadata].turn_id))) {
    const stamp=item[metadata];
    if (item.phase==="commentary" && !commentaryStamp(item,stamp.turn_id)) throw Error("unverified fork commentary");
    item = { ...item, [metadata]: { ...stamp, create_time: String(stamp.create_time) } };
  }
  const canonical = JSON.stringify(item, (_, value) => {
    if (typeof value === "number" && !Number.isSafeInteger(value)) throw Error("unverified fork number");
    if (!value || typeof value !== "object" || Array.isArray(value)) return value;
    return Object.fromEntries(Object.keys(value).sort().map(key => {
      const entry = Object.getOwnPropertyDescriptor(value, key)!;
      if (!("value" in entry)) throw Error("deferred fork item");
      return [key, entry.value];
    }));
  });
  return { count: (prior?.count ?? 0) + 1,
    digest: createHash("sha256").update(prior?.digest ?? "").update(canonical).digest("hex") };
}

export function forkMatches(extension: Parsed[], expected: ForkDigest, turnId: string, sameTurnOnly=false) {
  let actual: ForkDigest | undefined, localStamp: ForkDigest | undefined;
  for (const row of extension) if (row.type === "response_item") {
    let item = row.payload;
    if (item.type === "function_call" && Object.hasOwn(item, metadata) &&
        !(sameTurnOnly && receiptStamp(item[metadata],turnId))) {
      const { [metadata]: owner, ...call } = item;
      if (!turnId || owner?.turn_id !== turnId || Object.keys(owner).length !== 1) return false;
      item = call;
    }
    if ((item.type === "function_call_output" || item.type === "custom_tool_call_output") &&
        Object.hasOwn(item, metadata) && !receiptStamp(item[metadata], turnId)) return false;
    // Re-read the verified opaque field before canonicalizing a long
    // reasoning item. No arbitrary getter may participate in this digest.
    if (sameTurnOnly && item.type === "reasoning" && Object.getOwnPropertyDescriptor(item,"encrypted_content")?.get)
      item = { ...item };
    // Code Mode can stamp each model item after response.completed. Only
    // the same-turn route may compare this alternative. The receipt,
    // including its own timestamp, must always match in full.
    if (sameTurnOnly && ["custom_tool_call","function_call","message","reasoning"].includes(item.type) &&
        Object.hasOwn(item, metadata) && !forkCommandNotice(item,turnId)) {
      const { [metadata]: stamp, ...wire } = item;
      if (item.type==="custom_tool_call" || item.type==="function_call" ? !receiptStamp(stamp,turnId) :
          item.type==="message" ? !commentaryStamp(item,turnId) :
          stamp?.turn_id!==turnId || Object.keys(stamp).length!==1) return false;
      localStamp = forkItem(localStamp ?? actual, wire);
    } else if (localStamp) localStamp = forkItem(localStamp, item);
    actual = forkItem(actual, item);
  }
  return actual?.count === expected.count && (actual.digest === expected.digest || localStamp?.digest === expected.digest);
}

// Only the final, single assistant text item can close a fork turn. The
// local rollout adds a turn stamp and one placeholder kind to this item.
export function forkAnswer(item: Json, expected: ForkDigest, turn: string) {
  const { [metadata]: stamp, ...wire } = item;
  if (Object.hasOwn(item, metadata) && (stamp?.turn_id !== turn || Object.keys(stamp).length !== 2 ||
      !Array.isArray(stamp.content_item_kinds) || stamp.content_item_kinds.length !== 1 ||
      stamp.content_item_kinds[0] !== "unknown")) return false;
  return expected.count === 1 && forkItem(undefined, wire).digest === expected.digest;
}

// The entire extension must equal completed.output followed immediately
// (in model-visible order) by this exact group of text tool results.
export function forkResults(input: Json[], response: ForkDigest | undefined, turnId: string, sameTurnOnly=false) {
  const results = sameTurnOnly && forkCommandNotice(input.at(-1)!,turnId) ? input.slice(0,-1) : input;
  if (!response || !results.length || !results.every(item =>
    Object.keys(item).every(k => ["type", "call_id", "output", "id", "status", metadata].includes(k)) &&
    (!Object.hasOwn(item, metadata) || ((item.type === "function_call_output" || sameTurnOnly) && receiptStamp(item[metadata], turnId))) &&
    (item.type === "function_call_output" || item.type === "custom_tool_call_output") &&
    (typeof item.output === "string" || (Array.isArray(item.output) && item.output.length &&
      item.output.every((part: Json) => part?.type === "input_text" && typeof part.text === "string" &&
        Object.keys(part).length === 2))))) return;
  return input.reduce<ForkDigest>((proof, item) => forkItem(proof, item), response);
}
