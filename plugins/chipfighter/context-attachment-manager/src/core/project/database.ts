// Per-project metadata only. Large originals are staged outside SQL, then
// published before their references in the same serialized write section.
import { createHash } from "node:crypto";
import { chmodSync, lstatSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import { isAbsolute, join, parse, relative } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { transaction } from "../media/database.ts";
import type { ProjectRoot } from "../media/source.ts";
import { watchSchema } from "./watch-contract.ts";
import { checkRoot, pinRoot, vaultDir } from "./blobs.ts";
import { requireInput } from "./policy.ts";
import { ProjectError, type Decision, type Participant, type Revision } from "./types.ts";

export const application = 0x43415031;
const schema = `
CREATE TABLE config (
  singleton INTEGER PRIMARY KEY CHECK (singleton=1), pin TEXT NOT NULL,
  enabled INTEGER NOT NULL, quota INTEGER NOT NULL, inbox TEXT, generation INTEGER NOT NULL
) STRICT;
CREATE TABLE participants (
  key TEXT PRIMARY KEY, data TEXT NOT NULL, epoch TEXT NOT NULL, at INTEGER NOT NULL
) STRICT;
CREATE TABLE assets (asset TEXT PRIMARY KEY, last INTEGER NOT NULL) STRICT;
CREATE TABLE versions (
  seq INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, asset TEXT NOT NULL REFERENCES assets(asset),
  hash TEXT NOT NULL, bytes INTEGER NOT NULL, data TEXT NOT NULL, epoch TEXT NOT NULL
) STRICT;
CREATE INDEX versions_asset ON versions(asset,seq);
CREATE INDEX versions_hash ON versions(hash);
CREATE TABLE choices (
  seq INTEGER PRIMARY KEY, slot TEXT NOT NULL, revision INTEGER NOT NULL,
  id TEXT NOT NULL, data TEXT NOT NULL, UNIQUE(slot,revision)
) STRICT;
CREATE TABLE recent (
  scope TEXT PRIMARY KEY, at INTEGER NOT NULL, reads TEXT NOT NULL
) STRICT;
`;
type Config = { pin: ProjectRoot; enabled: boolean; quota: number; inbox: ProjectRoot | null; generation: number };
export type VersionRow = { item: Revision; hash: string; epoch: string };
export type PeerRow = { item: Participant; epoch: string };
export const digest = (...parts: unknown[]) => createHash("sha256").update(JSON.stringify(parts)).digest("hex");
export function checkFiles(file: string) {
  for (const suffix of ["", "-wal", "-shm", "-journal"]) {
    const f = lstatSync(file + suffix, {throwIfNoEntry:false});
    if (f && (!f.isFile() || f.nlink !== 1 || process.getuid && (f.uid !== process.getuid() || f.mode & 0o077)))
      throw new ProjectError("unavailable", "Project metadata is not private.");
  }
}
function canonical(project: string) {
  requireInput(isAbsolute(project) && !/^[\\/]{2}/.test(project));
  const path = realpathSync.native(project);
  requireInput(!relative(project,path) && path !== parse(path).root && path !== realpathSync.native(homedir()),
    "Open a specific, local project folder.");
  return path;
}

export class Catalog {
  readonly db: DatabaseSync;
  readonly key: string;
  readonly dir: string;
  readonly pin: ProjectRoot;
  constructor(root: string, project: string, create: boolean) {
    const path = canonical(project);
    const separate = (a: string,b: string) => {
      const rel = relative(a,b);
      return isAbsolute(rel) || /^\.\.(?:[\\/]|$)/.test(rel);
    };
    requireInput(separate(path,root) && separate(root,path),"Keep the project and private CAM data in separate directories.");
    const s = lstatSync(path,{bigint:true});
    requireInput(s.isDirectory() && s.ino && s.birthtimeNs);
    this.key = digest("cam/project/v1", path, String(s.dev), String(s.ino), String(s.birthtimeNs));
    this.dir = vaultDir(root,this.key,create);
    const file = join(this.dir,"project.sqlite");
    checkFiles(file);
    const existing = lstatSync(file,{throwIfNoEntry:false});
    if (!existing && !create) throw new ProjectError("missing","Open the project panel in this folder first.");
    const initial = !existing && create ? pinRoot(path) : null;
    const db = this.db = new DatabaseSync(file);
    try {
      if (!existing && process.getuid) chmodSync(file,0o600);
      db.exec("PRAGMA busy_timeout=5000; PRAGMA trusted_schema=OFF; PRAGMA foreign_keys=ON; PRAGMA secure_delete=ON; PRAGMA synchronous=FULL");
      transaction(db, () => {
        const number = (k: string) => Number(db.prepare("PRAGMA " + k).get()![k]);
        const id = number("application_id"), version = number("user_version");
        if (id === application && version === 1) {
          if (create) db.exec(watchSchema);
          return;
        }
        if (id || version || !initial || db.prepare("SELECT 1 FROM sqlite_master LIMIT 1").get())
          throw new ProjectError("unavailable","Unsupported project catalog.");
        db.exec(schema + watchSchema);
        db.prepare("INSERT INTO config VALUES(1,?,1,?,NULL,1)").run(JSON.stringify(initial),4 * 1024 ** 3);
        db.exec("PRAGMA application_id=" + application + "; PRAGMA user_version=1");
      }, !create);
      this.pin = this.config().pin;
      requireInput(this.pin.path === path && this.pin.dev === String(s.dev) && this.pin.ino === String(s.ino) &&
        this.pin.born === String(s.birthtimeNs));
      checkRoot(this.pin);
    } catch (error) {
      db.close();
      throw error;
    }
  }
  tx<T>(run: () => T, readOnly = false): T {
    checkRoot(this.pin);
    return transaction(this.db, run, readOnly);
  }
  config(): Config {
    const row = this.db.prepare("SELECT * FROM config WHERE singleton=1").get()!;
    return { pin: JSON.parse(String(row.pin)), enabled:row.enabled === 1, quota:Number(row.quota),
      inbox:row.inbox ? JSON.parse(String(row.inbox)) : null, generation:Number(row.generation) };
  }
  used() {
    return Number(this.db.prepare("SELECT coalesce(sum(n),0) AS total FROM (SELECT max(bytes) n FROM versions GROUP BY hash)").get()!.total);
  }
  peer(key: string): PeerRow | null {
    const row = this.db.prepare("SELECT data,epoch FROM participants WHERE key=?").get(key);
    return row ? { item:JSON.parse(String(row.data)), epoch:String(row.epoch) } : null;
  }
  peers(): Participant[] {
    return this.db.prepare("SELECT data FROM participants ORDER BY at DESC").all().map(r=>JSON.parse(String(r.data)));
  }
  version(id: string): VersionRow {
    requireInput(typeof id === "string" && id.length <= 128);
    const row = this.db.prepare("SELECT data,hash,epoch FROM versions WHERE id=?").get(id);
    if (!row) throw new ProjectError("missing","No such shared version.");
    return { item:JSON.parse(String(row.data)), hash:String(row.hash), epoch:String(row.epoch) };
  }
  latest(asset: string): VersionRow {
    const id = this.db.prepare("SELECT id FROM versions WHERE asset=? ORDER BY seq DESC LIMIT 1").get(asset)?.id;
    if (!id) throw new ProjectError("missing","No such shared asset.");
    return this.version(String(id));
  }
  versions(): Revision[] {
    return this.db.prepare("SELECT data FROM versions ORDER BY seq DESC").all().map(r=>JSON.parse(String(r.data)));
  }
  decisions(history = false): Decision[] {
    // Hiding a later decision must never resurrect an earlier winner.
    const latest = "WHERE seq IN (SELECT max(seq) FROM choices GROUP BY slot)";
    return this.db.prepare("SELECT data FROM choices " + (history ? "" : latest) + " ORDER BY seq DESC")
      .all().map(r=>JSON.parse(String(r.data)));
  }
  choice(slot: string): Decision | undefined {
    const row = this.db.prepare("SELECT data FROM choices WHERE slot=? ORDER BY revision DESC LIMIT 1").get(slot);
    if (row) return JSON.parse(String(row.data));
  }
}
