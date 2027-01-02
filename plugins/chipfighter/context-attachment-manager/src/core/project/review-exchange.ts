// Host-only exchange. Never accepts a pathname, a transcript, a native
// session id or a caller-selected audience. A staged PNG is committed with
// its review under the same serialized metadata transaction.
import { Readable } from "node:stream";
import { privateOnly, safeField } from "../handoff/match.ts";
import type { SharedReview, ShareReview } from "../review/types.ts";
import { stageStream, type Staged } from "./blobs.ts";
import type { Catalog } from "./database.ts";
import { member, readable, type Member } from "./participants.ts";
import { fields, label, requireAccess, requireInput } from "./policy.ts";
import { approved, hasReviews, reserveReview, reviewSchema, withdraw } from "./review-access.ts";
import { projectHosts, ProjectError, type ProjectIdentity } from "./types.ts";
import { commitVersion } from "./versions.ts";

const file = "review.png";

function plain(s: string) {
  const text = label(s,160);
  requireInput(safeField(text) && !privateOnly(text));
  return text;
}

function proposal(input: ShareReview, png?: Buffer): ShareReview {
  fields(input,["key","base","subject","version","id","items","clear"]);
  const {key,base,version,id,clear} = input;
  requireInput(typeof key === "string" && /^(?:[a-f0-9]{16,64}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})$/i.test(key) &&
    Number.isSafeInteger(base) && base >= 0 && Number.isSafeInteger(version) && version > 0 &&
    (clear === undefined || typeof clear === "boolean") && Array.isArray(input.items) && input.items.length <= 64);
  if (clear) requireInput(!id && png === undefined && base > 0);
  else if (png !== undefined) requireInput(id === undefined && Buffer.isBuffer(png) && png.length > 0 && png.length <= 18 * 1024 ** 2);
  else requireInput(typeof id === "string" && !!id && id.length <= 128);
  const seen = new Set<number>();
  const items = Array.from(input.items,item=>{
    fields(item,["number","text","status"]);
    const {number,status} = item;
    requireInput(Number.isSafeInteger(number) && number > 0 && number <= 64 && !seen.has(number) &&
      ["open","verify","done","dropped"].includes(status));
    seen.add(number);
    return {number,text:plain(item.text),status};
  });
  return {key,base,subject:plain(input.subject),version,id,items,clear};
}

function writer(c: Catalog, who: ProjectIdentity, publish: boolean) {
  const m = member(c,who);
  requireAccess(approved(m.access) && m.access.decide && (!publish || m.access.publish.includes("image")));
  return m;
}

function conflict(): never {
  throw new ProjectError("conflict","The review changed. Refresh before saving.");
}

function commit(c: Catalog, m: Member, who: ProjectIdentity, input: ShareReview, staged?: Staged) {
  const {key,base,subject,version,items} = input;
  if (!hasReviews(c)) c.db.exec(reviewSchema);
  const row = c.db.prepare("SELECT id,revision,writer FROM reviews WHERE key=?").get(key);
  const entry = m.reviews().find(r=>r.review.key === key);
  const current = entry?.review;
  if (row && !entry) {
    if (!row.id && input.clear && row.revision === base && row.writer === m.key) return null;
    requireAccess(false);
  }
  if (input.clear) {
    requireAccess(entry && (entry.writer === m.key || entry.sources[0].key === m.key));
    if (base !== entry.review.revision) conflict();
    withdraw(c,key,m.key);
    return null;
  }

  const previous = current && c.version(current.id);
  let id = input.id;
  if (id) {
    const v = c.version(id).item;
    requireAccess(v.kind === "image" && !v.sharing.limit && readable(m,v) && (!v.reviewOnly || id === current?.id));
  } else if (previous?.item.reviewOnly && previous.hash === staged?.hash) {
    id = previous.item.id;
  }
  if (current && id === current.id && version === current.version && subject === current.subject &&
      JSON.stringify(items) === JSON.stringify(current.items) &&
      (base === current.revision || entry!.writer === m.key && base === current.revision - 1)) return current;
  if (base !== (current?.revision ?? 0)) conflict();
  if (!current) reserveReview(c);

  let hosts = entry?.hosts ?? null;
  if (!id) {
    requireInput(staged);
    hosts ??= previous?.item.sharing.hosts ?? [...projectHosts];
    const image = commitVersion(c,{file,title:subject.length <= 120 ? subject : file},"image",staged,who,[]);
    id = image.id;
    c.db.prepare("UPDATE versions SET data=? WHERE id=?").run(JSON.stringify({...image,reviewOnly:true}),id);
  } else if (id !== current?.id) hosts = null;

  const sources = entry?.sources ?? [];
  const source = sources.find(s=>s.key === m.key);
  if (source) source.publish ||= !!staged;
  else sources.push({key:m.key,epoch:m.epoch,publish:!!staged});
  const result: SharedReview = {key,revision:base+1,subject,version,id,by:m.host,at:Date.now(),items};
  c.db.prepare("INSERT OR REPLACE INTO reviews(key,revision,id,writer,data,sources,hosts) VALUES(?,?,?,?,?,?,?)")
    .run(key,result.revision,id,m.key,JSON.stringify(result),JSON.stringify(sources),hosts && JSON.stringify(hosts));
  return result;
}

export async function saveReview(c: Catalog, identity: ProjectIdentity, value: ShareReview, png?: Buffer): Promise<SharedReview | null> {
  const who = {...identity}, input = proposal(value,png);
  if (!png) return c.tx(()=>commit(c,writer(c,who,false),who,input));
  const prepare = () => {
    const m = writer(c,who,true);
    const visible = m.reviews().find(r=>r.review.key === input.key);
    if (!visible && hasReviews(c)) requireAccess(!c.db.prepare("SELECT 1 FROM reviews WHERE key=?").get(input.key));
    if (input.base > (visible?.review.revision ?? 0)) conflict();
    const id = visible?.review.id;
    return {m,id,epoch:id && c.version(id).epoch};
  };
  const expected = c.tx(prepare,true);
  const staged = await stageStream(c.dir,file,Readable.from([Buffer.from(png)])).catch(()=>{
    throw new ProjectError("invalid","Use a complete PNG for the selected version.");
  });
  try {
    return c.tx(()=>{
      const {m,id,epoch} = prepare();
      requireAccess(m.epoch === expected.m.epoch);
      if (id === expected.id && epoch !== expected.epoch) conflict();
      return commit(c,m,who,input,staged);
    });
  } finally { staged.discard(); }
}
