// A complete post-compaction replay can be useful even when the next user
// turn must start over. This proof is local to one worker frame. It never
// grants reader access, changes the selection or survives in the prefix.
import { autoChoice } from "../../core/session.ts";
import { validImageBase64 } from "../../core/images.ts";
import { parseResponseObject } from "../../core/engine/response-usage.ts";
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import { findImages, type ImageRef } from "../protocols/openai-responses/images.ts";
import { streamedImage } from "./request-reader.ts";
import { scriptHeader } from "./tool-result.ts";
import { verifiedAudioParts, verifiedImages, type Parsed, type ThreadIndex } from "./thread-index.ts";
import { forkInput } from "./ws-fork.ts";
import { nativeOwner } from "./native-boundary.ts";

type Json = Record<string, any>;
const metadata = "internal_chat_message_metadata_passthrough";
const id = (v: unknown): v is string => typeof v === "string" && !!v;
const text = (p: Json) => p?.type === "input_text" && typeof p.text === "string";
const parts = (value: Json[]) => Array.isArray(value) && value.length && value.every(p =>
  text(p) || (p?.type === "input_image" && p.file_id == null && Object.hasOwn(p,"image_url")));
const state = (v: Json) => v.type === "function_call_output" && !Object.hasOwn(v,"call_id") &&
  v.namespace === "agent" && id(v.id) && typeof v.output === "string" &&
  ["mcp_app_context","mcp_app_state","mcp_app_sessions","browser_tabs"].includes(v.name);

function message(v: Json) {
  if (v.type !== "message" || !Array.isArray(v.content) || !v.content.length) return false;
  if (v.role === "user") return parts(v.content);
  if (v.role === "developer") return v.content.every(text);
  return v.role === "assistant" && v.content.every((p:Json) => p?.type === "output_text" && typeof p.text === "string");
}

// Agent state is recorded as a standalone item, not a call receipt. Never
// treat an ordinary orphan output as state, even in a replacement.
function replacementItem(v: Json) {
  if (v.type !== "additional_tools") return isCompactionItem(v) || state(v) || message(v);
  return v.role === "developer" && id(v.id) && Object.keys(v).length === 4 &&
    Array.isArray(v.tools) && v.tools.length && v.tools.every((t:Json) => t?.type === "namespace" && id(t.name));
}

function validCall(v: Json) {
  return id(v.call_id) && id(v.name) && !v.error && !v.isError && !v.is_error &&
    (v.status == null || v.status === "completed") &&
    (v.type === "function_call" ? typeof v.arguments === "string" : typeof v.input === "string");
}

// Only historical, paired tool output may carry audio. Verify its whole
// original record once, including the registered loader of each deferred
// field. The ordinary exact comparison below then checks every wire byte.
function audioResult(item:Json) {
  if (!id(item.id) || item.error || item.isError || item.is_error ||
      !item.output.every((p:Json)=>text(p) || (p?.type==="input_audio" &&
        Object.keys(p).length===2 && Object.hasOwn(p,"audio_url")))) return;
  const urls=verifiedAudioParts(item);
  if (!urls) return;
  const output=item.output.slice();
  for (const [at,url] of urls) {
    const mime=/^data:audio\/[\w.+-]{1,80};base64,/i.exec(url);
    if (!mime || !validImageBase64(url.slice(mime[0].length))) return;
    output[at]={type:"input_audio",audio_url:url};
  }
  return {...item,output};
}

