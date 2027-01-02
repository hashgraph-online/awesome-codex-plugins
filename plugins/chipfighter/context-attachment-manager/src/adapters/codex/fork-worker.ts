import { parentPort } from "node:worker_threads";
import { setTimeout as sleep } from "node:timers/promises";
import { pixelCacheDirOf } from "../../core/paths.ts";
import { setPixelCache } from "../../core/pixels.ts";
import type { ForkCommand, ForkFrames, WorkerFork } from "./fork-channel.ts";
import { WsDecoder } from "../../core/engine/ws-frames.ts";
import { parseResponseObject } from "../../core/engine/response-usage.ts";
import { WsTurn } from "./ws.ts";
import { WS_INPUT_LIMIT } from "./replay.ts";
import { codexRequestReader, streamedImage } from "./request-reader.ts";
import { findImages } from "../protocols/openai-responses/images.ts";
import { verifyFork, forkSelection, type VerifiedFork } from "./ws-fork.ts";
import { rewriteWsPayload, stillSelected, type WsPrefix } from "./ws-input.ts";
import { effectiveSelection } from "./selection.ts";
import { buildIndex, indexedImageUrls, ForkPageGrew, withHistoryCache, type ForkObservation } from "./thread-index.ts";
import { ActiveRollout } from "./active-rollout.ts";

setPixelCache(pixelCacheDirOf());
const active = new ActiveRollout("worker");
let session: { target:WorkerFork; fork:VerifiedFork; prefix?:WsPrefix; checked:boolean;
  decoder?:WsDecoder; pending?:Buffer } | undefined;

const maxOpening = 256 * 1024 ** 2;
async function decode(cmd:Extract<ForkCommand,{op:"decode"}>):Promise<ForkFrames> {
  if (!session || session.pending) throw Error();
  const state=session;
  if (cmd.options) {
    if (state.decoder || !cmd.options.masked || cmd.options.maxBytes>WS_INPUT_LIMIT) throw Error();
    state.decoder=new WsDecoder(cmd.options);
  }
  const decoder=state.decoder;
  if (!decoder) throw Error();
  const chunk=Buffer.from(cmd.chunk.buffer,cmd.chunk.byteOffset,cmd.chunk.byteLength);
  const messages=await decoder.pushAsync(chunk,state.prefix ? undefined : Math.min(cmd.limit,maxOpening),true);
  return {boundary:decoder.atBoundary,messages:messages.map(m=>{
    if (m.data.length<=WS_INPUT_LIMIT) return m;
    if (state.pending || state.prefix || m.opcode!==1) throw Error();
    state.pending=m.data;
    return {...m,data:null};
  })};
}

async function opening(cmd:Extract<ForkCommand,{op:"opening"}>) {
  if (!session || session.prefix || !session.fork.compactedThrough || (!!cmd.data===!!session.pending)) throw Error();
  const {target,fork,pending}=session;
  session.pending=undefined;
  const data=pending ?? Buffer.from(cmd.data!.buffer,cmd.data!.byteOffset,cmd.data!.byteLength);
  if (data.length<=WS_INPUT_LIMIT || data.length>Math.min(maxOpening,cmd.options.limit)) throw Error();
  const {threadId,sessionsDir,dir,parent}=target;
  const reader=codexRequestReader(sessionsDir,threadId,parent,true,true,()=>
    indexedImageUrls(buildIndex(threadId,fork.read(),{strict:true,chronologicalNames:true})));
  // Bound ordinary text, unknown media and unfinished literals throughout
  // decoding. Only complete fields backed by this fork can extend the window.
  for (let at=0;at<data.length;) {
    const end=Math.min(at+64*1024,data.length,WS_INPUT_LIMIT+reader.historyBytes);
    if (end<=at) throw Error();
    reader.write(data.subarray(at,end));
    at=end;
  }
  const {json,text}=reader.finish();
  parseResponseObject(text); // Strict duplicate-key, nesting and numeric checks on the compact envelope.
  if (!Array.isArray(json?.input)) throw Error();
  // The reader verifies every replaced original. A CAM receipt is a
  // separate occurrence, never an original. Its bytes can only count
  // when the full fork rewrite proves each copy and sends no images.
  const copies=findImages(json.input).filter(ref=>ref.fetchedId);
  const copyBytes=copies.reduce((n,ref)=>n+(ref.part!==null &&
    streamedImage(json.input[ref.item].output?.[ref.part]) ? ref.base64Chars : 0),0);
  const required=data.length-WS_INPUT_LIMIT;
  const check=reader.check(json.input,Math.max(0,required-copyBytes));
  const result=await WsTurn.prepareForkOpening(data,{threadId,sessionsDir,dir,verifiedFork:fork},
    cmd.options,{json,text,check});
  check.assertApproved();
  const omitted=result.stats.rewrite.copies ?? [];
  if (omitted.length!==copies.length || copies.some((ref,i)=>omitted[i]!==ref.fetchedId) || result.stats.wireImages) throw Error();
  session.prefix=result.prefix;
  session.checked=false;
  return {...result,prefix:{...result.prefix,pages:[]}};
}

