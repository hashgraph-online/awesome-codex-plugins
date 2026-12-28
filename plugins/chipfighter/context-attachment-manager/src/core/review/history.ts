// Build the local review by replaying observed, host-authored turns. The
// index is only a set of locators. Each lookup validates the original again.
import { seal } from "../handoff/store.ts";
import { basename } from "node:path";
import { forgetReview } from "../handoff/match.ts";
import { parseReview } from "./intent.ts";
import { applyReview } from "./reduce.ts";
import { keys, named } from "./reconcile-text.ts";
import { continuesAfter, crossQuestion, describesWork, hasChange, recallQuestion, reviewPrompt,
  sameSubject, subjectMatches, visualAnchor, withdrawSharing } from "./route.ts";
import type { Index, Pointer, ReviewIndex, Track } from "./index.ts";
import type { ReviewIntent, ReviewSession, ReviewState, ReviewTurn } from "./types.ts";

type Local = {
  store:ReviewIndex; actor:string; session:string; current:ReviewTurn; view:ReviewSession;
  load:(id:string)=>ReviewSession|null; now:number;
};
export type Candidate = {track:Track; state:ReviewState};
export type Query = { local?:Candidate; withdraw?:Candidate; ambiguous?:boolean; changed?:boolean; linked?:boolean; detached?:boolean };
const marker = (c:Local,id:string,t:ReviewTurn) =>
  seal(c.store.key,"turn",c.store.id,c.actor,id,t.id,t.promptId);
function pointer(c:Local,session:string,view:ReviewSession,t:ReviewTurn):Pointer {
  const turn=marker(c,session,t);
  return {session,turn,proof:seal(c.store.key,"input",turn,view.owner,t.prompt,
    t.pictures.map(p=>[p.id,p.digest,p.supported]))};
}

function intentAt(src:ReviewSession,index:number) {
  const row=src.turns[index],prev=src.turns[index-1];
  return reviewPrompt(row.prompt,prev?.complete && continuesAfter(prev) ? prev.reply : undefined);
}

function replay(c:Local,track:Track) {
  let state:ReviewState|null=null;
  const cursors=new Map<string,number>();
  const sources=new Map<string,ReviewSession>();
  for (const w of track.turns) {
    let src=sources.get(w.session);
    if (!src) {
      src=(w.session===c.session ? c.view : c.load(w.session)) ?? undefined;
      if (!src || src.project!==c.view.project) return;
      sources.set(w.session,src);
    }
    const from=cursors.get(w.session) ?? 0;
    const index=src.turns.findIndex((t,i)=>i>=from && marker(c,w.session,t)===w.turn);
    if (index<0) return;
    const row=src.turns[index];
    const sameTask=src===c.view && row.id===c.current.id && !!row.promptId && !!c.current.promptId;
    if ((!row.complete && row!==c.current && !sameTask) || pointer(c,w.session,src,row).proof!==w.proof) return;
    cursors.set(w.session,index+1);
    const input=intentAt(src,index);
    if (input.kind==="private" || input.kind==="fresh") return;
    state=applyReview(state,row,input,row.reply && row.complete ? parseReview(row.reply,"assistant") : undefined);
  }
  if (!state) return;
  // A missing witness is never evidence that the original decision still
  // stands. A later unobserved edit (for example a steering message) blocks
  // recall. Do not apply it without a verified request.
  for (const [id,src] of sources) {
    for (let i=cursors.get(id)!;i<src.turns.length;i++) {
      const row=src.turns[i];
      if (row===c.current) break;
      const d=intentAt(src,i);
      if (d.kind==="private" || d.kind==="fresh") return;
      if (row.pictures.length && !hasChange(d)) break;
      if (!hasChange(d)) continue;
      if (d.subject && state.subject && !subjectMatches(d.subject,state)) continue;
      if (!visualAnchor(row.prompt) && !continuesAfter(src.turns[i-1])) continue;
      if (!d.query || d.choice || d.updates.length) return;
    }
  }
  if (track.conflict) {
    state.uncertain=true;
    delete state.taskUncertain;
  }
  return {track,state};
}