// Keep the full ordered tool history, including unsuccessful text results.
// A client can interrupt a custom call by starting another task with no
// result. Its ID remains consumed and cannot be closed in the new task.
function exchanges(rows: Parsed[], cut: number, through: number, active: string) {
  const used = new Set<string>(), open = new Map<string,Json>(), paired = new Map<Json,Json>();
  const audio = new Map<Json,Json>();
  const seen = new Set<string>();
  let turn = "", enabled = false, last:Json|undefined;
  // A compaction can happen within a tool loop. Carry only the turn's
  // identity across the cut. A fresh context must authorize any new call.
  const before = rows.slice(0,cut);
  let owner = before.findLast(r=>r.type==="session_meta")?.payload.id;
  if (!id(owner)) return;
  const prior = before.findLast(r => r.type === "event_msg" &&
    ["task_started","task_complete","turn_aborted"].includes(r.payload.type));
  if (prior?.payload.type === "task_started" && id(prior.payload.turn_id)) {
    turn = prior.payload.turn_id;
    if (!nativeOwner(owner,prior.payload,turn) ||
        (prior.payload.turn_attribution != null && !nativeOwner(owner,prior.payload.turn_attribution,turn))) return;
    for (let i=before.lastIndexOf(prior)+1; i<cut; i++) {
      const row=rows[i];
      if (row.type==="session_meta" && row.payload.id!==owner) return;
      if (row.type==="turn_context" && !enabledContext(row.payload,owner,turn)) return;
    }
    seen.add(turn);
  }
  function enabledContext(v:Json, thread:string, task:string) {
    return v.turn_id===task && nativeOwner(thread,v,task) && Array.isArray(v.disabled_plugin_ids) &&
      v.disabled_plugin_ids.every((k:unknown)=>typeof k==="string" && k.split("@")[0]!=="codex-attachment-manager");
  }
  for (let i = cut; i < through; i++) {
    const {type, payload:v} = rows[i];
    if (type === "session_meta" && owner!==v.id) {
      // A continuation retains its owner. A fork cannot inherit a live
      // grant or close a parent's call with its own tool result.
      if (!id(v.id) || open.size) return;
      owner=v.id;
      turn="";
      enabled=false;
      last=undefined;
    } else if (type === "event_msg" && v.type === "task_started") {
      if (!id(v.turn_id) || seen.has(v.turn_id) || !nativeOwner(owner,v,v.turn_id) ||
          (v.turn_attribution != null && !nativeOwner(owner,v.turn_attribution,v.turn_id))) return;
      if (open.size && (open.size !== 1 || last?.type !== "custom_tool_call" || open.get(last.call_id) !== last)) return;
      open.clear();
      turn = v.turn_id;
      seen.add(turn);
      enabled = false;
    } else if (type === "event_msg" && (v.type === "task_complete" || v.type === "turn_aborted")) {
      if (turn && v.turn_id !== turn) return;
      if (v.type === "task_complete" && open.size) return;
      open.clear();
      turn = "";
    } else if (type === "turn_context") {
      if (!turn || !enabledContext(v,owner,turn)) return;
      enabled = true;
    } else if (type === "response_item") {
      if (!turn || (v[metadata]?.turn_id ?? turn) !== turn) return;
      last = v;
      if (v.type === "function_call" || v.type === "custom_tool_call") {
        if (!enabled || !validCall(v) || used.has(v.call_id)) return;
        used.add(v.call_id);
        open.set(v.call_id,v);
      } else if (state(v) || message(v)) continue;
      else if (v.type === "function_call_output" || v.type === "custom_tool_call_output") {
        const call = open.get(v.call_id);
        if (!call || call.type+"_output" !== v.type || (v.status != null && v.status !== "completed")) return;
        if (Array.isArray(v.output) && v.output.some((p:Json)=>p?.type==="input_audio")) {
          const checked = turn !== active && enabled && audioResult(v);
          if (!checked) return;
          audio.set(v,checked);
        } else if (!(typeof v.output === "string" || parts(v.output))) return;
        open.delete(v.call_id);
        paired.set(v,call);
      } else if (v.type === "reasoning" && Object.hasOwn(v,"encrypted_content") && Array.isArray(v.summary)) continue;
      else if (v.type === "configuration_update" && id(v.reasoning?.effort)) continue;
      else if (v.type === "agent_message" && id(v.id) &&
          (typeof v.content === "string" || (Array.isArray(v.content) && v.content.every((part:Json)=>
            text(part) || (part?.type === "encrypted_content" && Object.keys(part).length === 2 && id(part.encrypted_content)))))) continue;
      else return;
    }
  }
  return turn === active && enabled && !open.size ? {paired,audio} : undefined;
}

function explicitRead(call: Json, result: Json, group: ImageRef[]) {
  if (result.error || result.isError || result.is_error || !Array.isArray(result.output)) return false;
  const custom = call.type === "custom_tool_call";
  if (custom) {
    // Wrappers need not spell the underlying tool name. Only the explicit
    // heading and the byte-identical, independently indexed original count.
    if (call.name !== "exec" || (call.namespace != null && call.namespace !== "functions") ||
        !text(result.output[0]) || !scriptHeader.test(result.output[0].text)) return false;
    // A script can also print progress or the status of an unavailable
    // image. Those text blocks were already compared byte for byte and
    // stay in the output. Every image still needs its own adjacent label.
    let next = 0;
    for (let i = 1; i < result.output.length; i++) {
      if (text(result.output[i])) continue;
      const ref = group[next++];
      if (i < 2 || !text(result.output[i-1]) || !ref?.fetchedId || ref.part !== i) return false;
    }
    return next === group.length;
  } else {
    if (call.name !== "mcp__codex_attachment_manager__cam_view_image" || call.namespace != null ||
        call.arguments.length > 8192) return false;
    const args = parseResponseObject(call.arguments);
    if (Object.keys(args).length !== 1 || !Array.isArray(args.ids) || args.ids.length !== group.length ||
        group.some((r,i)=>r.fetchedId !== args.ids[i])) return false;
  }
  return result.output.length === 2*group.length &&
    group.every((r,i)=>r.fetchedId && r.part === 2*i+1);
}

