// Only an active selection can make an automatic snapshot visible. Keep the
// ordinary ACL empty even while shared, so older workers see a private image.
import type { SharedReview } from "../review/types.ts";
import type { Catalog, PeerRow } from "./database.ts";
import { requireAccess, requireInput } from "./policy.ts";
import { ProjectError, type Access, type ProjectHost, type Revision } from "./types.ts";

export const reviewSchema = `
CREATE TABLE IF NOT EXISTS reviews (
  key TEXT PRIMARY KEY, revision INTEGER NOT NULL, id TEXT REFERENCES versions(id) ON DELETE SET NULL,
  writer TEXT NOT NULL, data TEXT, sources TEXT, hosts TEXT
) STRICT;
CREATE INDEX IF NOT EXISTS reviews_id ON reviews(id);
CREATE TRIGGER IF NOT EXISTS review_private BEFORE UPDATE OF data ON versions
WHEN json_extract(OLD.data,'$.reviewOnly')=1 AND
  (json_extract(NEW.data,'$.reviewOnly') IS NOT 1 OR json_array_length(NEW.data,'$.sharing.hosts') IS NOT 0)
BEGIN SELECT RAISE(ABORT,'Private review image'); END;
`;

export type Source = { key:string; epoch:string; publish:boolean };
export type Entry = { review:SharedReview; sources:Source[]; hosts:ProjectHost[] | null; writer:string };

export function hasReviews(c: Catalog) {
  return !!c.db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reviews'").get();
}

export function approved(a: Access | null | undefined): a is Access & {review:true} {
  return a?.review === true && a.read.includes("image") && a.list.includes("image") && a.expires > Date.now();
}

function permits(a: Access | null | undefined, source: Source) {
  return approved(a) && a.decide && (!source.publish || a.publish.includes("image"));
}

export function entries(c: Catalog, host?: ProjectHost): Entry[] {
  if (!hasReviews(c)) return [];
  const peers = new Map<string,PeerRow | null>();
  const current = (source: Source) => {
    if (!peers.has(source.key)) peers.set(source.key,c.peer(source.key));
    const peer = peers.get(source.key);
    return peer?.epoch === source.epoch && permits(peer.item.access,source);
  };
  const results: Entry[] = [];
  const sql = `SELECT r.*,v.data AS version FROM reviews r JOIN versions v ON r.id=v.id
    ORDER BY json_extract(r.data,'$.at') DESC,r.rowid DESC`;
  for (const row of c.db.prepare(sql).iterate()) {
    const v: Revision = JSON.parse(String(row.version));
    const hosts: ProjectHost[] | null = row.hosts ? JSON.parse(String(row.hosts)) : null;
    if (v.kind !== "image" || v.sharing.limit || !!v.reviewOnly !== !!hosts ||
        host && !(hosts ?? v.sharing.hosts).includes(host)) continue;
    const sources: Source[] = JSON.parse(String(row.sources));
    if (!sources.length || !sources.every(current)) continue;
    results.push({review:JSON.parse(String(row.data)),sources,hosts,writer:String(row.writer)});
  }
  return results;
}

// Retain only a tombstone. A delayed first publication cannot recreate a
// withdrawn selection, including after revocation, a restart or forgetting.
export function withdraw(c: Catalog, key: string, writer = "") {
  c.db.prepare("UPDATE reviews SET id=NULL,data=NULL,sources=NULL,hosts=NULL,writer=? WHERE key=?").run(writer,key);
}

export function withdrawReviews(c: Catalog, id?: string) {
  if (!hasReviews(c)) return;
  c.db.prepare("UPDATE reviews SET id=NULL,data=NULL,sources=NULL,hosts=NULL,writer='' WHERE id IS NOT NULL AND (? IS NULL OR id=?)")
    .run(id ?? null,id ?? null);
}

export function reserveReview(c: Catalog) {
  const keys = c.db.prepare("SELECT key FROM reviews WHERE id IS NOT NULL").all();
  if (keys.length < 64) return;
  // Expiry is checked on reads without mutating the database. Reclaim
  // those slots when the next new selection needs one.
  const active = new Set(entries(c).map(r=>r.review.key));
  if (active.size >= 64) throw new ProjectError("quota","Withdraw a selection before adding another.");
  for (const row of keys) if (!active.has(String(row.key))) withdraw(c,String(row.key));
}

export function ownerClear(c: Catalog, key: string, base: number) {
  requireInput(typeof key === "string" && Number.isSafeInteger(base) && base > 0);
  const row = hasReviews(c) && c.db.prepare("SELECT revision FROM reviews WHERE key=? AND id IS NOT NULL").get(key);
  if (!row || row.revision !== base) throw new ProjectError("conflict","Refresh the review before withdrawing it.");
  withdraw(c,key);
}

export function restrictReview(c: Catalog, id: string, hosts: ProjectHost[]) {
  requireAccess(entries(c).some(r=>r.review.id === id && r.hosts));
  c.db.prepare("UPDATE reviews SET hosts=? WHERE id=?").run(JSON.stringify(hosts),id);
}

// A renewal may keep a continuous grant. Dropping any required permission,
// expiring or being removed permanently withdraws contributions under it.
export function refreshSource(c: Catalog, old: PeerRow) {
  if (!hasReviews(c)) return;
  const next = c.peer(old.item.key);
  for (const row of c.db.prepare("SELECT key,id,sources FROM reviews WHERE id IS NOT NULL").all()) {
    const sources: Source[] = JSON.parse(String(row.sources));
    const source = sources.find(s=>s.key === old.item.key);
    if (!source) continue;
    if (!next || source.epoch !== old.epoch || !permits(old.item.access,source) || !permits(next.item.access,source)) {
      withdraw(c,String(row.key));
    } else {
      source.epoch = next.epoch;
      c.db.prepare("UPDATE reviews SET sources=? WHERE key=?").run(JSON.stringify(sources),row.key);
    }
  }
}
