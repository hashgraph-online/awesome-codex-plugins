// Extra space only on a verified automatic full request. Use the same
// image renderer for every candidate. Keep the receipt for the winner only.
import { lastCompaction } from "../protocols/openai-responses/compaction.ts";
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import type { Selection } from "../../core/selection.ts";
import { findImages } from "../protocols/openai-responses/images.ts";
import { copyPlans, type CopyCandidate } from "./copy-policy.ts";
import { verifiedImages, verifiedToolText, toolText, type ThreadIndex } from "./thread-index.ts";
import { groupOriginals } from "./ws-images.ts";
import { nativeVideoPositions } from "./video-native.ts";
import { replayBytes, stageReplay, type ReplayBudget, type ReplayIndex, type ReplayReceipt } from "./replay.ts";
import { replayItemBytes } from "./request-reader.ts";
import { hasCopyReader, historyScope } from "./history-readers.ts";
import { anchor, prepareHistory, historyFile, logSource, logId, preview, savedHistory } from "./tool-logs.ts";

type Json = Record<string,any>;
type Log = { item:number; wire:number; id:string; replacement:Json; bytes:number; important:boolean };
type Copy = CopyCandidate & { key:string; token:string; eligible:boolean };
type Result = { changed:boolean; report:Json };
type Render = (body:Json, budget:ReplayBudget, folded:ReadonlySet<string>)=>Result;

const isCall=(v:Json)=>v?.type==="function_call"||v?.type==="custom_tool_call";
const isOutput=(v:Json)=>v?.type==="function_call_output"||v?.type==="custom_tool_call_output";
const completed=(v:Json)=>!v.error&&!v.isError&&!v.is_error&&(v.status==null||v.status==="completed");

// Require matching pairs in both histories. Parallel batches, partial
// results, duplicate IDs and a client's shortened text are never candidates.
function pairs(items:Json[],start:number) {
  const found=new Map<string,number>();
  const video=nativeVideoPositions(items);
  const seen=new Set<string>();
  let open=0,parallel=false;
  for(let i=start;i<items.length;i++) {
    const v=items[i];
    if(isCall(v)) {
      if(seen.has(v.call_id))found.delete(v.call_id);
      if(open++>0||seen.has(v.call_id))parallel=true;
      seen.add(v.call_id);
    } else if(isOutput(v)) {
      if(!open) { found.delete(v.call_id); continue; }
      const call=items[i-1];
      if(!video.has(i)&&!parallel&&call&&isCall(call)&&call.type+"_output"===v.type&&v.call_id&&call.call_id===v.call_id&&
         completed(v)&&completed(call))found.set(v.call_id,i);
      open--;
      if(!open)parallel=false;
    }
  }
  return found;
}

const copyToken=(scope:string,pos:number,id:string,key:string,original:{id:string;contentId:string})=>
  createHash("sha256").update(JSON.stringify([scope,pos,id,key,original.id,original.contentId])).digest("hex");