// Only on a verified fork, with the bounded streaming reader's final
// checkOmissions still required. Verify before rendering: otherwise an
// unavailable required original could look just like a deliberate omission.
export function sameTurnRebuild(history: Parsed[], through: number, index: ThreadIndex, input: Json[], turn: string,
    preserveCurrent = false) {
  const {items,compaction,requestTurn} = index;
  const cut = requestTurn?.compactionThrough;
  if (!cut || !items || !compaction || !index.inheritedHistory ||
      index.aliases?.size || index.readerToolsChanged || index.conflictingImageTurn || !compaction.marker?.encrypted_content ||
      history.findLastIndex(row=>row.type === "compacted") !== cut-1) return;
  const replacement:Json[] = history[cut-1].payload.replacement_history;
  if (!replacement.every(replacementItem) || replacement.filter(isCompactionItem).length !== 1 ||
      replacement.filter(v=>v.type === "additional_tools").length > 1) return;
  const checked = exchanges(history,cut,through,turn);
  if (!checked) return;
  const {paired,audio}=checked;
  const visible = [...replacement, ...items.slice(compaction.before).map(item=>audio.get(item) ?? item)];
  if (!forkInput(input,visible,streamedImage,true)) return;
  // The host may already have removed every part of a native video at
  // the cut. Such a frame cannot earn credit or become a CAM original.
  // Forbid any surviving video, even when represented by just one image.
  const images = index.images.filter(im => !index.nativeVideoKeys?.has(im.key));
  if (index.nativeVideoKeys && [...index.nativeVideoKeys].some(key=>!index.byKey.get(key)?.compacted)) return;
  const {leaveOut} = autoChoice({...index,images},index.turns,{},true);
  const originals = verifiedImages(index);
  const byId = new Map(images.map(im=>[im.id,im]));
  const recorded = findImages(items);
  const positions = new Map(recorded.map(ref=>[ref.key,ref]));
  if (positions.size !== recorded.length) return;
  const retained: ImageRef[] = [];
  let dropped = 0;
  for (const im of images) {
    if (!im.turn || im.fetchedId || !im.base64Chars || !im.mime?.startsWith("image/")) return;
    if (leaveOut.has(im.key)) {
      if (im.turn>=index.turns || im.item>=requestTurn.start) return;
    } else {
      if (!preserveCurrent || im.turn!==index.turns || im.item<requestTurn.start ||
          im.compacted || !originals.available(im)) return;
    }
    if (im.compacted) {
      if (!originals.available(im)) return;
      dropped++;
    }
  }
  const seen = new Set<string>(), ids:string[] = [], copies:string[] = [];
  const groups = new Map<number,ImageRef[]>();
  for (const ref of findImages(input)) {
    const stored = positions.get(ref.key), sent = input[ref.item];
    if (!stored || seen.has(ref.key) || !id(sent.id) || !ref.base64Chars || ref.part !== stored.part ||
        ref.mime !== stored.mime || ref.contentId !== stored.contentId || ref.fetchedId !== stored.fetchedId ||
        (ref.item < replacement.length ? stored.item >= compaction.before ||
          !forkInput([sent],[items[stored.item]],streamedImage) :
          stored.item !== compaction.before + ref.item - replacement.length)) return;
    seen.add(ref.key);
    const copy = index.copies.get(ref.key);
    if (!copy) {
      const image = index.byKey.get(ref.key);
      if (!image || image.compacted) return;
      if (leaveOut.has(image.key)) ids.push(image.id);
      else retained.push(ref);
    } else {
      const source = byId.get(copy.of);
      if (!copy.turn || copy.turn >= index.turns || copy.alias || copy.compacted || copy.of !== ref.fetchedId ||
          !source || source.item >= stored.item || source.contentId !== ref.contentId ||
          source.mime !== ref.mime || source.base64Chars !== ref.base64Chars) return;
      const group = groups.get(stored.item) ?? [];
      group.push(ref);
      groups.set(stored.item,group);
      copies.push(copy.of);
    }
  }
  for (const [at, group] of groups) {
    const call = paired.get(items[at]);
    if (!call || !explicitRead(call,items[at],group)) return;
  }
  if (!seen.size || dropped + ids.length + retained.length !== images.length) return;
  // A full HTTP retry may need the new originals. Never grant any size
  // credit for those slots, and verify the exact output order and bytes.
  const kept = (output?:Json[]) => {
    if (!output) return !retained.length;
    const out = findImages(output);
    return out.length === retained.length && retained.every((ref,i)=>ref.key===out[i].key &&
      ref.contentId===out[i].contentId && ref.mime===out[i].mime && ref.base64Chars===out[i].base64Chars);
  };
  return (report:Json,output?:Json[]) => !report.locked?.length && kept(output) &&
    (report.sentImageHashes?.length ?? 0) === retained.length && !report.revisionConflict &&
    !report.generatedOmissions && !report.archivedImages && !report.nativeAudio && !report.handoff &&
    (report.compacted?.listed ?? 0) === dropped && !report.compacted?.resent?.length &&
    report.images === seen.size && report.replaced.length === ids.length &&
    ids.every((id,i)=>report.replaced[i].id === id) && (report.copies?.length ?? 0) === copies.length &&
    copies.every((id,i)=>report.copies[i] === id);
}