function keep(index:Index,track:Track) {
  index.tracks=[track,...index.tracks.filter(t=>t.key!==track.key)].slice(0,32);
}

function link(track:Track,session:string) {
  delete track.seen[session];
  track.seen[session]=track.revision;
  const keys=Object.keys(track.seen);
  if (keys.length>32) delete track.seen[keys[0]];
}

export function noteDelivered(store:ReviewIndex,now:number,key:string,revision:number,session:string) {
  const index=store.load(now), track=index.tracks.find(t=>t.key===key);
  if (!track || track.revision!==revision || track.seen[session]===revision) return;
  link(track,session);
  store.save(index);
}

// A new chat may start with a progress report instead of a question.
// Only associate a pair of *named*, independently matched observations.
// Neither "fixed the first two" nor a lone "looks fine" is sufficient.
function progressReport(input:ReviewIntent) {
  return !input.query && !input.choice && !input.focus && !input.uncertain && !input.subject &&
    input.updates.some(u=>u.op==="done") && input.updates.some(u=>u.op==="reopen") &&
    input.updates.every(u=>(u.op==="done" || u.op==="reopen") &&
      !u.items && !u.scope && u.text && keys(u.text).length>0);
}
function matchesReport(state:ReviewState,input:ReviewIntent) {
  if (state.choice===null || state.choice!==state.focus || state.cleared || state.uncertain) return false;
  const group=state.items.filter(t=>t.origin===state.choice && t.status!=="dropped");
  const matched=new Set<number>();
  for (const change of input.updates) {
    const hits=named(group,change.text!);
    if (!hits || hits.length!==1 || matched.has(hits[0].number)) return false;
    matched.add(hits[0].number);
  }
  return matched.size>=2;
}

// A user may pick a picture which an assistant generated in its last
// completed reply. No file scan or search of other conversations is needed.
function seed(c:Local, current:Pointer, query:ReviewIntent) {
  const at=c.view.turns.indexOf(c.current);
  const prior=c.view.turns[at-1];
  const pointers:Pointer[]=[];
  if (!c.current.pictures.length && (query.choice || query.focus || query.updates.length)) {
    if (prior?.complete && continuesAfter(prior) && (prior.pictures.length || prior.outputs?.length))
      pointers.push(pointer(c,c.session,c.view,prior));
    else return;
  } else if (!c.current.pictures.length) return;
  pointers.push(current);
  const track:Track={
    actor:c.actor,key:seal(c.store.key,"review",c.store.id,c.actor,current.turn,current.proof),
    turns:pointers,seen:{[c.session]:1},at:c.now,revision:1,
  };
  return replay(c,track);
}

