// Per-engine, per-turn bridge. A valid grant enables discovery. Only an
// independently verified official request can enable a subsequent tool call.
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { Worker } from "node:worker_threads";
import type { Peer } from "../../core/handoff/native.ts";
import type { MediaStore } from "../../core/media/store.ts";
import type { MediaScope, AudioCall } from "../../core/media/types.ts";
import { mediaPrepareMs, type MediaFeedback, type MediaResult } from "../../core/media/feedback.ts";
import type { VideoStore } from "../../core/media/video-store.ts";
import { videoHint } from "./video-group.ts";
import { containsNativeVideo } from "./video-native.ts";
import type { AudioCapability } from "./media.ts";
import { actionDigest, audioHistory } from "./media-scope.ts";
import { mediaLimit, mediaReads } from "./media-loop.ts";
import { audioMarker, emptyWindow, projectAudio, type AudioWindow, type MediaGroup } from "./media-wire.ts";
import { effectiveSelection } from "./selection.ts";
import { audioAnnounced, videoAnnounced } from "./audio-announcement.ts";
import { wsProjection, type WsAudio } from "./audio-ws.ts";

type Json = Record<string,any>;
type History = ReturnType<typeof audioHistory>;
type Issued = {call:AudioCall; group:MediaGroup; action:string};
type Lease = ReturnType<typeof mediaReads> & {
  video: boolean;
  cap: AudioCapability; account: string; scope: MediaScope; expires: number; published?: symbol;
  issued: Map<string,Issued>; rejected: Set<string>; window: AudioWindow;
};
const lifetime=600_000;
function forgetVideo(group:Extract<MediaGroup,{kind:"video"}>) {
  const ref=new WeakRef(group);
  setTimeout(()=>{
    const live=ref.deref();
    if(live)live.parts=[];
  },Math.max(1,group.expires-Date.now()+1)).unref();
}
const model="gpt-6.3-astra";
const route="codex-official-responses";
const hint = {type:"message",role:"developer",content:[{type:"input_text",text:
  "For project WAV listening use cam_listen in Code Mode. Listen after each export before overwriting it. " +
  "Use one ordered clips array for comparisons. A relative file reads current audio, file with revision recalls a saved take. " +
  "Print only text(result.content[0].text) in a separate exec. The recording accompanies that result. " +
  "Never pass a receipt to audio(). If audio is absent, do not claim to hear it."}]};
