// Discover opt-ins in CAM metadata only. In particular, a disabled catalog
// must not cause a stat, open or directory walk of its former project.
import { closeSync, constants, fstatSync, lstatSync, opendirSync, openSync, realpathSync } from "node:fs";
import { readdir } from "node:fs/promises";
import { isAbsolute, join, relative } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { setImmediate } from "node:timers/promises";
import type { ProjectRoot } from "../media/source.ts";
import { checkRoot, stageInbox, vaultDir } from "./blobs.ts";
import { application, Catalog, checkFiles, digest } from "./database.ts";
import { fileKind, requireAccess } from "./policy.ts";
import { type Kind, ProjectError } from "./types.ts";
import { commitInbox, inboxStamp, originKey, watchSettings } from "./watch.ts";

type Target = { key: string; pin: ProjectRoot };
function target(data: string, key: string, only?: string): Target | undefined {
  const file = join(vaultDir(data,key,false),"project.sqlite");
  checkFiles(file);
  const db = new DatabaseSync(file,{readOnly:true});
  try {
    db.exec("PRAGMA trusted_schema=OFF; PRAGMA busy_timeout=0");
    if (db.prepare("PRAGMA application_id").get()?.application_id !== application ||
        db.prepare("PRAGMA user_version").get()?.user_version !== 1) return;
    const row = db.prepare(`SELECT pin FROM config WHERE singleton=1 AND enabled=1 AND inbox IS NOT NULL
      AND EXISTS (SELECT 1 FROM watch WHERE singleton=1)`).get();
    if (!row) return;
    const pin = JSON.parse(String(row.pin)), {path,dev,ino,born} = pin;
    if (digest("cam/project/v1",path,dev,ino,born) === key && isAbsolute(path) &&
        (!only || !relative(path,only))) return {key,pin};
  } finally { db.close(); }
}

export async function* watchedProjects(data: string, only?: string) {
  if (!isAbsolute(data) || /^[\\/]{2}/.test(data)) return;
  let dir = data, keys: string[];
  try {
    for (const part of ["","state","projects","v1"]) {
      dir = join(dir,part);
      const info = lstatSync(dir);
      const mask = part === "projects" || part === "v1" ? 0o077 : 0o022;
      if (!info.isDirectory() || relative(dir,realpathSync.native(dir)) ||
          process.getuid && (info.uid !== process.getuid() || info.mode & mask)) return;
    }
    keys = await readdir(dir);
  } catch { return; }
  for (const key of keys) {
    if (!/^[0-9a-f]{64}$/.test(key)) continue;
    await setImmediate();
    try {
      const found = target(data,key,only);
      if (found) yield found;
    } catch { /* Busy, removed or still on an older schema. */ }
  }
}

type Pending = { stamp: string; after: number; failures: number };
type Queue = { generation: number; files: Map<string,Pending> };
type Ready = { file: string; kind: Kind; entry: Pending };
const settleMs = 1200;

function approved(c: Catalog, generation?: number) {
  const state = c.config(), {inbox} = state, settings = watchSettings(c);
  requireAccess(settings && state.enabled && inbox && inbox.path === join(c.pin.path,"CAM-Inbox") &&
    inbox.dev === c.pin.dev && (generation === undefined || generation === state.generation));
  checkRoot(inbox);
  return {inbox, generation:state.generation, settings};
}

// On Linux, keep both enumeration and lstat relative to the checked directory
// descriptor, even when the user renames a directory during a sweep.
function* entries(inbox: ProjectRoot) {
  const fd = process.platform === "linux"
    ? openSync(inbox.path,constants.O_RDONLY | constants.O_DIRECTORY | constants.O_NOFOLLOW) : undefined;
  try {
    let base = inbox;
    if (fd !== undefined) {
      const s = fstatSync(fd,{bigint:true});
      requireAccess(String(s.dev) === inbox.dev && String(s.ino) === inbox.ino && String(s.birthtimeNs) === inbox.born);
      base = {...inbox,path:"/proc/self/fd/"+fd};
    }
    const dir = opendirSync(base.path);
    try {
      checkRoot(inbox);
      for (let entry; (entry = dir.readSync());) yield {entry,base};
    } finally { dir.closeSync(); }
  } finally { if (fd !== undefined) closeSync(fd); }
}

