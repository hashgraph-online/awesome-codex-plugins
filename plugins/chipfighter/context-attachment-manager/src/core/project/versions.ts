import { randomUUID } from "node:crypto";
import { lstatSync, mkdirSync, unlinkSync } from "node:fs";
import { join } from "node:path";
import { blobHashes, blobPath, checkRoot, cleanupStaging, pinInbox, type Staged } from "./blobs.ts";
import type { Catalog } from "./database.ts";
import { grant, member, readable, type Member } from "./participants.ts";
import { inboxStamp, publishable, watchSettings } from "./watch-contract.ts";
import { fields, label, requireAccess, requireInput, validateSharing } from "./policy.ts";
import { ownerClear, restrictReview, withdrawReviews } from "./review-access.ts";
import { projectHosts, ProjectError, type Choice, type Decision, type Kind, type Management, type Publication, type ProjectHost,
  type ProjectIdentity, type Revision } from "./types.ts";

export function choose(c: Catalog, input: Choice, m?: Member): Decision {
  fields(input,["slot","id","base","note"]);
  const slot = label(input.slot,60), note = label(input.note ?? "",240,true);
  const {id,base} = input;
  requireInput(typeof id === "string" && Number.isSafeInteger(base) && base >= 0);
  if (m) requireAccess(m.access.decide);
  const current = c.choice(slot);
  if (id) {
    const selected = c.version(id).item;
    requireAccess(!selected.reviewOnly);
    if (m) requireAccess(readable(m,selected));
  } else requireInput(current?.id, "No current decision to clear.");
  if (m && current?.id) requireAccess(readable(m,c.version(current.id).item));
  // A cancellation still advances the revision. A delayed first write
  // cannot restore a choice somebody else made and then explicitly cleared.
  if (base !== (current?.revision ?? 0)) {
    const message = current && !current.id
      ? "This decision was cleared at revision " + current.revision + ". Confirm the new choice before changing it."
      : "The decision changed. Refresh the catalog and review it before choosing again.";
    throw new ProjectError("conflict",message);
  }
  if (!current?.id && c.decisions().filter(d=>d.id).length >= 64)
    throw new ProjectError("quota","Clear an active selection before adding another.");
  if (current && current.id === id && current.note === note) return current;
  const item: Decision = {slot,id,revision:(current?.revision ?? 0) + 1,note,by:m?.host ?? "owner",at:Date.now()};
  c.db.prepare("INSERT INTO choices(slot,revision,id,data) VALUES(?,?,?,?)")
    .run(slot,item.revision,id,JSON.stringify(item));
  c.db.prepare("DELETE FROM choices WHERE slot=? AND revision<=?").run(slot,item.revision-100);
  return item;
}

function collect(c: Catalog) {
  cleanupStaging(c.dir);
  const used = new Set(c.db.prepare("SELECT DISTINCT hash FROM versions").all().map(r=>String(r.hash)));
  for (const hash of blobHashes(c.dir)) if (!used.has(hash)) unlinkSync(blobPath(c.dir,hash));
}
export function administer(c: Catalog, input: Management) {
  fields(input,["op","enabled","key","access","id","sharing","slot","note","base","bytes","create"]);
  switch (input.op) {
    case "clearReview":
      fields(input,["op","key","base"]);
      ownerClear(c,input.key,input.base);
      break;
    case "decide": {
      const {op,...choice} = input;
      choose(c,choice);
      break;
    }
    case "enable": {
      fields(input,["op","enabled"]);
      requireInput(typeof input.enabled === "boolean");
      if (!input.enabled) {
        withdrawReviews(c);
        c.db.exec("DELETE FROM participants; DELETE FROM recent");
      }
      c.db.prepare("UPDATE config SET enabled=?, generation=generation+1").run(+input.enabled);
      break;
    }
    case "inbox": {
      fields(input,["op","enabled","create"]);
      requireInput(typeof input.enabled === "boolean" && (input.create === undefined || typeof input.create === "boolean" && input.enabled));
      let pin = null;
      if (input.enabled) {
        if (process.platform !== "win32" && process.platform !== "linux")
          throw new ProjectError("unavailable","Import files manually on this system. The inbox needs Windows or Linux.");
        if (input.create) {
          const inbox = join(c.pin.path,"CAM-Inbox");
          checkRoot(c.pin);
          if (!lstatSync(inbox,{throwIfNoEntry:false})) mkdirSync(inbox,{mode:0o700});
          checkRoot(c.pin);
        }
        try { pin = pinInbox(c.pin); }
        catch { throw new ProjectError("unavailable","Create a local CAM-Inbox folder in this project first."); }
      }
      c.db.prepare("UPDATE config SET inbox=?, generation=generation+1").run(pin ? JSON.stringify(pin) : null);
      break;
    }
    case "quota":
      fields(input,["op","bytes"]);
      requireInput(Number.isSafeInteger(input.bytes) && input.bytes >= 64*1024**2 && input.bytes <= 256*1024**3);
      if (c.used() > input.bytes) throw new ProjectError("quota","The project already exceeds this limit.");
      c.db.prepare("UPDATE config SET quota=?").run(input.bytes);
      break;
    case "access":
      fields(input,["op","key","access"]);
      grant(c,input.key,input.access);
      break;
    case "share": {
      fields(input,["op","id","sharing"]);
      const {item} = c.version(input.id);
      validateSharing(input.sharing,item.kind);
      if (item.reviewOnly) {
        restrictReview(c,item.id,input.sharing.hosts);
        c.db.prepare("UPDATE versions SET epoch=? WHERE id=?").run(randomUUID(),item.id);
        break;
      }
      c.db.prepare("UPDATE versions SET data=?, epoch=? WHERE id=?")
        .run(JSON.stringify({...item,sharing:input.sharing}),randomUUID(),item.id);
      break;
    }
    case "forget": {
      fields(input,["op","id"]);
      const {item} = c.version(input.id);
      if (c.decisions().some(d=>d.id === item.id))
        throw new ProjectError("conflict","Change or clear the current selection before removing this version.");
      c.db.prepare("DELETE FROM choices WHERE id=?").run(item.id);
      withdrawReviews(c,item.id);
      c.db.prepare("DELETE FROM versions WHERE id=?").run(item.id);
      // Physical deletion is separate. If the commit is interrupted no
      // surviving version can point at a file we already removed.
      break;
    }
    case "gc":
      fields(input,["op"]);
      collect(c);
      break;
    default:
      throw new ProjectError("invalid","Unknown project operation.");
  }
}

