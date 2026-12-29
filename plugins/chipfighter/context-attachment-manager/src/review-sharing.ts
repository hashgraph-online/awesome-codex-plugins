// The project catalog is a separate, explicit opt-in. Local review
// locators and the PNG handoff setting cannot grant access to this path.
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { join,relative } from "node:path";
import { codexProject } from "./adapters/codex/media-scope.ts";
import type { Homes, Peer } from "./handoff-scope.ts";
import { LruCache } from "./core/memory.ts";
import { ProjectStore } from "./core/project/store.ts";
import type { ProjectIdentity } from "./core/project/types.ts";
import { sdkReview } from "./core/review/sdk.ts";
import { notePublished, type Query } from "./core/review/history.ts";
import { reconcile } from "./core/review/reconcile.ts";
import { continuesAfter, crossQuestion, hasChange, recallQuestion, reviewPrompt, sameSubject } from "./core/review/route.ts";
import type { ReviewIndex } from "./core/review/index.ts";
import type { ReviewIntent, ReviewSession, ReviewState, ReviewTurn, SharedReview, ShareReview } from "./core/review/types.ts";
import { seal } from "./core/handoff/store.ts";

const hash = (...parts:string[]) => createHash("sha256").update(JSON.stringify(["cam/project/v1",...parts])).digest("hex");
export type ReviewContext = {
  actor:string; store:ReviewIndex; current:ReviewTurn; view:ReviewSession;
  peer:Peer; token:string; now:number;
};

function caller(homes:Homes,c:ReviewContext):ProjectIdentity {
  const {view,peer:{session,host,account},token:turn}=c;
  const project=view.project;
  if (!view.owner) throw Error("Missing project owner");
  const actor=host==="codex" ? (() => {
    const p=codexProject(homes.codex,session);
    if (relative(project,p.project) || view.owner!.account!==account) throw Error("Different project");
    return p.actor;
  })() : host==="claude" ? hash(host,view.owner.user,view.owner.account) : hash(host,account!);
  return {project,session,turn,actor,host};
}
type Link={key:string;base:number;turn:string};

const turnKey=(c:ReviewContext,t:ReviewTurn)=>seal(c.store.key,"review-link",c.store.id,t.id,t.promptId,t.prompt);

// Unrelated requests can bypass the review coordinator entirely. Verify
// continuity from the delivered turn before using a cached conversation link.
function continues(c:ReviewContext,link:Link) {
  const turns=c.view.turns;
  for (let i=turns.indexOf(c.current)-1;i>=0;i--) {
    const t=turns[i];
    if (!t.complete || t.outputs?.length) return false;
    if (turnKey(c,t)===link.turn) return true;
    if (t.pictures.length || !continuesAfter(t) || reviewPrompt(t.prompt).kind!=="none") return false;
  }
  return false;
}

// A local replay can contain private feedback, old statuses and comments
// on other drafts. Only apply this turn's edits to the visible selection.
function feedback(state:ReviewState,origin:number,input:ReviewIntent,previous?:SharedReview) {
  const items=previous?.items ?? [];
  const next:ReviewState={pictures:state.pictures,choice:origin,focus:origin,
    items:items.map(item=>({...item,origin}))};
  reconcile(next,origin,input.updates,false);
  if (next.uncertain) return;
  // Preserve existing source numbers where possible, including gaps left
  // by earlier drafts. Never renumber an item already seen by a peer.
  let last=Math.max(0,...items.map(item=>item.number));
  for (const item of next.items.slice(items.length)) {
    const local=state.items.find(v=>v.origin===origin && v.text===item.text);
    item.number=Math.max(last+1,local?.number ?? 0);
    last=item.number;
  }
  return next.items.map(({origin,...item})=>item);
}

// After a successful merge the shared record can still include peer edits
// missing from the local transcript. Prefer the native references otherwise.
function missingEdits(state:ReviewState,review:SharedReview) {
  return review.items.some(item=>!state.items.some(v=>v.origin===review.version-1 &&
    v.number===item.number && v.text===item.text &&
    (v.status===item.status || v.status==="verify" && item.status==="open")));
}

export class ReviewSharing {
  private readonly linked=new LruCache<Link>(192);
  private readonly root:string;
  private readonly homes:Homes;
  constructor(root:string,homes:Homes) { this.root=root; this.homes=homes; }