const videoTask = (input:Json[]) => {
  const row=input.findLast(v=>v.role==="user");
  const parts=typeof row?.content==="string"?[{text:row.content}]:row?.content;
  return Array.isArray(parts)&&parts.some(p=>typeof p?.text==="string"&&
    /\.mp4\b|视频|剪辑|音画|回看|审片|口型|镜头|\b(?:video|footage|playback|sync|clip)\b/i.test(p.text));
};
const relevant=/\.wav\b|ffmpeg|听一|试听|听听|重听|回听|再听|混音|音频|音轨|配音|音色|调音|旁白|录音|原声|音效|钟声|雨声|音量|人声|\b(?:listen|audio|recordings?|soundtrack|mixdown|remix)\b/i;
const skipListening=/(?:不用|不需要|无需|不要|别)(?:再|重新)?(?:试听|回听|听音频)|\b(?:do not|don't|no need to|skip)\s+(?:re)?listen(?:ing)?\b/i;

// A short negative match saves grant and selection I/O on ordinary requests.
// If the tail is large, defer the full scan until discovery succeeds.
function audioTask(input:Json[],quick=false){
  let remaining=4096;
  for(let i=input.length-1;i>=0;i--){
    if(quick&&input.length-i>64)return;
    const item=input[i];
    if(item?.type==="custom_tool_call"&&item.name==="exec"){
      if(quick&&(typeof item.input!=="string"||(remaining-=item.input.length)<0))return;
      if(relevant.test(item.input))return true;
    }
    if(item?.role==="user"){
      const parts=Array.isArray(item.content)?item.content:[{text:item.content}];
      if(quick&&parts.length>64)return;
      let requested=false;
      for(const part of parts){
        const text=part.text;
        if(typeof text!=="string")continue;
        if(quick&&(remaining-=text.length)<0)return;
        if(skipListening.test(text))return false;
        requested ||= relevant.test(text);
      }
      // Don't let an old audio conversation turn a later unrelated text
      // request into a media request.
      return requested;
    }
  }
  return false;
}

function codeMode(q:Json, namespace:boolean, video=false){
  if(q.tool_choice!=null&&q.tool_choice!=="auto")return false;
  const added=q.input.findLast((i:Json)=>i?.type==="additional_tools");
  const exec=(t:Json)=>t?.name==="exec"&&t.type==="custom"&&
    (namespace||t.description?.includes("mcp__codex_attachment_manager__"+(video?"cam_view_clip":"cam_listen")));
  const tools=[q.tools,added?.role==="developer"&&added.tools];
  return tools.some(list=>Array.isArray(list)&&list.some(t=>exec(t)||
    (t?.type==="namespace"&&t.name==="functions"&&Array.isArray(t.tools)&&t.tools.some(exec))));
}

const audioWorkerUrl = new URL("./audio-worker.ts", import.meta.url);
const idleAudioWorkers: { worker: Worker; timer: ReturnType<typeof setTimeout>; onExit: () => void }[] = [];

function takeAudioWorker(): Worker {
  const entry = idleAudioWorkers.pop();
  if (entry) {
    clearTimeout(entry.timer);
    entry.worker.off("exit", entry.onExit);
    entry.worker.ref();
    return entry.worker;
  }
  return new Worker(audioWorkerUrl, { execArgv: [], workerData: { pooled: true } });
}

function releaseAudioWorker(worker: Worker) {
  if (idleAudioWorkers.length >= 2) {
    void worker.terminate();
    return;
  }
  worker.unref();
  const onExit = () => {
    clearTimeout(entry.timer);
    const i = idleAudioWorkers.indexOf(entry);
    if (i >= 0) idleAudioWorkers.splice(i, 1);
  };
  const entry = {
    worker,
    onExit,
    timer: setTimeout(() => {
      onExit();
      void worker.terminate();
    }, 60_000),
  };
  entry.timer.unref();
  worker.once("exit", onExit);
  idleAudioWorkers.push(entry);
}

function prepareInWorker(data:Json): Promise<Issued | { call:MediaScope & {call:string}; action:string; feedback:MediaFeedback } | null> {
  return new Promise(resolve=>{
    const worker = takeAudioWorker();
    let settled = false;
    const finish = (value: any, reusable: boolean) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      worker.off("message", onMessage);
      worker.off("error", onFail);
      worker.off("exit", onFail);
      if (reusable) releaseAudioWorker(worker);
      else void worker.terminate();
      resolve(value);
    };
    const onMessage = (value: any) => finish(value, true);
    const onFail = () => finish(null, false);
    const timer = setTimeout(() => finish(null, false), mediaPrepareMs[data.action === "prepare-video" ? "video" : "audio"]);
    worker.once("message", onMessage);
    worker.once("error", onFail);
    worker.once("exit", onFail);
    worker.postMessage(data);
  });
}

export type AudioEdit = {
  raw:Buffer; counts:{groups:number;clips:number;bytes:number;missing:number;omitted:number;reason:string;frames?:number;pixels?:number;decoded?:number};
  commit:()=>boolean; complete?:()=>boolean;
};