function processCommand(cmd:Exclude<ForkCommand,{op:"decode"|"opening"}>) {
  if (cmd.op === "reset") { session=undefined; return; }
  if (cmd.op === "open") {
    if (session) throw Error();
    const target=cmd.target;
    const {threadId,parent,sessionsDir,dir,header}=target;
    const fork=verifyFork(sessionsDir,threadId,parent,header,"worker",header.request_kind==="turn");
    if (!fork || !fork.compactedThrough || fork.multiTurn !== target.multiTurn ||
        !forkSelection(effectiveSelection(threadId,sessionsDir,dir),threadId)) throw Error();
    session={target,fork:{...fork,baseInstructionDigest:target.baseInstructionDigest},checked:false};
    return;
  }
  if (!session) throw Error();
  const {target,fork,prefix}=session;
  if (cmd.op === "warm") {
    if (prefix || !fork.frame(cmd.meta,cmd.turn)) throw Error();
    return;
  }
  const {threadId,sessionsDir,dir}=target;
  const ctx={threadId,sessionsDir,dir,verifiedFork:fork};
  if (cmd.op === "check") {
    if (!prefix || session.checked || !stillSelected(ctx,prefix)) throw Error();
    session.checked=true;
    return;
  }
  const {json,turn,previous,turnId,calls,forkOutput}=cmd;
  if (!fork.frame(json.client_metadata,turn,json.input[0]?.type==="compaction_trigger") || !!previous !== !!prefix ||
      (prefix && (!session.checked || previous?.through !== prefix.through ||
        previous.turnId !== prefix.turnId || previous.selection !== prefix.selection))) throw Error();
  const prior=prefix && previous ? {...previous,pages:prefix.pages} : undefined;
  const result=rewriteWsPayload(json,{...ctx,turnId,calls,forkOutput,native:false,openingBase:cmd.openingBase},prior);
  if (!result.ok) return result;
  session.prefix=result.prefix;
  session.checked=false;
  return {...result,prefix:{...result.prefix,pages:[]}};
}

parentPort!.on("message",async (cmd:ForkCommand)=>{
  try {
    const start=performance.now();
    const work={scanned:0,rechecked:0,scanMs:0,verifyMs:0,openMs:0,workerMs:0};
    const observation:ForkObservation={work,compactedReplay:true};
    if (cmd.op==="decode" || cmd.op==="opening") {
      const value=cmd.op==="decode" ? await decode(cmd) :
        await withHistoryCache(()=>opening(cmd),active,observation);
      work.workerMs=performance.now()-start;
      parentPort!.postMessage({ok:true,value,work});
      return;
    }
    const run=()=>withHistoryCache(()=>processCommand(cmd),active,observation);
    let result:ReturnType<typeof run>;
    try { result=run(); }
    catch (error) {
      // The first task can reach disk during a cold parent scan. Recheck
      // the entire chain once, including the previous bytes of any page
      // that grew. Never retry changed ownership or a failed digest.
      if (cmd.op!=="open" || !(error instanceof ForkPageGrew)) throw error;
      result=run();
    }
    // The socket owns a single outstanding command. A delayed append
    // should never require copying a large frame across isolates again.
    while (result && !result.ok && result.reason==="rollout pending" && performance.now()-start<400) {
      await sleep(40);
      result=run();
    }
    if (cmd.op === "reset") return;
    const value=cmd.op==="check" || cmd.op==="open" ? observation.witness : result;
    work.workerMs=performance.now()-start;
    parentPort!.postMessage({ok:true,value,work});
  } catch {
    session=undefined;
    parentPort!.postMessage({ok:false});
  }
});
