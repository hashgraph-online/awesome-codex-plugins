// The owner opts into collection separately from allowing participants to
// publish. All mutations below run inside the catalog's write transaction.
import { join } from "node:path";
import type { ProjectRoot } from "../media/source.ts";
import { checkRoot, type Staged } from "./blobs.ts";
import { digest, type Catalog } from "./database.ts";
import { member, readable } from "./participants.ts";
import { requireAccess } from "./policy.ts";
import type { Kind, ProjectIdentity, Publication, Revision, WatchSettings } from "./types.ts";
import { commitVersion, publisher } from "./versions.ts";
import { hasWatchTable, inboxStamp, validateWatch, watchSettings } from "./watch-contract.ts";
export { inboxStamp, watchSchema, watchSettings } from "./watch-contract.ts";

export function configureWatch(c: Catalog, settings: WatchSettings | null): void {
  if (settings === null) {
    if (!hasWatchTable(c)) return;
    c.db.exec("DELETE FROM watch");
  } else {
    validateWatch(settings);
    const {enabled,inbox} = c.config();
    requireAccess(enabled && inbox && inbox.path === join(c.pin.path,"CAM-Inbox") && inbox.dev === c.pin.dev);
    checkRoot(inbox);
    c.db.prepare("INSERT OR REPLACE INTO watch VALUES(1,?)").run(JSON.stringify(settings));
  }
  c.db.exec("UPDATE config SET generation=generation+1");
}

export function originKey(inbox: ProjectRoot, file: string) {
  return digest("project-inbox",inbox.dev,inbox.ino,inbox.born,file);
}

export function commitInbox(c: Catalog, input: Publication, kind: Kind, staged: Staged, who?: ProjectIdentity,
    expectedStamp?: string): Revision {
  const {enabled,inbox} = c.config(), settings = watchSettings(c);
  requireAccess(enabled && inbox);
  const audience = settings && settings.kinds.includes(kind) ? settings.hosts : undefined;
  requireAccess(who || audience);
  if (!audience && !hasWatchTable(c)) return commitVersion(c,input,kind,staged,who);
  const origin = originKey(inbox,input.file), stamp = inboxStamp(inbox,input.file);
  requireAccess(!expectedStamp || stamp === expectedStamp);
  const previous = audience && c.db.prepare("SELECT revision,hash,asset FROM watch_files WHERE origin=?").get(origin);
  const prior = previous?.revision ? c.version(String(previous.revision)).item : undefined;
  // A deletion suppresses that save, but a subsequent edit should still
  // inherit an existing series and the owner's restrictions on it.
  let asset = input.asset ?? prior?.asset;
  if (!asset && previous && c.db.prepare("SELECT 1 FROM versions WHERE asset=? LIMIT 1").get(previous.asset))
    asset = String(previous.asset);
  if (who && audience) {
    requireAccess(audience.includes(who.host));
    // Implicit appends need exactly the same permissions as an explicit one.
    if (asset) publisher(c,who,kind,asset);
  }
  let item: Revision;
  if (prior && asset === prior.asset && previous?.hash === staged.hash) {
    if (who) requireAccess(readable(member(c,who),prior) && !prior.sharing.limit);
    staged.commit();
    item = prior;
  } else item = commitVersion(c,{...input,asset},kind,staged,who,audience);
  c.db.prepare("INSERT OR REPLACE INTO watch_files(origin,stamp,hash,asset,revision) VALUES(?,?,?,?,?)")
    .run(origin,stamp,staged.hash,item.asset,item.id);
  return item;
}