export class AudioRelay {
  readonly #engine=randomUUID();
  readonly #root:string;
  readonly #home:string;
  readonly #sessions:string;
  readonly #selection:string;
  readonly #live:()=>boolean;
  readonly #leases=new Map<string,Lease>();
  readonly #latest=new Map<string,symbol>();
  readonly #busy=new Set<string>();
  #store?:MediaStore;
  #video?:VideoStore;
  constructor(root:string,home:string,live:()=>boolean) {
    this.#root=root; this.#home=home;
    this.#sessions=join(home,"sessions"); this.#selection=join(root,"selection");
    this.#live=live;
  }

  #enabled(thread:string,video:boolean){
    return this.#live()&&(video?videoAnnounced(this.#root):audioAnnounced(this.#root))&&
      effectiveSelection(thread,this.#sessions,this.#selection).auto===true;
  }
  #begin(peer:Peer,turn:string){
    const old=this.#leases.get(peer.session);
    if(old&&(old.cap.turn!==turn||old.account!==peer.account))this.#leases.delete(peer.session);
    const attempt=Symbol();
    this.#latest.delete(peer.session);
    if(this.#latest.size>=128)this.#latest.delete(this.#latest.keys().next().value!);
    this.#latest.set(peer.session,attempt);
    return attempt;
  }
  #valid(lease:Lease){
    try {
      return lease.expires>Date.now()&&this.#enabled(lease.cap.thread,lease.video)&&
        (lease.video?this.#video:this.#store)?.access(lease.scope)===lease.cap.epoch;
    } catch { return false; }
  }
  async #eligible(peer:Peer,turn:string,q:Json,through?:number) {
    if(peer.host!=="codex"||!peer.account||!turn||q.model!==model||!Array.isArray(q.input))return;
    const prior=this.#leases.get(peer.session);
    const continuing=prior?.cap.turn===turn&&prior.account===peer.account;
    const video=continuing?prior.video:process.env.CAM_VIDEO_TRIAL==="1"&&videoTask(q.input)&&videoAnnounced(this.#root);
    const task=continuing||video||audioTask(q.input,true);
    if(task===false||!this.#enabled(peer.session,video))return;
    if(task===undefined&&!audioTask(q.input))return;
    if(video&&!prior?.issued.size&&containsNativeVideo(q.input))return;
    if(video&&!this.#video){
      const { VideoStore }=await import("../../core/media/video-store.ts");
      this.#video??=new VideoStore(this.#root,{readOnly:true});
    }else if(!video&&!this.#store) {
      const { MediaStore }=await import("../../core/media/store.ts");
      this.#store??=new MediaStore(this.#root);
    }
    let history: History|undefined;
    for(let n=0;n<=6;n++) {
      try {
        history=audioHistory(this.#home,peer.session,turn,peer.account,through);
        if(!continuing||Array.from(prior.issued.values()).every(b=>history!.calls.get(b.call.call)?.output))break;
      } catch { history=undefined; }
      if(n<6)await delay(50);
    }
    if(!history)return;
    const {scope}=history;
    const epoch=(video?this.#video:this.#store)!.access(scope);
    if(!epoch)return;
    const same=continuing&&prior.cap.epoch===epoch&&prior.scope.window===scope.window&&
      prior.scope.project===scope.project&&prior.scope.actor===scope.actor;
    const policy=process.env.CAM_AUDIO_WINDOW;
    const cap={epoch,route,engine:this.#engine,model,thread:scope.thread,turn};
    const lease:Lease={cap,scope,video,account:peer.account,expires:Date.now()+lifetime,
      ...mediaReads(history,same?prior:undefined),
      window:same?prior.window:emptyWindow(policy==="batch"||policy==="keep"?policy:undefined),
      issued:same?prior.issued:new Map(), rejected:same?prior.rejected:new Set()};
    return {lease,history};
  }

  // WsTurn refuses before the frame is written. The CLI then reconstructs
  // the entire input and the normal HTTP route rechecks identity and grant.
  async requiresHttp(peer:Peer,turn:string,q:Json) {
    try {
      if(peer.host!=="codex"||!Array.isArray(q.input))return false;
      this.#begin(peer,turn);
      if(this.#leases.has(peer.session)&&q.input.some((item:Json)=>item?.type==="custom_tool_call_output"&&
        (typeof item.output==="string"?/CAM-(AUDIO|VIDEO)-/.test(item.output):
         Array.isArray(item.output)&&item.output.some((p:Json)=>p?.type==="input_text"&&/CAM-(AUDIO|VIDEO)-/.test(p.text)))))
        return true;
      const state=await this.#eligible(peer,turn,q);
      return !!state&&codeMode(q,state.history.namespace,state.lease.video);
    } catch { return false; }
  }

  listen(args:Json,meta:Json) { return this.#read(args,meta,false); }
  viewClip(args:Json,meta:Json) { return this.#read(args,meta,true); }

  async #read(args:Json,meta:Json,video:boolean): Promise<MediaResult> {
    const thread=meta?.threadId;
    const lease=this.#leases.get(thread);
    if(!lease||lease.video!==video||!lease.published||lease.published!==this.#latest.get(thread)||!this.#valid(lease)||
        lease.cap.turn!==meta?.["x-codex-turn-metadata"]?.turn_id||
        !Array.isArray(args?.clips)||lease.issued.size>=128)return null;
    const previous=Array.from(lease.issued.values()).find(b=>b.call.item===meta.itemId);
    if(this.#busy.has(thread)||previous&&previous.call.nested!==meta.callId)lease.rejected.add(meta.itemId);
    if(lease.rejected.has(meta.itemId)||this.#busy.size>=4)return null;
    this.#busy.add(thread);
    try {
      if(video&&previous)return null;
      const limit=previous ? undefined : mediaLimit(lease,lease.window.confirmed);
      const prepared=await prepareInWorker({action:video?"prepare-video":"prepare-audio",home:this.#home,root:this.#root,
        account:lease.account,cap:lease.cap,cutoff:lease.scope.cutoff,meta,clips:args.clips,blocked:limit?.candidates});
      if(!prepared||lease.rejected.has(meta.itemId)||this.#leases.get(thread)!==lease||
         lease.published!==this.#latest.get(thread)||!this.#valid(lease)||
         prepared.call.window!==lease.scope.window||prepared.call.actor!==lease.scope.actor||
         prepared.call.project!==lease.scope.project)return null;
      if(previous&&previous.action!==prepared.action)return null;
      if("feedback" in prepared){
        if(prepared.feedback==="duplicate"&&limit?.keys.length)
          lease.stopped={call:prepared.call.call,action:prepared.action,keys:limit.keys};
        return {feedback:prepared.feedback};
      }
      if(prepared.group.kind==="video"){
        let bytes=prepared.group.bytes;
        for(const active of this.#leases.values()){
          if(!active.video)continue;
          const revoked=active.expires<=Date.now()||this.#video?.access(active.scope)!==active.cap.epoch;
          for(const {group} of active.issued.values())if(group.kind==="video"){
            if(revoked||group.expires<=Date.now())group.parts=[];
            if(group.parts.length)bytes+=group.bytes;
          }
        }
        if(bytes>144*1024**2)return null;
        forgetVideo(prepared.group);
      }
      lease.issued.set(prepared.call.call,prepared);
      return audioMarker(prepared.group);
    } catch { return null; }
    finally { this.#busy.delete(thread); }
  }

  // No request body or PCM retained by the observer. A late response cannot
  // replace a more recent plan, even within the same turn and grant.
  #delivery(lease:Lease,attempt:symbol,next:AudioWindow) {
    const base=lease.window, thread=lease.cap.thread;
    return ()=>{
      if(this.#leases.get(thread)!==lease||this.#latest.get(thread)!==attempt||
          lease.window!==base||!this.#valid(lease))return false;
      lease.window=next;
      for(const {group} of lease.issued.values())
        if(group.kind==="video"&&next.exited.has(group.receipt))group.parts=[];
      return true;
    };
  }

  #bindings(lease:Lease,history:History) {
    return Array.from(lease.issued.values()).flatMap(b=>{
      const observed=history.calls.get(b.call.call);
      return observed&&observed.cutoff===b.call.cutoff&&b.call.item===observed.item.id?
        [{...b,item:observed.item,recoverable:()=>b.group.kind==="video"&&b.group.views.every(v=>
          this.#video!.read(b.call,v.file,v.revision).version.version===v.version),
          output:lease.rejected.has(b.call.item)||actionDigest(observed.item)!==b.action?
          undefined:observed.output}]:[];
    });
  }
  #publish(lease:Lease,attempt:symbol) {
    // A new attempt suspends discovery, but keeps issued tickets available
    // for a separately verified full replay (including a change of transport).
    lease.published=attempt;
    this.#leases.delete(lease.cap.thread);
    for(const [id,l] of this.#leases)if(l.expires<=Date.now())this.#leases.delete(id);
    if(this.#leases.size>=128)this.#leases.delete(this.#leases.keys().next().value!);
    this.#leases.set(lease.cap.thread,lease);
    return true;
  }

  // Local opt-in only. The normal proxy keeps the C4 HTTP path. A missing
  // result means ordinary traffic; false requires a full client replay.
  websocket(peer:Peer):WsAudio|undefined {
    if(process.env.CAM_AUDIO_WS!=="1"||peer.host!=="codex"||!peer.account)return;
    const thread=peer.session;
    return async(turn,q,sent,budget,delta,previous)=>{
      const old=this.#leases.get(thread);
      if(previous&&(!old||old.cap.turn!==turn||old.account!==peer.account||!this.#valid(old)||
          this.#latest.get(thread)!==previous.attempt))return false;
      if(delta&&!previous)return await this.requiresHttp(peer,turn,q)?false:undefined;
      const attempt=this.#begin(peer,turn);
      try {
        const state=await this.#eligible(peer,turn,q,previous?.cutoff??-1);
        if(!state){
          if(previous||old?.cap.turn===turn&&old.issued.size)return false;
          return;
        }
        const {lease,history}=state;
        if(!history.digest||this.#latest.get(thread)!==attempt)return false;
        const meta=q.client_metadata;
        const nested=meta?.["x-codex-turn-metadata"]?JSON.parse(meta["x-codex-turn-metadata"]):{};
        if(!meta||[meta,nested].some(p=>p.parent_thread_id||p.forked_from_thread_id||p.subagent_kind||
            (p.root_turn_id!=null&&p.root_turn_id!==turn)))return false;
        if(previous){
          if(history.prior!==previous.digest||lease.issued!==old!.issued||history.namespace!==previous.namespace||
            q.input.some((i:Json)=>i.type==="configuration_update"||i.type==="additional_tools"))return false;
        }else if(!codeMode(q,history.namespace,lease.video))return lease.issued.size?false:undefined;
        const bindings=this.#bindings(lease,history);
        if(bindings.length!==lease.issued.size||bindings.some(b=>!b.output))return false;
        const draft=wsProjection(q,sent,budget,previous,bindings,lease.window,
          (call,receipt)=>this.#store!.restore(call,receipt),lease.video?videoHint:hint);
        if(!draft)return false;
        const {groups,clips,decoded,settings,expires}=draft;
        const next={attempt,settings,digest:history.digest,cutoff:lease.scope.cutoff,namespace:history.namespace,
          frames:draft.frames,pixels:draft.pixels,videoBytes:draft.videoBytes,
          issued:bindings.length,groups,clips,decoded,actions:(previous?.actions??0)+1};
        const delivered=draft.window?this.#delivery(lease,attempt,draft.window):undefined;
        let published=false,finished=false;
        return {raw:draft.raw,counts:draft.counts,next,commit:()=>{
          if(published||expires<=Date.now()||this.#latest.get(thread)!==attempt||
              !this.#valid(lease)||lease.issued.size!==next.issued)return false;
          try {
            const now=audioHistory(this.#home,thread,turn,lease.account,-1);
            if(now.scope.window!==lease.scope.window||now.digest!==next.digest||
                now.namespace!==next.namespace)return false;
          } catch { return false; }
          return published=this.#publish(lease,attempt);
        },complete:()=>{
          if(finished||!published||this.#leases.get(thread)!==lease||
              this.#latest.get(thread)!==attempt||!this.#valid(lease))return false;
          finished=true;
          return delivered?delivered():true;
        }};
      } catch { return false; }
    };
  }

  // Run after normal image/log rewriting, on both buffered and streamed JSON.
  // Save only the issued receipts. Never identify an owner by scanning text.
  async start(peer: Peer|null,q:Json) {
    if(peer?.host!=="codex"||!peer.turn)return;
    const attempt=this.#begin(peer,peer.turn);
    if(q.previous_response_id||!Array.isArray(q.input)||!q.stream||q.model!==model){
      this.#leases.delete(peer.session);
      return;
    }
    try {
      const state=await this.#eligible(peer,peer.turn,q);
      if(!state||!codeMode(q,state.history.namespace,state.lease.video)){
        if(this.#latest.get(peer.session)===attempt)this.#leases.delete(peer.session);
        return;
      }
      const {lease,history}=state;
      const original=q.input;
      const instruction=lease.video?videoHint:hint;
      const hintBytes=Buffer.byteLength(JSON.stringify(instruction))+1;
      const bindings=this.#bindings(lease,history);
      return (sent:Json,report:Json,length:number,budget:number,target=budget):AudioEdit|undefined=>{
        if(report.skipped||report.historyUnavailable||report.unknown||!Array.isArray(sent.input)||
          !this.#valid(lease)||length>budget)return;
        const output=projectAudio(original,sent.input,bindings,(call,receipt)=>this.#store!.restore(call,receipt),
          Math.max(0,budget-length-hintBytes),lease.window,Math.max(0,target-length-hintBytes));
        // Do not advertise or arm a reader when existing media prevents
        // delivery. A validated outstanding receipt can still explain why.
        if(output.unknownMedia&&output.input===sent.input)return;
        const input=output.input.slice();
        // Keep the hint stable relative to the current turn instead of
        // modifying instructions for unrelated earlier turns.
        const at=input.findLastIndex(item=>item?.role==="user");
        if(at<0)return;
        if(!output.unknownMedia)input.splice(at,0,instruction);
        const raw=Buffer.from(JSON.stringify({...sent,input}));
        if(raw.length>budget)return;
        const {groups,clips,bytes,missing,omitted,reason,frames,pixels,decoded}=output;
        const complete=output.next?this.#delivery(lease,attempt,output.next):undefined;
        return {raw,counts:{groups,clips,bytes,missing,omitted,reason,
          ...(lease.video?{frames,pixels,decoded}:{})},complete,commit:()=>{
          if(!this.#valid(lease)||this.#latest.get(peer.session)!==attempt||output.expires<=Date.now())return false;
          if(groups){
            try {
              const latest=audioHistory(this.#home,lease.cap.thread,lease.cap.turn,lease.account);
              if(latest.scope.window!==lease.scope.window||latest.scope.cutoff!==lease.scope.cutoff||
                 !codeMode(q,latest.namespace,lease.video)||bindings.some(b=>b.output&&
                   actionDigest(latest.calls.get(b.call.call)!.item)!==b.action))return false;
            } catch { return false; }
          }
          return output.unknownMedia || this.#publish(lease,attempt);
        }};
      };
    } catch { return; }
  }

  close(){
    this.#latest.clear();
    this.#leases.clear();
    this.#store?.close();
    this.#store=undefined;
    this.#video?.close();
    this.#video=undefined;
  }
}