function standalone(call:Json,alias:string|undefined,id:string) {
  if(!call)return false;
  if(alias)return call.type==="custom_tool_call"&&call.name==="exec"&&(!call.namespace||call.namespace==="functions");
  if(call.type!=="function_call"||call.namespace||
     !["cam_view_image","mcp__codex_attachment_manager__cam_view_image"].includes(call.name))return false;
  try {
    const args=JSON.parse(call.arguments);
    return Object.keys(args).length===1&&Array.isArray(args.ids)&&args.ids.length===1&&args.ids[0]===id;
  } catch {return false;}
}
function candidates(index:ThreadIndex,input:Json[],selection:Selection,scope:string,logsAllowed:boolean,
  known:ReadonlySet<string>,canReadImages:boolean) {
  const items=index.items!;
  const source=pairs(items,index.compaction?.before??0),wire=pairs(input,lastCompaction(input,index.compaction?.marker)+1);
  const logs:Log[]=[],copies:Copy[]=[];
  const original=new Map(index.images.map(im=>[im.id,im]));
  // An earlier receipt proves which copy was folded, never that the
  // current request can fetch it. Apply the same gate across compaction.
  const recorded=canReadImages?new Map(findImages(items).map(r=>[r.key,r])):undefined;
  const seen=new Map<string,number>();
  const tools=new Map<number,ReturnType<typeof findImages>>();
  if(recorded)for(const ref of findImages(input)) {
    const group=tools.get(ref.item)??[];
    group.push(ref);
    tools.set(ref.item,group);
  }
  for(const c of index.copies.values())if(c.turn===index.turns)seen.set(c.of,(seen.get(c.of)??0)+1);
  const matches=[...source].flatMap(([id,pos])=>{
    const at=wire.get(id);
    if(at===undefined)return [];
    const call=items[pos-1],actual=input[at-1],row=items[pos],sent=input[at];
    if(call.type!==actual.type||call.name!==actual.name||(call.namespace??null)!==(actual.namespace??null)||
       call.arguments!==actual.arguments||call.input!==actual.input||
       (row.id&&sent.id&&row.id!==sent.id)||(call.id&&actual.id&&call.id!==actual.id))return [];
    return [{pos,at,call,row,sent}];
  });
  let age=0;
  const verify=verifiedImages(index);
  if(recorded && index.compaction && known.size) for (const copy of index.copies.values()) {
    const r=recorded.get(copy.key),im=original.get(copy.of);
    if(!copy.compacted || copy.turn!==index.turns || !im || selection.pinned?.[im.key] ||
       !r || r.contentId!==im.contentId || r.mime!==im.mime || !standalone(items[r.item-1],copy.alias,copy.of))continue;
    const token=copyToken(scope,r.item,items[r.item].call_id,copy.key,im);
    if(known.has(token)&&verify.available(im))copies.push({item:r.item,key:copy.key,token,ids:[im.id],
      age:0,bytes:r.base64Chars,eligible:false});
  }
  for(let i=matches.length-1;i>=0;i--) {
    const {pos,at,call,row,sent}=matches[i];
    const images=tools.get(at);
    if(images?.length&&pos>=index.requestTurn!.start) {
      const validParts=(out:Json)=>Array.isArray(out.output) &&
        out.output.every((p:Json)=>p?.type==="input_image"||p?.type==="input_text") &&
        out.output.filter((p:Json)=>p.type==="input_image").length===images.length;
      if(!validParts(sent)||!validParts(row))continue;
      if(images.every(r=>{
        const im=index.byKey.get(r.key);
        return im?.item===pos && im.turn===index.turns && im.kind==="tool" && im.source==="tool" &&
          r.kind===im.kind && r.source===im.source && !!r.base64Chars && r.base64Chars===im.base64Chars &&
          r.part===im.part&&r.contentId===im.contentId&&r.mime===im.mime;
      })) {age++;continue;}
      if(images.length!==1)continue;
      const ref=images[0],copy=index.copies.get(ref.key),stored=recorded!.get(ref.key);
      const im=copy&&original.get(copy.of);
      if(!copy||copy.turn!==index.turns||!im||im.kind!=="tool"||im.source!=="tool"||im.turn!==index.turns||
        selection.pinned?.[im.key]||im.item>=pos||!ref.base64Chars||ref.mime!==im.mime||ref.contentId!==im.contentId||
        stored?.item!==pos||stored.part!==ref.part||stored.contentId!==ref.contentId||stored.mime!==ref.mime||
        stored.fetchedId!==ref.fetchedId)continue;
      // Only a standalone invocation. An inferred Code Mode alias has
      // already been matched by the narrow forwarder in recalled.ts.
      if(!standalone(call,copy.alias,im.id)||(!copy.alias&&ref.fetchedId!==im.id))continue;
      if(row.output.length!==sent.output.length||sent.output.some((part:Json,j:number)=>j===ref.part ?
          part?.type!=="input_image":part?.type!=="input_text"||part.text!==row.output[j]?.text))continue;
      const token=copyToken(scope,pos,call.call_id,ref.key,im);
      const eligible=age>=((seen.get(copy.of)??0)>1?15:5);
      if((eligible||known.has(token))&&verify.available(im))
        copies.push({item:pos,key:ref.key,token,ids:[im.id],age,bytes:ref.base64Chars,eligible});
      continue;
    }
    // A later, completed action or a new user turn must already be on
    // the wire. Never remove the result currently being delivered.
    if(!logsAllowed||(!matches[i+1]&&pos>=index.requestTurn!.start))continue;
    const text=logSource(call,row);
    if(!text||text!==toolText(sent)||Array.isArray(row.output)!==Array.isArray(sent.output))continue;
    const id=logId(scope,pos,call,row,text);
    const sample=preview(id,text);
    const replacement={...sent,output:Array.isArray(sent.output)?[{...sent.output[0],text:sample.text}]:sample.text};
    const bytes=replayItemBytes(sent)-replayItemBytes(replacement);
    if(bytes>0)logs.push({item:pos,wire:at,id,replacement,bytes,important:sample.important});
  }
  logs.sort((a,b)=>Number(a.important)-Number(b.important)||a.item-b.item);
  return {logs,copies};
}

export function historyBytes(json:Json,budget:ReplayBudget,stopAfter=Infinity) {
  let input=json.input;
  if(budget.group) {
    const grouping=groupOriginals(input,findImages(input),budget.group);
    if("input" in grouping)input=grouping.input;
    else return Infinity;
  }
  return replayBytes(json,input,budget,stopAfter);
}