// Only names and cheap metadata are probed here. Content is read exclusively
// by stageInbox, with both directory pins and the native snapshot checks.
function pending(c: Catalog, queue: Queue, now: number) {
  const {inbox, settings, generation} = c.tx(()=>approved(c),true);
  if (queue.generation !== generation) {
    queue.generation = generation;
    queue.files.clear();
  }
  const ready: Ready[] = [], seen = new Map<string,Pending>();
  // Do not hold a SQLite read lock over potentially slow directory I/O.
  const known = new Map(c.db.prepare("SELECT origin,stamp FROM watch_files").all().map(r=>[r.origin,r.stamp]));
  let count = 0;
  for (const {entry,base} of entries(inbox)) {
    if (++count % 64 === 0) c.tx(()=>approved(c,generation),true);
    if (!entry.isFile()) continue;
    const file = entry.name;
    let kind: Kind, stamp: string;
    try {
      kind = fileKind(file);
      if (!settings.kinds.includes(kind)) continue;
      stamp = inboxStamp(base,file);
    } catch { continue; }
    if (known.get(originKey(inbox,file)) === stamp) continue;
    const last = queue.files.get(file);
    if (last && last.stamp === stamp) {
      seen.set(file,last);
      if (now >= last.after && ready.length < 4) ready.push({file,kind,entry:last});
    } else seen.set(file,{stamp,after:now+settleMs,failures:0});
    if (seen.size >= 10_000) break;
  }
  checkRoot(inbox);
  queue.files = seen;
  return ready;
}

function unchanged(c: Catalog, generation: number, {file,kind,entry}: Ready) {
  const {inbox,settings} = approved(c,generation);
  requireAccess(settings.kinds.includes(kind) && inboxStamp(inbox,file) === entry.stamp);
  return inbox;
}

async function save(c: Catalog, generation: number, candidate: Ready, active: () => boolean) {
  const {file,kind,entry} = candidate;
  const inbox = c.tx(()=>{
    const dir = unchanged(c,generation,candidate);
    // If no equal-sized blob could be reused, avoid repeatedly staging a
    // large recording that cannot fit. The transaction still checks the hash.
    const bytes = lstatSync(join(dir.path,file)).size;
    if (bytes > c.config().quota - c.used() && !c.db.prepare("SELECT 1 FROM versions WHERE bytes=? LIMIT 1").get(bytes))
      throw new ProjectError("quota","Project storage is full.");
    return dir;
  },true);
  const staged = await stageInbox(c.dir,c.pin,inbox,file);
  try {
    c.tx(()=>{
      requireAccess(active());
      unchanged(c,generation,candidate);
      const key = originKey(inbox,file);
      const last = c.db.prepare("SELECT hash,revision FROM watch_files WHERE origin=?").get(key);
      if (last && last.revision === null && last.hash === staged.hash) {
        // An owner deletion is effective even if a producer rewrites identical bytes.
        c.db.prepare("UPDATE watch_files SET stamp=? WHERE origin=?").run(entry.stamp,key);
        return;
      }
      commitInbox(c,{file},kind,staged,undefined,entry.stamp);
    });
  } finally { staged.discard(); }
}

export class ProjectScanner {
  readonly #queues = new Map<string,Queue>();
  readonly #now: () => number;
  constructor(now: () => number = Date.now) { this.#now = now; }

  async scan(data: string, active: () => boolean, only?: string) {
    const found = new Set<string>();
    for await (const {pin,key} of watchedProjects(data,only)) {
      if (!active()) break;
      found.add(key);
      try {
        checkRoot(pin);
        const c = new Catalog(data,pin.path,false);
        try {
          requireAccess(c.key === key);
          const queue = this.#queues.get(key) ?? {generation:0,files:new Map()};
          this.#queues.set(key,queue);
          const ready = pending(c,queue,this.#now());
          for (const candidate of ready) {
            if (!active()) break;
            try {
              await save(c,queue.generation,candidate,active);
              queue.files.delete(candidate.file);
            } catch (error) {
              const {entry} = candidate;
              const pause = error instanceof ProjectError && error.code === "quota" ? 60_000 : 5_000;
              entry.after = this.#now() + Math.min(300_000,pause*2**entry.failures++);
            }
          }
        } finally { c.db.close(); }
      } catch { this.#queues.delete(key); }
    }
    for (const key of this.#queues.keys()) if (!found.has(key)) this.#queues.delete(key);
    return found.size;
  }
}