  // Link a query to precisely the revision that was actually rendered.
  delivered(c:ReviewContext,r:SharedReview) {
    this.linked.set(c.actor+":"+c.peer.session,{key:r.key,base:r.revision,turn:turnKey(c,c.current)});
  }
  read(c:ReviewContext) {
    if (!existsSync(join(this.root,"state","projects","v1"))) return [];
    try {
      using project=new ProjectStore(this.root,c.view.project);
      return project.reviews(caller(this.homes,c));
    } catch { return []; }
  }

  async sync(c:ReviewContext,input:ReviewIntent,result:Query,initial:boolean,stillCurrent:()=>boolean) {
    const linkKey=c.actor+":"+c.peer.session;
    const cached=this.linked.get(linkKey);
    const prior=cached && continues(c,cached) ? cached : undefined;
    if (result.detached || result.ambiguous || cached && !prior || c.current.pictures.length ||
        result.local && result.local.track.key!==prior?.key) this.linked.delete(linkKey);
    if (result.ambiguous || result.detached && !result.withdraw) return;
    const local=result.withdraw ?? result.local;
    const ask=(prior || local ? recallQuestion : crossQuestion)(c.current.prompt,input);
    if (!ask && !result.changed && !prior && !result.withdraw) return;
    if (!existsSync(join(this.root,"state","projects","v1"))) return;
    try {
      const who=caller(this.homes,c);
      using project=new ProjectStore(this.root,who.project);
      const access=project.reviewAccess(who);
      if (!access) return;
      const all=project.reviews(who);
      if (local) {
        const {state,track}=local;
        if (track.actor!==c.actor) return;
        const previous=all.find(r=>r.key===track.key);
        const refreshed=previous && previous.key===prior?.key && previous.revision===prior.base;
        if (!initial || !access.decide || !result.changed && !result.withdraw) {
          if (previous && (previous.revision!==track.shared || missingEdits(state,previous))) return previous;
          return;
        }
        // Stop sharing revokes the source's own publication even if a peer
        // has just edited it. All ordinary edits require a known revision.
        if (previous && previous.revision!==track.shared && !refreshed && !result.withdraw) return previous;
        if (result.withdraw || input.choice==="clear") {
          if (!previous || !track.shared || !stillCurrent()) return;
          await project.saveReview(who,{key:track.key,base:previous.revision,version:previous.version,
            subject:previous.subject,items:[],clear:true});
          this.linked.delete(linkKey);
          notePublished(c.store,c.now,local,0);
          return;
        }
        const i=state.choice;
        if (i===null || state.focus!==i || state.cleared || input.uncertain ||
            state.uncertain && !(state.taskUncertain && refreshed)) return;
        if (!previous && (track.shared || !input.choice)) return;
        const version=i+1;
        const same=previous?.version===version;
        const items=feedback(state,i,input,same ? previous : undefined);
        if (!items) return;
        const update:ShareReview={key:track.key,base:previous?.revision ?? 0,version,
          subject:input.subject ?? previous?.subject ?? "Design",items};
        let png:Buffer|undefined;
        if (same) update.id=previous.id;
        else {
          if (!access.publish.includes("image") || !input.choice) return;
          const selected=state.pictures[i];
          // The assistant opening a local file does not give consent to
          // publish it. Only a user-supplied PNG can be published here.
          if (!selected.supported || selected.kind!=="upload") return;
          const data=selected.data?.();
          if (!data || data.length>24*1024**2) return;
          png=Buffer.from(data,"base64");
        }
        if (!stillCurrent()) return;
        const saved=await project.saveReview(who,update,png);
        notePublished(c.store,c.now,local,saved?.revision ?? 0);
        if (saved) this.delivered(c,saved);
        else this.linked.delete(linkKey);
        return;
      }
      if (c.current.pictures.length || !all.length) return;
      if (initial && hasChange(input) && prior && access.decide && stillCurrent()) {
        const previous=all.find(r=>r.key===prior.key);
        if (!previous || previous.revision!==prior.base || input.choice==="clear" ||
            input.subject && !sameSubject(input.subject,previous.subject)) return;
        const next=await sdkReview(project)(who,{user:c.current.prompt,previous:{key:prior.key,base:prior.base}});
        if (next) this.delivered(c,next); else this.linked.delete(linkKey);
        return next ?? undefined;
      }
      if (!ask) return;
      const matching=all.filter(r=>input.subject ? sameSubject(input.subject,r.subject) : !prior || r.key===prior.key);
      if (matching.length===1) return matching[0];
    } catch { /* No active project, denied or racing grants leave local review intact. */ }
  }

  revision(c:ReviewContext,review:SharedReview) {
    return seal(c.store.key,"project-review",c.store.id,c.actor,review);
  }
}