export function fitHistory(json:Json,index:ReplayIndex,
  turn:string,selection:Selection,budget:ReplayBudget,render:Render,canReadLogs:()=>boolean):Result|undefined {
  const through=index.items.length;
  const largeText=json.input.some((item:Json)=>(toolText(item)?.length??0)>=1024);
  if(!through||(!largeText&&!index.copies.size))return;
  const scope=historyScope(selection), file=historyFile(budget.dir,scope);
  const prior=existsSync(file)?savedHistory(index,file):null;
  const pressure=budget.pressure?.bind(index,turn,selection);
  if(!prior&&!pressure&&budget.confirmedOnly)return;
  const logsAllowed=largeText&&canReadLogs();
  const canReadImages=!!index.copies.size&&hasCopyReader(json,index,turn,budget.dir);
  if(!logsAllowed&&!canReadImages)return;
  const {logs,copies}=candidates(index,json.input,selection,scope,logsAllowed,prior?.copies??new Set(),canReadImages);
  if(!logs.length&&!copies.length)return;
  // A synchronous plan can verify many rows against the same archive.
  // Never carry the decompressed page over to the next request.
  const batch={};
  const readable=(l:Log)=>verifiedToolText(index.items![l.item],batch)!==undefined;
  const active=logs.filter(l=>prior?.logs.get(l.item)===l.id&&readable(l));
  const folded=copies.filter(c=>prior?.copies.has(c.token));
  const target=Math.min(budget.limit,pressure?.limit??Infinity);
  const source=json.input as Json[];
  function measure(extra:Log[],expired:Copy[]) {
    const input=source.slice();
    for(const log of [...active,...extra])input[log.wire]=log.replacement;
    const hidden=new Set([...folded,...expired].map(c=>c.key));
    let receipt:ReplayReceipt|undefined;
    const body={...json,input};
    const result=render(body,{...budget,stage:(_,value)=>{receipt=value;}},hidden);
    const valid=!result.report.unknown&&!result.report.skipped&&!result.report.locked?.length;
    const bytes=valid&&(!budget.confirmedOnly||pressure)?historyBytes(body,budget):Infinity;
    return {result,bytes,body,receipt,extra,expired};
  }
  function accept(p:ReturnType<typeof measure>):Result {
    const {body,result,receipt,extra,expired}=p;
    const history=extra.length||expired.length?prepareHistory(file,{through,anchor:anchor(index,through)!,
      logs:extra.map(l=>[l.item,l.id]),copies:expired.map(c=>c.token)}):undefined;
    if((extra.length||expired.length)&&!history)return accept(base);
    if(history)stageReplay(budget,{...receipt,history});
    else if(receipt)stageReplay(budget,receipt);
    if(active.length+extra.length)result.report.omittedLogs=active.length+extra.length;
    if(folded.length+expired.length)result.report.foldedCopies=folded.length+expired.length;
    if(result.report.omittedLogs||result.report.foldedCopies)result.changed=true;
    if(result.changed)json.input=body.input;
    return result;
  }
  const base=measure([],[]);
  if(base.bytes<=target||!Number.isFinite(base.bytes))return accept(base);
  const extra:Log[]=[];
  // Keep first deliveries and useful diagnostics. On a second upstream
  // refusal aim below the first failed size rather than trusting it as a cap.
  const goal=pressure&&pressure.strikes>=2?Math.floor(target/2):target;
  let remaining=base.bytes-goal;
  let last=base;
  for(const log of logs){
    if(prior?.logs.get(log.item)===log.id||!readable(log))continue;
    // A smaller log can unlock an entire screenshot batch. Check that
    // render once at the priority boundary before cutting diagnostics.
    if(log.important&&extra.length&&!extra.at(-1)!.important&&index.images.length>=2) {
      const ordinary=measure(extra,[]);
      if(ordinary.bytes<=goal)return accept(ordinary);
    }
    extra.push(log);
    remaining-=log.bytes;
    if(remaining<=0)break;
  }
  if(extra.length) {
    last=measure(extra,[]);
    if(last.bytes<=target)return accept(last);
  }
  if(copies.length&&Number.isFinite(last.bytes)) {
    const available=copies.filter(c=>c.eligible&&!folded.includes(c));
    let failed=0;
    for(const plan of copyPlans(available,last.bytes-target)) {
      let trial=measure(extra,plan);
      if(trial.bytes<=target) {
        // The generator probes exponentially. Narrow the winning prefix
        // so the final probe does not unnecessarily lose adjacent fetches.
        while(trial.expired.length>failed+1) {
          const n=Math.floor((failed+trial.expired.length)/2);
          const candidate=measure(extra,plan.slice(0,n));
          if(candidate.bytes<=target)trial=candidate;
          else failed=n;
        }
        return accept(trial);
      }
      failed=plan.length;
      if(trial.bytes<last.bytes)last=trial;
    }
  }
  // No normal solution. The configured HTTP bound still applies when the
  // smallest possible replay itself has received a 413.
  if(pressure&&last.bytes<=budget.limit&&last.bytes<base.bytes)return accept(last);
  return accept(base);
}
