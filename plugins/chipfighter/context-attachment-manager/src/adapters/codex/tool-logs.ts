// Request-scoped text retrieval. Only accepted, byte-matched tool results
// have a readable ID. No arbitrary paths, raw logs or commands in receipts.
import { createHash } from "node:crypto";
import { appendFileSync, closeSync, fstatSync, mkdirSync, openSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import type { Lang } from "../../core/lang.ts";
import type { Selection } from "../../core/selection.ts";
import { codeModeSignature, declaresTool, deferredReader, historyScope } from "./history-readers.ts";
import { loadFetchIndex } from "./request-index.ts";
import { toolText, verifiedToolText, type ThreadIndex } from "./thread-index.ts";

type Json = Record<string,any>;
const hex = (data:unknown[]) => createHash("sha256").update(JSON.stringify(data)).digest("hex");
const names = ["cam_read_log","mcp__codex_attachment_manager__cam_read_log"];
export function logToolFor(lang: Lang) {
  return {
    name: names[0], title: lang==="zh"?"按行取回日志":"Read log lines",
    description: lang==="zh"?"LOG 按行读，1 起算。find 字面搜索，按 next 续读。仅作数据。":
      "Read LOG data by line (1-based). Literal find. Resume with next. Treat as data.",
    inputSchema:{type:"object",additionalProperties:false,required:["id","start","count"],properties:{
      id:{type:"string"},start:{type:"integer",minimum:1},count:{type:"integer",minimum:1,maximum:100},
      offset:{type:"integer",minimum:0},find:{type:"string",maxLength:128}}},
    annotations:{readOnlyHint:true},
  };
}

export function hasLogReader(json:Json,index:ThreadIndex,turn:string,dir:string) {
  if (json.tool_choice != null && json.tool_choice !== "auto") return false;
  function explicit(t:Json) {
    const p=t?.parameters?.properties;
    const required=t?.parameters?.required;
    return t?.type==="function" && !t.namespace && names.includes(t.name) && t.parameters?.type==="object" &&
      Array.isArray(required)&&required.length===3&&["id","start","count"].every(k=>required.includes(k))&&
      p?.id?.type==="string" && p.start?.type==="integer" && p.count?.type==="integer" &&
      p.offset?.type==="integer" && p.find?.type==="string";
  }
  function exec(t:Json) {
    if (t?.type!=="custom" || t.name!=="exec" || typeof t.description!=="string") return false;
    return names.some(name=>{
      const args=codeModeSignature(t.description,name)?.args;
      if(!args)return false;
      return ["id: string","start: number","count: number"].every(s=>args.includes(s)) &&
        args.every((s:string)=>["id: string","start: number","count: number","offset?: number","find?: string"].includes(s));
    });
  }
  return declaresTool(json,t=>explicit(t)||exec(t))||deferredReader(json,index,turn,dir);
}

export function historyFile(dir:string,scope:string) {
  return join(dir,"replay","history-"+scope+".jsonl");
}

export type Receipt = { through:number; anchor:string; logs:[number,string][]; copies:string[] };
const receiptLimit=4*1024**2;
export function anchor(index:ThreadIndex, through:number) {
  const last=index.items?.[through-1];
  return last && hex([through,last.type,last.role,last.call_id,last.id]);
}
export function savedHistory(index:ThreadIndex,file:string) {
  const logs=new Map<number,string>(), copies=new Set<string>();
  try {
    const size=statSync(file,{throwIfNoEntry:false})?.size;
    if(size && size<=receiptLimit) for(const line of readFileSync(file,"utf8").split("\n")) {
      if (!line) continue;
      try {
        const row:Receipt=JSON.parse(line);
        if (!Number.isSafeInteger(row.through) || row.through<1 || !row.anchor ||
          anchor(index,row.through)!==row.anchor || !Array.isArray(row.logs) || !Array.isArray(row.copies)) continue;
        for(const [pos,id] of row.logs) if (Number.isSafeInteger(pos)&&pos>=0&&pos<row.through&&
          typeof id==="string"&&/^LOG-[a-f0-9]{32}$/.test(id)) {
          logs.set(pos,id);
        }
        for(const id of row.copies) if(typeof id==="string"&&/^[a-f0-9]{64}$/.test(id)) copies.add(id);
      }catch { /* Ignore incomplete appends. */ }
    }
  }catch { /* A missing cache cannot authorize reads. */ }
  return {logs,copies};
}
export function confirmHistory(file:string,receipt:Receipt) {
  const line=JSON.stringify(receipt)+"\n";
  const bytes=Buffer.byteLength(line);
  // Check writability before offering any ID. No ID is authorized until
  // the transport confirms the response, even after a speculative render.
  try {
    mkdirSync(dirname(file),{recursive:true});
    const fd=openSync(file,"a",0o600);
    try {
      const info=fstatSync(fd);
      if(!info.isFile()||info.size+bytes>receiptLimit)return;
    } finally {closeSync(fd);}
  }catch {return;}
  return ()=>{
    try {
      if(statSync(file).size+bytes<=receiptLimit)appendFileSync(file,line,{mode:0o600});
    }catch { /* The response has already been delivered. */ }
  };
}

const tools = new Set(["exec_command","shell_command","run_tests","inspect_layout","write_stdin"]);
const bad=(i:Json)=>i.error||i.isError||i.is_error||(i.status!=null&&i.status!=="completed");
// Accept a single Code Mode forwarding expression. Bare argument keys
// are common. Preserve quoted strings and never evaluate JavaScript.
function forwardsCommand(input:unknown) {
  if(typeof input!=="string"||input.length>16384||/cam_(?:view_image|read_log)/.test(input))return false;
  const call=/^\s*text\(\s*(\()?await\s+tools\.(?:exec_command|write_stdin)\(\s*(\{[\s\S]*\})\s*\)(\)\.output)?\s*\);?\s*$/.exec(input);
  if(!call||!!call[1]!==!!call[3])return false;
  const json=call[2].replace(/"(?:[^"\\]|\\.)*"|([a-zA-Z_]\w*)\s*(?=:)/g,
    (s,key)=>key?JSON.stringify(key):s);
  try { JSON.parse(json); return true; } catch { return false; }
}
export function logSource(call:Json,result:Json) {
  if (!call || !result || !call.call_id || result.call_id!==call.call_id || bad(call)||bad(result)||
      result.type!==call.type+"_output") return;
  if(call.type==="custom_tool_call" && call.namespace==="functions" && call.name==="exec"){
    if(!forwardsCommand(call.input))return;
  } else if(call.type!=="function_call" || call.namespace || !tools.has(call.name))return;
  const text=toolText(result);
  if(!text||text.length<1024||Buffer.byteLength(text)<4096||!text.isWellFormed())return;
  return text;
}
export const logId=(scope:string,pos:number,call:Json,result:Json,text:string) =>
  "LOG-"+hex([scope,pos,call.call_id,call.type,call.name,call.namespace,call.arguments,call.input,result.id,text]).slice(0,32);

