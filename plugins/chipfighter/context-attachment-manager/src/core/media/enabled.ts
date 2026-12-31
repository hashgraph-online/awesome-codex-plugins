// Cheap, fail-closed capability discovery. A row alone can enable tool
// discovery, never a file read. Do not open SQLite on ordinary installations.
import { lstatSync } from "node:fs";
import { isAbsolute, join } from "node:path";

// Cheap panel hint only. The database schema and grant are checked on use.
export function videoAvailable(root: string): boolean {
  try {
    if (!isAbsolute(root)) return false;
    let dir = root;
    for (const part of ["", "state", "media", "v1"]) {
      dir = join(dir, part);
      if (!lstatSync(dir, {throwIfNoEntry:false})?.isDirectory()) return false;
    }
    const file = lstatSync(join(dir, "video.sqlite"), {throwIfNoEntry:false});
    return !!file?.isFile() && file.nlink === 1;
  } catch { return false; }
}

export function hasAudioGrants(root: string): boolean {
  try {
    let dir = root;
    for (const part of ["state","media","v1"]) {
      dir = join(dir,part);
      if (!lstatSync(dir,{throwIfNoEntry:false})?.isDirectory()) return false;
    }
    const file = join(dir,"audio.sqlite");
    const info = lstatSync(file,{throwIfNoEntry:false});
    if (!info?.isFile() || info.nlink !== 1) return false;
    const sqlite = process.getBuiltinModule("node:sqlite");
    if (!sqlite) return false;
    const db = new sqlite.DatabaseSync(file,{readOnly:true});
    try {
      db.exec("PRAGMA trusted_schema=OFF");
      return db.prepare("PRAGMA application_id").get()?.application_id === 0x43414d32 &&
        db.prepare("PRAGMA user_version").get()?.user_version === 1 &&
        !!db.prepare("SELECT 1 FROM policy WHERE active=1 LIMIT 1").get();
    } finally { db.close(); }
  } catch { return false; }
}
