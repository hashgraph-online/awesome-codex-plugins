// Private local state only. PCM, versions, occurrences and the initial
// receipt commit together. SQLite's rollback journal is also our crash log.
import { DatabaseSync } from "node:sqlite";
import { lstatSync, mkdirSync, realpathSync } from "node:fs";
import { isAbsolute, join, relative } from "node:path";

const schema = 1;
const sharedTables = `
CREATE TABLE policy (
  project TEXT PRIMARY KEY, pin TEXT NOT NULL, epoch TEXT NOT NULL, active INTEGER NOT NULL
) STRICT;
-- A new grant never inherits the recordings of a revoked one. "owner"
-- includes the thread; "branch" additionally includes grant and history.
CREATE TABLE blobs (
  project TEXT NOT NULL, owner TEXT NOT NULL, branch TEXT NOT NULL, hash TEXT NOT NULL,
  body BLOB NOT NULL, PRIMARY KEY(branch,hash)
) STRICT;
CREATE INDEX owner_bytes ON blobs(owner);
`;
const audioTables = `
CREATE TABLE versions (
  seq INTEGER PRIMARY KEY, project TEXT NOT NULL, branch TEXT NOT NULL, file TEXT NOT NULL,
  revision INTEGER NOT NULL, version TEXT UNIQUE NOT NULL, cutoff INTEGER NOT NULL,
  at INTEGER NOT NULL, rate INTEGER NOT NULL, channels INTEGER NOT NULL, frames INTEGER NOT NULL,
  bytes INTEGER NOT NULL, hash TEXT NOT NULL, UNIQUE(branch,file,revision),
  FOREIGN KEY(branch,hash) REFERENCES blobs(branch,hash)
) STRICT;
CREATE INDEX timeline ON versions(branch,cutoff);
CREATE TABLE actions (
  project TEXT NOT NULL, branch TEXT NOT NULL, item TEXT NOT NULL, call TEXT NOT NULL,
  proof TEXT NOT NULL, choices TEXT NOT NULL, cutoff INTEGER NOT NULL, views TEXT NOT NULL,
  receipt TEXT UNIQUE, expires INTEGER NOT NULL, PRIMARY KEY(branch,item), UNIQUE(branch,call)
) STRICT;
CREATE INDEX expiry ON actions(expires) WHERE receipt IS NOT NULL;
CREATE INDEX position ON actions(branch,cutoff);
`;

export function transaction<T>(db: DatabaseSync, run: () => T, readOnly = false): T {
  db.exec(readOnly ? "BEGIN" : "BEGIN IMMEDIATE");
  try {
    const result = run();
    db.exec("COMMIT");
    return result;
  } catch (error) {
    // SQLITE_FULL may have rolled back the transaction already.
    if (db.isTransaction) db.exec("ROLLBACK");
    throw error;
  }
}

function privateFile(path: string) {
  const s = lstatSync(path, { throwIfNoEntry: false });
  if (s && (!s.isFile() || s.nlink !== 1 || (process.getuid && s.uid !== process.getuid())))
    throw Error("Invalid media state");
}

export function openMedia(root: string) {
  return openVault(root, "audio", audioTables);
}

// Share file checks and durability settings. Each medium owns its own
// database, schema identifier, grants, epochs, bytes and cleanup lifecycle.
export function openVault(root: string, kind: "audio" | "video", tables: string, readOnly = false) {
  if (!isAbsolute(root)) throw Error("Invalid media directory");
  const application = kind === "audio" ? 0x43414d32 : 0x43414d56;
  const state = join(root, "state"), media = join(state, "media"), dir = join(media, "v1");
  for (const path of [root, state, media, dir]) {
    if (!readOnly) mkdirSync(path, { recursive: true, mode: 0o700 });
    const s = lstatSync(path);
    if (!s.isDirectory() || relative(realpathSync.native(root), realpathSync.native(path)) !== relative(root,path) ||
        (process.getuid && (s.uid !== process.getuid() || (s.mode & (path === dir || path === media ? 0o077 : 0o022)))))
      throw Error("Invalid media directory");
  }
  const file = join(dir, kind + ".sqlite");
  for (const suffix of ["", "-wal", "-shm", "-journal"]) privateFile(file + suffix);
  const db = new DatabaseSync(file, { readOnly });
  try {
    db.exec("PRAGMA busy_timeout=5000; PRAGMA trusted_schema=OFF; PRAGMA foreign_keys=ON");
    const number = (name: string) => Number(db.prepare("PRAGMA " + name).get()![name]);
    const unsupported = "Unsupported " + kind + " store";
    if (readOnly) {
      if (number("application_id") !== application || number("user_version") !== schema)
        throw Error(unsupported);
      return db;
    }
    db.exec("PRAGMA secure_delete=ON");
    if (!number("application_id") && !number("user_version")) db.exec("PRAGMA auto_vacuum=FULL");
    transaction(db, () => {
      const id = number("application_id"), format = number("user_version");
      if (id === application && format === schema) return;
      if (id || format || db.prepare("SELECT 1 FROM sqlite_master LIMIT 1").get())
        throw Error(unsupported);
      db.exec(sharedTables + tables);
      db.exec("PRAGMA application_id=" + application + "; PRAGMA user_version=" + schema);
    });
    // Independent hard ceiling for metadata + content. Do not grow without
    // bound on workloads that repeatedly refer to the same few bytes.
    const pages = Math.floor(1088 * 1024 ** 2 / number("page_size"));
    db.exec("PRAGMA journal_mode=DELETE; PRAGMA synchronous=FULL; PRAGMA max_page_count=" + pages);
    return db;
  } catch (error) {
    db.close();
    throw error;
  }
}
