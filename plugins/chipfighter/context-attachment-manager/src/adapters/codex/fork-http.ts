// Only a streamed, over-budget full input may reach this worker path.
// No replay hints, original restoration, project access or WS state.
import { createHash } from "node:crypto";
import { isDeepStrictEqual } from "node:util";
import { BodyTooLarge } from "../../core/engine/request-body.ts";
import { parseResponseObject } from "../../core/engine/response-usage.ts";
import { rewriteIndexedInput, disabledTurn } from "./engine.ts";
import type { Work, Prepared } from "./http-work.ts";
import { requestIndex } from "./request-index.ts";
import { streamedImage, type CheckOmissions } from "./request-reader.ts";
import { effectiveSelection } from "./selection.ts";
import { buildIndex, checkForkWitness, indexedImageUrls, withHistoryCache, type ForkObservation, type Parsed } from "./thread-index.ts";
import { forkInput, forkSelection, verifyFork } from "./ws-fork.ts";
import { sameTurnRebuild } from "./ws-fork-rebuild.ts";
import { isCompactionItem } from "../protocols/openai-responses/compaction.ts";
import type { ActiveRollout } from "./active-rollout.ts";
import { nativeOwner } from "./native-boundary.ts";

type Json = Record<string,any>;
const fingerprint = (saved:object) => createHash("sha256").update(JSON.stringify(saved)).digest("hex");

function completedHistory(rows:Parsed[], turn:string) {
  let active:string|undefined, owner:string|undefined;
  const started=new Set<string>();
  for (const {type,payload} of rows) {
    if (type==="session_meta") {
      if (active && owner!==payload.id) return false;
      owner=payload.id;
    }
    if (type!=="event_msg") continue;
    const id=payload.turn_id;
    if (payload.type==="task_started") {
      if (active || !id || typeof id!=="string" || started.has(id)) return false;
      active=id;
      started.add(id);
    } else if (payload.type==="task_complete") {
      if (!active || id!==active || payload.error) return false;
      active=undefined;
    } else if (payload.type==="turn_aborted") return false;
  }
  return active===turn;
}

// A host can retry a failed full input under a fresh turn ID before
// writing a new prompt. Only a separately verified live turn may reach
// this point. Keep the visual selection of the failed input, including
// all its new originals. Never reuse a grant, response ID or receipt.
function resumedInput(rows:Parsed[],thread:string,turn:string) {
  const start=rows.findLastIndex(r=>r.type==="event_msg" && r.payload.type==="task_started");
  const task=rows[start]?.payload, context=rows[start+1];
  if (start<1 || task.turn_id!==turn || task.turn_attribution?.turn_trigger!=="resume_interrupted_task" ||
      start+2!==rows.length || context.type!=="turn_context" || context.payload.turn_id!==turn ||
      !nativeOwner(thread,context.payload,turn)) return;
  let end=start-1;
  while(end>0 && rows[end].type==="event_msg" && rows[end].payload.type==="thread_settings_applied") end--;
  const done=rows[end], prior=done.payload.turn_id;
  if (done.type!=="event_msg" || done.payload.type!=="task_complete" || !done.payload.error ||
      done.payload.last_agent_message || typeof prior!=="string" || !prior || prior===turn ||
      !nativeOwner(thread,done.payload,prior)) return;
  const prefix=rows.slice(0,end);
  const earlier=prefix.findLast(r=>r.type==="turn_context")?.payload;
  if (!earlier || earlier.turn_id!==prior || !nativeOwner(thread,earlier,prior)) return;
  const settings=({turn_id,root_turn_id,...rest}:Json)=>rest;
  if (!isDeepStrictEqual(settings(earlier),settings(context.payload))) return;
  return {rows:prefix,turn:prior};
}

// On a likely large upload, don't build a second permissive index before
// the strict one. This only supplies lazy fields. Never carry a permission
// decision, a particular cut or an omission across the rest of the upload.
export function initialForkUrls(work:Work) {
  const {forkHeader,thread,fork:parent,sessions,turn}=work;
  if (!forkHeader || !turn || !parent || !work.historyLimit) return;
  try {
    const header=parseResponseObject(forkHeader);
    if (header.turn_id!==turn) return;
    const fork=verifyFork(sessions,thread,parent,header,"worker");
    if (!fork || fork.compactedThrough) return;
    const rows=fork.read();
    if (fork.history(rows,turn,rows.length))
      return indexedImageUrls(buildIndex(thread,rows,{strict:true}));
  } catch { /* Ordinary limits and verified-on-read lazy fields still apply. */ }
}