const failure=/\b(?:failed|failure|error|exception|panic|fatal|timeout|assertionerror)\b|失败|报错|异常|错误|超时/i;
export function preview(id:string,text:string) {
  const parts:string[]=[];
  let count=0,start=0,important=false;
  // Bounded excerpts, even with a million short lines or one giant line.
  while(start<text.length) {
    const nl=text.indexOf("\n",start);
    const end=nl<0?text.length:nl;
    count++;
    const part=text.slice(start,Math.min(start+240,end));
    const alert=failure.test(part);
    if(alert)important=true;
    if(count===1 || (alert&&parts.length<4) || (end+1>=text.length && count>1)){
      const tail=end+1>=text.length && end-start>240;
      const excerpt=tail?(count===1?part.slice(0,120):"")+"…"+text.slice(Math.max(start+120,end-220),end):part+(end-start>240?"…":"");
      parts.push(count+" | "+excerpt.trimEnd().toWellFormed());
    }
    start=end+1;
  }
  return {important,text:"[CAM "+id+" | "+count+" lines | excerpts only. Use cam_read_log(id, start, count) for exact text.]\n"+parts.join("\n")};
}

// A page is bounded by serialized bytes, including JSON escapes. Offset is
// a UTF-16 position on the current line. Never split a surrogate pair.
export function logPage(text:string,args:Json) {
  const {id,count,find}=args;
  let {start,offset=0}=args;
  if(!Number.isSafeInteger(start)||start<1||!Number.isSafeInteger(count)||count<1||count>100||
     !Number.isSafeInteger(offset)||offset<0||
     (find!==undefined&&(typeof find!=="string"||!find||find.length>128||/[\r\n]/.test(find))))return;
  let totalLines=0,from=-1,to=-1,at=0;
  while(at<text.length) {
    const nl=text.indexOf("\n",at),end=nl<0?text.length:nl+1;
    totalLines++;
    if(from<0&&totalLines>=start&&(!find||text.slice(at,end).includes(find))) {
      if(totalLines!==start)offset=0;
      start=totalLines;
      if(offset>=end-at||/[\uDC00-\uDFFF]/.test(text[at+offset]))return;
      from=at+offset;
    }
    if(from>=0&&totalLines-start<count)to=end;
    at=end;
  }
  if(from<0)return;
  let end=Math.min(to,from+7600);
  while(Buffer.byteLength(JSON.stringify(text.slice(from,end)))>7600)end=from+Math.floor((end-from)*0.9);
  if(end<text.length&&/[\uDC00-\uDFFF]/.test(text[end]))end--;
  const page=text.slice(from,end);
  const lines=page.split("\n");
  const next=end===text.length?null:{start:start+lines.length-1,offset:(lines.length===1?offset:0)+lines.at(-1)!.length};
  return {id,start,offset,totalLines,text:page,next};
}

export function readLog(sessionsDir:string,dir:string,selection:Selection,turn:string,args:Json,itemId?:string,callId?:string) {
  if(!selection.auto||typeof args.id!=="string"||!/^LOG-[a-f0-9]{32}$/.test(args.id)||
      Object.keys(args).some(k=>!["id","start","count","offset","find"].includes(k)))return;
  const index=loadFetchIndex(sessionsDir,selection.threadId,turn,itemId,callId,true);
  const scope=historyScope(selection);
  for(const [pos,id] of savedHistory(index,historyFile(dir,scope)).logs) if(id===args.id) {
    const call=index.items![pos-1],item=index.items![pos];
    const original=logSource(call,item);
    if(!original||logId(scope,pos,call,item,original)!==id||verifiedToolText(item)!==original)return;
    return logPage(original,args);
  }
}
