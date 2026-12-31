import { lstatSync } from "node:fs";
import { join } from "node:path";
import { validateProjectName, type ProjectRoot } from "../media/source.ts";
import { MAX_BLOB_BYTES } from "./blobs.ts";
import type { Catalog } from "./database.ts";
import { fields, fileKind, requireInput, validateSharing } from "./policy.ts";
import { kinds, ProjectError, type Kind, type ProjectHost, type WatchSettings } from "./types.ts";

export function hasWatchTable(c: Catalog) {
  return !!c.db.prepare("SELECT 1 FROM sqlite_master WHERE type='table' AND name='watch'").get();
}

export function validateWatch(settings: WatchSettings) {
  fields(settings,["hosts","kinds"]);
  const selected = settings.kinds;
  requireInput(Array.isArray(selected) && selected.length && selected.length <= kinds.length &&
    selected.every(kind=>kinds.includes(kind)) && new Set(selected).size === selected.length);
  validateSharing({hosts:settings.hosts},selected[0]);
  requireInput(settings.hosts.length);
}

export function watchSettings(c: Catalog): WatchSettings | null {
  if (!hasWatchTable(c)) return null;
  const row = c.db.prepare("SELECT settings FROM watch WHERE singleton=1").get();
  if (!row) return null;
  const value = JSON.parse(String(row.settings));
  validateWatch(value);
  return value;
}

// The same save may be picked up by the watcher and a manual publication.
// The sender must belong to the selected audience for watched file types.
export function publishable(host: ProjectHost, granted: Kind[], watch: WatchSettings | null) {
  return watch && !watch.hosts.includes(host) ? granted.filter(kind=>!watch.kinds.includes(kind)) : granted;
}

// Keep a cursor for the last observed save of each name. A forgotten version
// loses its reference but stays suppressed until the file's content changes.
export const watchSchema = `
CREATE TABLE IF NOT EXISTS watch (
  singleton INTEGER PRIMARY KEY CHECK (singleton=1), settings TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS watch_files (
  origin TEXT PRIMARY KEY, stamp TEXT NOT NULL, hash TEXT NOT NULL,
  asset TEXT NOT NULL REFERENCES assets(asset),
  revision TEXT REFERENCES versions(id) ON DELETE SET NULL
) STRICT;
`;

export function inboxStamp(inbox: ProjectRoot, file: string): string {
  try {
    fileKind(file);
    validateProjectName(file);
    const s = lstatSync(join(inbox.path,file),{bigint:true});
    if (s.isFile() && s.nlink === 1n && s.ino && s.birthtimeNs && String(s.dev) === inbox.dev &&
        s.size > 0n && s.size <= BigInt(MAX_BLOB_BYTES))
      return [s.dev,s.ino,s.birthtimeNs,s.size,s.mtimeNs,s.ctimeNs].join(":");
  } catch { /* Do not expose a source path. */ }
  throw new ProjectError("unavailable","Use a supported, complete file in CAM-Inbox.");
}