export function publisher(c: Catalog, who: ProjectIdentity, kind: Kind, asset?: string, file?: string) {
  const m = member(c,who), {inbox,generation} = c.config();
  requireAccess(inbox && publishable(m.host,m.access.publish,watchSettings(c)).includes(kind));
  checkRoot(inbox);
  const prev = asset ? c.latest(asset) : null;
  if (prev) requireAccess(!prev.item.reviewOnly && prev.item.kind === kind && readable(m,prev.item) && !prev.item.sharing.limit);
  const stamp = file && inboxStamp(inbox,file);
  return {inbox,stamp,token:[m.epoch,generation,prev?.epoch,stamp].join("/")};
}

export function commitVersion(c: Catalog, input: Publication, kind: Kind, staged: Staged, who?: ProjectIdentity, audience?: ProjectHost[]): Revision {
  const prev = input.asset ? c.latest(input.asset).item : null;
  requireAccess(!prev?.reviewOnly);
  requireInput(!prev || prev.kind === kind, "Versions of an asset must have the same media type.");
  const title = label(input.title ?? prev?.title ?? input.file,120);
  if (prev && c.version(prev.id).hash === staged.hash && prev.title === title) {
    staged.commit();
    return prev;
  }
  const {db} = c;
  if (Number(db.prepare("SELECT count(*) n FROM versions").get()!.n) >= 10000)
    throw new ProjectError("quota","The project version limit was reached.");
  const known = db.prepare("SELECT 1 FROM versions WHERE hash=? LIMIT 1").get(staged.hash);
  if (!known && c.used() + staged.bytes > c.config().quota)
    throw new ProjectError("quota","Project storage is full. Remove unused versions or increase the limit.");
  const asset = prev?.asset ?? "A-" + randomUUID();
  const next = db.prepare("INSERT INTO assets VALUES(?,1) ON CONFLICT(asset) DO UPDATE SET last=last+1 RETURNING last").get(asset)!;
  // Owner uploads are private. A new publication from the dedicated inbox is
  // shared with permitted readers. A follow-up cannot widen an item's scope.
  const item: Revision = {
    id:"V-" + randomUUID(),asset,title,version:Number(next.last),kind,mime:staged.mime,bytes:staged.bytes,
    source:who?.host ?? "owner",at:Date.now(),
    sharing:audience ? {hosts:audience.filter(h=>!prev || prev.sharing.hosts.includes(h)),limit:prev?.sharing.limit}
      : who ? (prev?.sharing ?? {hosts:[...projectHosts]}) : {hosts:[]},
  };
  staged.commit();
  db.prepare("INSERT INTO versions(id,asset,hash,bytes,data,epoch) VALUES(?,?,?,?,?,?)")
    .run(item.id,asset,staged.hash,staged.bytes,JSON.stringify(item),randomUUID());
  return item;
}
