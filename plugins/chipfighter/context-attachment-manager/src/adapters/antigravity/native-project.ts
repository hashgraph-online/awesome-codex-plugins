// The App owns both the session-to-project mapping and the project resources.
// Tool arguments, current working directory and transcript text offer no proof.
import { closeSync, lstatSync, openSync, readFileSync, readSync, realpathSync } from "node:fs";
import { isAbsolute, join, parse, relative, sep } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const uuid = (s: unknown): s is string =>
  typeof s === "string" && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(s);

function directory(path: string) {
  if (process.platform === "win32") path = path.replaceAll("/", "\\");
  if (!isAbsolute(path) || /^[\\/]{2}/.test(path) || /[\0-\x1f]/.test(path)) return null;
  const root = parse(path).root;
  const parts = path.slice(root.length).split(sep).filter(Boolean);
  if (!parts.length || parts.some(p => p === "." || p === "..")) return null;
  if (process.platform === "win32" && (!/^[a-z]:\\/i.test(root) ||
      parts.some(p => /[<>:"|?*]|[. ]$/.test(p) || /^(con|prn|nul|aux|com\d|lpt\d)(\.|$)/i.test(p)))) return null;
  // Check each ancestor before following the next component, including junctions.
  let current = root;
  for (const part of parts) {
    current = join(current, part);
    if (!lstatSync(current).isDirectory()) return null;
  }
  const physical = realpathSync.native(current);
  return relative(current, physical) === "" ? physical : null;
}

function folder(uri: unknown) {
  // URL parsing would silently collapse encoded dot segments and backslashes.
  if (typeof uri !== "string" || !/^file:\/\/\/[^/]/i.test(uri) || /[\\?#\0-\x1f]| $/.test(uri) ||
      /\\|\/\.{1,2}(\/|$)/.test(decodeURIComponent(uri))) return null;
  return fileURLToPath(uri);
}

// A readOnly open can still create -wal and -shm for a checkpointed database.
// Only use an immutable URI if there are no sidecars and the file stays stable.
function databaseState(file: string) {
  const main = lstatSync(file, { bigint: true });
  if (!main.isFile() || main.nlink !== 1n || main.size < 100n) return null;
  const header = Buffer.alloc(28), fd = openSync(file, "r");
  try {
    if (readSync(fd, header, 0, header.length, 0) !== header.length ||
        header.toString("latin1", 0, 16) !== "SQLite format 3\0") return null;
  } finally { closeSync(fd); }
  const side = (suffix: string) => lstatSync(file + suffix, { throwIfNoEntry: false });
  const wal = side("-wal"), shm = side("-shm"), journal = side("-journal");
  if ([wal, shm, journal].some(s => s && (!s.isFile() || s.nlink !== 1))) return null;
  if (header[18] === 1 && header[19] === 1) return !wal && !shm ? "live" : null;
  if (header[18] !== 2 || header[19] !== 2 || journal || !!wal !== !!shm) return null;
  if (wal) return "live";
  return [main.dev, main.ino, main.birthtimeNs, main.ctimeNs, main.mtimeNs, main.size, header.readUInt32BE(24)].join(":");
}

function summary(file: string, session: string) {
  const sqlite = process.getBuiltinModule("node:sqlite");
  if (!sqlite) return null;
  const state = databaseState(file);
  if (!state) return null;
  const path = state === "live" ? file : pathToFileURL(file).href + "?immutable=1";
  const db = new sqlite.DatabaseSync(path, { readOnly: true });
  let rows;
  try {
    // A single snapshot checks both parent records. Status and step_count lag.
    rows = db.prepare(
      "SELECT project_id, workspace_uris, " +
      "(source='' AND parent_conversation_id='' AND nesting_depth=0 AND killed=0 " +
      "AND battle_id='' AND winning_conversation_id='' AND group_id='' " +
      "AND NOT EXISTS (SELECT p.parent_id FROM conversation_parents p WHERE p.conversation_id=c.conversation_id)) AS main " +
      "FROM conversation_summaries c WHERE c.conversation_id=? LIMIT 2"
    ).all(session);
  } finally { db.close(); }
  if (state !== "live" && state !== databaseState(file)) return null;
  return rows.length === 1 && rows[0].main === 1 ? rows[0] : null;
}

export function nativeProject(home: string, session: string): { project: string; projectId: string; logs: string } | null {
  try {
    if (!uuid(session) || !directory(home)) return null;
    const app = join(home, "antigravity");
    if (!lstatSync(app).isDirectory()) return null;
    const row = summary(join(app, "conversation_summaries.db"), session);
    if (!row || !uuid(row.project_id) || typeof row.workspace_uris !== "string") return null;
    const projectId = row.project_id;
    const uris = JSON.parse(row.workspace_uris);
    const workspace = Array.isArray(uris) && uris.length === 1 && folder(uris[0]);
    if (!workspace) return null;

    const config = join(home, "config"), projects = join(config, "projects");
    if (!lstatSync(config).isDirectory() || !lstatSync(projects).isDirectory()) return null;
    const file = join(projects, projectId + ".json"), info = lstatSync(file);
    if (!info.isFile() || info.nlink !== 1 || info.size > 1024 * 1024) return null;
    const { id, projectResources } = JSON.parse(readFileSync(file, "utf8"));
    const resources = projectResources?.resources;
    if (id !== projectId || !Array.isArray(resources) || resources.length !== 1) return null;
    const resource = resources[0];
    if (("folderUri" in resource) === ("gitFolder" in resource)) return null;
    const configured = folder(resource.folderUri ?? resource.gitFolder?.folderUri);
    if (!configured || relative(workspace, configured) !== "") return null;
    const project = directory(workspace);
    const logs = directory(join(app, "brain", session, ".system_generated", "logs"));
    return project && logs ? { project, projectId, logs } : null;
  } catch { return null; }
}