// Never route a reply to the globally most recent conversation. A fresh
// session needs a direct question or an exact subject, and one unique match.
export function localReview(c:Local,input:ReviewIntent,observe:boolean):Query {
  const index=c.store.load(c.now);
  const tracks=index.tracks.filter(t=>t.actor===c.actor);
  const filtered=tracks.filter(t=>t.seen[c.session]!==undefined);
  const current=pointer(c,c.session,c.view,c.current);
  const first=filtered.find(t=>t.turns.some(w=>w.turn===current.turn));
  const previous=c.view.turns[c.view.turns.indexOf(c.current)-1];
  const forget=forgetReview(c.current.prompt);
  const withdrawal=forget || withdrawSharing(c.current.prompt);
  if (input.kind==="private" || input.kind==="fresh" || withdrawal) {
    const withdraw=withdrawal && filtered.length===1 && (!previous || continuesAfter(previous))
      ? replay(c,filtered[0]) : undefined;
    if (observe && filtered.length) {
      // Disconnect this conversation, without letting a consuming chat
      // erase unrelated work or the source's own conversation.
      index.tracks=index.tracks.filter(t=>!filtered.includes(t) ||
        !(forget && filtered.length===1) && !t.turns.some(w=>w.session===c.session));
      for (const t of filtered) delete t.seen[c.session];
      c.store.save(index);
    }
    return {detached:true,withdraw};
  }
  if (first) {
    const local=replay(c,first);
    return local ? {local,linked:true} : {detached:true};
  }
  if (input.kind==="none" && previous?.complete && continuesAfter(previous))
    input=reviewPrompt(c.current.prompt,previous.reply);
  const question=recallQuestion(c.current.prompt,input);
  const changes=hasChange(input);
  const remarks=!!input.remarks?.length;
  const incoming=c.current.pictures.length;
  const anchored=visualAnchor(c.current.prompt);
  const detached=!incoming && !anchored && !!previous && !continuesAfter(previous);
  if (detached || (!incoming && !question && !changes && !remarks && !input.focus)) return {detached:true};
  let pick:Candidate|undefined;
  const fresh=!filtered.length;
  const named=!!input.subject;
  const search=question && crossQuestion(c.current.prompt,input);
  const report=fresh && !previous && !incoming && progressReport(input);
  const candidates=(!incoming && (search || named && changes || report)) ? tracks : filtered;
  const matches:Candidate[]=[];
  for (const track of candidates) {
    const linked=track.seen[c.session]!==undefined;
    if (!linked && (incoming || !search && !(named && changes) && !report)) continue;
    if (incoming && !named && incoming>1 && !changes) break;
    const result=replay(c,track);
    if (!result) continue;
    const {state}=result;
    if (report && !matchesReport(state,input)) continue;
    if (!linked && !describesWork(state)) continue;
    // Assistant-written image notes cannot independently authorize opening
    // another session's unnamed work on a new visual inspection.
    const projectTitle=search && input.subject && !state.subject && !changes &&
      sameSubject(input.subject,basename(c.view.project));
    if (!linked && named && !state.subject && input.query==="inspect" && !projectTitle) continue;
    const match=projectTitle || subjectMatches(input.subject,state);
    if (!match && !(linked && !state.subject && !describesWork(state))) continue;
    if (incoming && !named && state.subject && !anchored && !changes && !previous) continue;
    matches.push(result);
  }
  if (matches.length>1) {
    const used=matches.filter(m=>m.track.seen[c.session]!==undefined);
    if (!fresh && used.length===1) pick=used[0];
    else return {ambiguous:true};
  } else pick=matches[0];
  if (!pick) {
    if (!observe || !incoming && !(changes || input.focus)) return {};
    const local=seed(c,current,input);
    if (!local) return {};
    // Don't supersede a prior work item on an unqualified upload.
    keep(index,local.track);
    c.store.save(index);
    return {local,changed:changes,linked:true};
  }
  const {track,state}=pick;
  const linked=track.seen[c.session]!==undefined;
  if (!observe) return {local:pick,linked};
  if (changes || incoming || remarks || input.focus && !question) {
    if (linked && track.seen[c.session]!==track.revision || track.turns.length>=80) {
      track.conflict=true;
      c.store.save(index);
      return {ambiguous:true};
    }
    if (!linked && !named && !question && !report || report && track.shared!==undefined) return {};
    if (track.conflict) {
      if (!input.choice || input.choice==="ambiguous") return {ambiguous:true};
      delete track.conflict;
    }
    const next=applyReview(state,c.current,input);
    if (!next) return {detached:true};
    track.turns.push(current);
    track.revision++;
    track.at=c.now;
    link(track,c.session);
    keep(index,track);
    c.store.save(index);
    return {local:{track,state:next},changed:changes && !report,linked};
  }
  return {local:pick,linked};
}

export function notePublished(store:ReviewIndex,now:number,candidate:Candidate,revision:number) {
  const index=store.load(now),track=index.tracks.find(t=>t.key===candidate.track.key);
  if (!track || track.revision!==candidate.track.revision) return false;
  track.shared=revision;
  store.save(index);
  candidate.track.shared=revision;
  return true;
}