export function checkForkPost(proof: NonNullable<Prepared["forkProof"]>, sessions:string, dir:string,
    thread:string, parent:string) {
  checkForkWitness(sessions,thread,parent,proof.witness);
  const saved=effectiveSelection(thread,sessions,dir);
  if (!forkSelection(saved,thread) || fingerprint(saved)!==proof.selection) throw new BodyTooLarge();
}

export function largeForkPost(work: Work, json: Json, check:{ verify:CheckOmissions; assertApproved():void }, active?:ActiveRollout) {
  const {thread,turn,fork:parent,sessions,dir,limit,forkHeader}=work;
  if (!turn || !parent || !forkHeader || !work.historyLimit || work.native || work.replayLimit || work.resumeGroups ||
      json.previous_response_id!=null || json.client_metadata!=null || !Array.isArray(json.input)) throw new BodyTooLarge(limit);
  const compacted = json.input.some(isCompactionItem);
  const scope:ForkObservation=compacted ? {compactedReplay:true} : {};
  return withHistoryCache(()=>{
    const meta=parseResponseObject(forkHeader);
    if (meta.turn_id!==turn || (meta.request_kind!=null && meta.request_kind!=="turn")) throw new BodyTooLarge(limit);
    const saved=effectiveSelection(thread,sessions,dir);
    if (!forkSelection(saved,thread) || (saved.inheritedFrom!=null && saved.inheritedFrom!==parent)) throw new BodyTooLarge(limit);
    const fork=verifyFork(sessions,thread,parent,meta,"worker");
    if (!fork || !!fork.compactedThrough!==compacted) throw new BodyTooLarge(limit);
    const live=fork.read();
    if (!fork.history(live,turn,live.length) || !scope.witness)
      throw new BodyTooLarge(limit);
    const resume=compacted && meta.turn_trigger==="resume_interrupted_task" ? resumedInput(live,thread,turn) : undefined;
    const rows=resume?.rows ?? live, inputTurn=resume?.turn ?? turn;
    const index=requestIndex(thread,rows,json.input,inputTurn);
    const start=index.requestTurn?.start;
    if (start==null || index.conflictingImageTurn || !index.inheritedHistory || index.requestAmbiguous || index.readerDisabled || disabledTurn(index) ||
        index.turnNumbers.get(inputTurn)!==index.turns || index.readerToolsChanged || !index.images.length)
      throw new BodyTooLarge(limit);
    const confirm = compacted ? sameTurnRebuild(rows,rows.length,index,json.input,inputTurn,true) : undefined;
    if (compacted) {
      if (!confirm || index.requestTurn?.compactionThrough!==fork.compactedThrough ||
          index.requestTurn?.disabled==null) throw new BodyTooLarge(limit);
    } else if (index.copies.size || index.nativeVideoKeys?.size || index.interrupted?.size ||
        !completedHistory(rows,turn) ||
        !forkInput(json.input,rows.filter(r=>r.type==="response_item").map(r=>r.payload),streamedImage) ||
        !index.images.every(i=>i.item<start && i.kind==="upload" && i.source==="upload" && i.replaceable && i.turn && i.turn<index.turns))
      throw new BodyTooLarge(limit);
    const {report}=rewriteIndexedInput(json,index,saved,sessions,inputTurn,null,{checkOmissions:check.verify});
    check.assertApproved();
    if (!report.auto || report.skipped || report.unknown || report.locked?.length || report.revisionConflict ||
        (confirm ? !confirm(report,json.input) : (report.replaced?.length!==index.images.length ||
          report.images!==index.images.length || report.sentImageHashes?.length)))
      throw new BodyTooLarge(limit);
    const raw=Buffer.from(JSON.stringify(json));
    if (raw.length>limit) throw new BodyTooLarge(limit);
    const forkProof={witness:scope.witness,selection:fingerprint(saved)};
    checkForkPost(forkProof,sessions,dir,thread,parent);
    return {raw,report,forkProof};
  },active,scope);
}
