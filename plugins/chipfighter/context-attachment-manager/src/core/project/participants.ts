// Disclosing that a project exists grants no access. Only list() can register
// a pending fingerprint. The owner must grant each host identity explicitly.
import { randomUUID } from "node:crypto";
import { isAbsolute, relative } from "node:path";
import { Catalog, digest, type PeerRow } from "./database.ts";
import { publishable, watchSettings } from "./watch-contract.ts";
import { fields, label, requireAccess, requireInput, validateAccess } from "./policy.ts";
import { approved, entries, refreshSource, type Entry } from "./review-access.ts";
import { kinds, projectHosts, ProjectError, type Access, type CatalogQuery, type Decision,
  type Listing, type Participant, type ProjectIdentity, type Revision } from "./types.ts";

export type Member = { key: string; host: ProjectIdentity["host"]; access: Access; epoch: string; reviews(): Entry[] };
export function memberKey(c: Catalog, who: ProjectIdentity) {
  requireAccess(who && typeof who.project === "string" && isAbsolute(who.project) && !relative(c.pin.path,who.project) &&
    projectHosts.includes(who.host) && [who.actor,who.session,who.turn].every(s=>typeof s==="string" && !!s.trim() && s.length<=256));
  return digest("project-peer", c.key, who.host, who.actor);
}
export const fingerprint = (key: string) => key.slice(0,16).toUpperCase();

function save(c: Catalog, item: Participant) {
  c.db.prepare("INSERT OR REPLACE INTO participants VALUES(?,?,?,?)").run(item.key,JSON.stringify(item),randomUUID(),item.requested);
}
function enabled(c: Catalog) {
  if (!c.config().enabled) throw new ProjectError("disabled","Project sharing is paused.");
}
export function grant(c: Catalog, key: string, access: Access | null) {
  requireInput(typeof key === "string");
  const peer = c.peer(key);
  if (!peer) throw new ProjectError("missing","No such project participant.");
  if (access === null) {
    c.db.prepare("DELETE FROM participants WHERE key=?").run(key);
  } else {
    enabled(c);
    validateAccess(access,Date.now());
    save(c,{ ...peer.item, access });
  }
  refreshSource(c,peer);
}
function active(c: Catalog, row: PeerRow | null, who: ProjectIdentity): Member | null {
  if (!row?.item.access || row.item.access.expires <= Date.now() || row.item.host !== who.host) return null;
  const {access} = row.item, {host} = who;
  // One snapshot per member, scoped to this transaction.
  let snapshot: Entry[] | undefined;
  return {key:row.item.key,host,access,epoch:row.epoch,
    reviews:()=>snapshot ??= approved(access) ? entries(c,host) : []};
}
export function member(c: Catalog, who: ProjectIdentity): Member {
  enabled(c);
  const current = active(c,c.peer(memberKey(c,who)),who);
  requireAccess(current);
  return current;
}
export function visible(m: Member, v: Revision): boolean {
  if (v.reviewOnly) return m.reviews().some(r=>r.review.id === v.id);
  return m.access.list.includes(v.kind) && v.sharing.hosts.includes(m.host);
}
export function readable(m: Member, v: Revision): boolean {
  return visible(m,v) && m.access.read.includes(v.kind);
}
export function visibleChoices(items: Revision[], latest: Decision[]) {
  const ids = new Set(items.map(v=>v.id));
  return latest.filter(d=>d.id && ids.has(d.id));
}

export function catalog(c: Catalog, who: ProjectIdentity, input: CatalogQuery): Listing {
  fields(input,["kind","query","offset"]);
  const {kind,offset=0} = input;
  const query = label(input.query ?? "",120,true).toLowerCase();
  requireInput((kind === undefined || kinds.includes(kind)) && Number.isSafeInteger(offset) && offset >= 0);
  const key = memberKey(c,who);
  // Ordinary lookups are read-only snapshots, including the last revision of
  // each decision. Never fall back to an older winner when a new one is private.
  const result = c.tx(() => {
    enabled(c);
    const m = active(c,c.peer(key),who);
    if (!m) return null;
    const selected = new Map<string,Decision[]>();
    const decisions: Decision[] = [];
    const activeReviews = !kind || kind === "image" ? m.reviews().map(r=>r.review) : [];
    const subjects = new Set(activeReviews.filter(r=>r.subject.toLowerCase().includes(query)).map(r=>r.id));
    const matches = (v: Revision) => visible(m,v) && (!kind || kind === v.kind) &&
      (!query || [v.title,v.asset,v.id].some(t=>t.toLowerCase().includes(query)) ||
        subjects.has(v.id) || selected.get(v.id)?.some(d=>d.slot.toLowerCase().includes(query)));
    for (const d of c.decisions()) {
      if (!d.id) continue;
      const item = c.version(d.id).item;
      if (!visible(m,item)) continue;
      const list = selected.get(d.id) ?? [];
      list.push(d);
      selected.set(d.id,list);
      if (matches(item)) decisions.push(d);
    }
    let skipped = 0, next: number | null = null;
    const versions: Listing["versions"] = [];
    const rows = c.db.prepare("SELECT data FROM versions ORDER BY seq DESC").iterate();
    for (const row of rows) {
      const item: Revision = JSON.parse(String(row.data));
      if (!matches(item) || skipped++ < offset) continue;
      if (versions.length === 40) { next = offset + versions.length; break; }
      const {sharing,...v} = item;
      versions.push({...v,readable:readable(m,item),limit:sharing.limit});
    }
    const publish = c.config().inbox ? publishable(m.host,m.access.publish,watchSettings(c)) : [];
    const reviews = activeReviews.filter(r=>versions.some(v=>v.id === r.id &&
      (!query || [r.subject,v.id,v.title,v.asset].some(s=>s.toLowerCase().includes(query)))));
    return {versions,decisions,next,write:{decide:m.access.decide,publish},...(reviews.length ? {reviews} : {})};
  },true);
  if (result) return result;
  // Commit the enrollment request before reporting pending approval. Never
  // overwrite a grant issued by a different process since the snapshot.
  c.tx(()=>{
    enabled(c);
    if (c.peer(key)) return;
    const now = Date.now();
    c.db.prepare("DELETE FROM participants WHERE at < ? AND json_extract(data,'$.access') IS NULL").run(now - 86_400_000);
    if (c.peers().length >= 64) throw new ProjectError("quota","The project participant list is full.");
    save(c,{key,host:who.host,fingerprint:fingerprint(key),requested:now,access:null});
  });
  throw new ProjectError("access","Owner approval required in the project panel. Match " + who.host + " " + fingerprint(key) + ".");
}
