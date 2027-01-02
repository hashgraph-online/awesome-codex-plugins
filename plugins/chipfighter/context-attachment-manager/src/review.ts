// Desktop review coordinator. Only the already verified request can select
// its home/session, and a second conversation never supplies a source id.
import { lstatSync, realpathSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import { nativeProject } from "./adapters/antigravity/native-project.ts";
import { agWire } from "./adapters/antigravity/handoff-native.ts";
import { currentLang } from "./adapters/codex/language.ts";
import { codexReview } from "./adapters/codex/review-source.ts";
import { wirePrompt, type Offer } from "./adapters/protocols/handoff.ts";
import { nativeReadBudget, reviewReadBytes } from "./core/handoff/native.ts";
import { newRef, verifyReceipt } from "./core/handoff/receipt.ts";
import { ReferenceReads } from "./core/handoff/reads.ts";
import { seal } from "./core/handoff/store.ts";
import { LruCache } from "./core/memory.ts";
import { displayLocal, displayShared, reviewBrief } from "./core/review/brief.ts";
import { localReview, noteDelivered, type Candidate } from "./core/review/history.ts";
import { reviewIndex } from "./core/review/index.ts";
import { reviewOriginals } from "./core/review/originals.ts";
import { continuesAfter, describesWork, hasChange, recallQuestion, reviewPrompt, shortAnswer } from "./core/review/route.ts";
import type { ReviewTurn } from "./core/review/types.ts";
import { actorFor, type Homes, type Peer } from "./handoff-scope.ts";
import { reviewNative } from "./review-native.ts";
import { ReviewSharing, type ReviewContext } from "./review-sharing.ts";

type Json=Record<string,any>;
type Wire=NonNullable<ReturnType<typeof wirePrompt>>;
type Grant={
  actor:string; token:string; promptId?:string; key:string; revision:string; brief:string; shared:boolean;
  refs:Map<string,number>; reads:ReferenceReads; local?:{key:string;revision:number;proof:string};
};
const who=(peer:Peer)=>peer.host+":"+peer.session;
const same=(a:string[],b:string[])=>a.length===b.length&&a.every((v,i)=>v===b[i]);

function fingerprint(c:ReviewContext,{track,state}:Candidate) {
  return seal(c.store.key,"local-review",c.store.id,c.actor,track.key,track.revision,
    state.choice,state.focus,state.items,state.uncertain,state.taskUncertain,state.cleared,state.subject,
    state.unresolved,state.lastBatch,state.remarks,state.reported,state.pictures.map(p=>[p.id,p.digest,p.supported]));
}
function claim(peer:Peer,token:string,row:ReviewTurn,marker:string,id:string,ids:string[]|undefined,
    c:ReviewContext,grant:Grant) {
  const {host,session}=peer;
  const call=host==="codex" ? row.calls?.find(entry=>entry.callId===id) : null;
  if (host==="codex" && (!call || !(call.name==="exec" || /(?:^|__)cam_view_image$/.test(call.name)))) return;
  const refs=verifyReceipt(marker,c.store.key,host,session,token,host==="antigravity"?"cam_view_image":call?.id ?? id);
  if (!refs || (ids && !same(ids,refs)) || (host!=="codex" && !ids)) return;
  if (host==="antigravity") {
    const receipts=row.receipts?.filter(r=>r.marker===marker);
    if (receipts?.length!==1 || !same(receipts[0].ids,refs)) return;
  }
  if (!grant.reads.allow(id,marker,refs,host==="antigravity")) return;
  return refs;
}

export class Reviews {
  private readonly root:string;
  private readonly homes:Homes;
  private readonly now:()=>number;
  private readonly active:(peer:Peer,token:string)=>boolean;
  private readonly grants=new LruCache<Grant>(64,g=>g.brief.length*2+3072);
  private readonly processed=new LruCache<true>(2048);
  private readonly sharing:ReviewSharing;

  constructor(root:string,homes:Homes,now:()=>number,active:(peer:Peer,token:string)=>boolean) {
    this.root=root;
    this.homes=homes;
    this.now=now;
    this.active=active;
    this.sharing=new ReviewSharing(root,homes);
  }
  end(host:Peer["host"],session:string) {
    this.grants.delete(host+":"+session);
  }

  private context(peer:Peer,token:string,json:Json,wire:Wire|null) {
    if (!this.active(peer,token)) return;
    const {host,session}=peer,home=this.homes[host];
    if (!home) return;
    const budget=nativeReadBudget(reviewReadBytes);
    const get=(id:string)=>host==="codex" ? codexReview(home,id,this.root,budget)
      : reviewNative(home,host,id,this.root,budget);
    const view=get(session),row=view?.turns.at(-1);
    if (!view?.owner || !row || (host==="claude"?row.promptId:row.id)!==token) return;
    if (row.complete || wire && (row.prompt!==wire.prompt || !same(row.pictures.map(p=>p.digest),wire.uploads))) return;
    const store=reviewIndex(this.root,view.project);
    if (!store) return;
    const principal=actorFor(peer,view,store.key,json);
    if (!principal) return;
    const info=lstatSync(home,{bigint:true});
    if (!info.isDirectory() || !info.ino) return;
    const actor=store.actor(host,principal,[realpathSync.native(home),info.dev,info.ino,info.birthtimeNs].join(":"));
    const cached=new Map([[session,view]]);
    const load=(id:string)=>{
      if (cached.has(id)) return cached.get(id)!;
      const previous=get(id);
      if (!previous || previous.project!==view.project || !previous.owner) return null;
      if (host!=="antigravity" && (previous.owner.user!==view.owner!.user || previous.owner.account!==view.owner!.account)) return null;
      cached.set(id,previous);
      return previous;
    };
    return {store,actor,current:row,view,session,peer,token,load,now:this.now(),budget};
  }

  async prepare(peer:Peer,token:string,json:Json,delta:boolean,available:number):Promise<(Offer & {shared:boolean})|null> {
    const {host,session}=peer,participant=who(peer);
    let grant=this.grants.get(participant);
    if (grant?.token!==token) { this.grants.delete(participant); grant=undefined; }
    if (!grant && delta) return null;
    const list=host==="codex" ? json.input : host==="claude" ? json.messages : json.request?.contents;
    if (!Array.isArray(list)) return null;
    const wire=delta ? null : host==="antigravity" ? agWire(list,list.at(-1)?.role==="model" && this.homes.antigravity
      ? ()=>nativeProject(this.homes.antigravity!,session)?.project : undefined) : wirePrompt(host,list);
    if ((!wire && !delta) || !grant && !wire?.initial) return null;
    let input=reviewPrompt(wire?.prompt ?? "");
    if (!grant && !wire?.uploads.length && input.kind==="none" && !shortAnswer(wire?.prompt ?? "")) return null;
    const question=!!wire && recallQuestion(wire.prompt,input);
    if (!grant && !question && !wire?.uploads.length && input.kind==="review" && !hasChange(input) &&
        !input.focus && !input.remarks?.length) return null;
    const starting=!grant;
    let c=this.context(peer,token,json,wire);
    // A native writer can commit a user event after its HTTP request
    // arrives. Never wait for a missing older source or a tool retry.
    if (!c && starting && host!=="codex") {
      for (const delay of host==="claude" ? [35,65,100,100] : [50,100,150,200]) {
        if (!this.active(peer,token)) return null;
        await sleep(delay);
        c=this.context(peer,token,json,wire);
        if (c) break;
      }
    }
    if (!c) return null;
    // A user can steer a single native Codex task several times. Only
    // actual new prompts can acquire a grant. Tool retries keep the old one.
    const key=participant+":"+token+":"+(c.current.promptId ?? "");
    if (grant && grant.promptId!==c.current.promptId) {
      this.grants.delete(participant);
      grant=undefined;
      if (!wire?.initial) return null;
    }
    const initial=!grant;
    if (initial) {
      if (this.processed.has(key)) return null;
      this.processed.set(key,true);
    }
    const ctx=c;
    if (!grant) {
      const prev=ctx.view.turns.at(-2);
      if (prev?.complete && continuesAfter(prev)) input=reviewPrompt(ctx.current.prompt,prev.reply);
      const resolved=localReview(ctx,input,true);
      if (ctx.budget.exceeded || !this.active(peer,token)) return null;
      const remote=await this.sharing.sync(ctx,input,resolved,true,()=>this.active(peer,token));
      const chosen=resolved.local;
      if (!question || !this.active(peer,token) || resolved.detached) return null;
      if (!remote && (!chosen || !describesWork(chosen.state))) return null;
      const display=remote ? displayShared(remote) : displayLocal(chosen!.state);
      if (!display) return null;
      if (chosen?.track.turns.some(w=>w.session!==session)) delete display.unresolved;
      const refs=new Map<string,number>();
      if (!remote) for (const i of reviewOriginals(chosen!.state,ctx.current.prompt)) {
        const ref=newRef();
        refs.set(ref,i);
        display.images.push({version:i+1,ref});
      }
      const brief=reviewBrief(currentLang(),host,display);
      if (!brief || Buffer.byteLength(brief)+512>available) return null;
      grant={token,promptId:ctx.current.promptId,actor:ctx.actor,key:remote?.key ?? chosen!.track.key,brief,shared:!!remote,refs,reads:new ReferenceReads(),
        local:chosen ? {key:chosen.track.key,revision:chosen.track.revision,proof:fingerprint(ctx,chosen)} : undefined,
        revision:remote ? this.sharing.revision(ctx,remote) : fingerprint(ctx,chosen!)};
      this.grants.set(participant,grant);
    }
    const access=grant;
    const check=()=>{
      if (this.grants.get(participant)!==access || !this.active(peer,token)) return;
      const live=this.context(peer,token,json,wire);
      if (!live || live.actor!==access.actor || live.current.promptId!==access.promptId) return;
      if (access.shared) {
        const row=this.sharing.read(live).find(r=>r.key===access.key);
        return row && this.sharing.revision(live,row)===access.revision ? {live,remote:row} : undefined;
      }
      const answer=localReview(live,reviewPrompt(live.current.prompt),false);
      if (!answer.local || live.budget.exceeded || answer.local.track.key!==access.key ||
          fingerprint(live,answer.local)!==access.revision) return;
      return {live,local:answer.local};
    };
    if (!initial && !check()) return null;
    let left=Math.min(24*1024**2,available-Buffer.byteLength(access.brief)-512);
    return {shared:access.shared,brief:access.brief,prompt:c.current.prompt,valid:()=>{ try {return !!check();} catch {return false;} },
      delivered:()=>{
        try {
          const answer=check();
          if (!answer) return;
          const {live,remote}=answer;
          if (remote) this.sharing.delivered(live,remote);
          if (access.local && access.local.key===access.key) {
            const match=answer.local ?? localReview(live,reviewPrompt(live.current.prompt),false).local;
            if (match && fingerprint(live,match)===access.local.proof)
              noteDelivered(live.store,live.now,access.local.key,access.local.revision,session);
          }
        }
        catch { /* Dropped grant. */ }
      },
      take:(marker,id,ids)=>{
        if (access.shared || !access.refs.size) return null;
        try {
          const answer=check();
          if (!answer?.local) return null;
          const refs=claim(peer,token,answer.live.current,marker,id,ids,answer.live,access);
          if (!refs) return null;
          const batch:{ref:string;data:string}[]=[];
          for (const ref of refs) {
            const slot=access.refs.get(ref);
            if (slot===undefined) return null;
            const data=answer.local.state.pictures[slot]?.data?.();
            if (!data || (left-=data.length+256)<0) return null;
            batch.push({ref,data});
          }
          access.reads.record(id,marker,refs);
          return batch;
        } catch {return null;}
      }};
  }
}
