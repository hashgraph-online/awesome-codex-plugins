// A private, expiring set of local turn locators. No conversation text,
// image, label, file path, model output or active REF is written here.
import { randomUUID } from "node:crypto";
import { lstatSync, readFileSync, renameSync, unlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { THREAD_ID } from "../selection.ts";
import { handoffStore, lifetime, seal, type Host } from "../handoff/store.ts";

export type Pointer = { session:string; turn:string; proof:string };
export type Track = {
  key:string; actor:string; at:number; revision:number;
  turns:Pointer[]; seen:Record<string,number>;
  shared?:number;
  conflict?:boolean;
};
export type Index = { tracks:Track[] };
const digest = (s:unknown) => typeof s === "string" && /^[0-9a-f]{64}$/.test(s);
const count = (v:number) => Number.isSafeInteger(v) && v >= 0;
const session = (s:string) => typeof s === "string" && THREAD_ID.test(s);
function check(index:Index) {
  if (!Array.isArray(index?.tracks) || index.tracks.length > 32 ||
      !index.tracks.every(t => t && digest(t.key) && digest(t.actor) && count(t.at) &&
        count(t.revision) && (t.shared === undefined || count(t.shared)) &&
        t.seen && Object.entries(t.seen).length <= 32 &&
        Object.entries(t.seen).every(([id,v])=>session(id) && count(v)) &&
        Array.isArray(t.turns) && t.turns.length > 0 && t.turns.length <= 80 &&
        t.turns.every(w=>w && session(w.session) && digest(w.turn) && digest(w.proof))))
    throw Error("Invalid visual review index");
}

export function reviewIndex(root:string, project:string) {
  const store=handoffStore(root,project);
  if (!store) return null;
  const {id,key}=store;
  const path=join(root,"state","handoff",id+".review.json");
  function load(now:number):Index {
    const stat=lstatSync(path,{throwIfNoEntry:false});
    if (!stat) return {tracks:[]};
    if (!stat.isFile() || stat.nlink !== 1 || stat.size > 640*1024) throw Error("Invalid visual review file");
    const data=JSON.parse(readFileSync(path,"utf8"));
    if (data.version !== 1 || data.tag !== seal(key,"review-index-v1",id,data.index)) throw Error("Invalid review index");
    check(data.index);
    return {tracks:(data.index as Index).tracks.filter(t=>t.at <= now+30_000 && now-t.at <= lifetime)};
  }
  function save(index:Index) {
    if (handoffStore(root,project)?.id !== id) throw Error("Project changed");
    check(index);
    const raw=JSON.stringify({version:1,index,tag:seal(key,"review-index-v1",id,index)});
    if (Buffer.byteLength(raw)>640*1024) throw Error("Review index full");
    const temp=path+"."+randomUUID()+".tmp";
    writeFileSync(temp,raw,{flag:"wx",mode:0o600});
    try { renameSync(temp,path); }
    finally { try {unlinkSync(temp);} catch { /* already renamed */ } }
  }
  // Bind a conversation to the local installation, account, and physical
  // project. Sharing with a different agent uses an independent catalog grant.
  function actor(host:Host,subject:string,profile:string) {
    return seal(key,"review-principal",id,host,subject,profile);
  }
  return {id,key,load,save,actor};
}
export type ReviewIndex=NonNullable<ReturnType<typeof reviewIndex>>;

export function forgetReviews(store:ReviewIndex,session:string,now:number) {
  const index=store.load(now);
  const involved=index.tracks.filter(t=>t.turns.some(w=>w.session===session) || Object.hasOwn(t.seen,session));
  if (!involved.length) return;
  index.tracks=index.tracks.filter(t=>!t.turns.some(w=>w.session===session));
  for (const track of index.tracks) delete track.seen[session];
  store.save(index);
}
